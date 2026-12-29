---
status: accepted
date: 2026-12-29
---

# Use the full width in web apps

## Context

A narrow, left-aligned frame leaves much of a wide screen empty, even when a view has data or controls that could use the space.

## Options

- Cap the main content width. This keeps the layout consistent across desktop widths but leaves unused space on wide screens.
- Adapt the layout to the available width. This lets data views show more at once and gives detail views room for related information.

## Decision

Teach adaptive app layouts in `web-design`. Data views fill the available width. Detail pages and forms use adjacent space for related content, with fields sized to their inputs. Running text stays centered at a readable line length.

## Consequences

- Remove the blanket width limit for forms from `web-app` and refer to `web-design`.
- Include 1920px and 2560px viewport screenshots in app interface reviews.
