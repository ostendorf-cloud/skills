---
name: compatibility
description: "Backward compatibility: what counts as a public interface, how to deprecate, how to break, what to ask before 1.0.0. Use when renaming, removing or changing anything that users, clients or an installation rely on."
license: Apache-2.0
---

# compatibility

Build changes backward compatible. A break is allowed when marked.

## Public interface

- Chart values, configuration keys, environment variables, API routes and fields, CLI commands and flags, database schema, file formats, metric names and labels, exported Go code, host names.

## Which rule applies

- From 1.0.0 on: deprecate first. Remove in the next major version at the earliest.
- Before 1.0.0: ask the user once per pull request, before building, whether it must be compatible (`ask-user`). Say who runs the software and what would break.
- Answer yes: deprecate first. Remove in the next minor version at the earliest.
- Answer no: change it directly, as a marked break.
- The pull request states the question and the answer.

## Deprecate

- The old name keeps working. When both are set, the new one wins.
- Its use gives a warning with the replacement and the version that removes it:

| Interface | Warning |
|---|---|
| Configuration key, environment variable, file format | log at start |
| Chart value | `NOTES.txt`, the schema accepts both |
| API | `deprecated: true` and description in the spec |
| CLI | stderr |
| Go | `// Deprecated:` |
| Metric, host name | changelog only, serve old and new |

- The changelog has an entry with the same facts: `releases`.
- Database: `postgres`.

## Break

- Mark it as in `commit`. Removing a deprecated part is a break.
- The `BREAKING CHANGE:` footer says what stops working and the steps to take.

## Never

- Rename or remove in one step from 1.0.0 on.
- Give an old name a new meaning.

## Check

- A test uses the old name and sees the same result and the warning.
