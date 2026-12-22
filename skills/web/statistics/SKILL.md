---
name: statistics
description: "Rules for visitor statistics on a site or app: off by default, level 1 without cookies, level 2 only after consent, all through the own domain. Use when adding or changing visitor statistics, analytics or page counting."
license: Apache-2.0
---

# statistics

## Levels

- `statistics_level`: `0` off (default), `1` level 1 only, `2` both. The project decides.
- `statistics_url` is the address of the statistics server, `statistics_id` the ID of the site. While one is empty, the level is `0`.
- All are run-time settings. The page never holds `statistics_url`.
- Level `0`: no script element, no request, no route.

## Level 1, without consent

- No cookie, no browser storage.
- Use only what the browser sends itself. No script reads device properties, such as screen size.
- Prefer counting from the requests the server or ingress gets anyway.
- A visitor is at most a hash per site with a salt that changes daily. Do not store the visitor's address.
- Before a site first turns it on, a lawyer checks the exact setup: `references/requirements.md` of skill `cookie-consent`.

## Level 2, after consent

- Cookies, returning visitors and paths through the site.
- Starts and ends by skill `cookie-consent`. Until then, and after a refusal, level 1 counts.
- A visitor counts in one level at a time.

## Both levels

- Script and data share one path prefix of the own domain, such as `/stats/`. Pass on only what the tool needs to collect.
- The policy of the site gets no exception.
- A session cookie and `Authorization` never reach the statistics server.
- Set the header with the visitor's address yourself.
- Page address and referrer go without query and fragment. An app sends the route pattern.

## Never

- Advertising, a profile across sites, data to a third party.
- A user ID, a session recording.
- A page that needs the script.

## Check

- A browser test per level: requests, cookies, storage as above, no policy violation.
