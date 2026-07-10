<!--
Thanks for the contribution! Fill in each section below from the diff.
-->

## Summary

<!--
Link the ticket and give a 1–3 sentence "what + why".
-->

Closes / Refs: PROJ-

## Type of change

- [ ] `feat` — new user-visible capability
- [ ] `fix` — bug fix
- [ ] `refactor` — internal restructure, no behaviour change
- [ ] `perf` — performance improvement
- [ ] `test` — test-only changes
- [ ] `docs` — documentation-only changes
- [ ] `chore` — tooling, dependency bumps, repo housekeeping
- [ ] `build` — Dockerfile, packaging, build settings
- [ ] `ci` — GitHub Actions, pre-commit config, CI scripts

## Concurrency / safety checklist

<!--
Required only if this PR touches status transitions, repository writes,
or worker tasks. Otherwise skip this section.
-->

- [ ] Read AGENTS.md "Concurrency & Race Condition Rules"
- [ ] Used CAS (`expected_status` / `expected_version`) on mutating writes
- [ ] Re-read documents after external API calls
- [ ] Worker tasks re-validate status at the start
- [ ] No new `logger.error()` for expected external failures

## Test plan

- [ ] `poe check` (lint + format-check + typecheck)
- [ ] `poe unit` (unit tests)
- [ ] `poe it` (integration tests; required if this PR touches DB schema or worker code)
- [ ] Manual verification:

## Rule / docs maintenance

- [ ] Captured non-obvious gotchas / constraints / invariants in the relevant `.cursor/rules/*.mdc`
- [ ] Promoted a pattern reused in 3+ places to a rule entry
- [ ] Updated an existing rule whose code path I touched so it stays accurate
- [ ] Added a new `.cursor/rules/<topic>.mdc` and registered it in AGENTS.md
- [ ] No rule updates needed — change is self-documenting / covered by existing rules

## Rollout / migration notes

- Env vars added: <!-- list, or "none" -->
- Schema / index changes: <!-- list, or "none" -->
- Other deploy notes: <!-- list, or "none" -->
