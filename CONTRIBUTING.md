# Contributing

1. Copy `.env.example` → `.env` and set `JWT_SECRET` (≥32 chars).
2. `poe install && poe infra && poe hooks-install`
3. Make changes following the 5-file domain layout in `.cursor/rules/coding-patterns.mdc`.
4. `poe check && poe unit` before opening a PR.
5. Use conventional commits: `feat(items): PROJ-123 add soft-delete`.

See [AGENTS.md](AGENTS.md) for the full contributor contract.
