---
name: http-api
description: "Rules for an HTTP API: OpenAPI first, generated code, REST shape, errors, pagination. Use when adding or changing an endpoint, the OpenAPI file or an API client."
paths: "**/openapi.yaml, api/**"
license: Apache-2.0
---

# http-api

## Order of work

1. Change `api/openapi.yaml`. It is the source.
2. Generate server types and interfaces (example: `oapi-codegen`) and the TypeScript client (example: `openapi-typescript`).
3. Implement the generated interface.

## Shape

- The service serves `/v1/...` and does not know where it is mounted. A shared origin may proxy a prefix such as `/api` to it. The `servers` entry of the spec carries that prefix.
- Resources plural, kebab-case.
- JSON fields snake_case.
- IDs are UUIDv7. Times are RFC 3339 in UTC.
- Lists: `limit` and `cursor` in, `items` and `next_cursor` out.
- An action that is not CRUD is a `POST` on a sub-resource: `/tasks/{id}/approve`.
- Errors are `application/problem+json` with a stable `code` from a list in the spec.
- `detail` carries the reason of a refusal, written for a person. A client shows it and branches on `code` only.
- An unknown path gets 404. A known path with a wrong method gets 405 with `Allow`. Both are such errors.
- Every operation has `operationId`, summary, description and an example.
- Authentication, validation, limits and CORS: skill `web-security`.

## Never

- Edit generated code.
- Hand-write a type the spec defines.
- From 1.0.0 on, a breaking change inside `v1`: no removed field, no changed type, no new required input. It goes into `/v2`, and `v1` is deprecated. Before 1.0.0: `compatibility`.
- Offset pagination.
- An error with status 200.
- Internal error text, a stack trace or SQL in a response.

## Check

- Generating again changes no file.
- A linter for OpenAPI passes on the spec (example: `vacuum`, with its rule `camel-case-properties` off).
