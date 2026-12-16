"""Shared root options and command wiring for full and single-read dispatch."""

import typer
import typer.main
from typer.core import TyperOption

from pynakes.cli._choices import GroupsSeparator
from pynakes.cli._completion import _bibfile_completer, _metadata_key_completer
from pynakes.cli._completion import _citekey_completer as _complete_fn
from pynakes.cli._discovery import AutoBibGroup
from pynakes.cli._parameters import shared_option
from pynakes.cli._surface import LIBRARY_ARGUMENT
from pynakes.groups import _groups_override

#: Which command does which job, so one help read is enough to start. ``\b``
#: keeps Click from rewrapping the lines in the plain (piped) layout.
_JOBS = """\b
Common jobs (add --json for machine-readable output):
  find a reference          search FILE "terms" | ref show FILE --where EXPR
  read entries              ref show FILE KEY | ref show FILE --key K1,K2
  change one entry          ref edit FILE KEY --field name=value
  change many entries       fields set|append|clear FILE ... --where EXPR
  add by DOI/arXiv/URL      ref import FILE ID
  check a library           lint FILE | verify FILE | dedupe check FILE
  clean up conventions      normalize FILE | layout: format FILE
  cited in a manuscript     tex scan FILE | --where used
  PDFs and sources          asset fetch FILE | asset check FILE
Preview any change with --dry-run --diff; apply it with --expect-sha256.
Details: pynakes COMMAND --help, or capabilities --json --command 'ref show'."""


def _version_callback(value: bool) -> None:
    """Print the installed package version and exit before command parsing."""
    if value:
        import pynakes

        typer.echo(pynakes.__version__)
        raise typer.Exit()


def _root_options(
    ctx: typer.Context,
    groups_separator: GroupsSeparator | None = typer.Option(
        None, "--groups-separator", help="Override group membership separator for this invocation"
    ),
    version: bool = typer.Option(
        False,
        "--version",
        "-V",
        callback=_version_callback,
        is_eager=True,
        help="Show the pynakes version and exit.",
    ),
) -> None:
    """Reference management engine for BibTeX, BibLaTeX, and their materials."""
    token = _groups_override.set(groups_separator)
    ctx.call_on_close(lambda: _groups_override.reset(token))


def root_app() -> typer.Typer:
    """Build the same root for every CLI invocation."""
    app = typer.Typer(
        help="Reference management engine for BibTeX, BibLaTeX, and their materials",
        epilog=_JOBS,
        cls=AutoBibGroup,
        rich_markup_mode="rich",
    )
    app.callback()(_root_options)
    return app


def reference_group() -> typer.Typer:
    return typer.Typer(help="Manage individual reference entries", cls=AutoBibGroup)


def read_app(*, reference: bool) -> typer.Typer:
    """Register just the selected leaf using its normal callback and options."""
    root = root_app()
    if reference:
        from pynakes.cli.commands import show

        ref = reference_group()
        show.register(ref)
        root.add_typer(ref, name="ref")
    else:
        from pynakes.cli.commands import search

        search.register(root)
    return root


# --- Command wiring ---------------------------------------------------------
# Typer does not forward ``shell_complete`` from arguments, and the shared
# ``--file`` option is added here rather than to every callback. Since
# ``typer.main.get_command()`` builds a fresh Click tree on every call, we
# monkey-patch it so this wiring is always applied.

# Maps (command_path, parameter_name) → shell_complete callback.
_CITEKEY_ARGS: dict[tuple[str, ...], str] = {
    ("asset", "adopt"): "key",
    ("ref", "show"): "key",
    ("ref", "edit"): "key",
    ("ref", "compare"): "key",
    ("ref", "remove"): "citekeys",
    ("keys", "generate"): "key",
    ("asset", "fetch"): "target",
    ("keys", "rename"): "old",
    ("keys", "usage"): "key",
    ("groups", "assign"): "key",
    ("groups", "unassign"): "key",
}

_METADATA_KEY_ARGS: dict[tuple[str, ...], str] = {
    ("metadata", "set"): "key",
}


def _file_option() -> TyperOption:
    """Return the ``--file``/``-f`` option every single-library command carries.

    Its value never reaches the callback: :mod:`pynakes.cli._surface` moves it
    into the leading FILE argument before Click parses the line. It exists as a
    real option so help, completion, and ``capabilities`` all show it.
    """
    option = shared_option("file_option")
    setattr(option, "shell_complete", _bibfile_completer)
    return option


def _pretty_option() -> TyperOption:
    """Return the ``--pretty`` option every ``--json`` command carries.

    JSON envelopes are compact by default — their readers are programs and
    agents — and ``--pretty`` indents them for a person. Like ``--file``, the
    flag is read from the whole command line before parsing (see
    :meth:`pynakes.cli._discovery.AutoBibGroup.parse_args`); it exists here so
    help, completion, and ``capabilities`` show it.
    """
    return shared_option("pretty_json")


def _wire_command(command, path=()) -> None:
    for name, sub in command.commands.items():
        full = (*path, name)
        if hasattr(sub, "commands"):
            _wire_command(sub, full)
            continue
        target = _CITEKEY_ARGS.get(full)
        meta_target = _METADATA_KEY_ARGS.get(full)
        arguments = [param for param in sub.params if param.param_type_name == "argument"]
        if arguments and arguments[0].name == LIBRARY_ARGUMENT:
            sub.params.append(_file_option())
        if any(param.name == "json_output" for param in sub.params):
            sub.params.append(_pretty_option())
        for param in sub.params:
            if param.name == target:
                param.shell_complete = _complete_fn
            if param.name == meta_target:
                param.shell_complete = _metadata_key_completer
            if param.name == LIBRARY_ARGUMENT:
                # The leading slot holds the library, or the first operand when
                # the library is auto-detected: this offers both.
                param.shell_complete = _bibfile_completer


_get_command_orig = typer.main.get_command


def _get_command_patched(typer_instance):
    cmd = _get_command_orig(typer_instance)
    _wire_command(cmd)
    return cmd


setattr(typer.main, "get_command", _get_command_patched)
