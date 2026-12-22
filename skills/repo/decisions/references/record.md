# Sample record

Front matter:

- `status`: `proposed`, `accepted`, `superseded` or `retired`.
- `superseded_by`: only when superseded.
- `retired_to`: only when retired.
- `date`.

Sections: Context, Options, Decision, Consequences.

`decisions/` sits at the repository root because `docs/` holds user documentation built by duxt.

File `decisions/0003-store-sessions-in-postgres.md`:

```markdown
---
status: accepted
date: 2026-03-14
---

# Store sessions in PostgreSQL

## Context

The service needs sessions that survive a restart. It already runs PostgreSQL.

## Options

- Redis: fast, but a second backing service to run and back up.
- PostgreSQL: one more table, slower by a few milliseconds.

## Decision

Store sessions in PostgreSQL.

## Consequences

- No Redis in `compose.yaml` or the chart.
- Expired sessions need a periodic delete.
```

A superseded record keeps its content and changes only its front matter:

```markdown
---
status: superseded
superseded_by: 0007-move-sessions-to-redis
date: 2026-03-14
---
```

A retired record keeps its content too:

```markdown
---
status: retired
retired_to: skill scripts
date: 2026-03-14
---
```
