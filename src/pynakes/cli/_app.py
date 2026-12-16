"""Command-line application assembly for pynakes.

The public app object remains available from this module. Command callbacks live
in pynakes.cli.commands, grouped by command family.
"""

import typer

from pynakes.capabilities import COMMAND_GROUPS
from pynakes.cli._discovery import AutoBibGroup
from pynakes.cli._root import reference_group, root_app
from pynakes.cli.commands import (
    add,
    adopt,
    analyze,
    asset_check,
    batch,
    biblink,
    capabilities,
    coauthors,
    comment,
    compare,
    convert,
    dedupe,
    directive,
    edit,
    fetch,
    fields,
    fix,
    format,
    from_pdf,
    groups,
    import_ref,
    ingest,
    init,
    inspect,
    integrity,
    keys,
    library,
    lint,
    lookup,
    metadata,
    normalize,
    query,
    remove,
    schema,
    scrub,
    search,
    setops,
    show,
    tex,
    tex_scan,
    zotero,
)

app = root_app()
ref_app = reference_group()
groups_app = typer.Typer(help="Manage entry groups", cls=AutoBibGroup)
keys_app = typer.Typer(help="Work with citation keys", cls=AutoBibGroup)
fields_app = typer.Typer(help="Bulk-edit fields across matching references", cls=AutoBibGroup)
dedupe_app = typer.Typer(help="Detect and merge duplicate works", cls=AutoBibGroup)
metadata_app = typer.Typer(help="Inspect and update bibliography metadata", cls=AutoBibGroup)
tex_app = typer.Typer(
    help="Manage linked TeX sources and scan them for citations", cls=AutoBibGroup
)
asset_app = typer.Typer(help="Fetch and validate Pinax materials", cls=AutoBibGroup)
query_app = typer.Typer(help="Save, list, and remove named selector queries", cls=AutoBibGroup)
zotero_app = typer.Typer(help="Read local Zotero and select project references", cls=AutoBibGroup)
library_app = typer.Typer(help="Route additions across Library members", cls=AutoBibGroup)
biblink_app = typer.Typer(
    help="Declare and check bibliography links: a bibliography's parents and children",
    cls=AutoBibGroup,
)


init.register(app)
inspect.register(app)
metadata.register(metadata_app)
lint.register(app)
dedupe.register(dedupe_app)
integrity.register(app)
groups.register(groups_app)
keys.register(keys_app)
fields.register(fields_app)
normalize.register(app)
fix.register(app)
format.register(app)
convert.register(app)
capabilities.register(app)
search.register(app)
analyze.register(app)
coauthors.register(app)
scrub.register(app)

# ref: per-entry lifecycle
add.register(ref_app)
import_ref.register(ref_app)
from_pdf.register(ref_app)
show.register(ref_app)
edit.register(ref_app)
directive.register(ref_app)
comment.register(ref_app)
compare.register(ref_app)
lookup.register(ref_app)
remove.register(ref_app)
schema.register(ref_app)

# tex: linked TeX sources (add/list/remove/clear) + scan (formerly `used`)
tex.register(tex_app)
tex_scan.register(tex_app)

# asset: Pinax materials (fetch download + linked-file check)
fetch.register(asset_app)
asset_check.register(asset_app)
adopt.register(asset_app)

# query: named selector queries saved in pynakes-meta
query.register(query_app)

# biblink: declared parent/child links between bibliographies
biblink.register(biblink_app)
library.register(library_app)
ingest.register(library_app)
zotero.register(zotero_app)

setops.register(app)
batch.register(app)


app.add_typer(ref_app, name="ref")
app.add_typer(groups_app, name="groups")
app.add_typer(keys_app, name="keys")
app.add_typer(fields_app, name="fields")
app.add_typer(dedupe_app, name="dedupe")
app.add_typer(metadata_app, name="metadata")
app.add_typer(tex_app, name="tex")
app.add_typer(asset_app, name="asset")
app.add_typer(query_app, name="query")
app.add_typer(biblink_app, name="biblink")
app.add_typer(library_app, name="library")
app.add_typer(zotero_app, name="zotero")

# --- Group top-level --help by nature ---------------------------------------
# The taxonomy lives once in capabilities.COMMAND_GROUPS (shared with the
# machine-readable description). Apply it as Typer rich-help panels, and order
# both the commands and the panels to follow that taxonomy.
_PANEL_BY_COMMAND = {name: panel for panel, names in COMMAND_GROUPS.items() for name in names}
_PANEL_ORDER = {panel: index for index, panel in enumerate(COMMAND_GROUPS)}
_COMMAND_ORDER = {
    name: index
    for index, name in enumerate(name for names in COMMAND_GROUPS.values() for name in names)
}


def _command_name(info) -> str:
    """Resolve a registered command's CLI name (Typer leaves ``name`` None often)."""
    return info.name or info.callback.__name__


def _panel_sort_key(name: str) -> tuple[int, int]:
    panel = _PANEL_BY_COMMAND.get(name)
    return (
        _PANEL_ORDER.get(panel, len(_PANEL_ORDER)),
        _COMMAND_ORDER.get(name, len(_COMMAND_ORDER)),
    )


for _info in app.registered_commands:
    _info.rich_help_panel = _PANEL_BY_COMMAND.get(_command_name(_info))
for _info in app.registered_groups:
    _info.rich_help_panel = _PANEL_BY_COMMAND.get(_info.name)

# Order so panels (and commands within them) render in taxonomy order. Leaf
# commands sort before sub-groups within a shared panel, which reads naturally.
app.registered_commands.sort(key=lambda info: _panel_sort_key(_command_name(info)))
app.registered_groups.sort(key=lambda info: _panel_sort_key(info.name or ""))

if __name__ == "__main__":
    app()
