---
name: cloudflare
description: "Rules for Cloudflare: proxy, SSL mode, origin certificates, host names, zone settings. Use when adding a public host, a DNS record, a certificate or a zone setting."
license: Apache-2.0
---

# cloudflare

## Hosts

- Every public web host runs through the Cloudflare proxy.
- A host name has exactly one label below the zone: `docs.example.com`. Deeper structure goes into paths.
- A product has its landing page on the product domain and its documentation on `docs.<domain>`. Never the documentation under a path of the landing host.
- A public certificate through ACME is only for hosts that cannot run through the proxy: SSH, the Kubernetes API, mail, machine host names. Their records are DNS only.

## Origin

- SSL mode is Full (strict).
- The origin serves a Cloudflare origin certificate.
- Authenticated Origin Pulls are on. The origin rejects requests without the Cloudflare client certificate.
- The private key of the origin certificate is a secret. It follows the `openbao` skill.

## Zone

- Zones, records and zone settings live in code only, in OpenTofu. See the `opentofu` skill.
- Always Use HTTPS is on.
- Minimum TLS version is 1.2. TLS 1.3 is on.
- HSTS is on, with subdomains.
- DNSSEC is on.

## Never

- A record two levels deep below the zone, such as `a.b.example.com`.
- An unproxied public web host.
- A setting changed in the dashboard.
- SSL mode Flexible, or Full without strict.
- The private key of the origin certificate in a file in the repository or as a value in code.

## Check

- Every proxied record has a host name with one label below the zone.
- A plan shows no drift in zone settings.
