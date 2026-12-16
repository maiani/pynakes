# Working on pynakes

Guidance for coding agents (and humans) **developing** this repository.

> Looking for how to *use* the `pynakes` CLI from an LLM or automation
> workflow? That's a different audience — see
> [docs/guides/llm-integration.md](docs/guides/llm-integration.md).

## What this project is

`pynakes` is a reference management engine for BibTeX and BibLaTeX
bibliographies and their research materials, exposed through a Python library
and CLI. It acquires, curates, compares and validates references, tracks their
use in manuscripts, and optionally manages PDFs and source materials through
**Pinax**, addressed by citation key. Its custom parser preserves source
fidelity; JabRef and BibTeX/BibLaTeX interoperability keep existing libraries
usable across tools. The ambition is reference management across a research
library's lifetime; planned Library, Catalogue and client integrations must
build on this same engine. See
[docs/guides/architecture.md](docs/guides/architecture.md) for the design,
[docs/vision.md](docs/vision.md) for the design philosophy,
[DEVPLAN.md](DEVPLAN.md) for the phased plan, and
[docs/guides/pinax.md](docs/guides/pinax.md) for the Pinax model and behavior.

## Layout

```text
src/pynakes/
  model.py            BibEntry, BibFile, EntryStore (duplicate-key tolerant)
  bibtex_parser.py    parse_bib() — custom parser, preserves raw_content
  bibtex_writer.py    write_bib() — raw_content for unmodified, reconstruct for modified
  io.py               load_bib / save_bib / save_text / save_plain_text (atomic writes)
  editing.py          surgical raw-text field/key edits + entry-level helpers
  engine/             Bibliography lifecycle and focused operation mixins/helpers
    __init__.py       public Bibliography facade: open, stage, preview/diff, commit
    _entry_style.py   destination bibliography style for inserted entries
  canonical.py        explicit, whole-file canonical layout formatting
  _canonical_*.py     its field-order table and opt-in value wrapping
  groups.py group_tree.py keys.py fields.py files.py
  lint/               public lint API; finding types, profile and structural checks
    __init__.py       lazy exports keep shared definitions independent of checks
    _checks.py        lint orchestration and entry checks
  _entry_comments.py  comments attached above an entry, which move with it
  authors.py journals.py normalize.py
  importer.py         resolve + import references by DOI / arXiv id or supported URL
  lookup.py           resolve a written-out reference to records that exist
  bounded.py          bounded-read contract: projection, char limits, snapshot cursors
  entry_reader.py    per-entry records: summary, fields, research context
  saved_queries.py    named --where expressions stored as query-<name> metadata
  biblinks.py         bibliography links: declarations, checks, two-file edits
  analysis/           public analysis API (`analyze` and `coauthors`)
    _coauthors.py     co-author network, ego views, name-variant candidates
    _people.py _variants.py _render.py  shared names, variants and rendering
  integrity.py        verify / enrich / published (opt-in --online lookups)
  _integrity_*.py     integrity report types and the published-check half
  entry_types.py      container/eprint field naming per entry type + dialect
  metadata/           jabref-meta + pynakes-meta parsing, schemas, safe updates
  filestore/          Pinax paths, manifests, validation, and material transactions
    _manifest.py _atomic.py  provenance manifest and atomic filesystem helpers
  library/            native Library, membership, routing and staged additions
    backends/base.py  source-neutral records, protocol, paging and query filtering
    backends/bibtex.py  read adapter over the native Library
    backends/zotero.py  bounded read-only local Zotero adapter
    backends/_zotero_projection.py  citation projection and omission reports
  library_backend.py zotero.py  compatibility exports for existing public imports
  project_selection.py  guarded exchange into independent project bibliographies
  fetch/              download orchestration, discovery, attempts and safe extraction
    progress.py       fetch progress events; fetch_progress.py preserves old imports
  _material_urls.py   offline URL classification/redaction shared with Pinax
  _version.py         lazy distribution version without importing the public facade
  providers/          explicit network-backed material and metadata providers
  interchange/       CSL-JSON, RIS, MODS, EndNote, and CSV codecs
  cli/                CLI entry point and infrastructure
    _app.py           Typer application assembly; public entry point remains cli:app
    commands/         command callbacks grouped by concern
    _common.py        shared envelopes, preconditions and modification finishing
    _errors.py        error-code catalogue (status + exit code per code)
    _surface.py _discovery.py _files.py  arguments and bibliography discovery
    _schema.py _reference.py  command introspection and generated reference
    _choices.py _checks.py _completion.py _deprecations.py
  usage.py            cited-entry detection/tagging and TeX citation-key rewrites
  scrub.py            private-content removal for a public release copy
  capabilities.py     machine-readable capability description
  batch.py setops.py diff.py capabilities.py
tests/                pytest suite, conformance fixtures, and CLI workflow tests
evals/agent/          agent evaluation tasks and fixtures (run by scripts/agent_eval.py)
clients/vscode/       VS Code extension host (TypeScript)
clients/desktop/      Electron host (own npm toolchain)
packages/client-core/ Shared application logic and Node engine transport
packages/client-ui/   Shared browser interface and HTML shell
```

`clients/desktop/` is the initial standalone local bibliography editor, not yet
the planned Library/Catalogue manager. Both clients consume
`packages/client-core` and `packages/client-ui`; keep Electron APIs in
`clients/desktop/src` and VS Code APIs in `clients/vscode/src/vscode`. Run
`npm test --prefix clients/desktop` and `npm run smoke --prefix clients/desktop`
for desktop changes. Both clients are excluded from Python artifacts. See
[clients/desktop/README.md](clients/desktop/README.md).

`clients/vscode/` is a separate client, not part of the Python distribution: it
has its own `npm` toolchain, is excluded from the sdist and wheel, and is not
touched by `pytest` or `ruff check src tests`. It must stay a thin consumer of
the engine's JSON envelope — no BibTeX parser or metadata schema of its own. See
[clients/vscode/README.md](clients/vscode/README.md).

When work on `clients/vscode/` reveals a gap in the engine — a command that does
not exist, a value missing from an envelope, two failures the client cannot tell
apart — close the gap in `pynakes` itself: implement it, or document the
intended behavior. Do not work around it on the TypeScript side. A workaround in
the client puts bibliography logic exactly where it must never live, and it
hides a gap that every other consumer of the JSON envelope shares.

`clients/vscode/` is the **project-scoped** client: a bibliography belonging to
a document or repository being edited. VS Code hands a custom editor a single
owned `TextDocument`, so this is imposed by the host, not chosen. Library-scoped
work — exploring a collection that belongs to no project and outlives any
workspace — is the future Bimas application's job, not something to grow the
extension into. The axis is project versus library, not one file versus many: a
master library is often a single `.bib`, and `tex ... scan` spans one `.bib`
with many `.tex` files. The extension may *read* library-scoped things; it never
owns or curates them. Avoid "corpus" when naming this axis — the word already
has several meanings here, and the `corpus` command group was retired for that
reason. The CLI, extension and initial desktop host are developed together in
this monorepo; shared client logic lives in `packages/`. See
[docs/vision.md](docs/vision.md#graphical-clients-and-their-scope).

The `engine`, `analysis`, `lint`, `filestore`, `fetch` and `library` packages
retain their existing public import paths. Keep private helpers with their
owning package. Library adapters depend on `library.backends.base`; the native
adapter alone imports the concrete `Library`. Project selection stays outside
the backends because it coordinates a source read with a bibliography
transaction. Keep `lint/__init__.py` lightweight: metadata and key operations
use its private finding/directive definitions before the full lint engine can be
imported. `cli/__init__.py` also stays lightweight so capability/error-schema
consumers do not assemble the command tree. Domain packages must not depend on
the CLI; Pinax storage must not depend on downloads or provider clients. Shared
offline material URL semantics live below both.
`tests/test_import_boundaries.py` guards these boundaries and declared eager
imports against cycles.

## Setup & checks

```bash
pip install -e ".[dev,docs]" # complete development and documentation toolchain
pre-commit install           # enable Ruff, ty and rumdl hooks
pytest --cov --cov-fail-under=90
ruff check src tests         # lint
ruff format --check src tests
ty check                     # type-check
rumdl fmt --preflight .      # format Markdown
rumdl fmt --check .          # verify formatting without writing
rumdl check .                # lint Markdown
python scripts/command_reference.py  # regenerate the CLI reference page
zensical build --strict
zensical serve               # live-preview the docs at localhost:8000
python -m build              # release artifact check
python -m twine check dist/*
```

The site is built with Zensical from `zensical.toml`. The API reference is
generated from docstrings by `mkdocstrings`
([docs/api/reference.md](docs/api/reference.md)); keep public-module docstrings
accurate rather than hand-maintaining a symbol list. The command reference is
generated from the live CLI by `scripts/command_reference.py`; rerun it after a
CLI change (a test fails while the committed page is stale).

For Markdown changes, run both rumdl checks from the repository root. For code
changes, run the test suite, both Ruff checks, and ty before considering the
change done. Changes under `clients/vscode/` run their own checks instead
(`npm run compile && npm test` in that directory, or `pixi run test-extension`
from the root). `pixi.toml` provides Node plus a pinned Python 3.12 for building
the extension — `pixi run build-extension` — and does not replace the pip
workflow above for engine work. Run the strict docs build when documentation or
public APIs change; run the artifact checks for packaging or release work. CI
runs Python 3.12–3.15 on Linux, Windows, and macOS, a lowest-dependency job, the
90% coverage gate, Ruff, ty, rumdl, strict docs, and wheel/sdist checks. The
release workflow reruns the suite against the built wheel before publishing.

## Invariants to preserve

These are the load-bearing guarantees; breaking them is a regression even if
tests pass:

1. **Round-trip fidelity.** An unmodified entry must write back byte-for-byte.
   The writer uses `raw_content` for untouched entries; do not normalize
   whitespace, reorder fields, or re-quote values on write.
2. **Edits go through `editing.py`.** All field/key mutations use the surgical
   helpers so only the changed line appears in a diff. Do not hand-edit
   `raw_content` or rebuild entries from scratch in operation modules.
3. **Operations mutate in place and return a count/report** (not a new
   `BibFile`). Keep `fields`/`raw_content` in sync via the `editing.py`
   helpers, which handle the "no raw_content → mark modified" fallback.
4. **The JSON envelope + exit-code contract is stable.** Modifying commands emit
   `status, action, file, dry_run, modified, modified_entries, warnings` (+
   command-specific keys, + `diff` when `--diff`). Errors → exit 1
   (`{"status":"error",...}`); conflicts → exit 2 with `options`. New commands
   go through the shared `_finish_mod` / `_safe` helpers in `cli/_common.py`.
   The contract is documented in
   [docs/guides/llm-integration.md](docs/guides/llm-integration.md) and guarded
   by tests in `tests/test_cli.py`.
5. **Duplicate citation keys are tolerated, not an error** — the parser keeps
   them; `EntryStore` exposes them via `get_all()` / `duplicate_keys()`.

## Conventions

- Python ≥ 3.12, type hints throughout. Ruff line length 100 (E501 ignored).
- CLI: top-level transforms/checks plus Typer resource families (`ref`,
  `groups`, `keys`, `fields`, `dedupe`, `metadata`, `tex`, `asset`, `query`).
  Command callbacks live in `cli/commands/`; operation modules stay
  independently unit-testable. Keep `capabilities` synchronized with the live
  command surface.
- Every behaviour-shaping option has three forms: a CLI flag / Python API
  parameter, a `pynakes-meta` setting, and that setting editable through
  `metadata set` (schema, validation, `capabilities`). The flag overrides the
  setting in both directions (`--x/--no-x`, or an explicit value). Add all
  three in the same change; a value one form cannot express is a bug.
  Exceptions — run mechanics, network enablement, search terms — are listed in
  [docs/vision.md](docs/vision.md#reviewable-automation).
- Try to limit file length preferably to ~500 lines, with a maximum limit of
  800.
- Add tests and a `CHANGELOG.md` entry with each behavioral change. Changes to
  the extension go in `clients/vscode/CHANGELOG.md` instead: it is versioned on
  its own.
- Use generic invented references or old, famous historical works in code,
  tests, comments, docstrings, and `CHANGELOG.md`. Never commit examples derived
  from private data, recent bug reports, or user-provided `.bib` entries;
  reproduce with the real entry locally, then commit only a generic equivalent.

## Don't

- Don't replace or bypass the custom parser; it is deliberate and preserves
  round-trip fidelity.
- Don't introduce time, randomness, or unstable ordering in core logic.
  Network access must remain explicit: a command whose purpose is a network
  request (`ref import`, `ref lookup`, `asset fetch`, `ref ... --fetch`) goes
  online by being run; a command with an offline mode (`verify`, `enrich`,
  `ref compare`) leaves it only with `--online`. Everything else stays offline
  and performs no hidden network I/O.
- Don't let a command emit a traceback — route failures through `_safe`.
- Don't claim a feature is implemented when it is a stub. Keep `capabilities`,
  README, and docs honest; keep DEVPLAN forward-looking and put completed work
  in `CHANGELOG.md`.
- Don't work around a missing engine capability inside `clients/vscode/`. If the
  extension needs something pynakes does not expose, add it to pynakes — see
  the `clients/vscode/` note under [Layout](#layout).
