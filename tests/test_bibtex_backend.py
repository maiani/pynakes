"""Bounded work and byte-level revision checks for native Library reads."""

import json

import pytest

from pynakes import BibFile, Library, io, library
from pynakes.bounded import StaleCursorError
from pynakes.library_backend import BibTeXLibraryBackend, ItemRef, SourceChanged, SourceMissing


def test_repeated_reads_parse_once_and_project_only_requested_occurrences(tmp_path, monkeypatch):
    first = tmp_path / "first.bib"
    empty = tmp_path / "empty.bib"
    last = tmp_path / "last.bib"
    first.write_text("@book{Same,title={First},note={Private}}\n", encoding="utf-8")
    empty.write_bytes(b"")
    last.write_text(
        "@book{Same,title={Second}}\n"
        "@book{Same,title={Third}}\n"
        "@book{Other,title={Fourth}}\n"
        "@book{End,title={Fifth}}\n",
        encoding="utf-8",
    )
    parsed = []
    projected = []
    parse = io.parse_bib
    resolve = BibFile.resolved_fields

    def track_parse(text):
        parsed.append(text)
        return parse(text)

    def track_projection(bib, entry):
        projected.append(entry.fields["title"])
        return resolve(bib, entry)

    monkeypatch.setattr(io, "parse_bib", track_parse)
    monkeypatch.setattr(BibFile, "resolved_fields", track_projection)
    backend = BibTeXLibraryBackend(Library.from_files([first, empty, last]))
    assert backend.describe()["issues"] == []
    assert projected == []
    page = backend.scan(limit=2)
    assert projected == ["First", "Second"]
    assert page.source_total == 5 and page.scanned == 2 and page.next_cursor
    assert "note" not in dict(page.items[0].fields)
    middle = backend.scan(limit=2, cursor=page.next_cursor)
    assert middle.source_total == 5 and middle.scanned == 2 and middle.next_cursor
    end = backend.scan(limit=2, cursor=middle.next_cursor)
    assert end.source_total == 5 and end.scanned == 1 and end.next_cursor is None
    assert projected == ["First", "Second", "Third", "Fourth", "Fifth"]
    duplicates = (*page.items, middle.items[0])
    assert {item.citation_key for item in duplicates} == {"Same"}
    assert len({item.ref for item in duplicates}) == 3
    projected.clear()
    record = middle.items[0]
    for _ in range(100):
        assert backend.get(record.ref, expected_revision=page.revision) == record
    assert projected == ["Third"] * 100
    native = backend.get(page.items[0].ref, native=True).to_dict()["native"]
    assert native["fields"]["note"] == "Private"
    assert projected == ["Third"] * 100 + ["First"]
    assert len(parsed) == 3


def test_get_requires_the_exact_issued_handle(tmp_path):
    path = tmp_path / "example.bib"
    path.write_text("@book{Same,title={Example}}\n", encoding="utf-8")
    backend = BibTeXLibraryBackend(Library.from_files([path]))
    ref = backend.scan().items[0].ref
    member, digest, index = json.loads(ref.key)
    assert [member, index] == [str(path.resolve()), 0]
    for key in [
        "not-json",
        "[]",
        json.dumps([member, digest, index]),  # Non-canonical whitespace.
        ref.key.replace(digest, "outdated"),
        *(
            json.dumps([member, digest, i], separators=(",", ":"))
            for i in [-1, 1, False, 0.0, None]
        ),
    ]:
        with pytest.raises(SourceMissing):
            backend.get(ItemRef(ref.source, key))


def test_revision_hashes_even_when_file_stamps_match(tmp_path, monkeypatch):
    path = tmp_path / "example.bib"
    path.write_text("@book{One,title={One}}\n@book{Two,title={Two}}\n", encoding="utf-8")
    stamp = library._stamp(path)
    monkeypatch.setattr(library, "_stamp", lambda _: stamp)
    backend = BibTeXLibraryBackend(Library.from_files([path]))
    page = backend.scan(limit=1)
    path.write_bytes(path.read_bytes().replace(b"Two", b"New"))
    with pytest.raises(SourceChanged):
        backend.get(page.items[0].ref)
    with pytest.raises(SourceChanged):
        backend.scan(limit=1, cursor=page.next_cursor)
    fresh = BibTeXLibraryBackend(Library.from_files([path]))
    with pytest.raises(StaleCursorError):
        fresh.scan(limit=1, cursor=page.next_cursor)


@pytest.mark.parametrize("repair", ["missing", "malformed"])
def test_partial_reads_retry_failed_members_without_reparsing_good_ones(
    tmp_path, monkeypatch, repair
):
    valid, failed = tmp_path / "valid.bib", tmp_path / "failed.bib"
    valid.write_text("@book{Good,title={Example}}\n", encoding="utf-8")
    if repair == "malformed":
        failed.write_bytes(b"@book{Bad,title={")
    backend = BibTeXLibraryBackend(Library.from_files([failed, valid]))
    load = library._load_source

    def retry(path):
        assert path == failed
        return load(path)

    monkeypatch.setattr(library, "_load_source", retry)
    page = backend.scan()
    assert not page.complete and page.source_total == 1
    assert page.items[0].citation_key == "Good"
    failed.write_text("@book{New,title={Repaired}}\n", encoding="utf-8")
    with pytest.raises(SourceChanged):
        backend.describe()


def test_revision_rechecks_earlier_files_after_hashing_later_members(tmp_path, monkeypatch):
    first, last = tmp_path / "first.bib", tmp_path / "last.bib"
    first.write_bytes(b"@book{A,title={First}}")
    last.write_bytes(b"@book{B,title={Last}}")
    backend = BibTeXLibraryBackend(Library.from_files([first, last]))
    digest = library.hashlib.file_digest

    def change_first(stream, algorithm):
        value = digest(stream, algorithm)
        if stream.name == str(last.resolve()):
            first.write_bytes(b"% Changed while reading the other member")
        return value

    monkeypatch.setattr(library.hashlib, "file_digest", change_first)
    with pytest.raises(SourceChanged):
        backend.describe()
