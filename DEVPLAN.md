# pynakes development plan

pynakes is a **reference management engine for BibTeX and BibLaTeX
bibliographies and their research materials**. The next goal is to let a
researcher or an agent follow a citation from a manuscript to the exact source
passage, record a judgment, and revisit only the evidence affected by a
revision.

The [engine](CHANGELOG.md) supports bounded reads, native Library
routing, managed PDF ingestion and recovery through Pinax, and read-only Zotero
access with guarded selection and refresh into project bibliographies. The
selected backend remains authoritative. A standalone `.bib` stays useful without
an index, service, network connection or model.

## Road to 1.0

| Release | Research workflow | Main dependency |
| --- | --- | --- |
| [0.12](#v012--repository-acquisition-at-scale) | Acquire papers and related files from Hexagon, GitHub and Zenodo in bulk | Provider registry, identity checks and Pinax |
| [0.13](#v013--fast-library-sessions-and-agent-access) | Reuse a Library session, index identifiers and give agents bounded access | Existing Library and Bibliography APIs |
| [0.14](#v014--scientific-retrieval-from-tex-and-pdf) | Find passages, equations and figures in PDF and TeX sources | Versioned materials and rebuildable indexes |
| [0.15](#v015--citation-context-discovery-and-integrity) | Trace citations, check publication status and find gaps in a reading list | Source locations, citation scanner and work identity |
| [0.16](#v016--evidence-comparison-tables-and-manuscript-review) | Compare papers and review manuscript claims against saved evidence | Stable evidence anchors and citation contexts |
| [0.17](#v017--reproducible-reviews-resumable-plans-and-receipts) | Reproduce and resume a review after papers or manuscripts change | Review records, ingestion ledger and guarded writes |
| [0.18](#v018--project-assembly-and-synchronization-of-linked-bibliographies) | Assemble projects and synchronize linked bibliographies | Library selection, declared links and recovery |
| [0.19](#v019--curation-decisions-and-bibliographic-consistency) | Reconcile duplicates and retain curation decisions | Editing, identity and evidence contracts |
| [1.0](#v10--pin-the-exercised-public-api) | Pin the exercised Python API and persistence contracts | End-to-end acceptance below |

Versions give the intended order. Split oversized releases and renumber later
milestones as needed. Acquisition can progress alongside sessions, and existing
bibliography and editor work continues throughout. Command names and storage
formats below are proposals until implemented. Track completed work in
[CHANGELOG.md](CHANGELOG.md) and release evidence in [RELEASE.md](RELEASE.md).

Compare changes against the [v0.11 measurements](evals/scale/README.md)
and [performance budgets](#performance-budgets). Reduce the cost of loading
the CLI and engine for fresh reads. Measure dispatch separately from parsing
and keep checking real commands alongside the version shortcut.

### Two end-to-end acceptance cases

1. **Acquire 100 mixed links.** Start with arXiv, journal, Hexagon, GitHub and
   Zenodo URLs, including mirrors, different versions, a multi-paper repository
   and unavailable files. By v0.14, account for every input, review uncertain
   matches, acquire selected materials and search their contents. Repeat with
   one changed source. Report requests, bytes transferred, parses, extractions,
   index updates and elapsed time. Reuse unchanged verified work.
2. **Review a manuscript twice.** Start with a draft and 30 papers. By v0.17,
   compare methods, trace claims to evidence and record disagreements. Hand the
   review to a different agent, revise one claim and add six papers. Show the
   new and stale items, retain unaffected judgments and export a scrubbed
   bibliography. A reviewer must be able to inspect each finding offline when
   its cited material is present.

Use invented fixtures for repeatable runs and separate, explicit live checks for
provider access. Pynakes verifies identities, locations and freshness. People
and external agents author interpretations. Researchers judge scientific merit.

### Standing commitments

#### The beta promise

The **CLI** is in beta: its command syntax, options, JSON envelope, exit codes,
and error codes are a contract that changes only through a documented
deprecation. The Python API keeps its current status — the intended public
surface in [docs/guides/public-api.md](docs/guides/public-api.md), with breaking
changes documented but not deprecated — until 1.0 pins it.

- **A frozen surface, with deprecation.** Removing or renaming a command,
  option, envelope key, `action` value, exit-code meaning, or error code takes
  one minor release in which the old form still works and emits a structured
  warning (`{"type": "deprecated", "old": ..., "new": ...}`) before it is
  removed. Additions may ship in any minor release; patches fix bugs only.
- **No known data-loss bugs.** No command silently changes bytes outside the
  entries it edits, writes an unparseable file, reports a failed write as a
  success, or leaves a multi-file operation half-applied.
- **No tracebacks.** Every failure is a JSON error carrying a catalogued code.
- **Tested where advertised.** Every operating system and Python version the
  package metadata claims runs the suite in CI, as do the declared dependency
  floors.
- **Docs describe the real surface**, with a command reference generated from
  the live CLI.

#### Standing decisions

- The Python API is its own interface: a `Bibliography` method no command calls
  is not dead code for that reason alone.
- `--strict` gates a read-only command (`lint`, `verify`, `dedupe check`,
  `asset check`) or the completeness of `asset fetch`, always
  emitting the full envelope before exiting 1; `--check` is a transform's
  check mode
  (`format`, `scrub`). `-f` is `--file` everywhere, `--field` is a
  `name=value` assignment, and `--out PATH|-` is the one output flag.
- Settings are named for the command that applies them and `lint` verifies
  them. A setting for one entry is a directive comment above it
  (`% pynakes: verb args -- reason`), never a `pynakes-*` field; a new
  directive adds a word to `ref directive`, not a command.
- Git calls pynakes; pynakes does not call git. Git integration takes the form
  of drivers git invokes with the file versions in hand (`.gitattributes`
  `diff=`/`merge=`), so the engine still only sees files. No command reads
  repository state implicitly: output never depends on a dirty tree, the index
  or history, and the one planned exception, a revision-scoped selection, runs a
  read-only `git` subprocess only when its flag is passed, as `--online` gates
  the network. Locating the project boundary by a `.git` marker (key renames
  that rewrite TeX citations) is a filesystem check, not a git read. No git
  library dependency.
- No project-level config (`pynakes.toml`, `[tool.pynakes]`): each `.bib`
  carries its own formatting and operation settings. The Library manifest
  declares membership, an optional Catalogue location and cross-member routing
  policy. Routing belongs to the Library; it is not another bibliography
  setting.
- A personal Library and a project bibliography have separate ownership and
  lifetimes. Shared project copies need explicit selection and synchronization;
  they do not inherit private notes, paths or materials automatically.
- New Library additions have one owning member. Transversal collections such as
  books can take priority over subject collections; groups, keywords and search
  express overlapping interests. Existing duplicate occurrences remain readable
  and diagnosable. Routing never silently repartitions existing members.
- PDFs belong to the Library as Pinax materials when managed ingestion is
  requested. Initially, each member owns a distinct relative Pinax root beneath
  the Library directory. Several bibliographies must not independently mutate
  one shared store. Cross-member relocation needs a separate identity and
  recovery contract before it can move references and their materials.
- The library's key style is never inferred silently. `keys pattern` proposes
  a pattern, `metadata set` stores it, and `ref import` only warns. Keys
  change only after the pattern is stored.
- Progress for people goes to stderr as plain lines, so captured output keeps
  it. A `--json` run writes nothing to stderr, because agents often read
  `--json 2>&1` as one JSON document.
- `normalize` owns value conventions (title protection, text encoding);
  `fields` only edits fields. `keys usage` stays apart from `tex scan`: one
  key's occurrences in the sources given, with no `.bib`, is a different
  question from a used/unused/missing report for a whole bibliography.
- Group-tree commands edit the hierarchy, not entries, unless asked:
  `groups rename --members` moves memberships, and `groups remove` keeps them.
- Keep the shared public `pynakes.analysis` API and distinct CLI views: bounded
  summaries in `analyze`, full networks in `coauthors`. See the
  [analysis boundary](docs/guides/architecture.md#analysis-boundary) for
  ownership and identity semantics; future Library rollups must preserve them.
- BibLaTeX extended names (`family=..., given=...`) are not parsed yet. Add any
  future support to `authors.py` so all consumers share it. Identity corrections
  remain ordinary reviewed edits or future v0.19 directives. Editors as
  co-authors (with an explicit role choice), per-year pair counts beyond
  first/last year, and fractional counting remain unscheduled extensions.
- The surface contract is enforced by `tests/test_contract.py`, read from the
  live command tree; tests read option choices from `capabilities --json`,
  never from rendered `--help`.
- The ty baseline (`[[tool.ty.overrides]]` in `pyproject.toml`) only shrinks. No
  module exceeds 800 lines; `fetch/__init__.py`, `normalize.py` and
  `lint/_checks.py` are near it and must be split before substantial additions.
- Actions are referenced by major version tag, not commit SHA. The release
  workflow's TestPyPI option needs a `testpypi` environment and a trusted
  publisher on test.pypi.org first. The local-only `v0.6.2` tag was never
  released; retire it or leave it unpushed.

#### Editor track

The VS Code extension is versioned on its own; 0.1.0 is an **alpha**
pre-release with no compatibility promise of its own, consuming nothing but the
beta envelope. Its scope is a bibliography belonging to a document or
repository being edited, not library-scoped exploration (see
[Graphical clients and their scope](docs/vision.md#graphical-clients-and-their-scope)).

- **Thin-client discipline** — no BibTeX parser, metadata schema, or source of
  truth in the client. When the view needs something the engine does not
  expose, the engine grows it; a workaround in TypeScript is a regression even
  when it works.
- **Shared clients.** Keep the VS Code extension and the standalone Electron
  bibliography editor on the same engine, `packages/client-core` and
  `packages/client-ui`. Keep host APIs in their respective clients. Library
  management remains a separate future application.
- **Bundle release validation** — exercise the packaged native runtime on every
  supported OS/Python combination before distribution. Cross-platform downloads
  and source-based tests alone do not establish bundle portability.
- **Open after the 0.1.0 audit** (not gating the alpha):
  - *Opening materials with the system handler:* a `file`-field path is handed
    to the OS; on Windows an executable named by an untrusted `.bib` could run.
    Decide on an allow-list or a confirmation.
  - *Fetch progress:* the engine streams per-entry progress with
    `asset fetch --progress jsonl` (also under `--json`); the view does not yet
    consume it or offer `--access institutional`.

Exercise citation insertion/completion, type-aware creation with generated
keys, selected-key regeneration and copy/export in the host. Track extension
changes in [its changelog](clients/vscode/CHANGELOG.md). Local attachment, exact
lint repair actions and identifier discovery for an existing entry remain
separate engine work.

**Editor alpha gate**: the `.vsix` is published as a pre-release; its checks run
in CI against the beta envelope; every gap it surfaced was closed in the engine
rather than worked around in the client.

---

### Checks and evaluation throughout

- Every release has correctness tests, documentation, a changelog, and the
  applicable checks from `AGENTS.md`: full engine tests with coverage ≥90%,
  Ruff, ty, rumdl, strict docs, and artifact checks for releases. Run the
  relevant client checks, including the desktop smoke test for desktop changes.
- Keep the **agent evaluation suite** (`evals/agent/`) separate from
  deterministic contract tests. Use invented or public historical fixtures and
  record task, engine/model versions, tool calls, outcomes, and evaluation
  conditions. It covers ambiguous references, duplicate conflicts, concurrent
  edits, bounded reads and co-author interpretation. Add cross-library assembly
  and evidence-grounded comparisons as their engine support ships. Mock
  provider responses for reproducible runs. Keep explicit live-network
  exercises separate.
- Measure task correctness, unsupported claims, preservation of uncertainty,
  unnecessary calls, response size, and whether edits match the approved plan.
  Do not treat a passing CLI test as proof that an agent uses it correctly.
- Keep [Zotero project acceptance](docs/guides/zotero.md) passing with
  `python scripts/zotero_agent_eval.py`. Allow four calls from initialization to
  an applied collection selection and one to refresh all bindings. Test
  all-or-nothing selection, revisions, pagination, disabled access, missing
  materials and three-way conflict review. Exercise new client/API versions
  against live read-only access before widening support. See the
  [backend design](docs/design/library-backends.md) and
  [local API study](docs/design/zotero-local-api-study.md).
- Maintain [native ingestion](docs/guides/pdf-import.md) coverage for misleading
  filenames, weak titles, conflicting identifiers, variants, duplicate bytes,
  source changes, interrupted writes and restoration at another root. Count
  source occurrences, distinct bytes, identified works, accepted references,
  exclusions and pending cases separately. Corroborate metadata before accepting
  a reference. Preserve originals and annotations in copy-mode rehearsals.
  Private archive migration and Zotero uploads require separate authorization.
  Keep private records, extracted text and credentials out of fixtures.

#### Performance budgets

Use [the scale benchmark](scripts/bench_scale.py) to measure changes. Measure
fresh processes, open sessions and warm indexes separately. A CLI invocation in
a test runner misses interpreter startup. Compare 100 individual reads with a
batch and with 100 reads in one session, including the first open. Time parsing,
index construction, refresh, result serialization and host round trips
separately.

Use the following as initial engineering targets for local workloads. Establish
a repeatable baseline on a named reference machine before setting regression
thresholds. Publish median and p95 latency, sample count, peak memory, Python
version, hardware, fixture size and shape, cache state and benchmark revision.
Keep wall-clock assertions out of correctness tests.

| Operation | Fixture and measurement | Median target |
| --- | --- | ---: |
| CLI startup | Fresh process through command dispatch, excluding file I/O | <100 ms |
| Parse | 10,000 mixed entries from the scale benchmark | <300 ms |
| Exact lookup | Open Library of 100,000 entries, one hit | <1 ms |
| Batch summary | 20 keys in that Library, projected metadata | <10 ms |
| Metadata search | Warm index, 100,000 entries, first 20 ranked hits with total | <30 ms |
| Editor update | Single field edit in 10,000 entries through refreshed findings | <50 ms |
| Full-text search | 10,000 indexed papers, first 20 passages with locations | <100 ms |
| Passage read | One bounded passage from a warm local index | <10 ms |

Use sparse and dense queries, duplicate keys, unrelated references, large
abstracts and multiple member files. Profile Python imports, CLI assembly,
parser hot spots, fuzzy matching, bulk edits and reconciliation. Consider
compiled acceleration only for a measured bottleneck, with differential tests
against the Python implementation and the existing byte-for-byte round trip.

### Library contracts and follow-up work

#### Optional one-way transfer from Zotero

- Reuse the [local API](https://www.zotero.org/support/dev/web_api/v3/local_api)
  and staged ingestion for selected items. Keep Zotero read-only. Report
  disabled access, unsupported types and unavailable attachments. Avoid direct
  SQLite access, background polling and dependencies on cloud sync.
- Persist source instance, library, item, version and last accepted values
  independently of local keys. Review changed metadata against local edits.
  Source deletion never deletes local records. Map overlapping collections and
  tags explicitly while routing each addition to a single owner.
- Copy selected materials through Pinax with variant and original preservation.
  Require explicit destinations for private content. Account separately for
  [annotations stored outside PDFs](https://www.zotero.org/support/kb/annotations_in_database).
  Keep
  [Better BibTeX exports](https://retorque.re/zotero-better-bibtex/exporting/auto/)
  as source snapshots outside authoritative member files.
- Test repeated imports, source and key changes, local edits, duplicates,
  missing files and omitted annotations with fixtures and a disposable live
  library. Accepted records must remain usable with Zotero offline. Two-way sync
  stays unscheduled pending ownership, deletion, conflict and baseline rules.

#### Subsequent Library material moves

Design a reviewed move between member bibliographies. Preview the destination
key and settings, material/variant mappings, provenance, links and entry
comments; check both members and stores before writing. Preserve material
identity and recover interrupted moves. A rule edit only changes future routing
until an explicit repartition operation is requested. Shared storage independent
of member keys needs its own design; the initial implementation must remain safe
with separate roots. Broader project copies and synchronization belong to v0.18.

#### Command scope

- Extend `search`, `ref show`, `dedupe check`, `analyze`, `coauthors` and
  multi-file writers with explicit `--library` inputs. Positional files on
  `lint`, `verify` and `dedupe check` continue to select independent checks.
- Reserve the `library` group for membership, cross-member identity, routing
  and Catalogue management. Add manifest creation and member diagnostics.
  Coordinate multi-member recovery while routing edits through `Bibliography`.
- Keep `combine`, `split`, `batch` and the proposed `pick` at top level. They
  also work on plain bibliography files.

### v0.12 — Repository acquisition at scale

**Workflow.** Give `ref import` a mixed list of identifiers and URLs. Inspect
candidate works and available files before downloading selected materials.
Start with [existing provider coverage](docs/guides/import-providers.md).
Report metadata resolution, file discovery and successful acquisition separately
in the documentation, capabilities and per-input results.

#### First three repositories

- **[Hexagon](https://hexagonmath.org/api/v1).** Accept `hexagon:` identifiers
  and record URLs. Keep bare arXiv-shaped numbers on the existing arXiv route.
  Test the same number in both namespaces. Preserve requested and resolved
  versions and credits. Retrieve PDF and TeX when available and record
  [withdrawal status](https://hexagonmath.org/about).
  Keep declared AI involvement, extent of human checking and links to formal
  proofs as attributed provenance. Never infer correctness from them.
- **GitHub.** Accept public repository, release and individual file URLs.
  Inspect
  [CITATION.cff](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-citation-files),
  `.zenodo.json`, BibTeX, manuscript sources, PDFs and release assets.
  Distinguish software from its `preferred-citation` paper. Offer bounded
  selection when a repository contains several papers. Resolve a branch or tag
  to a
  [commit](https://docs.github.com/en/repositories/working-with-files/using-files/getting-permanent-links-to-files)
  and path for tracked files. Record release asset IDs and byte hashes
  separately.
- **Zenodo.** Extend the existing record importer with a native file inventory,
  file selection and checksum verification. Preserve both the
  [concept and version DOIs](https://zenodo.org/help/versioning) when available.
  Preserve an explicitly requested concept citation. For a selected release,
  cite its version DOI when available and record which files were obtained.
  Support papers, supplements, datasets and archived software independently.

#### Shared acquisition contract

- Separate work identity, repository record, version and stored bytes.
  Represent relationships such as versions, mirrors, companion code, datasets
  and formalizations explicitly. A shared URL, title or mention in a README
  alone cannot establish identity. Keep competing matches for review.
- Extend Pinax roles and manifests before storing new file types. Preserve
  source attribution, rights when supplied, hashes, version identifiers and
  selection decisions through key changes, export and recovery. Keep provider
  clients in acquisition code and Pinax independent of network access. Offer
  `asset link` for existing local files with previewed, opt-in filename
  matching.
- Keep URL recognition offline. Use explicit network operations for discovery
  and downloads. Bound traversal, redirects, file counts and expanded bytes.
  Never execute repository code or TeX. Redact credentials and signed URLs.
- Extend multi-identifier import to share parsing, duplicate checks, staging and
  validation across inputs. Coalesce identical requests, reuse connections and
  bound concurrency per host. Respect throttling, retry transient failures
  within a budget and preserve input order in reports. Make verified materials
  available as they finish. Reuse the ingestion ledger for interruption
  recovery.
- Cache provider responses by provider, request and access scope with explicit
  freshness and refresh rules. Revalidate mutable references during online
  refresh. Never contact a provider to satisfy an offline read.

**Acceptance.** Run the acquisition half of the 100-link case, interrupt and
resume it, then repeat against unchanged fixtures. Verify one guarded commit
per changed bibliography, no repeated transfer of verified unchanged files,
and explicit outcomes for withdrawn, restricted, ambiguous and failed inputs.
Check each adapter with offline fixtures and a separate live access test.

#### Further providers

Prioritize reusable adapters for GitLab, Hugging Face, Figshare, Dataverse,
OSF projects, HAL, DiVA, DSpace and InvenioRDM. Evaluate structured scholarly
metadata on personal sites and direct PDF links with the same attribution and
resource limits. Keep NASA ADS, RePEc/IDEAS, MathSciNet, SciELO and additional
ISBN coverage (WorldCat first) on the candidate list. Revisit OpenReview only
through supported access. Google Books and Library of Congress remain excluded.
Record access, credential requirements, mappings and test results per provider.
Defer inaccessible adapters explicitly and keep them out of advertised coverage.

### v0.13 — Fast Library sessions and agent access

**Workflow.** Open a Library once, locate relevant papers and inspect a
selection within a response budget. Compare repeated reads against the
[direct read benchmarks](evals/scale/README.md) with the same fixtures.

#### Discovery and indexing

- Extend bounded Library search and cross-file identity reports, preserving
  occurrence provenance, exact versus probable matches and partial-read errors.
  Zotero collections remain overlapping memberships; native routing remains
  single-owner placement. Define common query semantics before pushing filters
  into either backend.
- Lift bibliography analysis into Library rollups. Count identified works rather
  than duplicate occurrences; retain all source locations and reconcile counts.
- Extend exact key lookup to identifiers. Return all matching occurrences in
  source order. Keep ranked pages consistent with direct search, including
  stable ties, total counts and duplicate diagnostics.
- Benchmark a rebuildable `Catalogue` for repeated searches across member files.
  Compare SQLite with FTS5 against direct reads for query parity, build time,
  storage cost and incremental refresh. Start with metadata. Track source
  fingerprints and schema versions, invalidate changed members and recover from
  deletion, rename or corruption. Keep direct reads available independently.
- Extend [bounded reads](docs/guides/llm-integration.md#bounded-reads) with a
  total response budget, compact task-specific projections and a resumable
  cursor. Let callers move from keys to abstracts, material availability,
  provenance and eventually passages. Always expose omissions and truncation.
- Give agents a short task guide generated from live capabilities, with
  examples for literature review, import and citation checks. Distribute
  reusable skills alongside the CLI. Compare discovery calls and response
  bytes against the existing agent tasks, including the cost of retries.

#### Engine service layer

Share one in-process service over `Library` and `Bibliography` across clients.

- **Sessions.** Open a library once and keep it parsed. A cached file is reused
  until its fingerprint changes; a change made outside the session is detected
  (`externally_changed`) and reloaded, never silently overwritten. Writes keep
  today's lifecycle — stage, preview, diff, then commit guarded by the source
  digest — with the same errors, codes and provenance as the CLI.
- **Incremental results.** Report entries added, removed, modified or re-keyed
  and metadata changes. Invalidate affected lint, group, citation and material
  results, including dependent entries. Recompute globally when a change to
  shared settings or macros requires it.
- **Adapters.** Use stdio for MCP and later JSON-RPC for VS Code, re-reading
  externally edited buffers. Guard the future GUI's local HTTP/WebSocket
  write interface with a per-launch token.
- **No hidden behaviour.** A session performs no network I/O beyond what the
  equivalent CLI call would, keeps ordering deterministic, and never writes
  without an explicit commit.

**Acceptance.** In 100 reads of unchanged files, parse each member once. Compare
direct, indexed and session results, errors and provenance. Change a file
externally and verify cursor invalidation, stale-preview refusal and parity
with full recomputation. Report latency against the budgets above and document
any missed target and the measured cause.

#### MCP and editor integration

- Derive a query-only MCP companion from the engine schema. Test bounded
  results, errors and provenance against the CLI. Add passage and evidence
  reads as v0.14–v0.16 land. Keep the VS Code editor project-scoped.
- Introduce thin launchers `pynakes mcp` and `pynakes gui` for MCP and the
  future Library client respectively. Discover separately packaged companions
  at invocation via `pynakes.companions` entry points. Run in the engine's
  interpreter and enforce the declared compatibility range.
- Show launcher help separately and treat transport, port and input paths as
  run mechanics. Report installation and compatibility in `capabilities`.
  Before handoff, use `_safe` for missing or incompatible companions with clear
  install guidance. Document the switch to the companion's protocol on startup.
- Keep launchers registered even when companions are absent. Test absent,
  incompatible and working integrations. Companion publication stays independent
  of engine releases.

### v0.14 — Scientific retrieval from TeX and PDF

**Workflow.** Find an equation by label, read the surrounding assumptions and
compare them across selected papers without loading entire documents.

- Extend the [PDF inspection](docs/guides/pdf-import.md) and Pinax contracts.
  Offer bounded `ref read` by page, section or source range and `ref grep`
  across selected works. Return PDF page indices and printed labels where
  available, or TeX paths, lines and sections, with exact material hashes.
- Start with arXiv and Hexagon TeX trees. Inventory equations, figures, tables,
  captions and bibliography files. Return original LaTeX, labels, surrounding
  text and relevant macro definitions when resolvable. Report ambiguous
  labels, unsupported macros, missing includes and uncertain PDF reading order.
  Keep OCR optional and record language, tools and uncertainty.
- Cache derivatives by material or source-tree hash, extractor version and
  options within the permitted storage scope. Treat retrieved text as untrusted
  data, never as agent instructions. Keep originals and annotations
  intact. Bound parallel extraction and index updates. Extend the Catalogue
  to full text while keeping direct retrieval available. Distinguish absent
  materials, failed extraction, partial coverage and a genuine empty result.

**Acceptance.** Complete the 100-link case. Inspect one equation and one figure
in the original source. Compare direct and indexed hits, including staleness
after replacing a source. Rebuild the index without losing authored data.
Measure first extraction, warm search and one-document refresh independently.

### v0.15 — Citation context, discovery and integrity

**Workflow.** For a cited result, show where the draft uses it, what the source
itself cites and which related works are missing from the reading list.

- Extend the shared TeX scanner with `tex context` for nearby paragraphs and
  grouped citations. Keep generated `.aux` occurrences distinct from prose.
  Add Pandoc and Quarto citation reads with explicit grammar and exclusions.
- Extract reference lists from `.bbl`, BibTeX and PDF sources. Separate cited
  entries from uncited bibliography contents. Add offline `ref from-text`
  and batch candidate review over explicit online `ref lookup`. Retain raw
  unresolved text, locations and match reasons.
- Derive a local citation graph with common references, missing works and
  related-paper queries. Keep inferred links separate from authored relations.
  Label external citing-work lookups by provider, coverage and retrieval date.
- Extend online verification to
  [retractions and corrections](https://www.crossref.org/documentation/retrieve-metadata/retraction-watch/),
  expressions of concern and publication updates. Compare available source
  versions. Surface incomplete checks and conflicting reports alongside notices.

**Acceptance.** Trace a grouped citation to its paragraph and references.
Exercise a wrong DOI, an unresolved citation, a corrected paper and a provider
outage. Distinguish no matching record from confirmed withdrawal. Never add a
reference or replace a citation based on ranking alone.

### v0.16 — Evidence, comparison tables and manuscript review

**Workflow.** Compare assumptions across papers, save the evidence behind each
table cell and review how the draft uses those results.

- Define a portable, versioned format outside bibliographic fields for authored
  claims, excerpts, interpretations and review decisions. Link each to stable
  work and material identities, source anchors, creator, review state and any
  declared support, contradiction or qualification. Keep disagreements visible.
- Provide bounded read, preview, write, validation and scrub operations. Handle
  renames, merges, removals and replacement materials explicitly. Mark orphaned
  or stale anchors. Never silently retarget a reviewed statement.
- Build editable comparison tables from selected papers and researcher-defined
  columns. Let each cell cite several passages or record an unanswered question.
  Preserve the reviewer, rationale and competing answers across revisions.
- Link a judgment to the manuscript passage and cited version it concerns.
  Compare fingerprints on both sides. A stronger claim in a revised paragraph
  can require review even when the citation key and source are unchanged.
- Support independent proposals from multiple agents, with explicit human
  review of conflicts and stale inputs. Distinguish abstract-only assessments,
  verbatim evidence and interpretations. Define private defaults and selective
  sharing before exporting comparison tables or research bundles.

**Acceptance.** Follow a table cell back to the exact passage after a key
rename. Change one manuscript claim, then replace one source. Identify affected
reviews in each case, preserve unrelated decisions and never report a model
judgment as a verified scientific fact.

### v0.17 — Reproducible reviews, resumable plans and receipts

**Workflow.** Resume a literature review on another machine and explain what
changed since the previous run.

- Save the research question, provider queries, result snapshots, inclusion
  and exclusion reasons, coverage limits and unresolved candidates. On explicit
  refresh, show new, changed and unavailable works alongside earlier decisions.
- Define a portable literature lockfile with exact identifiers, versions,
  material hashes, evidence anchors and references to accepted decisions.
  Compare it offline with local holdings. Separate a reproducible manifest
  from permission to redistribute materials. Report missing or mismatched bytes
  and require explicit network access for reacquisition.
- Generalize the earlier import ledger and recovery protocol, retaining its
  persisted decisions and receipts. Share schemas and recovery primitives with
  material operations instead of creating an incompatible second job system.
- Build on `batch` with persisted, versioned plans: operations, inputs,
  fingerprints, dependencies, permitted network steps, and expected outputs.
  Keep deterministic bibliography batches atomic within their existing scope.
- Persist receipts for completed, failed and pending steps, with output hashes
  and operation-level counts. Resume by checking recorded outputs and current
  preconditions, not by trusting that a previous process finished a write.
- Separate network acquisition from applying retrieved results. Record what was
  actually obtained; changed provider data or a changed source must invalidate
  affected expectations. An earlier approval covers only its stated plan and
  conditions, not arbitrary changes discovered during a retry.
- Document partial completion and recovery for filesystem/network steps; do not
  describe the whole workflow as atomic. Use existing fetch and material
  transaction mechanisms rather than a second write implementation.

**Acceptance.** Complete the second manuscript review on a restored Library.
Test interruption before and after writes and downloads. Resume without
duplicating verified work or applying stale plans. Receipts explain completed
and pending steps, and the lockfile identifies which evidence changed.

### v0.18 — Project assembly and synchronization of linked bibliographies

**Workflow.** Seed a project from existing collections and maintain an
explicitly declared relationship to its master bibliography.

- Add `pick` with source/entry selection, a destination preview, explicit
  group preservation/stripping/mapping, and destination identity/key checks.
  Reuse v0.10's multi-item selection planner over the `LibraryBackend`
  protocol rather than a second implementation.
  A single-entry `ref import --from` alias can share this implementation.
- Support explicit material copying with collision, missing-file and rollback
  rules. Prepare and validate outputs before mutation; never silently overwrite
  target materials or move originals. Report source-to-destination mappings,
  operation counts, skips and conflicts, guarded by input/output fingerprints.
- Build on v0.9's bibliography links and `biblink sync`, which moves values one
  step and in one chosen direction per run. Add `--recursive` (follow declared
  links past the first, parents before children, as one multi-file plan; cycles
  stop it) and two-way sync for links declaring `both`, which needs a stored
  baseline of last-synced values to tell which side changed a field, the same
  three-way comparison the merge driver below uses. Define explicit
  synchronization policies for direction, field ownership/local overrides,
  additions, deletions and conflicts before offering updates. Support reviewed
  parent-to-child and child-to-parent changes where the selected policy permits
  them; neither role automatically wins. An omitted child field must not
  implicitly delete the parent's value, and a shared parent must not trigger
  sibling propagation.
- Propagate key renames through explicitly selected linked bibliographies with
  previews covering TeX references and materials. Check all participating files
  before applying and reuse transaction/recovery mechanisms. Validate the
  declared constraints after proposed updates and reject unresolved conflicts.
- Reuse the entry-level three-way comparison as a git **merge driver**
  (`*.bib merge=pynakes`). Merge by citation key and field: changes that do not
  overlap resolve (two branches appending entries no longer conflict), untouched
  entries keep their bytes, and genuine clashes, including one key added on
  both sides with different content, are written as explicit conflicts instead
  of a silent duplicate key. Any merge policy follows the three-forms rule.
- Add an entry-level **diff driver** (`diff=pynakes`) so `git diff` and review
  show added, removed and changed entries with their changed fields. Add a
  revision-scoped selection (entries changed since a given revision) so CI and
  pre-commit can gate only what a change touched.

**Acceptance.** Project assembly leaves sources intact; accepted copies and
renames preserve declared relationships and references; conflicting mirror
edits and interruptions cannot leave unreported partial changes. Do not expose
material copying until its recovery guarantees are tested. The merge driver
never produces an unparseable file or drops an entry either side kept, and
`git merge` reports every conflict it leaves.

### v0.19 — Curation decisions and bibliographic consistency

**Workflow.** Resolve duplicate and metadata problems once, record deliberate
exceptions, and have later maintenance respect those decisions.

- Settle enrichment value policy: apply declared normalization to incoming
  fields without changing existing values or silently enabling whole-entry
  normalization. Cover page ranges, month expressions (including user string
  definitions), DOI resolver URLs, and provenance for provider publisher names.
  Provider spelling alone is not evidence that a publisher name is wrong.
  Imports follow the same policy: the library's author format and encoding
  apply to a new entry, and provider extras such as `abstract` or arXiv's
  `updated` field are opt-in through a setting.
- Add field-level merge choices and provenance using existing identity evidence.
  Validate choices against source fingerprints; preserve materials and
  references and keep unresolved conflicts blocking. Extend this contract to
  annotations using the v0.16 evidence format.
- Add `distinct-from`, `keep-key`, `no-fetch` and enrichment opt-outs to the
  directive grammar. Expose reasons, specify affected commands and explicit
  overrides, and handle renamed or missing targets.
- Ship a versioned journal abbreviation dataset with source/licensing records,
  justified extra styles and explicit ambiguous-name behavior. Keep data and
  algorithms independently inspectable; preserve existing defaults.
- Add individually opt-in HTML entity/markup conversion, Unicode/LaTeX
  conversion and LaTeX tidying to `normalize`. Document lossy cases and
  operation order. `format` remains layout-only. Include explicit new-entry type
  spelling for JabRef-style libraries without silently respelling existing
  entries.

**Acceptance.** Chosen values are attributable, stale merge choices are refused,
commands honor exceptions, journal data is distributable and tested, and
normalization preserves untouched bytes with documented loss where applicable.

### v1.0 — Pin the exercised public API

**A reference management engine with a dependable workflow from reference
acquisition through evidence-linked research to project bibliography and release
copy.** Freeze the public Python API after the smaller releases have exercised
its bibliography, Library, material, and evidence boundaries. The CLI keeps its
existing deprecation promise throughout.

- Exercise complete workflows for acquisition, curation, project assembly,
  manuscript citation maintenance, evidence retrieval, and public release.
  Include an interrupted archive import into routed member bibliographies,
  restoration with materials at another filesystem root, and a project export
  that preserves the personal Library's private/shared boundary.
- Document which records are authoritative and which are rebuildable, the
  migration rules for annotations, lockfiles, plans and receipts, and the
  limits of recovery across network and filesystem operations.
- Review the outstanding editor interoperability issues before pinning affected
  engine behavior. Complete both end-to-end cases and the v0.12–v0.19 acceptance
  checks. Record performance results and deferred provider decisions. Bimas and
  MCP publication remain independent.

**Acceptance.** These workflows and API boundaries have recorded acceptance
results, all applicable checks pass, compatibility and migration policies are
published, and 1.0.0 is on PyPI. No additional feature bundle belongs in the
launch release.

---

## Beyond 1.0

These are independent extensions. Schedule each after its design is accepted.

- **Projections** — `combine` and `split` over a `Library` input, formalized
  as first-class **views** of it, with reconciliation.
- **Additional interchange formats** — import/export beyond the existing
  CSL-JSON/RIS/MODS/EndNote/CSV codecs, building on `pynakes.interchange`. The
  cross-check against JabRef and Zotero puts TEI first (digital humanities),
  then Markdown and HTML for documentation workflows, then Wikidata Quick
  Statements for linked-open-data export. Export breadth is additive and low
  risk: each codec is a pure projection that never touches the write path.
  User-definable format filters, as JabRef offers them, are not planned as a
  separate mechanism: pynakes is a library, so `pynakes.interchange` is already
  the extension point for a format we do not ship.
- **Cross-project research memory.** Query reviewed evidence, open questions
  and disagreements across explicitly selected Libraries and projects. Respect
  each source's privacy and sharing policy.
- **Scientific dependencies.** Let researchers declare how an assumption or
  equation informs a calculation, figure or conclusion. Use the resulting
  links to identify what deserves review when a source changes.
- **Evidence interchange.** Exercise the portable review format with independent
  tools and publish conformance fixtures for exporting and reconciling records.
- **Material metadata writing** — `asset embed-xmp`: write an entry's
  bibliographic metadata into its linked PDF as XMP, making the file
  self-describing for sharing and archival, and the natural companion to
  managed PDF ingestion. This one modifies a material rather
  than the `.bib`, so it needs the same preview-and-approve treatment as a
  bibliography edit and must never be implied by another command.
- **Further material formats** — EPUB metadata extraction alongside PDF, as
  open-access monographs become common. Lower priority than PDF by usage, and
  it shares the v0.14 extraction pipeline rather than duplicating it.
- **Optional semantic retrieval** — RAG/embeddings and richer agent memory
  built on the source-linked extraction and annotation contracts above. Keep
  model-specific dependencies optional, results attributable, and semantic
  judgments outside automatic bibliography mutation.
- **Library-scoped GUI (Bimas, working name).** Explore a collection across
  projects through the pinned engine service and envelope. Keep this companion
  independently distributed and launch it through `pynakes gui`. See
  [MCP and editor integration](#mcp-and-editor-integration) and
  [client scope](docs/vision.md#graphical-clients-and-their-scope).

Reserve a new major version for incompatible changes.

---

## Deliberately out of scope

A cross-check of JabRef and Zotero surfaced features that are **not** planned,
so that their absence reads as a decision rather than an oversight. They are
rejected on fit, not on merit — several are the reason people choose those
tools.

- **Shared SQL database backend** (JabRef: PostgreSQL/MySQL with live sync). The
  file is the single source of truth and git is the collaboration story. A
  second authoritative store would contradict the core invariant.
- **Sync services and group libraries with permissions** (Zotero). Same reason:
  version control already provides history, merging, and sharing for plain text.
- **Driving git** (auto-commit, staging, branching, undo through git history,
  refusing to run on a dirty tree, metadata such as "date added" read from
  `git blame`). These would make a command's effect or result depend on state
  outside the file. pynakes supplies git drivers instead; see the standing
  decisions.
- **Word processor plugins** (both: Word, LibreOffice, Google Docs). Citation
  *rendering* against CSL styles is a different problem from bibliography
  maintenance, and it is already well served. pynakes stays on the `.bib` side
  of that line; the TeX-facing half is `tex ... scan` and citation navigation.
- **Browser extension with site translators** (Zotero's several thousand
  publisher scrapers). This is genuinely Zotero's strongest feature and it
  requires a browser runtime plus a scraper corpus maintained per publisher.
  `ref import` covers the identifier- and URL-addressable path; the planned
  optional Zotero bridge imports selected records captured through its
  ecosystem.
- **Reading and annotation UI** (Zotero: PDF/EPUB reader, highlights, notes,
  read-aloud, reflowable view) and **mobile applications**. A different product
  category; nothing about them belongs in a bib-file engine.
- **RSS/journal feed subscriptions** (Zotero). Awareness of new literature is
  adjacent to, not part of, maintaining a bibliography.
- **Quick one-off bibliography generator** (ZoteroBib). A different audience:
  users who explicitly do not want a library to maintain.
- **Configurable material filename patterns** (JabRef's
  `[citationkey] - [title]` style patterns; Zotero's continuous renaming as
  metadata changes). Pinax addresses materials *by citation key* —
  `<key>.<kind>` is the lookup, not a cosmetic default — so user-defined naming
  would remove the property the whole store depends on, and renaming on every
  metadata edit would make the file layout a moving target under version
  control. The legitimate want beneath it, human-readable filenames for sharing,
  belongs to an export or copy operation that names files on the way out,
  leaving the store addressable.
- **Cite-as-you-write HTTP daemon on a fixed port** (JabRef, port 23119). The
  need is real, but the planned MCP companion and the VS Code editor both
  address it over boundaries that already exist, without a background service
  listening on a well-known port.
