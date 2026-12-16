"""CLI entry point; command infrastructure loads independently of the app.

The console script calls ``main``. Importing shared error codes,
choices or file-discovery helpers does not assemble the Typer command tree.
"""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from typer import Typer

    from pynakes.cli._app import app as app

__all__ = ["app"]


def __getattr__(name: str) -> "Typer":
    if name != "app":
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    from pynakes.cli._app import app

    globals()[name] = app
    return app


def __dir__() -> list[str]:
    return sorted(set(globals()) | set(__all__))


def main() -> None:
    """Dispatch common reads without assembling unrelated command families.

    The full app remains authoritative for help, completion, introspection,
    global options and unrecognized command lines.
    """
    import os
    import sys

    args = sys.argv[1:]
    completion = bool(os.environ.get("_PYNAKES_COMPLETE"))
    if not completion and args in (["--version"], ["-V"]):
        from pynakes._version import package_version

        print(package_version())
        return

    show = args[:2] == ["ref", "show"]
    search = args[:1] == ["search"]
    if (show or search) and not completion and "--help" not in args and "-h" not in args:
        from pynakes.cli._root import read_app

        read_app(reference=show)()
        return

    from pynakes.cli._app import app

    app()
