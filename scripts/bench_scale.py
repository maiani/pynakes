#!/usr/bin/env python3
"""Time pynakes on a large synthetic library, to find and watch quadratic paths.

Developer-only. The default suite measures parsing, writing, checks and analysis.
The reads suite separates fresh CLI processes from open Library and backend
calls. The sequence suite compares three ways of reading 100 keys. Timings are
observations. Trace peak Python allocations separately for in-process steps.

The library is generated deterministically from the entry index: invented
authors and titles, every common entry type, ``@string`` macros, braced and
quoted values, and comments between entries, so it exercises the same parser
paths a real library does without being derived from one.

Usage:
    python scripts/bench_scale.py                 # 1,000 / 5,000 / 20,000 entries
    python scripts/bench_scale.py 8000 --only parse
    python scripts/bench_scale.py 10000 --suite reads --warmup 1 --repeat 20 --out reads.json
    python scripts/bench_scale.py 1000 --suite sequence   # starts 101 CLI processes
    python scripts/bench_scale.py 100 1000 --shape dense --only coauthors --out dense.json
"""

import argparse
import hashlib
import json
import math
import os
import platform
import statistics
import subprocess
import sys
import tempfile
import time
import tracemalloc
from collections.abc import Callable
from functools import partial
from pathlib import Path

from typer.testing import CliRunner

from pynakes.bibtex_parser import parse_bib
from pynakes.bibtex_writer import write_bib
from pynakes.cli import app
from pynakes.cli.commands._reference import unique_entries
from pynakes.engine import Bibliography
from pynakes.entry_reader import EntryReader
from pynakes.library import Library
from pynakes.library_backend import BibTeXLibraryBackend

SURNAMES = ["Ashby", "Brandt", "Castell", "Dorn", "Elling", "Farrow", "Gisler", "Hale"]
GIVEN = ["Ada", "Bruno", "Clara", "Dmitri", "Elena", "Felix", "Greta", "Hugo"]
TYPES = ["article", "inproceedings", "book", "misc", "phdthesis", "techreport"]
WORDS = ["Notes", "on", "the", "Theory", "of", "Lattice", "Waves", "in", "Ordered", "Media"]


def entry(index: int) -> str:
    """Return the text of entry ``index``; the same index always gives the same text."""
    kind = TYPES[index % len(TYPES)]
    authors = " and ".join(
        f"{SURNAMES[(index + n) % len(SURNAMES)]}, {GIVEN[(index * 3 + n) % len(GIVEN)]}"
        for n in range(1 + index % 4)
    )
    title = " ".join(WORDS[(index + n) % len(WORDS)] for n in range(4 + index % 6))
    lines = [
        f"@{kind}{{Key{index:06d},",
        f"  author = {{{authors}}},",
        f"  title = {{{{{title}}} for {{DNA}} Models}},",
        f"  year = {1900 + index % 125},",
    ]
    if kind == "article":
        lines.append("  journal = jphys,")
        lines.append(f'  pages = "{index % 900 + 1}--{index % 900 + 9}",')
    if index % 5 == 0:
        lines.append(f"  doi = {{10.5555/bench.{index}}},")
    if index % 7 == 0:
        lines.append(f"  abstract = {{{' '.join(WORDS * 12)}}},")
    lines.append("}")
    text = "\n".join(lines) + "\n"
    if index % 50 == 0:
        text = f"% Section {index // 50}\n" + text
    return text


def library(count: int, shape: str = "mixed") -> str:
    """Return a mixed library, unrelated names, or one dense surname block."""
    if shape != "mixed":
        rows = []
        for i in range(count):
            family = "Example" if shape == "dense" else f"Family{i}"
            # Many distinct names in one surname block exercise candidate comparisons.
            rows.append(
                f"@article{{Key{i:06d}, author={{{family}, Given{i} and Peer{i}, Ada}}, "
                f"title={{Invented work {i}}}, year={{1900}}, abstract={{{'context ' * 80}}}}}"
            )
        return "\n".join(rows)
    head = '@string{jphys = "Journal of Invented Physics"}\n\n'
    return head + "\n".join(entry(index) for index in range(count))


DEFAULT = (
    "parse",
    "write",
    "lint",
    "format --check",
    "normalize",
    "bounded",
    "analyze",
    "coauthors",
)
READS = (
    "startup",
    "cli-get",
    "cli-batch",
    "batch-summary",
    "batch-fields",
    "parse",
    "open",
    "lookup",
    "search",
    "search-key",
    "backend-describe",
    "backend-get",
    "backend-scan",
)
SEQUENCE = ("cli-100", "cli-batch-100", "open-lookup-100")
SUITES = {"default": DEFAULT, "reads": READS, "sequence": SEQUENCE}


def timed(
    label: str, action: Callable[[], object], *, repeat: int, warmup: int, fresh: bool = False
) -> dict[str, object]:
    for _ in range(warmup):
        action()
    samples = []
    for _ in range(repeat):
        start = time.perf_counter_ns()
        action()
        samples.append(time.perf_counter_ns() - start)

    median = statistics.median(samples) / 1e9
    p95 = sorted(samples)[math.ceil(0.95 * repeat) - 1] / 1e9
    peak = None
    # Parent allocations would be misleading for a subprocess workload.
    if not fresh:
        tracemalloc.start()
        try:
            action()
            _, peak = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
    memory = "n/a" if peak is None else f"{peak / 1e6:.2f} MB"
    print(
        f"  {label:<18} {median * 1000:10.3f} ms  {p95 * 1000:10.3f} ms  {memory:>12}", flush=True
    )
    return {
        "operation": label,
        "fresh_process": fresh,
        "samples_ns": samples,
        "seconds": median,  # Retain the original single-sample field.
        "p95_seconds": p95,
        "peak_python_bytes": peak,
    }


def cli(*args: str, allowed: tuple[int, ...] = (0,)) -> Callable[[], object]:
    def run() -> None:
        result = CliRunner().invoke(app, list(args))
        if result.exit_code not in allowed:
            sys.exit(f"{' '.join(args)} failed:\n{result.output}")

    return run


def process(*args: str) -> None:
    """Include interpreter startup, command execution and draining the output."""
    subprocess.run([sys.executable, "-m", "pynakes", *args], stdout=subprocess.PIPE, check=True)


def batch_read(coll: Bibliography, keys: list[str], *, project: bool) -> list[dict[str, object]]:
    """Run ref show's key validation and record construction on an open bibliography."""
    entries = unique_entries(coll, keys, True, action="ref_show")
    reader = EntryReader(coll)
    select = ("title", "abstract") if project else None
    return [reader.record(entry, select=select) for entry in entries]


def held_read(label: str, lib: Library, key: str, term: str) -> Callable[[], object]:
    """Prepare a read of an existing snapshot, including any required handle."""
    if label == "lookup":
        return lambda: lib.lookup(key)
    if label == "search":
        return lambda: lib.search(term, search_in=["title"], limit=20)
    if label == "search-key":
        return lambda: lib.search(f"key:{key}", limit=20)
    backend = BibTeXLibraryBackend(lib)
    if label == "backend-describe":
        return backend.describe
    if label == "backend-scan":
        return lambda: backend.scan(limit=20)
    if label == "backend-get":
        ref = backend.scan(limit=1).items[0].ref
        return lambda: backend.get(ref)
    raise ValueError(f"Unknown operation: {label}")


def bench(
    count: int, operations: tuple[str, ...], shape: str, *, repeat: int, warmup: int
) -> list[dict[str, object]]:
    text = library(count, shape)
    data = text.encode("utf-8")
    fixture = {
        "entries": count,
        "shape": shape,
        "bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
    }
    records = []
    print(f"{count} entries, {len(data) / 1e6:.1f} MB ({shape})", flush=True)
    print(f"  {'operation':<18} {'median':>13}  {'p95':>13}  {'Python peak':>12}")
    with tempfile.TemporaryDirectory() as tmp:
        bib = Path(tmp) / "bench.bib"
        bib.write_bytes(data)
        path = str(bib)
        keys = [f"Key{i:06d}" for i in range(max(0, count - 100), count)]
        term = "Lattice" if shape == "mixed" else "Invented"

        def open_library() -> Library:
            lib = Library.from_files([bib])
            if lib.issues:
                raise RuntimeError(lib.issues)
            return lib

        def show(selected: list[str]) -> None:
            process(
                "ref",
                "show",
                path,
                "--key",
                ",".join(selected),
                "--select",
                "title,abstract",
                "--json",
            )

        def individual_reads() -> None:
            for key in keys:
                show([key])

        def open_and_read() -> None:
            lib = open_library()
            for key in keys:
                lib.lookup(key)

        fresh = {
            "startup": lambda: process("--version"),
            "cli-get": lambda: show(keys[-1:]),
            "cli-batch": lambda: show(keys[-20:]),
            "cli-100": individual_reads,
            "cli-batch-100": lambda: show(keys),
        }
        steps: dict[str, Callable[[], object]] = {
            **fresh,
            "parse": lambda: parse_bib(text),
            "write": lambda: write_bib(parse_bib(text)),
            "lint": cli("lint", path, "--json", allowed=(0, 1)),
            "format --check": cli("format", path, "--check", "--json", allowed=(0, 1)),
            "normalize": cli("normalize", path, "--dry-run", "--json"),
            "bounded": cli(
                "ref",
                "show",
                path,
                "--where",
                "year >= 1900",
                "--select",
                "title,abstract",
                "--limit",
                "20",
                "--max-chars",
                "100",
                "--json",
            ),
            "analyze": cli(
                "analyze", path, "--section", "authors", "--section", "coauthors", "--json"
            ),
            "coauthors": cli("coauthors", path, "--json"),
            "open": open_library,
            "open-lookup-100": open_and_read,
        }

        snapshot = None
        bibliography = None
        for label in operations:
            action = steps.get(label)
            if label in ("batch-summary", "batch-fields"):
                if bibliography is None:
                    bibliography = Bibliography.open(bib)
                action = partial(
                    batch_read, bibliography, keys[-20:], project=label == "batch-fields"
                )
            if action is None:
                if snapshot is None:
                    snapshot = open_library()
                action = held_read(label, snapshot, keys[-1], term)
            result = timed(label, action, repeat=repeat, warmup=warmup, fresh=label in fresh)
            records.append({**fixture, **result})
    return records


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("counts", nargs="*", type=int, default=[1000, 5000, 20000])
    select = parser.add_mutually_exclusive_group()
    select.add_argument("--suite", choices=SUITES, default="default")
    select.add_argument(
        "--only",
        action="append",
        choices=sorted(set(DEFAULT + READS + SEQUENCE)),
        help="Run only this step (repeatable)",
    )
    parser.add_argument("--repeat", type=int, default=1, help="Timed samples per operation")
    parser.add_argument("--warmup", type=int, default=0, help="Untimed calls before each operation")
    parser.add_argument("--revision", help="Engine revision being measured")
    parser.add_argument("--machine", help="Public hardware label for comparisons")
    parser.add_argument("--shape", choices=["mixed", "unrelated", "dense"], default="mixed")
    parser.add_argument("--out", type=Path, help="Write machine-readable measurements")
    args = parser.parse_args()
    operations = tuple(dict.fromkeys(args.only)) if args.only else SUITES[args.suite]
    if min(args.counts) <= 0 or args.repeat <= 0 or args.warmup < 0:
        parser.error("counts and repeat must be positive and warmup must be non-negative")
    if min(args.counts) < 100 and set(operations).intersection(SEQUENCE):
        parser.error("100-key operations require at least 100 entries")
    records = []
    for count in args.counts:
        records.extend(bench(count, operations, args.shape, repeat=args.repeat, warmup=args.warmup))
    if args.out:
        args.out.write_text(
            json.dumps(
                {
                    "revision": args.revision,
                    "benchmark_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                    "python": platform.python_version(),
                    "implementation": platform.python_implementation(),
                    "platform": platform.platform(),
                    "machine": args.machine or platform.machine(),
                    "logical_cpus": os.cpu_count(),
                    "repeat": args.repeat,
                    "warmup": args.warmup,
                    "latency": "seconds is the median, p95_seconds uses nearest rank",
                    "memory": "peak traced Python bytes in a separate pass, null for subprocesses",
                    "measurements": records,
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )


if __name__ == "__main__":
    main()
