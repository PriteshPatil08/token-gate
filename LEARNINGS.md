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

## Step 2 — FastAPI Entry Point

> The `FastAPI()` instance is the application — uvicorn looks for it by name and everything else registers on it.
> `async def` handlers let the event loop serve other requests while one is waiting on I/O — a habit worth building from day one.
> Return type annotations on route handlers aren't just documentation; FastAPI uses them to validate responses and generate the OpenAPI schema.

**Technical Topics**
- FastAPI application factory pattern
- Uvicorn as an ASGI server
- `@app.get()` route registration
- Async handlers and the event loop
- OpenAPI / Swagger UI auto-generation
- ASGI vs WSGI

## Step 3 — Configuration Management

> `pydantic-settings` turns environment variables into a typed, validated Python object — if a required value is missing, the app refuses to start rather than failing later.
> `@lru_cache` on `get_settings()` ensures the environment is parsed exactly once per process, making config a singleton without global variable ugliness.
> `.env.example` is committed; `.env` is gitignored — the example is documentation, the actual file is a secret.

**Technical Topics**
- `pydantic-settings` and `BaseSettings`
- Environment variable resolution and `.env` files
- `str | None` union types in Python 3.10+
- `@lru_cache` as a singleton pattern
- `model_config` for pydantic-settings behaviour
- Fail-fast configuration validation at startup
