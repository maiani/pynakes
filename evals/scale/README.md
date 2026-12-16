# Engine performance baselines

Use [bench_scale.py](../../scripts/bench_scale.py) in a development checkout
with an editable installation. Run one benchmark at a time on the same machine
and power profile. Let other CPU-intensive tasks finish first. The runner uses
invented bibliographies in a temporary directory and makes no network requests.

## Repeat the v0.11 baseline

From the repository root, set the machine label to describe your hardware.

```bash
PYTHONHASHSEED=0 taskset --cpu-list 6 python scripts/bench_scale.py 1000 10000 \
    --suite reads --warmup 1 --repeat 5 \
    --revision "$(git rev-parse HEAD)" --machine "i7-13700H, 16 GB, CPU 6" \
    --out reads.json
```

The Linux reference run uses `taskset` to keep the process and its children on
one logical CPU. Adapt or omit that prefix on other machines.

Compare runs by operation, fixture hash, interpreter, hardware and sampling
settings. Supply the revision of the engine under test, including a local
suffix for uncommitted changes. The script records its own hash separately.
Use the same script on both revisions when evaluating a change.

Each operation gets its own untimed warmup. The JSON retains wall-clock
samples in nanoseconds, their median in `seconds` and the nearest-rank p95
in `p95_seconds`. With five samples the reported p95 is the slowest sample.
Use at least 20 for a closer look at the tail. For instance, isolate the
native backend before and after a freshness check change with
`--only backend-describe --only backend-get --only backend-scan --repeat 20`
in place of `--suite reads --repeat 5`.

## What each operation measures

- `startup` runs `python -m pynakes --version` in a fresh process. This
  includes process shutdown and serves as a proxy for startup. `cli-get`
  and `cli-batch` run `ref show --key` for the last key and the last 20 keys
  respectively, projecting title and abstract. All three include output
  capture. The operating system's file cache can stay warm.
- `parse` uses the generated string. `open` loads a new Library from disk.
  The remaining reads use an already open Library.
- `lookup` retrieves the last key directly. `search-key` uses the ranked
  search grammar for that key. `search` returns the first 20 title matches
  for “Lattice” in mixed fixtures or “Invented” in the other shapes.
- `backend-describe` includes the native read adapter's revision check.
  `backend-get` reads one occurrence using a handle obtained before timing.
  `backend-scan` reads the first page of 20. Both include revision checks.
- Peak Python bytes come from a separate pass under `tracemalloc` after the
  timing loop. They exclude existing snapshots and do not measure total RSS.
  Subprocess rows use `null` because parent tracing misses child allocations.

For a separate comparison, `--suite sequence` reads the last 100 keys using
100 CLI invocations, one CLI batch and 100 direct lookups including a single
Library open. The Python path omits CLI projection and JSON serialization.
This measures the current in-memory API before the planned session interface.
Omit `--suite` to run the original parsing, writing, checks and analysis suite.

## Initial measurements

[Raw samples](reads-9d56d6a.json) for engine revision `9d56d6a` on Linux,
CPython 3.13.18, Typer 0.29.3, Click 8.5.1 and Rich 15.0.0. The table shows
medians in milliseconds. Use these as a starting point for paired comparisons
on the same machine. System load varied during development, so small
differences between runs are inconclusive.

| Operation | 1,000 entries | 10,000 entries |
| --- | ---: | ---: |
| `startup` | 357.887 | 277.410 |
| `cli-get` | 488.008 | 1682.245 |
| `cli-batch` | 497.240 | 1662.062 |
| `parse` | 149.443 | 1272.977 |
| `open` | 137.740 | 1250.774 |
| `lookup` | 0.037 | 0.347 |
| `search` | 5.221 | 53.332 |
| `search-key` | 0.721 | 5.108 |
| `backend-describe` | 136.643 | 1290.785 |
| `backend-get` | 233.630 | 2256.143 |
| `backend-scan` | 190.109 | 2155.828 |

## Import and CLI startup comparison

The table compares `53fa55d` with the lazy imports change on top of it. Each
cell shows median / nearest-rank p95 in milliseconds for 11 fresh processes
after one warmup, including shutdown and output capture. With 11 samples the
p95 is the slowest run. Both runs used CPython 3.13.18, the same locked
dependencies, Linux on CPU 6 of the i7-13700H and `PYTHONHASHSEED=0`.

| Python invocation | Before | After |
| --- | ---: | ---: |
| `-c 'import pynakes'` | 195.9 / 203.6 | 21.6 / 22.8 |
| `-c 'from pynakes import BibEntry'` | 181.5 / 198.4 | 43.2 / 46.4 |
| `-m pynakes --version` | 396.8 / 417.2 | 296.5 / 317.1 |
| `-m pynakes ref show FILE Example --json` | 470.1 / 512.5 | 336.9 / 405.7 |

The file contained one line, `@article{Example, title={Example}, year={1900}}`.
The startup proxy still exceeds the 100 ms goal. A separate
`python -X importtime -m pynakes --version` trace showed that CLI assembly
still loads the engine through the capabilities catalogue and other commands.

## Native backend reads

The [before](backend-9a4bf21.json) and
[after](backend-9a4bf21-native-reads.json) samples compare `9a4bf21` with the
native read changes on top of it. To repeat the comparison, replace
`--suite reads` in the baseline command with
`--only backend-describe --only backend-get --only backend-scan`.
The fixture hashes, benchmark script and interpreter match across runs.
Each operation had one warmup and five timed samples. The nearest-rank p95
is the slowest sample.

| 10,000 mixed entries | Before median / p95 (ms) | After median / p95 (ms) |
| --- | ---: | ---: |
| Describe the source | 1519.814 / 1582.633 | 3.890 / 4.736 |
| Read one occurrence | 2274.465 / 2314.078 | 3.303 / 4.275 |
| Read the first 20 occurrences | 2178.948 / 2331.029 | 5.762 / 5.914 |

Peak additional Python allocations fell from 26.52 MB to 0.27 MB for each
operation. The Library was already open and the file cache warm. Revision
checks still hash the full 2.7 MB file. They reuse its parsed entries, and
the adapter builds only the requested citation records. Initial parsing and
the cost of reading a cold file are outside this comparison.

## Exact key lookup

The [before](lookup-bddda63.json) and
[after](lookup-bddda63-key-positions.json) samples compare `bddda63` with
the position index on the same machine and fixtures. Each lookup returns
the last key in a single open member. Repeat the baseline command with
`10000 100000 --only lookup --warmup 2 --repeat 25` in place of the counts,
suite and sampling options.

| Mixed entries | Before median / p95 (µs) | After median / p95 (µs) |
| --- | ---: | ---: |
| 10,000 | 455.201 / 739.907 | 3.769 / 7.391 |
| 100,000 | 4945.116 / 5887.333 | 2.358 / 2.773 |

With warm indexes, lookup checks each loaded member and materializes only
the requested hits. The 100,000-entry median meets the 1 ms goal for this
fixture. The difference between the two warm lookup times is too small to
infer how latency scales.

In a separate 10,000-entry run with one warmup and five samples, median
Library open time went from 1.468 s to 1.500 s and peak traced allocations
from 26.52 MB to 25.96 MB. The parser maintains the index during loading.
