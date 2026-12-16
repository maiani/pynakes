# Usage Guide

This guide explains what the commands do and how they select entries. It does
not repeat option lists: the [command reference](command-reference.md),
generated from the live CLI, lists every command, argument, option, default,
choice and stability marker. The JSON envelope, exit codes and agent workflows
are specified in [LLM & automation integration](llm-integration.md).

## Offline walkthrough

Run this block in an empty directory. It creates its own bibliography, so no
private data or network service is needed. The README, quickstart and
this guide's `bash` blocks are executed in CI. Installation, online and
terminal-only examples use `sh` and are labeled separately.

```bash
pynakes init refs.bib --pinax --agent-guide
pynakes ref add refs.bib Newton1687 --type book --field author="Isaac Newton" --field title="Principia" --field year=1687 --field publisher="Royal Society"
pynakes ref add refs.bib Euler1748 --type book --field author="Leonhard Euler" --field title="Introductio" --field year=1748 --field publisher="Bousquet"
pynakes fields set refs.bib note "review" --where 'year < 1800 and type = book'
pynakes search refs.bib "" --where 'key in [Newton1687, Euler1748]' --json
pynakes groups add refs.bib Classics
pynakes groups assign refs.bib Newton1687 Classics
pynakes groups show refs.bib Classics --json
pynakes metadata set refs.bib normalize-journal-style abbreviated
pynakes metadata remove refs.bib normalize-journal-style
pynakes tex list refs.bib --json
pynakes tex add refs.bib paper.tex
pynakes tex remove refs.bib paper.tex
pynakes tex clear refs.bib
pynakes lint refs.bib --only duplicate_key --json
pynakes dedupe check refs.bib --json
pynakes asset check refs.bib --json
pynakes format refs.bib --dry-run --diff
pynakes normalize refs.bib --dry-run --diff
pynakes capabilities --json
```

`tex add` records a path; it does not create a manuscript. `tex scan` and
citation rewrites require actual TeX sources. Online operations and their
transmitted data are described in [Network and privacy](network-and-privacy.md).

## Command conventions

Modifying commands accept `--dry-run` (report without writing) and `--diff`
(include a unified diff), and `--json` emits the structured envelope. Exit code
`0` is success, `1` an error, and `2` a conflict that needs a decision, such as
a duplicate DOI import without `--allow-duplicate`; the full rules are in
[Exit codes](llm-integration.md#exit-codes).

A citation key, group name, or query that begins with `-` would be read as an
option. Put the options first and such values after `--`, which ends the
options: `pynakes groups assign refs.bib --create -- Newton1687 -draft`.

## Selecting entries (`--where`)

Every command that addresses a *set* of entries takes the same selector: the
`--where` grammar. A selector written for one command is valid for the others,
so there are no command-specific filter flags to learn.

Accepted by [`ref show`](#show-and-edit), [`fields`](#fields),
[`search`](#search), [`format`](#format), [`normalize`](#normalize),
[`verify` and `enrich`](#verify-enrich), `keys generate`, `asset fetch`,
`ref directive`, `ref comment`, [`combine`](#combine), [`split`](#split)
(`--route` rules), and the `fields.*` operations of `batch`. A `--key` that
names no entry is a `KeyNotFound` error, and a selection that matches nothing
writes nothing and warns `no_entries_selected`.
`pynakes capabilities --json --section predicate_grammar` lists every command
that takes the selector under `predicate_grammar.used_by`.

Predicates combine with `and`, `or`, and `not`; `and` binds tighter than `or`,
and parentheses group explicitly, for example
`not (group "Reviewed" or keywords contains draft)`.

Field operators:

| Operator | Meaning |
| --- | --- |
| `contains` | case-insensitive substring |
| `=`, `==` | case-insensitive equality |
| `!=` | case-insensitive inequality (true when the field is absent) |
| `>`, `>=`, `<`, `<=` | ordered comparison (numeric, date, or text — see below) |
| `in [a, b]`, `not in [a, b]` | membership in a list of values |
| `matches` | case-insensitive regular expression |
| `~` | fuzzy match (normalized similarity ≥ 0.8) |
| `exists` | the field is present |
| `missing` | the field is absent or empty |

Ordered comparisons compare numerically when both sides are numbers, as partial
dates (`YYYY[-MM[-DD]]`) when both sides are dates, and as text otherwise — so
`year >= 2025` orders by value rather than by string, and `date >= 2020-06` is a
date range. Partial dates compare by their known components: an entry with only
`year = {2020}` does not satisfy `date >= 2020-06`.

Besides stored fields, four names are special: `key` (citation key), `type`
(entry type), `year` (falls back to the year inside `date`), and `date` (falls
back to a date composed from `year`/`month`/`day`). `group "Name"` tests JabRef
group membership; the stored field itself is reachable as `groups`.
`used` / `unused` test whether a citation key appears in the bibliography's
[linked TeX sources](#linked-tex-sources), and `query "name"` runs one of its
[saved queries](#query), so `--where 'query "to-read" and unused'`
composes both.

To read a selection, use `ref show FILE --where EXPRESSION`: it returns a
summary per matching entry in file order, under the bounded-read options.
`search` is for text: `search FILE "" --where EXPRESSION` also selects by
predicate alone, but use `""`, not a filler query like `.`, which is a real
search term.

Quote values containing spaces or punctuation; bare tokens may not contain
whitespace, brackets, commas, or comparison characters. A comparison against a
field an entry does not have is false, except `!=` and `missing`, which are
true. `split --route` additionally accepts the bucket predicate `*`
(catch-all), and resolves `used` / `unused` against its `--tex`/`--aux`
sources, which compose with everything else (`used and year >= 2020`).

### Selecting by citation key

When you already know the key, `--key` says so without the grammar. It is
comma-separated and repeatable, and every command that takes `--where` takes it.

`--key X` is exactly `--where 'key in [X]'`. Passing both *narrows* — they are
combined with `and`, so `--key Newton1687,Euler1748 --where 'type = article'`
acts on whichever of the two is an article.

On [`ref add`](#add) and [`ref import`](#import), which create an entry rather
than select one, `--key` names the key to assign. Commands that act on exactly
one existing reference — [`ref show` and `ref edit`](#show-and-edit) — take
the citation key as a positional argument. `ref remove` accepts one or more
keys.

## init

Create a new `.bib` bibliography, seeded with a metadata profile. With no
options it writes a sensible default — the BibLaTeX dialect and pynakes' default
citation-key pattern (`[auth][year][veryshorttitle]`) — so the bibliography
works with `keys generate` and `normalize` out of the box. It refuses to
overwrite an existing file unless `--force`; pass `--backup` to keep a `.bak`
copy.

`--profile-from` copies the template's *conventions* — dialect, key patterns,
`saveActions`, and pynakes normalization/lint settings — but not its own content
(group tree, linked TeX sources). `--dialect` / `--key-pattern` override
individual settings on top of the default (or copied) profile.

## inspect

Inspect a `.bib` file.

JSON output includes file encoding, line ending, entries, duplicate keys, and
structured JabRef metadata under `jabref_metadata`. Use `lint` for
validation findings.

`--display` adds a `display` object per entry: title-family fields
(`title`/`booktitle`/`maintitle`/`subtitle`) with LaTeX markup and braces
cleaned to plain text, and `author`/`editor` split into individual, cleaned
names (`["Watson, James", "Crick and Sons"]` rather than a raw
`Watson, James and {Crick and Sons}` string). It is a presentation projection
for a UI to render — never a value to edit or write back; combine with
`--resolved` to clean the inherited view instead of the entry's own fields.

## lint

Validate entries.

Checks include duplicate citation keys, dialect-aware missing required fields by
entry type, malformed DOI fields, missing article DOIs, malformed group
fields, and mixed-case entry types or field names. BibLaTeX required-field
validation follows the official BibLaTeX manual from CTAN, section 2.1 entry
types and aliases:
<https://mirrors.ctan.org/macros/latex/contrib/biblatex/doc/biblatex.pdf>. It
also verifies the lintable parts of a stored profile: citation-key
patterns, journal style, profile-required fields, and title brace protection.

The bibliography's stored metadata comments are validated too: a `pynakes-meta`
key outside the pynakes schema is flagged, a key's value is checked against the
grammar pynakes defines for it (a typo'd `pinax-fetch-policy` or
`normalize-journal-style` token, a dialect that is not `bibtex`/`biblatex`, or a
bad formatting choice), and repeated blocks for one key within a namespace —
which make the effective metadata ambiguous — are reported. The JabRef flat
`groups:` format is exempt from the duplicate check, since it repeats the
`groups` key once per group line by design.

`lint` only diagnoses; it never rewrites a bibliography. Every finding carries a
**category** naming what kind of problem it is and which command resolves it,
and a **severity** ranking urgency:

| Category | Fixed by | Severity | Examples |
| --- | --- | --- | --- |
| `correctness` | you decide | `error` | duplicate keys, missing required fields, undefined string references |
| `content` | `normalize` | `warning` | journal style, malformed DOI, non-BibTeX page range, unprotected title case, key-pattern mismatch |
| `formatting` | `format` | `info` | mixed-case field names, and entry types unless `format-entry-type-case` is `preserve` |
| `consistency` | nothing — an observation | `info` | missing article DOI, a field most comparable peers define |
| `profile` | you decide | `warning` | deviations from the bibliography's stored lint profile |

The cross-entry consistency check compares an entry only with peers of the same
entry type **and** identity class — `preprint`, `published`, `book`, `code`, or
`unknown` — so a preprint is never judged against published articles that carry
issue and publisher metadata by construction. It also ignores publisher
decoration such as `issn`, `publisher`, `month`, `url`, and `abstract`, whose
absence reflects how rich the metadata source was rather than a gap in the
reference.

Layout and consistency findings are `info` so that they cannot bury a structural
`error`; `--category` filters the report, and `--json` adds `info` and
`by_category` counts plus per-finding `category` and `fixer` keys. `--strict`
means *clean*: any finding left in the report fails it, whatever its severity,
as every other check fails on any finding. A finding the bibliography accepts is
suppressed explicitly — `lint-ignore`, `--ignore`, or an `ignore` directive on
the entry — rather than tolerated by a severity rule. Human output ends with the
commands that would clear the fixable findings, for example “Run
`pynakes format` to resolve 3 of them.”

Some findings can never be fixed — a venue that assigns no DOIs, a journal with
no volumes — and would keep a commit hook failing or noisy. `--ignore NAME`
(repeatable) leaves a finding type (`missing_doi`) or a whole category
(`consistency`) out of the report and out of the `--strict` gate. To make that a
property of the bibliography rather than of one invocation, store it:

```bibtex
@comment{pynakes-meta:
lint-ignore: missing_doi, formatting
}
```

`--ignore` adds to the stored list; it cannot re-enable what the bibliography
ignores. To accept a finding on one entry only — this venue assigns no DOIs —
write an `ignore` [directive](#per-entry-directives) above it instead.
Suppression is never silent: the summary's `suppressed` count, and a closing
line in human output, report how many findings were left out. An unknown name is
refused on the command line and reported as `invalid_metadata_value` in the
stored setting.

`lint` (along with `asset check`, `dedupe check`, and `verify`) accepts multiple
files, or auto-detects a single `.bib` in the current directory when no file is
given. Auto-detection ignores the `<jobname>Notes.bib` file REVTeX generates,
recognized by that name and the `@CONTROL{REVTEX4...}` entry it opens with, and
names it in the error when it was the only `.bib` found; pass one explicitly if
you really want to inspect it. A bibliography you named `notes.bib` is not
skipped. These checks support `--strict`, which exits `1` when any finding
remains so it can gate a build; for `lint`, suppressed findings do not count.
See [Metadata Reference](metadata-reference.md) for the complete schema and
[Git Workflows](git-workflows.md) for pre-commit and CI recipes.

## groups

Manage JabRef-style `groups` fields and the hierarchical group tree.

Memberships use a bibliography-wide separator: an explicit override, the native
`groups-separator` setting, then JabRef's stored `keywordSeparator`. With no
declaration, auto detection preserves semicolon-separated memberships and
recognizes comma-separated ones; a bibliography with no memberships yet
defaults to comma. If both punctuation marks occur,
choose explicitly rather than splitting a group name accidentally:

```sh
pynakes metadata set refs.bib groups-separator semicolon
pynakes --groups-separator comma groups list refs.bib --json
```

The global override precedes the command and lasts only for that invocation.
`auto` explicitly overrides a stored choice. Group operations, selectors,
analysis and lint all use this policy. Neither detection nor
changing the setting rewrites existing fields or converts their separator.
Names containing the selected separator cannot be added; names containing
other separator punctuation require an explicit choice.

### Flat group membership

Use `groups assign` and `groups unassign` for tags on a reference.
Create the group first with `groups add`, or pass `--create` when adding
a member to a new group. `groups list` reports the membership.

### Group tree (hierarchical groups)

Group-tree metadata allows parent/child relationships among groups, stored
in the `pynakes-meta` `group-tree` key. Trees with multiple nodes are split
across continuation lines (one node per line) for readability. The tree is
bidirectionally compatible with JabRef's `grouping` block and flat `groups:`
metadata.

`groups list` reports every known group — the union of flat per-entry tags and
tree nodes — so a flat-only group is never hidden by the presence of a tree, and
a member-less tree node still appears. Its JSON carries `groups` (each group's
direct members), `tree` (the declared hierarchy) and `undeclared` (groups only
entries mention). The human view draws the hierarchy as a tree. Each count
includes the subgroups' entries, each entry once, and gives the direct count
when it differs; `--entries` lists each group's direct members beneath it:

```text
Light (2; 0 direct)
├─ Optics (2)
│     Huygens1690, Newton1704
└─ Colour (1)
      Newton1704
```

Use `groups show` for one group's descendant-inclusive membership, or `--exact`
to restrict it to direct members.

A group name that matches neither a tree node nor a flat tag is a `KeyNotFound`
error rather than an empty result, so a typo is distinguishable from a group
that genuinely has no members.

The tree and per-entry membership are separate records, and the tree commands
edit only the first unless asked. `groups rename OLD NEW` renames the node
(and the parent reference of each child); entries filed under `OLD` keep that
membership, which then shows up as a group the tree does not declare. Pass
`--members` to carry the members along: every entry whose `groups` field names
exactly `OLD` is rewritten to `NEW` (`Optics Lab` is not a member of `Optics`),
an entry never ends up naming `NEW` twice, and only those `groups` lines change.
The JSON envelope lists the moved entries' keys as `members_renamed` (empty
without `--members`), so a preview can name them before the write.
`groups remove` never edits entries: a removed group's members keep it.

```bash
pynakes groups rename refs.bib Classics "Natural Philosophy" --members --dry-run --diff
```

`groups update` distinguishes an omitted option from an explicit empty
one: passing `--parent ""`, `--color ""`, or `--description ""` clears that
property, and `--expanded`/`--collapsed` both take effect. Invoked with no
options it reports no modification instead of claiming an update.

See [Metadata Reference](metadata-reference.md#grouping) for the tree's node
schema and native format.

New entries from `ref add`, `ref import`, and batch `ref.add` follow the
library's `sort-order` setting (or JabRef save order). Equal values retain
insertion order. Existing entries are not reordered: in an unsorted file the new
entry follows the last entry sorting before or equal to it. An absent or
`original` sort order keeps append behavior. Set the existing `sort-order` to
`original` to opt out.

`normalize --proper-nouns` enables a conservative proper-name heuristic:
`On the theory of Brownian motion` becomes `On the theory of {Brownian} motion`.
The first word must be capitalized and most remaining non-stopword words must be
lowercase. Title Case, existing braces, math, commands, URLs and starts after
`:`, `.`, `?` or `!` are left alone. This heuristic can miss names or protect a
word that is not a name; review its diff. Store `normalize-proper-nouns: true`
to share the policy with lint and imports, or use `--no-proper-nouns` to
override it. Title protection must also be enabled.

## keys

Generate, rename and repair citation keys, and report key patterns and
citation usage. Duplicate keys are reported by `lint --only duplicate_key`.

Generated keys default to `AuthorYearTitle`. JabRef metadata is honored when
present:

```bibtex
@comment{jabref-meta: keypatterndefault:[auth][shortyear][veryshorttitle];}
@comment{jabref-meta: keypattern_article:[auth][year][veryshorttitle];}
```

Unsupported key-pattern markers or modifiers fail explicitly instead of
silently generating an incorrect key.

A fully braced institution author containing spaces is shortened using JabRef's
institution rules: an inline abbreviation such as `({RS})` takes precedence;
otherwise capitalized words supply initials when there are at least three,
and are joined when fewer remain. `the`, `press`, and words ending in a dot
are omitted. A university part supplies `Uni` plus its name, followed by
school and department capitals. For example, `{Royal Society of London}`
gives `RSL`.

An empty pattern marker drops one adjacent punctuation separator. For example,
`[auth]_[year]_[veryshorttitle]` gives `Newton_Principia` when the year is
absent. This is a pynakes extension; JabRef keeps the separator.

Markers cover authors (`auth`, `authors`, `authorIni`, `authIniN`, `authorsN`,
`authorLast`, and `authN`), the equivalent editor family (`edtr`, `editors`,
`editorIni`, `edtrIniN`, `editorsN`, `editorLast` — these read only the `editor`
field, never falling back to `author`), `year`/`shortyear`, title markers
(`title`, `shorttitle`, `veryshorttitle`, `camel`/`camelN`, and `fulltitle`,
which keeps every word and its original spacing instead of filtering to
significant words), page markers derived from the `pages` field
(`firstpage`/`lastpage` — the lowest/highest of every number found, not just the
ends of one range — and `pageprefix`, e.g. `L` from `L7`), `entrytype`, and any
literal field name. Modifiers chain after `:` — `lower`, `upper`, `capitalize`,
`titlecase`, `sentencecase`, `abbr`, `truncateN`,
`regex("pattern","replacement")`, and a `(default)` fallback inserted when the
preceding marker resolved empty — plus any registered field formatter
(`latex_cleanup`, `remove_braces`, ...) usable directly as a modifier. A handful
of rarer combinator markers (`authN_M`, `authorsAlpha`, `editorLastForeIni`,
`keywordN`, and similar) are not yet supported and raise the same explicit
error.

As in JabRef, a marker keeps its value's case and only modifiers change it:
`[auth]` on Isaac Newton gives `Newton`, `[auth:lower]` gives `newton`.
`veryshorttitle` and `shorttitle` keep each title word's case, while `title`,
`camel`, and `camelN` capitalize the words. Marker names are lowercase; a
capitalized spelling such as `[Auth]` is accepted as an alias of `[auth]`, but
pynakes never writes one.

Pass a citation key to apply that preferred pattern to just one entry, or
`--all` to regenerate the whole bibliography. Like `keys rename`, generated
renames also rewrite matching TeX citations in linked `tex-sources` metadata
when it is configured.

A bibliography that stores no pattern usually still has a style. `keys pattern`
reports the stored pattern and the common pattern most existing keys follow:

```sh
pynakes keys pattern refs.bib
```

It recognizes a short list of styles: `Newton1687Philosophiae`, two or three
title words instead of one, author and year with or without a separator, and
their lowercase forms. It names a pattern only when it matches more than half
of the entries that have an author or title, and at least three, and prints the
`metadata set` command that stores it. Nothing changes until you run that
command. `ref import` warns with `key_pattern_unset` when it generates a key
while no pattern is stored and the existing keys follow another style.

`keys rename` updates the entry key in the `.bib` file, every `crossref`,
`xref`, `xdata`, `related`, and `entryset` value in the bibliography that names
it, and matching keys inside recognized TeX citation commands in the supplied
`.tex` files/directories. It does not edit commented-out citations, and it exits
with conflict if the target key already exists. `keys generate` and
`dedupe merge` update those reference fields the same way; `keys repair` leaves
them alone, since a reference to a duplicated key is ambiguous. `lint` reports a
reference field naming a key the bibliography lacks as
`missing_reference_target`.

`keys usage` is a read-only lookup: given a key and one or more `.tex`
files or directories, it reports every `\cite`-family occurrence (file and line)
that cites that key, and takes neither a `.bib` file nor `tex-sources`
metadata. Use it to check a rename's blast radius over `.tex` that is not, and
may never be, registered with `tex add` — a frozen snapshot, a generated diff,
someone else's copy of the manuscript.

### Linked TeX sources

Record the `.tex` files that cite a bibliography once, and the citation-key
commands reuse them — no need to pass paths every time. Use
`tex add FILE PATH...` or set `tex-sources` metadata.

```bibtex
@comment{pynakes-meta: tex-sources:paper.tex, chapters_src/;}
```

Paths are stored relative to the `.bib` (so the bibliography stays portable).
With it set, `keys rename refs.bib Old New` and generated `keys generate`
renames update the linked sources automatically, and `tex scan refs.bib` scans
them when no paths are given. Explicit arguments still override the metadata.
`keys repair` consults the list too, but only to **warn** when a de-duplicated
key is still cited (the citation is ambiguous, so it is not rewritten).

## metadata

pynakes recognizes **two** structurally identical top-level comment namespaces:

- `@comment{jabref-meta: key:value;}` — JabRef's own settings.
- `@comment{pynakes-meta: key: value}` — pynakes' **superset**, for settings
  JabRef cannot represent.

`metadata list` shows both, tagged by namespace; reads (`lint`, `normalize`,
key generation) use the **merged** view, where `pynakes-meta` overrides
`jabref-meta` on a conflicting key.

The `format` command deterministically places top-level comments before string
declarations, preambles, and entries: `pynakes-meta` first, then `jabref-meta`,
then other comments. It does not consolidate or change metadata values;
metadata consolidation remains a `normalize` concern.

A comment written **directly above an entry** — an `@comment{...}` block or a
`%` line with no blank line between it and the entry — belongs to that entry:
a note about it, or a directive another tool reads for the next entry, such as a
linter suppression. Every command that moves or drops entries keeps such a
comment with its entry: `format` and sorting write it directly above the entry
wherever the entry lands, `ref remove` and `dedupe merge` remove it with the
entry, and `split`/`combine` send it to the output that receives the
entry. Separate a comment from the entry below it with a blank line to make it a
free, file-level comment instead.

In JSON/API output, each metadata block exposes both forms of the value:
`raw_value` is the parsed payload as stored in the comment, including JabRef's
trailing `;` when present; `value` is the normalized display/semantic form with
that terminator stripped. The exact source comment remains available as the
block's raw text in the Python model.

Set a metadata value with `metadata set FILE KEY VALUE`; remove a block
with `metadata remove FILE KEY`.

By default `metadata set` **routes the key automatically for maximum JabRef
compatibility**: keys JabRef understands (library/save/group/file/selector/
key-pattern, e.g. `databaseType`, `saveOrderConfig`, `saveActions`,
`groupstree`, `fileDirectory*`, `selector_*`, `keypatterndefault`,
`keypattern_<entrytype>`) go to `jabref-meta`; anything JabRef cannot represent
goes to `pynakes-meta`. Force a target with `--namespace jabref|pynakes`.

Unknown metadata blocks are preserved byte-for-byte. Writing an unrecognized key
into `jabref-meta` requires `--allow-unknown` (so JabRef's namespace is not
polluted); `pynakes-meta` accepts any key. `metadata set` exits with conflict
code `2` if duplicate blocks in the target namespace make an update ambiguous.

## fields

Bulk-edit one field across every reference matching `--where` or `--key` —
`set`, `rename`, `move`, `append` or `clear` — changing only the touched field
line. Use `ref edit` when patching one reference across several fields.
`--where` is the shared [entry selector](#selecting-entries-where).

## add

Use `ref add FILE KEY --field name=value...` to add a manual entry.
For a generated key without prompts, omit `KEY` and use `--no-interactive`:

```bash
pynakes ref add refs.bib --no-interactive --type book --field author="Isaac Newton" --field title="Principia" --field year=1687 --dry-run --diff
```

Generation honors the bibliography's key patterns and disambiguates collisions.
The preview reports the resulting `key`; apply with its `source_sha256` as
`--expect-sha256`. `--interactive/--no-interactive` controls prompting for this
invocation; the existing `key-pattern` metadata controls generation policy.

`--field` is repeatable and uses `name=value` syntax. `--type` defaults to
`article`. Existing citation keys are rejected unless `--allow-duplicate` is
passed. By default, with no citation-key argument, `ref add` starts interactive
mode and first asks for the key. Leave it blank to generate the key from the
collected metadata and the bibliography's configured key pattern. It then asks
for the entry type and only the required fields not already supplied with
`--type` or `--field`. The prompts follow the bibliography's BibTeX or BibLaTeX
required-field rules. Supply the key (and `--field`) to add non-interactively;
interactive mode requires a terminal and errors under `--json` or headless
stdin. Use `--file` when an interactive run cannot auto-detect the bibliography.

## show and edit

Read with `ref show FILE KEY`; patch with
`ref edit FILE KEY --field name=value`.

`--key` turns `ref show` into a **triage view**: instead of every stored field
of one reference, it prints a compact summary of each requested reference — the
title, the first present of `author`/`editor`, the first present of
`year`/`date`, the most specific venue field (`journaltitle`, `journal`,
`booktitle`, …), and every identifier present (`doi`, `eprint`, `isbn`, `url`).
That is enough to judge a set of candidates in one call rather than one
invocation per key. Add `--abstract` to include each abstract; entries that
store none report `(none)` (JSON `null`), so "no abstract" is distinguishable
from "not requested". The keys may be comma-separated, the option repeated, or
both; repeats collapse and the requested order is preserved. Every unknown key
is reported together in one exit-1 `KeyNotFound` error.

`--where EXPRESSION` gives the same view for every entry a
[selector](#selecting-entries-where) matches, in file order:
`ref show refs.bib --where 'year < 1800 and abstract missing'`, or
`--where 'query "to-read"'` for a saved query. With `--key` as well, the two
narrow each other.

For comparing a set, `--select title,abstract` returns exactly the named
stored fields in place of the summary, `--include materials,provenance` adds
the Pinax materials, `file` links and recorded provenance, and `--limit`,
`--cursor` and `--max-chars` keep the response bounded.
[Bounded reads](llm-integration.md#bounded-reads) specifies these options and
how missing, omitted and truncated values are reported.

`ref edit` applies all requested field and type changes in one commit. It does
not rename the citation key: use `keys rename` for that coordinated operation,
which can also update linked TeX sources and Pinax materials. `ref show` and
`ref edit` return a conflict when the key is duplicated rather than guessing
which physical entry was intended. With no change options, `ref edit` starts
interactive mode automatically and presents the current type and required
fields as defaults; pressing Enter preserves each value. Interactive mode
requires a terminal: supplying no change options under `--json` or headless
stdin is an error rather than a prompt.

## Per-entry directives

A bibliography's settings live in its `pynakes-meta` comment. A setting for
**one entry** lives in a comment directly above that entry — a *directive*:

```bibtex
% pynakes: ignore missing_doi -- the venue assigns no DOIs
@article{Newton1687,
```

A directive is `pynakes:`, a verb, its comma-separated arguments, and an
optional reason after ` -- `, written as a `%` line or as
`@comment{pynakes: ...}`. It must sit directly above the entry: a blank line
in between makes it a free comment that applies to nothing. Every command that
moves or drops entries carries it along (see
[metadata](#metadata)), and BibTeX, Biber, and JabRef leave it alone.

| Verb | Arguments | Effect |
| --- | --- | --- |
| `ignore` | finding types or categories, each optionally `NAME:FIELD` | `lint` leaves this entry's matching findings out of its report and its `--strict` gate |

An `ignore` that waives `citation_key_pattern_mismatch` (directly or through
its `content` category) also says the key is deliberately off-pattern, so
`normalize` with key generation and `keys generate --all` or `--key`/`--where`
keep it. Only naming that one key, `keys generate FILE KEY`, still renames it.

`ref directive` writes and removes directives on the entries named by `--key`
or selected by `--where`, changing only the directive lines.

`--where` is how a bibliography adopts `lint --strict`: waive the findings it
has accepted, by selection, and every new finding still fails the gate.

Arguments the entry's directives already carry are not repeated; giving a new
`--reason` for them rewrites the reason. `--remove` takes arguments out of the
entry's directives of that verb and deletes a directive left with none. A
directive pynakes cannot act on is refused by `ref directive` and reported by
`lint` as `invalid_entry_directive`; an `ignore` that no longer matches any
finding is reported as `unused_entry_directive`, so a waiver does not outlive
its reason unnoticed. Waived findings count toward the lint summary's
`suppressed`.

## Entry comments

A remark about an entry that is for the people keeping the bibliography, not
for readers of the paper, belongs in a comment above the entry rather than in a
`note` field, which bibliography styles print:

```bibtex
% checked against the first edition
@book{Newton1687,
```

`ref comment refs.bib "checked against the first edition" --key Newton1687`
writes it, and `--remove` with the same text takes it out again; `--where`
comments a whole selection. Like a directive, the comment is attached: it moves
with the entry, and `scrub` removes it with the other comments unless
`--keep-comments` is given. A comment the entry already carries is not
repeated. The text is one line; it cannot contain `@`, which BibTeX would read
as the start of an entry, or start with `pynakes`, which would read as a
directive or metadata.

## lookup

Look up the real records matching a reference written out in prose.

```text
3 candidate(s) from crossref:
 *1.   57.6  10.1002/j.1538-7305.1948.tb00917.x
        A Mathematical Theory of Communication
        C. E. Shannon · Bell System Technical Journal · 1948
  2.   41.5  10.1002/j.1538-7305.1949.tb00928.x
        Communication Theory of Secrecy Systems
        C. E. Shannon · Bell System Technical Journal · 1949
  Import one with: pynakes ref import <doi>
```

Every other way into a bibliography starts from an identifier, which is a claim
that can be checked: `ref import` either resolves it or does not. A reference
written out as text carries no such claim, and this is how to ask whether one
describes anything that exists. Read-only; import a candidate you accept by its
DOI.

Like `ref import` and `asset fetch`, `ref lookup` goes online by being run;
`search` is its offline counterpart over the bibliography itself.
`--limit` caps the candidates (5 by default), and `--cache-file` reuses answers
across runs.

A `*` marks a candidate that plainly matches — either its title occurs in the
text you gave, or the index scored it far above the rest. When none does, the
command says so:

```text
  No candidate plainly matches the text; review before importing any.
```

That is the signal worth having when a reference arrives already written out
rather than copied from a publisher page, which is the shape a conversational
assistant produces — and produces just as fluently for a paper that was never
written. Nothing in the text distinguishes the two; whether an index has ever
heard of it does.

The command stops at reporting, deliberately. An empty result means the index
matched nothing, which is **evidence, not proof**: a genuinely obscure, very
recent, or non-Crossref-deposited work also matches nothing. Turning that into
a verdict would be a quality judgment the data does not support.

## import

Import a reference by DOI, repository/preprint identifier, ISBN, or supported
URL. The type is auto-detected.

Publisher article URLs and book ISBNs work the same way, so a page URL copied
from a browser can be imported without first digging out its DOI.

SciPost article ids and numeric JSTOR stable ids become their publisher's DOI;
ScienceDirect URLs carry a Publisher Item Identifier, which is resolved to a DOI
before the metadata lookup. ISBNs resolve through Open Library and produce a
`@book` entry; check digits are validated locally, so a mistyped ISBN fails
before any network request.

Discipline-specific databases publish their own BibTeX, which carries detail the
DOI record omits — eprints and report numbers from INSPIRE, venue and editor
details from the ACL Anthology.

An INSPIRE texkey is the citation key high-energy physics already uses, so
`--key-source provider` adopts it verbatim. DBLP's own key is not usable as a
citation key, so a key is generated instead.

Some platforms publish article URLs with no identifier in them at all — AIP's
`pubs.aip.org` pages and legacy ISSN-based IOPscience URLs among them. Those
fail with advice to import the DOI printed on the article page rather than
guessing at a match.

### Imports follow the bibliography's style

An imported entry is written the way the bibliography says its entries look, so
a clean file stays clean. The `normalize-*` settings it declares (journal style,
author style, title protection, and the rest) and its JabRef saveActions are
applied to the new entry, and so is its `format-*` layout, such as
`format-alignment: equals`. Nothing else in the file changes. A bibliography
that declares none of these settings gets the entry as the provider described
it; run `normalize` or `format` with `--key` to bring it in line by hand.

### Preprints that are already published

An arXiv import describes the preprint, so the entry stays `@misc` even when
the arXiv record names the journal DOI. Promotion is a separate, online step,
and the import says when it applies: a `published_version_available` warning
lists those keys and gives the command, for example

```sh
pynakes enrich refs.bib --published --online --key Einstein1905Electrodynamics
```

### Importing several at once

Give several identifiers, or pipe a list, and they resolve in one call and
commit in one write. Use `-` as the identifier to read standard input.

Piped input is one identifier per line; blank lines and `#` comments are
skipped, so a list pasted out of a chat or a notes file needs no cleaning up
first.

To choose the citation keys, write an identifier as `IDENTIFIER=KEY`, on the
command line or on a piped line:

```sh
pynakes ref import refs.bib arXiv:2301.00001=Lovelace1843 10.5555/engine=Babbage1822
```

The key follows the last `=` and starts with a letter. Identifiers without one
get a generated key. A key that is already taken fails only that identifier,
with the reason `key_conflict`. For a single identifier, `--key` works too.

Without `--json`, each identifier is announced on stderr as it is looked up
(`[3/8] 10.5555/engine`), so a slow list shows progress even when stderr is
captured. JSON runs keep stderr silent. To preview with `--dry-run` and then
apply without asking every provider again, give both runs the same
`--cache-file`; it holds the provider responses and is safe to delete.

Each identifier is reported separately, and **one that does not resolve does not
stop the others**:

```text
Imported 6 of 8 reference(s) (1 already present, 1 unresolved).
  10.5555/invented: Server returned HTTP 404 for 10.5555/invented
  10.5555/known: already present as Smith2020; skipped.
```

That is the intended shape rather than a lenient one. A reference list produced
by a conversational assistant routinely contains a plausible identifier that no
provider has ever heard of, and telling you *which* one is the useful answer —
stopping at the first would just hide the other seven. The write stays atomic:
everything that resolved is staged in memory and committed once, so the file
never holds half a list. With `--json`, `results` carries one record per
identifier (`imported`, `skipped`, or `failed`) alongside the usual envelope.

An identifier already in the bibliography is `skipped`, not a conflict — exit 2
is for a question only you can answer, and here the rest of the list still has
to resolve. Re-run that one with `--allow-duplicate` if a second copy was
wanted.

With a single identifier, a failure is the command's failure, and `--key`
applies to that entry.

All import options are listed in the
[generated reference](command-reference.md#ref-import).

Each identifier is fetched through its matching provider. By default
`ref import` imports metadata only; `--fetch` also downloads configured Pinax
materials for the new entry: arXiv preprint PDF/source when an arXiv id is
present, and an open-access published PDF when the entry has a DOI and a
suitable `pinax-fetch-policy`. Existing matching provider ids and returned DOIs
are detected before importing. Provider entries follow the bibliography's
BibTeX/BibLaTeX dialect.

See [Import providers](import-providers.md) for the complete supported and
planned identifier, repository, catalogue, and publisher URL inventory.

## asset

The `asset` commands check, fetch and repair the files a bibliography points
at: linked files in `file` fields and, in a [pinax](pinax.md), its materials.

`asset check` only reports, so it can gate a commit, and accepts several
bibliographies. It keeps two questions apart under `coverage`: `linked_files`
counts `file`-field links (the top-level `checked`/`ok`/`missing`), and
`materials` counts the entries that have a PDF in Pinax and names those that
do not. It parses plain paths and JabRef descriptors such as:

```bibtex
file = {Paper:papers/Smith2020.pdf:PDF}
file = {file1.pdf:path/file1.pdf:PDF; file2.pdf:path/file2.pdf:PDF}
file = {:/path/to/folder:directory}
```

Relative paths are resolved against the `.bib` file directory, repeated
`--root` directories, and JabRef `fileDirectory*` metadata. Each link is
reported as `ok`, `missing`, `wrong_type`, or `unresolved`. Stored checksums are
not recomputed.

`asset repair` reconciles the Pinax manifest with the material files that
exist: it drops records for keys the bibliography no longer has and for files
that are gone, and records files the manifest does not know. It changes only
the manifest — no material file and no byte of the bibliography.
With `--reclassify` it also moves each published PDF that `asset check` reports
as `misclassified` — a preprint, on recorded evidence — to the preprint path,
with its manifest record; a file whose preprint path is taken is reported as a
conflict and left alone. Neither command repairs arbitrary JabRef attachment
paths.

`asset fetch` downloads materials for one bibliography: its first positional is
the bibliography, followed by an optional citation key; omit the key to fetch
every entry. See the [Pinax guide](pinax.md#fetch) for what gets downloaded
and how `pinax-fetch-policy` governs it.

## format

Rewrite the whole-file layout deterministically without changing bibliographic
values or conventions.

`format` runs the lint checks first and refuses source shapes that its semantic
model cannot rewrite losslessly, currently repeated assignments of one field in
an entry. Other lint findings remain available through `pynakes lint` but do not
block layout formatting of an incomplete draft.

`format` clears every `formatting`-category lint finding: it lowercases entry
types and field names, both of which BibTeX treats case-insensitively, so
recasing them changes no bibliographic value. An ordinary surgical edit leaves
the spelling of entries it was not asked to change untouched.

A bibliography that another tool saves in its own type spelling — JabRef writes
`@Article` and `@InProceedings` — would churn: `format` lowercases the types and
the next JabRef save restores them. Set `format-entry-type-case: preserve` (or
pass `--entry-type-case preserve`) to keep each entry's own spelling. The
setting governs type case for every command: `format` keeps the spelling,
`normalize` leaves types alone while still lowercasing field names, and `lint`
reports a type only when `format` would recase it. `init --jabref` sets it.

```bibtex
@comment{pynakes-meta:
format-entry-type-case: preserve
}
```

By default, fields use **pynakes' preferred order**. This is not prescribed by
BibTeX, BibLaTeX, or JabRef; field order has no bibliographic meaning. It is a
readability convention chosen to make entries predictable and easy to scan:

1. Inheritance fields (`crossref`, `xdata`, and `xref`) come first so structural
   relationships are immediately visible.
2. Entry-type fields identifying the work and its publication context follow,
   such as author, title, journal or book title, year, volume, and pages.
3. Identifiers and access fields, then annotations such as notes and abstracts,
   generally come last.
4. Unknown and custom fields retain their relative source order after the known
   fields, avoiding an arbitrary alphabetical reshuffle.

`--field-order` accepts `preferred`, `preserve`, or `alphabetical`. `format`
keeps the entry order it is given: entry order is not only layout — BibTeX reads
the first of several entries sharing a key, and an unsorted style with
`\nocite{*}` lists entries in file order — so sorting belongs to
`normalize --sort-by` and the `sort-order` setting, which move entries byte for
byte. `--block-order preserve` keeps comments, strings, preambles, and raw
source in place, with each run of entries between them (a comment attached
directly above an entry stays with its entry); the default `canonical` policy
retains pynakes' metadata/JabRef placement convention.

Safe value wrapping is opt-in. `--wrap-values stable` preserves authored legal
breaks and repairs overflow; `canonical` reflows safe values from scratch.
Names break only between top-level names. Verbatim identifiers and paths, dates,
bare macros/numbers, and `#` concatenations are never wrapped, and value
delimiters are preserved. The other layout controls configure indentation,
`=` alignment, trailing commas, and blank lines. Unlike ordinary surgical
commands, `format` is an explicit whole-file rewrite.

`--where` narrows the rewrite to the entries a
[selector](#selecting-entries-where) matches; every other byte of the file —
including unmatched entries — stays identical, so the diff covers exactly the
entries you asked for.

A selection owns the layout *inside* each entry it matches, not the layout of
the file, so the whole-file options `--block-order` and
`--blank-lines`/`--no-blank-lines` cannot be combined with `--where`.

## normalize

Run the daily maintenance pass.

Default behavior:

- protect capitalization in title-like fields
- normalize author/editor lists in JabRef style
- normalize DOI values
- rewrite page ranges to `start--end`
- lowercase entry types and field names (entry types stay as they are under
  `format-entry-type-case: preserve`; see [format](#format))
- leave journal titles unchanged unless a journal style is configured

A step the bibliography has turned off reports `off` rather than `0`, because
the two are different claims: `journals=0` means "checked every journal title
and changed none", while `journals=off` means the step never ran. The human
summary names the flag that turns each one on, and `--json` carries the full
reason under `operations.skipped`.

To run some steps on some entries, name the steps with `--only` and the
entries with `--key` or `--where`.

The steps are `metadata`, `drop-fields`, `invisible-characters`, `encoding`,
`titles`, `authors`, `dois`, `pages`, `journals`, `save-actions`, `months`,
`identifier-case`, `sort`, and `keys`. A step left out reports why under
`operations.skipped`. A selection never re-sorts the file or rearranges its
metadata, since those act on the file as a whole, and `--sort-by` or
`--metadata-formatting` given with a selection is refused. So is a flag that
configures a step `--only` leaves out, such as
`--only journals --author-style biblatex`.

The [command reference](command-reference.md#normalize) lists every override.

Page ranges are rewritten to BibTeX's `start--end`: a Unicode en-dash
(`1052–1055`, which is what Crossref hands out) or a single hyphen becomes
`--`, and `p.`/`pp.` prefixes are stripped. A value that is not a simple range
— an article number, or a list like `7,41,73--97` — is left alone. This runs by
default, unlike journal-style conversion, because `--` is the format's own
convention for the same value rather than an editorial preference. Turn it off
with `--pages off` or `normalize-pages: false`. `lint` reports the same values
as `nonstandard_page_range`, so a range an import or a paste introduced is
visible before it reaches a build.

Provider markup in titles is converted to LaTeX. Publishers deposit titles with
MathML, JATS or HTML structure (`<mml:math>…`, `<i>…</i>`), and DOI content
negotiation passes it on verbatim. Imports convert it on the way in; `normalize`
converts any already in the bibliography, whatever the title-protection setting,
and `lint` reports what is left as `title_markup`. A chemical formula becomes
`Fe$_3$O$_4$`, a symbol becomes inline math (`$p$`), and italics become
`\textit{…}`.

Journal source tables require `--journal-style abbreviated` (or a stored
journal style) to request abbreviation.

`journals.csv` accepts `title`, `abbreviation`, and optional `issn` columns.
LTWA tables accept `Word` and `Abbreviation` columns.

To expand abbreviated titles back to full names, use `--journal-style full`.
To check journal-title conformance without modifying the file, set
`normalize-journal-style` metadata and run `pynakes lint refs.bib`.

To always strip a field — `abstract` is the common case — across every entry,
use `--drop-field` (repeatable) or persist it as `normalize-drop-fields`
metadata.

This is off by default, like journal-style conversion: dropping a field is
opinionated and not reversible, so it only runs for fields named explicitly.

Normalization preferences live in metadata. pynakes-specific settings (no JabRef
equivalent) go in `pynakes-meta`, under the `normalize-` key prefix. pynakes
writes them as one consolidated block, one `key: value` line per setting (JabRef
never reads this namespace, so there is no reason to repeat the prefix or keep
JabRef's `;` terminator):

```bibtex
@comment{pynakes-meta:
normalize-journal-style: none
normalize-protect-titles: false
normalize-identifier-case: false
normalize-keys: true
normalize-pages: true
normalize-protected-terms: Proceedings,OpenAI
normalize-drop-fields: abstract
}
```

pynakes also reads one-comment-per-key and `key:value;` layouts, and
`normalize` rewrites them into this consolidated block on its next pass.

Where JabRef already has a setting, pynakes uses **that**: if the bibliography
has JabRef `saveActions` enabled, `normalize` honors them — a `normalize_names`
formatter on a name field drives author normalization and a `clean_up_doi`
formatter on `doi` drives DOI cleanup; its absence disables those steps. An
explicit flag or a `pynakes-meta` key overrides.

```bibtex
@comment{jabref-meta: saveActions:enabled;
author[normalize_names]
doi[clean_up_doi]
;}
```

JabRef's `short_doi` action is not run: it requires the shortdoi.org network
service, outside pynakes' offline normalization boundary, and is
reported as an unsupported formatter warning.

When `normalize` detects a JabRef aliased key whose pynakes-native equivalent
is absent, it **adopts** the value as a native key — `databaseType` becomes
`dialect`, `saveOrderConfig` becomes `sort-order`, `keypatterndefault` becomes
`key-pattern`, `keypattern_<type>` becomes `key-pattern-<type>`,
and `grouping` becomes `group-tree`.
Existing native keys are never overwritten.

To regenerate citation keys from the configured pattern, set
`normalize-keys: true` in `pynakes-meta` or pass `--key-generation on`. The
pattern is read from `key-pattern` (native) or
`keypatterndefault`/`keypattern_<type>` (JabRef fallback). The
bibliography entry is renamed in the `.bib` file and any Pinax
material files on disk are renamed consistently. TeX source rewrites
are handled separately.

### Titles, months and text encoding

The `titles` step brace-protects capitalization in title-family fields
(`normalize-title-fields`, or `--title-field`): acronyms, uppercase and digit
tokens, mixed-case terms such as `LaTeX`, and the terms named by
`normalize-protected-terms` or `--term`. Run it alone with
`normalize --only titles`.

The `months` step repairs bare full month names such as `month = june`, which
BibTeX interprets as an undefined string reference. It rewrites them to the
standard macro (`month = jun`) and canonicalizes macro casing
(`month = Jan` → `month = jan`), while preserving literals such as
`month = {June}` and declared custom strings.

The `encoding` step converts text between LaTeX escapes and Unicode:

```sh
pynakes normalize refs.bib --only encoding --encoding unicode --encoding-field title \
  --key Newton1687 --dry-run --diff
pynakes normalize refs.bib --only encoding --encoding latex --where 'type = book' --dry-run --diff
pynakes metadata set refs.bib normalize-encoding unicode
```

It uses the direction supplied by `--encoding` or the `normalize-encoding`
setting, and is off when neither gives one. It converts the prose fields
(`author`, `editor`, `title`, `booktitle`, `journal`, `series`, `publisher`,
`address`, `institution`, `organization`, `school`, `note`, `abstract`,
`keywords`) unless `--encoding-field` or `normalize-encoding-fields` names
others; identifiers, links and paths are never among the defaults. It translates
supported text accents and letters, preserving capitalization braces, existing
commands and math spans (`$...$`, `$$...$$`, `\(...\)`, `\[...\]`). It retains
unknown commands and characters, reporting unsupported constructs where
encountered. It does not render arbitrary TeX, remove formatting, convert
formulas, or promise ASCII-only output. Review the diff before applying; no
network is used.

## tex scan

Analyze which entries are cited by `.tex` or `.aux` files: the given ones,
else the bibliography's [linked TeX sources](#linked-tex-sources). The report
lists the used and unused entries and the cited keys the bibliography lacks.

To act on the cited entries, select them with `--where used` in the command
that does the work:

```bash
pynakes tex add refs.bib paper.tex                             # link the manuscript once
pynakes combine refs.bib --where used --out cited.bib   # a working subset
pynakes scrub refs.bib --where used --out public.bib           # a public copy
pynakes fields append refs.bib keywords cited --where used     # tag them
```

`tex scan` itself only reports and never writes.

With `--json`, the report's `usages` object locates every citation: each cited
key maps to its occurrences, one `{path, line, column, text, macro}` per
`\cite`-family macro that names it. Keys **missing** from the bibliography are
in there too — a cited key with no entry is the one most worth locating — while
an entry cited nowhere simply has no occurrences. This is the whole-bibliography
counterpart to [`keys usage`](#keys), which locates one key at a time without
needing a `.bib` file at all.

## scrub

Write a public copy of a bibliography with its private content removed — the
step before a `.bib` goes to arXiv, into a submission bundle, or into a public
repository. The input is read-only; `--out` names the copy (give it the input
path to scrub in place).

Three kinds of content are removed by default:

| Kind | What goes |
| --- | --- |
| Private entry fields | `owner`, `timestamp`, `creationdate`, `modificationdate`, `__markedentry`, `annote`, `annotation`, `comment`, `review`, `priority`, `ranking`, `readstatus`, `relevance`, `printed`, `qualityassured`, `file`, `pdf`, `local-url`, `bdsk-file-*`, `groups` |
| Metadata blocks | every `jabref-meta` and `pynakes-meta` comment: group tree, save configuration, selectors, `pinax-files-dir` |
| Free comments | `@comment{...}` blocks and `%` lines that are not metadata |

Bibliographic content is never removed unasked: `abstract`, `keywords`, and
`note` stay unless you name them.

Use `--drop-field` and `--keep-field` to adjust what counts as private.

A bibliography can record its own policy instead of repeating flags — see
[`scrub-fields`, `scrub-keep-fields`, `scrub-comments`, and
`scrub-metadata`](metadata-reference.md#pynakes-meta-keys).

`--check` reports instead of writing and exits `1` when anything private is
found, which is what a submission or CI check needs.

Everything not removed stays byte-for-byte identical, so the copy is reviewable
as a diff of its source. To release only the entries a document actually cites,
select them: `scrub refs.bib --where used --out public.bib`. Selection happens
before scrubbing, so `used` still reads the `tex-sources` the copy loses.

## combine

Union several `.bib` files into one. Inputs are read-only; the combined file is
created (atomic write). Duplicate citation keys across inputs are kept and
reported by default; `--dedupe` collapses entries that share a key when their
content is identical and reports a **conflict** (exit `2`) when it differs,
rather than guessing.

(`combine` unions whole files; merging two records of the *same* work is a
different operation — see [`dedupe merge`](#dedupe).)

`--where` keeps only the entries a [selector](#selecting-entries-where) matches,
so a focused subset of several bibliographies is one command.

## split

Combine one or more inputs (merged in memory) and route their entries into
several output files, each selected by a predicate. This is `1.bib 2.bib → 3.bib
4.bib` in one step.

Each `--route FILE='predicate'` rule pairs an output file with a selector. The
predicate is any [`--where`](#selecting-entries-where) expression — including
`and`/`or`/`not` — plus the bucket predicates `*` (catch-all) and `used` /
`unused` (against the citations found in `--tex`/`--aux` sources).

Routing is **first match** by default — each entry lands in the first output
whose predicate matches, so the outputs are a partition. Pass `--copy` to send
an entry to *every* matching output instead (outputs may then overlap). Entries
that match no rule are dropped and reported under `unrouted`. `--dedupe` applies
to the in-memory merge, exactly as for `combine`.

## convert

Convert between BibTeX and BibLaTeX field/type conventions (in place), or
export/import the interchange formats CSL-JSON, RIS, MODS, and EndNote tagged
text. The target is required: pynakes does not infer it from JabRef's
`databaseType` metadata.

Export/import map the common entry types and fields; unmapped fields are
dropped rather than guessed.

CSV is export-only: it cannot carry repeated names, braced capitalization,
string macros, linked files, comments, or metadata, so `--from csv` is refused
as an invalid choice. An import that cannot be read — malformed JSON or XML,
CSL-JSON that is not an item or array of items, MODS that declares XML
entities, or a value with unbalanced braces — is a JSON error envelope (exit 1)
and writes no output file.

### Exporting a selection

```sh
pynakes convert refs.bib --to bib --key Newton1687,Euler1748 --json
pynakes convert refs.bib --to ris --where 'group "Reviewed"' --out reviewed.ris
```

Export never edits the source. `--to bib` exports the existing dialect rather
than converting it. It includes transitive entry references (including
`crossref` and `xdata`), all string definitions and preambles, the
bibliography's metadata, and retained comments. Missing and ambiguous
dependencies are reported. This is not a scrubbed public copy: review private
fields and metadata before sharing, or use [`scrub`](#scrub). Interchange
targets export only the selected entries, resolving their inherited fields
against the full source bibliography. No selection means all entries.
Selectors are refused on imports and in-place dialect conversions.

With `--json` and no `--out`, `content` is ready for the clipboard. With
`--out`, `--dry-run --diff` previews the destination; existing destinations need
`--force`. `selected_entries` counts the physical selected entries,
`entry_count` counts exported entries, and `dependency_keys` explains native
export additions. Duplicate keys remain physical entries; a key selector
includes every matching instance.

## capabilities

Print the machine-readable description of the command surface: a compact
index by default, details with `--command` or `--section`. See
[Discover the command surface](llm-integration.md#discover-the-command-surface).

## search

Search entries without modifying the bibliography.

Terms are ANDed. A bare `OR` between terms makes them alternatives, and it
binds tighter than the AND: `"optics Newton OR Huygens"` finds entries about
optics by either author. Lower-case `or` is an ordinary word. Quoted phrases
stay together. `field:term` scopes a term to a field; plain terms search the
key, type, and stored fields.

`--fuzzy` also accepts near-misses — misspellings and inflections — by
normalized similarity, so a half-remembered title can still find its entry.

Results are ranked by match strength (key > title > author > other fields >
groups/abstract, then by score) with ties in file order; `--no-rank` restores
plain file order. With `--json` each result explains itself: `matched_fields`
names the fields that matched and `matches` lists one entry per hit with its
`field`, `term`, `kind` (`exact` or `fuzzy`), `score`, and the matching
`excerpt`. The result's `score` is the weakest term score (for `OR`
alternatives, the stronger one), and `where_parsed` echoes the parsed selector.

Which entries are searched is a separate question from what matches: `--where`
answers it with the shared [selector grammar](#selecting-entries-where),
covering date ranges and missing-field queries without search-specific flags.

Two more options shape a search independently. `--in title,abstract` looks for
the terms only in those stored fields (the citation key and entry type stay
searchable); `--select title,year` returns only those fields for each match,
listing absent ones under `missing_fields`. `--in title --select abstract`
matches titles and returns abstracts.

`--abstract` prints a one-line abstract excerpt under each hit, so a
result list can be triaged without a second command; a result with no stored
abstract says `(no abstract)`. The excerpt is for reading — `--json` always
carries the full abstract, including under `--in` or `--select`, and
reporting the abstract never widens what the query matches.

For the promising keys, `ref show --key k1,k2,…` prints the summarized
entries; a single `ref show <key>` prints one in full.

`--limit`, `--cursor` and `--max-chars` page and cut the results as for
`ref show`; see [Bounded reads](llm-integration.md#bounded-reads).

## query

Save a selection you keep reusing, and run it later against the entries as
they are then:

```bash
pynakes query set refs.bib to-read 'abstract exists and not group "Read"'
pynakes ref show refs.bib --where 'query "to-read"' --select title,abstract --limit 10
pynakes fields append refs.bib keywords queued --where 'query "to-read" and year < 1900'
pynakes query list refs.bib
pynakes query remove refs.bib to-read
```

A saved query is one `query-<name>` line in `pynakes-meta` holding a
[`--where`](#selecting-entries-where) expression; the bibliography stores the
query, never its result. `query "name"` is a predicate of the `--where` grammar,
so every command that selects entries runs it, and a saved expression may itself
refer to other saved queries. `ref show --where` returns the matches in file
order with the same options as `ref show --key`.

## biblink

Bibliography links declare that a bibliography draws on another, typically a
manuscript's bibliography (the child) and the master bibliography it is taken
from (the parent), and check that it still does:

```bash
pynakes init master.bib
pynakes biblink add refs.bib master.bib --dry-run --diff
pynakes biblink add refs.bib master.bib
pynakes biblink list master.bib
pynakes biblink check refs.bib
pynakes biblink sync refs.bib --dry-run --diff
pynakes biblink remove refs.bib master.bib
```

`biblink add FILE PARENT` writes the link into both files, each naming the other
relative to its own folder, in `biblink-parents` and `biblink-children`. One
preview covers both files, `--expect-sha256` and `--expect-other-sha256` guard
each, and both are written or neither. A bibliography may have several parents
and several children, and be the child of one file and the parent of another.

The link carries a constraint. `field-subset` (the default) requires every
citation key of the child to exist in the parent with the parent's entry type
and, for every field the child has, the parent's value; fields only the parent
has may be left out. `key-subset` requires only the keys. Values are compared
after `@string` and `#` expansion, without outer delimiters and with
whitespace collapsed; inner braces count, since they protect capitalization.
The child's own fields are compared with the parent's fields after `crossref`
and `xdata` inheritance, because a copy often flattens a cross-reference.
Fields that record a bibliography's own bookkeeping (`groups`, `file`, JabRef's
`owner`, `timestamp` and similar) are not compared.

`biblink check` reads only the links the named file declares, one step. It
reports a link the other end does not declare back, or declares with a
different constraint or flow; child keys missing from the parent; keys that
appear more than once in either file, which it does not guess between; and,
under `field-subset`, type and field drift. A link whose other file cannot be
read is reported incomplete, never as holding. `--strict` exits 1 when a link
does not hold.

The link also records a flow (`down`, `up`, `both` or `none`, default `down`):
which way a sync may move values. Declaring a link never copies anything.

`biblink sync` repairs the drift `biblink check` reports, one step and one
direction per run. `--direction down` (the default) copies the parent's value
into each drifted field of the child, and the parent's entry type; `--direction
up` copies the child's values into the parent. A link is followed only when
its flow allows the direction and it is `field-subset`; `--parents` or
`--children` narrows the run to those links of FILE. A sync never adds,
removes or renames entries, going down never deletes a field only the child
has, and going up leaves fields the parent inherits through `crossref` or
`xdata`. When two links would set one field to different values, such as two
parents that disagree, the field is reported under `conflicts` and left alone.
Every file a run writes is in one preview and is written all or none; pass
each other file's `source_sha256` back with `--expect-linked-sha256 PATH=SHA`.

## analyze

Describe what a bibliography holds and how complete its records are:

```bash
pynakes analyze refs.bib
pynakes analyze refs.bib --section identifiers --section lint --json
```

The report counts entries and duplicate keys, entry types, years, the most
frequent authors and venues (`--top`, default 10), identifier and field
coverage, groups, `lint` findings, and linked-file and Pinax materials. It is
offline and descriptive: each section composes an existing report, so the
`lint` section matches `lint` and every count can be traced to the entries
behind it. The `coauthors` section summarizes the co-author network below;
`--max-authors` sets its author-list limit.

## coauthors

Map who has written with whom in a bibliography, or in a slice of it:

```bash
pynakes coauthors refs.bib
pynakes coauthors refs.bib --where 'year >= 1700' --json
pynakes coauthors refs.bib --focus 'Isaac Newton' --to markdown --out newton.md
pynakes coauthors refs.bib --to graphml --out network.graphml
```

The report lists every **author** (entries, distinct collaborators, years,
and the spellings that normalized to them), every **pair** of people listed
together on at least one entry (shared entries, first and last year, citation
keys), and the **components**: groups linked by chains of shared entries.
People are compared exactly as `analyze`'s `authors` section compares them —
`Max Born` and `Born, Max` are one person — so the two reconcile. Only the
`author` field is read.

- **Name variants are evidence, not merges.** `Born, M.` and `Born, Max` stay
  two authors. Pairs that may be one person are listed under `variants`, with
  reasons (`spelling` for TeX accents, diacritics or case; `initials`;
  `extra_given_names`; `given_missing`; `family_split`; `same_orcid`) and the
  evidence against (`co_listed` when both appear on one entry,
  `different_orcid`). Correct the records if they are one person.
- **ORCID iDs** are read from the BibLaTeX named annotation
  `author+an:orcid = {1="0000-0002-1825-0097"; 3="..."}`, numbered by
  position in the author list. Multiple iDs attached to the same normalized
  name produce a `conflicting_author_orcids` warning, with the annotated
  entry keys and their zero-based positions in the selected entries
  (`selection_index`, distinguishing duplicate keys). The name remains one
  node: inspect the records to distinguish homonyms from annotation errors.
- **Ego view.** `--focus NAME` keeps that person, everyone who shares an entry
  with them, and the pairs among all of these — who among your co-authors has
  worked together. Repeat it to treat several names as one view, such as two
  spellings of yourself; a `focus_variants` warning names spellings you left
  out. Components in this view leave the focus names out. A name no entry
  lists is refused with the similar names as `candidates`.
  Entry totals and each author's counts and years cover the **whole selected
  bibliography**. `authors` and `pairs` describe the visible graph;
  `visible_collaborators` counts an author's neighbours in that graph, while
  `collaborators` counts all their neighbours in the selection. Component
  and isolated-author counts exclude the focus names: an isolated collaborator
  here can still be connected to the focus person. Component entry counts
  include selected linked entries incident to their members, including entries
  with the focus person or people outside the visible graph. The JSON `scope`
  object records these distinctions explicitly.
- **Time slices** use the shared [`--where`](#selecting-entries-where)
  selector: `--where 'year >= 2020'`.
- **`others`** (or `et al.`) truncates a list; only the listed authors are
  linked, and `entries.with_others` counts such entries.
- **Large author lists.** An entry listing more than `--max-authors` people
  (default 100; `0` for no limit; stored as `coauthors-max-authors`) counts its
  authors but adds no pairs and joins no components; it is listed under
  `unlinked_keys` with a `large_author_lists` warning.
- **Documents.** `--to json` writes the network document (schema
  `pynakes.coauthors/1`, with a `source` record of the file, its digest and the
  selection), `--to graphml` an undirected graph for Gephi, Cytoscape or
  networkx (edge `weight` is the number of shared entries), and
  `--to markdown` a report with one table per list. Without `--out` the
  document goes to stdout; `--out` refuses an existing file without `--force`
  and previews with `--dry-run`/`--diff`.
  JSON documents retain `warnings` alongside the author limit and excluded
  keys. GraphML carries a graph-level `context` string containing JSON with
  the schema, source, scope, summary, entry counts, focus, limit, exclusions
  and warnings. Markdown labels the scopes and includes warnings, exclusions,
  the source digest and citation keys for each candidate spelling.

### Review and correct a name variant

Start with `pynakes coauthors refs.bib --to markdown --out review.md`.
The candidate table names the affected keys, reasons and evidence against a
match. Check the underlying references before deciding that the names denote
one person; initials alone are not sufficient evidence. A repeated `--focus`
combines views but does not resolve identity.

This walkthrough adds two invented entries to demonstrate the correction.
Suppose review has confirmed that `Example, A.` is Alice Example:

```bash
pynakes ref add refs.bib Example1900 --type article --field 'author=Example, A. and Colleague, Beatrice' --field 'title=An invented example' --field year=1900
pynakes ref add refs.bib Example1901 --type article --field 'author=Example, Alice and Colleague, Beatrice' --field 'title=Another invented example' --field year=1901
pynakes coauthors refs.bib --key Example1900,Example1901
pynakes ref show refs.bib Example1900 --select author,title,year --json
pynakes fields set refs.bib author 'Example, Alice and Colleague, Beatrice' --key Example1900 --dry-run --diff
pynakes fields set refs.bib author 'Example, Alice and Colleague, Beatrice' --key Example1900
pynakes coauthors refs.bib --focus 'Example, Alice'
```

`fields set` replaces the whole selected author field. Preserve every other
author and their order so positional annotations still apply. Review entries
individually when their author lists differ. A key selector can match duplicate
keys; resolve that ambiguity before applying a key-based correction. These
edits use the normal surgical editing path and leave unrelated text intact.
If identical names denote different people and the records offer no justified
way to distinguish them, retain the conflict warning rather than inventing a
name correction.

## dedupe

Detect and conservatively merge duplicate works.

`check` reports each cluster with the identity that matched it and the keys in
it. `merge` folds every cluster into its first entry; `--key` narrows it to the
clusters containing the named keys, which is the shape the decision usually has
— you look at one pair, decide they are the same work, and resolve that one
without accepting every other merge the file invites. The selector is the shared
[`--key`](#selecting-by-citation-key), so it is comma-separated and repeatable.
A key belonging to no cluster is an error rather than a silent no-op.

`merge` exits with code `2` when field values disagree and cannot be safely
resolved. In a pinax, `merge` also moves the duplicate entries'
materials and provenance onto the surviving key when the survivor has no
material of the same kind; an existing survivor material is reported as a
conflict rather than overwritten.

## verify / enrich

Integrity and enrichment commands never use the network unless `--online` is
passed, and never write a cache to disk unless `--cache-file` is passed. Within
a single run, provider responses are reused from memory — the same DOI is looked
up once no matter how many entries carry it — and discarded when the command
exits. Pass `--cache-file PATH` to keep them for later runs; see
[Caching provider responses](#caching-provider-responses).

`--key` and `--where` limit `verify` and `enrich` to the selected entries of one
bibliography, so a lookup for a few references never queries a provider for the
rest of it.

`verify --strict` exits with code `1` when warnings or errors are reported.

An `--online` pass looks up entries concurrently — `-j/--concurrency N`
(default 8) controls how many provider lookups run at once. Output is
identical at any concurrency: reports, applied field updates, and the
progress bar all follow the bibliography's own entry order, not fetch completion
order.

### Caching provider responses

Nothing is cached to disk unless you ask for it. Every command that can go
online — `verify`, `enrich`, `ref compare`, `ref lookup`, `ref import`,
`ref add --fetch`, `asset fetch` — accepts `--cache-file PATH`, and only that
flag creates a cache. Without it, provider responses are not persisted.
Modifying online commands can still write bibliography updates and downloaded
materials.

The cache is one file: newline-delimited JSON, one record per provider response,
identifiers in plain text so it stays readable and greppable. A single
`.gitignore` line covers it and `rm` removes it — a missing cache only costs
refetches, so there is nothing to manage and no command to learn.

No record ever expires. Provider metadata does change, which is why
`verify --online` exists at all, so treat a cache as a snapshot you chose to
keep: delete it when you want a genuinely fresh comparison.

## Next Steps

- [Examples](../examples/index.md)
- [Architecture](architecture.md)
- [API Reference](../api/index.md)
