"""BibTeX file parser with round-trip preservation."""

import logging
import re

from pynakes._text_utils import LineCounter, _is_escaped, _line_end
from pynakes.metadata import parse_metadata_comment
from pynakes.model import (
    BibEntry,
    BibFile,
    EntryStore,
    MetadataBlock,
    _Resolver,
    _string_lookup,
    resolve_string_definitions,
)

logger = logging.getLogger(__name__)


class ParseError(Exception):
    """Exception raised when parsing BibTeX fails."""

    def __init__(self, message: str, line: int | None = None, file: str | None = None):
        self.message = message
        self.line = line
        self.file = file
        super().__init__(f"{message}" + (f" at line {line}" if line else ""))


def detect_line_ending(text: str) -> str:
    """Detect line ending style from text.

    Note: encoding is detected from raw bytes in :mod:`pynakes.io` before
    decoding; by the time we hold a ``str`` the encoding decision is already
    made, so there is no encoding detection here.
    """
    if "\r\n" in text:
        return "\r\n"
    elif "\r" in text:
        return "\r"
    return "\n"


def parse_bib(text: str) -> BibFile:
    """Parse BibTeX text into a BibFile.

    Preserves formatting and metadata for round-trip fidelity. Duplicate
    citation keys are preserved (not an error): they are surfaced via
    ``library.entries.duplicate_keys()`` and reported by the linter.

    Args:
        text: BibTeX file content as string

    Returns:
        BibFile with parsed entries

    Raises:
        ParseError: If BibTeX is structurally malformed (e.g. unbalanced braces)
    """
    line_ending = detect_line_ending(text)

    entries = EntryStore()
    strings: dict[str, str] = {}
    raw_strings: list[str] = []
    preambles: list[str] = []
    raw_comments: list[str] = []
    jabref_metadata_blocks: list[MetadataBlock] = []
    pynakes_metadata_blocks: list[MetadataBlock] = []

    # ``layout`` records every top-level construct in source order with the
    # exact text (gap) that preceded it, so an unmodified file writes back
    # byte-for-byte and ordering survives in-place edits. ``prev_end`` tracks
    # the end of the last recognized block; the text up to the next block start
    # is that block's leading gap.
    layout: list[tuple[str, str, object]] = []
    prev_end = 0
    position = 0
    lines = LineCounter(text)
    while position < len(text):
        char = text[position]
        if char == "%" and not _is_escaped(text, position):
            line_end = _line_end(text, position)
            raw_comments.append(text[position:line_end])
            layout.append((text[prev_end:position], "comment", len(raw_comments) - 1))
            prev_end = line_end
            position = line_end
            continue
        if char != "@":
            position += 1
            continue

        header = _TOP_LEVEL_HEADER.match(text, position)
        if header is None:
            position += 1
            continue

        entry_type = header.group("type")
        normalized_type = entry_type.lower()
        opener = header.group("opener")
        block_end = _find_block_end(text, header.start("opener"))
        if block_end is None:
            line = lines.at(position)
            message = "Unmatched braces" if opener == "{" else "Unmatched parentheses"
            raise ParseError(f"{message} in {normalized_type} block", line)

        raw_block = text[position:block_end]
        body = text[header.end() : block_end - 1]
        line_num = lines.at(position)
        gap = text[prev_end:position]

        if normalized_type == "string":
            key, value = _parse_string_def(body)
            if key is not None and value is not None:
                strings[key] = value
                raw_strings.append(raw_block)
                layout.append((gap, "string", len(raw_strings) - 1))
            else:
                # A malformed ``@string`` is added to no list; keep its source
                # verbatim so the file still round-trips.
                layout.append((gap, "raw", raw_block))
        elif normalized_type == "preamble":
            # ``preamble`` deliberately retains its source delimiter and
            # formatting; it has no field/key structure to normalize.
            preambles.append(raw_block)
            layout.append((gap, "preamble", len(preambles) - 1))
        elif normalized_type == "comment":
            comment_index = len(raw_comments)
            _record_comment(
                raw_block,
                body,
                line_num,
                raw_comments,
                jabref_metadata_blocks,
                pynakes_metadata_blocks,
            )
            layout.append((gap, "comment", comment_index))
        else:
            entry = _parse_entry(entry_type, body, raw_block, line_num)
            if entry.key in entries:
                logger.info(
                    "Duplicate citation key %r (line %d); preserving both entries",
                    entry.key,
                    line_num,
                )
            entries.add(entry)
            layout.append((gap, "entry", entry))

        prev_end = block_end
        position = block_end

    resolved_strings = resolve_string_definitions(strings)
    resolver = _Resolver(_string_lookup(resolved_strings))
    for entry in entries.values():
        entry.fields = {
            name: resolver.expression(value, frozenset()).text
            for name, value in entry.field_expressions.items()
        }

    return BibFile(
        entries=entries,
        strings=resolved_strings,
        raw_strings=raw_strings,
        preamble=preambles,
        raw_comments=raw_comments,
        jabref_metadata_blocks=jabref_metadata_blocks,
        pynakes_metadata_blocks=pynakes_metadata_blocks,
        line_ending=line_ending,
        source_layout=layout,
        source_trailing=text[prev_end:],
    )


_TOP_LEVEL_HEADER = re.compile(
    r"@(?P<type>[A-Za-z][A-Za-z0-9_:-]*)\s*(?P<opener>[{(])", re.IGNORECASE
)


def _parse_entry(entry_type: str, body: str, raw_content: str, start_line: int) -> BibEntry:
    """Parse an entry body after its outer delimiter has been scanned."""
    key_part, *assignments = _split_top_level(_strip_tex_comments(body), ",")
    key = key_part.strip()
    fields = _parse_fields(assignments)
    return BibEntry(
        key=key,
        type=entry_type,
        fields={},
        field_expressions=fields,
        raw_content=raw_content,
        start_line=start_line,
    )


def _parse_fields(assignments: list[str]) -> dict[str, str]:
    """Extract field assignments, respecting nested braces and quoted values.

    A repeated field keeps its first value, as BibTeX does ("I'm ignoring
    ...'s extra field"); the surgical editors also address the first one.
    """
    fields: dict[str, str] = {}
    for part in assignments:
        name, value = _split_once_top_level(part, "=")
        field_name = name.strip().lower()
        if field_name and field_name not in fields:
            fields[field_name] = value.strip() if value is not None else ""
    return fields


def _parse_string_def(body: str) -> tuple[str | None, str | None]:
    """Parse the body of a ``@string`` declaration."""
    key, value = _split_once_top_level(_strip_tex_comments(body), "=")
    key = key.strip()
    if not key or value is None:
        return None, None
    # Keep the complete value expression until all definitions have been
    # collected: it may concatenate literals and macros declared later.
    return key, value.strip()


def parse_raw_string_definition(raw: str) -> tuple[str, str] | None:
    """Return the raw key and value expression from one ``@string`` block.

    This is used by validation code that must distinguish a literal from an
    unresolved string reference after parsing has produced its semantic view.
    ``raw`` is expected to be one complete declaration as preserved in
    :attr:`BibFile.raw_strings`.
    """
    header = _TOP_LEVEL_HEADER.match(raw)
    if header is None or header.group("type").lower() != "string":
        return None
    trimmed = raw.rstrip()
    if len(trimmed) <= header.end() or trimmed[-1] not in "})":
        return None
    key, value = _parse_string_def(trimmed[header.end() : -1])
    return (key, value) if key is not None and value is not None else None


def _record_comment(
    raw_comment: str,
    body: str,
    start_line: int,
    raw_comments: list[str],
    jabref_metadata_blocks: list[MetadataBlock],
    pynakes_metadata_blocks: list[MetadataBlock],
) -> None:
    """Store one ``@comment`` block and classify any metadata it contains."""
    comment_index = len(raw_comments)
    raw_comments.append(raw_comment)
    for block in parse_metadata_comment(
        body,
        raw=raw_comment,
        comment_index=comment_index,
    ):
        block.start_line = start_line
        if block.namespace == "pynakes":
            pynakes_metadata_blocks.append(block)
        else:
            jabref_metadata_blocks.append(block)


# Let the regex engine skip ordinary text. The state machines below still
# interpret every delimiter, including comment endings and escaped quotes.
_NESTING = re.compile(r'[{}()"%]')
_BLOCK_MARKS = re.compile(r'[{}()"%\r\n]')
_FIELD_MARKS = re.compile(r'[{}()"%\r\n,=]')


def _find_block_end(text: str, opener_index: int) -> int | None:
    """Return the position after a balanced top-level BibTeX block.

    BibTeX permits both ``{...}`` and ``(...)`` outer delimiters. Braces in a
    quoted value do not affect the enclosing block, while parentheses inside a
    braced value are ordinary text. TeX comments at field-list level are
    likewise ignored for structural scanning.
    """
    opener = text[opener_index]
    if opener not in "{(":
        return None

    brace_depth = 1 if opener == "{" else 0
    paren_depth = 1 if opener == "(" else 0
    in_quotes = False
    in_comment = False

    for mark in _BLOCK_MARKS.finditer(text, opener_index + 1):
        index = mark.start()
        char = text[index]
        if in_comment:
            if char in "\r\n":
                in_comment = False
            continue
        comment_allowed = (opener == "{" and brace_depth == 1) or (
            opener == "(" and brace_depth == 0
        )
        if char == "%" and comment_allowed and not in_quotes and not _is_escaped(text, index):
            in_comment = True
            continue

        quote_allowed = (opener == "{" and brace_depth == 1) or (opener == "(" and brace_depth == 0)
        if char == '"' and quote_allowed and not _is_escaped(text, index):
            in_quotes = not in_quotes
            continue
        if in_quotes:
            continue

        if brace_depth:
            if char == "{":
                brace_depth += 1
            elif char == "}":
                brace_depth -= 1
                if brace_depth == 0 and opener == "{":
                    return index + 1
            continue

        if opener == "(":
            if char == "{":
                brace_depth = 1
            elif char == "(":
                paren_depth += 1
            elif char == ")":
                paren_depth -= 1
                if paren_depth == 0:
                    return index + 1
    return None


def _split_top_level(text: str, separator: str) -> list[str]:
    """Split on commas or equals signs outside braced/quoted value syntax."""
    parts: list[str] = []
    start = 0
    brace_depth = 0
    paren_depth = 0
    in_quotes = False
    in_comment = False

    for mark in _FIELD_MARKS.finditer(text):
        index = mark.start()
        char = text[index]
        if in_comment:
            if char in "\r\n":
                in_comment = False
            continue
        if (
            char == "%"
            and brace_depth == 0
            and paren_depth == 0
            and not in_quotes
            and not _is_escaped(text, index)
        ):
            in_comment = True
            continue
        if char == '"' and brace_depth == 0 and not _is_escaped(text, index):
            in_quotes = not in_quotes
            continue
        if in_quotes:
            continue
        if char == "{":
            brace_depth += 1
        elif char == "}" and brace_depth:
            brace_depth -= 1
        elif brace_depth == 0:
            if char == "(":
                paren_depth += 1
            elif char == ")" and paren_depth:
                paren_depth -= 1
            elif char == separator and paren_depth == 0:
                parts.append(text[start:index])
                start = index + 1
    parts.append(text[start:])
    return parts


def _split_once_top_level(text: str, separator: str) -> tuple[str, str | None]:
    """Split *text* at its first top-level separator, if it has one."""
    # Ordinary field names have no nesting or comments before the equals sign.
    name, sep, value = text.partition(separator)
    if not sep:
        return text, None
    if not _NESTING.search(name):
        return name, value
    parts = _split_top_level(text, separator)
    if len(parts) == 1:
        return parts[0], None
    return parts[0], separator.join(parts[1:])


def _strip_tex_comments(text: str) -> str:
    """Remove top-level unescaped TeX comments while retaining line boundaries."""
    if "%" not in text:
        return text
    output: list[str] = []
    brace_depth = 0
    in_quotes = False
    in_comment = False
    for index, char in enumerate(text):
        if in_comment:
            if char in "\r\n":
                in_comment = False
                output.append(char)
            continue
        if char == '"' and brace_depth == 0 and not _is_escaped(text, index):
            in_quotes = not in_quotes
            output.append(char)
            continue
        if not in_quotes:
            if char == "{":
                brace_depth += 1
            elif char == "}" and brace_depth:
                brace_depth -= 1
        if char == "%" and brace_depth == 0 and not in_quotes and not _is_escaped(text, index):
            in_comment = True
            continue
        output.append(char)
    return "".join(output)
