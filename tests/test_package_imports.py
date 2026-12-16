"""Public imports and backend isolation survive the package reorganization."""

import importlib
import subprocess
import sys

import pytest


def _run_python(code: str, *args: str) -> None:
    result = subprocess.run([sys.executable, "-c", code, *args], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr


def test_public_api_only_loads_requested_modules():
    code = """
import sys
import pynakes
assert set(pynakes.__all__) <= set(dir(pynakes))
assert 'pynakes.model' not in sys.modules
assert 'pynakes._version' not in sys.modules
from pynakes import BibEntry, __version__
assert BibEntry is vars(pynakes)['BibEntry']
assert __version__ == pynakes.__version__
assert 'pynakes.engine' not in sys.modules
assert 'pynakes.library' not in sys.modules
assert 'pynakes.fetch' not in sys.modules
assert not hasattr(pynakes, 'unknown_operation')
from pynakes import *
for name in pynakes.__all__:
    assert globals()[name] is getattr(pynakes, name)
"""
    _run_python(code)


def test_engine_loads_only_requested_operations():
    _run_python(
        """
import sys
from pynakes import Bibliography
coll = Bibliography.from_text("@misc{Example, title={Example}}")
assert not coll.duplicate_keys()
assert "pynakes.fields" not in sys.modules
assert "pynakes.keys" not in sys.modules
assert "pynakes.lint._checks" not in sys.modules
assert "pynakes.integrity" not in sys.modules
assert coll.set_field("year", "1900") == 1
assert "pynakes.fields" in sys.modules
assert "pynakes.integrity" not in sys.modules
coll.verify()
assert "pynakes.integrity" in sys.modules
"""
    )


def test_deferred_engine_reports_resolve_at_runtime():
    _run_python(
        """
import sys
from typing import get_type_hints
from pynakes import Bibliography
assert "pynakes.integrity" not in sys.modules
report = get_type_hints(Bibliography.verify)["return"]
from pynakes.integrity import VerifyReport
assert report is VerifyReport
assert "pynakes.normalize" not in sys.modules
from pynakes import convert, dedupe, normalize, scrub
from pynakes.lint import LintIssue
for method, expected in (
    (Bibliography.convert, convert.ConvertResult),
    (Bibliography.dedupe_check, list[dedupe.DuplicateCluster]),
    (Bibliography.lint, list[LintIssue]),
    (Bibliography.normalize, normalize.NormalizeResult),
    (Bibliography.scrub, scrub.ScrubReport),
):
    assert get_type_hints(method)["return"] == expected
"""
    )


def test_provider_exports_load_independently():
    code = """
import sys
from pynakes.providers import metadata
assert set(metadata.__all__) <= set(dir(metadata))
assert 'pynakes.providers.metadata.crossref' not in sys.modules
from pynakes.providers.metadata import crossref
assert metadata.crossref is crossref
assert 'pynakes.providers.metadata.dblp' not in sys.modules
assert not hasattr(metadata, 'unknown_provider')
for name in metadata.__all__:
    assert getattr(metadata, name).__name__ == 'pynakes.providers.metadata.' + name
"""
    _run_python(code)


def test_cli_defers_zotero_and_http_client_until_requested(tmp_path):
    bib = tmp_path / "example.bib"
    bib.write_text("@misc{Example, title={Example}}\n", encoding="utf-8")
    code = """
import sys
from pynakes.cli import app
from typer.testing import CliRunner
runner = CliRunner()
result = runner.invoke(app, ['ref', 'show', sys.argv[1], 'Example', '--json'])
assert result.exit_code == 0, result.output
assert 'pynakes.cli.commands._zotero_selection' not in sys.modules
assert 'pynakes.library.backends.zotero' not in sys.modules
assert 'httpx' not in sys.modules
# Port zero exercises the real factory and fails validation before any I/O.
result = runner.invoke(app, ['zotero', 'status', '--port', '0', '--json'])
assert result.exit_code == 1 and 'Invalid loopback port' in result.output, result.output
assert 'pynakes.library.backends.zotero' in sys.modules
"""
    _run_python(code, str(bib))


@pytest.mark.parametrize(
    "modules",
    [
        ["pynakes.metadata.schema", "pynakes.keys", "pynakes.lint"],
        ["pynakes.pdf_import", "pynakes.engine", "pynakes.library", "pynakes.analysis"],
        ["pynakes.filestore", "pynakes.project_selection", "pynakes.zotero"],
        ["pynakes.fetch.progress", "pynakes.fetch", "pynakes.cli._common", "pynakes.cli"],
    ],
)
def test_public_imports_in_fresh_processes(modules):
    code = f"""
import importlib
for name in {modules!r}:
    importlib.import_module(name)
from pynakes import Bibliography
from pynakes.lint import lint
bib = Bibliography.from_text('@misc{{Example, title={{Example}}}}\\n')
assert lint(bib.lib) == []
assert bib.preview() == '@misc{{Example, title={{Example}}}}\\n'
"""
    _run_python(code)


def test_read_contracts_do_not_import_backend_implementations():
    code = """
import sys
from pynakes.library.backends import base
assert 'pynakes.library.backends.bibtex' not in sys.modules
assert 'pynakes.library.backends.zotero' not in sys.modules
from pynakes.library.backends.zotero import ZoteroLibraryBackend
assert 'pynakes.library.backends.bibtex' not in sys.modules
from pynakes import library_backend, zotero
from pynakes.library.backends.bibtex import BibTeXLibraryBackend
assert library_backend.BibTeXLibraryBackend is BibTeXLibraryBackend
assert zotero.ZoteroLibraryBackend is ZoteroLibraryBackend
for name in library_backend.__all__:
    if name != 'BibTeXLibraryBackend':
        assert getattr(library_backend, name) is getattr(base, name)
"""
    _run_python(code)


def test_lint_exports_remain_discoverable():
    public = importlib.import_module("pynakes.lint")
    checks = importlib.import_module("pynakes.lint._checks")
    assert public.__all__ == checks.__all__
    assert set(public.__all__) <= set(dir(public))
    for name in public.__all__:
        assert getattr(public, name) is getattr(checks, name)
    with pytest.raises(AttributeError):
        getattr(public, "unknown_lint_operation")


def test_cli_infrastructure_does_not_assemble_the_application():
    code = """
import sys
from pynakes.cli import _errors, _files, _schema
assert 'pynakes.cli._app' not in sys.modules
assert 'pynakes.cli.commands.fetch' not in sys.modules
from pynakes.cli import app
from typer.testing import CliRunner
result = CliRunner().invoke(app, ['--version'])
assert result.exit_code == 0, result.output
"""
    _run_python(code)


def test_cli_completion_and_usage_errors_without_standalone_click(tmp_path):
    bib = tmp_path / "example.bib"
    bib.write_text("@misc{Euler1748, title={Introductio}}\n", encoding="utf-8")
    _run_python(
        """
import json, sys
# Documentation tools may have installed Click in the development environment.
sys.modules["click"] = None
from typer import main
from typer.testing import CliRunner
from pynakes.cli import app

root = main.get_command(app)
def complete(args, prefix):
    with root.make_context("pynakes", args, resilient_parsing=True) as ctx:
        return [item.value for item in root.shell_complete(ctx, prefix)]

assert "search" in complete([], "sea")
assert "--select" in complete(["ref", "show"], "--sel")
assert complete(["ref", "show", sys.argv[1]], "Eu") == ["Euler1748"]
result = CliRunner().invoke(app, ["ref", "show", "--json", "--unknown"])
assert result.exit_code == 1, result.output
assert json.loads(result.output)["error"] == "UsageError"
""",
        str(bib),
    )


def test_fetch_progress_compatibility_exports():
    from pynakes import fetch_progress
    from pynakes.fetch import progress

    for name in fetch_progress.__all__:
        assert getattr(fetch_progress, name) is getattr(progress, name)


def test_version_lookup_is_shared_and_lazy(monkeypatch):
    from importlib import metadata

    from pynakes import _version
    from pynakes.providers._http import user_agent

    _version.package_version.cache_clear()
    seen = []

    def version(name):
        seen.append(name)
        return "1.2.3"

    monkeypatch.setattr(metadata, "version", version)
    try:
        assert _version.package_version() == "1.2.3"
        assert user_agent().startswith("pynakes/1.2.3 ")
        assert seen == ["pynakes"]
        _version.package_version.cache_clear()

        def missing(name):
            raise metadata.PackageNotFoundError(name)

        monkeypatch.setattr(metadata, "version", missing)
        assert _version.package_version() == "0.0.0+unknown"
    finally:
        _version.package_version.cache_clear()


@pytest.mark.parametrize("flag", ["--version", "-V"])
def test_console_version_skips_command_imports(flag):
    _run_python(
        """
import contextlib, io, sys
import pynakes
from pynakes.cli import main
output = io.StringIO()
with contextlib.redirect_stdout(output):
    main()
assert output.getvalue().strip() == pynakes.__version__
assert "pynakes.cli._app" not in sys.modules
assert "pynakes.engine" not in sys.modules
""",
        flag,
    )


@pytest.mark.parametrize("command", [("ref", "show"), ("search",)])
def test_direct_read_dispatch_skips_unrelated_commands(command, tmp_path):
    bib = tmp_path / "example.bib"
    bib.write_text("@misc{Example, title={Example}}\n", encoding="utf-8")
    _run_python(
        """
import sys
from pynakes.cli import main
try:
    main()
except SystemExit as exc:
    assert exc.code == 0
assert "pynakes.cli._app" not in sys.modules
assert "pynakes.cli.commands.fetch" not in sys.modules
assert "pynakes.fetch" not in sys.modules
assert "pynakes.capabilities" not in sys.modules
unneeded = {
    "pynakes.convert", "pynakes.dedupe", "pynakes.fields", "pynakes.integrity",
    "pynakes.keys", "pynakes.library.backends.base", "pynakes.lint._checks",
    "pynakes.normalize", "pynakes.providers._http", "pynakes.scrub",
}
assert not (loaded := unneeded.intersection(sys.modules)), loaded
""",
        *command,
        "--file",
        str(bib),
        "Example",
        "--json",
    )


@pytest.mark.parametrize(
    "args",
    [
        ["ref", "show", "Example", "--json", "--pretty"],
        ["ref", "show", "--key", "Example,Missing", "--json"],
        ["ref", "show", "--key", "Repeated", "--json"],
        ["search", "title:Example", "--json", "--limit", "1"],
        ["search", "Example", "--json", "--unknown"],
    ],
)
def test_direct_and_complete_read_apps_agree(args, tmp_path):
    from typer.testing import CliRunner

    from pynakes.cli import app
    from pynakes.cli._root import read_app

    bib = tmp_path / "example.bib"
    bib.write_text(
        "@misc{Example, title={Example}}\n@misc{Repeated,}\n@misc{Repeated,}", encoding="utf-8"
    )
    command = [*args, "-f", str(bib)]
    runner = CliRunner()
    full = runner.invoke(app, command)
    direct = runner.invoke(read_app(reference=args[0] == "ref"), command)
    assert full.output and full.exit_code in (0, 1, 2)
    assert (direct.exit_code, direct.output) == (full.exit_code, full.output)
