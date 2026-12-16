"""Data models representing one parsed BibTeX file."""

import re
from collections.abc import Callable, Iterable, Iterator, Sequence
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from pynakes._calendar import MONTH_ABBR_TO_NAME as COMMON_STRINGS
from pynakes._text_utils import iter_toplevel_splits, strip_meta_terminator
from pynakes.inheritance import Lookup, resolve_entry_fields

if TYPE_CHECKING:
    from _typeshed import SupportsRichComparison

# A bare BibTeX string reference: an identifier with no surrounding braces or
# quotes that may resolve to a @string definition.
_BARE_IDENTIFIER = re.compile(r"^[A-Za-z][A-Za-z0-9_:-]*$")

# BibTeX 0.99d predefines these identifiers. They participate in value
# interpolation but are not added to ``BibFile.strings`` because they were not
# declarations in the source file.


def resolve_field_value(value: str, strings: dict[str, str]) -> str:
    """Resolve @string references and # concatenation in a field value.

    Returns the expanded string for semantic comparison (journal lookup,
    validation) without mutating the stored value — @string references in the
    file are always preserved on write.

    Handles:
    - Bare identifier matching a @string key: ``NMI`` → ``Nature Mach. Intell.``
    - ``#`` concatenation: ``NMI # " Supplement"`` → ``Nature Mach. Intell. Supplement``
    - Everything else: returned unchanged.
    """
    lookup = _string_lookup(strings)
    return _Resolver(lookup).expression(value, frozenset()).text


def resolve_string_definitions(strings: dict[str, str]) -> dict[str, str]:
    """Resolve interpolation within a mapping of raw ``@string`` expressions.

    The result retains the source spelling of each definition key, while
    looking keys up case-insensitively as BibTeX requires. Cyclic references
    are left as their literal identifiers rather than causing recursion.
    """
    resolver = _Resolver(_string_lookup(strings))
    return {
        key: resolver.expression(definition, frozenset({key.lower()})).text
        for key, definition in strings.items()
    }


def _string_lookup(strings: dict[str, str]) -> dict[str, tuple[str, str]]:
    """Build BibTeX's case-insensitive string namespace.

    Source declarations intentionally override the standard month macros, the
    same way they do in BibTeX itself.
    """
    lookup = {key: (key, value) for key, value in COMMON_STRINGS.items()}
    lookup.update({key.lower(): (key, definition) for key, definition in strings.items()})
    return lookup


#: The longest text one ``#`` concatenation may expand to. Real values are far
#: shorter; the cap exists because each level of ``s1 = s0 # s0`` doubles the
#: text, so a few hundred bytes of ``@string`` definitions could otherwise
#: expand to gigabytes. A concatenation past it stays unexpanded.
_MAX_EXPANSION = 1_000_000


@dataclass(frozen=True)
class _Expansion:
    """A resolved value plus what its result depended on.

    ``touched`` names every macro the expansion looked up; ``cuts`` names the
    macros it left literal because they were already being resolved higher up;
    ``capped`` marks a value left literal because it would pass the size cap,
    which then keeps every expression built on it literal too.
    """

    text: str
    touched: frozenset[str] = frozenset()
    cuts: frozenset[str] = frozenset()
    capped: bool = False


class _Resolver:
    """Resolve BibTeX expressions, expanding each macro once.

    Without memoization, ``s1 = s0 # s0``, ``s2 = s1 # s1``, ... re-expands every
    level twice, which is exponential in the number of definitions. A memoized
    expansion is reused only where it would come out the same: it must not have
    depended on the resolution chain it was computed under, and none of the
    macros it touched may be on the current chain (those would be cut instead).
    """

    def __init__(self, lookup: dict[str, tuple[str, str]]) -> None:
        self._lookup = lookup
        self._memo: dict[str, _Expansion] = {}

    def expression(self, value: str, resolving: frozenset[str]) -> _Expansion:
        """Resolve one value expression without changing source text."""
        parts = _split_concatenation(value)
        if len(parts) <= 1:
            return self._atom(value, resolving)
        texts: list[str] = []
        touched: set[str] = set()
        cuts: set[str] = set()
        length = 0
        for part in parts:
            expansion = self._atom(part, resolving)
            touched |= expansion.touched
            cuts |= expansion.cuts
            length += len(expansion.text)
            if expansion.capped or length > _MAX_EXPANSION:
                return _Expansion(value.strip(), frozenset(touched), frozenset(cuts), True)
            texts.append(expansion.text)
        return _Expansion("".join(texts), frozenset(touched), frozenset(cuts))

    def _atom(self, value: str, resolving: frozenset[str]) -> _Expansion:
        atom = value.strip()
        unwrapped = _unwrap_delimited(atom)
        if unwrapped is not None:
            return _Expansion(unwrapped)
        if not _BARE_IDENTIFIER.fullmatch(atom):
            return _Expansion(atom)
        name = atom.lower()
        definition = self._lookup.get(name)
        if definition is None:
            return _Expansion(atom)
        if name in resolving:
            return _Expansion(atom, frozenset({name}), frozenset({name}))
        cached = self._memo.get(name)
        if cached is not None and cached.touched.isdisjoint(resolving):
            return cached
        _, expression = definition
        inner = self.expression(expression, resolving | {name})
        text = atom if inner.capped else inner.text
        expansion = _Expansion(text, inner.touched | {name}, inner.cuts - {name}, inner.capped)
        if not expansion.cuts:
            self._memo[name] = expansion
        return expansion


def _split_concatenation(value: str) -> list[str]:
    """Split a BibTeX value on top-level ``#`` operators."""
    if "#" not in value:
        return [value]
    return iter_toplevel_splits(value, separators="#")


_BRACES = re.compile(r"[{}]")


def _unwrap_delimited(value: str) -> str | None:
    """Return the content of one complete braced or quoted value, if present."""
    if len(value) < 2:
        return None
    if value[0] == '"' and value[-1] == '"':
        return value[1:-1]
    if value[0] != "{" or value[-1] != "}":
        return None

    depth = 0
    for match in _BRACES.finditer(value, 1, len(value) - 1):
        if value[match.start()] == "{":
            depth += 1
        elif depth:
            depth -= 1
        else:
            return None  # The outer value closed before the last character.
    return None if depth else value[1:-1]


def undefined_string_references(value: str, strings: dict[str, str]) -> list[str]:
    """Return undefined bare identifiers used by one BibTeX value expression.

    BibTeX treats every unquoted, unbraced identifier as a string reference.
    This includes each atom in a ``#`` concatenation.  Numeric values and
    delimited literals are not references.  The source spelling is returned so
    callers can report a useful diagnostic while lookups remain
    case-insensitive as required by BibTeX.
    """
    lookup = _string_lookup(strings)
    undefined: list[str] = []
    for part in _split_concatenation(value):
        atom = part.strip()
        if (
            _unwrap_delimited(atom) is None
            and _BARE_IDENTIFIER.fullmatch(atom)
            and atom.lower() not in lookup
        ):
            undefined.append(atom)
    return undefined


@dataclass
class MetadataBlock:
    """Structured representation of one metadata comment block.

    pynakes recognizes two structurally identical comment namespaces:
    ``@comment{jabref-meta: key:value;}`` (JabRef's own) and
    ``@comment{pynakes-meta: key:value;}`` (pynakes' superset, for settings
    JabRef cannot represent). ``namespace`` records which one this block came
    from; ``raw`` preserves the exact source comment, ``value`` is the parsed
    payload with JabRef's terminator preserved when present, and
    ``normalized_value`` is the stripped display/semantic view.
    """

    key: str
    value: str
    raw: str
    comment_index: int
    known: bool = False
    category: str = "unknown"
    namespace: str = "jabref"  # "jabref" | "pynakes"
    #: One-based source line of the ``@comment`` that declared this block, set
    #: by the parser; ``None`` for blocks constructed in memory.
    start_line: int | None = None

    @property
    def normalized_value(self) -> str:
        """Return the display/semantic value without JabRef's trailing semicolon.

        ``value`` preserves the parsed payload as stored in the metadata comment;
        this convenience view strips the terminator JabRef appends to
        ``jabref-meta`` values.
        """
        return strip_meta_terminator(self.value)

    def to_dict(self) -> dict[str, object]:
        """Serialize the block to a JSON-friendly dict."""
        return {
            "key": self.key,
            "value": self.normalized_value,
            "raw_value": self.value,
            "known": self.known,
            "category": self.category,
            "namespace": self.namespace,
        }


#: Bumped whenever an existing entry's ``key`` is reassigned, so an
#: :class:`EntryStore` can tell its key index has gone stale. Keys are renamed
#: in place (``entry.key = new``) by design, and the entry does not know which
#: store holds it, so this is the one signal every store can check cheaply.
_key_generation = 0


@dataclass
class BibEntry:
    """One bibliographic record and its preservation state.

    ``fields`` is deliberately open-ended: it holds standard BibTeX/BibLaTeX
    fields and user-defined fields alike. For parsed files, values are the
    semantic field view after BibTeX ``@string`` interpolation; the original
    field expressions remain in ``raw_content`` for round-trip writing,
    undefined-string linting, and surgical edits. ``raw_content`` is the
    original entry text used to retain formatting for untouched entries;
    mutation helpers in :mod:`pynakes.editing` keep it synchronized with
    ``fields``. ``modified`` selects writer reconstruction only when no surgical
    raw edit is available.
    """

    key: str
    type: str
    fields: dict[str, str]
    # Source expressions as written (including braces/quotes, bare macros, and
    # ``#`` concatenation). Parsed entries populate this alongside the semantic
    # ``fields`` view so layout-only formatting never has to reconstruct syntax.
    field_expressions: dict[str, str] = field(default_factory=dict)
    raw_content: str | None = None
    raw_comments: list[str] = field(default_factory=list)
    modified: bool = False
    #: One-based source line of the ``@type{key,`` declaration, set by the
    #: parser; ``None`` for entries constructed in memory.
    start_line: int | None = None

    def __setattr__(self, name: str, value: object) -> None:
        if name == "key" and "key" in self.__dict__:
            global _key_generation
            _key_generation += 1
        object.__setattr__(self, name, value)

    def resolve(self, lookup: Lookup) -> dict[str, str]:
        """Return own fields with BibLaTeX inheritance applied.

        ``lookup`` maps citation keys to entries. The returned dict is a fresh
        semantic view; inherited values are never copied into ``fields`` or
        written back to the source entry.
        """
        return resolve_entry_fields(self, lookup)

    def __repr__(self) -> str:
        """Return a debug representation of the entry."""
        field_preview = ", ".join(
            f"{k}={v[:20]}..." if len(v) > 20 else f"{k}={v}"
            for k, v in list(self.fields.items())[:3]
        )
        return (
            f"BibEntry(key={self.key!r}, type={self.type!r}, "
            f"fields={{{field_preview}{'...' if len(self.fields) >= 3 else ''}}}, "
            f"modified={self.modified})"
        )


def _index_position(index: dict[str, int | list[int]], key: str, position: int) -> None:
    """Keep a single position for unique keys and allocate a list only for duplicates."""
    earlier = index.get(key)
    if earlier is None:
        index[key] = position
    elif isinstance(earlier, int):
        index[key] = [earlier, position]
    else:
        earlier.append(position)


class EntryStore:
    """Ordered store of BibEntry objects that tolerates duplicate keys.

    Bibliography files in the wild contain duplicate citation keys, and
    detecting/repairing them is a core feature. A plain ``dict`` keyed by
    citation key cannot represent that, so this container stores entries in an
    ordered list while exposing a dict-like read API (first match wins) for
    ergonomic access. Iterate :meth:`values` to see *every* entry, including
    duplicates; use :meth:`get_all` and :meth:`duplicate_keys` to work with the
    duplicates explicitly.
    """

    def __init__(
        self,
        entries: "EntryStore | dict[str, BibEntry] | list[BibEntry] | None" = None,
    ) -> None:
        self._entries: list[BibEntry] = []
        # Positions preserve occurrence provenance for Library reads. Appends
        # extend this index; other structural edits invalidate it.
        self._index: dict[str, int | list[int]] | None = None
        self._index_generation = -1
        if entries is None:
            return
        if isinstance(entries, EntryStore):
            self._entries = list(entries._entries)
        elif isinstance(entries, dict):
            self._entries = list(entries.values())
        else:
            self._entries = list(entries)

    # --- list semantics over all entries (including duplicates) ---

    def __len__(self) -> int:
        return len(self._entries)

    def __iter__(self) -> Iterator[str]:
        """Iterate citation keys in order (dict-like; duplicates repeat)."""
        return (entry.key for entry in self._entries)

    def keys(self) -> list[str]:
        """Return all citation keys in order (duplicates included)."""
        return [entry.key for entry in self._entries]

    def values(self) -> list[BibEntry]:
        """Return all entries in order (duplicates included)."""
        return self._entries

    def items(self) -> list[tuple[str, BibEntry]]:
        """Return ``(key, entry)`` pairs in order (duplicates included)."""
        return [(entry.key, entry) for entry in self._entries]

    # --- dict-like access (first match wins) ---

    def _key_index(self) -> dict[str, int | list[int]]:
        """Build once on first use and rebuild after a key or order change."""
        if self._index is None or self._index_generation != _key_generation:
            index: dict[str, int | list[int]] = {}
            for position, entry in enumerate(self._entries):
                _index_position(index, entry.key, position)
            self._index = index
            self._index_generation = _key_generation
        return self._index

    def _positions(self, key: str) -> Sequence[int]:
        """Borrow all positions for a key in source order until the next edit."""
        positions = self._key_index().get(key)
        if positions is None:
            return ()
        return (positions,) if isinstance(positions, int) else positions

    def __contains__(self, key: str) -> bool:
        return key in self._key_index()

    def __getitem__(self, key: str) -> BibEntry:
        matches = self._positions(key)
        if not matches:
            raise KeyError(key)
        return self._entries[matches[0]]

    def __setitem__(self, key: str, entry: BibEntry) -> None:
        """Replace the first entry with ``key``, or append if none exists."""
        matches = self._positions(key)
        if matches:
            self._entries[matches[0]] = entry
            self._index = None
        else:
            self.add(entry)

    def get(self, key: str, default: BibEntry | None = None) -> BibEntry | None:
        """Return the first entry with ``key``, or ``default``."""
        matches = self._positions(key)
        return self._entries[matches[0]] if matches else default

    # --- duplicate-aware helpers ---

    def add(self, entry: BibEntry) -> None:
        """Append an entry, preserving any existing entry with the same key."""
        self._entries.append(entry)
        if self._index is not None:
            # Appending keeps every key's list in store order, so the index
            # stays valid; rebuilding it here would make a loop of adds quadratic.
            _index_position(self._index, entry.key, len(self._entries) - 1)

    def remove(self, entry: BibEntry) -> None:
        """Remove one entry object from the store."""
        self._entries.remove(entry)
        self._index = None

    def reorder(
        self, key: "Callable[[BibEntry], SupportsRichComparison]", *, reverse: bool = False
    ) -> None:
        """Stably reorder entries in place by ``key`` (duplicates preserved).

        A thin wrapper over ``list.sort`` so callers reorder the store without
        reaching into its backing list. Stable, so successive calls compose into
        a multi-criterion sort from least- to most-significant key.
        """
        self._entries.sort(key=key, reverse=reverse)
        self._index = None

    def set_order(self, entries: Iterable[BibEntry]) -> None:
        """Replace the order with exactly *entries*, preserving object identity.

        The supplied sequence must contain every current entry exactly once.
        This validation keeps duplicate-key libraries safe while giving
        operations a public alternative to mutating the backing list.
        """
        ordered = list(entries)
        if len(ordered) != len(self._entries) or {id(e) for e in ordered} != {
            id(e) for e in self._entries
        }:
            raise ValueError("new entry order must contain every existing entry exactly once")
        self._entries = ordered
        self._index = None

    def get_all(self, key: str) -> list[BibEntry]:
        """Return every entry with the given citation key, in order."""
        return [self._entries[i] for i in self._positions(key)]

    def duplicate_keys(self) -> dict[str, int]:
        """Return ``{key: count}`` for keys that appear more than once."""
        return {key: len(pos) for key, pos in self._key_index().items() if isinstance(pos, list)}

    def duplicate_key_instances(self) -> dict[str, list[int]]:
        """Return ``{key: [indices]}`` for keys that appear more than once.

        Each index is the 0-based position in the store, allowing callers to
        report which physical entry a message refers to.
        """
        return {key: pos.copy() for key, pos in self._key_index().items() if isinstance(pos, list)}

    def to_dict(self) -> dict[str, dict]:
        """Serialize to a JSON-friendly dict keyed by citation key.

        Duplicate keys collapse to the last occurrence; use this for display
        and structured output, not as a lossless representation.
        """
        return {
            entry.key: {
                "key": entry.key,
                "type": entry.type,
                "fields": dict(entry.fields),
                "raw_content": entry.raw_content,
                "raw_comments": list(entry.raw_comments),
                "modified": entry.modified,
            }
            for entry in self._entries
        }

    def __repr__(self) -> str:
        dupes = self.duplicate_keys()
        suffix = f", duplicates={dupes}" if dupes else ""
        return f"EntryStore({len(self._entries)} entries{suffix})"


def _metadata_blocks_to_dict(blocks: list[MetadataBlock]) -> dict[str, str]:
    result: dict[str, str] = {}
    for block in blocks:
        result[block.key] = block.value
    return result


def _init_metadata_blocks(
    blocks: list[MetadataBlock] | None,
    metadata: dict[str, str] | None,
    namespace: str,
) -> list[MetadataBlock]:
    if blocks is not None:
        return list(blocks)
    if not metadata:
        return []
    return [
        MetadataBlock(
            key=key,
            value=value,
            raw="",
            comment_index=-1,
            namespace=namespace,
        )
        for key, value in metadata.items()
    ]


@dataclass(init=False)
class BibFile:
    """The complete in-memory representation of one ``.bib`` file.

    A ``BibFile`` is a semantic view plus the preservation data needed to write
    it back safely. ``entries`` is an :class:`EntryStore`, so duplicate keys
    remain representable; top-level declarations and comments are retained in
    their own lists. Metadata block lists are the source of truth; flat metadata
    mappings are derived compatibility views. Encoding and line-ending metadata
    let I/O reproduce the source file's representation.
    """

    entries: EntryStore = field(default_factory=EntryStore)
    strings: dict[str, str] = field(default_factory=dict)
    raw_strings: list[str] = field(default_factory=list)
    preamble: list[str] = field(default_factory=list)
    raw_comments: list[str] = field(default_factory=list)
    # ``jabref_metadata_blocks`` holds the JabRef namespace only
    # (back-compatible). ``pynakes_metadata_blocks`` holds pynakes' superset
    # namespace. Use the derived ``metadata`` property for the effective merged
    # view that consumers read.
    jabref_metadata_blocks: list[MetadataBlock] = field(default_factory=list)
    pynakes_metadata_blocks: list[MetadataBlock] = field(default_factory=list)
    encoding: str = "utf-8"
    line_ending: str = "\n"
    # Ordered top-level source layout, for byte-faithful whole-file round-trips.
    # Each segment is ``(gap_before, kind, ref)``: ``kind`` is ``"comment"``,
    # ``"string"``, or ``"preamble"`` (``ref`` indexes the matching list),
    # ``"entry"`` (``ref`` is the :class:`BibEntry`), or ``"raw"`` (``ref`` is
    # verbatim source text). ``source_trailing`` is the text after the last
    # block. Both are empty for in-memory libraries, in which case the writer
    # falls back to emitting blocks in canonical category order.
    source_layout: list[tuple[str, str, object]] = field(default_factory=list)
    source_trailing: str = ""

    def __init__(
        self,
        entries: EntryStore | dict[str, BibEntry] | list[BibEntry] | None = None,
        strings: dict[str, str] | None = None,
        raw_strings: list[str] | None = None,
        preamble: list[str] | None = None,
        raw_comments: list[str] | None = None,
        jabref_metadata: dict[str, str] | None = None,
        jabref_metadata_blocks: list[MetadataBlock] | None = None,
        pynakes_metadata: dict[str, str] | None = None,
        pynakes_metadata_blocks: list[MetadataBlock] | None = None,
        encoding: str = "utf-8",
        line_ending: str = "\n",
        source_layout: list | None = None,
        source_trailing: str = "",
    ) -> None:
        # Allow constructing from a dict or list for ergonomics/back-compat.
        if not isinstance(entries, EntryStore):
            self.entries = EntryStore(entries)
        else:
            self.entries = entries
        self.strings = dict(strings or {})
        self.raw_strings = list(raw_strings or [])
        self.preamble = list(preamble or [])
        self.raw_comments = list(raw_comments or [])
        self.jabref_metadata_blocks = _init_metadata_blocks(
            jabref_metadata_blocks, jabref_metadata, "jabref"
        )
        self.pynakes_metadata_blocks = _init_metadata_blocks(
            pynakes_metadata_blocks, pynakes_metadata, "pynakes"
        )
        self.encoding = encoding
        self.line_ending = line_ending
        self.source_layout = list(source_layout or [])
        self.source_trailing = source_trailing
        # Comments attached to entries, carried as text by a derived library that
        # has no source layout to read them from; see pynakes._entry_comments.
        self._entry_comments: dict[int, tuple[str, ...]] = {}

    @property
    def jabref_metadata(self) -> dict[str, str]:
        """Flat JabRef metadata view derived from ``jabref_metadata_blocks``."""
        return _metadata_blocks_to_dict(self.jabref_metadata_blocks)

    @property
    def pynakes_metadata(self) -> dict[str, str]:
        """Flat pynakes metadata view derived from ``pynakes_metadata_blocks``."""
        return _metadata_blocks_to_dict(self.pynakes_metadata_blocks)

    @property
    def metadata(self) -> dict[str, str]:
        """Effective merged metadata; ``pynakes-meta`` overrides ``jabref-meta``.

        This is the view operations (``lint``, ``normalize``, key generation)
        should read: pynakes settings take precedence as the authoritative
        namespace, while JabRef-native keys remain visible. The returned mapping
        is derived and should not be mutated; use :func:`pynakes.metadata.set_metadata`
        for updates.
        """
        return {**self.jabref_metadata, **self.pynakes_metadata}

    @property
    def metadata_blocks(self) -> list[MetadataBlock]:
        """All metadata blocks, both namespaces, in source order."""
        return sorted(
            [*self.jabref_metadata_blocks, *self.pynakes_metadata_blocks],
            key=lambda block: block.comment_index,
        )

    def resolve(self, entry: BibEntry) -> dict[str, str]:
        """Return *entry*'s fields with BibLaTeX inheritance applied."""
        return entry.resolve(self.entries.get)

    def resolved_fields(self, entry: BibEntry | str) -> dict[str, str]:
        """Return *entry*'s fields with BibLaTeX inheritance applied.

        Applies the ``xdata`` and ``crossref`` inheritance contract defined in
        :mod:`pynakes.inheritance` (``xref`` and sets are opaque). Inherited
        values are a read-only semantic view: they are never copied into
        ``BibEntry.fields`` and therefore never written into a child record. An
        entry's own fields take precedence. Missing parents and cyclic
        references are tolerated.
        """
        target = self.entries.get(entry) if isinstance(entry, str) else entry
        if target is None:
            return {}
        return self.resolve(target)

    def derive(self, entries: Iterable[BibEntry]) -> "BibFile":
        """Return a new library with this library's top-level data and ``entries``.

        Subsets and partitions keep string definitions, preamble, comments,
        metadata, encoding, and line-ending preferences, but intentionally drop
        the original source layout because the entry set has changed. A comment
        attached directly above an entry stays with that entry: it is kept only
        if the entry is, and is written directly above it.
        """
        from pynakes._entry_comments import detach_into

        derived = BibFile(
            entries=EntryStore(list(entries)),
            strings=dict(self.strings),
            raw_strings=list(self.raw_strings),
            preamble=list(self.preamble),
            raw_comments=list(self.raw_comments),
            jabref_metadata_blocks=list(self.jabref_metadata_blocks),
            pynakes_metadata_blocks=list(self.pynakes_metadata_blocks),
            encoding=self.encoding,
            line_ending=self.line_ending,
        )
        detach_into(self, derived)
        return derived

    def to_dict(self) -> dict[str, object]:
        """Serialize the bib file to a JSON-friendly dict."""
        return {
            "entries": self.entries.to_dict(),
            "strings": dict(self.strings),
            "raw_strings": list(self.raw_strings),
            "preamble": list(self.preamble),
            "raw_comments": list(self.raw_comments),
            "jabref_metadata": dict(self.jabref_metadata),
            "jabref_metadata_blocks": [block.to_dict() for block in self.jabref_metadata_blocks],
            "pynakes_metadata": dict(self.pynakes_metadata),
            "pynakes_metadata_blocks": [block.to_dict() for block in self.pynakes_metadata_blocks],
            "encoding": self.encoding,
            "line_ending": self.line_ending,
        }

    def __repr__(self) -> str:
        """Return a debug representation of the bib file."""
        return (
            f"BibFile(entries={len(self.entries)}, "
            f"strings={len(self.strings)}, "
            f"preamble={len(self.preamble)}, "
            f"encoding={self.encoding!r}, "
            f"line_ending={self.line_ending!r})"
        )


QueryFilter = Callable[[BibEntry], bool] | None
