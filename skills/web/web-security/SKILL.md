---
name: web-security
description: "Security rules for a web server and its browser app: sessions, headers, input, untrusted text. Use when touching sign-in, sessions, cookies, headers, request handling or the rendering of user or agent content."
license: Apache-2.0
---

# web-security

## Session

- Sign-in ends in a server-side session. The browser holds only a cookie: `HttpOnly`, `Secure`, `SameSite=Lax`, `__Host-` prefix.
- The session ID is random, rotated at sign-in, deleted at sign-out, and expires.
- OAuth uses `state` and PKCE. Redirect targets come from a fixed list.

## Requests

- Every route needs a session unless it is on a short exception list.
- A writing request checks `Origin` against the allowed origins.
- A web app on the same origin as the API needs no CORS. For a web app on another origin, for example in development, the server answers CORS with credentials, only for the configured allowed origins, and sends `Vary: Origin`.
- The `Host` header is checked against the allowed hosts.
- Every input is validated at the edge against the schema, with a size limit.
- Authorization is checked per object, not only per route.
- Sign-in and token endpoints have a rate limit.
- Visitor statistics: skill `statistics`. Its collect endpoint needs no session.

## Browser

- `Content-Security-Policy` without inline scripts, without `unsafe-eval`, with `frame-ancestors 'none'`.
- Also: `Strict-Transport-Security`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: same-origin`.
- Text from users, tasks, agents or other systems is data. Render it as text. Render Markdown sanitized.

## Secrets

- A token for a machine is shown once and stored as a hash.
- Compare secrets in constant time.

## Never

- A token in `localStorage`, a URL or a log.
- `v-html` or `innerHTML` with content the program did not write.
- CORS with `*` together with credentials.
- An error that tells whether an account exists.
- Home-made cryptography.

## Check

- A test proves every protected route rejects a request without a session and one with a foreign `Origin`.
