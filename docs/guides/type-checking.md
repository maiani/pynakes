# Type checking

Run [ty](https://github.com/astral-sh/ty) from the repository root after
installing the development dependencies.

```sh
ty check
```

Pre-commit and CI run the same command. The `dev` extra accepts compatible ty
releases. To reproduce the versions recorded in `uv.lock`, run
`uv sync --locked --extra dev --extra docs`.

The `[tool.ty]` settings in `pyproject.toml` check `src/pynakes` against Python
3.12, the lowest supported version, on all platforms. Keep the baseline free
of per-module overrides. Resolve new diagnostics in the affected code.
