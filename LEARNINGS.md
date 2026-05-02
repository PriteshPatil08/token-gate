# LEARNINGS.md

## Step 1 — Project Skeleton

> `pyproject.toml` is the single source of truth for a modern Python project — deps, tools, and build system in one declarative file.
> `.gitignore` is not optional hygiene; it is the first line of defence against committing secrets and noise.
> Empty `__init__.py` files are Python's way of saying "this directory is a package" — their content doesn't matter, their existence does.

**Technical Topics**
- `pyproject.toml` and PEP 517/518
- Hatchling build backend
- Ruff (linting + formatting)
- Mypy strict mode
- pytest-asyncio `asyncio_mode = "auto"`
- `.gitignore` negation patterns (`!.env.example`)
- Python package discovery via `__init__.py`
