"""A lint finding and the severity and category axes that classify it.

Public through :mod:`pynakes.lint`, which re-exports every name here.
"""

from dataclasses import dataclass
from typing import Literal

LintSeverity = Literal["error", "warning", "info"]


LintCategory = Literal["correctness", "content", "formatting", "consistency", "profile"]


SEVERITIES: tuple[LintSeverity, ...] = ("error", "warning", "info")


# Which command resolves a category, or ``None`` when a human must decide.
CATEGORY_FIXERS: dict[LintCategory, str | None] = {
    "correctness": None,
    "content": "normalize",
    "formatting": "format",
    "consistency": None,
    "profile": None,
}


# Every finding belongs to exactly one category. ``correctness`` findings are
# structural problems no command can safely resolve; ``content`` and ``formatting``
# findings name the command that fixes them; ``consistency`` findings are
# heuristic observations, not defects.
ISSUE_CATEGORIES: dict[str, LintCategory] = {
    "duplicate_field": "correctness",
    "duplicate_key": "correctness",
    "empty_key": "correctness",
    "missing_required_field": "correctness",
    "missing_reference_target": "correctness",
    "group_cycle": "correctness",
    "undefined_string_reference": "correctness",
    "no_entries": "correctness",
    "citation_key_pattern_mismatch": "content",
    "journal_style_mismatch": "content",
    "malformed_doi": "content",
    "malformed_groups": "content",
    "nonstandard_page_range": "content",
    "title_capitalization_unprotected": "content",
    "title_all_caps": "consistency",
    "author_all_caps": "content",
    "title_markup": "content",
    "invisible_character": "content",
    "unknown_journal": "content",
    "unsupported_citation_key_pattern": "content",
    "noncanonical_entry_type_case": "formatting",
    "noncanonical_field_name_case": "formatting",
    "inconsistent_field": "consistency",
    "missing_doi": "consistency",
    "invalid_profile_setting": "profile",
    "missing_profile_required_field": "profile",
    "unknown_metadata_key": "correctness",
    "invalid_metadata_value": "correctness",
    "duplicate_metadata_block": "correctness",
    "missing_tex_source": "correctness",
    "invalid_entry_directive": "correctness",
    "unused_entry_directive": "correctness",
}


# Findings whose ``key`` names a metadata setting or an on-disk file rather
# than a citation key: no entry-line lookup or per-entry directive applies.
NON_ENTRY_ISSUE_TYPES = frozenset(
    {
        "unknown_metadata_key",
        "invalid_metadata_value",
        "duplicate_metadata_block",
        "missing_tex_source",
        "group_cycle",
    }
)


# Names ``lint --ignore`` and the ``lint-ignore`` setting accept: a finding type
# or a whole category. The two sets never share a name.
IGNORABLE_NAMES: frozenset[str] = frozenset(ISSUE_CATEGORIES) | frozenset(CATEGORY_FIXERS)


def unknown_issue_types(names: tuple[str, ...] | list[str]) -> list[str]:
    """Return the entries of ``names`` that are not finding types."""
    return [name for name in names if name not in ISSUE_CATEGORIES]


def unknown_ignore_names(names: tuple[str, ...] | list[str]) -> list[str]:
    """Return the entries of ``names`` that are neither a finding type nor a category."""
    return [name for name in names if name not in IGNORABLE_NAMES]


def issue_category(issue_type: str) -> LintCategory:
    """Return the category of ``issue_type``.

    Unmapped types fall back to ``correctness`` so a new check is never silently
    treated as advisory; ``tests/test_lint.py`` asserts the mapping is complete.
    """
    return ISSUE_CATEGORIES.get(issue_type, "correctness")


@dataclass
class LintIssue:
    """A single validation finding."""

    type: str
    severity: LintSeverity
    message: str
    key: str | None = None
    field: str | None = None
    #: One-based source line of the finding's entry or metadata block, when the
    #: library was parsed from text and the check could locate it; ``None``
    #: otherwise (file-level findings, in-memory libraries).
    line: int | None = None
    #: For ``duplicate_key``: the zero-based positions, among the library's
    #: entries, of every entry sharing the key. ``None`` for other findings.
    instances: list[int] | None = None

    @property
    def category(self) -> LintCategory:
        """Return which kind of problem this finding is."""
        return issue_category(self.type)

    def is_ignored(self, ignores: frozenset[str] | set[str]) -> bool:
        """Return whether ``ignores`` names this finding's type or category."""
        return self.type in ignores or self.category in ignores

    @property
    def fixer(self) -> str | None:
        """Return the command that resolves this finding, if any."""
        if self.type == "author_all_caps":
            return None  # recasing names needs human judgment
        if self.type == "unknown_journal":
            # normalize consults the same tables and leaves an unknown title
            # unchanged; only a mapping someone adds resolves it.
            return None
        return CATEGORY_FIXERS[self.category]

    def to_dict(self) -> dict[str, object]:
        """Serialize the finding to a JSON-friendly dict for CLI output."""
        described: dict[str, object] = {
            "type": self.type,
            "severity": self.severity,
            "category": self.category,
            "fixer": self.fixer,
            "message": self.message,
            "key": self.key,
            "field": self.field,
            "line": self.line,
        }
        if self.instances is not None:
            described["instances"] = list(self.instances)
        return described
