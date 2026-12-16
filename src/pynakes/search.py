"""Read-only search over entries in a parsed bibliography.

Search is term-based: whitespace-separated terms are ANDed, a bare ``OR``
between terms makes them alternatives, quoted phrases stay together, and a
``field:`` prefix scopes a term. Matching is exact (substring)
by default and optionally fuzzy, and every hit is explained — which field, which
term, exact or fuzzy, how strongly, and the surrounding text. Entry *selection*
is a separate concern handled by the shared ``--where`` grammar in
:mod:`pynakes.query`, which this module accepts as a filter.
"""

from __future__ import annotations

import heapq
import shlex
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass

from pynakes._text_utils import find_field_name
from pynakes.model import BibEntry, BibFile
from pynakes.query import FUZZY_THRESHOLD, fuzzy_score


@dataclass(frozen=True)
class SearchTerm:
    """One compiled search term.

    ``field`` is ``None`` for whole-entry text search, or a lower-case field
    name. The special field names ``key`` and ``type`` target the citation key
    and entry type.
    """

    value: str
    field: str | None = None


@dataclass(frozen=True)
class FieldMatch:
    """Why one field of an entry matched: which term hit it, how, and how well.

    ``kind`` is ``"exact"`` for a substring hit and ``"fuzzy"`` for a
    similarity hit; ``score`` is 1.0 for exact matches and the normalized
    similarity (see :func:`pynakes.query.fuzzy_score`) otherwise. ``excerpt``
    is the surrounding text, so a caller can show *what* matched without
    re-searching the value.
    """

    field: str
    term: str
    kind: str
    score: float
    excerpt: str

    def to_dict(self) -> dict[str, object]:
        """Serialize the field match to a JSON-friendly dict."""
        return {
            "field": self.field,
            "term": self.term,
            "kind": self.kind,
            "score": round(self.score, 4),
            "excerpt": self.excerpt,
        }


@dataclass(frozen=True)
class SearchResult:
    """One entry matched by :func:`search_entries`.

    ``matched_fields`` names the fields that matched, in first-hit order;
    ``matches`` explains each hit individually, and ``score`` is the weakest
    clause score (every clause must match, so the weakest one bounds the result).
    """

    key: str
    type: str
    matched_fields: list[str]
    fields: dict[str, str]
    matches: tuple[FieldMatch, ...] = ()
    score: float = 1.0

    def to_dict(self) -> dict[str, object]:
        """Serialize the match to a JSON-friendly dict."""
        return {
            "key": self.key,
            "type": self.type,
            "matched_fields": self.matched_fields,
            "fields": dict(self.fields),
            "score": round(self.score, 4),
            "matches": [match.to_dict() for match in self.matches],
        }


#: Relevance tiers for ranked searches, strongest first. A result's rank
#: is the best (lowest) tier among its ``matched_fields``; fields not listed
#: fall in the middle tier, below ``author`` and above the weak free-text
#: fields ``groups``/``abstract``.
_STRONG_FIELD_TIERS = ("key", "title", "author")
_WEAK_FIELDS = frozenset({"groups", "abstract"})
_DEFAULT_TIER = len(_STRONG_FIELD_TIERS)
_WEAK_TIER = _DEFAULT_TIER + 1


def _field_tier(field: str) -> int:
    if field in _STRONG_FIELD_TIERS:
        return _STRONG_FIELD_TIERS.index(field)
    if field in _WEAK_FIELDS:
        return _WEAK_TIER
    return _DEFAULT_TIER


#: One AND-ed part of a query: the entry matches it when any alternative matches.
SearchClause = tuple[SearchTerm, ...]


def parse_search_query(query: str) -> list[SearchClause]:
    """Parse a free-text search query into AND-ed clauses of alternatives.

    Terms are whitespace-separated and ANDed. A bare upper-case ``OR`` between
    two terms makes them alternatives, and it binds tighter than the implicit
    AND: ``quantum Newton OR Leibniz`` is ``quantum`` and (``Newton`` or
    ``Leibniz``). A bare ``AND`` is accepted as the explicit form of the
    default. Lower-case ``or`` and ``and`` stay ordinary words, since titles
    contain them; matching ignores case, so they also find the capitalized
    words. Quoted phrases stay together. Prefix a term with ``field:`` to
    search only that field, for example ``title:learning`` or
    ``author:"Jane Example"``. The prefixes ``key:`` and ``type:`` target
    citation keys and entry types. Escapes and quote handling follow
    shell-like :mod:`shlex` rules.

    Raises:
        ValueError: if the query is empty, has malformed quoting, or has an
            ``OR``/``AND`` without a term on each side.
    """
    try:
        parts = shlex.split(query)
    except ValueError as exc:
        raise ValueError(f"Invalid search query: {exc}") from exc
    if not parts:
        raise ValueError("Search query must not be empty")

    clauses: list[list[SearchTerm]] = []
    pending: str | None = None
    for part in parts:
        if part in _OPERATORS:
            if pending is not None or not clauses:
                raise ValueError(f"Invalid search query: {part} needs a term on each side")
            pending = part
            continue
        field, sep, value = part.partition(":")
        term = (
            SearchTerm(value=value, field=field.lower())
            if sep and field and value
            else SearchTerm(value=part)
        )
        if pending == "OR":
            clauses[-1].append(term)
        else:
            clauses.append([term])
        pending = None
    if pending is not None:
        raise ValueError(f"Invalid search query: {pending} needs a term on each side")
    return [tuple(clause) for clause in clauses]


_OPERATORS = frozenset({"OR", "AND"})


def search_entries(
    lib: BibFile,
    query: str,
    *,
    fields: Iterable[str] | None = None,
    search_in: Iterable[str] | None = None,
    extra_fields: Iterable[str] | None = None,
    where: Callable[[BibEntry], bool] | None = None,
    case_sensitive: bool = False,
    fuzzy: bool = False,
    limit: int | None = None,
    rank: bool = True,
) -> list[SearchResult]:
    """Return entries whose searchable text matches every query clause.

    Free terms search the citation key, entry type, and stored fields. Fielded
    terms search only their target. ``search_in`` restricts the stored fields
    free terms search, and every result still reports all its stored fields;
    ``key`` and ``type`` remain searchable. ``fields`` is the older form that
    restricts both the fields searched and the fields reported; pass one or
    the other.
    ``extra_fields`` names fields reported in every result regardless of that
    restriction, so a caller can display a field — an abstract, say — without
    widening what the query searches.

    An empty ``query`` selects by predicate alone: every entry accepted by
    ``where`` is returned, with no matched fields and no match explanations,
    in file order. This is the read-only path for the selector grammar —
    "which entries have no DOI" is a question about a set, not a text match —
    and it requires ``where``, since an empty query with no predicate would
    match the whole library and is rejected.

    With ``fuzzy=True`` a term that has no substring hit still matches a field
    whose normalized similarity reaches :data:`pynakes.query.FUZZY_THRESHOLD`,
    which finds misspelled and inflected titles. Every match — exact or fuzzy —
    is explained in :attr:`SearchResult.matches`.

    By default (``rank=True``) matches are ordered by relevance — the
    strongest matched field wins, in the order key > title > author > other
    fields > groups/abstract, then the stronger match score — with remaining
    ties broken by file order. Pass ``rank=False`` to keep the raw file order
    instead (also lets ``limit`` short-circuit the scan once enough matches are
    found).
    """
    hits, _ = _search_page(
        [lib],
        query,
        fields=fields,
        search_in=search_in,
        extra_fields=extra_fields,
        where=where,
        case_sensitive=case_sensitive,
        fuzzy=fuzzy,
        limit=limit,
        rank=rank,
        count_all=False,
    )
    return [result for _, _, result in hits]


type _Match = tuple[list[str], tuple[FieldMatch, ...], float]
type _Candidate = tuple[tuple[int, float], int, int, BibEntry, _Match | None]


def _search_page(
    libraries: Iterable[BibFile],
    query: str,
    *,
    fields: Iterable[str] | None = None,
    search_in: Iterable[str] | None = None,
    extra_fields: Iterable[str] | None = None,
    where: Callable[[BibEntry], bool] | None = None,
    case_sensitive: bool = False,
    fuzzy: bool = False,
    limit: int | None = None,
    rank: bool = True,
    offset: int = 0,
    count_all: bool = True,
) -> tuple[list[tuple[int, int, SearchResult]], int]:
    """Return member and entry positions with each result, plus the match count.

    Library and CLI reads need the exact match count even for an empty page.
    Plain search_entries can stop early for unranked requests.
    """
    if limit is not None and limit < 0:
        raise ValueError("Search limit must be non-negative")

    # An empty query is a predicate-only selection; on its own it would match
    # every entry, so it is only meaningful together with ``where``.
    clauses = parse_search_query(query) if query.strip() else []
    if not clauses and where is None:
        raise ValueError("Search needs a query or a where predicate")
    # Relevance ranking compares matched fields, so it has no meaning without
    # query terms: a predicate-only selection is always returned in file order.
    rank = rank and bool(clauses)

    if fields is not None and search_in is not None:
        raise ValueError("Pass fields or search_in, not both")
    field_filter = {name.lower() for name in fields} if fields is not None else None
    match_filter = {name.lower() for name in search_in} if search_in is not None else field_filter
    always = {name.lower() for name in extra_fields or ()}
    if limit == 0 and not count_all:
        return [], 0
    total = 0
    # Substring hits all score 1. For a bounded page, defer explanations
    # and copying field dictionaries until we know which occurrences won.
    exact = limit is not None and not fuzzy and bool(clauses)
    needles = (
        [
            [
                (term.field, term.value if case_sensitive else term.value.casefold())
                for term in clause
            ]
            for clause in clauses
        ]
        if exact
        else []
    )

    def candidates() -> Iterator[_Candidate]:
        nonlocal total
        for member, lib in enumerate(libraries):
            for index, entry in enumerate(lib.entries.values()):
                if where is not None and not where(entry):
                    continue
                match = None
                if exact:
                    tier = _exact_tier(entry, needles, match_filter, case_sensitive)
                    if tier is None:
                        continue
                    score = 1.0
                elif clauses:
                    match = _match_entry(entry, clauses, match_filter, case_sensitive, fuzzy)
                    if match is None:
                        continue
                    tier = min(map(_field_tier, match[0]))
                    score = match[2]
                else:
                    tier, score = _DEFAULT_TIER, 0.0
                    match = ([], (), score)
                total += 1
                yield (tier, -score), member, index, entry, match
                if not count_all and not rank and total == limit:
                    return

    if not rank or limit == 0:
        selected = [
            item
            for i, item in enumerate(candidates())
            if i >= offset and (limit is None or i < offset + limit)
        ]
    elif limit is None:
        selected = sorted(candidates(), key=lambda item: item[0])[offset:]
    else:
        # nsmallest is stable, including ties crossing member boundaries.
        selected = heapq.nsmallest(offset + limit, candidates(), key=lambda item: item[0])[offset:]

    results = []
    for _, member, index, entry, match in selected:
        if match is None:
            match = _match_entry(entry, clauses, match_filter, case_sensitive, fuzzy)
            assert match is not None
        matched_fields, matches, score = match
        result = SearchResult(
            entry.key,
            entry.type,
            matched_fields,
            _output_fields(entry, field_filter, always),
            matches,
            score,
        )
        results.append((member, index, result))
    return results, total


def _exact_tier(
    entry: BibEntry,
    needles: list[list[tuple[str | None, str]]],
    field_filter: set[str] | None,
    case_sensitive: bool,
) -> int | None:
    """Find the strongest field across all clauses, requiring a hit in each."""
    best = _WEAK_TIER
    for clause in needles:
        found = False
        for field, needle in clause:
            for name, value in _candidate_values(entry, field, field_filter):
                if needle in (value if case_sensitive else value.casefold()):
                    best = min(best, _field_tier(name))
                    found = True
        if not found:
            return None
    return best


def _output_fields(
    entry: BibEntry, field_filter: set[str] | None, always: Iterable[str] = ()
) -> dict[str, str]:
    if field_filter is None:
        return dict(entry.fields)
    reported = field_filter.union(always)
    return {name: value for name, value in entry.fields.items() if name.lower() in reported}


def _match_entry(
    entry: BibEntry,
    clauses: list[SearchClause],
    field_filter: set[str] | None,
    case_sensitive: bool,
    fuzzy: bool,
) -> tuple[list[str], tuple[FieldMatch, ...], float] | None:
    """Return the matched fields, their explanations, and the weakest clause score.

    Every clause must match; within a clause, every alternative that matches is
    explained, and the clause scores its strongest hit.
    """
    matched: list[str] = []
    explanations: list[FieldMatch] = []
    score = 1.0
    for clause in clauses:
        hits = [
            hit
            for term in clause
            for hit in _term_matches(entry, term, field_filter, case_sensitive, fuzzy)
        ]
        if not hits:
            return None
        score = min(score, max(hit.score for hit in hits))
        explanations.extend(hits)
        for hit in hits:
            if hit.field not in matched:
                matched.append(hit.field)
    return matched, tuple(explanations), score


def _term_matches(
    entry: BibEntry,
    term: SearchTerm,
    field_filter: set[str] | None,
    case_sensitive: bool,
    fuzzy: bool,
) -> list[FieldMatch]:
    hits: list[FieldMatch] = []
    for field, value in _candidate_values(entry, term.field, field_filter):
        position = _find(value, term.value, case_sensitive=case_sensitive)
        if position is not None:
            hits.append(
                FieldMatch(
                    field=field,
                    term=term.value,
                    kind="exact",
                    score=1.0,
                    excerpt=_excerpt(value, position, position + len(term.value)),
                )
            )
            continue
        if not fuzzy:
            continue
        score = fuzzy_score(value, term.value)
        if score >= FUZZY_THRESHOLD:
            hits.append(
                FieldMatch(
                    field=field,
                    term=term.value,
                    kind="fuzzy",
                    score=score,
                    excerpt=_excerpt(value, 0, len(value)),
                )
            )
    return hits


def _candidate_values(
    entry: BibEntry, field: str | None, field_filter: set[str] | None
) -> list[tuple[str, str]]:
    if field == "key":
        return [("key", entry.key)]
    if field == "type":
        return [("type", entry.type)]
    if field is not None:
        normalized = field.lower()
        if field_filter is not None and normalized not in field_filter:
            return []
        stored = find_field_name(entry.fields, normalized)
        return [(normalized, entry.fields[stored])] if stored is not None else []

    values = [("key", entry.key), ("type", entry.type)]
    values.extend(
        (name, value)
        for name, value in entry.fields.items()
        if field_filter is None or name.lower() in field_filter
    )
    return values


def _find(haystack: str, needle: str, *, case_sensitive: bool) -> int | None:
    """Return where ``needle`` starts in ``haystack``, or ``None``."""
    if case_sensitive:
        position = haystack.find(needle)
    else:
        position = haystack.casefold().find(needle.casefold())
    return None if position < 0 else position


#: Context kept on each side of a match in :attr:`FieldMatch.excerpt`.
_EXCERPT_CONTEXT = 30


def _excerpt(value: str, start: int, end: int) -> str:
    """Return the matched span of ``value`` with a little surrounding context."""
    left = max(0, start - _EXCERPT_CONTEXT)
    right = min(len(value), end + _EXCERPT_CONTEXT)
    text = " ".join(value[left:right].split())
    return f"{'…' if left else ''}{text}{'…' if right < len(value) else ''}"
