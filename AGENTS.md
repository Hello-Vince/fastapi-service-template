# AGENTS.md — FastAPI Service Template

Guidance for AI coding agents and human contributors. Deep-dive context lives in `.cursor/rules/*.mdc`.

---

## Stack

Python 3.12 · FastAPI · Motor (async MongoDB) · Celery (RabbitMQ broker + Redis result backend) · `--pool=threads --concurrency=50` · Pydantic 2.x · structlog · Poetry + poethepoet.

### Module Map

```
shared/     # Cross-cutting (DB, config, auth, enums, exceptions, rate limit)
users/      # Local JWT auth — register / login / me
items/      # Example 5-file CRUD domain (tenant-scoped)
workers/    # Celery app, beat schedule, sample tasks
```

Three processes must all be running for full functionality: API (`main.py` on port 8002), Celery worker, Celery Beat. Data stores come from local Docker (`poe infra` or `poe stack`).

---

## Commands

```bash
poe install          # Install dependencies
poe infra            # Start local Docker Mongo + Redis + RabbitMQ
poe stack            # Full docker compose stack (api + worker + beat + flower)
poe stack-down       # Tear down the compose stack
poe dev              # Run API on host with hot-reload (port 8002)
poe worker           # Run Celery worker on host
poe beat             # Run Celery Beat on host
poe test             # Run all tests
poe unit             # Unit tests only (mongomock-motor — no Docker needed)
poe it               # Integration tests (testcontainers Mongo)
poe format           # Lint + format (ruff)
poe typecheck        # Static type check (mypy)
poe check            # lint + format-check + typecheck
poe hooks-install    # Install pre-commit hooks
```

**Local Docker only.** There is no remote / Atlas DB. Compose hardcodes
in-network Mongo/Redis/RabbitMQ URLs so a host `.env` cannot point containers
at a network database. Host-side `poe dev` uses the localhost ports published
by `poe infra` (see `.env.example`).

| Service | Host port |
|---------|-----------|
| API | 8002 |
| MongoDB | 27019 |
| Redis | 6381 |
| RabbitMQ | 5673 (UI 15673) |
| Flower | 5556 |
---

## Auth

Local users + JWT (HS256):

- `POST /auth/register` — create user, return access token
- `POST /auth/login` — verify argon2 password, return access token
- `GET /auth/me` — current user (Bearer required)

`AuthContext` (`user_id`, `tenant_id`, `token`, optional `permission`) is extracted by `get_auth_context()`. Claims: `sub` = user_id, `tenant_id`, `aud` = `"Api"`.

`JWT_SECRET` is required at startup (fail-fast when empty outside tests).

---

## Logging Rules (CRITICAL)

`logger.error()` should only be used for true system failures (DB unavailable, critical invariant violated). It triggers Sentry alerts.

| Level | When to Use |
|-------|------------|
| `error` | Internal system failures requiring immediate investigation |
| `warning` | Expected external failures, CAS conflicts, rate limits |
| `info` | Normal operations |
| `debug` | Diagnostic details |

---

## Concurrency Checklist

1. **Never transition out of a terminal state.** Check `is_terminal` before writing status.
2. **Use CAS for status / version writes.** Pass `expected_version` (or `expected_status`) on mutating writes. Handle `None` return (CAS miss).
3. **Re-read after external calls.** Status may have changed during the I/O wait.
4. **Workers validate status before acting.** Re-validate at the start of every Celery task.
5. **Use correct `previous_status` in history entries.** Always read the actual current status.
6. **Handle CAS conflicts by context.** API → `ConflictError`; worker → log warning + skip.
7. **Optimistic locking.** Every mutation `$inc: {version: 1}`. Every read returns `version`. Conditional writes filter on `expected_version`.

See [.cursor/rules/concurrency.mdc](.cursor/rules/concurrency.mdc).

---

## Commit Message Convention

```
<type>(<scope>): PROJ-### <imperative summary, ≤72 chars>
```

Allowed types: `feat` · `fix` · `refactor` · `perf` · `test` · `docs` · `chore` · `build` · `ci`.
Replace `PROJ` with your project key. Enforced by `conventional-pre-commit`.

---

## Adding New Environment Variables — four-step rule

When you add a field to `Settings`, the **same PR** must update:

1. **`shared/config.py`** — field with `validation_alias="UPPER_SNAKE"`
2. **`.env.example`** — documented line
3. **`docker-compose.yml`** — `x-app-environment` anchor (`${VAR:-default}`)
4. **K8s Deployment manifest** — call out in the PR description

---

## ID Format & Collections

All document IDs use **UUID v4**. Collections: `users`, `items`. Indexes are declarative in `shared/database.py::INDEX_DEFINITIONS` and applied on every startup.

---

## Universal Common Gotchas

- **Motor is async.** All MongoDB operations must use `await`.
- **UUID IDs.** Not MongoDB ObjectIds.
- **Repositories scope by `tenant_id`.** Use `*_unscoped` variants only for workers/webhooks with no auth context.
- **Celery + async.** All async work in tasks goes through `workers._async_compat.run_async(coro)`.
- **`version` field is bumped on every mutating write.** Include `$inc: {"version": 1}`.
- **Response datetimes use `UtcDatetime`**, NOT bare `datetime`.
- **Enums live in `shared/enums/`.** Do not define enums in service/model/route files.
- **Swagger auth.** Use Authorize, enter token without "Bearer " prefix.

---

## Keep the rules current

Treat `.cursor/rules/*.mdc` and this `AGENTS.md` as first-class deliverables. Update them in the same PR as the code change when you discover gotchas, introduce patterns, or add system invariants. See [.cursor/rules/rule-maintenance.mdc](.cursor/rules/rule-maintenance.mdc).

---

## Where to look for deeper context

| What you're working on | Open / edit |
|---|---|
| Rule / AGENTS.md maintenance | [.cursor/rules/rule-maintenance.mdc](.cursor/rules/rule-maintenance.mdc) |
| Concurrency, repository writes | [.cursor/rules/concurrency.mdc](.cursor/rules/concurrency.mdc) |
| Coding patterns | [.cursor/rules/coding-patterns.mdc](.cursor/rules/coding-patterns.mdc) |
| Commit / PR format | [.cursor/rules/commit-convention.mdc](.cursor/rules/commit-convention.mdc) |
| Env vars, beat cadences | [.cursor/rules/runtime-env.mdc](.cursor/rules/runtime-env.mdc) |
| Rate limiting | [.cursor/rules/rate-limiting.mdc](.cursor/rules/rate-limiting.mdc) |
| Mongo indexes | [.cursor/rules/index-management.mdc](.cursor/rules/index-management.mdc) |
| Local JWT auth | [.cursor/rules/auth.mdc](.cursor/rules/auth.mdc) |
| Celery threads pool | [.cursor/rules/worker-pool-history.mdc](.cursor/rules/worker-pool-history.mdc) |
| Validation helpers | [.cursor/rules/validation-rules.mdc](.cursor/rules/validation-rules.mdc) |
