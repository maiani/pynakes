"""Read adapter over the existing file-backed Library.

File occurrence identities are snapshot-scoped; native Library ownership and
mutation remain separate from the common read contract.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict

from pynakes.bounded import request_digest
from pynakes.engine import ExternalModificationError
from pynakes.identity import evidence_from_entry
from pynakes.library import Library, _Member
from pynakes.library.backends.base import (
    ItemRef,
    ReadPage,
    ReferenceView,
    Revision,
    SourceChanged,
    SourceMissing,
    _next_cursor,
    _page_start,
)
from pynakes.model import BibEntry

_CITATION_FIELDS = frozenset(
    "title author editor year date journal journaltitle booktitle publisher address location "
    "series volume number pages doi eprint archiveprefix eprinttype primaryclass url isbn issn "
    "edition language abstract school institution type".split()
)


def _occurrence_key(member: _Member, index: int) -> str:
    return json.dumps([str(member.path), member.sha256, index], separators=(",", ":"))


def _occurrence_index(key: str) -> int | None:
    """Extract a candidate position, never a path to open."""
    try:
        parts = json.loads(key)
    except (ValueError, RecursionError):
        return None
    if isinstance(parts, list) and len(parts) == 3 and type(parts[2]) is int and parts[2] >= 0:
        return parts[2]
    return None


class BibTeXLibraryBackend:
    """Adapt an existing Library without changing its file-oriented API.

    Missing members remain coverage issues. Reopen the underlying Library to
    refresh. Occurrence IDs reject stale snapshots instead of guessing across
    duplicate keys, external reordering or edits.
    """

    def __init__(self, library: Library) -> None:
        self.library = library
        locator = (
            str(library.manifest)
            if library.manifest
            else json.dumps([str(p) for p in library.members])
        )
        self.source = "bibtex:" + hashlib.sha256(locator.encode()).hexdigest()

    def _revision(self) -> Revision:
        try:
            self.library._assert_current()
        except (OSError, ValueError, ExternalModificationError) as exc:
            raise SourceChanged("File Library changed; reopen it") from exc
        return Revision(self.source, "bibtex/1:" + self.library.source_sha256)

    def describe(self) -> dict:
        revision = self._revision()
        return {
            "backend": "bibtex",
            "source": self.source,
            "revision": asdict(revision),
            "capabilities": {"reads": "supported", "source_writes": "unsupported"},
            "issues": [i.to_dict() for i in self.library.issues],
        }

    def _record(
        self, member: _Member, index: int, revision: Revision, *, native: bool = False
    ) -> ReferenceView:
        entry = member.bib.entries.values()[index]
        resolved = member.bib.resolved_fields(entry)
        fields = {k: v for k, v in resolved.items() if k.lower() in _CITATION_FIELDS}
        omitted = sorted(set(resolved) - set(fields))
        evidence = evidence_from_entry(BibEntry(key=entry.key, type=entry.type, fields=fields))
        return ReferenceView(
            ItemRef(self.source, _occurrence_key(member, index)),
            revision,
            entry.type,
            entry.type,
            tuple(fields.items()),
            entry.key,
            tuple((i.kind, i.value) for i in evidence.identifiers.items),
            issues=("Unmapped/private fields omitted: " + ", ".join(omitted),) if omitted else (),
            native_json=json.dumps(
                {
                    "type": entry.type,
                    "key": entry.key,
                    "fields": entry.fields,
                    "raw_content": entry.raw_content,
                }
            )
            if native
            else None,
        )

    def scan(self, *, limit: int = 50, cursor: str | None = None) -> ReadPage[ReferenceView]:
        revision = self._revision()
        request = request_digest(backend="bibtex", limit=limit)
        start = _page_start(limit, cursor, revision, request)
        page = []
        total = 0
        for member in self.library._loaded:
            count = len(member.bib.entries)
            # Intersect the global page with this member's local entry positions.
            first = max(0, start - total)
            stop = min(count, start + limit - total)
            for index in range(first, stop):
                page.append(self._record(member, index, revision))
            total += count
        return ReadPage(
            tuple(page),
            revision,
            _next_cursor(start, len(page), total, revision, request),
            total,
            len(page),
            issues=tuple(i.message for i in self.library.issues),
        )

    def get(
        self, ref: ItemRef, *, expected_revision: Revision | None = None, native: bool = False
    ) -> ReferenceView:
        revision = self._revision()
        if ref.source != self.source or (
            expected_revision is not None and revision != expected_revision
        ):
            raise SourceChanged("Source or revision differs")
        # Require the exact issued key, including the member path and digest.
        index = _occurrence_index(ref.key)
        if index is not None:
            for member in self.library._loaded:
                if index < len(member.bib.entries) and _occurrence_key(member, index) == ref.key:
                    return self._record(member, index, revision, native=native)
        raise SourceMissing("Occurrence missing or from an older file snapshot")
