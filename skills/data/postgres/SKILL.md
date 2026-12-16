---
name: postgres
description: "Schema, migration and query rules for PostgreSQL. Use when writing a migration, a query or code that talks to the database."
paths: "**/*.sql, **/sqlc.yaml"
license: Apache-2.0
---

# postgres

## Schema

- Tables plural, snake_case.
- Primary key `id uuid`, a UUIDv7.
- Times are `timestamptz`. Every table has `created_at` and `updated_at`.
- Rules live in the schema: foreign keys, `NOT NULL`, `CHECK`, `UNIQUE`.
- An enumeration is `text` with a `CHECK`.
- Every foreign key has an index.
- A row with history is never deleted. It gets a state or `deleted_at`.

## Migrations

- Numbered SQL files, forward only (example: `goose`).
- A merged migration is never edited. Fix forward with a new one.
- A migration works with the previous version of the program: add first, remove in a later release.
- Long locks are avoided: create an index `CONCURRENTLY`, add a constraint `NOT VALID` and validate after.

## Queries

- Queries are `.sql` files. Typed code is generated (example: `sqlc` with `pgx`).
- Always parameters.
- Several statements that belong together run in one transaction.
- Every list query has a `LIMIT` and a stable order.

## Never

- An ORM.
- `SELECT *`.
- SQL built by string concatenation.
- `timestamp` without time zone, `serial`, an enum type.
- A down migration.
- A query inside a loop when one query does it.

## Check

- Generating the query code again changes no file.
- Migrations apply to an empty database and to the schema of the last release.
