"""Tests for journal abbreviation sources."""

import csv
from importlib.resources import files
from pathlib import Path

import pytest

from pynakes.bibtex_parser import parse_bib
from pynakes.journals import (
    _issn_key,
    _journal_key,
    abbreviate_title_with_ltwa,
    builtin_sources,
    expected_journal_title,
    load_journal_table,
    load_ltwa_table,
    load_sources,
    normalize_journals,
)


def test_ltwa_generation_for_unseen_title() -> None:
    assert abbreviate_title_with_ltwa("Journal of Polymer Science") == "J. Polym. Sci."


def test_series_letter_is_preserved_not_dropped_or_spaced() -> None:
    # Regression: "Phys. Rev. A" used to become "Phys . Rev ." — the section
    # letter "A" collided with the omitted stop word "a" and was dropped, and
    # punctuation was joined with stray spaces. An already-abbreviated title
    # with a series letter must round-trip unchanged.
    assert abbreviate_title_with_ltwa("Phys. Rev. A") is None
    # The full form abbreviates with the letter kept and no spaces before dots.
    assert abbreviate_title_with_ltwa("Physical Review A") == "Phys. Rev. A"
    assert abbreviate_title_with_ltwa("Physical Review B") == "Phys. Rev. B"


def test_punctuation_does_not_gain_leading_spaces() -> None:
    # Regression: "Phys. Rev. Applied" used to become "Phys . Rev . Appl.".
    assert " ." not in (abbreviate_title_with_ltwa("Physical Review Applied") or "")


def test_partial_coverage_declines_instead_of_half_abbreviating() -> None:
    # Regression: "Nature Nanotechnology" used to become "Nat. Nanotechnology"
    # because only "Nature" was in the seed table. A title we can only partially
    # abbreviate is left unchanged (and reported unknown) rather than mangled.
    assert abbreviate_title_with_ltwa("Nature Nanotechnology") is None
    assert abbreviate_title_with_ltwa("Nature Materials") is None
    assert abbreviate_title_with_ltwa("Materials Science and Engineering: R: Reports") is None
    # Fully-covered titles still abbreviate.
    assert abbreviate_title_with_ltwa("Communications Physics") == "Commun. Phys."


def test_abbreviation_never_produces_spaced_dots_or_dropped_letters() -> None:
    # A spread of real-world journals that previously tripped the LTWA fallback:
    # already-abbreviated series titles, period-bearing forms, and partially
    # known full titles.
    titles = [
        "Phys. Rev. A",
        "Phys. Rev. B",
        "Phys. Rev. Lett.",
        "Phys. Rev. Applied",
        "Nature Nanotechnology",
        "Nature Materials",
        "Communications Physics",
        "Materials Science and Engineering: R: Reports",
    ]
    src = "".join(
        f"@article{{e{i},\n  journal = {{{title}}},\n  title = {{T}}\n}}\n"
        for i, title in enumerate(titles)
    )
    lib = parse_bib(src)

    result = normalize_journals(lib, "abbreviated")

    for change in result.resolved:
        new = change["new"]
        assert " ." not in new, f"spaced period in {new!r}"
        assert " ," not in new, f"spaced comma in {new!r}"
    # Already-correct series titles are left untouched, not mangled.
    journals = [e.fields.get("journal", "") for e in lib.entries.values()]
    assert "Phys . Rev ." not in journals
    assert "Phys. Rev. A" in journals  # preserved verbatim
    # The bundled JabRef lists have exact entries for these, so they now
    # resolve directly instead of hitting the partial-coverage LTWA decline.
    assert "Nat. Nanotechnol." in journals
    assert "Nat. Mater." in journals


def test_builtin_exact_mapping_overrides_word_generation() -> None:
    lib = parse_bib("@article{A,\n  journal = {Science},\n  title = {Paper}\n}\n")

    result = normalize_journals(lib)

    assert result.changed == 0
    assert result.unknown == []
    assert lib.entries["A"].fields["journal"] == "Science"


def test_already_abbreviated_title_is_recognized_not_unknown() -> None:
    # Regression: a field already holding the builtin abbreviation (e.g. from
    # a prior normalize run, or entered that way by hand) was reported as
    # "unknown_journal" because exact lookup only matched full titles and the
    # LTWA generator declines already-abbreviated tokens it doesn't recognize.
    lib = parse_bib("@article{A,\n  journal = {Phys. Rev. Lett.},\n  title = {Paper}\n}\n")

    result = normalize_journals(lib, "abbreviated")

    assert result.changed == 0
    assert result.unknown == []
    assert lib.entries["A"].fields["journal"] == "Phys. Rev. Lett."


def test_already_full_title_resolves_for_full_style() -> None:
    lib = parse_bib("@article{A,\n  journal = {Physical Review Letters},\n  title = {Paper}\n}\n")

    result = normalize_journals(lib, "full")

    assert result.changed == 0
    assert result.unknown == []
    assert lib.entries["A"].fields["journal"] == "Physical Review Letters"


def test_loads_headerless_jabref_format(tmp_path: Path) -> None:
    # JabRef's own abbrv.jabref.org lists are headerless:
    # "Full Name","Abbreviation"[,"Shortest unique abbreviation"]
    table = tmp_path / "journal_abbreviations_general.csv"
    table.write_text(
        '"Accounts of Chemical Research","Acc. Chem. Res.","ACHRE4"\n'
        '"Nature Communications","Nat. Commun."\n'
    )
    sources = load_journal_table(table)
    lib = parse_bib("@article{A,\n  journal = {Nature Communications},\n  title = {x}\n}\n")

    # Abbreviate, then expand back, using only the JabRef list.
    assert normalize_journals(lib, "abbreviated", sources).changed == 1
    assert lib.entries["A"].fields["journal"] == "Nat. Commun."
    assert normalize_journals(lib, "full", sources).changed == 1
    assert lib.entries["A"].fields["journal"] == "Nature Communications"


def test_loads_headerless_row_with_space_after_comma(tmp_path: Path) -> None:
    # Regression: a handful of upstream JabRef lists have a stray space
    # after the delimiter (`"Full Name", "Abbreviation"`), which is
    # malformed CSV. Without skipinitialspace, csv.reader keeps the leading
    # space and quote characters as literal text in the abbreviation.
    table = tmp_path / "journal_abbreviations_geology_physics.csv"
    table.write_text('"npj Spintronics", "npj Spintron."\n')

    sources = load_journal_table(table)
    lib = parse_bib("@article{A,\n  journal = {npj Spintronics},\n  title = {x}\n}\n")

    assert normalize_journals(lib, "abbreviated", sources).changed == 1
    assert lib.entries["A"].fields["journal"] == "npj Spintron."


def test_user_table_title_mapping_takes_priority(tmp_path: Path) -> None:
    table = tmp_path / "journals.csv"
    table.write_text("title,abbreviation\nNature Machine Intelligence,NMI\n")
    sources = load_sources(journal_table=table)
    lib = parse_bib(
        "@article{A,\n  journal = {Nature Machine Intelligence},\n  title = {Paper}\n}\n"
    )

    result = normalize_journals(lib, sources=sources)

    assert result.changed == 1
    assert result.resolved[0]["source"] == str(table)
    assert lib.entries["A"].fields["journal"] == "NMI"


def test_user_table_issn_mapping_takes_priority(tmp_path: Path) -> None:
    table = tmp_path / "journals.csv"
    table.write_text("title,abbreviation,issn\nCanonical Journal,Can. J.,1234-567X\n")
    sources = load_journal_table(table)
    lib = parse_bib(
        "@article{A,\n"
        "  journal = {Publisher Variant Title},\n"
        "  issn = {1234-567X},\n"
        "  title = {Paper}\n"
        "}\n"
    )

    result = normalize_journals(lib, sources=sources)

    assert result.changed == 1
    assert lib.entries["A"].fields["journal"] == "Can. J."


def test_ltwa_table_extends_word_abbreviation_source(tmp_path: Path) -> None:
    table = tmp_path / "ltwa.csv"
    table.write_text("Word,Abbreviation,Language\nObscure,Obscur.,English\n")
    sources = load_ltwa_table(table)

    assert abbreviate_title_with_ltwa("Journal of Obscure Studies", sources) == ("J. Obscur. Stud.")


def test_expansion_uses_exact_tables_only() -> None:
    lib = parse_bib("@article{A,\n  journal = {Nat. Mach. Intell.},\n  title = {Paper}\n}\n")

    result = normalize_journals(lib, "full")

    assert result.changed == 1
    assert lib.entries["A"].fields["journal"] == "Nature Machine Intelligence"


def test_unknown_journal_warns_when_no_source_resolves() -> None:
    lib = parse_bib(
        "@article{A,\n  journal = {Completely Unknown Periodical},\n  title = {Paper}\n}\n"
    )

    result = normalize_journals(lib)

    assert result.changed == 0
    assert result.unknown == ["Completely Unknown Periodical"]


def test_bundled_jabref_source_covers_common_physics_journals() -> None:
    # Regression: these were unknown under the old small hardcoded exact
    # table even though they're standard abbreviations; the bundled JabRef
    # lists (the "jabref" default journal_source) resolve them directly.
    titles = [
        "Physical Review A",
        "Physical Review X",
        "Nature Physics",
        "Nature Nanotechnology",
        "Nature Materials",
        "Nature Communications",
        "Reviews of Modern Physics",
        "Nano Letters",
        "Science Advances",
        "Journal of the Physical Society of Japan",
        "PRX Quantum",
    ]
    src = "".join(
        f"@article{{e{i},\n  journal = {{{title}}},\n  title = {{T}}\n}}\n"
        for i, title in enumerate(titles)
    )
    lib = parse_bib(src)

    result = normalize_journals(lib, "abbreviated")

    assert result.unknown == []
    # "PRX Quantum" is its own abbreviation, so it resolves without a mutation;
    # every other title above changes to a shorter form.
    assert result.changed == len(titles) - 1


def test_journal_source_none_skips_bundled_data() -> None:
    sources = load_sources(journal_source="none")
    lib = parse_bib("@article{A,\n  journal = {Physical Review Letters},\n  title = {T}\n}\n")

    result = normalize_journals(lib, "abbreviated", sources)

    # No exact table, but LTWA generation from the full title still works.
    assert result.changed == 1
    assert lib.entries["A"].fields["journal"] == "Phys. Rev. Lett."

    # An already-abbreviated value has nothing to recognize it without the
    # bundled exact table, so it's reported unknown instead of accepted.
    lib2 = parse_bib("@article{A,\n  journal = {Phys. Rev. Lett.},\n  title = {T}\n}\n")
    result2 = normalize_journals(lib2, "abbreviated", load_sources(journal_source="none"))
    assert result2.unknown == ["Phys. Rev. Lett."]


def _override_rows() -> list[dict[str, str]]:
    table = files("pynakes") / "journal_abbreviations" / "pynakes_overrides.csv"
    return list(csv.DictReader(table.read_text(encoding="utf-8").splitlines()))


def test_bundled_overrides_load_last_and_resolve_both_ways() -> None:
    rows = _override_rows()
    assert rows
    sources = builtin_sources()
    for row in rows:
        title, abbreviation = row["title"], row["abbreviation"]
        mapping = sources.title_mappings[_journal_key(title)]
        # Loaded after the JabRef lists, so the override is the mapping kept.
        assert mapping.source == "pynakes:pynakes_overrides.csv"
        assert mapping.abbreviated == abbreviation
        if row["issn"]:
            assert sources.issn_mappings[_issn_key(row["issn"])] is mapping
        entry = parse_bib("@article{A,\n  title = {T}\n}\n").entries["A"]
        assert expected_journal_title(title, entry, "abbreviated", sources) == abbreviation
        assert expected_journal_title(abbreviation, entry, "abbreviated", sources) == abbreviation
        assert expected_journal_title(abbreviation, entry, "full", sources) == title


def test_every_override_cites_its_evidence() -> None:
    # An override must be the journal's official form, so each row names the
    # publisher or ISSN page that shows it.
    for row in _override_rows():
        assert row["evidence"].startswith("https://"), row["title"]


def test_journal_source_none_skips_the_overrides() -> None:
    sources = builtin_sources("none")
    for row in _override_rows():
        assert _journal_key(row["title"]) not in sources.title_mappings


def test_invalid_journal_source_raises() -> None:
    with pytest.raises(ValueError, match="journal source"):
        builtin_sources("bogus")


def test_single_word_titles_are_left_unabbreviated_without_bundled_data() -> None:
    # The ISO-4 rule (one-word titles aren't abbreviated) applies even with
    # no exact table at all, so it doesn't depend on Nature/Science/etc.
    # happening to be bundled data.
    sources = load_sources(journal_source="none")
    lib = parse_bib(
        "@article{A,\n  journal = {Nature},\n  title = {T1}\n}\n"
        "@article{B,\n  journal = {Econometrica},\n  title = {T2}\n}\n"
    )

    result = normalize_journals(lib, "abbreviated", sources)

    assert result.changed == 0
    assert result.unknown == []
    assert lib.entries["A"].fields["journal"] == "Nature"
    assert lib.entries["B"].fields["journal"] == "Econometrica"


def test_a_listed_spelling_is_kept_as_written() -> None:
    # Lists disagree on punctuation the lookup key ignores: general gives
    # "Zh. Eksp. Teor. Fiz.", geology_physics (loaded later) "Zh. Eksp. Teor. Fiz".
    entry = parse_bib("@article{A, title = {T}}\n").entries["A"]
    sources = builtin_sources()
    full = "Zhurnal Eksperimental'noi i Teoreticheskoi Fiziki"
    abbreviated = expected_journal_title(full, entry, "abbreviated", sources)
    assert abbreviated == "Zh. Eksp. Teor. Fiz."
    assert expected_journal_title(abbreviated, entry, "abbreviated", sources) == abbreviated
    assert expected_journal_title("Cancer Res.", entry, "abbreviated", sources) == "Cancer Res."
    # A spelling no list carries still takes the mapped one.
    assert expected_journal_title("Phys Rev. Lett.", entry, "abbreviated", sources) == (
        "Phys. Rev. Lett."
    )


def test_journal_style_is_idempotent_over_the_bundled_titles() -> None:
    entry = parse_bib("@article{A, title = {T}}\n").entries["A"]
    sources = builtin_sources()
    # Left out: a result whose key is also the other kind of title, such as
    # "Endodoncia", one journal's abbreviation and another's full title.
    other_kind = {"abbreviated": sources.title_mappings, "full": sources.abbreviated_mappings}
    for style in ("abbreviated", "full"):
        for mapping in list(sources.title_mappings.values())[::7]:
            once = expected_journal_title(mapping.title, entry, style, sources)
            assert once is not None
            if _journal_key(once) in other_kind[style]:
                continue
            assert expected_journal_title(once, entry, style, sources) == once, (style, mapping)
