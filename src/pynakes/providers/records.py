"""Provider-neutral records shared by reference import backends.

"Provider-neutral" is not "format-neutral": a record's field values are
declared ready for the target BibTeX/BibLaTeX dialect, and
:class:`ReferenceMetadata` enforces that where a provider's own spelling would
break it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from pynakes._calendar import MONTH_ABBR_TO_NAME, MONTH_NUM_TO_ABBR, month_name_to_int
from pynakes._invisible import strip_invisible
from pynakes._markup import TITLE_LIKE_FIELDS, markup_to_latex
from pynakes._text_utils import check_balanced_braces
from pynakes.formatters._pages import normalize_page_numbers

# A bare BibTeX identifier: a string-macro reference rather than a delimited
# literal or a number.
_BARE_MACRO_RE = re.compile(r"^[A-Za-z][\w.:+/-]*$")


@dataclass
class ReferenceMetadata:
    """Normalized metadata returned by an import provider.

    Provider clients translate their native response format into this record.
    ``fields`` contains semantic BibTeX/BibLaTeX field values ready for the
    target dialect, while ``identifiers`` keeps canonical identifier evidence
    available to duplicate detection and cross-provider comparison. The record is
    deliberately independent of :class:`~pynakes.model.BibEntry`: citation-key
    assignment and library mutation remain importer responsibilities.

    Because ``fields`` is declared ready for the target dialect, a provider
    spelling that the dialect cannot carry is a broken invariant rather than a
    value to pass along, and :meth:`__post_init__` repairs it. Doing that here
    is what covers every route: most providers build their record through
    :func:`~pynakes.providers._common.repository_metadata`, four construct one
    directly, and :func:`~pynakes.integrity.enrich_library` reads a supplement
    record's fields without ever rendering it to a
    :class:`~pynakes.model.BibEntry`.
    """

    provider: str
    entry_type: str
    fields: dict[str, str] = field(default_factory=dict)
    field_expressions: dict[str, str] = field(default_factory=dict)
    identifiers: dict[str, str] = field(default_factory=dict)
    provider_key: str | None = None

    def __post_init__(self) -> None:
        """Normalize field and identifier names, drop invisible characters, repair page ranges."""
        self.provider = self.provider.strip()
        self.entry_type = self.entry_type.strip().lower()
        # Providers occasionally deposit characters that render as nothing (a
        # byte-order mark inside a title); they never belong in a field.
        self.fields = {name.strip(): strip_invisible(value) for name, value in self.fields.items()}
        self.field_expressions = {
            name.strip(): strip_invisible(value) for name, value in self.field_expressions.items()
        }
        self.identifiers = {name.strip().lower(): value for name, value in self.identifiers.items()}
        for name, value in self.fields.items():
            check_balanced_braces(f"Provider field {name!r}", value)
        self._normalize_pages()
        self._normalize_month()
        self._convert_title_markup()

    def _normalize_month(self) -> None:
        """Rewrite a bare month that is not a standard BibTeX macro.

        BibTeX predefines only ``jan`` through ``dec``. Crossref's BibTeX
        renders ``month=July`` unbraced, which BibTeX reads as an undefined
        string and ``lint`` rejects. A bare month name becomes its macro
        (``jul``); a bare word that names no month is braced as a literal.
        Delimited literals and numbers are already valid and are left alone.
        Repairing it here covers every provider and the ``enrich`` route.
        """
        expression = self.field_expressions.get("month")
        if expression is None or not _BARE_MACRO_RE.match(expression.strip()):
            return
        token = expression.strip()
        if token.lower() == "sept":
            number: int | None = 9
        else:
            number = month_name_to_int(token)
        if number is None:
            self.field_expressions["month"] = f"{{{self.fields.get('month', token)}}}"
            return
        macro = MONTH_NUM_TO_ABBR[f"{number:02d}"]
        self.field_expressions["month"] = macro
        self.fields["month"] = MONTH_ABBR_TO_NAME[macro]

    def _convert_title_markup(self) -> None:
        """Convert MathML/JATS/HTML markup in title-like fields to LaTeX.

        Publishers deposit titles with their structure (APS sends
        ``<mml:math>`` MathML for ``RuO2``, others ``<i>``), and DOI content
        negotiation passes it through verbatim. Converting here, like the page
        repair above, covers every import, ``--fetch`` and ``enrich`` route.
        """
        for name, value in list(self.fields.items()):
            if name.lower() not in TITLE_LIKE_FIELDS:
                continue
            converted = markup_to_latex(value)
            if converted != value:
                self.fields[name] = converted
                self.field_expressions[name] = f"{{{converted}}}"

    def _normalize_pages(self) -> None:
        """Rewrite an en/em-dash page range to BibTeX's ``start--end``.

        Providers hand back ranges punctuated with U+2013 (Crossref renders
        ``3--56`` as ``3–56``, and so do several of the repository APIs). The
        character survives UTF-8 plus ``inputenc`` but breaks under 8-bit
        ``bibtex`` with some styles, and it is visually near-identical to a
        hyphen, so it passes review and propagates once imported. Repairing it
        here rather than in one provider covers every import, ``--fetch`` and
        ``enrich`` route at once, costs no extra request, and stays offline and
        deterministic. :func:`~pynakes.formatters.normalize_page_numbers` leaves
        anything that is not a simple range alone, so an article number or a
        ``7,41,73--97`` list passes through untouched.
        """
        value = self.fields.get("pages", "")
        if not value:
            return
        normalized = normalize_page_numbers(value)
        if normalized != value:
            self.fields["pages"] = normalized
            self.field_expressions["pages"] = f"{{{normalized}}}"

    def identifier(self, kind: str) -> str | None:
        """Return one canonical identifier, if the provider supplied it."""
        return self.identifiers.get(kind.lower())

    def to_dict(self) -> dict[str, object]:
        """Return a JSON-friendly representation for diagnostics and tests."""
        return {
            "provider": self.provider,
            "entry_type": self.entry_type,
            "fields": dict(self.fields),
            "field_expressions": dict(self.field_expressions),
            "identifiers": dict(self.identifiers),
            "provider_key": self.provider_key,
        }
