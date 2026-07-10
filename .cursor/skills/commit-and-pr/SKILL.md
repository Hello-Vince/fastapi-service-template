---
name: commit-and-pr
description: >-
  Stages, commits, pushes, and opens a GitHub pull request for the current
  branch following the conventional-commit convention and the
  `.github/pull_request_template.md` body. Extracts the ticket key from
  the branch name (`bugfix/PROJ-XXX`, `feature/PROJ-XXX`), drafts the commit
  subject + body and the PR title + filled-in template body. Use when the user
  asks to commit, ship, open a PR, push and PR, or create a pull request.
---

# Commit + PR

## When to fire

Trigger on: "commit and open PR", "ship this", "open a PR", "push and PR".

Do NOT fire for code-review-only requests or when work isn't done.

## Workflow

1. Pre-flight: `git status`, `git diff`, `git log`, `git branch --show-current`
2. Extract ticket key from branch (`PROJ-###`) or ask
3. Read `AGENTS.md` commit convention + `.github/pull_request_template.md`
4. Stage files explicitly (never `git add -A`); commit via HEREDOC
5. On pre-commit auto-fix: amend only if HEAD is yours and unpushed; on rejection: new commit
6. Push with `-u` if needed
7. `gh pr create` with filled template; prefer `--base develop` (or `main` if no develop)

## Commit shape

```
<type>(<scope>): PROJ-### <imperative summary, ≤72 chars>

<body explaining WHY>
```

## Safety

- Never update git config
- Never force-push to main/master
- Never skip hooks unless user asks
- Never commit secrets (`.env`, credentials)
- Return commit SHA + PR URL when done
