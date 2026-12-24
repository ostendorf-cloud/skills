# Domains

Ask the RDAP server of the registry for each ending. Send plain requests, no account needed.

## Find the server

- `https://data.iana.org/rdap/dns.json` lists the endings with the base URL of their server. The request is `<base URL>domain/<name>.<ending>`.
- Some endings are missing in the list although their registry has a server. Known ones, tried in December 2026:
  - `de`: `https://rdap.denic.de/`
  - `io` and `sh`: `https://rdap.identitydigital.services/rdap/`
- No server in either place, for example `eu`: the status is `unknown`. Name the search page of the registry for the user.
- Never use a redirector such as `rdap.org`: it answers 404 for a taken name when it knows no server.

## Prove the server first

For each ending, before the candidates:

1. A name you know is taken gives 200.
2. A long random name gives 404.

One of them differs: every name of this ending is `unknown`.

## Ask

```sh
base=https://rdap.denic.de/
for name in known-taken.de random-qzxvkwplmr7.de candidate.de; do
  code=$(curl -sS -L -m 10 -o /dev/null -w '%{http_code}' "${base}domain/${name}")
  echo "${name} ${code}"
done
```

- 200: `taken`.
- 404: `not registered`.
- Anything else, also a timeout (`000`) or 429: try once more after a pause, then `unknown`.
- One server gets its requests one after the other. Different servers may run in parallel.
- `not registered` is not "free": a reserved or premium name gives 404 too. The registrar shows the price.
