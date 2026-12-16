# LLM & automation integration

Pynakes exposes bibliography inspection and editing commands that scripts and
LLM-assisted tools can call without rewriting BibTeX directly. It provides
validation, previews, structured results, and conflict reporting; callers
remain responsible for deciding which changes to request and accept.

This guide defines how an LLM or automation workflow should drive that engine:
command discovery, the preview-and-commit workflow, exit codes, and the
structured JSON contract. This page is the authority for that contract; the
[usage guide](usage.md) explains what each command does, and the
[command reference](command-reference.md) lists its options.

> Working *on* the pynakes codebase instead of using it? See `AGENTS.md` at the
> repository root.

## Automation behavior

- **Explicit network access.** A command whose purpose is a network request
  goes online by being run: `ref import`, `ref lookup`, `asset fetch`, and
  `--fetch` on `ref add` / `ref import`. A command with an offline mode leaves
  it only with `--online`: `verify`, `enrich`, `ref compare`. Nothing else
  makes a remote request; the `zotero` family uses explicit loopback IPC.
  `capabilities` lists these modes under `network_access`.
- **Reviewable edits.** Modifying commands support `--dry-run` and `--diff`,
  including `asset repair`, whose diff is of the Pinax manifest it reconciles.
- **Structured output.** Use `--json`; do not parse human-readable output.
  Envelopes are compact, one line; `--pretty` indents them for a person.
- **Explicit conflicts.** A blocked operation exits `2` and returns resolution
  options instead of choosing one.
- **Validated replacement.** Commits prepare a temporary file, re-parse it, and
  replace the destination. Surgical edits leave untouched entries byte-for-byte
  identical. `--backup` retains a `<file>.bak` copy where supported, or
  `<file>.bak.1`, `.bak.2`, ... once one exists, so an earlier backup is never
  overwritten. These mechanisms reduce common failure risks but are not formal
  durability guarantees.

## Discover the command surface

Start every integration with:

```bash
pynakes capabilities --json
```

Treat this output, rather than a copied command list, as the source of truth.
It opens with `start_here`, four rules for approaching a library, and is a
compact index (about 6 KB): exit codes and conventions, a one-line
summary of every command under `command_index`, and the names and sizes of the
detailed sections under `sections`. Ask for details only when you need them:

```bash
pynakes capabilities --json --command "ref show"          # one command's options
pynakes capabilities --json --section predicate_grammar   # one section
```

`--command` and `--section` repeat; `--all` returns the whole description
(about 150 KB), which is rarely worth reading. The sections include:

- `command_groups` and `command_schemas` (per command, through `--command`):
  the live commands, arguments, options, types, defaults, help text and
  per-command `stability` markers.
- `error_codes`: the error and conflict codes on which a caller can branch.
- `predicate_grammar`: the one selector grammar every entry-addressable
  command accepts, including boolean composition and its operator table. Its
  `used_by` list is read from the live commands (`normalize`, `enrich`,
  `fields`, `format`, `search`, and the rest), plus `split --route`.
  Its `key_selector` entry documents `--key`, the no-grammar shorthand for
  selecting by citation key that every `--where` command also accepts.
- `search_query_grammar`: term, phrase, field, fuzzy, ranking, and
  match-explanation behavior.
- `citation_grammar`: what `tex scan` counts as a citation — the `\cite`
  family's macro-name and optional-argument patterns and the key separator,
  as regular-expression fragments valid in Python and ECMAScript, so a client
  recognizes exactly the citations the engine does.
- `batch_operations`: the operation vocabulary accepted by `batch`.

Then read the bibliography's own conventions before changing anything:

```bash
pynakes metadata list refs.bib --json
```

Its `pynakes-meta` settings (key pattern, journal style, sort order, layout)
drive `normalize`, `format`, `lint` and key generation, so they are where a
library's rules live. The help of each `normalize` and `format` option names
the setting that also sets it.

Use the schema to construct calls and `pynakes <command> --help` for a focused
human-readable view. The [usage guide](usage.md) explains the individual
commands and their semantics.

## Preview and apply workflow

1. Inspect the bibliography and run the relevant checks.

    ```bash
    pynakes inspect refs.bib --json
    pynakes lint refs.bib --json
    ```

2. Preview a change and inspect `status`, `plan`, and optionally `diff`.

    ```bash
    pynakes normalize refs.bib --dry-run --diff --json
    ```

3. Apply the same command without `--dry-run` only after accepting the plan.

    ```bash
    pynakes normalize refs.bib --json
    ```

    When time passes between the preview and the write — a person reviewing the
    diff, an agent waiting on approval — pass the preview's `source_sha256` back
    as `--expect-sha256`. If the file changed in between, the command writes
    nothing and exits `2` with an `ExternalModification` conflict instead of
    applying the approved change on top of an edit nobody reviewed:

    ```bash
    pynakes batch refs.bib --dry-run --diff --json --ops-file ops.json
    # ... review; then, with the source_sha256 from that preview:
    pynakes batch refs.bib --json --ops-file ops.json \
      --expect-sha256 9a6660d44e528fcd22a29a915bddea03a86d6587f6c708a39b19a5f734afb786
    ```

    `biblink add` and `biblink remove` write two bibliographies: their envelope
    reports the second file under `other`, with its own `source_sha256`, which
    `--expect-other-sha256` takes back.

    `capabilities.write_precondition.commands` lists the commands that accept
    it. Every modifying command accepts it; use the generated inventory rather
    than maintaining a partial command list.

4. Run the checks affected by the edit. A complete local validation pass is:

    ```bash
    pynakes lint refs.bib --json
    pynakes dedupe check refs.bib --json
    pynakes tex scan refs.bib paper.tex --json
    pynakes asset check refs.bib --json
    pynakes verify refs.bib --json
    ```

Only add `verify --online` when provider lookups are intentionally allowed.
For several related edits, use `batch`: it stages all operations in
memory and commits them atomically, or writes nothing if one fails. This is the
right shape for anything proposed as a set — add these two, drop that one,
retag the rest — because it is previewed as one diff and approved as one
decision rather than as a sequence of writes that can half-apply:

```bash
pynakes batch refs.bib --dry-run --diff --json --ops '[
  {"op": "ref.add", "key": "Newton1687", "entry_type": "book",
   "fields": {"title": "Principia", "author": "Newton, Isaac", "year": "1687"}},
  {"op": "ref.remove", "key": "Fabricated2021"},
  {"op": "fields.set", "field": "keywords", "value": "to-read",
   "where": "year >= 2024"}
]'
```

Discover the operation vocabulary through `capabilities`; it covers the
`fields`, `groups`, `keys`, `metadata`, `ref`, and `dedupe` families. Two
boundaries are deliberate:

- `ref.import` is **not** a batch operation. It reaches the network, so what it
  returns depends on when it was asked, and a batch that cannot be replayed to
  the same result is not something a single approval can stand for. Import
  first, then batch what follows.
- `ref.remove` in a batch leaves any Pinax materials on disk. Deleting them is a
  filesystem act and a batch stages only in memory, so it cannot join the same
  atomic commit. The `ref remove` command deletes them by default.

An operation that refuses — `ref.add` on a taken key, `dedupe.merge` on an
irreconcilable cluster — aborts the whole batch with nothing written, which is
the all-or-nothing guarantee rather than an exception to it.

### Batch or the Python API

Use `batch` for declarative edits: a list of operations that can be written
down before running them, such as filing a hundred entries under their groups.
It needs no Python environment, its operation format is a documented contract,
and the operations file replays to the same result, which is why network steps
stay out of it. A `groups.assign` with a misspelled group fails unless it says
`"create": true`.

Use the [Python API](../api/index.md) when the edits need logic: groups
computed from titles, choices that depend on other fields, checks across
entries before anything is written. Stage every change on one `Bibliography`,
read `change_summary()` or `diff()`, and write once with `commit()`. Its
`Bibliography` methods refuse what the CLI refuses (an unknown key, group or
parent), but `capabilities` marks the API `experimental` (`--section
python_api`), so prefer `batch` when either would do.

## Zotero-backed Library

The explicit `zotero` family reads a running local Zotero 10 personal Library.
Start with `init PROJECT.bib`, discover `zotero collections`, preview
`zotero select PROJECT.bib --collection KEY --dry-run --diff --json`, then apply
with that preview's `--expect-revision` and `--expect-sha256`. Repeatable
`--item KEY` can be used with or without a collection. Direct members only are
selected; omitted child collections are reported. Source writes and cloud
fallback are unsupported.

`scan` reads one bounded source page; `search [TEXT] --where EXPR --max-items N`
pages internally within a raw-item budget. TEXT explicitly uses native Zotero
quick search; EXPR always filters citation projections locally. Search
`complete` means exhausted; follow `next_cursor` with the same arguments when
false, even if no matches were returned. `scan` completeness instead describes
page coverage; its cursor still determines exhaustion.

`select` and `refresh PROJECT.bib` use the standard modification envelope.
`selections` lists each source item and independent project key. `refresh`
covers all current-source bindings and reports foreign bindings without changing
them. Any unresolved finding refuses the whole batch. Exit 2 includes per-item
`findings`, field `conflicts`, source revision digest and target SHA-256. Review
accepted/current source and project values, then repeat with
`--resolve ITEM:FIELD=source|project` and both preconditions. `@type` means
entry type; null means absence. For one explicit item, unscoped
`FIELD=source|project` and top-level `conflicts`/`changes` remain available.
Unknown/nonconflicting choices are rejected. Decisions accept a current
difference, not a permanent overwrite preference. See the
[Zotero guide](zotero.md) for scope and privacy limits.

## Choosing the right operation

- Use `ref show <key>` to read one uniquely keyed reference, and
  `ref show --key k1,k2,… [--abstract]` to triage a candidate set in one call
  instead of one invocation per key. Use the
  [bounded-read options](#bounded-reads) to compare the set within a budget.
- Use `ref edit <key>` for a multi-field patch to one reference.
- Use `ref directive ignore <finding> --key <key> --reason "..."` to accept a
    lint finding a human has judged unfixable for one entry (a venue with no
    DOIs), rather than inventing a value to silence it. Record the reason;
    `lint` reports the waiver as `unused_entry_directive` once it no longer
    applies.
- Use `ref comment "<text>" --key <key>` for a remark meant for the people
  keeping the bibliography (how a value was checked, why an entry is there),
  not a `note` field, which bibliography styles print. `scrub` removes it.
- Use `ref compare <key> --online` to check one reference's DOI (or, absent a
  DOI, its arXiv id) against provider metadata, or `ref compare <key> --with
  <other-key>` to compare it against another entry already in the bibliography
  (e.g. a candidate duplicate) with no network access. Either way it's
  read-only and reports only the fields where a non-empty value on the other
  side differs from the local one — review the `fields` list, then apply the
  ones you want with `ref edit <key> --field name=value` (repeatable). Use
  `enrich --online` and `verify --online` instead for whole-bibliography,
  always-fill or always-report operations; `ref compare` is for one entry at a
  time with a human choosing per field.
- Use `fields` with `--where` for bulk field operations over a selection. The
  same selector works on `search`, `format`, `combine` and `split`, so
  scope a set once — `'year >= 2025 and doi missing'` — and reuse the
  expression rather than filtering with `grep`.
- Use `ref add` for a fully local, manually supplied reference, or `ref.add`
  inside a `batch` when it is one of several related changes.
- Use `ref import` for network-backed DOI, repository, preprint, and
  working-paper metadata resolution; give it several identifiers, or pipe them
  with `-`, when a whole list has to resolve. Write `IDENTIFIER=KEY` to choose
  an entry's citation key, so a batch needs no renaming afterwards.
- Use `ref lookup "<reference text>"` when a reference arrives written
  out rather than as an identifier, and you need to know whether it describes
  anything real before importing it. Read-only. It reports candidates with the
  index's own relevance score and marks those that plainly match; it never
  decides. Treat an empty result as evidence rather than proof — an obscure or
  very recent work also matches nothing.
- Use `format` for layout only and `normalize` for bibliographic conventions.
- Use `scrub` before a bibliography leaves the author's machine — an arXiv
    upload, a submission bundle, a public repository. It writes a copy (`--out`)
    without private entry fields, metadata blocks, or free comments, and leaves
    the source untouched; `--check` reports and exits `1` instead of writing.
    Add `--where used` to release only the cited entries. Do not approximate it
    with `fields clear`: that reaches the fields but not the group tree, the
    metadata blocks, or the comments.
- Use `keys rename` when a key change must also update TeX citations; use
  `keys generate` to apply the configured key pattern.
- Before renaming a key, check its blast radius with
  `keys usage <key> <dir>...`: a read-only `.tex` scan for `\cite`-family
  macros citing that key. It takes no `.bib` file and ignores `tex-sources`
  metadata, so it also covers sources `tex add` was never pointed at — a
  frozen snapshot, a generated diff, a collaborator's copy.

`ref show` and `ref edit` require the key to identify exactly one entry. If it
is duplicated, repair the duplicate keys or select entries with a bulk
`fields --where` operation instead of guessing.

To find candidates from a half-remembered title, `search --fuzzy` matches near
misses and reports, per hit, which field matched, whether the match was exact or
fuzzy, its score, and the matching excerpt — enough to decide without reading
each entry. Add `--abstract` when the excerpt is not enough to separate
the candidates, then summarize the survivors with one
`ref show --key k1,k2,… --abstract --json` call: each entry reports its
`entry_type` and a `summary` of title, creator, date, venue, volume and
edition outside journals, and identifiers,
with `abstract: null` where none is stored. Read a chosen entry in full with a
single-key `ref show <key> --json`.

### Bounded reads

Comparing a set of papers needs their abstracts, what can be read for each, and
where it came from, within a response budget. Two options decide what each
entry reports:

- `--select f1,f2` returns exactly those stored fields — `abstract` is one —
  under `fields`, in place of the triage `summary` (on `search`, as each
  match's `fields`; `search --in` separately chooses the fields searched).
- `--include materials,provenance` adds what the bibliography records outside
    the entry's fields, each part under its own key. `materials`: the Pinax
    materials present for the key (`pinax.configured` is `false` without
    `pinax-files-dir`) and the BibLaTeX `file` links with their status.
    `provenance`: the Pinax manifest record of each material (source, dates,
    access) and the directives above the entry with their reasons.

For example, `ref show --key k1,k2,… --select title,abstract --include
materials --json`. Everything comes from existing records, offline; nothing in
a record is a judgment about the work.

Keep the response bounded with the same options on `ref show --key`,
`ref show --where`, and `search`:

- `--limit N` returns at most `N` entries; `page.total` counts the whole
  selection and `--limit 0` reports only that count.
- `--cursor` resumes with `page.next_cursor` until `page.complete` is `true`.
  The cursor is bound to the bibliography snapshot: if the file changes between
  pages, the next page is refused with the `StaleCursor` conflict (exit 2), so
  pages never silently skip or repeat entries. Restart from the first page.
- `--max-chars N` cuts every text value to `N` characters (characters of the
  stored text, never tokens) and lists each cut under the entry's `truncated`
  with its full and returned lengths. `retrieve_full` names the keys to
  re-read in full.

Keep missing and omitted apart when you report on a selection. *Missing* means
the bibliography has nothing: a selected field is `null` and listed in
`missing_fields`, and an included part with nothing recorded is listed in
`missing`. *Omitted* means a value exists but was left out: `omitted_fields`
names stored fields outside `--select`, and `truncated` names cut values. Say
that a summary was based on truncated text rather than presenting it as
complete.

### Saved queries and analysis

A selection worth repeating can be saved in the bibliography:
`query set refs.bib to-read 'abstract exists and not group "Read"'` stores a
`query-to-read` line in `pynakes-meta`, validated with the `--where` grammar.
A saved query is a `--where` predicate: `ref show refs.bib --where 'query
"to-read"' --json` evaluates it against the entries as they are now, so it
reflects every later edit, and returns pages under the bounded-read options
above. Every command that takes `--where` runs it the same way and can narrow
it (`--where 'query "to-read" and year >= 1900'`). `query list` reports
whether each stored query still parses; `lint` reports one that does not.

`analyze refs.bib --json` describes a bibliography with offline counts in named
`sections`: entries and duplicate keys, types, years, the most frequent
authors and venues (`--top`), identifier and field coverage, groups, `lint`
findings, and linked-file and Pinax materials. The `lint` section is exactly
`lint`'s summary, and every per-entry section counts each entry once. Use
`--section` to read only what you need. The counts describe the records; do
not present them as a measure of scientific quality.

`coauthors refs.bib --json` returns the co-author network under `network`
(schema `pynakes.coauthors/1`): `authors`, `pairs`, `components`, `variants`,
`scope` and `warnings`; the [usage guide](usage.md#coauthors) defines each count
and the focus view. Start with `analyze --section coauthors` for the bounded
summary, then narrow with `--focus NAME` or `--where` before reading the whole
network of a large bibliography. Names under `variants` may be one person;
report them as candidates and never add their counts together yourself. A
`focus_variants` warning means entries under another spelling of the focus are
outside the view: pass that spelling as a second `--focus` if the user confirms
it is the same person. An unknown `--focus` name is `InvalidInput` with
`candidates`.

### Collecting materials

One command collects the best available PDF for a bibliography and says whether
the collection is complete:

```bash
pynakes asset fetch refs.bib --material best-pdf --access institutional \
  --discover --progress jsonl --json > fetch.json
```

- **Completeness.** `summary` counts what the run did; `coverage` answers the
  research question: `entries`, `with_pdf`, `without_pdf`, and `missing`, one
  item per entry still lacking a requested PDF with the `reason` this run
  recorded. `complete` is `false` while anything is missing or failed, even
  though `status` is `"success"` and the exit code is `0` without `--strict`.
- **Progress.** `--progress jsonl` writes one JSON event per line on stderr
  while stdout keeps the final envelope: `entry` (with `entry_index` and
  `entry_total`), `artifact_start`, `artifact_done`, `artifact_skip`, `skip`,
  `fail`, and `retry` (with `retry_in` seconds and the `attempt` that follows).
  Read the stream instead of polling the files directory.
- **Attempts.** Every skipped or failed item lists its requests, including the
  lookups made before any PDF link existed: `stage` is `resolve` (a DOI landing
  page or open-access index, named by `lookup`, with its `error`) or
  `download`, and `retryable` says whether running again later can succeed.
- **Preprints stay preprints.** A PDF served by arXiv is stored as
  `preprint_pdf` (`artifact`, `classified_by: "source_host"`, `source`), and an
  arXiv DOI (`10.48550/arXiv.*`) is read as the arXiv id it encodes, never as a
  published version. `asset check` reports files stored as published that the
  evidence says are preprints (`misclassified`, with `source_host`,
  `arxiv_doi`, or `pdf_arxiv_stamp` evidence); `asset repair --reclassify`
  moves them, with their manifest records.
- **Missing arXiv ids.** `--discover` looks one up by DOI when a preprint is
  needed, then checks it against arXiv's record (the DOI arXiv records, or a
  matching title). `discovered` reports each lookup: `linked` (used, and written
  as `eprint` only when the entry has none), `ambiguous` (reported, not used),
  `not_found`, or `not_checked` (with `retryable`).
- **Resuming.** Each material is recorded as it lands, so an interrupted run
  is resumed by running the same command: present materials are skipped.

To apply part of an enrichment after reviewing it, preview with
`enrich refs.bib --online --dry-run --json`, then run the same command with
`--only-field eprint,archiveprefix --expect-sha256 <source_sha256>`. A failed
provider lookup is reported with `checked: false` and listed under
`lookups.not_checked`; it is never a "no match". `lookups.retry` gives the
arguments that rerun only the retryable ones, at a lower concurrency when a
provider throttled the run.

To move reviewed references from a scratch bibliography into a project
bibliography with their materials, run
`combine project.bib scratch.bib --out project.bib --force --dry-run --json`:
the project keeps its `pinax-files-dir`, and `pinax_materials` names every file
that would be copied. Run it again without `--dry-run` to apply.

For compact reads, `lint --summary` keeps every count (`by_category`,
`by_type`) without listing each finding, and `lint --severity warning` leaves
out informational ones. `ref show --key K --select title,doi` returns only the
fields named, so abstracts stay out unless selected.

### Agent-assisted classification

pynakes deliberately has no built-in semantic classifier. To classify an
imported entry, the calling agent should:

1. Import the reference and retain its returned key.
2. Read it with `ref show <key> --json`.
3. Read candidate groups with `groups list --json` (its `tree`); descriptions
    provide the semantic context.
4. Choose a group, preview `groups assign` with `--dry-run --diff --json`,
   and then apply it.

This choice belongs to the caller rather than to a pynakes operation.

## Exit codes

- `0`: success.
- `1`: error, including parse, validation, and I/O failures.
- `2`: conflict. Read and report `options`; do not retry by guessing.

Gate commands may also use exit `1` for findings when `--strict` is enabled. On
`asset fetch`, `--strict` gates completeness rather than findings: it exits `1`
when any requested material failed to download or was unavailable (an entry with
nothing to fetch it by counts; a material already present does not). The full
envelope is still emitted with `status: "success"`, so read `summary`,
`fetched`, `skipped`, and `failed` to see what did land. Without `--strict`, a
partial run exits `0`: check `summary.failed` and `summary.unavailable` rather
than `modified`, which describes only the `.bib`. `format --check` exits `1`
when formatting is needed, and `scrub --check` exits `1` when private content is
present, but their JSON still has `status: "success"` (with `modified: true` and
`clean: false` respectively). A genuine failure has `status: "error"` and an
`error` code.

Always evaluate both the process exit code and the JSON `status`.

## JSON contract

Every `--json` envelope belongs to one of five families. The family fixes the
keys a caller can rely on; each command adds its own fields alongside them.
`tests/test_contract.py` checks every command against its family. Removing
or renaming one of these keys follows the
[deprecation policy](public-api.md#compatibility-policy).

| Family | Commands | Keys always present on success |
| --- | --- | --- |
| modify | edits one bibliography in place (`normalize`, `ref edit`, `fields set`, `tex add`, …) | `status`, `action`, `file`, `dry_run`, `modified`, `modified_entries`, `warnings`, `source_sha256` |
| create | writes new files (`init`, `scrub`, `combine`, `split`) | `status`, `action`, `dry_run`, `warnings`, plus `out`/`written` or `outputs` |
| read | reports without writing (`ref show`, `search`, `inspect`, `tex list`, …) | `status`, `action`, `warnings`, `source_sha256` |
| check | gates a bibliography (`lint`, `verify`, `dedupe check`, `asset check`) | `status`, `action`, `file`, `warnings`, `source_sha256`, `strict` |
| error | any failure or conflict | `status`, `error`, `message` |

Shared rules:

- `status` is `success`, `error`, or `conflict`.
- `action` is the command path with spaces and hyphens as underscores:
  `ref show` reports `ref_show`, `groups assign` reports `groups_assign`.
- `warnings` is always an array of objects, each with at least `type` and
  `message`. Branch on `type`.
- `source_sha256` is the sha256 of the bibliography as this invocation read it
    — before the write, also on a real run. Pass it back as `--expect-sha256` to
    make a later write conditional on the file being unchanged. A create command
    reports it for the bibliography it read, or `sources_sha256` when it read
    several; `init`, `capabilities`, and `keys usage` read no bibliography and
    omit it.
- `diff` is included when `--diff` was passed and a textual change exists.

A modify envelope looks like this:

```json
{
  "status": "success",
  "action": "normalize",
  "file": "refs.bib",
  "dry_run": true,
  "modified": true,
  "modified_entries": 3,
  "warnings": [],
  "plan": {
    "summary": {
      "added": 0,
      "removed": 0,
      "renamed": 0,
      "modified": 3,
      "metadata_changed": 0
    },
    "entries": [],
    "metadata": []
  },
  "source_sha256": "9a6660d44e528fcd22a29a915bddea03a86d6587f6c708a39b19a5f734afb786",
  "diff": "--- refs.bib\n+++ refs.bib\n..."
}
```

`modified` says whether content would change or did change, `modified_entries`
counts the changed entries, and `plan` describes the staged changes (below).

A check envelope puts its counts under `summary` and its findings beside it
(`issues` for `lint`). Given several bibliographies, a check reports them under
`files`, one object per bibliography, with an aggregate `summary` that also
counts `files` and `failed_files`; the top level then has no `file` or
`source_sha256`, and each item carries its own.

### The `plan` object

`plan` is the machine-readable counterpart to `diff`. Prefer it when deciding
whether to approve a change. A dry run and the corresponding real run compute
the plan against the same pre-change state.

Each `entries` item is one of:

- `added` or `removed`, with `key`.
- `renamed`, with `from` and `to`.
- `modified`, with field-level `old` and `new` values and, when relevant, an
  entry-type change.

`metadata` contains top-level metadata changes. Duplicate citation keys are
compared best-effort.

### Errors and conflicts

Errors exit `1`:

```json
{"status":"error","error":"KeyNotFound","message":"No reference with key 'Nope'","action":"ref_show"}
```

Conflicts exit `2` and include resolutions:

```json
{"status":"conflict","error":"DuplicateReference","action":"ref_import",
 "message":"Reference already exists", "identifier":"10.5555/example",
 "existing_keys":["Example1900"],
 "options":[{"id":"keep_existing","description":"Do not import a duplicate reference"},
            {"id":"allow_duplicate","description":"Retry with --allow-duplicate"}]}
```

Each `error` code has one status and one exit code wherever it is raised; both
come from a single catalogue, which `capabilities.error_codes` publishes.

A conflict carries what the decision needs, so resolving it costs no further
read. A `DuplicateCitationKey` conflict lists `candidates`: each entry's
position, type, and summary fields, the fields that tell the entries apart
(`differs`), and a `where` expression that selects that entry alone. Ask the
user which entry is meant (`ask_which`) unless the request already says; then
act on it with a `--where` command such as `fields set`.

A conflict means nothing was written. A refused `--expect-sha256` is an
`ExternalModification` conflict that also carries `expected_sha256` (what you
passed) and `source_sha256` (what the file holds now); re-read the file and
preview again rather than retrying with the new digest unreviewed.

A conflict is the point to stop and ask the person you work for. After a
`DuplicateCitationKey` conflict, ask which candidate is meant: each carries a
`where` expression for acting on it once they have chosen, not a licence to
choose. After an `ExternalModification` conflict, show the new preview and ask
for approval again, even when its diff is identical: the earlier approval
covered the earlier file. Blind evaluations of both cases are in
`evals/agent/runs/`.

Branch on `error`, not on message text. Discover the current code inventory
from `capabilities.error_codes`.

### Commands that create files

File-producing commands retain the common envelope where applicable. `scrub` and
`combine` report the input in `file` and the destination in `out`; `split`
reports destinations as `outputs` objects with `path`. Command-specific fields
include `inputs`, `entries`, `removed` and `unrouted`. Do not assume every
file-producing command has an `out` key or omits `modified` and `plan`. The
`status` and exit-code rules are the same, and every create command supports
`--dry-run`, `--diff`, and `--json`.

For `split`, inspect every output bucket and `unrouted`; warnings report
duplicate or unrouted entries. With `--dedupe`, incompatible same-key entries
produce a standard exit-`2` conflict.

## Integration rules

- Discover commands and error codes; do not embed a manually maintained list.
- Use `--json` and keep stdout machine-readable. Human progress is written to
  stderr by commands that report it.
- Inspect before assuming that keys, groups, fields, or metadata exist.
- Preview modifications and reason over `plan`; request `diff` when a human
  also needs to review the textual edit.
- Never ignore exit `2` or choose a conflict resolution without authority.
- Let pynakes parse and write BibTeX instead of editing it as plain text.
- Keep network access explicit and operations focused.

### Metadata value choices

`inspect --json` includes `metadata_value_choices`, a mapping from lower-case
metadata keys to accepted values for finite, single-valued settings. It applies
to either metadata namespace and shares the engine's validation registries.
The standard Boolean metadata values are `true` and `false`, so those are the
only Boolean choices advertised. Other supported spellings are nonstandard
compatibility aliases and remain accepted on input.
Clients can use it for dropdowns, including when adding a new metadata block.
List-valued settings, numbers, and free-form values are omitted. Existing raw
values can have different casing or a trailing terminator; reading the choices
must not silently replace them.

### Shared inspection reports

`inspect refs.bib --display --insights --json` includes an `insights` object
with `groups_list`, `lint`, `tex_scan` and `asset_check` envelopes equivalent to
their individual commands (lint is advisory, with `strict: false`). The group
hierarchy is in `groups_list.tree`. All use the same
parsed bibliography and source fingerprint. Each supplementary read can return
an error envelope independently while inspection succeeds. The option adds data
only to JSON output; ordinary inspection is unchanged. Pass `--origin` when
inspecting an unsaved buffer through a temporary file so linked TeX sources and
materials resolve relative to the saved bibliography.

## Entry editing contracts

Before building an entry form, read
`pynakes ref schema refs.bib article --json`. Omit `article` to enumerate
supported and existing custom types. The read-only response includes
`source_sha256`, resolved `dialect`, and `entry_schemas`:

- `required`: a list of groups. Every group needs at least one populated field;
  `['author', 'editor']` means either field satisfies that requirement.
- `profile_required`: additional exact-field requirements from the
    bibliography's lint profile, separate from built-in requirements because
    lint treats them as profile findings.
- `optional`: ordered editing suggestions, not a complete style whitelist.
- `other`: existing field names outside those lists. Preserve them, including
  custom fields on unknown types (`known_type: false`).

`--dialect bibtex|biblatex` overrides the stored dialect for this read. The
Python equivalent is `pynakes.entry_types.entry_field_schema()`; pass `lib`
for profile requirements and `fields` for the existing field names. Required
rules are shared with lint. Clients should not duplicate these tables.

For generated citation keys, `keys generate` reports `pinax_materials` in both
preview and apply responses, just as `keys rename` does. `keys repair` also
returns the list, but leaves shared materials under a surviving original key.
Preview material collisions fail before any bibliography or material is written.

Selection export uses `convert FILE --to bib|csl-json|ris|mods|endnote|csv` with
`--key` / `--where`. Read `content` for clipboard output, or supply `--out`. The
envelope distinguishes `selected_entries` from exported `entry_count` and lists
`dependency_keys` for native output. Native output retains the bibliography's
metadata and comments; this is not a privacy scrub. Interchange output resolves
inheritance without exporting unselected parent records.

Text encoding edits use
`normalize FILE --only encoding --encoding latex|unicode`
(`--encoding-field FIELD` to narrow the prose fields it converts) with the usual
selectors, preview and hash precondition. `normalize-encoding` supplies an
optional stored default. Preserve and display `encoding_retained` warnings;
these conversions cover a text subset, not arbitrary TeX rendering.

For headless entry creation with a generated key, use `ref add FILE
--no-interactive --type TYPE --field name=value --dry-run --diff --json`.
The envelope names the generated key. Apply the same inputs with the preview's
`--expect-sha256`; do not create a temporary entry and then rename it.

For `verify --published`, `summary.checked` counts DOI verifications, whereas
`preprints.checked` counts preprint and DOI-to-arXiv candidate results and
excludes failed lookups. Compare the same scope when reconciling reports.
`preprints.published` is the total; `newly_found` and `already_present` separate
discovered publication metadata from metadata already recorded. `by_status`
reconciles with `checked`; lookup failures appear in warnings. An
`unparsed_journal_reference` warning preserves an unrecognized citation string
for review rather than treating it as a journal title.

Use `pynakes capabilities --section settings --json` to discover every
`pynakes-meta` key and key prefix, its category, meaning, accepted values or
format, default, and CLI override where available. These defaults describe an
unconfigured library; read `metadata list FILE --json` for its stored settings.
JabRef aliases and save actions may provide fallback values.
