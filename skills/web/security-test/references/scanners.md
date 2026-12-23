# Scanners

Checked on 2026-12-23 against documentation and source code, not tried in a run. Read the help of the installed version before a run: options change.

## Every scanner

- Take it at an exact version: through mise (skill `tooling`) or as the official image pinned by digest.
- Set the target by hand from the task.
- In an OpenAPI file, remove every URL of another host before a run: `servers` at every level and `$ref`.
- Redirects off, a rate limit on, results as JSON in a folder outside the repository. Where a tool has no such option, the section of the tool says what to do.
- A scanner that writes runs only on an instance whose whole data can be thrown away, for example a fresh one from `task up` (skill `local-dev`). On a shared test instance it is limited to `GET` and `HEAD`.
- Pass a session of a test account through the environment or a file, never as an argument that lands in a log.

| Tool | Covers | Options | Production |
|---|---|---|---|
| ZAP baseline (`zap-baseline.py`) | headers, cookies, passive findings | `-t <url> -J <file> --autooff -z "-config spider.postform=false -config spider.logoutAvoidance=true -config spider.thread=1"` | yes |
| ZAP API scan (`zap-api-scan.py`) | API against its OpenAPI file | `-t <file> -f openapi -O <url> -J <file>`, `-S` skips the active scan | only with `-S` and a file cut to `GET` and `HEAD` |
| Schemathesis (`st run`) | API against its OpenAPI file, ignored authentication | `<file> --url <url> --max-redirects 0 --rate-limit 5/s --exclude-method DELETE --report-json-path <file>` | no |
| Nuclei | known holes, exposed files, wrong configuration | `-u <url> -je <file> -dr -ni -rl 5` and the exclusions below. `-ni` stops callbacks to a server of a third party | no |
| testssl.sh | TLS | `--jsonfile <file>`. Production: only `-p -S -h`, without the vulnerability tests | with these options |
| osv-scanner, Trivy | dependencies and images | sends nothing to the application | not needed |

## ZAP

- `--autooff` is required with these settings. Without it the automation job sets `spider.postform` and `spider.logoutAvoidance` back to their defaults, and the spider submits `POST` forms.
- The baseline scan follows a redirect of its start URL. Give `-t` a URL that answers without one, and check it with a request that follows no redirect.
- A session: `-n <context file> -U <user>`.
- The API scan sends a request for every operation in the file, `POST` and `DELETE` included, also with `-S`. On a shared test instance and in production, cut the file to `GET` and `HEAD` and use `-S`.
- The API scan follows redirects to every host, and it has no rate limit option. Run it only where the network lets it reach the named hosts and nothing else. Elsewhere, report it as not run.
- `-O` takes a host name or a URL and replaces the server of the file.

## Schemathesis

- On a shared test instance: `--include-method GET --phases examples,fuzzing` instead of `--exclude-method DELETE`. The `coverage` phase sends methods the file does not declare, `DELETE` included, whatever `--include-method` says.
- A session: a header such as `Authorization = "Bearer ${API_TOKEN}"` under `headers` in a config file, passed as `st --config-file <file> run`.
- Always pass a config file of your own, empty without a session. Without it Schemathesis reads `schemathesis.toml` from the current folder and its parents.

## Nuclei

- It sends writing requests and has no option for `GET` and `HEAD` only. Run it only on an instance whose data can be thrown away.
- `-etags dos,intrusive,fuzz,bruteforce,default-login,creds-stuffing,osint,token-spray,third-party`. The first four load or change the target. `default-login` and `creds-stuffing` guess passwords. The last three send requests to other hosts.
- `-eid intercom-identity-misconfiguration,open-proxy-external,google-gemini-key-exposure,CVE-2021-40822`. These send requests to another host or make the target send one, and no tag above covers them.
- Templates change. Before a run, search the installed templates for fixed URLs of other hosts and exclude those too.
- A session: `-sf <file>`.

## Dependencies

- Releases of Trivy were compromised in March 2026 ([advisory](https://github.com/aquasecurity/trivy/security/advisories/GHSA-69fq-xp46-6x23)). Take an exact version.

## Documentation

- ZAP: [baseline scan](https://www.zaproxy.org/docs/docker/baseline-scan/), [API scan](https://www.zaproxy.org/docs/docker/api-scan/), [script with `--autooff`](https://github.com/zaproxy/zaproxy/blob/main/docker/zap-baseline.py), [spider settings](https://github.com/zaproxy/zap-extensions/blob/main/addOns/spider/src/main/java/org/zaproxy/addon/spider/SpiderParam.java), [automation job](https://github.com/zaproxy/zap-extensions/blob/main/addOns/spider/src/main/java/org/zaproxy/addon/spider/automation/SpiderJob.java), [OpenAPI import](https://github.com/zaproxy/zap-extensions/blob/main/addOns/openapi/src/main/java/org/zaproxy/zap/extension/openapi/network/Requestor.java)
- Schemathesis: [command line](https://schemathesis.readthedocs.io/en/stable/reference/cli/), [configuration](https://schemathesis.readthedocs.io/en/stable/reference/configuration/)
- Nuclei: [running](https://docs.projectdiscovery.io/opensource/nuclei/running), [templates](https://github.com/projectdiscovery/nuclei-templates)
- testssl.sh: [manual](https://github.com/testssl/testssl.sh/blob/3.2/doc/testssl.1.md)
- [osv-scanner](https://google.github.io/osv-scanner/), [Trivy](https://trivy.dev/)
