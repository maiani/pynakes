"""Metadata provider implementations."""

from importlib import import_module
from types import ModuleType
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pynakes.providers.metadata import (
        acl_anthology,
        aps,
        crossref,
        dblp,
        doi,
        elsevier,
        inspire,
        openalex,
        openlibrary,
        semantic_scholar,
    )

__all__ = [
    "acl_anthology",
    "aps",
    "crossref",
    "dblp",
    "doi",
    "elsevier",
    "inspire",
    "openalex",
    "openlibrary",
    "semantic_scholar",
]


def __getattr__(name: str) -> ModuleType:
    """Importing one provider should not initialize every other service."""
    if name not in __all__:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    return import_module(f"{__name__}.{name}")


def __dir__() -> list[str]:
    return sorted(set(globals()) | set(__all__))
