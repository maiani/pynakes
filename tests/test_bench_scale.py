"""Check the developer benchmark's workloads and reporting without latency thresholds."""

import hashlib
import importlib.util
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "bench_scale.py"
if not SCRIPT.is_file():
    pytest.skip("Developer benchmarks are excluded from the sdist", allow_module_level=True)

spec = importlib.util.spec_from_file_location("bench_scale", SCRIPT)
assert spec is not None and spec.loader is not None
bench = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bench)


def test_latency_excludes_warmup_and_allocation_pass(monkeypatch):
    # Reversed samples distinguish nearest rank from the last sample or the maximum.
    times = iter(t for elapsed in range(20, 0, -1) for t in (0, elapsed))
    monkeypatch.setattr(bench, "time", SimpleNamespace(perf_counter_ns=lambda: next(times)))
    calls = []
    result = bench.timed("example", lambda: calls.append(1), repeat=20, warmup=2)
    assert len(calls) == 23
    assert result["samples_ns"] == list(range(20, 0, -1))
    assert result["seconds"] == 10.5e-9
    assert result["p95_seconds"] == 19e-9
    assert result["peak_python_bytes"] is not None


def test_reads_report_and_process_boundaries(tmp_path, monkeypatch):
    out = tmp_path / "report.json"
    monkeypatch.setattr(
        sys, "argv", [str(SCRIPT), "25", "--suite", "reads", "--repeat", "2", "--out", str(out)]
    )
    commands = []
    monkeypatch.setattr(bench, "process", lambda *args: commands.append(args))
    bench.main()
    report = json.loads(out.read_text(encoding="utf-8"))
    rows = {row["operation"]: row for row in report["measurements"]}
    assert list(rows) == list(bench.READS)
    assert len(commands) == 6
    assert commands[0] == ("--version",)
    assert commands[2][4] == "Key000024"
    assert len(commands[4][4].split(",")) == 20
    digest = hashlib.sha256(bench.library(25).encode()).hexdigest()
    for name, row in rows.items():
        assert row["sha256"] == digest
        assert len(row["samples_ns"]) == 2
        fresh = name in {"startup", "cli-get", "cli-batch"}
        assert row["fresh_process"] is fresh
        assert (row["peak_python_bytes"] is None) is fresh


def test_sequence_reads_the_same_keys_in_both_cli_modes(monkeypatch):
    commands = []
    monkeypatch.setattr(bench, "process", lambda *args: commands.append(args))
    bench.bench(110, bench.SEQUENCE, "dense", repeat=1, warmup=0)
    assert len(commands) == 101
    assert [args[4] for args in commands[:-1]] == commands[-1][4].split(",")
    assert commands[0][4] == "Key000010"


def test_held_reads_exercise_single_hits_and_bounded_pages(tmp_path):
    bib = tmp_path / "bench.bib"
    bib.write_text(bench.library(100), encoding="utf-8")
    library = bench.Library.from_files([bib])

    def run(label):
        return bench.held_read(label, library, "Key000099", "Lattice")()

    assert run("lookup").total == run("search-key").total == 1
    search = run("search")
    assert len(search.results) == 20 < search.total
    page = run("backend-scan")
    assert len(page.items) == 20 < page.source_total
    assert run("backend-get").ref == page.items[0].ref


@pytest.mark.parametrize(
    "args", [["--repeat", "0"], ["--warmup", "-1"], ["99", "--suite", "sequence"]]
)
def test_invalid_workload_is_rejected(monkeypatch, args):
    monkeypatch.setattr(sys, "argv", [str(SCRIPT), *args])
    with pytest.raises(SystemExit) as exc:
        bench.main()
    assert exc.value.code == 2


def test_batch_reads_project_requested_keys_without_enumerating_the_library(monkeypatch):
    coll = bench.Bibliography.from_text(bench.library(100))
    keys = ["Key000099", "Key000000"]
    assert keys[0] in coll.entries

    def unexpected_scan():
        pytest.fail("A warm key read should use the existing index")

    monkeypatch.setattr(coll.entries, "values", unexpected_scan)
    summaries = bench.batch_read(coll, keys, project=False)
    assert [row["key"] for row in summaries] == keys
    assert "summary" in summaries[0]
    projected = bench.batch_read(coll, keys, project=True)
    assert list(projected[0]["fields"]) == ["title", "abstract"]
    assert projected[0]["missing_fields"] == ["abstract"]
    assert projected[1]["missing_fields"] == []
