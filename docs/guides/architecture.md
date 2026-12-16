# Architecture

The design reference for pynakes contributors and maintainers. For task-oriented
usage see the [Usage guide](usage.md); for direct Python use see the
[API reference](../api/index.md).

## Purpose

pynakes is a reference management engine for BibTeX and BibLaTeX bibliographies
and their research materials. Its Python API and CLI expose reference
acquisition, curation, comparison, validation, citation tracking and optional
material management. BibTeX and BibLaTeX bibliographies remain authoritative;
derived buffers and future indexes serve those files.

Preservation, reviewable changes and explicit conflicts are the architectural
foundation. Researchers, graphical clients, scripts, CI and agents consume the
same operations, with JabRef interoperability preserving existing workflows.

## Core invariants

These constraints apply across operation modules, interfaces, and releases:

1. **Round-trip fidelity.** Unmodified entries write back byte-for-byte unless
   canonical whole-file formatting is explicitly requested.
2. **Preserve before normalizing.** Unknown fields, duplicate citation keys,
   comments, JabRef metadata, line endings, and source encodings remain data.
3. **Make minimal edits.** Entry mutations go through `editing.py`, which
    changes the relevant raw field/key text while keeping the rest of the entry
    intact.
4. **Keep operation behavior consistent.** Operations mutate in place and
   return a count or structured report.
5. **Keep the CLI contract consistent.** Modifying commands use the shared JSON
   envelope and exit-code conventions.
6. **Be explicit about uncertainty.** Dedupe, metadata enrichment, and imports
   report conflicts instead of silently selecting a value.
7. **Keep the file authoritative.** In-memory state is a derived working view;
   there is no database or persistent sidecar state of record.
8. **Make side effects explicit.** Network access requires an online command or
   option, and provider responses can be cached when `--cache-file` asks for it.

## Domain vocabulary and core concepts

The model has three nested concepts: **entry** < **bibliography** <
**library**. A Pinax is not a fourth model layer; it is an optional mode of one
Bibliography when `pynakes-meta` declares a `pinax-files-dir`.

| Concept | Implemented class | Meaning |
| --- | --- | --- |
| Entry | BibEntry | One bibliographic record plus the raw entry text needed to preserve its layout. |
| Entry collection | EntryStore | Ordered, duplicate-key-tolerant container for a file's entries. Dict-like lookup returns the first match; explicit methods expose all duplicates. |
| File model | BibFile | Semantic content of one parsed .bib file: entries, declarations, comments, structured JabRef metadata, encoding, and line-ending style. |
| Metadata block | MetadataBlock | One top-level metadata comment — `@comment{jabref-meta: ...}` or pynakes' superset `@comment{pynakes-meta: ...}` (tagged by `namespace`) — represented both structurally and as raw text. |
| Bibliography (working unit) | Bibliography | A staged, reconciled handle over one `.bib` file — "a slice of references covering one aspect of a topic". Supports operations, preview, diff, commit, reset, reload, and external-change detection. |
| Pinax mode | FileStore + fetch primitives | Optional mode of one Bibliography together with its `pinax-files-dir` of citation-key-addressed materials. Plain bibliographies have no Pinax behavior. Includes agent inspection, file checks/fixes, arXiv material fetch, provenance manifests, set-operation copying, and coordinated key-edit material moves. |
| Library | Library (v0.10 development) | A declared set of bibliographies with direct reads, key lookup and cross-file search. Work identity, rollups and a derived Catalogue remain planned. See [Library](#library-a-declared-set-of-bibliographies). |
| Catalogue (index) | — (planned) | A derived, rebuildable search index over the Library (e.g. SQLite FTS). Never a competing source of truth; the Bibliographies are. Not implemented yet. |

### BibEntry: record plus preservation state

`BibEntry.fields` is intentionally an unrestricted `dict[str, str]`: standard,
BibLaTeX, JabRef, and user-defined fields all belong in the same model. An entry
also carries `raw_content`, its original source block. For a parsed entry,
`editing.py` synchronizes `fields` and `raw_content` so a single field edit has
a single-field diff. Entries created only in memory have no raw source and are
marked modified; the writer reconstructs them when necessary.

### EntryStore: a safe alternative to a dict

A plain `dict[str, BibEntry]` cannot represent a broken but common bibliography
state: two entries with the same citation key. EntryStore stores entries in
source order and accepts duplicates. It offers familiar `keys()`, `values()`,
`items()`, `get()`, and `[]` access, with **first match wins** semantics. Code
that needs lossless behavior uses `values()`, `get_all(key)`, or
`duplicate_keys()`.

The parser builds the `EntryStore` key index as it appends entries. Each key
maps to one position or, for duplicates, a list of positions in source order.
`Library.lookup` uses these positions to count all matches across members and
copy only the requested entries. Appends extend the index. Removal,
replacement and reordering invalidate it. Key renames advance a process-wide
counter, so each store rebuilds its index on its next lookup. Use the store's
methods for changes to membership or order.

### BibFile: one file's semantic view

BibFile owns the set of entries and top-level BibTeX constructs: `@string`
definitions, `@preamble` blocks, comments, and metadata. Metadata lives in two
namespace block lists — `jabref_metadata_blocks` for `jabref-meta` and
`pynakes_metadata_blocks` for the `pynakes-meta` superset. The flat
`jabref_metadata`, `pynakes_metadata`, and merged `metadata` mappings are fresh
derived views; update metadata through `metadata.set_metadata`, not by mutating
those dicts. Its `encoding` and `line_ending` record the source representation
for safe I/O.

Metadata has two independent axes. The parsed **namespace** records where a
block came from (`jabref-meta` or `pynakes-meta`), preserving source structure.
The key **owner** records who understands the setting: JabRef-native keys route
to `jabref-meta` by default for compatibility; pynakes-owned and unknown keys
route to `pynakes-meta`, where pynakes can extend JabRef without polluting
JabRef's namespace. The key **category** is only a domain label for inspection
and validation messages (`library`, `save`, `normalization`, `pinax`, …). See
the [JabRef compatibility guide](jabref-compatibility.md) for the full
namespace/owner/routing model and pynakes' native keys (`dialect`,
`sort-order`) that alias a JabRef equivalent.
For values, `MetadataBlock.raw` is the exact source comment, `value` is the
parsed payload with JabRef's trailing semicolon preserved when present, and
`normalized_value` is the stripped display/semantic view used in reports.

The BibFile is mutable by design. Operations change it in place and return a
count or domain report; they do not return a replacement BibFile.

### Bibliography: lifecycle and optimistic concurrency

Bibliography is the engine facade for one .bib file. It binds the mutable
BibFile to pristine text, entry snapshots, and a file fingerprint. A
bibliography is a *derived editing buffer*, not a second source of truth.

~~~text
open / from_text / from_bibfile
             |
             v
  stage operation methods (in memory only)
             |
      +------+------+
      |             |
      v             v
 preview()/diff()  reset() -> restore pristine state
      |
      v
 commit() -> check fingerprint -> validate/write atomically -> refresh snapshot
~~~

`commit()` rejects an externally modified bound file with
`ExternalModificationError` unless `force=True` is selected deliberately.
`externally_changed()` exposes the same check to long-lived consumers;
`reload()` refuses to discard dirty staged state without `force=True`.

`FileFingerprint` is the observed state used by that optimistic-concurrency
check; `CommitResult` reports whether a commit wrote, its staged diff, and the
number of changed entries.

#### State model: a thin handle over a file-derived buffer

The lifecycle above follows directly from two core invariants — the file is
authoritative, and behavior is deterministic:

- **Bibliography is a thin stateful *handle*** bundling
    `{path, lib, pristine snapshot, fingerprint, is_dirty}`. Its in-memory state
    is a derived buffer over the file, never an authoritative model.
- **Rendering and diffing are derived from explicit snapshots.** Bibliography
  retains pristine text plus identity-aware entry/comment source spans, then
  derives preview text and a diff from its staged `BibFile`. Offset-based edits
  keep byte-identical duplicate blocks distinct.
- **Litmus test for any state:**
    *if I delete it and re-read from disk, do I lose anything?* No → a safe
    derived buffer. Yes → a second source of truth, which is not allowed.

The same object serves both consumer shapes: the CLI uses it transactionally
(`open → op → commit`); a long-lived application may hold it open across edits.
In both cases the buffer stays derived and `commit()` reconciles with the live
file.

#### External-change detection

Several actors can edit the same file — the application, the user's text editor,
and an agent — so the engine treats the file as truth and the buffer as derived,
reconciling like an editor reloading a changed file:

- **Clean buffer + file changed on disk → reload cleanly.** Nothing is staged,
    so the buffer can mirror the new disk content.
- **Dirty buffer + file changed on disk → conflict, never silent clobber.** The
  consumer is notified and decides; the engine does not auto-resolve.
- **`commit()` while the disk changed since open → `ExternalModificationError`**
  (unless forced), so a save can't overwrite an external edit blindly.

The engine exposes only the *pull* primitives this needs — `fingerprint` /
`externally_changed()`, `reload(force=False)`, and `is_dirty`. A push-style
filesystem watcher is intentionally **not** in core: it is a background thread
(non-deterministic, dependency-bearing, and a UX concern), so the watch loop is
a consumer's job. If a push helper ever earns its place it would ship as an
opt-in extra, never required by core.

### Library: a declared set of bibliographies

The definition below describes the implemented file-backed Library. The
[accepted backend design](../design/library-backends.md) extends `Library` to a
common read interface over backend-owned collections, initially wrapping these
file-based reads. An optional Zotero backend must pass its compatibility gate.
The selected backend remains authoritative; views and indexes are derived.
Placement, edits and material writes are backend-specific capabilities.
The common read protocol and native/Zotero adapters are implemented in
`library/backends/`; `Bibliography` retains its existing file lifecycle and
source-fidelity contract. See the [Zotero guide](zotero.md) for supported reads
and guarded project selection.

The v0.10 development API implements membership, direct reads, key lookup and
cross-file search and routed additions in `pynakes.library`. Reports retain
source locations, duplicate-key occurrences and partial-read diagnostics. The
[API guide](../api/index.md#reading-a-library-v010-development) documents the
manifest and read semantics. General work-identity reports, rollups and the
Catalogue below describe the remaining design, not implemented features.

Each `Library` holds its snapshot in memory. Its `_loaded` tuple stores each
parsed bibliography with its path, SHA-256 digest and file stamp. No snapshot
is saved to disk. Reopening the Library reads the sources again.

`Library.lookup` and `Library.search` read this snapshot. Before each
`describe`, `get` or `scan`, `BibTeXLibraryBackend` checks that the snapshot
is still current. The same check guards routed writes and ingestion. It
resolves membership again, verifies the manifest and loaded file digests,
and retries failed members to detect changes in coverage. This still reads
every loaded file, but reuses the parsed entries. A page only resolves fields
and identifiers for the occurrences it returns.

A **file-backed library** is a set of bibliographies chosen to be searched and
reconciled as one collection. Its members are `.bib` files, each with its Pinax
when it has one. The library adds **membership** and **routing**, and is the
scope for **work identity across members** and a future, rebuildable
**Catalogue**. Reference data stays in the members:

- **Reference data stays in the members.** Entries, formatting settings and
  Pinax materials remain authoritative there. The Library owns membership and
  cross-member routing policy. Removing a library changes no `.bib`.
  Per-bibliography settings stay in each file's `pynakes-meta`.
- **Membership is explicit:** listed files, or a declared root with a pattern.
  A library never scans directories it was not given.
- **Writes select one member.** Lookup and search read across members. Routed
  additions check all members for existing work, select a destination, and stage
  through its `Bibliography`. Moving existing records or materials between
  members and multi-file reconciliation remain separate, planned operations.
- **Identity is its contribution.** Two entries in different members can be
  one work; a repeated citation key alone does not establish that. Reports
  keep each entry's file and key, and keep exact and probable matches apart.

A library is declared in two ways. A command given several member files forms
an unnamed library for that call, which suits scripts and agents. A **library
manifest**, a small TOML file, makes a named library that can be reopened: it
lists the members (paths or patterns, resolved from the manifest's own
folder), an optional name, where the Catalogue lives, and optional placement
rules in `routing`. [Routing](library-routing.md) is a Library policy because it
selects among members; defaults for import, normalization and formatting stay
in each `.bib`.

Membership is recorded in the library, not in the members, so one file may
belong to several libraries. Libraries do not nest. A single master `.bib` is a
library of one member: library scope is about whose bibliography it is, not how
many files it has.

A library is distinct from neighbouring concepts:

| Not | Why |
| --- | --- |
| A `.bib` file | One file is a `Bibliography`; a library has one or more of them as members. |
| A project | A project is a manuscript's bibliography and its sources. It may read a library (import from it, compare against it) but does not own or curate it. |
| Linked bibliographies | A link is declared in both files it joins and constrains them; membership is the library's claim alone, and a link may cross library boundaries. |
| A directory | A root is a way to list members, not the library itself. |

## Layers and dependency direction

~~~text
CLI / external callers
          |
          v
Bibliography lifecycle facade (engine/)
          |
          v
Domain operations (groups, keys, fields, dedupe, integrity, ...)
          |
          v
Editing + model + parser/writer + I/O
          |
          v
                         .bib file
~~~

The CLI is intentionally thin: it opens a Bibliography, invokes an operation,
previews or commits it, and emits the structured output envelope. Domain modules
depend on the model and editing helpers, not on CLI behavior. Bibliography
delegates to those modules rather than duplicating transformation rules — which
is also the proof the boundary is correct: a downstream consumer can drive the
same `open → op → diff/commit` flow the CLI does.

### Package boundaries

The top-level `pynakes` package resolves and caches its public exports on first
use. Importing `BibEntry` loads the model without initializing the engine.
The metadata provider package also loads individual providers on demand.
The CLI registers Zotero commands for help and schema discovery, then loads
the local API adapter when a Zotero command runs.

`engine/`, `analysis/`, `lint/`, `filestore/`, `fetch/` and `library/` group
each domain's implementation with its private helpers. Existing imports such as
`from pynakes.engine import Bibliography` and
`from pynakes.analysis import analyze` remain supported. Small foundational
modules (`model`, `editing`, `identity`, parser/writer and I/O) stay directly
under `pynakes`.

`library/backends/base.py` owns source-neutral records, the read protocol,
pagination and query filtering. `bibtex.py` adapts the native Library;
`zotero.py` implements explicit local API reads, with citation conversion in
`_zotero_projection.py`. The contracts do not import either adapter. The root
`library_backend.py` and `zotero.py` modules retain compatibility exports.
`project_selection.py` remains separate: it coordinates a backend read and an
independently owned bibliography transaction.

`lint/__init__.py` loads the validation engine on first public API access.
This lets metadata schemas, directives and key operations use the lightweight
finding definitions without a parser/metadata/lint import cycle. Within the
engine, `_entry_style.py` applies a destination bibliography's settings to an
inserted entry; it is not multi-file Library policy.

`cli/` owns the application assembly, shared envelopes/errors, argument
discovery, completion and command-schema introspection. Callbacks live in
`cli/commands/`. The console script and `python -m pynakes` both call
`pynakes.cli:main`. Direct `ref show` and `search` invocations register only
that command using the same options, callback and error handling as the full
application. Help, completion, global options and command introspection use
the full `pynakes.cli:app` object, which remains available to Python callers.
Importing infrastructure such as `cli._errors` does not construct the app or
register command callbacks. Domain operation packages never import the CLI.

`fetch/` owns material acquisition, candidate discovery, request diagnostics,
archive extraction and progress events. Pinax remains filesystem-only:
`_material_urls.py` contains the offline host classification and URL-redaction
rules shared by fetch and stored provenance. Storage no longer imports download
helpers for those rules. Provider transport reads `_version.package_version()`
instead of importing the public package facade; the same lazy, cached lookup
backs `pynakes.__version__`.

`tests/test_import_boundaries.py` checks the installed package or checkout for
cycles in declared eager imports, domain-to-CLI dependencies, and upward
storage/backend-contract dependencies. Function-local and dynamic imports are
outside that static audit; fresh-process import tests and workflow tests cover
actual initialization. These checks establish concrete boundaries without
claiming that every runtime dependency is statically known.

## Parsing, preservation, and writing

### Parsing

`bibtex_parser.parse_bib(text)` is a custom parser. It constructs
BibFile/BibEntry instances, keeps duplicate keys, captures each entry's raw
text, collects top-level comments and declarations, detects line endings, and
parses JabRef metadata blocks. It deliberately does not use a general BibTeX
dependency: round-trip control is more important than normalizing an input into
another BibTeX library's data model.

Parsing is conservative, not a formatter. Field values are represented as
strings, unknown entry fields survive, and malformed structural input raises
`ParseError` with source context.

### Parser conformance baseline

The parser-conformance target is pinned to **TeX Live 2026** (BibTeX **0.99d**,
BibLaTeX **3.21**, and Biber **2.21** as the BibLaTeX input-validation oracle).
The versioned corpus runs in CI. External BibTeX/Biber oracle tests are
optional and skip when the tools are absent; the default CI matrix does not
install them. This baseline does not establish broader standards compatibility.

### Surgical edits

`editing.py` is the only mutation boundary for entry fields, entry keys, and
entry types. Its raw-text functions make localized changes; its entry-level
helpers also update `BibEntry.fields` and modification state. Operation modules
must use these helpers instead of assigning `raw_content` directly or rebuilding
entries.

`splice_into_text()` applies known raw-entry replacements to the original file
text. Bibliography uses it so untouched text between entries remains stable
during a normal staged commit.

### Writing and I/O

`bibtex_writer.write_bib()` serializes a BibFile. Unmodified entries with
`raw_content` are emitted verbatim; modified or source-less entries are
reconstructed with their insertion field order. This is an **entry-level**
round-trip guarantee. Direct whole-file serialization can reassemble top-level
constructs, so callers wanting the smallest possible file diff should use
Bibliography.

`io.load_bib()` detects the encoding from bytes before parsing. A byte-order
mark names it (`utf-8-sig`, `utf-16-le`/`-be`, `utf-32-le`/`-be`), and a write
puts the same mark back, so such a file still round-trips byte for byte. Without
a mark the file is UTF-8, or Latin-1 when it holds no UTF-8 multi-byte character
at all. A file that is UTF-8 apart from a few stray bytes, or that contains a
NUL byte without a mark (binary data, or UTF-16 without a mark), is refused with
a `ParseError` naming the line rather than silently read as Latin-1 or as an
empty bibliography. `save_bib()` and `save_text()` support backup creation,
temporary-file writes, re-parse validation for BibTeX text, and replacement of
the destination. They return `SaveResult` rather than exposing ordinary write
failures as raw tracebacks to the CLI. With atomic writes and backups enabled, a
copied backup is staged without moving the original, then the prepared
destination replaces the original in one filesystem operation. The temporary
file is synced to disk before that replace and, on POSIX, the directory after
it, so a save that reported success survives a crash or power loss right after
it. Handled failures clean up temporary files. These are safety mechanisms and
design goals, not formal guarantees against every process crash,
operating-system failure, or storage failure.

## Analysis boundary

`pynakes.analysis` owns the public `analyze` and `coauthor_network` APIs, their
report types and configuration helpers. The CLI exposes a bounded `analyze`
summary and a separate `coauthors` command for full networks, ego views and
exports. The latter name identifies the relationship being inspected without
implying general author editing or unrelated graph types.

Both reports use `analysis/_people.py` for author interpretation: normalized
`Last, First`, compared brace-, space- and case-insensitively, with `others`
recorded as truncation rather than a person. Their author counts must reconcile.
Variant names and conflicting ORCIDs are review evidence, never instructions to
merge or split identities automatically. A multi-name focus is a view, not an
identity assertion. Identity curation uses the shared editing operations.

Preserve selection-wide counts separately from visible collaborators and
connectivity excluding focus. Exported documents retain warning and exclusion
context. Time slices reuse selectors; focus and output choices are views, while
the author-list limit is a behavior policy exposed through API, CLI and
metadata. See the [co-authorship guide](usage.md#coauthors) for report semantics
and examples.

## Domain modules

| Module | Concept it owns |
| --- | --- |
| groups.py | JabRef-compatible flat membership stored in an entry groups field. |
| group_tree.py | Hierarchical group model, native pipe-delimited format, CRUD operations, and tree-aware entry queries. JabRef group parsers/serializers live in `metadata/jabref.py`. |
| keys.py | Citation-key generation, validation, duplicate detection/repair, and key renames. |
| fields.py | Generic field changes, simple predicates, and title capitalization protection. |
| authors.py | BibTeX name-list splitting, last-name extraction, and conservative/JabRef-style normalization. |
| importer.py | Reference-import orchestration: canonical identifier resolution, duplicate checks, citation-key assignment, and conversion from normalized provider metadata into staged entries. |
| identity.py | Offline normalized work evidence and conservative, explainable comparison (`exact`, `probable`, `conflict`, or `unknown`); shared by dedupe, import, and integrity routing. |
| providers/records.py, providers/registry.py | The provider-neutral `ReferenceMetadata` boundary and explicit deterministic import-provider selection. |
| providers/metadata/, providers/repositories/ | External-service implementations grouped by role; callers import providers from these role-specific packages directly. |
| providers/url_resolvers/ | Ordered declarative identifier, repository, publisher, and catalogue URL recognition. Ordinary publisher URL-to-DOI patterns are table entries rather than standalone clients; recognition is offline, so any lookup a resolved identifier needs belongs to its provider. |
| filestore/ | Pinax material paths, presence scanning, orphan/drift detection and repair, provenance manifests (the `PinaxManifest` mixin in `filestore/_manifest.py`), material copying, and atomic writes inside a configured `pinax-files-dir`. |
| fetch/ | arXiv material URL construction, injectable PDF/source byte fetchers, safe source archive extraction, and FileStore installation. |
| metadata/ (core.py, schema.py, jabref.py, _jabref_groups.py) | Structured top-level metadata, layered by dependency direction: `core` is the namespace-neutral comment engine (parse/format/set/remove/consolidate); `schema` is pynakes' own canonical key registry and native reads, JabRef-unaware; `jabref` is the compatibility adapter — JabRef's key tables and value grammars, the JabRef group parsers/serializers (`parse_jabref_grouping`, `format_jabref_grouping`, `parse_jabref_groups_lines`, implemented in `_jabref_groups` and re-exported by `jabref`), owner/namespace arbitration, and fallback-aware accessors (`library_dialect`, `library_sort_order`). Domain code depends on `schema`'s concepts through `jabref`'s accessors, never on JabRef's literal keys. See the [JabRef compatibility guide](jabref-compatibility.md). |
| journals.py | Exact title/ISSN mapping plus LTWA-style journal abbreviation/expansion. |
| normalize.py | Policy orchestration over title, author, journal, DOI, and page-range operations. |
| convert.py | Conservative BibTeX/BibLaTeX convention conversion. |
| scrub.py | Private-content removal for a public release: the default private-field set, the bibliography's own `scrub-*` policy, and the metadata/free-comment block classification. |
| files.py | Parsing and resolution/validation of BibLaTeX linked-file descriptors. |
| usage.py | LaTeX/AUX citation extraction, used/unused analysis, TeX citation-key rewrites, and subset projection. |
| lint/ | Local structural/semantic findings such as missing required fields, malformed DOI, groups, and duplicate keys. BibLaTeX required-field rules cite the official CTAN BibLaTeX manual, section 2.1 entry types and aliases, as their source of truth. |
| dedupe.py | Duplicate-work clustering and conflict-first merge planning. |
| integrity.py | Opt-in provider-backed verification and conservative enrichment; re-exports the preprint publication check. |
| _integrity_common.py, _integrity_published.py | Integrity report types and shared field accessors; the preprint detection/promotion half of the integrity surface. |
| entry_types.py | Which field holds a container title or eprint provenance, given the entry type and dialect. |
| bounded.py | The bounded-read contract: field projection, character limits, and pagination whose cursors are bound to a bibliography snapshot and a selection. |
| entry_reader.py | Per-entry records for bounded reads: triage summary or field projection, plus the included materials and recorded provenance. |
| saved_queries.py | Named `--where` expressions stored as `query-<name>` in `pynakes-meta`, validated with the shared parser and evaluated on demand. |
| analysis/ | Public API for bibliography analysis: `analyze` composes descriptive reports from the entry store, groups, lint, linked files and Pinax; `coauthor_network` returns the full co-authorship graph. Exports both report types and the co-author configuration helpers. |
| analysis/_coauthors.py | Private graph implementation behind `analysis.coauthor_network`: pairs, components, ego views, and name-variant candidates (`analysis/_variants.py`), rendered as JSON, GraphML or Markdown (`analysis/_render.py`); shares author interpretation through `analysis/_people.py`. |
| diff.py | Unified diff generation. |
| cli/ (_app.py, _common.py, commands/) | Thin Typer application assembly, shared JSON/error/check plumbing, and one command module per command family. |
| capabilities.py | Machine-readable declaration of the implemented CLI surface. |

### Result and report objects

Report dataclasses make mutable operations inspectable without hiding their
effects. They provide `to_dict()` where structured output is needed. The
[API reference](../api/index.md#result-and-analysis-objects) documents each
class's behavior.

| Area | Classes | Concept |
| --- | --- | --- |
| Normalization/conversion/journals | NormalizeOptions, NormalizeResult, ConvertResult, JournalMapping, JournalSources, JournalResult | Configured policy, source layers, applied transformations, and warnings. |
| Work matching/dedupe | WorkIdentifier, WorkIdentifiers, WorkEvidence, WorkMatch, DuplicateCluster, MergeConflict, ClusterMerge, DedupeMergeReport | Explainable evidence comparisons, conservative merge outcomes, and unresolved ambiguity. |
| Integrity | IntegrityIssue, VerifyReport, FieldUpdate, EnrichReport, PublishedCandidate, PublishedReport | Remote-check findings and intentionally applied metadata changes. |
| File/usage/lint | LinkedFile, FileCheckReport, UsageReport, LintIssue | Read-only analysis findings and summaries. |
| Metadata/I/O | MetadataUpdate, SaveResult | A precise raw metadata replacement and a write outcome with backup/error context. |

## Errors, conflicts, and CLI contract

There is no artificial global exception hierarchy. Each domain exposes a
specific exception where callers need structured recovery:

| Condition | Exception / outcome |
| --- | --- |
| Structurally malformed BibTeX | ParseError |
| Reference import failure, duplicate provider identity, explicit key conflict | ReferenceImportError (with DOI/arXiv specializations), DuplicateReferenceError (with DOI/arXiv specializations), CitationKeyConflictError |
| Unrecognized identifier passed to `ref import` | UnsupportedIdentifierError |
| Unsupported JabRef key pattern | UnsupportedCitationKeyPatternError |
| Duplicate/ambiguous metadata block | DuplicateMetadataError |
| Ambiguous duplicate-work merge | DedupeConflictError with MergeConflict values |
| Failed provider lookup or parse | MetadataFetchError |
| Concurrent file modification during a bibliography commit | ExternalModificationError |

The CLI converts expected failures into the documented JSON/error envelope:
success is exit code 0, errors exit 1, and conflicts exit 2 with options where
an interactive choice is possible. Modifying command responses share `status`,
`action`, `file`, `dry_run`, `modified`, `modified_entries`, and `warnings`;
`--diff` adds a unified diff. The complete contract is in the
[LLM integration guide](llm-integration.md).

## Network boundary

Only explicit reference import, integrity workflows, and Pinax download
primitives contact providers. Integrity workflows require an explicit
`online=True`/`--online` opt-in and support deterministic caching; Pinax
downloads require the explicit `asset fetch` command or
`ref add` / `ref import --fetch`.
Plain `.bib` maintenance never fetches materials. Network parsing lives in the
provider implementations; `importer.py`, `integrity.py`, and `fetch/`
translate provider failures into their domain errors. Tests mock or fixture
this boundary so the normal suite never relies on external availability.

Every request goes through one guarded client in `providers/_http.py` (publisher
landing-page discovery included); it ignores environment proxy settings. The
default HTTP transport validates every request, redirects included: only
`http`/`https` without credentials, and only to public addresses. It pins the
validated address, so a second DNS answer cannot redirect the connection to a
private one. Each fetch has one overall deadline, 120 seconds by default.
Retries, DNS resolution, and every socket read and write are bounded by it, so a
stalled resolver or a server trickling bytes cannot extend a request past it.
Metadata responses are capped at 8 MiB and material downloads at 512 MiB.
Provider XML with entity declarations is refused.

A caller-injected `urlopen`-style opener owns its redirects, destinations, and
per-read timeouts. pynakes validates only the initial URL, then reads the
response in bounded chunks with `read(size)`. It enforces the size cap and
checks the overall deadline between chunks.

## Testing and change discipline

Tests cover model behavior, parser/writer fidelity, operation modules, the
Bibliography lifecycle, CLI JSON/exit contracts, and regression fixtures. The
critical tests are parse → edit → write → parse paths and staged bibliography
diffs: they guard preservation, not merely semantic field values.

Every behavioral change must add tests and update CHANGELOG.md. The checks a
change must pass are listed under
[Development checks](installation.md#development-checks);
[Type checking](type-checking.md) explains the `ty` baseline.

## Deliberate non-goals and future boundaries

The core does not own a database of record, GUI, cloud sync, PDF extraction,
arbitrary shell execution, or LLM API calls. An MCP server is a transport
concern too: the planned MCP companion is a separate package that adapts the
engine, and the CLI already provides a machine-readable, safe agent interface.

Pinax mode is implemented: one `Bibliography` plus its `pinax-files-dir` of
materials. The v0.10 development `Library` API adds direct cross-file reads.
Routed additions are available through `library add`. General work-identity
reports, rollups and the derived, rebuildable `Catalogue` are still planned —
see [DEVPLAN.md](https://github.com/maiani/pynakes/blob/main/DEVPLAN.md) for the
roadmap.

- [API reference](../api/index.md)
- [Usage guide](usage.md)
- [Philosophy](../vision.md) and
    [DEVPLAN](https://github.com/maiani/pynakes/blob/main/DEVPLAN.md) for design
    and roadmap.
