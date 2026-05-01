# TokenGate — Master Plan

> **A production-grade, cost-aware LLM API gateway.**
> Drop-in OpenAI-compatible endpoint that routes prompts across providers, enforces hierarchical budgets, applies semantic caching, and gives platform teams a single control plane for AI spend, governance, and observability.

---

## 0. How To Read This Document

This file is the **single source of truth** for the TokenGate project. It is written so that any engineer — human or agent — can read it cold and immediately know:

1. What this project is and why it exists.
2. Where it sits in the market and how it differentiates.
3. What the architecture looks like.
4. What has been built, what is being built, and what comes next.
5. The exact next step to pick up work.

If you are an AI agent or new contributor: **read sections 1–4 fully, then jump to section 9 ("Current Status & Next Step")** to find where work resumes.

Conventions used in this document:
- ✅ = shipped and merged
- 🚧 = in progress
- ⬜ = not started
- 🔒 = blocked or deferred

---

## 1. Project Identity

**Name:** TokenGate
**Tagline:** *The control plane for enterprise AI spend.*
**One-liner:** TokenGate is an OpenAI-compatible LLM gateway that routes traffic across providers, enforces per-team budgets and rate limits, caches semantically similar requests, and gives platform and finance teams a single ledger for every token and dollar spent on AI.

**Stack:** Python 3.11+, FastAPI, Pydantic v2, PostgreSQL, Redis, Docker.
**License:** MIT (open core; enterprise modules under separate license).
**Repo:** `tokengate`

---

## 2. Why This Project Exists

Three structural problems in the 2026 enterprise AI stack make TokenGate worth building:

**1. LLM spend is exploding and invisible.** Enterprise LLM API spend more than doubled year-over-year to $8.4B (Menlo Ventures, 2026), and 72% of organizations plan to increase budgets further. Yet most teams have zero per-team, per-project, or per-customer cost attribution. Finance gets a single OpenAI invoice and cannot answer "which team spent what."

**2. Multi-provider is now mandatory, not optional.** Production AI applications routinely call OpenAI, Anthropic, Bedrock, and Vertex in the same codebase — for cost optimization, latency, capability fit, and provider-outage resilience. Each provider has a different SDK, different error semantics, different streaming formats, and a different billing dashboard.

**3. Governance is the bottleneck to enterprise adoption.** Regulated industries (finance, healthcare, legal, government) cannot ship AI features without audit logs, RBAC, PII redaction, SOC 2/HIPAA-ready controls, and budget enforcement. Direct provider integrations make these impossible to centralize.

A gateway sitting between applications and providers solves all three. Every major AI infrastructure company in 2026 — Bifrost, LiteLLM, Portkey, Kong AI, Cloudflare AI Gateway, TrueFoundry — is building some version of this. TokenGate's bet is that the **governance and FinOps layer** is the buyer's pain, not the routing layer.

---

## 3. Market Positioning

### 3.1 Competitive Landscape (2026)

| Gateway | Language | Strength | Weakness |
|---|---|---|---|
| **Bifrost** (Maxim AI) | Go | 11µs overhead at 5k RPS, semantic caching, MCP gateway | Newer, smaller community |
| **LiteLLM** (BerriAI) | Python | 100+ providers, mature virtual keys, huge community | Python overhead (~8ms), feature-sprawl |
| **Portkey** | Hosted | Polished UI, prompt management | Closed-source core, vendor lock-in |
| **Kong AI Gateway** | Lua/Nginx | Enterprise API mgmt heritage | Heavy footprint, Kong-shaped problems only |
| **Cloudflare AI Gateway** | Edge | Zero infra, free tier | Limited governance, log export paid |
| **OpenRouter** | Hosted | Easiest multi-provider access | No self-host, credit fees |

### 3.2 TokenGate's Wedge

TokenGate is **not** trying to beat Bifrost on raw throughput or LiteLLM on provider count. It wins on a specific, narrower promise:

> **The cleanest, most auditable cost-governance layer for mid-market and regulated enterprises that need an LLM gateway they can self-host, explain to their security team, and hand to their CFO.**

Differentiators we will commit to:

1. **Hierarchical budgets that actually work.** Org → Team → Virtual Key → Model, with hard limits, soft limits, and model-specific caps. (LiteLLM has known bugs in this layer; we ship it correct from day one.)
2. **OpenAI-compatible from request one.** No proprietary SDK. Customers change `base_url` and they are migrated. This is non-negotiable.
3. **FinOps-first dashboard.** Spend by team, by key, by model, by day, with chargeback-ready exports. Not an afterthought.
4. **Audit-grade everything.** Immutable audit log, structured request/response logs, OpenTelemetry traces. Built for SOC 2/HIPAA evidence collection.
5. **Boring, reliable Python.** FastAPI + Postgres + Redis. No exotic dependencies. Deployable to any cloud, any k8s, any VM.

### 3.3 Target Buyers

| Tier | Buyer | Why they pay |
|---|---|---|
| **Tier 1 (early)** | Series A–C startups using 2+ LLM providers | Cost visibility + provider failover |
| **Tier 2 (core)** | Mid-market platform teams (Fortune 1000) | Per-team chargeback + governance |
| **Tier 3 (premium)** | Regulated enterprises (finance, healthcare, gov) | Audit logs + RBAC + on-prem deploy |

---

## 4. Architecture

### 4.1 System Overview

```
                    ┌─────────────────────────────────────────────┐
                    │              Client Applications             │
                    │  (OpenAI SDK, LangChain, custom code, etc.) │
                    └───────────────────┬─────────────────────────┘
                                        │ HTTPS, OpenAI-compatible
                                        │ Bearer sk-tg-xxxxxxxx
                                        ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│                              TOKENGATE                                        │
│                                                                               │
│  ┌─────────────┐   ┌────────────┐   ┌───────────┐   ┌─────────────────────┐ │
│  │ API Layer   │──▶│ Auth +     │──▶│ Rate      │──▶│ Cache Layer         │ │
│  │ (FastAPI)   │   │ Virtual    │   │ Limiter   │   │ (exact + semantic)  │ │
│  └─────────────┘   │ Keys       │   └───────────┘   └──────────┬──────────┘ │
│                    └────────────┘                              │             │
│                                                                ▼             │
│                                                       ┌─────────────────┐    │
│                                                       │ Router          │    │
│                                                       │ (cost/latency/  │    │
│                                                       │  policy)        │    │
│                                                       └────────┬────────┘    │
│                                                                ▼             │
│                                                       ┌─────────────────┐    │
│                                                       │ Provider        │    │
│                                                       │ Adapter Layer   │    │
│                                                       └────────┬────────┘    │
│                                                                │             │
│  ┌──────────────────────────────────────────────────────────────┴───────┐   │
│  │ Cross-cutting: structured logging, metrics, tracing, audit log       │   │
│  └──────────────────────────────────────────────────────────────────────┘   │
└──────────┬─────────────────────────────────────┬────────────────────────────┘
           │                                     │
           ▼                                     ▼
   ┌──────────────┐                   ┌────────────────────────┐
   │  PostgreSQL  │                   │   LLM Providers         │
   │  (keys,      │                   │   OpenAI / Anthropic /  │
   │   budgets,   │                   │   Bedrock / Vertex /    │
   │   spend,     │                   │   Groq / etc.           │
   │   audit log) │                   └────────────────────────┘
   └──────────────┘
   ┌──────────────┐
   │    Redis     │
   │  (rate-limit │
   │   counters,  │
   │   cache,     │
   │   spend buf) │
   └──────────────┘
```

### 4.2 Core Components

| Component | Responsibility | Technology |
|---|---|---|
| **API Layer** | OpenAI-compatible REST endpoints (`/v1/chat/completions`, `/v1/models`, etc.) | FastAPI, Uvicorn |
| **Auth & Virtual Keys** | Validate `sk-tg-*` keys, resolve org/team/user/key context, enforce model access | FastAPI dependency, hashed in Postgres |
| **Rate Limiter** | RPM and TPM limits per key/team/org, sliding window | Redis (atomic INCR + TTL) |
| **Cache Layer** | Two-tier: exact-hash → semantic (vector similarity) | Redis hash + Redis Vector / Qdrant |
| **Router** | Pick provider based on policy (cost, latency, model name, fallback chain) | Pure Python strategy classes |
| **Provider Adapters** | Translate canonical request → provider-specific call, normalize response | One module per provider |
| **Spend Tracker** | Calculate cost per request, increment counters at every hierarchy level, persist | Redis (real-time) + Postgres (durable) |
| **Audit Log** | Immutable record of every key change, budget change, admin action | Postgres append-only |
| **Observability** | Structured logs, Prometheus metrics, OpenTelemetry traces | structlog, prometheus-client, OTel SDK |

### 4.3 Data Model (high level)

```
Organization (1) ─── (N) Team
Team         (1) ─── (N) User
Team         (1) ─── (N) VirtualKey       ← API key issued to client
VirtualKey   (1) ─── (N) RequestLog       ← every request, cost, tokens
VirtualKey   (1) ─── (N) SpendCounter     ← rolling spend per period
Organization (1) ─── (N) Budget           ← hard/soft limits per scope
* (any)      (1) ─── (N) AuditLogEntry    ← immutable change history
```

Hierarchical budget rule (enforced on every request):

```
request_cost ≤ remaining(virtual_key) ∧
request_cost ≤ remaining(team)        ∧
request_cost ≤ remaining(organization)
```

Any single tier exhausted → reject with HTTP 429 and OpenAI-compatible error envelope.

### 4.4 Request Lifecycle (happy path)

1. Client sends `POST /v1/chat/completions` with `Authorization: Bearer sk-tg-...`.
2. Auth dependency hashes key, looks up `(org, team, key)` from Redis (cache) or Postgres.
3. Rate limiter checks RPM/TPM windows in Redis.
4. Cache layer checks exact-hash; on miss, optionally checks semantic similarity.
5. Router selects provider based on policy + model alias + fallback chain.
6. Provider adapter translates request, makes upstream call.
7. Response streamed back to client (SSE) or returned whole (JSON).
8. Post-response: token counts → cost calc → spend increment → request log → metrics.
9. Async writer batches spend updates from Redis to Postgres.

### 4.5 OpenAI Compatibility Contract

TokenGate exposes these endpoints with OpenAI's exact request/response schema:

- `POST /v1/chat/completions` (streaming and non-streaming)
- `POST /v1/completions` (legacy, optional)
- `POST /v1/embeddings`
- `GET  /v1/models`

Streaming uses SSE with `data:` framing and a terminal `data: [DONE]\n\n`. Errors in streams are emitted as a final `data: {"error": {...}}` chunk before `[DONE]`. Error envelopes match OpenAI's structure (`{"error": {"message", "type", "code"}}`) so existing client error handlers keep working.

**This contract is sacred. Breaking it breaks every customer integration. Any change requires a new versioned route prefix.**

---

## 5. Tech Stack & Conventions

### 5.1 Stack

- **Language:** Python 3.11+
- **Framework:** FastAPI (async, Pydantic v2 native)
- **Server:** Uvicorn (dev), Gunicorn + Uvicorn workers (prod)
- **Database:** PostgreSQL 15+ (via SQLAlchemy 2.0 async + Alembic migrations)
- **Cache / counters:** Redis 7+
- **Vector store (semantic cache):** Redis Vector (default), Qdrant (alt)
- **Config:** pydantic-settings, `.env` for dev, env vars for prod
- **Logging:** structlog (JSON output)
- **Metrics:** prometheus-client
- **Tracing:** OpenTelemetry SDK
- **Testing:** pytest, pytest-asyncio, httpx, fakeredis
- **Lint/format:** ruff, black, mypy
- **Container:** Docker, docker-compose for local dev

### 5.2 Project Structure

```
tokengate/
├── app/
│   ├── __init__.py
│   ├── main.py                     # FastAPI app factory + lifespan
│   ├── api/
│   │   ├── __init__.py
│   │   ├── v1/
│   │   │   ├── chat.py             # /v1/chat/completions
│   │   │   ├── embeddings.py       # /v1/embeddings
│   │   │   ├── models.py           # /v1/models
│   │   │   └── admin.py            # /admin/* (keys, budgets, spend)
│   │   └── health.py               # /health, /ready
│   ├── core/
│   │   ├── config.py               # pydantic-settings
│   │   ├── security.py             # key hashing, auth dep
│   │   └── exceptions.py           # OpenAI-compatible error envelopes
│   ├── routing/
│   │   ├── strategies.py           # cost / latency / round-robin
│   │   ├── fallback.py             # provider fallback chains
│   │   └── selector.py             # main entry: pick a provider
│   ├── providers/
│   │   ├── base.py                 # Provider ABC
│   │   ├── openai.py
│   │   ├── anthropic.py
│   │   └── ...
│   ├── middleware/
│   │   ├── rate_limit.py
│   │   ├── auth.py
│   │   └── logging.py
│   ├── services/
│   │   ├── tokens.py               # token counting (tiktoken etc.)
│   │   ├── pricing.py              # cost calculation
│   │   ├── spend.py                # increment/check/reset
│   │   └── cache.py                # exact + semantic cache
│   ├── models/                     # Pydantic schemas (request/response)
│   │   ├── openai_compat.py
│   │   └── admin.py
│   ├── db/
│   │   ├── base.py                 # SQLAlchemy declarative base
│   │   ├── session.py              # async session factory
│   │   ├── models/                 # ORM models
│   │   └── migrations/             # Alembic
│   └── observability/
│       ├── logging.py
│       ├── metrics.py
│       └── tracing.py
├── tests/
│   ├── unit/
│   ├── integration/
│   └── e2e/
├── scripts/                        # Dev utilities, seed scripts
├── docker/
│   ├── Dockerfile
│   └── docker-compose.yml
├── docs/                           # User & operator docs
├── pyproject.toml
├── alembic.ini
├── .env.example
├── .gitignore
├── README.md
└── PLAN.md                         # ← this file
```

### 5.3 Conventions

- **Commits:** Conventional Commits (`feat(api):`, `fix(router):`, `test(spend):`, `chore:`, `docs:`).
- **Branches:** `main` is always deployable. Feature branches: `feat/<short-name>`. PRs squash-merged.
- **Tests:** No PR merges without tests covering the new code path. Aim for 80%+ coverage.
- **Schema changes:** Always via Alembic migration. Never edit the DB directly.
- **Secrets:** Never in code, never in repo. `.env` for local, env vars for deployed.
- **Error handling:** Every error returned to clients matches OpenAI's error envelope shape.
- **Logging:** Structured JSON, with `request_id`, `key_id` (hashed), `team_id`, `model`, `provider`, `cost_usd`, `latency_ms`, `cache_hit`.

---

## 6. Release Plan

The build is divided into **five releases**, each independently deployable and demoable. We do not start a release until the previous one is deployed.

### Release 0.1 — MVP (Demoable)
**Goal:** A working OpenAI-compatible endpoint, deployed publicly, single provider.
**Demo proof:** Point an OpenAI SDK at our URL, get a response.

### Release 0.2 — Multi-Provider
**Goal:** Real provider abstraction, fallback, streaming.
**Demo proof:** Same client, different `model` params route to OpenAI, Anthropic, or Groq. Provider failure auto-fails-over.

### Release 0.3 — Governance Layer
**Goal:** Virtual keys, hierarchical budgets, rate limits, persistent storage.
**Demo proof:** Create two teams via admin API, give each a budget, verify enforcement.

### Release 0.4 — Observability & Cost Optimization
**Goal:** Metrics, tracing, semantic caching, cost dashboard.
**Demo proof:** Grafana dashboard showing spend per team, cache hit rate >40% on repeated queries.

### Release 0.5 — Enterprise Hardening
**Goal:** Audit logs, RBAC, PII redaction, k8s deploy, docs.
**Demo proof:** Pitch-ready: SOC 2 evidence story, on-prem deploy, customer-facing docs.

---

## 7. Detailed Step Plan (35 steps)

> Each step is small enough to land as a single commit or small PR. Each ends in a working, testable state. Progress markers (✅/🚧/⬜) are updated as work lands.

### Phase 1 — Foundations (Release 0.1: MVP)

- ⬜ **Step 1 — Project skeleton.** Create the directory tree from §5.2. Add empty `__init__.py` files. Commit `chore: scaffold project structure`.
- ⬜ **Step 2 — FastAPI entry point.** `app/main.py` with `FastAPI()` instance and `GET /health` returning `{"status":"ok"}`. Run with `uvicorn`. Commit `feat(api): bootstrap FastAPI with health endpoint`.
- ⬜ **Step 3 — Configuration management.** `app/core/config.py` using `pydantic-settings`. Load from `.env`. Settings: `app_name`, `environment`, `database_url`, `redis_url`, provider API keys, default models, pricing table path. Add `.env.example`. Commit `feat(core): add configuration system`.
- ⬜ **Step 4 — OpenAI-compatible schemas.** `app/models/openai_compat.py`: `ChatCompletionRequest`, `ChatCompletionResponse`, `ChatCompletionChunk`, `Message`, `Usage`, `ErrorResponse`. Match OpenAI's exact field names and types. **This is the contract — get it right now.** Commit `feat(models): add OpenAI-compatible request/response schemas`.
- ⬜ **Step 5 — OpenAI provider adapter.** `app/providers/base.py` defining `Provider` ABC with `async chat_completion(request) -> response` and `async chat_completion_stream(request) -> AsyncIterator[chunk]`. `app/providers/openai.py` implementing it via the official `openai` SDK. Commit `feat(providers): add OpenAI provider adapter`.
- ⬜ **Step 6 — `/v1/chat/completions` (non-streaming).** `app/api/v1/chat.py`. Wire request → openai provider → response. Token counting via `tiktoken`, cost via simple pricing table. Return OpenAI-shaped response with `usage` populated. Commit `feat(api): implement chat completions endpoint`.
- ⬜ **Step 7 — Deploy 0.1.** Dockerfile, deploy to Render/Fly.io/Railway. Verify with: `OPENAI_API_KEY=sk-tg-test OPENAI_BASE_URL=https://<your-url>/v1 python -c "from openai import OpenAI; print(OpenAI().chat.completions.create(...))"`. Tag `v0.1.0`. Commit `chore(release): v0.1.0 — MVP deployable`.

### Phase 2 — Multi-Provider (Release 0.2)

- ⬜ **Step 8 — Anthropic provider adapter.** Implement `Provider` interface for Anthropic. Translate OpenAI message format → Anthropic message format and back. Handle Anthropic's separate `system` parameter.
- ⬜ **Step 9 — One more provider (Groq or Bedrock).** Validates the abstraction. Groq is easiest (OpenAI-compatible already). Bedrock proves AWS-auth path works.
- ⬜ **Step 10 — Routing strategy layer.** `app/routing/`. Strategies: `ExactModelStrategy` (model name → provider), `CheapestStrategy` (lowest $/1k tokens for the requested capability), `LatencyStrategy` (fastest historical p50). Strategy is selected per-request via header or per-key default.
- ⬜ **Step 11 — Fallback chains.** If primary provider returns 5xx or times out, try next in chain. Configurable per model alias. Emit metric `tokengate_fallback_used_total`.
- ⬜ **Step 12 — Streaming responses.** `StreamingResponse` with `media_type="text/event-stream"`. Forward provider chunks as `data: {json}\n\n`. Terminal `data: [DONE]\n\n`. Handle client disconnect (cancel upstream). Test with `curl -N`.
- ⬜ **Step 13 — Deploy 0.2.** Tag `v0.2.0`.

### Phase 3 — Governance (Release 0.3)

- ⬜ **Step 14 — Postgres + SQLAlchemy + Alembic.** Wire async engine, session, declarative base. First migration creates `organizations`, `teams`, `users`, `virtual_keys`, `request_logs` tables.
- ⬜ **Step 15 — Virtual keys (creation + auth).** Admin endpoint `POST /admin/keys` generates `sk-tg-<random>`, stores SHA-256 hash. Auth dependency: extract bearer, hash, lookup key + team + org, attach context to request state. Plaintext key returned exactly once at creation.
- ⬜ **Step 16 — Hierarchical budgets.** Add `budgets` table. On each request: compute estimated cost, check `key.spend + cost ≤ key.budget` AND same for team AND org. Reject with HTTP 429 + OpenAI error envelope `{"error":{"type":"insufficient_quota","message":"..."}}`. Reference: LiteLLM's `_virtual_key_max_budget_check` pattern.
- ⬜ **Step 17 — Spend tracking (post-response).** After each successful request, calculate actual cost from returned `usage`, increment Redis counters (`spend:key:<id>`, `spend:team:<id>`, `spend:org:<id>`) atomically, async-flush to Postgres in batches.
- ⬜ **Step 18 — Rate limiting (RPM + TPM).** Sliding window in Redis. Per-key limits, fall back to team/org defaults. Reject with HTTP 429 + OpenAI error envelope.
- ⬜ **Step 19 — Retry with backoff.** Tenacity-based retry on transient provider errors (5xx, 429 from upstream, timeouts). Exponential backoff with jitter. Cap total retry budget per request.
- ⬜ **Step 20 — Admin API completion.** Endpoints: `POST/GET/PATCH/DELETE /admin/orgs|teams|keys|budgets`, `GET /admin/spend?scope=team&id=...&from=...&to=...`. Protected by master admin key.
- ⬜ **Step 21 — Deploy 0.3.** Tag `v0.3.0`. **This is the line where TokenGate becomes a sellable product.**

### Phase 4 — Observability & Optimization (Release 0.4)

- ⬜ **Step 22 — Structured logging.** `structlog` with JSON formatter. Inject `request_id`, `key_id_hashed`, `team_id`, `model`, `provider`, `cost_usd`, `latency_ms`, `cache_hit`, `tokens_in`, `tokens_out` into every log line.
- ⬜ **Step 23 — Prometheus metrics.** `/metrics` endpoint. Counters: `tokengate_requests_total{provider,model,status}`, `tokengate_tokens_total{direction,model}`, `tokengate_cost_usd_total{team}`. Histograms: `tokengate_request_duration_seconds`, `tokengate_provider_duration_seconds`. Gauges: `tokengate_cache_hit_ratio`.
- ⬜ **Step 24 — OpenTelemetry tracing.** Instrument FastAPI, SQLAlchemy, Redis, httpx clients. Spans: `auth`, `rate_limit`, `cache_lookup`, `route`, `provider_call`, `spend_record`. Export OTLP.
- ⬜ **Step 25 — Exact-hash cache.** Layer 1 of caching. Hash `(model, normalized_messages, temperature, top_p, etc.)`. Look up in Redis. On hit, return cached response with `cache_hit=true` in logs and a `X-TokenGate-Cache: HIT` header. Skip provider call entirely. TTL configurable per route.
- ⬜ **Step 26 — Semantic cache.** Layer 2. On exact-hash miss, embed the user message (cheap embedding model — `text-embedding-3-small` or local), search Redis Vector / Qdrant for cosine similarity ≥ threshold (default 0.95). On hit, return cached response. Configurable per virtual key (off by default — semantic cache changes correctness semantics). Reference: Bifrost dual-layer pattern.
- ⬜ **Step 27 — Cost dashboard endpoint.** `GET /admin/spend/summary` returns spend grouped by team/key/model/day. Returns JSON suitable for charting. Frontend dashboard is out of scope for this release; CLI/curl is the demo.
- ⬜ **Step 28 — Budget alerts & auto-throttle.** Soft budget thresholds (e.g. 80%) emit alerts (webhook, optional Slack). When hard threshold hit, requests start returning 429. When 50% of monthly budget consumed in <10% of the period, emit anomaly alert.
- ⬜ **Step 29 — Deploy 0.4.** Tag `v0.4.0`.

### Phase 5 — Enterprise Hardening (Release 0.5)

- ⬜ **Step 30 — Audit log.** Append-only `audit_log` table. Every admin action (key created/revoked, budget changed, role changed) writes a row with `actor_id`, `action`, `target`, `before`, `after`, `timestamp`, `ip`. Never deletable. Foundation for SOC 2 evidence.
- ⬜ **Step 31 — RBAC.** Roles: `super_admin`, `org_admin`, `team_admin`, `developer`, `viewer`. Decorator-based enforcement on admin endpoints. Roles stored on `users` table with `(user_id, scope_type, scope_id, role)` rows for hierarchical assignment.
- ⬜ **Step 32 — PII detection & redaction middleware.** Optional pre-request middleware that scans messages for PII (regex for SSN/cards, optional ML-based detector via Presidio). Configurable: log-only, redact, or block. Per-key opt-in.
- ⬜ **Step 33 — Production deployment artifacts.** Multi-stage Dockerfile, docker-compose.yml for full local stack (app + postgres + redis), Helm chart with values for resource limits, replicas, ingress, secrets via external-secrets. Health (`/health`) and readiness (`/ready`) probes wired to DB/Redis checks.
- ⬜ **Step 34 — Load testing & published benchmarks.** k6 or Locust scripts. Publish: p50/p95/p99 latency overhead at 100/1k/5k RPS. This is the marketing artifact: "TokenGate adds <Xms p99 at Y RPS." Numbers must be reproducible from the repo.
- ⬜ **Step 35 — Documentation & landing.** `/docs` with: quickstart, architecture overview, admin API reference, deployment guide, security model, FAQ. OpenAPI spec auto-generated and published. Public landing page with pricing tiers, demo video, and "deploy in 5 minutes" section. Tag `v1.0.0`.

---

## 8. Quality Bars

A step is **done** only when:

1. Code is written, runs locally without errors.
2. Unit tests cover happy path + at least one failure path.
3. Integration test exists if the step touches >1 layer.
4. Logs/metrics for the new code path are wired (where applicable).
5. `ruff check` and `mypy app/` pass cleanly.
6. README / PLAN.md updated if behavior or contract changed.
7. Commit follows Conventional Commits format.
8. Step status in §7 updated from ⬜ to ✅.

A release is **done** when all steps in its phase are ✅, the demo proof from §6 has been performed and recorded, and a Git tag `vX.Y.0` is pushed.

---

## 9. Current Status & Next Step

**Current release:** 0.1 (MVP) — *not yet started*
**Last completed step:** none
**Next step:** **Step 1 — Project skeleton.**

To pick up work, the next agent or contributor should:
1. Verify they are at the repo root (`tokengate/`).
2. Create the directory structure from §5.2 (folders + empty `__init__.py` files).
3. Add `pyproject.toml` declaring deps: `fastapi`, `uvicorn[standard]`, `pydantic`, `pydantic-settings`.
4. Add the `.gitignore` from the standard Python template (venv, `__pycache__`, `.env`, `.pytest_cache`, IDE files).
5. Commit: `chore: scaffold project structure`.
6. Update Step 1 status to ✅ and Step 2 to 🚧 in §7.
7. Proceed to Step 2.

---

## 10. Open Questions & Deferred Decisions

These are intentionally unresolved. Revisit when the relevant phase begins.

- **Token counting fidelity for non-OpenAI providers.** Anthropic and others count differently. For pre-request budget estimation we may use a coarse approximation; for post-response accounting we use the provider's reported `usage`.
- **Embedding model for semantic cache.** Self-hosted (e.g. `bge-small`) vs hosted (`text-embedding-3-small`). Self-hosted removes a dependency but adds GPU/CPU cost. Decide at Step 26.
- **Multi-region deployment.** Single-region for v1.0. Multi-region (with Redis replication strategy + spend reconciliation) is a v1.1 problem.
- **MCP gateway capability.** Bifrost and Kong both ship MCP server/client functionality. Worth evaluating after v1.0 — likely a v1.x feature.
- **Frontend admin UI.** CLI + admin API only through v1.0. A React dashboard is a separate workstream and not blocking.
- **Pricing model for hosted offering.** Self-hosted is open-source. A hosted SaaS offering (TokenGate Cloud) and an enterprise license (TokenGate Enterprise: SSO, advanced RBAC, dedicated support) are post-v1.0 commercial decisions.

---

## 11. References

- LiteLLM virtual keys & hierarchical budgets: https://docs.litellm.ai/docs/proxy/virtual_keys, https://docs.litellm.ai/docs/proxy/multi_tenant_architecture
- Bifrost (Maxim AI) architecture: https://www.getmaxim.ai/articles/best-enterprise-llm-gateways-in-2026-a-comparative-guide/
- OpenAI streaming (SSE) spec: https://developers.openai.com/api/docs/guides/streaming-responses
- Semantic caching with Redis: https://redis.io/blog/what-is-semantic-caching/
- Twelve-Factor App (configuration principles): https://12factor.net/
- Menlo Ventures 2026 enterprise AI spend report (cited via Maxim): https://www.getmaxim.ai/articles/best-enterprise-llm-gateway-to-track-llm-costs/

---

*This plan is a living document. Update §7 status markers as work lands, and revise §3, §4, or §6 if scope or strategy changes. Every PR that changes plan-level behavior must update this file in the same commit.*
