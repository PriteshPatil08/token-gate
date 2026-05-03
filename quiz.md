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
