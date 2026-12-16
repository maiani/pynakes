"""Public Python API for pynakes.

The :class:`Bibliography` facade is the recommended entry point for applications:
it stages changes in memory, exposes previews and structured change plans, and
commits through the same validated atomic-write path as the CLI. The lower-level
model and parser/writer entry points exported here support in-memory workflows.
The :class:`Library` facade provides discovery and routed additions across declared files.
"""

from importlib import import_module
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from pynakes.bibtex_parser import ParseError, parse_bib
    from pynakes.bibtex_writer import write_bib
    from pynakes.canonical import CanonicalLayout, FormatLintError
    from pynakes.engine import (
        Bibliography,
        CommitResult,
        ExternalModificationError,
        FileFingerprint,
    )
    from pynakes.identity import (
        WorkEvidence,
        WorkIdentifier,
        WorkIdentifiers,
        WorkMatch,
        compare_work_evidence,
        evidence_from_entry,
    )
    from pynakes.io import SaveResult, load_bib, save_bib
    from pynakes.library import Library
    from pynakes.model import BibEntry, BibFile, EntryStore, QueryFilter

__all__ = [
    "BibEntry",
    "BibFile",
    "Bibliography",
    "CanonicalLayout",
    "CommitResult",
    "EntryStore",
    "ExternalModificationError",
    "FileFingerprint",
    "FormatLintError",
    "Library",
    "ParseError",
    "QueryFilter",
    "SaveResult",
    "WorkEvidence",
    "WorkIdentifier",
    "WorkIdentifiers",
    "WorkMatch",
    "__version__",
    "compare_work_evidence",
    "evidence_from_entry",
    "load_bib",
    "parse_bib",
    "save_bib",
    "write_bib",
]


# Keep the package initializer cheap even for a direct submodule import.
_EXPORT_MODULES = {
    "BibEntry": "model",
    "BibFile": "model",
    "Bibliography": "engine",
    "CanonicalLayout": "canonical",
    "CommitResult": "engine",
    "EntryStore": "model",
    "ExternalModificationError": "engine",
    "FileFingerprint": "engine",
    "FormatLintError": "canonical",
    "Library": "library",
    "ParseError": "bibtex_parser",
    "QueryFilter": "model",
    "SaveResult": "io",
    "WorkEvidence": "identity",
    "WorkIdentifier": "identity",
    "WorkIdentifiers": "identity",
    "WorkMatch": "identity",
    "compare_work_evidence": "identity",
    "evidence_from_entry": "identity",
    "load_bib": "io",
    "parse_bib": "bibtex_parser",
    "save_bib": "io",
    "write_bib": "bibtex_writer",
}

__version__: str


def __getattr__(name: str) -> Any:
    """Load each public symbol from its defining module on first use."""
    if name == "__version__":
        from pynakes._version import package_version

        value = package_version()
    elif name in _EXPORT_MODULES:
        value = getattr(import_module(f"pynakes.{_EXPORT_MODULES[name]}"), name)
    else:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    globals()[name] = value
    return value


def __dir__() -> list[str]:
    return sorted(set(globals()) | set(__all__))
