# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

Use **Breaking changes** for incompatible behavior and migrations, and
**Deprecated** for old forms entering a deprecation period (replacement,
warning and earliest removal release). Additions and fixes use their usual
sections. Historical releases retain their original headings.

## [Unreleased]

## [0.11.0] - 2026-12-16

### Added

- The development tools include rumdl for Markdown formatting and linting.
  Pre-commit checks staged Markdown files and CI checks the whole repository.
- The developer benchmark `scripts/bench_scale.py` now measures fresh CLI
  processes, Library searches and native backend reads. It records individual
  samples, median and p95 latency, and separate Python allocation measurements.
- `journal_abbreviations/pynakes_overrides.csv`, a table pynakes maintains for
  journals missing from the vendored JabRef lists. It loads after them under the
  default `jabref` journal source, so its rows win. Each row records the
  publisher or ISSN page that sets the abbreviation, and the refresh script
  leaves the table alone.

### Changed

- The CLI uses Typer for error handling and shell completion. Installing
  pynakes no longer requires a separate Click package.
- Batch reads reuse the citation-key index for duplicate checks and select
  fields in one pass. Membership selectors fold their values once per query.
- The CLI prints the installed version without loading the engine. Direct
  `ref show` and `search` reads load only the requested command and defer
  material download code. Opening a bibliography and reading local entries
  also skip unrelated operations such as verification, normalization and
  deduplication. Help and completion still use the full command tree.
- The Python parser skips ordinary text between delimiters and reuses field
  boundaries. Nested values, original expressions and comments retain their
  source spelling.
- Bounded searches retain the best matches across members and build output
  fields only for the requested page. Totals still count duplicate occurrences
  and equal scores keep source order.
- `Library.lookup` uses each member's citation-key index and copies fields
  only for the requested hits. Counts include all matching occurrences,
  even across files and when the result limit is zero.
- Native Library revision checks reuse parsed members after verifying their
  SHA-256 digests. The BibTeX backend builds citation records only for the
  requested occurrence or page, preserving duplicate keys and coverage reports.
- Python imports load public objects and metadata providers on first use.
  Local CLI reads skip loading the Zotero adapter and its HTTP client.
- The development environment accepts compatible ty 1.x releases from 1.4
  onward. The refreshed Python lockfile includes ty 1.4.0, HTTPX 0.29.0,
  PyMuPDF 2.2 and Zensical 0.1.6.

### Fixed

- `lint` no longer offers `normalize` as the fix for `unknown_journal`:
  `normalize` reads the same tables and leaves such a title unchanged. The
  finding's `fixer` is now `null`, and the human report says to add the journal
  to a `normalize-journal-table`.
- `ref import` (and every provider path) no longer writes an unbraced full
  month name such as `month = July` into a bibliography that declares a
  `format-*` layout setting. That layout writes each field as the provider
  rendered it, and Crossref's BibTeX gives the month that way, which BibTeX
  reads as an undefined string and `lint` rejects. The record now carries the
  standard macro (`jul`), or a braced literal when the word names no month.
  Without a layout setting, import already braced the value
  (`month = {July}`).

## [0.10.0] - 2026-11-26

### Breaking changes

- PDF import into configured Pinax storage now moves accepted local sources
  after durable storage, provenance and bibliography commit. Use `--mode copy`
  or `pinax-adopt-mode: copy` to keep originals. Imports without Pinax retain
  the external-link workflow.

The compatibility forms deprecated in 0.9 are removed in v0.10:

- `corpus combine`, `corpus split` and `corpus batch`: use the top-level
  `combine`, `split` and `batch` commands and their matching actions.
- `groups tree` and `groups list-entries`: use `groups list` and `groups show`.
  The `add-group`, `remove-group`, `rename-group`, `update-group`, `add-entry`
  and `remove-entry` subcommands become `add`, `remove`, `rename`, `update`,
  `assign` and `unassign`. Use `groups update --parent` instead of `move-group`.
  `inspect --insights` no longer includes `groups_tree`; the tree is already
  available in `groups_list.tree`.
- `ref find`, including its ignored `--online` flag: use `ref lookup`, which
  goes online when invoked and emits `ref_lookup`.
- `fields encode` and `fields protect-title`: use `normalize --only encoding
  --encoding latex|unicode --encoding-field FIELD` and `normalize --only titles
  --title-protection on`, respectively.
- Batch operations `groups.add_entry`, `groups.remove_entry` and
  `fields.protect_title`: use `groups.assign`, `groups.unassign` and
  `normalize` with `only: ["titles"]` and `protect_titles: true`.
- `fields-encoding` metadata is no longer read or advertised. It is preserved
  in existing files and reported as `unknown_metadata_key` with a migration
  hint; set `normalize-encoding` explicitly if conversion is wanted. The
  `deprecated_metadata_key` finding is retired. Python `encode_field()` now
  requires an explicit `to="latex"` or `to="unicode"` value.

### Deprecated

- `pynakes-keys-check` duplicates `pynakes-lint`'s citation-key validation.
  Use `pynakes-lint`, optionally with `args: [--only, duplicate_key]`.
  The old hook ID remains through v0.10; removal is no earlier than v0.11.
  The supported hook set is `pynakes-fix`, `pynakes-lint`, and the manual
  `pynakes-files-check` / `pynakes-dedupe-check` checks.

### Added

- **Native Library discovery and routing.** `Library` reads selected `.bib`
  files or a version-1 `.library.toml` manifest, preserving duplicate-key
  occurrences, source locations, fingerprints and cross-member search ranking.
  Missing or changing members remain visible as diagnostics. Manifest routing
  rules and fallback placement power `Library.route`, `Library.stage_entry`
  and `library add`; existing-work checks and source guards prevent ambiguous
  ownership or stale writes. Reopen a held Library to refresh its view.
- **PDF recovery and review.** `ref from-pdf` / `Bibliography.import_pdfs` use
  optional `pynakes[pdf]` (PyMuPDF, under AGPL/commercial terms) for bounded
  twelve-page inspection of embedded BibTeX/XMP and document text. Reports
  retain page/block evidence, excluded recommendations/references, mathematical
  title normalization, metadata-quality findings and explicit provider field
  disagreements. `--online` resolves DOI/arXiv/ISBN candidates; `--identifier`
  confirms a reviewed identity. Ambiguous works and competing editions remain
  unresolved. Explicit text lookup requires a supplied query; PDFs stay local.
- **Managed ingestion.** `library ingest`, `library review` and
  `library recover` combine PDF recovery, guarded routing and portable
  member-owned Pinax stores. Every selected source receives a durable receipt or
  pending review record, with decisions, provenance, plan/output hashes and
  retry history. Reviewed plans guard source and Library bytes. Interrupted
  writes resume from verified payloads, and copy mode preserves originals. Exit
  success does not imply every source was identified. Repeating a completed
  batch leaves the ledger byte-identical and reports `modified: false`; lock
  files name their holder, so a crash never leaves one to remove by hand. See
  [PDF ingestion](docs/guides/pdf-import.md).
- **Local attachment adoption.** `asset adopt`, `asset recover` and
  `Bibliography.adopt_file` store unchanged bytes with relative links and
  provenance before moving originals. `--mode` / `pinax-adopt-mode` and
  `--role` / `pinax-adopt-role` control policy. Immutable variants support
  multiple files per role, including `unclassified`, without overwriting
  annotated copies. Repeated bytes, collisions, missing/changed materials and
  key renames are handled alongside existing fixed-role Pinax layouts. An
  original that cannot be removed after the commit (open elsewhere, read-only,
  edited, or the stored copy itself) is kept and reported in `warnings` and
  `CommitResult.warnings`, never left blocking later commands. Adoption
  refuses a read-only bibliography before moving anything. Presence reads
  (entry reads, `analyze`, fetch reports) never hash variants; `asset check`
  verifies them once and reports records it cannot use, such as an unknown
  role, as drift instead of failing.
- **Read-only Zotero Library.** The Zotero 10 local backend and `zotero` CLI
  provide revision-checked reads, explicit native expansion, collection and
  attachment discovery, and local material resolution. Collection-scoped
  scans and budgeted `zotero search [TEXT] --where EXPR --max-items N` expose
  continuation cursors and incomplete results; text uses native quick search
  while predicates stay local. No cloud fallback or source writes are involved.
- **Guarded Zotero project selection and refresh.** Repeatable `--item` and
  direct `--collection` selection share one preview and project commit, with
  persisted baselines and three-way conflict detection. `--resolve
  ITEM:FIELD=source|project` requires source/project preconditions and records
  reviewed field/type choices. Child collections and foreign bindings are
  reported. `zotero refresh FILE` refreshes all current-source bindings in one
  transaction. The reference workflow verifies four-call setup and one-call
  refresh; accepted differences remain idempotent.
- **Shared source adapters.** `LibraryBackend`, `BibTeXLibraryBackend` and
  `prepare_selections` expose source-neutral reads and batch selection while
  preserving native Library APIs and duplicate-key occurrence identity. Project
  entries and their source provenance commit together.
- **Configured fixes and multi-file transforms.** `fix`, `Bibliography.fix()`
  and the opt-in `pynakes-fix` hook combine normalization and formatting in one
  transaction per bibliography. `--mode` / `fix-mode` choose
  `normalize-and-format` or `layout-only`; key regeneration stays opt-in.
  `format`, `normalize` and `fix` accept multiple paths with per-file settings,
  previews and failures. Successful files can be written independently of failed
  inputs; the single-file JSON contract is preserved.

### Changed

- Grouped engine, analysis, lint, filestore, fetch and Library implementations
  into packages with owned private helpers. Native/Zotero adapters share
  `library.backends` contracts; existing public imports and compatibility
  exports remain supported. CLI assembly lives under `cli/`, retaining
  `pynakes.cli:app` and lightweight infrastructure imports.
- Consolidated attachment policy, link staging and transaction construction
  across Library, Bibliography and FileStore. Shared offline material URL rules
  keep Pinax independent of downloads; provider transport and the public version
  attribute share lazy version lookup. Tests guard import boundaries and cycles.
- Removed all twelve ty override blocks and remaining source-level type-ignore
  comments by fixing or narrowing the affected types. Ruff now checks for unused
  suppressions; the intentional line-length exemption remains.

### Fixed

- Zotero batch connection/malformed-response failures remain source errors
  (exit 1) without partial selection. Invalid identities, item types, collection
  parents and attachment ownership fail explicitly; application upgrades during
  an open connection require reconnection.
- Support Typer 0.29.2 and its parameter validation API. Shared options use
  annotated declarations, while introspection preserves stable types and
  choices. The minimum Typer version is now 0.29.2.
- `search_entries(..., limit=0, rank=False)` returns no results, consistently
  with ranked search.

## [0.9.0] - 2026-11-04

### Breaking changes

The forms deprecated in 0.8 are removed:

- `keys check`: use `lint --only duplicate_key` (`--strict` to gate). The
  `pynakes-keys-check` pre-commit hook keeps its id and now runs that command,
  so it honours the library's `lint-ignore` setting.
- `tex scan --out`, `--group`, and `--keyword`: select the cited entries with
  `--where used` in `corpus combine`, `scrub`, or `fields append`. `tex scan`
  now only reports, so its write-only options (`--dry-run`, `--diff`,
  `--backup`, `--force`, `--expect-sha256`) went with them, and its envelope,
  including the `tex_scan` block of `inspect --insights`, drops the `out`,
  `written`, `tagged`, `exported`, `plan`, `dry_run`, `modified`, and
  `modified_entries` keys.
- `format --entry-order`, the `format-entry-order` setting, and
  `CanonicalLayout.entry_order` / `layout_from_metadata(entry_order=...)`: use
  `normalize --sort-by` and the `sort-order` setting. `format` keeps the entry
  order it is given; `lint` reports a stored `format-entry-order` as an
  `unknown_metadata_key` that is no longer read.
- `search --in-field F`: use `--in F --select F`.

### Deprecated

- `ref find` is now `ref lookup`, with the action `ref_lookup`: `search` reads
  the library and `ref lookup` asks an outside index, and the two names read as
  synonyms. `ref find` still runs, hidden, until 0.10.0 with a `deprecated`
  warning and its `ref_find` action.
- `ref find --online` is ignored and warns; it is removed in 0.10.0. One rule
  now decides network consent: a command whose purpose is a network request
  (`ref import`, `ref find`, `asset fetch`, `--fetch`) goes online by being
  run, and a command with an offline mode (`verify`, `enrich`, `ref compare`)
  leaves it only with `--online`. `ref find` had no offline mode, so requiring
  the flag only made it fail. `capabilities` reports the rule and both groups
  under `network_access`.
- The `corpus` group is retired: `corpus combine`, `corpus split` and
  `corpus batch` are now the top-level `combine`, `split` and `batch`, with
  the `action` values `combine`, `split` and `batch`. `combine` and `split`
  work on plain `.bib` files and `batch` on one, so none of them needed a
  group, and "corpus" had other meanings in the project. The old forms still
  run until 0.10.0, hidden from `--help`; each reports a `deprecated` warning
  and keeps its old `corpus_*` action, and `capabilities` lists them under
  `deprecations` rather than `command_schemas`.
- `groups` subcommands are named for what they do, without repeating the group
  name: `add`, `remove`, `rename` and `update` work on a group, `assign` and
  `unassign` file an entry under one or take it out, and `show` lists a
  group's entries (formerly `add-group`, `remove-group`, `rename-group`,
  `update-group`, `add-entry`, `remove-entry` and `list-entries`). Each
  reports its new action (`groups_add`, `groups_assign`, ...). `move-group`
  duplicated `update --parent` and goes; `tree` is folded into `groups list`,
  whose JSON now also carries `tree` (the declared hierarchy) and
  `undeclared` (groups only entries mention), and whose human view prints the
  hierarchy with each group's members. `inspect --insights` gains the same
  keys in `groups_list`. The old subcommands run hidden until 0.10.0 with a
  `deprecated` warning and their old actions, as does the `groups_tree`
  insight. The batch operations `groups.add_entry` and `groups.remove_entry`
  are now `groups.assign` and `groups.unassign`; the old names still apply
  and add a `deprecated` warning to the envelope.
- `normalize` owns value conventions and `fields` only edits fields.
  `fields protect-title` duplicated `normalize`'s titles step
  (`normalize --only titles --title-protection on`), and `fields encode` is now
  the `encoding` step (`normalize --only encoding --encoding latex|unicode`).
  Both still run, hidden, until 0.10.0 with a `deprecated` warning and their old
  actions, as does the batch operation `fields.protect_title`. The
  `fields-encoding` setting is read only by the deprecated `fields encode`;
  `normalize` does not migrate it, so no library starts converting text on its
  next run, and `lint` reports it as `deprecated_metadata_key`.

### Added

- Lint warns with `author_all_caps` when a personal name in `author` or `editor`
  is entirely capitalized. Institution names and short initial/acronym tokens
  are excluded. The warning asks for manual recasing and explains that
  `[auth:capitalize]` changes only the citation key.
- Opt-in `normalize --proper-nouns/--no-proper-nouns` (setting:
  `normalize-proper-nouns`) protects internal capitalized names in sentence-case
  titles, such as `On the theory of {Brownian} motion`. Title Case and sentence
  starts are left alone. Lint checks the same policy when enabled, even without
  a stored protected-term list.
- `capabilities --section settings --json` lists every native metadata key and
  prefix, including its meaning, category, accepted values, default and CLI
  override. Key coverage and finite choices come from the metadata schema.
- Bibliography links: `biblink add FILE PARENT` declares FILE a child of
  PARENT in both files (`biblink-parents` / `biblink-children` in
  `pynakes-meta`, each path relative to its own file), with a constraint
  (`field-subset`, the default, or `key-subset`) and a sync flow (`down`,
  `up`, `both` or `none`). One preview covers both files, `--expect-sha256`
  and `--expect-other-sha256` guard each, and both are written or neither.
  `biblink check` validates every link a bibliography declares, read-only:
  that the other end declares it back alike, child keys missing from the
  parent, keys too ambiguous to compare, and under `field-subset` type and
  field drift, comparing resolved values against the parent's fields with
  inheritance applied. An unreadable other file makes the link incomplete,
  never agreeing; `--strict` gates. `biblink list` and `biblink remove`
  complete the family, and `capabilities` describes it under `biblinks`.
- `biblink sync FILE` repairs that drift along FILE's links, one step and one
  direction per run: `--direction down` (the default) copies the parent's
  values and entry type into the child, `--direction up` the child's into the
  parent, each only along links whose flow allows it. It never adds, removes
  or renames entries, never deletes a field going down, and leaves inherited
  fields going up; two links disagreeing on a field are reported as a conflict
  and that field is left alone. All files are previewed and written together,
  with `--expect-linked-sha256 PATH=SHA` guarding each one besides FILE.
- `normalize` has an `encoding` step, between invisible-character removal and
  title protection, that converts accents and named characters to LaTeX or to
  Unicode. It is off unless `--encoding latex|unicode` or the
  `normalize-encoding` setting asks for it, and converts the prose fields
  (`author`, `editor`, `title`, `booktitle`, `journal`, `series`, `publisher`,
  `address`, `institution`, `organization`, `school`, `note`, `abstract`,
  `keywords`) unless `--encoding-field` or `normalize-encoding-fields` names
  others; identifiers, links and paths are never converted by default. Its
  counts are in `operations.encoded_fields`. Imports into a library that sets
  `normalize-encoding` apply it to the new entry. The batch `normalize`
  operation accepts `encoding`, `encoding_fields`, `only` and `where`.
- `lint` reports `group_cycle`, a `correctness` error, for groups whose parents
  lead back to themselves in the declared hierarchy, once per cycle and naming
  its groups in order. Such a cycle has no root, so neither JabRef nor a tree
  view can place those groups. The `groups` commands refuse to create one; this
  catches a hand-edited `group-tree`.
- `ref import` accepts `IDENTIFIER=KEY` to name an imported entry's citation
  key, on the command line or on a piped line, so a batch of identifiers can
  carry project-style keys in one call. The key follows the last `=` and
  starts with a letter; an `=` inside a URL query stays part of the URL. A key
  that is already taken fails only that identifier, with the reason
  `key_conflict`, and each imported result reports its `key_source`.
  `pynakes.importer.split_identifier_key` exposes the parsing.
- `keys pattern` reports the stored citation-key pattern and the common
  pattern most existing keys follow, with the `metadata set` command that
  stores it. It recognizes the default style, two or three title words, author
  and year with or without a separator, and their lowercase forms, and infers
  nothing from a small or mixed library. `ref import` warns with
  `key_pattern_unset` when it generates keys for a library that stores no
  pattern but follows another one. `pynakes.keys.infer_key_pattern` exposes
  the inference. Entries with no author, editor or title are not counted, and
  the report names them (`skipped` in the JSON).
- `ref import` warns with `published_version_available` when an imported
  arXiv preprint already names a published DOI, listing the keys and the
  `enrich --published --online --key` command that promotes them. A batch
  gets one warning for all of them.
- `ref import --cache-file` now also caches the import's own metadata lookups
  (DOI BibTeX, arXiv records and every other provider), not only `--fetch`
  downloads, so a `--dry-run` followed by the real run asks each provider once.
  The DOI and arXiv entries are shared with `enrich`.
  `Bibliography.import_reference` takes `cache_file`, and
  `pynakes.provider_cache.cache_scope` sets the cache for a block of provider
  calls.
- `ref import` with several identifiers reports each one on stderr once it is
  looked up, naming what it became: `[3/18] arXiv:… → Key — Title`, or that it
  was skipped or failed. A mistyped identifier that resolves to an unrelated
  paper shows there, before the diff. The lines are plain, so captured output
  keeps them; `--json` runs keep stderr silent. Each imported result, and a
  single import, also carries the entry's `title`.
- `ref comment TEXT --key K` writes `% TEXT` directly above an entry, as a
  comment attached to it: it moves with the entry, and `scrub` removes it with
  the other comments. It holds remarks for the people keeping the bibliography
  that do not belong in a `note` field, which bibliography styles print.
  `--where` comments a selection, a comment already there is not repeated, and
  `--remove` takes it out again. Text that cannot be a comment line is refused:
  more than one line, an `@` (BibTeX would start an entry there), or a leading
  `pynakes`, which reads as a directive. `Bibliography.add_entry_comment`,
  `remove_entry_comment` and `entry_comments` are the Python API.
- `enrich --published` warns `key_year_stale` when a promotion changes the year
  that the citation key spells (`Turing2023Machines` for a paper published in
  2024), with a `suggested_key` and the `keys rename` command that also
  updates TeX citations. Keys are still never renamed on their own.
- `groups list` draws the hierarchy as a tree with branch lines. A group's
  count now includes its subgroups' entries, each entry once, with the direct
  count beside it when the two differ (`Light (2; 0 direct)`). Member keys
  moved off the group line, where a large group made one very long line;
  `--entries` lists them beneath each group. The JabRef expanded/collapsed
  marker is no longer shown. The JSON is unchanged.
- `search` accepts `OR` between terms: `Newton OR Leibniz` finds either name,
  where it used to look for the word "OR" as a third required term and found
  nothing. `OR` binds tighter than the implicit AND, so `optics Newton OR
  Huygens` is optics and (Newton or Huygens). A bare `AND` is accepted as the
  explicit default. Only a bare upper-case `OR` or `AND` is an operator;
  lower-case `or` stays an ordinary word. An operator without a term on each
  side is refused. `pynakes.search.parse_search_query` now returns AND-ed
  clauses, each a tuple of alternative `SearchTerm`s.

### Changed

- `ref add`, `ref import` and batch `ref.add` insert new entries using the
  library's declared `sort-order` (including JabRef's save order). Existing
  entries and their attached comments retain their exact source. In an unsorted
  file, insertion follows the last entry sorting before or equal to the new
  entry; absent or `original` order keeps appending.
- Institution authors now use JabRef-style abbreviations in generated keys:
  inline abbreviations take precedence, otherwise capitalized words supply
  initials (or joined words for short names), with university, school and
  department handling. `{Royal Society of London}` becomes `RSL`.
- Empty key-pattern markers drop one adjacent punctuation separator, so a
  missing year in `[auth]_[year]_[veryshorttitle]` gives `Newton_Principia`.
  This is a pynakes extension to JabRef's pattern behavior.
- The `pynakes-lint` pre-commit hook runs `lint --strict --severity warning`, so
  info findings no longer fail a commit; warnings and errors still do, as
  `init --agent-guide` already recommended. `lint --strict` itself is unchanged.
  To gate on info findings as before, add `args: [--severity, info]` to the
  hook.
- Conflicts say to stop and ask. The `DuplicateCitationKey` option
  `select_one` now applies once the person has chosen a candidate, a batch
  duplicate-key conflict offers `ask_which` first, and the
  `ExternalModification` option `reload` asks for approval of the new preview
  before applying it. The agent guide `init --agent-guide` writes gains the same
  rule, which the blind evaluation of 0.9.0 found agents breaking. Option ids
  are unchanged.
- An entry's summary (`ref show --key`, duplicate-key candidates) includes
  `volume` and `edition` for entries outside a journal, so two volumes or
  editions of one book no longer look identical until each is read in full.
- The documentation site is built with Zensical (`zensical build --strict`)
  from `zensical.toml` instead of MkDocs; the `docs` extra installs it. The
  command reference is generated by `scripts/command_reference.py` rather than
  a MkDocs hook, and a test still fails while the committed page is stale.
- Help text, `capabilities` descriptions and messages say
  "bibliography" where they mean one `.bib` file, keeping "library" for the
  planned multi-file Library. No command, option, key or error code changed.
- `asset fetch` (and `ref import --fetch`) groups its human-readable report:
  entries skipped or, in a dry run, planned for the same reason share one line
  that counts and names them, and the coverage line counts the entries still
  missing a PDF by reason, naming only keys no earlier line named. A skip or
  failure that tried downloads keeps its own line. The JSON is unchanged.
- Human-readable `lint` output opens with its totals and a count per category,
  before the findings; `--summary` shows the same two lines. A listing of more
  than ten findings repeats the totals at the end, followed, when it includes
  info findings, by a pointer to `--severity warning` and `--summary`.
- Each `normalize` and `format` option that a stored setting can also set names
  that setting in its help, e.g. `--sort-by` names `sort-order` and `--indent`
  names `format-indent`, where the help said only "the file's configured sort
  order" or nothing.
- `scrub`'s summary says what happens to what it counts: `removed metadata: 1
  block(s) — …`, or `would remove` with `--check` and `--dry-run`. The bare
  `metadata: 1 block(s)` read as though the block were kept.
- When `lint` reports a `citation_key_pattern_mismatch`, it ends with how to
  keep a key chosen by hand: `ref directive ignore
  citation_key_pattern_mismatch --key KEY` exempts that entry from the check
  and from regeneration, where `lint-ignore` would switch the check off for
  new entries too.
- `init --agent-guide` ends the guide with a "Library conventions" section
  generated from the library: the stored citation-key pattern (or the one
  existing keys follow, proposed with the `metadata set` command but not
  stored), the stored author style, the import, `enrich --online --published`
  and `asset fetch` sequence, and a reminder to keep the Pinax folder out of
  version control. `init` also reports a line to add to the root `AGENTS.md`
  or `CLAUDE.md` (`agent_guide_pointer`), since agents load only the root
  guide by default. `render_agents_md` takes the library as an optional
  argument.
- `capabilities --json` opens with `start_here`: read the bibliography's
  settings first (`metadata list`), put several related edits in one `batch`,
  use the Python API when edits need logic, and use the single command for one
  edit. The help of `groups assign`, `groups unassign`, `fields set`,
  `keys rename` and `ref edit` points to `batch` for many edits, as does rule 1
  of the guide `init --agent-guide` writes. The LLM integration guide says when
  to use `batch` and when the Python API.
- `Bibliography.change_summary()` returns the staged changes as a few lines
  to read before `commit()`: counts, then one line per rename, addition and
  removal, one per set of changed fields naming its entries, and one per
  setting. `change_plan()` stays the structured form.
- `Bibliography.add_to_group` refuses a group that does not exist unless
  `create=True`, as `groups assign` requires `--create`; it used to create a
  misspelled group silently. It and `remove_from_group` raise `KeyError` for an
  unknown citation key instead of returning 0. `add_group_node`,
  `move_group_node` and `update_group_node` raise `KeyError` for a parent group
  that does not exist, rather than leave a node pointing at nothing. `context`
  takes the CLI's names (`independent`, `refining`, `including`) as well as
  JabRef's codes 0-2, and `add_group_node` defaults to `"including"`.

### Fixed

- Sorted insertion of an explicitly allowed duplicate key keeps the existing
  record first, preserving which record a citation resolves to. Removing an
  entry added in the same staged transaction cancels its insertion cleanly.
- An option a command does not have is reported as `No such option`, where the
  positional check used to take its value for a misplaced bibliography
  (`tex scan refs.bib --out cited.bib` blamed `cited.bib`). For the options
  removed in 0.9.0 the message also names what replaced them.
- Title protection matches a protected term inside a hyphenated compound:
  `Mach-Zehnder` with the terms `Mach` and `Zehnder` becomes
  `{Mach}-{Zehnder}`, and `two-Cooper-pair` with `Cooper` becomes
  `two-{Cooper}-pair`, where the whole compound used to be left unprotected.
  A Title Case compound such as `Self-Consistent` is still not taken for a
  proper name.
- A protected word that continues through an accent group is braced whole,
  `{Schr{\"{o}}dinger}` rather than `{Schr}{\"{o}}dinger`.
- A title in capitals throughout is no longer braced word by word, which
  locked it in capitals; title protection leaves it alone and `lint` reports
  it as `title_all_caps` for recasing by hand.
- `groups update --parent` (formerly `update-group --parent`) refuses a parent
  that is the group itself or one of its descendants, as `move-group` did,
  instead of writing a hierarchy with a cycle. It is an `InvalidInput` error and
  nothing is written.
- Editing a field that followed a braced value containing a `)`, such as
  `title = {Principia (third edition)}`, appended a second copy of the field
  instead of replacing the first, and each rerun added another. The field
  scanner counted the `)` as a closing brace and stopped seeing field names for
  the rest of the entry. `fields`, `normalize`, `enrich`, `ref edit` and every
  other command that edits fields were affected; `lint` checks that read the
  entry's source missed the fields after it.
- `fields encode` converts a thin space (U+2009) to `\,` and a Unicode minus
  (U+2212) to `\textminus`, and back with `--to unicode`, instead of leaving
  them unchanged with an `encoding_retained` warning.
- `init --agent-guide` no longer replaces an `AGENTS.md` that pynakes did not
  write, which beside a `.bib` at a repository root is the project's own guide.
  It refuses with `FileExists` before writing anything; `--force` replaces the
  file, and a guide pynakes wrote earlier is still regenerated.
- Citation-key pattern markers keep the value's case, as in JabRef: `[auth]`
  on Isaac Newton gives `Newton`, and only modifiers such as `:lower`,
  `:upper` or `:capitalize` change it. `[veryshorttitle]` and `[shorttitle]`
  keep each word's case. A capitalized marker (`[Auth]`) is still accepted as
  an alias of the lowercase one but never written, and `keys pattern` now
  proposes patterns JabRef reads the same way (`[auth][year]`,
  `[auth:lower][year]`). A library storing lowercase markers gets differently
  cased new keys; existing keys are unchanged. The default profile's
  `[auth][year][veryshorttitle]` now gives `Newton1687Philosophiae`, but keeps
  a title's lowercase first word, which the built-in style capitalizes.
- A relative `normalize-journal-table` or `normalize-ltwa-table` setting is
  read from the `.bib`'s folder, as `tex-sources` is, by `normalize`, `lint`,
  and the library style given to an imported entry (`ref import`). It was read
  from the working directory, so the setting failed with `FileNotFound`
  whenever the command ran from anywhere else, such as a project root. A
  `--journal-table` or `--ltwa-table` option is still read as given.
- A journal title that already reads as one of the spellings the tables list
  is kept as written, by `normalize` and by `lint`'s `journal_style_mismatch`.
  The tables' lookup ignores punctuation, so a listed abbreviation was
  re-spelled as whichever list was loaded last: `Zh. Eksp. Teor. Fiz.`, which
  `normalize` itself writes for the full title, became `Zh. Eksp. Teor. Fiz`
  on the next run, and `Cancer Res.` became `Cancer Res`. Normalizing twice
  changed 2,270 bundled titles; it now changes none apart from 63 whose
  abbreviation is another journal's full title (`Endodoncia`). A spelling no
  table lists is still replaced by the mapped one.
- Citation keys decode LaTeX accents before folding them to ASCII. An accent
  command spelled with a letter left that letter in the key (`Pave{\v s}i{\'c}`
  gave `Pavevsic`, `Erd{\H{o}}s` gave `ErdHos`), and `{\AA}` left its name
  (`AAngstrom`); they now give `Pavesic`, `Erdos` and `Angstrom`. A title word
  with an accent no longer splits at it, so `[shorttitle]` on
  `Schr{\"o}dinger` keeps `Schrodinger` rather than `Schr`. Existing keys are
  unchanged, but `lint` now expects the corrected key for such entries.
- `lint`'s `inconsistent_field` no longer expects a field of an entry when the
  other entries from the same journal all lack it too. A journal without issue
  numbers left every one of its papers flagged for a missing `number`, because
  most of the library's other articles have one.
- `enrich` no longer counts an entry as not checked when APS Harvest refused
  its lookup but doi.org answered instead. That warning is now
  `preferred_provider_fallback`, with `checked: true` and the source used
  (`fallback: "doi.org"`). Human output shows a run of identical refusals as
  one line naming the entries, rather than one line each. The `not checked`
  line no longer ends in `(None)` when nothing is worth retrying.

## [0.8.0] - 2026-10-22

Research context, reusable queries and bibliography analysis: read bounded
selections, save their criteria, and explore co-authorship with explicit
identity evidence. Material acquisition reports coverage and recoverable
failures, while compact CLI output reduces the cost of automated workflows.

### Added

#### Editing and interoperability

- `inspect` exposes namespace-specific metadata key suggestions from the engine
  registries, including all concrete normalization keys, alongside the existing
  finite value choices.

- `ref add --no-interactive` accepts an omitted citation key, generating it
  from supplied fields and the library key pattern with collision handling.
  `Bibliography.add_entry(..., key=None, ...)` uses the same implementation.
  Explicit keys and the default interactive CLI behavior remain supported.

- `fields encode FILE FIELD --to latex|unicode` converts supported text accents
  and named characters through surgical field edits, with selection, dry-run,
  diff and stale-write protection. `fields-encoding` stores the default
  direction. Math, unknown commands and capitalization braces are retained;
  unsupported text is reported. This is not full TeX rendering or an ASCII-only
  conversion.

- **Entry field schemas.** `ref schema FILE [ENTRY_TYPE] --json` and
  `entry_types.entry_field_schema()` expose dialect-aware required alternatives
  from lint, additional library-profile requirements, optional editing
  suggestions, and existing custom fields. Unknown types remain editable.

- **Group separators.** Group reads, edits, selectors, analysis, TeX tagging and
  lint share library-wide detection of comma or semicolon memberships. A stored
  JabRef `keywordSeparator` is respected before detection. New libraries default
  to comma; existing semicolon libraries retain their separator. Mixed
  punctuation requires an explicit `groups-separator` setting (`auto`, `comma`,
  `semicolon`) or global `--groups-separator` override.

- **Material-move reports.** `keys generate` and `keys repair` include
  `pinax_materials` in preview and apply envelopes. Generation checks material
  collisions during preview. Repair retains materials under an original
  duplicate key that still exists and reports no move for it.

#### Research context and selections

- `convert --key` / `--where` exports selected references. `--to bib` preserves
  native entry text and includes transitive referenced entries, string
  definitions, preambles and library metadata/comments. Interchange exports
  resolve inherited fields without adding parent entries to the selection.
  Envelopes report selected/exported counts, dependency keys and warnings.
- **Bounded reads.** `ref show --key`, `ref show --where`, and `search` share
  `--select`, `--limit`, `--cursor`, and `--max-chars`. Results distinguish
  missing, omitted and truncated fields, report original lengths, and name
  the keys to re-read under `retrieve_full`. Limits count stored characters,
  not tokens; `--limit 0` only counts. Single-key `ref show` also accepts
  `--select`, `--max-chars`, and `--include`.
- **Snapshot-bound pagination.** Cursors identify both the bibliography and
  selection. A changed bibliography produces `StaleCursor` (exit 2); using
  a cursor for another selection produces `InvalidInput`.
- **Materials and provenance.** `ref show --include materials,provenance`
  returns Pinax materials, resolved `file` links, manifest provenance and
  entry directives, explicitly identifying missing information.
- **Saved queries.** `query list/set/remove` stores named `--where`
  expressions as `query-<name>` metadata. Use `--where 'query "name"'` in
  any selecting command; queries reflect subsequent edits and can reference
  other saved queries. Missing and circular references are refused. Queries
  are validated by `query set`, `metadata set`, and `lint`.
- **Shared selectors.** `ref show --where` reads matching entries in file
  order; `--key` narrows the selection. `verify` (including `--published`)
  and `scrub` now accept `--key`/`--where`. Scrub selects entries before
  removing private content.
- **Citation-aware selections.** `used`/`unused` works in every `--where`,
  using linked `tex-sources`; `corpus split --route` also falls back to those
  sources. No configured sources produces `NoSources`; missing linked files
  produce warnings.
- **Separate search and output fields.** `search --in FIELDS` restricts
  matching; `--select FIELDS` controls returned fields. They combine freely,
  and the response records the applied `bounds`.

#### Bibliography analysis and checks

- **`analyze`** reports offline counts by section: entries and duplicate
  keys, types, years, authors, venues, co-authorship, identifiers, fields,
  groups, lint findings and materials. `--section` selects reports and
  `--top` bounds frequency lists. Counts reconcile with the underlying
  reports, including empty libraries and duplicate-key entries.
- **`coauthors`** maps the selected bibliography's authors, co-listed pairs,
  shared-entry counts, years, citation keys and connected components.
  Repeatable `--focus NAME` shows the focus authors, their collaborators and
  the links among them. Author counts and years cover the whole selection;
  `visible_collaborators` counts neighbours in the displayed graph. Focus
  components and isolates exclude the focus names, with scopes explicitly
  identified in reports.
- **Identity evidence.** Co-author reports list candidate name variants with
  reasons, evidence against a match and affected keys. ORCID annotations in
  `author+an:orcid` support comparisons; conflicting identifiers on one
  normalized name produce warnings with entry-level evidence. Names are
  never automatically split or merged. The usage guide documents review,
  previewed field correction and re-analysis.
- **Network limits and exports.** `--max-authors` (setting
  `coauthors-max-authors`, default 100, `0` for unlimited) excludes large
  author lists from linking while retaining their author counts and keys.
  `--to json|graphml|markdown` exports the network with `--out`, overwrite
  protection, dry-run and diff support. JSON uses `pynakes.coauthors/1`;
  exports retain warnings, scope and exclusion context, with source provenance
  on CLI exports. `analyze --section coauthors` provides a bounded summary
  and propagates network warnings.
- **Focused lint reports.** `--only TYPES`, `--severity`, and `--summary`
  narrow output; `--include-ignored` reveals waived findings. Summaries add
  `by_type` and `issues_omitted`; duplicate-key findings include each entry's
  position under `instances`.
- **Invisible characters.** `lint` reports their code points, names and
  offsets; the `normalize` step `invisible-characters` removes them while
  preserving zero-width joiners and directional marks.

#### Materials and enrichment

- **Collection coverage.** `asset fetch` reports missing requested PDFs and
  their reasons under `coverage`, plus top-level `complete`. `asset check`
  distinguishes linked-file coverage from Pinax material coverage.
- **Fetch diagnostics.** `asset fetch --progress jsonl` streams entry,
  material and retry events to stderr; `--progress none` suppresses the
  terminal bar. Attempts record `stage` and `retryable`; fetched items record
  `artifact` and `source`. `corpus combine --dry-run` lists planned Pinax
  copies under `pinax_materials`.
- **arXiv discovery.** `asset fetch --discover` resolves a missing preprint
  identifier from a DOI and verifies it against arXiv. Confirmed identifiers
  fill an absent `eprint`; ambiguous results are reported and not used.
  Lookups are recorded under `discovered`.
- **PDF reclassification.** `asset check` identifies published PDFs that are
  actually preprints using provenance, DOI or PDF-stamp evidence.
  `asset repair --reclassify` moves them and their manifest records to the
  preprint location.
- **Reviewed enrichment.** `enrich --only-field NAMES` applies selected
  proposed field updates under `--expect-sha256`. Failed provider lookups
  report `checked: false`, rate-limit and retry status, and retry arguments
  under `lookups`, distinguishing failure from a checked absence of matches.

#### Library settings and integration

- New settings are validated through `metadata set` and overridden per run:
  `normalize-months`, `normalize-invisible-characters`, `lint-severity`,
  `pinax-fetch-access`, `pinax-discover-arxiv`, `import-key-source`,
  `verify-published`, and `enrich-published`. Normalization adds `--months`
  and `--invisible-characters`; published-version checks have
  `--published/--no-published`. Settings never enable network access:
  offline enrichment reports `published_skipped_offline` when applicable.
- **Client snapshots.** `inspect --insights` includes `tex scan` and
  `asset check` envelopes from one snapshot. `inspect --origin PATH`
  resolves TeX sources, Pinax paths and file links relative to the saved
  bibliography when inspecting a copy or unsaved editor buffer.
- **Python API.** New modules `pynakes.bounded`, `pynakes.entry_reader`,
  `pynakes.saved_queries` and `pynakes.analysis` expose research reads and
  analysis. `pynakes.analysis` is the public home of `analyze`,
  `coauthor_network`, their report types and co-author configuration helpers,
  with `COAUTHOR_SCHEMA` naming the network document schema. Also added:
  `lint.suppress_findings`, `Bibliography.remove_entries()` for physical
  entries, and `search_entries(search_in=...)` independently of `fields=`.
  API settings resolve as explicit argument, library setting, then default,
  including `fetch_materials(access=None, discover=None)`,
  `import_reference(key_source=None)`, `library_lint_severity()` and
  `library_published()`.
- **Machine-readable contracts.** `capabilities` describes bounded reads,
  saved queries, analysis, material collection and deprecated forms. It also
  publishes `citation_grammar`, matching what `tex scan` counts as a citation.
  Clients compose its pattern fragments; `pynakes.usage` exposes the same
  `CITE_MACRO_NAME_PATTERN`, `CITE_OPTIONAL_ARGUMENTS_PATTERN`, and
  `CITE_KEY_SEPARATOR` constants.
  Deprecated usage emits structured `old`, `new`, `removal` and `message`
  warnings, or stderr warnings outside JSON mode.
- **Evaluation and benchmarks.** Repository tooling adds five agent tasks
  covering ambiguity, duplicate conflicts, concurrent edits, bounded reads
  and co-authorship interpretation, with reference measurements and recorded
  run scoring. Fresh blind runs retain complete responses and final answers;
  historical failures remain documented. Scale benchmarks cover bounded
  reads and analysis on unrelated and dense-surname libraries, recording
  platform, timings and peak traced Python allocations. Evaluation tooling
  is excluded from the sdist.

### Changed

- **Compact automation output.** `--json` emits one compact line;
  `--pretty` restores indentation. Piped help uses plain text while terminals
  retain the Rich layout. Root help includes a job-to-command map.
- **Capability discovery.** `capabilities --json` returns a compact index;
  repeatable `--command PATH` and `--section NAME` retrieve details, and
  `--all` returns the full description. Python `get_capabilities()` is
  unchanged.
- **Duplicate-key conflicts.** `DuplicateCitationKey` includes candidates
  with positions, lines, summaries, differing fields and verified selectors.
  Options begin with `ask_which`; `inspect_all` is replaced by the included
  candidate evidence.
- **Search totals.** `search` computes all matches before applying `--limit`
  and returns pagination metadata with `page.total`. `--no-rank` no longer
  stops scanning early.

### Performance

- Lazy imports reduce command startup work; offline commands no longer import
  the HTTP client unnecessarily.
- `lint` scans each entry's source once and parses author lists once for
  key-pattern checks: about a fifth faster on a 3,000-entry library.
- Reads no longer reparse the bibliography to report an empty change plan.

### Deprecated

These forms still work with warnings in 0.8 and are scheduled for removal in
0.9.0:

- `keys check`: use `lint --only duplicate_key` (`--strict` to gate).
- `tex scan --out`, `--group`, and `--keyword`: use `tex scan` to report;
  select cited entries with `--where used` in `corpus combine`, `scrub`, or
  `fields append`. For example, `scrub refs.bib --where used --out public.bib`.
- `format --entry-order` and `format-entry-order` metadata: use
  `normalize --sort-by` and `sort-order` metadata. Sorting moves entries
  byte-for-byte; `format` warns when it reorders.
- `search --in-field F`: use `--in F --select F`. The deprecated form cannot
  be combined with either replacement flag.

### Fixed

- Published-version enrichment recognizes labelled page ranges in arXiv
  journal references and updates the publication year. Unparsed numeric
  references remain reported evidence instead of becoming journal titles.
- Published-version reports distinguish `newly_found` from `already_present`,
  expose candidate counts by status and clarify their scope. Verification also
  surfaces publication-lookup warnings; the legacy `published` total is
  retained.
- Sorting preserves the relative order of entries sharing a citation key,
  avoiding changes to which entry BibTeX reads.
- PDFs served by arXiv are classified as preprints even when found through a
  DOI route; publisher copies are tried first. arXiv DOIs
  (`10.48550/arXiv.*`) are interpreted as arXiv identifiers.
- Failed DOI landing-page and open-access lookups record the request,
  status and error instead of reporting no attempts.
- APS PDF routes preserve the publisher's journal-prefix spelling, avoiding
  404s from lowercased DOI paths. Institutional access tries the canonical
  route even when the landing page refuses access.
- OpenAlex, Crossref and Semantic Scholar lookups retry HTTP 429 responses
  with `Retry-After` and backoff; API requests are paced to published
  unauthenticated rates.
- Imports remove invisible characters such as embedded byte-order marks
  and zero-width spaces.
- `enrich --published --online` no longer promotes a preprint to `@article`
  without its journal. The promotion now runs before the DOI fill, which
  dropped the journal while the entry was still `@misc`; only the offline step
  that finds a DOI in a URL field still runs first. arXiv journal references
  in the `Journal 14 (1902) 31` order now split into journal, volume, year and
  pages, and a year-like number after the volume is read as the year.
- `ref import` of a DataCite thesis DOI writes the university as `school`
  (`institution` in BibLaTeX) instead of `publisher`, and lists an author the
  repository registered twice only once. Technical reports get `institution`
  the same way. A repeated name in other entry types is kept, since it may be
  two people.
- `ref add`, `ref edit` and the batch `ref.edit` operation accept the standard
  `type` and `key` fields, such as `--field "type=PhD thesis"`. The entry type
  and citation key keep their own options.
- The `AGENTS.md` that `init --agent-guide` writes recommends
  `lint --strict --severity warning`, which does not fail on info findings,
  and says that source bundles are fetched only when `pinax-fetch-policy`
  includes `source` or with `asset fetch --material source`. The guide is
  also shorter.

## [0.7.0] - 2026-10-13

The CLI moves to beta. From 0.7.0, its commands, options, JSON envelope, exit
codes, and error codes change only through a documented deprecation (see
[docs/guides/public-api.md](docs/guides/public-api.md)). To reach a consistent
surface first, this release makes one batch of breaking changes, listed
together below. The pre-0.7 spellings are **removed, not deprecated**: an old
form is a `UsageError`, never silently reinterpreted.

### Performance

- Index duplicate candidates by identifier and author/year, excluding
  conflicting identifiers before comparison while preserving cluster order and
  match rules.
- Reuse string resolution within a parse and skip unnecessary comment and
  concatenation scans, preserving source round trips.
- Add `inspect --insights --json` for group hierarchy, membership, and advisory
  lint from the same parsed snapshot, with independent supplementary errors.

### Release preparation

- Classify pynakes 0.7.0 as Beta; its Python API remains experimental until
  1.0. Release the engine first; editor 0.1.0 Alpha follows independently.
  Internal RC artifacts are validation builds, not a separate publication
  milestone.
- Add the release checklist and audit the loaded package's error
  codes so contract tests work against an installed wheel without `src/`.
- Replace the stale agent-harness requirement with existing contract/workflow
  tests and separately recorded manual acceptance; the old harness was
  deliberately removed in `0ef2951`.

### Breaking changes

- **The library comes first.** Every command that reads one library takes it
  as the first positional: `ref show FILE KEY`, `ref edit FILE KEY`,
  `ref compare FILE KEY`, `ref add FILE [KEY]`, `ref import FILE IDENTIFIER...`,
  `search FILE QUERY`, `asset fetch FILE [KEY]`, `keys generate FILE [KEY]`,
  `tex list/add/remove/clear FILE ...`. Each also accepts `--file`/`-f`, and the
  library may still be omitted when the working directory holds one `.bib`.
  The library slot is chosen by spelling alone (a `.bib` suffix, or a full set
  of positionals), never by whether a file exists, so `tex scan paper.tex` no
  longer reads the `.tex` as the library. A `.bib`-looking token anywhere else
  is a `UsageError` naming the right synopsis, so the old operand-first order
  (`ref show KEY FILE`) fails. `keys usage KEY SOURCES...` takes its TeX
  sources as positionals.

- **One meaning per flag.** Renamed options and values:

  | Command | Before 0.7 | From 0.7 |
  | --- | --- | --- |
  | `ref show` | `--keys` | `--key` |
  | `search` | `--field`, `--show-abstract` | `--in-field`, `--abstract` |
  | `scrub` | `--field`, `--keep-fields` | `--drop-field`, `--keep-field '*'` |
  | `fields protect-title` | `--field` | `--title-field` |
  | `normalize` | `--keys`, `--force` | `--key-generation`, `--ignore-missing-tex` |
  | `normalize` switches | `true/yes/1/false/no/0` | `metadata/on/off` |
  | `init` | `--type`, `--from` | `--dialect`, `--profile-from` |
  | `corpus split` | `--to` | `--route` |
  | `format` | `--stdout` | `--out -` |
  | `keys usage` | `--path` | positional sources |
  | `asset fetch` | `--preprint`, `--published`, `--source`, `--supplement`, `--bestpdf` | `--material preprint\|published\|source\|supplement\|best-pdf` |
  | `asset check` | `--fix`, `--backup` | the new `asset repair` |
  | `groups` | `--context 0/1/2` | `--context independent/refining/including` |
  | `lint` | `--category layout` | `--category formatting` |

  `-f` means `--file` everywhere, including on `ref add`/`ref edit`, where it
  used to set a field (use `--field`).

- **The beta JSON envelope.** `action` is the command path joined by `_`
  (`ref_add`, `ref_import`, `ref_remove`, `tex_scan`, `asset_fetch`,
  `asset_check`, `corpus_combine`, `corpus_split`, `corpus_batch`), replacing
  `add`, `import`, `remove`, `used`, `fetch`, `files_check`, `combine`,
  `split`, and `batch`. `format --check` and `scrub --check` report their own
  action with `check: true` instead of `format-check`/`scrub-check`.
  `warnings` is always a list of objects with `type` and `message`. `lint` and
  `verify` counts move to `summary` (`info`, not `infos`). `file` is always the
  input: `scrub` and `corpus combine` report the written path as `out`, and
  `corpus split` outputs carry `path`. `convert` reports the modifying-command
  keys and honors `--diff` with `--out`. `capabilities` reports `status` and
  `action`, and `tex scan` reports a `plan`. Every envelope that reads one
  library reports its `source_sha256`; `corpus combine`/`split` report
  `sources_sha256`. `asset check` no longer reports `fixed`. The five envelope
  families (modify, create, read, check, error) and the keys each always
  carries are documented in the LLM integration guide.

- **Exit codes and error codes.** Usage errors exit 1 in both output modes
  (they exited 2, the conflict code, without `--json`), and human-mode errors
  and conflicts go to stderr, conflicts listing their options. One catalogue,
  `pynakes.cli_errors`, fixes each code's status and exit code, and
  `capabilities` is generated from it. The nine uncatalogued codes are now
  catalogued or retired. `OnlineLookupRequired` and `ProviderUnavailable` are
  errors (exit 1). `NoTeXSources` is merged into `NoSources`. An invalid choice
  is a `UsageError`, replacing `InvalidKeySource`, `InvalidCategory`,
  `InvalidNamespace`, `UnknownConvertTarget`, and `UnknownConvertSource`.
  Multi-file checks report catalogued codes instead of Python class names. An
  existing group is a `GroupConflict` (exit 2), as an existing key is a
  `CitationKeyConflict`; a missing group is `KeyNotFound` everywhere. `corpus
  batch` errors carry the code the standalone command would report, with the
  failing `index` and `op`.

- **`lint --strict` fails on any finding left after suppression.** It used to
  fail only on errors and stored-profile deviations, so a library could pass
  with hundreds of info findings, and `lint` was the one check whose `--strict`
  did not fail on every finding. `--strict` now means clean: findings the
  library accepts are suppressed explicitly (see `lint-ignore` and per-entry
  directives under Added), and anything else, new findings included, fails the
  `pynakes-lint` hook. Without `--strict`, `lint` only reports. To adopt it,
  waive the accepted findings first, e.g.
  `ref directive refs.bib ignore missing_doi --where 'doi missing and year < 1950'`
  ([#2](https://github.com/maiani/pynakes/issues/2)).

- **The `layout` lint category is renamed `formatting`.** It holds the findings
  `format` fixes: spelling BibTeX ignores, such as `@Article` vs `@article`.
  "layout" suggested whitespace and indentation, which `lint` never reports.
  JSON output (`category`, `by_category`) reports `formatting`.

- **`asset check` only reports.** Reconciling the Pinax manifest moved to the
  new `asset repair` (see Added), so every check command is read-only.

- **Stricter validation.** `groups add-entry` refuses a group the library lacks
  unless `--create` is given. `groups remove-entry`, and `--parent` on
  `add-group`, `move-group`, and `update-group`, refuse a missing group.
  `ref remove KEY` and batch `ref.remove` refuse a key shared by several
  entries (`DuplicateCitationKey`) instead of removing all of them. An existing
  output file needs `--force`: `convert --out`, `tex scan --out`,
  `corpus combine --out`, `corpus split` outputs, `format --out`, and
  `scrub --out` (except in place).

- **Python 3.12 is the minimum.** Python 3.11 is no longer supported; 3.12
  through 3.15 are, and each runs the full suite on Linux, Windows, and macOS.

### Added

- Document `true` and `false` as the standard Boolean metadata values across
  pynakes. Other supported spellings remain nonstandard compatibility aliases;
  existing metadata is not automatically rewritten.
- `inspect --json` exposes `metadata_value_choices`, sharing the engine
  validation registries so clients can offer dropdowns for finite, single-valued
  metadata.
- `asset fetch` reports a `summary` (`requested`, `fetched`,
  `already_present`, `unavailable`, `failed`, `planned`) and one
  `download_failed` warning per failed download; failed items name their
  `artifact`. Skipped and failed materials list `attempts`: each request's
  URL, final URL, HTTP status, content type and outcome, with credentials and
  token-like query parameters removed.
- `asset fetch --strict` exits 1, still emitting the full envelope, when a
  requested material failed or was unavailable; already-present materials
  pass. `asset fetch` is listed in `gate_commands`.
- A skip caused by a missing arXiv id names `pynakes enrich --published
  --online`, which can look one up by DOI.
- Support Python 3.15, with required tests on all three supported operating
  systems and release wheel checks on the newest interpreter.
- Property tests for encoded whole-file fidelity, isolated field edits,
  parseable commits, format/normalize idempotence, and combine/split entry
  preservation; adversarial input and CLI output-policy regression tests.
- **One entry selector on every command that edits entries.** `enrich`,
  `normalize`, `keys generate`, and `asset fetch` now take `--key` and
  `--where`, like `fields`, `format`, and `ref directive`. A lookup for a few
  references no longer has to run over the whole library or be done by hand. A
  `--key` naming no entry is a `KeyNotFound` error; a selection that matches
  nothing writes nothing and warns `no_entries_selected`. A contract test now
  fails any entry-editing command that lacks the selector without a recorded
  reason. `keys generate` had its `--key` removed in 0.6 when its positional key
  became the way to name one entry; it returns as the shared selector.
- **`normalize --only STEP`** runs just the named steps (comma-separated,
  repeatable), and `--key`/`--where` just the selected entries:
  `normalize --key Newton1687,Euler1748 --only journals` abbreviates two journal
  names and changes nothing else. A selection never re-sorts the file or
  rearranges its metadata. A flag for a step that cannot run is refused rather
  than ignored: `--sort-by` with a selection, or `--author-style` with
  `--only journals`. Each step left out is reported under `operations.skipped`.
- **Suppressing accepted lint findings**
  ([#2](https://github.com/maiani/pynakes/issues/2)):
  - **`lint --ignore NAME`** (repeatable) and the **`lint-ignore`** library
    setting leave a finding type (`missing_doi`) or a whole category
    (`consistency`) out of the report and out of the `--strict` gate. The
    command-line names add to the stored ones. An unknown name is refused
    (`InvalidInput`) or, when stored, reported as `invalid_metadata_value`.
  - **Per-entry directives.** A comment directly above an entry,
    `% pynakes: <verb> <args> [-- reason]` (or `@comment{pynakes: ...}`), is a
    setting for that entry alone. The first verb is `ignore`:
    `% pynakes: ignore missing_doi -- the venue assigns no DOIs` makes `lint`
    leave that entry's matching findings out, by finding type or category and
    optionally one field (`missing_profile_required_field:volume`). `lint`
    reports a directive it cannot act on as `invalid_entry_directive` and an
    `ignore` that matches no finding as `unused_entry_directive`. Directives
    move with their entry and survive a JabRef save (checked with JabKit
    6.0-beta.1).
  - **`ref directive FILE VERB [ARGS...] (--key KEYS | --where EXPR)`**
    `[--reason] [--remove]` writes or removes a directive on one entry or a
    whole selection, changing only the directive lines.
  - The lint summary reports a `suppressed` count, so nothing is left out
    silently. The `lint()` Python function still returns every finding.
- **`format-entry-type-case`** (`lower`, the default, or `preserve`) and
  `format --entry-type-case`. Under `preserve`, entry types keep their own
  spelling, so a library JabRef saves as `@Article`/`@InProceedings` no longer
  churns between the two tools, and `format --check` can pass on it. The
  setting governs type case for every command: `normalize` leaves types alone
  (field names are still lowercased), and `lint` reports
  `noncanonical_entry_type_case` only when `format` would recase the type.
  `init --jabref` sets it ([#2](https://github.com/maiani/pynakes/issues/2)).
- **A write precondition.** Every envelope that reads a library reports
  `source_sha256`, the digest of the library as that invocation read it, and
  every modifying command accepts it back as `--expect-sha256`. When the file no
  longer has that digest, the command exits 2 with an `ExternalModification`
  conflict carrying `expected_sha256` and `source_sha256`, and writes nothing.
  Passing back the digest a `--dry-run` reported means an edit made between
  preview and approval is never overwritten.
- **`asset repair`** reconciles the Pinax manifest with the material files that
  exist, with `--dry-run` and a `--diff` of the manifest. It changes only the
  manifest: no material file and no byte of the library.
- `format --out PATH` writes the formatted library elsewhere, leaving the input
  untouched (`--out -` writes it to stdout).
- `lint` reports a `crossref`, `xref`, `xdata`, `related`, or `entryset` value
  that names a key the library lacks, as `missing_reference_target`.
- Enumerated options are validated choices, listed in help and
  `capabilities`: the `normalize` switches and styles, `init --dialect`,
  `convert --to/--from`, `ref import --key-source`, `metadata --namespace`,
  `lint --category`, `groups --context`, `asset fetch --material`.
- `capabilities` describes the positional convention.
- Generated command reference from the live CLI, including every argument,
  option, choice and per-command stability marker in `capabilities`.
- CI execution of all offline shell walkthroughs in README, quickstart and
  usage, with network access blocked and disposable example libraries.
- Network and privacy guide covering transmitted identifiers/free-text,
  providers, User-Agent, optional caches and `PYNAKES_APS_API_TOKEN`.
- Documentation of `init --agent-guide`, which writes an agent guide when
  creating or enabling a Pinax library without overwriting an existing guide.
- `groups remove-group` reports `removed_groups`: every group node the removal
  takes, the group and its descendants, by name in tree order, alongside
  `removed_count`.
- `asset fetch --dry-run` names what a real run would request: each `would
  fetch` item in `skipped` carries a `planned` list with the artifact kind,
  destination path, the DOI or arXiv id it would be requested by, and
  `fallback` for the best-pdf preprint fallback.
- `groups rename-group --members` also moves the group's members: every entry
  whose `groups` field names exactly the old name is rewritten to the new one,
  only those lines change, and the new name is never listed twice in an entry.
  The envelope adds `members` and `members_renamed`, the moved keys in file
  order. Without the flag a rename still edits only the hierarchy, and
  `remove-group` still keeps memberships. Python API:
  `Bibliography.rename_group_members(old, new)`.
- `keys rename` reports the Pinax material files it moves as
  `pinax_materials`, dry run included, and a dry run refuses a material move
  whose target already exists, as the write always did. Python API:
  `FileStore.plan_material_rename()` and `Bibliography.planned_pinax_renames()`
  return the planned moves without touching disk.

### Changed

- Describe pynakes as a reference management engine for BibTeX and BibLaTeX
  bibliographies and their research materials across package metadata, CLI
  discovery and core documentation. Center reference curation, citation tracking
  and optional material provenance; distinguish implemented workflows from
  planned Library/Catalogue APIs.
- Validate public network destinations and every redirect, pin DNS results for
  connections while preserving Host/TLS names, warn on HTTPS downgrades, cap
  metadata responses at 8 MiB, and bound retry/redirect/stream progress by a
  shared deadline. Custom injected openers retain their own transport policy.
- The overall network deadline now also bounds DNS resolution and every socket
  read and write. A stalled resolver or a server trickling response headers
  fails the fetch at the deadline instead of holding it open. A custom
  `urlopen`-style opener's response is read in bounded `read(size)` chunks,
  so its size cap holds without buffering the whole body, and the deadline is
  checked between chunks.
- Scrub additional reference-manager bookkeeping and recognizable local paths,
  plain working comments between entries, and comment lines inside entries;
  preserve literal percent signs and explicit keep options.
- `inspect` reports the encoding of a file with a byte-order mark by its codec
  name: `utf-8-sig`, `utf-16-le`, `utf-16-be`, `utf-32-le`, or `utf-32-be`.
  A UTF-8 file with a mark used to report `utf-8`.
- **`ref import` follows the library's declared style.** An imported entry is
  given the library's `normalize-*` settings and JabRef saveActions (journal
  and author style, title protection, and the rest) and its `format-*` layout,
  such as aligned `=`. It used to arrive with full journal names and compact
  layout in a library that abbreviates and aligns, so `lint` flagged it at once.
  Only the new entry changes, and a library that declares none of these
  settings gets the entry as before.
- `normalize` no longer loads the bundled journal tables when no journal style
  is configured (the default), which saved about 0.4 s per run. With a style,
  the 66,000 bundled rows are parsed once per process instead of on every call.
- `ref compare` without `--online` no longer tells CLI users to pass
  `online=True`.
- Every guide's examples use only the 0.7 forms.

### Removed

- **The pre-0.7 command forms** listed under Breaking changes, without a
  deprecation period, along with the alias machinery in `pynakes.cli_surface`
  and the `deprecations` block of `capabilities`.
- **Python API:**
  - `pynakes.importer.arxiv_entry` and `fetch_arxiv_record`, which nothing
    called: `import_reference` and `prepare_imported_reference` resolve arXiv
    identifiers. The `pynakes.importer.ArxivRecord` re-export went with them.
  - `pynakes.importer.IDENTIFIER_KINDS`, an unused set of the identifier-kind
    constants; the constants themselves remain.
  - `pynakes.importer.extract_doi_from_journal_url`, a wrapper of
    `pynakes.providers.url_resolvers.extract_publisher_doi`, and
    `pynakes.importer.entry_from_bibtex`; a DOI import parses provider BibTeX
    through `import_reference` or `prepare_imported_entry`.
  - `Bibliography.import_doi`: `Bibliography.import_reference` accepts a DOI
    and does everything it did.
  - `pynakes.metadata.library_database_type`, an alias of `library_dialect`,
    and `pynakes.interchange.FORMATS`, an alias of `IMPORT_FORMATS`.
  - `pynakes.group_tree.add_to_group_tree` and `remove_from_group_tree`,
    identical to `pynakes.groups.add_to_group` and `remove_from_group`;
    `pynakes.group_tree.entry_group_names`, identical to
    `pynakes.groups.entry_groups`; and `resolve_effective_groups` and
    `entry_computed_groups`, which nothing outside the tests called.
  - `pynakes.keys.has_duplicate_keys` and `duplicate_key_counts`: call
    `lib.entries.duplicate_keys()`, which they wrapped.
- **Pinax: the `preprint_canonical` flag.** Nothing could set it except by
  editing `.pinax/manifest.json` by hand, and `asset fetch` never initialized it
  as the guide claimed. The canonical copy is now always the published PDF,
  falling back to the preprint and its source when there is none. `inspect
  --json` no longer reports `preprint_canonical`, and new manifest rows no
  longer carry it; a flag left in an existing manifest is ignored.
- **The agent beta-evaluation harness** (`tests/agent_eval/`, its test, the
  `agent_eval` pytest marker, and the Agent Beta Eval guide). It ran only by
  hand against one agent CLI, and its regular test checked the harness rather
  than pynakes. The JSON envelope contract is guarded by
  `tests/test_contract.py`.

### Fixed

- `asset fetch --access institutional` and supplement discovery look up the
  publisher landing page through the same guarded HTTP client as every other
  request (public destinations only, redirects included; address pinning; one
  deadline; a size cap; no environment proxies). The lookup used an unguarded
  client before.
- The Pinax provenance manifest records a downloaded file's source URL without
  userinfo, fragment, or token-like query parameters, using the same redaction
  as `attempts`; existing manifests are left unchanged.
- When `asset fetch` stored an arXiv preprint PDF and the source download or
  extraction then failed, the PDF is listed in `fetched` and the source in
  `failed` (`artifact: "preprint_source"`). The PDF used to be missing from the
  report, and a first run on a new library could drop `pinax-files-dir` while
  the PDF stayed on disk. `ArxivFetchError.partial` holds what was installed.
- The Pinax and network guides say institutional access relies on network
  location (campus network or institutional VPN); `HTTP(S)_PROXY` is not used.
- Published-PDF downloads prefer an APS article's canonical
  `https://journals.aps.org/<code>/pdf/<doi>` URL over legacy `link.aps.org`
  and `harvest.aps.org` links, try `https://` before a plain `http://` URL,
  and fall back through the candidates. Each URL gets one guarded GET; the
  separate probe request, which bypassed the network policy, is gone.
- `best-pdf` falls back to the preprint when the published download fails,
  not only when it is unavailable.
- Malformed interchange imports are clean `ValueError`s (a JSON error envelope
  from `convert --from`), never a `TypeError`, `RecursionError` or raw XML
  parse error. This covers CSL-JSON that is not an item or array of items,
  non-text CSL name parts, nesting deep enough to exhaust recursion, and
  malformed MODS. MODS imports and arXiv/NCBI responses that declare XML
  entities are refused, which rules out entity-expansion bombs.
- A socket error from a provider metadata lookup through an injected opener
  is a `ProviderFetchError`, not an unhandled `OSError`.
- Reject nonportable Pinax citation-key paths and case-colliding keys; refuse
  symlinks in material copies and installed source trees.
- Sync source-tree contents before atomic installation and make provenance
  manifest backups synced, atomic and numbered.
  On Windows, files are synced through a handle with write access, because
  `fsync` fails on a read-only handle there; installing a source tree no longer
  fails with `EBADF`.
- Rewrite fully braced citation-key references on rename; count escaped braces
  consistently during wrapping; refuse unbalanced external field values before
  editing or constructing imported entries.
- Decode completion libraries, conversion inputs and previous-output diffs with
  the library encoding rules, including BOM and Latin-1 detection.
- Exit cleanly when stdout is closed instead of trying to write an error
  envelope to the same broken stream.
- A value with an unmatched `{` or `}` was accepted and could leave a file that
  no longer parsed. `fields set`/`append`, `ref add`/`ref edit --field`,
  `corpus batch`, the `groups` commands, and `metadata set` now refuse it with
  `InvalidInput` before anything is staged. Braces count as the parser counts
  them, escaped ones included.
- `asset check` reported a Pinax store as clean when `.pinax/manifest.json` was
  missing, while `asset repair` recorded the material files it found. It now
  reports that drift, and `asset check --strict` fails on it.
- Auto-detection and `format --recursive` skipped any file whose name ended in
  `notes.bib`, so a library named `notes.bib` or `LectureNotes.bib` was ignored.
  Only the `<jobname>Notes.bib` that REVTeX generates is skipped now, recognized
  by its name and its `@CONTROL{REVTEX4…}` entry, and when it is the only `.bib`
  present the error names it.
- A UTF-16 or UTF-32 library parsed as zero entries. A byte-order mark (UTF-8,
  UTF-16, or UTF-32, either byte order) now sets the encoding, and writes keep
  the mark and encoding, so an unmodified file still round-trips byte for byte.
- A UTF-8 file with one stray byte was silently read as Latin-1, so every
  accented character became mojibake that the next write saved. Such a file,
  and one with a NUL byte but no byte-order mark, now fails with `ParseError`
  naming the line. A genuine Latin-1 file, with no UTF-8 multi-byte characters,
  still loads as Latin-1.
- `--backup` overwrote the previous backup. The first is still `<file>.bak`;
  later ones go to `<file>.bak.1`, `<file>.bak.2`, and so on. `asset repair
  --backup` follows the same rule for `manifest.json.bak`.
- A save that reported success could, after a crash or power loss, leave the
  library empty, truncated, or still the old version. Atomic writes now sync
  the temporary file before renaming it into place, and on POSIX sync the
  directory afterwards.
- Writing a file changed its ending: a library without a final newline gained
  one, a CRLF file whose last line ends in LF gained an extra CRLF, and a
  whitespace-only file was written back empty. The file's own ending is kept,
  also when an entry is appended.
- Large libraries took quadratic time: finding an entry's line number counted
  every line before it, and looking an entry up by key scanned the whole
  library, so a 20,000-entry file never finished parsing. Both are now linear
  in total; 20,000 entries parse in under 3 s, and `lint`, `format --check`,
  and `normalize` scale with them. Line numbers now count only `\n`, `\r\n`,
  and `\r` as line breaks, as editors do, rather than also `\f`, `\x85`, and
  Unicode line separators.
- Editing a field that followed a value containing a braced quote, such as the
  umlaut in `K{\"o}rper`, appended a second copy of the field instead of
  replacing the first. The field scanner took the `"` for the start of a quoted
  value and stopped seeing field names for the rest of the entry. `normalize`,
  `enrich`, `fields`, and every other command that edits fields were affected.
- `capabilities` listed only some of the commands that accept `--where`; its
  `predicate_grammar.used_by` is now read from the live commands.
- `capabilities` now lists `--file`/`-f` on the 47 commands that take it (the
  schema was read before the option was wired in), the `--no-…` half of every
  flag pair, and integer options as `integer` instead of `string`. A bounded
  integer option (`ref find --limit`) is `integer` on click 8.1 too, which names
  that type differently.
- A comment directly above an entry, an `@comment{...}` block or a `%` line with
  no blank line before the entry, now stays with that entry. Before, commands
  that drop or move entries treated it as a free block, so a note or a linter
  suppression silently attached itself to a different entry: `ref remove` and
  `dedupe merge` left it above the next entry, `format --entry-order` and
  `normalize --sort-by` left it behind while its entry moved, and `corpus split`
  copied it into every output. It is now removed with its entry, written
  directly above it wherever the entry lands, and sent only to the output that
  receives it. A comment separated from the next entry by a blank line is a
  free comment as before. With `--block-order preserve`, an attached comment
  is no longer a barrier to sorting.
- `keys rename` left `crossref = {Old}` pointing at a key that no longer
  existed. Renaming a key now updates every `crossref`, `xref`, `xdata`,
  `related`, and `entryset` value that names it, as do `keys generate` and
  `dedupe merge` (which points them at the surviving entry).
- The `corpus batch` `ref.edit` operation now validates its input as `ref
  edit` does: field values are trimmed, an invalid field name or a `key`/`type`
  pseudo-field is refused, a field cannot be both set and cleared, and an
  unknown citation key is an `InvalidInput` error. Before, an unknown key
  surfaced as an `InternalError`, and an invalid field name was written into
  the file.
- `format` left two blank lines after a `%` comment where one was meant.
- `convert` to CSL-JSON, MODS, RIS, or EndNote exported a `journal` holding
  only whitespace as the container title instead of the `journaltitle` or
  `booktitle` behind it.
- On Windows, saving a library failed outright when JabRef, an editor, a backup
  tool, or antivirus held the file open at the moment of the final rename. The
  rename is now retried for about a second and a half before the write is
  reported as failed. Pinax material writes and the provider cache get the same
  retry.
- On Windows, `init --agent-guide` wrote `AGENTS.md` in the locale's code page
  with CRLF line endings, mangling the template's non-ASCII text. It is now
  UTF-8 with LF endings on every platform, like every other file pynakes writes.
- Titles imported by DOI kept the publisher's MathML, JATS or HTML markup
  verbatim (`<mml:math ...><mml:msub><mml:mi>Fe</mml:mi>...`, `<i>LC</i>`).
  Every import, `--fetch` and `enrich` route now converts title-like fields to
  LaTeX: a chemical formula becomes `Fe$_3$O$_4$`, a symbol becomes inline math
  (`$p$`, `$\kappa$`), italics become `\textit`. `normalize` converts markup
  already in a library (whatever the title-protection setting; a field the
  file's JabRef `html_to_latex` saveAction owns is left to it), `lint` reports
  it as `title_markup`, and `verify --online` compares titles after the same
  conversion, so a formula no longer reads as a title mismatch. A title
  mismatch now quotes both titles and points to `ref compare`.
- `fields protect-title` (and `normalize`'s title protection) inserted braces
  inside markup and into control sequences (`\{LaTeX}`), protected only the
  first part of a formula (`{KV}$_2$Se$_2$O`, leaving `Se` and `O` to a
  sentence-case style), and missed digit-led tokens such as `2D`. A formula is
  now protected whole (`{KV$_2$Se$_2$O}`), math with capitals is protected
  (`{$T_1$}`), `2D`/`3D` are protected, and markup, control sequences and URLs
  are left alone.
- `normalize` with key generation (and `keys generate --all`/`--key`/`--where`)
  renamed entries whose `% pynakes: ignore citation_key_pattern_mismatch`
  directive marks their key as deliberately off-pattern. Those keys are now
  kept; naming the one key (`keys generate FILE KEY`) still renames it. Keys
  cited in linked `tex-sources` were already rewritten there, not silently
  broken.
- Human output printed only "N warning(s)." (`normalize`, `convert`) or nothing
  at all for a command's warnings, whose text reached only `--json`. Every
  command now prints each warning's message (`warning: Regenerated 3 key(s):
  ...`) unless its own output already states it.
- `enrich --published` without `--online` reported "Enriched 0 entries" as if
  it had checked. It now fails with `OnlineLookupRequired`, as `ref find` does.
- A field added to an entry (`ref edit`, `enrich`, `fields set`, ...) was
  written as `name = {value}` with two leading spaces and no trailing comma,
  whatever the entry's layout. It now takes the entry's indent, its `=` column
  when the entry is aligned (`format-alignment: equals`), and its trailing-comma
  style.
- Author normalization dotted a single initial (`Euler, L` to `Euler, L.`) but
  not spaced ones: `Euler, L P` stayed as it was. Each is now dotted
  (`Euler, L. P.`).
- `verify --online` reported a DOI lookup that doi.org kept throttling
  (HTTP 429 through every Retry-After-honouring retry) as an entry error, as if
  the entry were wrong. It is now a `rate_limited` warning saying the DOI went
  unchecked and suggesting a lower `--concurrency`; the transport raises
  `ProviderRateLimitedError` (a `ProviderFetchError`) for it.
- `lint` reported a former `pynakes-meta` key (`fetch-policy`, `files-dir`,
  `protected-terms`, `journal-table`, `ltwa-table`) only as unrecognized. It
  now names the replacement (`pinax-fetch-policy`, ...) with the
  `metadata set`/`metadata remove` commands that migrate it, and checks the
  value against the replacement's grammar, so `fetch-policy: prepring` is
  reported as an invalid value too.
- `asset fetch` reported an arXiv-only entry whose preprint PDF and source were
  in place as "no DOI", as though nothing had been checked. It now says
  "materials already present (no DOI for a published version)". Its terminal
  progress also tracks the entry queue, so a long run of skipped entries no
  longer shows nothing until the end.
- `fields protect-title` reported only a count of changed entries; its human
  output (dry run included) now lists each changed entry with its protected
  value.
- After `enrich --published` backfilled `eprint`/`archiveprefix` on the articles
  that have a preprint, `lint` reported every other article as missing them
  (`inconsistent_field`). Preprint provenance (`eprint`, `archiveprefix`,
  `primaryclass`, `eprinttype`, `eprintclass`, `updated`) is now treated like
  publisher decoration, whose absence is not a gap.
- `asset fetch --dry-run` created the Pinax files directory; a dry run now
  creates nothing.
- `asset fetch` no longer records `pinax-files-dir`, or leaves an empty store
  directory, when nothing was fetched; a dry run with nothing to fetch no
  longer plans that change.
- `groups rename-group` renames a group to a different case of its own name
  (`Optics` to `OPTICS`, with or without `--members`) instead of failing with
  `InvalidInput`. Renaming or adding a name that differs from another group
  only in case is a `GroupConflict`.
- `groups add-group` and `update-group --color` refuse a colour JabRef cannot
  read with `InvalidInput`; hex digits are accepted bare or after `#` or `0x`.
- A membership that differs from a declared group only in case (`optics`
  beside `Optics`) is listed as its own group and can be removed.
  `groups list-entries` includes descendants whatever case the name is given
  in, and lists a flat-only group's members when a tree exists.
- CSL-JSON import ignores a malformed `issued` date instead of crashing, and
  drops nameless authors and editors instead of writing an empty name.
- The usage guide documents `--` for citation keys, group names and queries
  that begin with `-`.
- Documentation now describes the beta compatibility/deprecation policy,
  default journal preservation, Pinax presence checks without checksum
  verification, manifest repair, explicit network authorization and actual
  conflict envelopes. README links work on PyPI; shell completion no longer
  passes an ignored shell-name argument. Terminal help uses single backticks.
- Removed the placeholder documentation URL; docs remain built and checked
  locally and in CI without advertising a deployment that does not exist.

### Build

- CI tests every operating system and Python version the package metadata
  claims, and adds a job that installs each runtime dependency at its declared
  floor.
- Releases are checked before anything is published: the tag must match the
  package version and be on `main`, and `CHANGELOG.md` must have a section for
  it. The suite then runs against the built wheel on all three operating
  systems, and the package reaches PyPI before the GitHub release is created.
  Running the workflow by hand performs a dry run.
- Contract tests (`tests/test_contract.py`) read the live command tree and
  enforce the CLI surface: every command's positional signature, one shape per
  flag spelling, an envelope-schema check of every command's `--json` output,
  error codes catalogued in both directions, and `capabilities` matching the
  options the CLI parses.
- The suite runs in about 25 s with coverage, down from about 250 s: network
  retry backoff no longer sleeps in tests, `normalize` no longer reloads the
  journal tables, and coverage uses the `sys.monitoring` core (coverage ≥ 7.10).
- A pinned ty type-checks in CI, pre-commit and the contributor checks.
  Existing annotation debt is recorded per module and rule as a baseline in
  `pyproject.toml`; the baseline must shrink rather than grow, and every other
  module must type-check clean.
- Ruff now flags text I/O without an explicit encoding (`PLW1514`). Dependabot
  watches GitHub Actions and pip. The `dev` extra declares `pyyaml` and `ty`
  and bounds `ruff`, and the `docs` extra bounds `mkdocs` below 2.
- The editor job installs the engine before running the extension's tests. Its
  CLI contract tests had skipped on every run for want of the engine's
  dependencies; `PYNAKES_REQUIRE_ENGINE` now makes that a failure in CI.
  `pixi run test-extension` installs the engine too.
- The package version comes from git through setuptools-scm instead of a
  number written in `pyproject.toml`. A checkout at tag `vX.Y.Z` is exactly
  `X.Y.Z`; between tags it is the next minor release with the distance and
  commit, such as `0.7.0.dev12+g1a2b3c4`. A development install used to report
  the last release while running unreleased code, which hid why it behaved
  differently from that release. Building from a checkout now needs its git
  history and tags; CI fetches them. A release checks that the built wheel and
  sdist carry the tag's version, and a dry run checks `CHANGELOG.md` for the
  version the next release would have. The sdist ships the same files as before.

### Editor

The VS Code extension now keeps its own changelog,
[clients/vscode/CHANGELOG.md](clients/vscode/CHANGELOG.md), and its own version
(0.1.0).

## [0.6.5] - 2026-09-30

A stop-ship release: every fix below either damaged files, broke an install, or
let a crafted library act outside itself. Each has a regression test.

### Fixed

- An edit could write a truncated, unparseable library. The field locator
  counted braces but not quotes, so `ref edit` on an entry whose quoted value
  contained text such as `title =` edited the inside of that value. The
  locator now uses the same top-level scanner as the rest of the editor, which
  also skips commented-out assignments such as `% title = {Draft}`.
- Commits are now re-parse-validated before they replace the file, as the help
  always said. A staged text that does not parse is refused with nothing
  written, where the unparseable text used to reach disk.
- Adding a field after a last field carrying a trailing `% comment` put the
  separating comma inside the comment, so the new field was swallowed into the
  previous value. The comma now follows the value itself.
- A field repeated within one entry now reads as its first value, as BibTeX
  reads it; the parser used to keep the last one while `ref edit` changed the
  first.
- CRLF libraries keep their line endings. Opening a library re-read it in text
  mode, which turned CRLF into LF: `ref add` and `metadata set` then left mixed
  line endings, `ref remove` fell back to a whole-file rewrite that dropped text
  between entries and moved metadata blocks, `--diff` marked every line, and
  `format` always reported a change. The library is now read once, as bytes,
  and that one read also serves the change fingerprint, so an edit saved
  between the parse and the fingerprint can no longer go undetected.
- Saving keeps what the user set up at the destination. A symlinked library is
  written through to its target instead of being replaced by a regular file;
  the file keeps its permissions instead of the temporary file's 0600, as does
  a `.bak`; and a read-only library is refused rather than overwritten. Pinax
  materials keep their permissions too, but a symlinked material is still
  replaced, never written through, since its target may lie outside the store.
- `convert --out`, `tex scan --out`, and `corpus split --to` refuse an output
  path that is also one of their inputs (`OutputIsInput`), which used to
  destroy the input library or manuscript. The same three commands reported a
  write that failed as a success, exiting 0 with "Wrote N entries"; they now
  exit 1 with `IOError`, and `corpus split` lists the outputs already written.
- `keys rename`, `keys generate`, and key regeneration in `normalize` rewrote
  the TeX sources before committing the `.bib`, so a failed commit left the
  manuscript renamed and the bibliography not. The rewrites are now staged and
  applied after the `.bib` commit; before anything is written, every source is
  checked to be unchanged, writable, and able to hold the new key in its
  encoding. Through the Python API, `Bibliography.rename_citekey` likewise
  writes its TeX sources at `commit()` rather than immediately.
- TeX rewrites preserve the manuscript: sources were read with replacement
  characters and written back as UTF-8 with LF, so a latin-1 `.tex` lost its
  accented characters and a CRLF one its line endings. Only the rewritten keys
  change now.
- `ref remove` deleted an entry's Pinax materials before committing the `.bib`,
  so a failed commit cost the materials and kept the entry. Materials are
  deleted after the commit.
- `groups` hierarchy commands wrote JabRef's `grouping` block without JabRef's
  second level of quoting, so JabRef could not read the groups back. Group
  fields are now separated by `\;` on disk, exactly as JabRef writes them, and
  reading a JabRef explicit group no longer adds its terminator as a member.
- Nothing escapes as a traceback any more: a malformed import document, a
  structure nested too deeply, and an invalid regular expression are
  `InvalidInput`; a duplicate-merge conflict inside `corpus batch` is the same
  exit-2 `DedupeConflict` that `dedupe merge` reports; and anything unforeseen
  is `InternalError`.
- Shell completion completed the first positional argument whatever had been
  typed: typer 0.26 and later vendor their own click, so the check for an
  argument already given never matched.
- The shipped `pynakes-files-check` pre-commit hook ran `pynakes files check`,
  a command renamed in 0.5.0, and failed for everyone who enabled it. It now
  runs `pynakes asset check`; its id is unchanged.
- On Windows, the Pinax scratch sweep probed for live processes with
  `os.kill(pid, 0)`, which there sends Ctrl+C rather than probing.

### Security

- A committed `.pinax` or `.pinax/tmp` symlink made the scratch sweep delete the
  contents of the link's target, from `asset check --fix`, `ref remove`, or a
  key rename. Pinax refuses symlinked bookkeeping directories, and the sweep
  only ever removes pid-named scratch directories.
- A library's `tex-sources` metadata could point a key rename at any `.tex`
  file on disk. Declared sources must now lie inside the project — the
  enclosing git work tree, or else the `.bib`'s directory; sources named on the
  command line may still lie anywhere.
- `@string` expansion was exponential: a few hundred bytes of chained
  definitions hung every command. Each macro now expands once, and an
  expansion past one million characters stays literal.
- A regular expression in a library's JabRef key patterns ran unbounded, so a
  crafted library could hang `lint` or `keys generate`. Patterns shaped for
  catastrophic backtracking, and backreferences, are now treated as an
  unrecognized modifier instead of being run.
- Downloads and arXiv source bundles were unbounded: half a megabyte of gzip
  could unpack to gigabytes or to hundreds of thousands of files. Downloads are
  capped at 512 MiB, and a source bundle at 1 GiB unpacked and 20,000 files.

### Changed

- The minimum versions are now `typer>=0.26.0` and `rich>=13.8.0`. The previous
  floors could not work: pynakes imported a module that exists only from typer
  0.26, and typer 0.12 cannot read its type annotations. pynakes no longer
  imports any private typer module.
- New error codes `OutputIsInput` and `InternalError` are listed in
  `capabilities`.

## [0.6.4] - 2026-09-24

### Added

- `scrub` writes a public copy of a library with its private content removed —
  the step before a `.bib` goes to arXiv, into a submission bundle, or into a
  public repository. The input is read-only and `--out` names the copy (give it
  the input path to scrub in place); `--check` reports and exits 1 instead of
  writing, for a submission or CI gate.

  A working library carries more than bibliographic record: reading state and
  priorities, local filesystem paths, personal notes, the group tree that
  organizes someone's own shelf, and the settings blocks the tooling keeps.
  Preparing a release meant clearing fields one at a time and then deleting the
  header blocks by hand, because no command removed a whole comment block —
  `metadata remove` reaches one key at a time, and a hand-edited header is
  exactly the place a private group name survives into a public file.

  Three kinds of content go by default, each independently switchable: private
  entry fields (bookkeeping, reading state, personal annotation, local paths,
  and `groups`), every `jabref-meta`/`pynakes-meta` block, and free comments.
  What counts as private stays the library's call — `--field` and `--keep-field`
  adjust the set (globs allowed), `--keep-fields`/`--keep-comments`/
  `--keep-metadata` spare a whole kind, and `scrub-fields`,
  `scrub-keep-fields`, `scrub-comments`, and `scrub-metadata` metadata record a
  policy once. Bibliographic content is never removed unasked: `abstract`,
  `keywords`, and `note` stay unless named.

  Removals are surgical, so everything kept is byte-for-byte identical and the
  released copy is reviewable as a diff of its source. Chain it after `tex scan
  --out` to release only the entries a manuscript cites. `pynakes.scrub` is the
  public API, and `Bibliography.scrub()` stages it like any other operation.

- `ref find "<reference text>" --online` resolves a reference written out in
  prose — author, title, venue, year, in any order — to the records a
  bibliographic index actually holds, and reports them with the index's own
  relevance score. Read-only; a candidate is imported by its DOI.

  Every other way into a library starts from an identifier, which is a claim
  that can be checked: `ref import` either resolves it or does not, and
  `verify --online` compares an entry against what the registrar holds. A
  reference written out as text carries no such claim, and pynakes had no way
  to ask whether one described anything real. That gap matters most where
  references arrive already written out rather than copied from a publisher
  page — the shape a conversational assistant produces, and produces just as
  fluently for a paper that was never written.

  The command marks candidates that plainly match (the title occurs in the
  given text, or the index scored one far above the rest) and says so when none
  does. It stops there on purpose: an empty result is evidence that the index
  has nothing close, not proof the work is fictitious, since an obscure or very
  recent reference also matches nothing. `pynakes.lookup` is the public API.

- `ref import` accepts several identifiers in one call, and reads them from
  stdin with `-` (one per line, `#` comments and blank lines skipped). They
  resolve together and commit in one write, and each is reported separately:
  one that does not resolve no longer stops the others. That is the point
  rather than leniency — a reference list produced by a conversational
  assistant routinely names a work that does not exist, and identifying which
  one is the useful answer, where stopping at the first would hide the rest.
  An identifier already in the library is reported as skipped rather than as a
  conflict, since exit 2 is for a question only the caller can answer and the
  remaining identifiers still have to resolve. With `--json`, `results` carries
  a record per identifier. A single identifier keeps its previous behavior
  exactly, envelope included. The library may now also be named with `--file`,
  since the identifier argument is variadic; a trailing `.bib` positional still
  works.

- `corpus batch` gained the operations its vocabulary was missing: `fields.set`
  — the one member of the `fields` family that could not be batched, while
  `rename`, `move`, `append`, `clear` and `protect_title` all could — plus
  `ref.add`, `ref.edit`, `ref.remove` and `dedupe.merge`. A batch is the right
  shape for a set of related changes because it is previewed as one diff and
  approved as one decision, and it could not previously express "add these two,
  drop that one, retag the rest" at all. `ref.import` stays out deliberately: it
  reaches the network, so what it returns depends on when it was asked, and a
  batch that cannot be replayed to the same result is not something one approval
  can stand for. `ref.remove` in a batch leaves Pinax materials on disk, because
  deleting them is a filesystem act that cannot join an in-memory commit.

- `dedupe merge --key` merges only the duplicate clusters containing the named
  citation keys, leaving every other cluster in the file untouched. Merging was
  all-or-nothing, which is the wrong shape for the decision it encodes: judging
  two records to be the same work is done one pair at a time, after looking at
  them, and accepting every other merge in the file as the price of resolving
  one is not a choice a reviewer should have to make. The selector is the same
  comma-separated, repeatable `--key` the rest of the CLI takes. A key that
  belongs to no cluster is an error rather than a silent no-op, since the caller
  believed it named a duplicate.

### Fixed

- `_finish_create`, the shared file-creation envelope, always wrote UTF-8; the
  in-place commit path has always written a library back in its own encoding.
  It now accepts the encoding to write with, and `scrub` passes its source
  library's, so a non-UTF-8 library's public copy is not silently transcoded.
  The other creating commands (`init`, `corpus combine`, `corpus split`, `tex
  scan --out`) keep their UTF-8 default; for a command with several inputs,
  which encoding the output inherits is a decision that needs making rather
  than assuming.

- `ref remove` emitted its warnings in the `diff` field and dropped them from
  `warnings`. It passed them into `_finish_mod`'s `diff_text` parameter
  positionally, so `--diff` produced the warning list instead of a diff — and
  when there were no warnings, produced nothing at all — while "citation key not
  found; skipped" never reached the envelope any caller reads. Both halves of
  the modifying-command contract were wrong for this one command. Everything
  after `human` in `_finish_mod` is now keyword-only, so the mistake cannot
  recur in the other twenty-nine callers.

- `ref add` reported a citation key that already exists as an exit-1
  `InvalidInput` error, while `ref import` reported the identical situation as
  an exit-2 `CitationKeyConflict` with the options that resolve it. A taken key
  is a decision for the caller — both choosing another key and appending anyway
  are legitimate, and `ref add` has `--allow-duplicate` for the second — so it
  is a conflict, not a malformed request. `ref add` now emits the same envelope
  as its sibling, and a client can branch on the situation without knowing which
  of the two commands produced it.

- `asset fetch --source` failed on old single-file arXiv submissions with "not
  a readable tar archive". arXiv's e-print endpoint serves a multi-file
  submission as a gzipped tar, but a submission that was one file as that file
  gzipped, with no tar around it — common among 1990s and early-2000s papers.
  The source is now installed as that one file in `<citekey>.source/`, under the
  name the gzip header records (`paper.tex`), or `main.tex` when the header
  records no plain file name; a recorded path is reduced to its final
  component, so it cannot place the file outside the source directory.

  A truncated or damaged download also escaped as a bare `EOFError`, because
  `tarfile` does not wrap it, so one bad source aborted the whole fetch run
  instead of failing that entry. It is now an `ArxivFetchError`, reported
  per entry like any other unreadable archive.

- `ref import` of an old-style arXiv id (`<archive>/<YYMMNNN>`) failed with
  "HTTP 406". arXiv's API front end now refuses any query string containing a
  slash, and every old-style id has one. The import already had the route that
  avoids it — the same work's DataCite DOI, `10.48550/arXiv.<id>`, added as a
  fallback for a throttled arXiv — but that fallback had never run outside the
  tests. It caught `ProviderFetchError`, while the default Atom fetcher reports
  failure as `ArxivImportError`; the tests injected a fetcher that raised the
  former. It now catches both, so old-style ids import through DataCite, and a
  throttled arXiv falls back as documented.

- `ref import` of a DOI for an article located by article number rather than a
  page range, as a Physical Review article is, produced an entry with no
  `pages`. DOI content negotiation renders Crossref's record as BibTeX, and that
  rendering drops `article-number`; 0.6.2 taught `enrich --online` to recover it
  from Crossref's structured record, but not `ref import`. An import whose
  record names a volume and no page range now asks Crossref for the article
  number too, under the same condition `enrich` uses. It is best effort: a
  Crossref failure leaves the entry as the registrar described it rather than
  failing the import.

## [0.6.3] - 2026-09-20

### Added

- `--key` selects entries by citation key on every command that takes
  `--where`: `fields` (all six operations), `search`, `format`, and
  `corpus combine`. It is comma-separated and repeatable, and exactly equivalent
  to `--where 'key in [...]'`; giving both narrows, since they are ANDed.
  Previously the simplest possible request — act on this one reference I can
  name — had to be spelled through the expression grammar, and `--key` was
  accepted only by `ref add` and `ref import`, where it names the key to
  *assign*. So a caller who reached for it as a selector got Click's bare
  `No such option: --key` and nothing to go on. `--key` now means "the citation
  key" across the whole CLI, and a usage error for a near-miss spelling names
  what that command does accept — the selector where it selects, the positional
  citation key where it takes one. `pynakes capabilities` reports the shorthand
  under `predicate_grammar.key_selector`.

- `lint` reports a page range BibTeX does not spell that way as
  `nonstandard_page_range` (a `content` warning, fixed by `normalize`). A raw
  Unicode en-dash renders under UTF-8 plus `inputenc` but breaks under 8-bit
  `bibtex` with some styles, and it is near-indistinguishable from a hyphen, so
  it survives review and propagates once it is in the file. The finding fires
  exactly when `normalize` would rewrite the value, so lint never reports
  something the command it names would leave alone: an article number and a
  list like `7,41,73--97` are not flagged.

### Changed

- `normalize` reports a step the library has turned off as `off` rather than
  `0`. The two are different claims — `journals=0` means every journal title was
  checked and none changed, while the step had in fact never run, because
  journal-style conversion is off unless configured. There was no way to tell
  from the output which one had happened. The human summary now names the flag
  that turns each skipped step back on, and `--json` carries the full reason
  under `operations.skipped`.

### Fixed

- Reference import no longer writes a Unicode en-dash into `pages`. The repair
  existed but lived in the DOI content-negotiation client, so it covered only
  the one route: every other provider — Crossref's JSON records, Europe PMC,
  PubMed, zbMATH and the rest — still passed the registrar's own spelling
  through, as did the Crossref supplement that `enrich` merges into an entry
  without ever rendering it to a BibTeX entry. Page ranges are now spelled the
  way BibTeX spells them on `ReferenceMetadata` itself, which is what every
  import, `--fetch` and `enrich` route builds, so the format repair happens once
  instead of per client. A lone hyphen (`231-252`, which is what Crossref
  returns) is corrected too; an article number or a page list is left alone.

## [0.6.2] - 2026-09-14

### Fixed

- Online enrichment now falls back to structured Crossref metadata when DOI
  BibTeX omits an article number, maps Crossref's `article-number` to BibTeX
  `pages`, and removes inline APS markup without discarding its text.

- Published-preprint promotion now parses conventional arXiv journal references
  into journal, volume, pages, and year; replaces an arXiv DOI with the
  published DOI; and retains `eprint` and `archiveprefix` provenance fields.

- Reference comparison now recognizes known full and abbreviated journal titles
  as equivalent instead of reporting a false metadata mismatch.

- `enrich` no longer writes a `journal` field into entry types that cannot
  carry one. DOI content negotiation renders a book chapter's container title
  into `journal` whatever the work actually is, so copying it across put a book
  title into the one field only `@article` styles read — and re-added a
  `journal` a user had deliberately cleared in favour of `booktitle`, leaving
  the two redundant. A provider's container title is now routed by the *local*
  entry's type: `journal`/`journaltitle` for article-like types, `booktitle`
  for chapters and proceedings papers, and dropped for a `@book` or `@misc`
  whose own title is the container. An entry that already records a container
  under any spelling is left alone. Promotion to `@article` now happens before
  the container is written, so a preprint gaining its published journal still
  receives it. `pynakes.entry_types.container_field()` is the single decision
  point.

- Provider requests now retry a throttle, a transient server error, or a read
  timeout instead of surfacing the first one as a permanent failure. HTTP 429 —
  which is a request to slow down, not a refusal — along with 500/502/503/504
  and network timeouts are retried up to three attempts with deterministic
  backoff (no jitter, so behavior stays reproducible), honoring `Retry-After`
  in both its documented forms and clamping an absurd value rather than
  blocking the run. A genuinely permanent failure such as 404 is not retried,
  and the final error still reports what actually went wrong. The default read
  timeout rises from 15s to 30s: a loaded provider answers slowly long before
  it answers not at all, and a timeout costs a whole import.

- `ref import arXiv:<id>` now falls back to the work's registered DataCite DOI
  when arXiv's own API cannot answer. Every arXiv id has a deterministic DOI
  (`10.48550/arXiv.<id>`) served by a different host with different rate
  limits, and pynakes already knew how to import it, so a throttled arXiv no
  longer has to mean a failed import. When both routes fail the error names the
  DOI, putting the workaround in the message. A caller supplying its own
  fetcher keeps full control over what is contacted.

- Reference import now repairs the BibTeX registrars actually return, so an
  import never yields an entry that fails pynakes' own `lint`:
  - arXiv deposits get one entry type. DataCite renders some as `@article` and
    others as `@misc` from the same DOI prefix, and the `@article` form has no
    journal to supply, so it linted as an error the user did nothing to cause.
    Every arXiv record is now `@misc` (`@online` in BibLaTeX) with
    `eprint`/`archivePrefix`/`primaryClass` recovered from the identifier that
    was already in the DOI, and its upper-cased DOI restored to canonical form.
  - Crossref subtypes it renders `@misc` are recovered from evidence already in
    the record: a reference book becomes `@book`, and a chapter — which arrives
    with its book title in `journal` — becomes `@incollection` with a
    `booktitle`.
  - Repeated keywords are dropped (DataCite repeats `FOS: Physical sciences`
    verbatim in every arXiv record) and en-dash page ranges are rewritten.
  All of it is derived from fields the record already carries, so refinement
  costs no extra request and stays offline and deterministic. Each recovered
  type is one the target dialect can actually satisfy with the fields present:
  a chapter with no editor becomes `@inbook` rather than `@incollection` in
  BibLaTeX, which requires an editor Crossref rarely supplies.

- DOI import now follows the library's own dialect. It was the one import route
  that assumed BibTeX, which went unnoticed while DOI imports emitted no
  dialect-specific fields; a BibLaTeX library importing an arXiv DOI now gets
  `@online` with `eprinttype`/`eprintclass` rather than BibTeX's spellings.

- `enrich`'s summary now counts every update the command applied. With
  `--published` the human summary described only the enrichment half while the
  JSON envelope and the printed diff covered both, so a dry run — the review
  gate — under-reported the change about to be made. The two directions of
  travel are now also counted apart: promoting a preprint to its published
  version, and adding arXiv provenance to an already-published entry. The
  latter was previously reported as "promoted N preprint(s) to a published
  version", which described the reverse of what happened. `verify`/`enrich`
  `--published` reports gain `promoted` and `linked` counts.

- Page ranges are normalized to BibTeX's `start--end` by default. Crossref
  hands out ranges punctuated with a Unicode en-dash; it renders under UTF-8 +
  `inputenc` but breaks 8-bit `bibtex` with some styles and is invisible in a
  diff, so it propagated silently. A value that is not a simple range — an
  article number, or a list like `7,41,73--97` — is left alone, and a library
  whose own JabRef `saveActions` already run `normalize_page_numbers` keeps
  owning that step rather than having it applied twice.

- `lint`'s cross-entry consistency check no longer reports a missing `pages` on
  an entry that carries a DOI, article number, or page count. Modern journals
  issue article numbers rather than page ranges, so the finding was
  correct-by-convention noise that buried real findings on a mixed library. It
  still fires where nothing else locates the work, which is where a missing
  page range genuinely leaves the reference incomplete.

- `asset fetch --dry-run` now says `Would fetch <key>.` instead of
  `Skipped <key> (would fetch).`, which made two contradictory claims at once
  and was unskimmable over a long queue. Genuine no-action cases keep their
  "Skipped" wording.

### CLI

#### Added

- `normalize --pages on|off|metadata` controls page-range normalization, also
  settable as `normalize-pages` metadata. On by default: `--` is the format's
  own convention for the same value, not an editorial preference.

- `tex scan --json` now locates every citation. The report gains a `usages`
  object mapping each cited key to its occurrences — one
  `{path, line, column, text, macro}` per `\cite`-family macro naming it —
  collected in the same single pass over each source that already answered
  *which* keys are cited. Keys cited but **missing** from the library are
  included, since a citation with no entry behind it is the one most worth
  locating, and an entry cited nowhere simply has no occurrences. This is the
  whole-library citation index `keys usage` could only answer one key at a
  time: a client marking cited/uncited entries, listing undefined citations, or
  jumping from an entry to the `\cite` that motivates it now needs one call
  rather than one subprocess per key, each re-reading every `.tex`.
  `pynakes.usage.collect_citation_occurrences()` is the engine entry point and
  is now the module's only citation scanner — `collect_cited_keys()` and
  `find_key_usages()` are projections of it, so the cite-macro pattern, comment
  stripping, and position arithmetic are defined once.

- `lint` findings now carry source locations. Each issue in the JSON envelope
  gains a `line` field — the one-based line of the finding's `@type{key,`
  declaration or metadata `@comment` block, `null` for file-level findings and
  in-memory libraries — and the human-readable output names it too
  (`[error] key (line 12): ...`). The parser records the declaration line of
  every entry and metadata block (`start_line` on `BibEntry` /
  `MetadataBlock`), so duplicate keys resolve to the exact instance rather
  than a best-effort text scan. Graphical clients can turn findings into
  native diagnostics without locating entries themselves.

- `enrich --online` now consults a journal-preferred metadata-source registry
  before DOI content negotiation. The initial APS rules use the documented APS
  Harvest API to recover the publisher's article identifier (`pages`) and page
  count (`numpages`) for Physical Review journals. It works automatically from
  an APS-authorized institutional network; `PYNAKES_APS_API_TOKEN` optionally
  supplies an APS-issued bearer token elsewhere, and a denied request falls
  back to DOI content negotiation.

- `verify --online` and `enrich --online` now render a Rich progress bar over
  the entries being checked, mirroring `asset fetch`'s: a spinner, a bar over
  the whole entry queue, and the current key, so a large library gives visible
  feedback even while most entries have no DOI to look up. Suppressed for
  `--json` output and non-terminal stderr, same as `asset fetch`.

- `verify`, `enrich`, and their folded-in `--published` preprint check now run
  provider lookups concurrently instead of one DOI/arXiv fetch at a time.
  `-j/--concurrency N` (default 8) controls how many run at once; report
  ordering, applied field updates, and progress-bar events are unaffected —
  they always follow the library's own entry order, never fetch completion
  order, so a run's output is identical regardless of concurrency.

- `keys usage <key> --path <dir>` scans `.tex` sources directly for
  `\cite`-family macros citing one key, reporting each occurrence's file and
  line. It takes no `.bib` file and never consults `tex-sources` metadata, so
  it covers sources `tex add` deliberately does not track (frozen snapshots,
  generated diffs) — the lookup an agent needs to check a rename's blast
  radius before committing to it.

- `normalize --keys on` now stops before committing when a declared
  `tex-sources` file is missing, with a structured `MissingTexSource` error
  that names the sources and explains the safe resolution. Pass `--force` to
  update citation keys while deliberately leaving unavailable sources
  unrevised; the normalize report records them as warnings.

- `search` accepts an empty query, selecting entries by `--where` predicate
  alone: `pynakes search "" refs.bib --where 'doi missing'` answers "which
  entries are missing this field" with no text match involved. This is the
  read-only path for the shared selector grammar, which until now was reachable
  only from commands that write. Predicate-only results report no matched fields
  and stay in file order, since relevance ranking needs terms to rank by. The
  query argument remains required, so a lone path can never be taken for a
  query, and an empty query with no `--where` is rejected rather than silently
  matching the whole library.

- `inspect --display` adds a `display` object per entry: title-family fields
  cleaned of LaTeX markup and braces (`latex_to_plain_text`), and
  `author`/`editor` split into individual, cleaned names via the existing
  brace-aware `split_name_list` rather than a raw `A and {B and C}` string.
  Names are split before cleaning, so a brace-protected `{Smith and Sons}`
  survives as one name instead of being cut in two. It is a read-only
  presentation view for a UI to render, not a value to write back; combine
  with `--resolved` to clean the crossref/xdata-inherited view instead of the
  entry's own fields.

- `ref compare <key>` reports every field where the local entry differs from (or
  lacks a value present in) another reference — read-only, so a caller can
  review the differences and apply only the fields they choose via
  `ref edit <key> --field name=value`. That other reference is either a fetched
  DOI/arXiv provider record (`--online`, preferring the entry's DOI and falling
  back to arXiv), or another entry already in the library (`--with <other-key>`,
  no network access — e.g. reviewing a candidate duplicate pair before merging).
  `pynakes.integrity.compare_entry_with_remote()`/ `compare_entries()` and
  `Bibliography.compare_entry_with_remote()`/ `compare_entries()` are the
  underlying engine entry points. Complements the existing whole-library,
  always-fill `enrich` and read-only `verify` for a one-entry, human-in-the-loop
  workflow.

- `normalize --drop-field NAME` (repeatable) removes a field from every entry
  — e.g. `--drop-field abstract` to strip abstracts on every normalize pass.
  Off by default, like journal-style conversion: dropping a field is
  opinionated and not reversible, so it only runs for fields named explicitly,
  either via the flag or a persisted `normalize-drop-fields` metadata key
  (the two combine). Reported as `dropped_fields` in the normalize report.

#### Changed

- Lint's citation-key remediation hint now names `normalize --keys on`, and
  collision-prone key-pattern findings report the same deterministic suffix
  (`…a`, `…b`, ...) that normalization will assign.

- **Provider-response caching is now opt-in, and the cache is one file.** Online
  commands (`verify`, `enrich`, `ref compare`, `ref import --fetch`,
  `asset fetch`) used to write a `.pynakes-cache/` directory beside the `.bib`
  by default, one sha256-named file per identifier — so a single
  `verify --online` over a few hundred entries left a few hundred files in the
  user's folder, unasked for and never pruned. Now nothing reaches disk unless
  the renamed `--cache-file PATH` says so, and what it writes is a single
  newline-delimited JSON file with identifiers in plain text: readable,
  greppable, covered by one `.gitignore` line, removable with one `rm`.
  Responses are memoized for the life of the process regardless, which is where
  most of the benefit was — one run asks a provider about a given DOI once,
  however many entries carry it. This matches the rule the project already
  applies to the network: explicit or not at all.

  **Breaking.** `--cache-dir` is now `--cache-file` and takes a file path; a
  directory is rejected rather than written into. The `cache_dir=` keyword on
  the `Bibliography`, `integrity`, `fetch`, and provider APIs is likewise
  `cache_file=`. Nothing reads the old cache layout: delete any
  `.pynakes-cache/` directory a previous release left behind, which costs only
  refetches.

  No record expires. A cache is a snapshot the caller chose to keep, and
  provider metadata does change, so a long-lived cache should be deleted rather
  than trusted indefinitely; this is now stated in the docs.

#### Fixed

- Source line numbers were reported one too high for anything starting
  mid-line, because the shared helper counted the lines its prefix *spanned*
  rather than the newlines before the position. It affected `lint`'s new
  per-issue `line` and the parser's `start_line` whenever a second `@entry`
  shared a line with the previous block's closing brace, and it would have
  affected every `\cite` in running text.

- `keys generate` no longer mangles entries with no author/editor or title —
  e.g. a physics paper's `@misc{SM, note = {See Supplemental Material...}}`
  placeholder, cited only so the bibliography numbers it. There is nothing to
  build an `AuthorYearTitle`-style key from, so it previously produced
  `Anon__`-style noise from the empty pieces; such entries now keep their
  existing key, the same way `@xdata` containers already do. `lint`'s
  citation-key-pattern check is exempt for the same entries, so it no longer
  reports their real key as a "mismatch" against the noise it would have
  generated.

- Pinax material writes no longer leave debris in the files directory. Temporary
  files staged during a PDF write, an arXiv source extraction, or a manifest
  update were created beside the materials themselves and cleaned up only on the
  success and `OSError` paths — so interrupting `asset fetch`, the slowest and
  most network-bound command in the tool, left `.<key>.published.pdf.<rand>.tmp`
  and `.<key>.source.<rand>/` in the user's folder permanently, with nothing to
  sweep them. Temporaries now stage under `.pinax/tmp/<pid>/`, and each write
  first removes scratch belonging to processes that have exited, so a killed run
  is self-healing and concurrent runs never disturb each other. A write that
  fails, or a store that never had a manifest, leaves no `.pinax` directory
  behind at all.

- The documented idiom for a predicate-only search, `pynakes search . --where
  '...'`, was quietly lossy: `.` is a real search term, so the results were
  restricted to entries whose text happened to contain a period, and entries
  without one were dropped from answers like `--where 'abstract missing'`. The
  guides now use the empty query added above.

- The test suite imported whichever copy of pynakes was installed in the
  environment rather than the working tree, because nothing put `src/` on the
  import path and a non-editable install shadows it. A green run therefore said
  nothing about the source under test. `pythonpath = ["src"]` fixes it, so
  `pynakes` now resolves to `src/pynakes` during a test run.

### Internal

- `integrity.py` is split into `_integrity_common.py` (report types and the
  field accessors all three operations share) and `_integrity_published.py`
  (preprint detection, promotion, and arXiv backfill), with `integrity.py`
  remaining the single public import site. It had grown past the 1000-line
  ceiling; each module is now under 550 lines.
- Eprint provenance field naming (`archivePrefix`/`primaryClass` in BibTeX,
  `eprinttype`/`eprintclass` in BibLaTeX) had three independent definitions
  that had already drifted apart in casing. They now come from
  `pynakes.entry_types.eprint_fields()`, so one work imported by arXiv id or by
  its DOI lands with identically-spelled fields.

## [0.6.1] - 2026-08-18

### Added

- Journal-title abbreviation now resolves against a bundled copy of every
  list JabRef itself ships (`journal_abbreviations/*.csv`, all 19 lists
  vendored from [abbrv.jabref.org](https://github.com/JabRef/abbrv.jabref.org),
  CC0) by default, replacing the old ~15-entry hardcoded table — matching
  JabRef's own behavior of combining all of its lists. A new
  `normalize-journal-source` metadata key (and `normalize --journal-source`
  flag) selects `jabref` (default) or `none` to fall back to pure rule-based
  resolution; a `normalize-journal-table`/`--journal-table` still layers a
  user table on top either way. `scripts/update_journal_abbreviations.py`
  re-syncs the vendored CSVs from upstream (the file list is discovered from
  the GitHub API, not hardcoded, so it tracks lists JabRef adds or removes).
- Single-word journal titles (`Nature`, `Science`, `Econometrica`, ...) are
  now recognized as already correctly abbreviated per the ISO 4 rule that
  one-word titles are never abbreviated, instead of relying on a hardcoded
  per-title exception list.

### Changed

- An already-abbreviated (or already-full) journal title that matches the
  configured style is now recognized as correct instead of being reported
  `unknown_journal`. Previously, `expected_journal_title`/lint only matched a
  field's *full* title against the exact-mapping table (or the reverse for
  `full` style), so a value already in its target form — e.g. a `journal`
  field already reading `Phys. Rev. Lett.` — fell through to LTWA word
  generation, which cannot re-derive an abbreviation from already-abbreviated
  tokens and declined the whole title.
- Because the bundled abbreviation table changed (see Added), a handful of
  economics journals normalize to slightly different abbreviations than
  before (e.g. `American Economic Review` now abbreviates to
  `Amer. Econ. Rev.` instead of `Am. Econ. Rev.`, matching JabRef's own list).
- Commands that consume ``tex-sources`` metadata (``tex scan``,
  ``keys generate``, ``keys rename``, ``keys repair``) now emit a
  ``missing_tex_source`` warning when a configured path does not exist on disk,
  instead of raising an unhandled ``FileNotFoundError``. The missing paths are
  skipped and the command succeeds with the remaining sources.
- `lint` now reports the same `missing_tex_source` finding (category
  `correctness`) when the library's `tex-sources` metadata points at a path
  that doesn't exist relative to the `.bib` file, so a broken link surfaces
  without having to run `tex scan` or `keys generate` first.

### Fixed

- A mixed-case citation-key pattern marker (`[Auth]`, `[Veryshorttitle]`, ...)
  no longer lowercases everything after the first letter. It previously
  applied Python `.capitalize()`-style casing, which corrupted legitimately
  mixed-case values — a compound surname with its hyphen stripped
  (`Pioro-Ladriere` → `PioroLadriere` → wrongly `Pioroladriere`) or a title
  starting with an acronym (`AI for ...` → wrongly `Ai`). It now only forces
  the first letter to uppercase, matching JabRef's marker semantics (marker
  case doesn't otherwise affect the value; only the fully-lower/fully-upper
  forms, `[auth]`/`[AUTH]`, force casing).
- `last_name()` (used by `[auth]`/`[Auth]`/etc. and duplicate-detection) now
  drops a BibTeX "von" particle from a `von Last, First` author — e.g.
  `van den Berg, J.` → `Berg`, not `vandenBerg` — matching real BibTeX/JabRef
  name parsing, where a leading run of lowercase-starting words before the
  comma is not part of the last name.
- Journal-table CSV loading (`load_journal_table`/`load_ltwa_table`, and the
  bundled JabRef lists above) now tolerates a stray space after the
  delimiter before a quoted field (`"Full Name", "Abbreviation"`). A few
  upstream lists have this malformed-CSV quirk; without `skipinitialspace`,
  the leading space and quote characters were kept as literal text in the
  abbreviation instead of being parsed as a quoted field.
- `keys repair`'s plain-text summary no longer counts a missing `tex-sources`
  path as an "ambiguous citation". The two warning types were previously
  merged into one count, so a missing source with no actual ambiguous
  citation still printed "N citation(s) now ambiguous in linked TeX sources."
  The missing-source message is now shown on its own line, matching `keys
  generate` and `keys rename`.

## [0.6.0] - 2026-08-18

### Added

- `ref import` now accepts the scholarly metadata indexes as import entry
  points in their own right: `Crossref:<doi>`, `DataCite:<doi>`,
  `OpenAlex:W<digits>`, and `SemanticScholar:<paper id>`, along with the
  `api.crossref.org/works/…`, `api.datacite.org/dois/…`,
  `api.openalex.org/works/…`, `openalex.org/W…`, and
  `semanticscholar.org/paper/…` record URLs. A `Crossref:` or `DataCite:`
  prefix selects that index's own JSON record instead of DOI content
  negotiation, which is the reason to name it explicitly. DataCite is a new
  provider covering members whose content-negotiated BibTeX is thin, such as
  Dryad, Figshare, and Dataverse. None of the four requires an API key: the
  Crossref and OpenAlex `mailto=` parameter is polite-pool courtesy rather than
  authentication, and the Semantic Scholar Graph API answers unauthenticated at
  low volume.
- `ref import` now accepts three further communities whose canonical identifier
  is not a DOI. RFC and IETF documents resolve through their deterministic
  `10.17487/rfc<number>` DOI — accepted as `RFC:9110`, a bare `rfc9110`, or a
  `datatracker.ietf.org`, `rfc-editor.org`, or legacy `tools.ietf.org` URL —
  with the RFC number left unpadded, since the zero-padded form does not resolve
  for low numbers. IACR ePrint accepts `IACR:<year>/<number>` and
  `eprint.iacr.org` URLs, reading the BibTeX record embedded in each paper's
  landing page because the archive publishes no separate citation endpoint.
  zbMATH Open accepts `zbMATH:<Zbl or DE number>` and `zbmath.org` URLs through
  its public, key-free JSON API. OpenReview was evaluated and left unsupported:
  its public API answers a bot challenge to non-browser clients, so covering it
  would mean defeating that challenge.
- `ref import` now resolves ACM Digital Library, American Chemical Society,
  Royal Society of Chemistry, and Project Euclid article URLs. ACM and ACS carry
  the DOI in the path, with or without a view segment (`abs`, `full`, `pdf`,
  `epdf`, `fullHtml`, `book`); an RSC
  `articlelanding`/`articlehtml`/`articlepdf` URL maps its article suffix to a
  `10.1039/<suffix>` DOI; and a Project Euclid journal URL carries a DOI
  containing an internal slash, with an optional `.full` or `.short` suffix.
- A multi-entry triage view: `ref show --keys k1,k2,…` summarizes a set of
  candidate references in one call instead of one invocation per key. Each
  entry reports its title, the first present of `author`/`editor`, the first
  present of `year`/`date`, its most specific venue field, and every identifier
  it carries; `--abstract` adds the abstract, reported as `(none)`/`null` when
  the entry stores none, so "no abstract" is distinguishable from "not
  requested". Keys may be comma-separated or the option repeated, repeats
  collapse, the requested order is preserved, and every unknown key is reported
  together rather than one per run. `search --show-abstract` prints the same
  triage material inline under each hit, so a result list can be narrowed
  before any entry is opened. The new public `pynakes.triage` module exposes
  the summary and excerpt selection.
- One transversal entry selector: the new public `pynakes.query` module compiles
  the `--where` grammar shared by `fields`, `search`, `format`,
  `corpus combine`, `corpus split --to`, and the `fields.*` batch operations.
  Predicates now compose with `and`, `or`, `not`, and parentheses, and the
  operator set grows beyond `contains`/`=`/`exists` to `!=`, ordered comparison
  (`>`, `>=`, `<`, `<=`), `in [a, b]` / `not in [...]`, `matches` (regular
  expression), `~` (fuzzy), and `missing`. Ordered comparison is numeric for
  numbers, partial-date for `YYYY[-MM[-DD]]` dates, and textual otherwise, so
  `year >= 2025` and `date >= 2020-06` mean what they read as. The special
  fields are `key`, `type`, `year` (falling back to the year inside `date`), and
  `date` (falling back to `year`/`month`/`day`); `corpus split` buckets keep
  `*`, `used`, `unused`, and `group "Name"`, which now compose with everything
  else (`used and year >= 2020`). `capabilities --json` reports the grammar
  under `predicate_grammar`.
- `search --fuzzy` matches misspelled and inflected terms by normalized
  similarity, and every result now explains itself: `matches` lists one entry
  per hit with its field, term, `exact`/`fuzzy` kind, score, and the matching
  excerpt, alongside a result `score` and the parsed selector in `where_parsed`.
  Ranking breaks within-tier ties by score, so exact hits outrank fuzzy ones.
- `format --where` reformats only the entries a selector matches, leaving every
  other byte of the file — including unmatched entries — identical. A selection
  owns the layout inside an entry, so the whole-file `--entry-order`,
  `--block-order`, and `--blank-lines` options are refused alongside it.
- `corpus combine --where` keeps only the matching entries in the combined
  output, so a focused subset of several libraries no longer needs a
  combine-then-prune script.
- A public `pynakes.identity` module now extracts normalized offline work
  evidence and returns explainable `exact`, `probable`, `conflict`, or
  `unknown` comparisons. Stable identifiers remain evidence rather than a
  universal work entity; metadata similarity is only `probable`, ORCID is
  excluded as author identity, and provider relationship lookup stays separate.
- The Python package now exposes a curated top-level application API, including
  `Bibliography`, core model and lifecycle result types, formatting policy,
  parser/writer functions, file I/O, and common exceptions. The API guide
  documents transactional, in-memory, and future MCP/service embedding
  workflows; `pynakes.canonical` is now explicitly public.
- `format` now supports explicit `--alignment`, `--field-order`,
  `--entry-order`, and `--block-order` policies. The same defaults can travel
  with a library through validated `format-*` metadata, and
  `capabilities --json` reports the complete policy surface and defaults.
- Opt-in `format --wrap-values stable|canonical --line-width N` safely wraps
  prose and name-list values while preserving delimiters and protecting
  verbatim/date fields, bare macros and numbers, brace/math groups, and `#`
  concatenations.
- `ref import` now accepts PubMed and PubMed Central identifiers, Europe PMC
  records, SSRN and NBER working papers, bioRxiv and medRxiv preprints, Zenodo
  records, OSF Preprints, HAL records, ChemRxiv preprints, and Research Square
  manuscripts. Provider-prefixed identifiers and canonical archive URLs are
  supported, with duplicate detection across repository ids and returned DOIs.
- `ref import` now resolves Springer Nature, Wiley Online Library, PLOS, and
  Elsevier ScienceDirect article URLs, so a page URL can be imported without
  first extracting its DOI. Springer, Wiley, and PLOS URLs carry the DOI in
  their path or query; ScienceDirect URLs and `PII:` identifiers resolve through
  the Crossref `alternative-id` index to the article's DOI, keeping the PII as
  identifier evidence.
- `ref import` now resolves IOPscience, SciPost, and JSTOR article URLs, plus
  legacy `aip.scitation.org/doi/<doi>` URLs. SciPost article ids map to their
  `10.21468` DOI and numeric JSTOR stable ids to their `10.2307` DOI, while
  JSTOR book chapters and hosted content carry the full DOI in the stable path.
- `ref import` now reports actionable advice instead of a generic failure for
  URLs that are recognizable but carry no recoverable identifier: modern AIP
  `pubs.aip.org` article URLs, legacy ISSN-based IOPscience URLs, and JSTOR
  stable ids that are neither numeric nor a DOI.
- `ref import` now accepts INSPIRE-HEP records (record id or texkey), DBLP
  records, and ACL Anthology papers, each through the BibTeX those services
  publish, so eprints, report numbers, and venue/editor detail that DOI records
  omit are preserved. An INSPIRE texkey is adopted verbatim by `--key-source
  provider`; DBLP's unusable key is discarded in favor of a generated one, and
  its `timestamp`/`biburl`/`bibsource` bookkeeping fields are dropped.
- `ref import` now accepts ISBNs and Open Library `openlibrary.org/isbn/<isbn>`
  URLs, producing a `@book` entry with publisher, place, edition, and series
  from Open Library edition data. Hyphenated or spaced ISBN-10/ISBN-13 values
  and compact `978`/`979` ISBN-13 values are recognized bare; a compact ISBN-10
  uses the `ISBN:` prefix. Check digits are validated before any lookup, and
  duplicate detection matches the `isbn` field of existing entries.
- `pynakes.identity.identity_class` classifies an entry as `preprint`,
  `published`, `book`, `code`, or `unknown` from offline evidence, with
  publication evidence outranking eprint evidence so a published article that
  also exists as a preprint is classified as published.
- Every `lint` finding now carries a `category` — `correctness`, `content`,
  `layout`, `consistency`, or `profile` — and the `fixer` command that resolves
  it, so a report says whether `normalize`, `format`, or a human decision is
  needed. `lint --category` filters the report, `lint --json` gains `info` and
  `by_category` counts alongside per-finding `category` and `fixer` keys, and
  human output ends with the commands that would clear the fixable findings.
  `lint` remains read-only.
- Metadata-aware `lint` findings for the library's stored settings, so metadata
  drift no longer passes silently. `unknown_metadata_key` flags any
  `pynakes-meta` key outside the pynakes schema (`jabref-meta` is JabRef's own
  namespace, and pynakes only catalogues a subset of its vocabulary, so an
  uncatalogued JabRef key is tolerated); `invalid_metadata_value` validates a
  key's value against the grammar pynakes defines for it — a typo'd
  `pinax-fetch-policy` or `normalize-journal-style` token, a dialect that is
  not `bibtex`/`biblatex`, or a bad formatting choice; and
  `duplicate_metadata_block` reports repeated blocks for one key within a
  namespace, which make the effective metadata ambiguous. The JabRef flat
  `groups:` format is exempt from the duplicate check because it repeats the
  `groups` key once per group line by design. All three findings are warnings
  that, like the other stored-profile deviations, also gate `lint --strict`.
- Citation-key pattern generation gains an editor-field marker family (`edtr`,
  `editors`, `editorIni`, `edtrIniN`, `editorsN`, `editorLast` — these read
  only the `editor` field and never fall back to `author`, unlike the existing
  `auth`-family default), page markers derived from the `pages` field
  (`firstpage`/`lastpage` scan every number in the value rather than just the
  ends of one range, and `pageprefix` extracts a leading non-digit prefix like
  `L` from `L7`), and a `fulltitle` marker that keeps a title's every word and
  original spacing instead of filtering to significant words. The modifier
  chain gains `sentencecase`, a `regex("pattern","replacement")` modifier, and
  a `(default)` fallback inserted when the preceding marker resolved empty;
  more usefully, any registered field formatter (`latex_cleanup`,
  `remove_braces`, `unicode_to_latex`, ...) is now usable directly as a
  modifier, e.g. `[title:latex_cleanup]`, closing the gap between the
  citation-key pattern language and the formatter registry. `truncateN` now
  trims trailing whitespace after truncating, so a value cut mid-word never
  ends in a stray space. A handful of rarer combinator markers
  (`authN_M`, `authorsAlpha`, `editorLastForeIni`, `keywordN`, and similar)
  remain unsupported and continue to fail explicitly rather than silently
  generating a wrong key.

### Changed

- `groups list` now reports the union of flat per-entry tags and group-tree
  nodes, listing each group's direct members. Previously, the presence of any
  tree node switched the listing to tree names alone, so a flat-only group and
  its members disappeared from the report while remaining in the file — a
  grouped entry read as ungrouped, with a `success` status. Member-less tree
  nodes now appear too. Use `groups list-entries` for descendant-inclusive
  membership.
- `groups list-entries` reports a `KeyNotFound` error for a group name matching
  neither a tree node nor a flat tag, instead of returning an empty list with a
  `success` status, so a mistyped name is distinguishable from a group that has
  no members. This matches `remove-group`, `rename-group`, `move-group`, and
  `update-group`.
- `groups tree --json` serializes nodes through a new `GroupNode.to_dict()`
  rather than the instance `__dict__`, so the payload is an explicit projection
  like every other structured output. The emitted keys are unchanged.
- The record-normalization helpers shared by metadata services and repository
  clients moved from `providers.repositories._common` to `providers._common`,
  beside `providers._http`, because both trees are equally their consumers.
  Metadata services answering with JSON now share the fetch-decode-unwrap step
  in `providers.metadata._json_service`, the counterpart of the existing
  `_bibtex_service`, and `registry` builds every provider loader from one
  helper instead of hand-written closures for the ones taking a fixed keyword.
- Google Books, the Library of Congress, and IEEE Xplore are now recorded as
  deliberately unsupported rather than planned. Google Books needs an API key
  for dependable quota and Open Library already covers ISBN-addressed books;
  IEEE Xplore addresses articles by an internal document number with no
  published offline mapping to a DOI, so it joins the hosts that are recognized
  and explained instead of scraped.
- `validate_metadata_value` now enforces the `normalize-journal-style` enum
  (`none`, `abbreviated`, or `full`), so `metadata set` refuses a typo'd journal
  style at write time and `lint` reports it as `invalid_metadata_value` rather
  than the profile-specific finding.
- `format` now lowercases entry types, which BibTeX treats case-insensitively,
  the way it already lowercases field names. This clears every `layout`-category
  lint finding, which previously included one (`noncanonical_entry_type_case`)
  that only `normalize` resolved — so layout drift no longer reaches
  `normalize --check` as content drift. Surgical edits still preserve the entry
  type as spelled.
- The `lint` cross-entry consistency check now groups entries by entry type
  **and** identity class, and ignores publisher decoration (`issn`, `publisher`,
  `month`, `url`, `abstract`, `keywords`, `language`, `isbn`, `eissn`, `day`,
  `pagetotal`, `urldate`, `copyright`). A preprint is no longer judged against
  published articles that carry issue and publisher metadata by construction,
  and a record from a discipline database is no longer flagged for the publisher
  decoration that DOI content negotiation happens to supply. Gaps between
  genuinely comparable peers are still reported.
- `lint` gained an `info` severity beneath `warning`, and layout and consistency
  findings now use it: `noncanonical_entry_type_case`,
  `noncanonical_field_name_case`, `inconsistent_field`, and `missing_doi`. This
  keeps advisory findings from burying a structural `error`. Exit-code behavior
  is unchanged — only errors and metadata-profile deviations gate `--strict`.
- `dedupe`, reference-import duplicate checks, and integrity preprint routing
  now share `pynakes.identity` extraction and comparison. The former
  `dedupe.WorkIdentity` name is replaced by `identity.WorkIdentifier`; no
  deprecated alias is retained during alpha.
- The explicit formatting policies replace the former `--tabular`,
  `--sort-fields`, and `--preserve-field-order` compatibility flags. This
  alpha-stage interface intentionally carries no deprecated aliases.
- `format` runs lint before staging and refuses repeated fields, which the
  semantic field mapping cannot rewrite losslessly. It now fails with a
  structured `FormatLintError` rather than silently keeping only the final
  repeated assignment.
- Project invariants now live in the architecture guide; DEVPLAN contains only
  release scope and completion criteria.
- Pinax metadata is consistently namespaced: use `pinax-files-dir` and
  `pinax-fetch-policy`. The former `files-dir` and `fetch-policy` keys are no
  longer recognized.
- Normalization profile metadata is consistently namespaced: use
  `normalize-protected-terms`, `normalize-journal-table`, and
  `normalize-ltwa-table`. The former unprefixed keys are no longer recognized.
- Atomic writes with backups now stage a copied `.bak` while leaving the
  destination in place until the final replacement, and clean up the prepared
  destination after handled replacement failures.
- Project and automation documentation now describes concrete command behavior
  instead of presenting “agent-safe” or “deterministic execution” as product
  guarantees; capabilities report explicit network access rather than a broad
  `safe_by_default` claim.
- Reference imports now pass provider responses through a shared
  `ReferenceMetadata` record and an explicit provider registry. Metadata
  services and repositories now live directly under `providers.metadata` and
  `providers.repositories`; the former flat provider modules were removed.
- DOI, arXiv, Nature, and APS URL recognition now uses an ordered declarative
  resolver table, providing the extension point for the broader v0.6 import
  paths without adding one module per publisher URL pattern.

### Fixed

- `groups update-group --expanded` had no effect, because the option's own
  default made an explicit `--expanded` indistinguishable from omitting it. A
  group collapsed through the CLI could never be re-expanded through it.
- `groups update-group --parent ""`, `--color ""`, and `--description ""`
  silently did nothing instead of clearing the property, since an empty string
  was treated as "not supplied" — while `move-group --parent ""` has always
  meant "move to root". All three now distinguish an omitted option from an
  explicit empty one.
- `groups update-group` invoked with no options reported a successful update.
  It now reports no modification and leaves the file byte-identical.
- DataCite creators supplied only as `givenName`/`familyName`, with no combined
  `name`, were dropped from the author list.
- OpenAlex records typed `article` — its own spelling of Crossref's
  `journal-article` — became `@misc`. The shared type map now also covers
  `article`, `book`, `monograph`, `edited-book`, `reference-book`, `book-part`,
  `book-section`, and `proceedings`; types whose BibTeX and BibLaTeX names
  differ still fall back to `misc` rather than guessing per dialect.
- **`asset fetch` can always name its library.** The whole-library form (no
  citation key) had no way to say *which* `.bib` when siblings shared the
  directory: the first positional is the citation key, so `asset fetch refs.bib`
  fell through to auto-detection and failed with "Multiple *.bib files found;
  specify one as an argument" — while the user had just specified one. It now
  accepts `--file` for that form (the same option `ref add` already uses when
  its key argument is omitted), reports a pointed error when a `.bib` path is
  passed where the citation key goes, and treats a blank key as "every entry"
  instead of looking up the empty key. `asset check` was never affected — it
  takes libraries as variadic positionals.

### Removed

- **Breaking:** `groups list-entries --strict` is renamed `--exact`, and its
  JSON key `strict` is renamed `exact`. Elsewhere `--strict` gates the exit
  code on findings, but here it selected exact-versus-descendant matching and
  never affected the exit code. The `list_entries_in_group_tree` keyword
  argument is renamed to match. No alias is kept.

## [0.5.1] - 2026-07-21

### Added

- Publish to PyPI via trusted publishing (OIDC) on tagged releases, alongside
  the existing GitHub Release attachment.

### Fixed

- **`init --pinax --from other.bib`** on an already-initialized library no
  longer silently ignores `--from`: it now merges in the template's
  maintenance-profile keys (`dialect`, `key-pattern`, `normalize-keys`,
  `sort-order`, etc.) that this library doesn't already have, aliasing-aware
  (a native `dialect` counts as set even if the template only supplies JabRef's
  `databaseType`). Keys the library already has are left untouched.

## [0.5.0] - 2026-07-21

First public alpha. Adds the optional **Pinax** corpus layer
(a `.bib` plus the materials it points to, addressed by citation key),
pynakes-native metadata with JabRef as opt-in interop, a canonical `format`
command, a native hierarchical group tree, and a resource-oriented command
tree. This remains an alpha: backward compatibility for the Python API, CLI
syntax, and JSON envelopes is not guaranteed until v1.0.

### Added

New commands and command families:

- **`format`** — deterministic, idempotent, layout-only whole-file rewrite with
  pynakes' preferred field ordering, indentation, trailing commas, and blank
  lines between entries. Preserves value expressions (bare macros,
  quoted/braced atoms, `#` concatenation) and retained source text;
  `--preserve-field-order` keeps custom fields in source order. `--check` exits
  1 when a file needs formatting (CI gate), `--stdout` prints without writing,
  `--recursive` walks a tree, and `format - --stdout` reads stdin.
- **`ref` family** — `ref add`, `ref import`, `ref show`, `ref edit`,
  `ref remove`. `ref import <identifier>` resolves DOI/arXiv metadata (with
  `--fetch` to also pull Pinax materials); `ref add` creates a manual entry.
  `ref show` / `ref edit` read and transactionally patch a single unique key
  (duplicate keys return a conflict rather than guessing). An under-specified
  invocation — `ref add` without a key, `ref edit` without change options —
  prompts interactively for the type and required fields (unsupplied ones only)
  using the library's lint rules. Interactive mode requires a terminal and
  errors under `--json` or headless stdin.
- **`tex` family** — manage the TeX sources that cite the library (the
  `tex-sources` metadata key): `list`, `add`, `remove`, `clear`, and `scan`
  (report/tag cited entries; formerly the `used` command).
- **`asset` family** — `asset fetch` downloads Pinax materials; `asset check`
  validates linked files and Pinax manifest state, with `--fix` to reconcile
  drift.
- **`corpus` family** — `corpus combine` / `split` / `batch`. `corpus split
  --minimal` emits a standalone one-entry snippet without the source library's
  metadata blocks or materials.
- **`groups list-entries <name>`** — query group-tree membership (descendant
  propagation by default, `--strict` for JabRef exact-match).
- **`metadata remove <key>`** deletes a single metadata key (auto-detecting the
  namespace, or `--namespace` to disambiguate); **`metadata adopt-jabref`** opts
  a native library into JabRef projection.

Pinax corpus layer (opt-in materials on disk, addressed by citation key):

- Offline `FileStore` foundation: `files-dir` metadata, deterministic material
  paths, presence scans, orphan/drift detection, provenance manifests, and
  Pinax-aware `corpus combine` / `split`.
- arXiv preprint download (PDF plus safe source-archive extraction) and
  open-access published-PDF download via OpenAlex, with a CrossRef fallback and
  bundled URL-construction overrides for major publishers.
- Institutionally entitled published PDFs (`asset fetch --published --access
  institutional`, using access already provided by your network, VPN, or proxy)
  and supplementary PDFs (`--supplement`). Downloads validate PDF magic bytes,
  treat authentication HTML as a skip, and record access context in provenance.
- A single `fetch-policy` metadata key (`preprint`, `published`, `source`,
  `bestpdf`; default `bestpdf`) replaces the old boolean flags, with
  per-invocation overrides `--preprint` / `--published` / `--source` /
  `--supplement` / `--bestpdf`.
- Self-documenting dot-separated material filenames: `<key>.published.pdf`,
  `<key>.preprint.pdf`, `<key>.source/`, plus recognized `.supplement.pdf` and
  `.erratum.pdf`.
- `dedupe merge` reconciles duplicate keys' materials onto the surviving key,
  preserving provenance rows and respecting `--dry-run`.
- `asset fetch` streams downloads with human progress (kept off JSON stdout) and
  reports the `files-dir` path; `ref add --fetch` and `ref import --fetch`
  import-then-fetch.

Metadata and groups:

- **pynakes-native metadata by default.** A fresh `init` seeds native `dialect`
  and `key-pattern` keys in `pynakes-meta` and emits no `jabref-meta`;
  `--jabref` (or `metadata adopt-jabref`) opts into a JabRef projection, after
  which aliased native keys are mirrored into their `jabref-meta` counterparts
  so JabRef never sees a stale value. Introduces a canonical metadata schema
  (`core` / `schema` / `jabref`) read through fallback-aware accessors, and
  `metadata set` value validation for known keys.
- **Native hierarchical group tree.** A `group-tree` key in `pynakes-meta`
  stores a hierarchy with full JabRef group-type parity (Explicit, Keyword,
  Search), bidirectionally projected to and from JabRef's `grouping` block and
  the flat `groups:` format. Keyword and Search groups are evaluated dynamically
  at query time. CRUD via `groups tree` / `add-group` / `remove-group` /
  `rename-group` / `move-group` / `update-group`; large trees are written across
  continuation lines.

Normalize, keys, and formatting:

- **Entry sorting in `normalize`** compatible with JabRef's `saveOrderConfig`,
  with a repeatable `--sort-by` override (e.g. `--sort-by author --sort-by
  year:desc`) and BibTeX-compatible crossref-parent ordering.
- **`normalize` adopts JabRef metadata as native keys** and can regenerate every
  citation key when `normalize-keys: true` / `--keys on` is set, renaming any
  Pinax materials to match.
- **Eight more JabRef v5.15 `saveActions` formatters**, plus additional
  JabRef-compatible citation-key markers (`authorlast`, `authIniN`, `authorIni`,
  `authorsN`); marker casing (`[auth]` / `[Auth]` / `[AUTH]`) now controls the
  output case.
- **CSV export** via `convert --to csv` (export-only; CSV does not round-trip).

Interop, CLI, and API:

- Resource-grouped `--help` panels and a matching `capabilities.command_groups`
  field.
- Citekey and `.bib`-file shell completion.
- Optional `file` argument with single-`.bib` auto-detection on every
  single-file command.
- `--backup` on all write commands, opt-in and off by default (writes are
  already atomic and re-parse-validated).
- `BibEntry.resolve()` / `BibFile.resolve()` shorthands for the read-only
  BibLaTeX inheritance view.

### Changed

- **Command tree reorganized into resource sub-apps.** Whole-library transforms
  stay flat (`normalize`, `convert`, `dedupe`, `lint`, `verify`, `enrich`,
  `search`, `inspect`); operations on a resource move under a noun:
  `add` / `import` / `remove` → `ref …`, `sources` / `used` → `tex …` /
  `tex scan`, `fetch` / `files check` → `asset fetch` / `asset check`,
  `combine` / `split` / `batch` → `corpus …`. The JSON envelope, exit codes, and
  per-command flags are unchanged.
- **`init` is pynakes-native by default** — native keys in `pynakes-meta`, no
  `jabref-meta` unless `--jabref`. `init` is also excluded from library
  auto-detection so omitting its path can't clobber an existing local `.bib`.
- **Metadata namespace routing is file-context-aware.** A JabRef-native key is
  written to `jabref-meta` only when the file is already JabRef-tracked;
  otherwise it stays in `pynakes-meta`.
- **`ref add` / `ref edit` interactivity is driven by the invocation, not a
  flag.** The `--interactive` / `-i` flag is removed: interactive mode triggers
  when the invocation is under-specified (`ref add` without a key, `ref edit`
  without change options). It now requires a terminal — under `--json` or
  headless stdin it errors with `InvalidInput` instead of blocking on a prompt.
- **`ref add` warns when the new entry is missing required fields.** A
  non-interactive `ref add KEY` still creates a bare stub, but now reports a
  warning (in the human output and the JSON `warnings` array) naming the
  required fields absent for the entry type, using the same rules as lint and
  interactive prompting.
- **`search` ranks results by match strength by default** (`key` > `title` >
  `author` > other fields > `groups` / `abstract`, file order as tiebreak);
  `--no-rank` restores raw file order.
- **Published-PDF resolution filters repository-hosted URLs** — arXiv, PMC, and
  institutional repositories are no longer misidentified as the version of
  record — and pre-validates candidate URLs with a HEAD request.
- **`enrich --published` promotes already-linked preprints** — an arXiv entry
  with both DOI and journal metadata becomes `@article` while keeping its
  `eprint` and related preprint fields.
- Provider transport consolidated under `providers/`, and `_fetch_text` uses
  httpx by default.
- The source distribution now includes the complete test suite, conformance
  corpus, fixtures, and opt-in agent-evaluation harness for downstream testing.
- Parser-conformance baseline pinned to TeX Live 2026 (BibTeX 0.99d, BibLaTeX
  3.21, Biber 2.21); `combine --dedupe` treats differing raw spelling as a
  conflict even when parsed fields match; required-field linting is
  dialect-aware.

### Fixed

- **`ref remove` no longer doubles the blank line** where an entry was deleted;
  the removal now consumes one adjacent separator when another block follows.
- **`fields rename` / `move` / `append` / `clear` match field names
  case-insensitively**, so a mixed-case name (e.g. `ArXiv`) no longer silently
  matches nothing.
- **Human-readable past-tense verbs for commands not ending in `e`.** Success
  lines read "Added", "Converted", "Repaired", "Linked" instead of "Addd",
  "Convertd", "Repaird", "Linkd".
- **Braced field values with a literal `%`** (e.g. `100% yield`) now parse and
  round-trip instead of being mistaken for line comments.
- **Metadata and `format` placement.** `pynakes-meta` stays at the top and
  `jabref-meta` at the file end; multiline group trees and colon-bearing group
  names survive `format` and reparsing; canonical formatting is idempotent and
  preserves retained source constructs (duplicate `@string`,
  malformed-but-round-trippable blocks, non-block text).
- **Citation-key title markers convert leading TeX math to text** — `\phi`,
  `\varphi`, `\Phi` contribute `Phi`; math delimiters and wrappers like
  `\ensuremath{...}` no longer leak into generated keys.
- **Usage errors keep the JSON contract.** Omitting a `.bib` that can't be
  auto-detected on a multi-positional command (`ref remove`, `fields rename`, …)
  now reports `InvalidInput` — or a reframed `{"status":"error",…}` (exit 1) —
  under `--json`, instead of a raw Click usage error. Without `--json`, humans
  still get Click's usage text and exit code 2.
- **Structured error reporting.** `keys check --json` includes duplicate-key
  findings with `severity`; `verify --online` reports `provider_error`
  separately from `doi_unresolved`; DOI errors name the provider; duplicate-key
  reports include entry indices; duplicate-key parser logging is lowered to
  `INFO` so it no longer appears alongside JSON on stderr.
- **arXiv and publisher fetch edge cases.** PDF-only arXiv submissions land in
  `skipped` (not `failed`) while preserving a PDF fetched in the same call;
  non-PDF publisher responses are skipped instead of saved as `.pdf`;
  `corpus split` no longer crashes routing an entry to a materials-less
  destination; a symlinked `.bib` anchors `files-dir` at the link path.
- Single-library auto-detection ignores RevTeX `*Notes.bib` auxiliaries; bare
  check commands and `keys repair` auto-detect the lone local `.bib`.
- `normalize --dry-run --diff --json` keeps valid BibTeX for a final braced
  field with no trailing comma and reports modified entries even when duplicate
  keys are present.
- `keys generate KEY FILE` regenerates a single key by default (`--all` for the
  whole library) and updates matching citations in linked TeX sources.
- List-valued metadata uses a shared convention — writers emit comma-separated
  values, readers still accept legacy semicolons — and `tex-sources` is merged
  across the JabRef and pynakes namespaces.
- Declare Click as a direct runtime dependency for CLI discovery and shell
  completion, fixing clean CI installs with newer Typer releases.
- **Group-tree CRUD persists metadata-only changes.** `groups add-group` (and
  `remove`/`rename`/`move`/`update-group`) reported success while writing
  nothing when the change touched only the `group-tree` metadata with no entry
  edit: the engine staged metadata mutations for the surgical renderer only on
  `metadata set`, so group-tree edits made straight to the model were never
  emitted (`modified: false` despite `metadata_changed: 1`). Metadata rendering
  is now derived from the pristine source snapshot, so all supported metadata
  mutations persist without operation-specific staging.
- **Surgical edits preserve the identity of byte-identical blocks.** Rendering
  previously found an entry by its raw text and replaced the first match, so
  editing the second of two identical duplicate-key entries could modify the
  first physical entry while the structured plan reported the second. The
  engine now snapshots exact source spans and applies validated offset edits;
  entry removals and metadata replacements use the same positional mechanism.
- **`is_dirty` reflects actual staged work.** It is now derived from rendered
  output plus deferred Pinax transactions instead of merely recording that a
  mutating command ran, so setting metadata to its existing value no longer
  makes `reload()` require `force=True` when nothing would be discarded.
- **`corpus combine --out X` where `X` is also an input no longer aborts.** A
  self-combine previously raised a `SameFileError` copying a Pinax material onto
  itself; `copy_materials_from` now skips a copy whose source and destination
  resolve to the same file. A self-combine also keeps the library's own
  `files-dir` instead of silently renaming it to the `--out` basename, and a
  non-self combine that changes the derived `files-dir` emits a warning.
- **`keys rename`/`generate` succeed on a library with no TeX sources.**
  Renaming a key when none are configured (no argument and no `tex-sources`
  metadata) is now a zero-update success with a warning rather than a
  `NoTeXSources` error — a fresh library has no manuscript linked yet.
  Explicitly passing sources that resolve to no `.tex` files remains an error.
- **`groups add-entry` keeps the group-tree in sync.** Adding an entry to a
  group absent from an existing `group-tree` previously wrote only the entry's
  `groups={}` field, leaving an orphan membership invisible to `groups tree`,
  `groups list`, and JabRef. When a tree exists the group is now registered as a
  node so the views agree; flat, tree-less libraries keep entry-field-only
  groups.

## [0.4.0] - 2026-06-26

Complete single-file BibTeX/BibLaTeX maintenance engine
with parser conformance later pinned for the public alpha to TeX Live 2026
(BibTeX 0.99d, BibLaTeX 3.21, Biber 2.21).

### Parser and round-trip fidelity

- Custom BibTeX/BibLaTeX parser with byte-for-byte round-trip fidelity; atomic,
  re-parse-validated writes; surgical minimal-diff editing.
- Handles `{…}`/`(…)` entry delimiters, nested/quoted values, escaped
  characters, multiline fields, `@string` macros (with concatenation and
  case-insensitive lookup), `@preamble`, and `@comment` blocks.
- `@string`, `#` concatenation, and BibLaTeX inheritance (`crossref`, `xdata`,
  `xref`, sets) resolved for field consumers while the original source remains
  available for round-trip writes. `BibFile.resolved_fields()` follows biber's
  default data-model inheritance (own > xdata > crossref; `xref`/sets opaque).
- Arbitrary BibLaTeX entry types (`@online`, `@set`, `@xdata`, …) and custom
  data-model fields pass through without a closed schema.
- Versioned conformance corpus pinned to TeX Live 2026; differential tests
  against `bibtex 0.99d` and `biber --tool`; property-based tests (Hypothesis)
  for parenthesis-delimited entries and all modifying operations.

### Commands

- **`init`** — create a new library with a metadata profile (`--type`,
  `--key-pattern`); `--from <file>` copies another library's maintenance
  conventions (dialect, key pattern, `saveActions`, journal/lint settings).
  Atomic write; refuses to overwrite unless `--force`.
- **`inspect`** — structured read of entries, strings, preamble, and comments;
  `--resolved` includes each entry's inherited field view.
- **`lint`** — required-field validation, key-pattern and journal-style checks,
  undefined BibTeX string references, cross-entry consistency findings
  (`--strict` for CI gating; multi-file aggregate envelope).
- **`keys generate|check|rename|repair`** — JabRef-compatible key generation
  (honors `keypatterndefault` and per-type metadata); passing a key regenerates
  a single entry, while `--all` regenerates the whole library.
- **`fields rename|move|append|clear|protect-title`** — surgical field edits
  with optional `--where` predicate filtering.
- **`groups list|add-entry|remove-entry`** — manage JabRef group membership.
- **`asset check`** — validate linked-file references.
- **`normalize`** — `saveActions`-driven formatter pipeline; DOI
  canonicalization; month macro normalization; author normalization; journal
  abbreviation/expansion (`--journal-style abbreviated|full`). Consolidates
  metadata with `pynakes-meta` at the top and `jabref-meta` at the file end.
- **`convert`** — BibTeX↔BibLaTeX dialect conversion; export to CSL-JSON, RIS,
  MODS, or EndNote tagged text (`--to csl-json|ris|mods|endnote`); import from
  those interchange formats (`--from csl-json|ris|mods|endnote`).
- **`add`** — import a reference by DOI, arXiv identifier, or journal article
  URL (nature.com articles, APS journals). Auto-detects identifier type; inserts
  before trailing metadata. Only metadata is fetched — no PDFs downloaded.
- **`search`** — free-text and field-scoped library search with `--where`
  filtering, field restriction, limits, and JSON output.
- **`used`** — detect/tag/export entries cited in LaTeX `.tex`/`.aux` sources;
  `--out cited.bib` extracts a cited-only subset. Falls back to `tex-sources`
  metadata.
- **`dedupe check|merge`** — detect and conservatively merge duplicate works.
- **`verify`** / **`enrich`** — opt-in `--online` lookups against authoritative
  metadata; `--published` checks (verify) or promotes (enrich) preprints to
  their published version.
- **`metadata list|set`** — inspect and update `jabref-meta`/`pynakes-meta`
  library settings.
- **`combine`** — union several `.bib` files into one; `--dedupe` collapses
  identical same-key entries, exits 2 on conflicts.
- **`split`** — route entries into multiple outputs by predicate (`--where`
  expression, `*`, `used`/`unused`, `group "Name"`); first-match or `--copy`.
- **`batch`** — transactional multi-operation edits: one preview, one commit;
  nothing written if any step fails.

### JabRef compatibility

- Full `saveActions` formatter suite (all JabRef v5.15 formatters).
- JabRef v5.15 metadata vocabulary fully classified; `jabref-meta` and
  `pynakes-meta` namespaces merged (pynakes overrides jabref).
- `.pre-commit-hooks.yaml` — `pynakes-lint`, `pynakes-keys-check`,
  `pynakes-files-check`, `pynakes-dedupe-check`.

### Agent and CI surface

- Stable JSON envelope + exit codes (0/1/2) on every command; `--dry-run`,
  `--diff`, `--json`; structured `plan` objects on every modifying command.
- `capabilities --json` — self-describing per-command schemas, error-code
  catalog, and predicate/search-query grammars.
- Single-library auto-discovery: when the current directory has exactly one
  `.bib` file, the library path can be omitted.
