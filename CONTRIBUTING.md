# Contributing

Contributions are welcome. Open an issue to discuss the feature or bug, add
tests for behavioral changes, and run the checks in [AGENTS.md](AGENTS.md)
before opening a PR.

## Markdown

Install the development tools with `pip install -e ".[dev,docs]"`. Run
`pre-commit install` once to format and lint staged Markdown files. To format
the whole repository and run the same checks as CI, use

```sh
rumdl fmt --preflight .
rumdl fmt --check .
rumdl check .
```

The configuration in `pyproject.toml` wraps prose at 80 columns, uses compact
tables and applies MkDocs rules under `docs/`. Regenerate the command reference
with `python scripts/command_reference.py` after CLI changes.

Release preparation and the candidate validation checklist are in
[RELEASE.md](RELEASE.md).
