# FastAPI Service Template

Greenfield FastAPI + Motor + Celery scaffold with local JWT auth and an example CRUD domain.

**All data stores are local Docker** — no Atlas / staging / network DB required.

## Quick start (hybrid: Docker infra + host API)

```bash
cp .env.example .env
# Edit JWT_SECRET if you want (≥32 chars)
poe install
poe infra          # mongodb + redis + rabbitmq on localhost
poe hooks-install
poe dev            # API on http://localhost:8002
```

## Full stack in Docker

```bash
cp .env.example .env
poe stack          # or: docker compose up --build -d
```

| Service | Host port |
|---------|-----------|
| API / Swagger | http://localhost:8002/docs |
| MongoDB | `localhost:27019` |
| Redis | `localhost:6381` |
| RabbitMQ AMQP | `localhost:5673` |
| RabbitMQ UI | http://localhost:15673 |
| Flower | http://localhost:5556 |

Ports are offset from common defaults so this stack can run next to another project.

## Auth flow

1. `POST /auth/register` with `{ "email", "password", "tenant_id" }` → JWT
2. Click **Authorize** in Swagger, paste the token
3. Call `GET /items`, `POST /items`, etc.

## Layout

See [AGENTS.md](AGENTS.md) for the module map, commands, concurrency rules, and agent guidance.

## Moving to its own repo

This folder is self-contained. When ready:

```bash
mv fastapi-service-template /path/to/new-repo
cd /path/to/new-repo
git init
```

No coupling to the parent Poetry project or CI.
