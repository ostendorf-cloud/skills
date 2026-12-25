# Scanners

Checked on 2026-12-23 against documentation and source code, not tried in a run. Read the help of the installed version before a run: options change.

## Every scanner

- ZAP: read `zap.md` before a run. Nuclei: read `nuclei.md` before a run.
- Take it at an exact version: through mise (skill `tooling`) or as the official image pinned by digest.
- Set the target by hand from the task.
- In an OpenAPI file, remove every URL of another host or port before a run: `servers` at every level and `$ref`.
- Redirects off, a rate limit on, results as JSON in a folder outside the repository. Where a tool has no such option, the section or file of the tool says what to do.
- A scanner that writes runs only on an instance whose whole data can be thrown away, for example a fresh one from `task up` (skill `local-dev`). On a shared test instance it is limited to `GET` and `HEAD`.
- Pass a session of a test account through the environment or a file, never as an argument that lands in a log.
- The result folder, context files and session files are secrets: they can hold a session of a test account and data of the application. Only the user who runs the test and the scanner can read them. Never attach them to the report. Delete them when the report is done.

| Tool | Covers | Options | Production |
|---|---|---|---|
| ZAP baseline (`zap-baseline.py`) | headers, cookies, passive findings | `-t <url> -n <context file> -J <file> --autooff -z "-config spider.postform=false -config spider.logoutAvoidance=true -config spider.thread=1"` | yes |
| ZAP API scan (`zap-api-scan.py`) | API against its OpenAPI file | `-t <file> -f openapi -O <url> -J <file>`, `-S` skips the active scan | only with `-S` and a file cut to `GET` and `HEAD` |
| Schemathesis (`st run`) | API against its OpenAPI file, ignored authentication | `<file> --url <url> --max-redirects 0 --rate-limit 5/s --exclude-method DELETE --report-json-path <file>` | no |
| Nuclei | known holes, exposed files, wrong configuration | `-u <url> -je <file> -dr -ni -rl 5`, and `-pt`, `-etags` and `-eid` as in `nuclei.md`. `-ni` stops callbacks to a server of a third party | no |
| testssl.sh | TLS | `--jsonfile <file>`. Production: only `-p -S -h`, without the vulnerability tests | with these options |
| osv-scanner, Trivy | dependencies and images | sends nothing to the application | not needed |

## Schemathesis

- On a shared test instance: `--include-method GET --phases examples,fuzzing` instead of `--exclude-method DELETE`. The `coverage` phase sends methods the file does not declare, `DELETE` included, whatever `--include-method` says.
- A session: a header such as `Authorization = "Bearer ${API_TOKEN}"` under `headers` in a config file, passed as `st --config-file <file> run`.
- Always pass a config file of your own, empty without a session. Without it Schemathesis reads `schemathesis.toml` from the current folder and its parents.

## Dependencies

- Releases of Trivy were compromised in March 2026 ([advisory](https://github.com/aquasecurity/trivy/security/advisories/GHSA-69fq-xp46-6x23)). The advisory names the release 0.69.4 and the Docker Hub images 0.69.5 and 0.69.6. A cache can still hold them. Take an exact version that is none of these.

## Documentation

- Schemathesis: [command line](https://schemathesis.readthedocs.io/en/stable/reference/cli/), [configuration](https://schemathesis.readthedocs.io/en/stable/reference/configuration/)
- testssl.sh: [manual](https://github.com/testssl/testssl.sh/blob/3.2/doc/testssl.1.md)
- [osv-scanner](https://google.github.io/osv-scanner/), [Trivy](https://trivy.dev/)
