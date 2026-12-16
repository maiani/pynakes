"""Load operation modules when a method runs or its type hints are resolved.

Keep a real module namespace for postponed annotations. Imports local to the
method body alone would leave get_type_hints(Bibliography.verify) unable to
resolve its return type.
"""

from importlib import import_module
from types import ModuleType
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pynakes import convert, dedupe, fields, integrity, keys, normalize, scrub

__all__ = ["convert", "dedupe", "fields", "integrity", "keys", "normalize", "scrub"]


def __getattr__(name: str) -> ModuleType:
    if name not in __all__:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    module = import_module(f"pynakes.{name}")
    globals()[name] = module
    return module
