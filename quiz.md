# Quiz — Step 1 & 2

**Q1. Why does `__init__.py` exist as an empty file?**
Its presence tells Python the directory is a package, making it discoverable by the import system. Content doesn't matter — existence is the signal. Without it, `from app.core.config import get_settings` would throw a `ModuleNotFoundError` even if the file physically exists.

**Q2. What problem does `pyproject.toml` and PEP 517 solve over `setup.py`?**
`setup.py` was executable code that ran on install — a security risk and a mess. `pyproject.toml` is pure declarative data; nothing executes, nothing can be hijacked. It also consolidates deps, build config, and tool settings (ruff, mypy, pytest) into a single file rather than a scatter of `setup.cfg`, `tox.ini`, and `.flake8`.

**Q3. What does `uvicorn[standard]` mean in pip's extras syntax?**
`[standard]` is an optional addon bundle — like a software "Pro" tier. It pulls in `uvloop` (faster event loop) and `httptools` (faster HTTP parser) on top of the base install. Without it, uvicorn falls back to Python's built-in `asyncio` event loop and a slower HTTP parser — functional, but measurably slower under load.

**Q4. Why define the `/health` route as `async def`?**
FastAPI runs on a single-threaded event loop; `async def` lets the loop serve other requests while this one awaits I/O. Plain `def` blocks the loop for its entire duration. It's a habit worth building from the start — later routes will await database and Redis calls, and `async` is required for those to yield control correctly.

**Q5. Where do `title` and `version` from `FastAPI(title=..., version=...)` actually appear?**
At `/docs` (Swagger UI, human-readable) and `/openapi.json` (machine-readable OpenAPI spec consumed by tools and clients). They also appear in the `info` object of the spec, which API gateways and client generators use to name and version the SDKs they produce. Skipping them means every generated client gets named "FastAPI" — not a great look.

**Q6. What is the purpose of Conventional Commits beyond human readability?**
The structured format (`feat:`, `fix:`, `BREAKING CHANGE:`) is machine-parseable — tools like `semantic-release` use it to auto-calculate version bumps and generate changelogs without human input. It also makes `git log --grep="^feat"` a reliable way to audit all new features across a release. The scope in parentheses (e.g. `feat(api):`) lets you filter by subsystem, which matters when the repo grows to dozens of modules.

**Q7. Break down `app.main:app` in the uvicorn command.**
`app.main` is the Python import path (package `app`, module `main`). `:app` is the object to grab from that module — the `FastAPI()` instance named `app`. If you named your instance `gateway` instead, you'd write `app.main:gateway` — the colon is just Python attribute access in string form.

**Q8. Why is `--reload` banned in production?**
It forces single-worker mode, polls the filesystem constantly, and restarts the process immediately on any file change — dropping all in-flight requests with no graceful drain. In production you run multiple Gunicorn + Uvicorn workers behind a load balancer; `--reload` is incompatible with that model. It also adds latency on every startup because it must scan the file tree before accepting connections.

---

# Quiz — Step 3: Configuration Management

**Q1. What is the core problem with calling `os.getenv()` in multiple files?**
Config is scattered across modules — there's no single place to audit what secrets the app needs or verify they're all present. A missing value returns `None` silently, so the app boots fine and crashes only when the missing value is actually used. Pydantic-settings centralises all config into one typed class and validates every field at startup before the server accepts a single request.

**Q2. What is the difference between fail-fast and fail-eventually in the context of configuration?**
Fail-fast means the app crashes immediately at startup if config is wrong; fail-eventually means it boots fine and crashes mid-request when the broken config is first touched. `os.getenv("DATABASE_URL")` is fail-eventually — it returns `None` silently and the error surfaces at 2am in production. Pydantic-settings raises a `ValidationError` at import time, making misconfiguration impossible to ship past a deployment pipeline.

**Q3. Why does `database_url` have no default but `redis_url` does?**
The database is a hard dependency — without it there are no keys, no budgets, no logs, and the gateway is a shell. Redis handles rate limiting and caching, which arrive in later steps, so the app can start and be useful without it. Forcing `database_url` to be explicitly set prevents a broken deploy from silently passing health checks; giving `redis_url` a default keeps early development frictionless.

**Q4. What does `@lru_cache` do on a zero-argument function like `get_settings()`?**
`lru_cache` caches the return value keyed by the function's arguments — with zero arguments there is only ever one cache key, so the cache holds exactly one entry that is never evicted. `Settings()` is instantiated once on the first call and the same object is returned on every subsequent call for the lifetime of the process. This is singleton behaviour without a Singleton class — no `__instance = None`, no thread locks, one standard library decorator.

**Q5. What is the priority order when pydantic-settings resolves a field value?**
Environment variables win first, then `.env` file values, then field defaults defined in the `Settings` class. This hierarchy is intentional — `.env` is a local developer convenience and should never override a value an operator explicitly set in the environment. In production there is no `.env` file; values come from the orchestrator, and field defaults are the last resort for optional settings with sensible local values.
