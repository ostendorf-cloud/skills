---
name: local-dev
description: "Every application runs locally: task dev for development with reload, task up for the built images. Use when adding a component, a backing service or a setting, and when changing compose.yaml."
paths: "**/compose.yaml, **/Taskfile.yaml, build/**"
license: Apache-2.0
---

# local-dev

## Two ways to run

- `task dev`: backing services through Compose, every component as its development server with reload.
- `task up`: builds the images and runs the whole application from them through Compose. This is what ships.
- `task down` stops the Compose services, `task reset` also removes the volumes. Both pass the profile.
- Both need only `mise install`, a container engine and the documented credentials.

## Compose

- One `compose.yaml` at the root. Backing services always start. Components carry the profile `app`, which `task up` turns on.
- The Compose command is the Taskfile variable `COMPOSE`, default `docker compose`. The environment overrides it, for example `COMPOSE="podman compose"`.
- A component names its build: `build: {context: ., dockerfile: build/<image>/Containerfile}`.
- Images of backing services have their full version and digest.
- Every service has a health check. A `scratch` image checks itself through a subcommand of its program.
- A service waits for what it needs with `condition: service_healthy`.
- Ports of Compose services and of development servers are bound to `127.0.0.1` and listed in the documentation.
- Migrations run as a one-shot service without a profile, before the server in both ways. Seed data can run twice without harm.
- A sign-in that needs an outside provider gets a Compose service that imitates the provider. The application only gets its address.
- A new component, service or required setting is added to `compose.yaml` in the same pull request.

## Never

- `docker-compose.yml`. The file is `compose.yaml`.
- A real secret or a production address in `compose.yaml`.
- A local-only code path in the application.

## Check

- `task reset`, then `task up`: the application answers its health endpoints and the main path works in the browser. Then the same with `task dev`.
