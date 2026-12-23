# Scanners

Checked on 2026-12-23 against documentation and source code, not tried in a run. Read the help of the installed version before a run: options change.

## Every scanner

- Take it at an exact version: through mise (skill `tooling`) or as the official image pinned by digest.
- Set the target by hand from the task.
- In an OpenAPI file, remove every URL of another host or port before a run: `servers` at every level and `$ref`.
- Redirects off, a rate limit on, results as JSON in a folder outside the repository. Where a tool has no such option, the section of the tool says what to do.
- A scanner that writes runs only on an instance whose whole data can be thrown away, for example a fresh one from `task up` (skill `local-dev`). On a shared test instance it is limited to `GET` and `HEAD`.
- Pass a session of a test account through the environment or a file, never as an argument that lands in a log.
- The result folder, context files and session files are secrets: they can hold a session of a test account and data of the application. Only the user who runs the test and the scanner can read them. Never attach them to the report. Delete them when the report is done.

| Tool | Covers | Options | Production |
|---|---|---|---|
| ZAP baseline (`zap-baseline.py`) | headers, cookies, passive findings | `-t <url> -n <context file> -J <file> --autooff -z "-config spider.postform=false -config spider.logoutAvoidance=true -config spider.thread=1"` | yes |
| ZAP API scan (`zap-api-scan.py`) | API against its OpenAPI file | `-t <file> -f openapi -O <url> -J <file>`, `-S` skips the active scan | only with `-S` and a file cut to `GET` and `HEAD` |
| Schemathesis (`st run`) | API against its OpenAPI file, ignored authentication | `<file> --url <url> --max-redirects 0 --rate-limit 5/s --exclude-method DELETE --report-json-path <file>` | no |
| Nuclei | known holes, exposed files, wrong configuration | `-u <url> -je <file> -dr -ni -rl 5`, and `-pt`, `-etags` and `-eid` as below. `-ni` stops callbacks to a server of a third party | no |
| testssl.sh | TLS | `--jsonfile <file>`. Production: only `-p -S -h`, without the vulnerability tests | with these options |
| osv-scanner, Trivy | dependencies and images | sends nothing to the application | not needed |

## ZAP

Both ZAP scripts start ZAP with a control API that has no key and accepts every address. Whoever reaches its port reads the recorded traffic, sessions included, and sends requests through ZAP.

- Run the script in the official image with a folder mounted at `/zap/wrk`, and give file names to `-t`, `-n` and `-J`. Outside the image the script starts ZAP with its port published.
- Never use the host network and never publish the ZAP port.
- Give the scan a container network of its own. For a local instance, put only the application and the scan in it, and use the name of the application there as the target, such as `http://app:8080`. Otherwise use an address of the host that the container reaches. `localhost` in the container is the container.
- That name or address must still lead to the instance the task names. Check it before the run.
- Remove the container after the run.

Baseline scan:

- `--autooff` is required with these settings. Without it the automation job sets `spider.postform` and `spider.logoutAvoidance` back to their defaults, and the spider submits `POST` forms.
- The script requests the URL of `-t` once and follows a redirect there. Then it drops the path and starts the spider at `/`. The spider stays inside the context. Give `-t` a URL that answers without a redirect, and check it with a request that follows none.
- Without a context the spider compares only the host name and follows links to other ports. Always pass `-n` with a context whose only include regex is the named scheme, host and port. Leave out a default port in `-t` and in the regex.
- The regex covers the whole URL. Escape every dot of the host: `http://test\.example\.com(/.*)?`. An unescaped dot also matches `test-example.com`.
- If the log says `Failed to load context file`, the script goes on without a context. Stop the scan.
- A session: add the user to the context and pass `-U <user>`.

API scan:

- It sends a request for every operation in the file, `POST` and `DELETE` included, also with `-S`. On a shared test instance and in production, cut the file to `GET` and `HEAD` and use `-S`.
- It follows redirects to every host, and it has no rate limit option. Run it only where the network lets it reach the named hosts and ports and nothing else. Elsewhere, report it as not run.
- `-O` takes a host name or a URL and replaces the server of the file.

A context file for the baseline scan:

```xml
<configuration>
  <context>
    <name>target</name>
    <desc></desc>
    <inscope>true</inscope>
    <incregexes>http://test\.example\.com(/.*)?</incregexes>
  </context>
</configuration>
```

## Schemathesis

- On a shared test instance: `--include-method GET --phases examples,fuzzing` instead of `--exclude-method DELETE`. The `coverage` phase sends methods the file does not declare, `DELETE` included, whatever `--include-method` says.
- A session: a header such as `Authorization = "Bearer ${API_TOKEN}"` under `headers` in a config file, passed as `st --config-file <file> run`.
- Always pass a config file of your own, empty without a session. Without it Schemathesis reads `schemathesis.toml` from the current folder and its parents.

## Nuclei

- It sends writing requests and has no option for `GET` and `HEAD` only. Run it only on an instance whose data can be thrown away.
- `-pt http` for an `http` target, `-pt http,ssl` for an `https` target. Without it `tcp` and `javascript` templates connect to the port written in the template, which is another service on the host.
- `-etags dos,intrusive,fuzz,bruteforce,default-login,creds-stuffing,osint,token-spray,third-party,ssrf`. The first four load or change the target. `default-login` and `creds-stuffing` guess passwords. `osint`, `token-spray` and `third-party` send requests to other hosts. `ssrf` makes the target send them.
- Tags and `-pt` do not cover every case. Before every run, search the request parts (`path`, `raw`, headers, body, payloads) of every template the run loads, which `-tl` with the same flags lists, and pass each hit to `-eid`:
  - a host other than the target, also inside a parameter or a body and URL-encoded (`%2F%2F`)
  - a port written in the template, such as `{{RootURL}}:9001` or `@Host: {{Host}}:9780`
  - a `tcp:` or `javascript:` block in an `http` template, which `-pt http` still runs
- A hit stays in the run only when nothing connects to it, such as an XML namespace or a redirect target that `-dr` does not follow. In doubt, exclude it.
- Examples of hits on 2026-12-23, not the whole list: `intercom-identity-misconfiguration`, `open-proxy-external`, `google-gemini-key-exposure`, `microstrategy-ssrf`, `retool-svg-xss`, `CVE-2018-8033`, `CVE-2020-5776`, `CVE-2021-40822`, `CVE-2023-1496`, `CVE-2024-29029`, `CVE-2025-58179` (other hosts), `openshift-oauth-proxy-panel`, `hpe-autopass-panel`, `unifi-nfc-credentials`, `CVE-2024-6396` (other ports), `CVE-2018-6882`, `CVE-2025-53770` (mixed protocols).
- A session: `-sf <file>`.

## Dependencies

- Releases of Trivy were compromised in March 2026 ([advisory](https://github.com/aquasecurity/trivy/security/advisories/GHSA-69fq-xp46-6x23)). The advisory names the release 0.69.4 and the Docker Hub images 0.69.5 and 0.69.6. A cache can still hold them. Take an exact version that is none of these.

## Documentation

- ZAP: [baseline scan](https://www.zaproxy.org/docs/docker/baseline-scan/), [API scan](https://www.zaproxy.org/docs/docker/api-scan/), [script with `--autooff`](https://github.com/zaproxy/zaproxy/blob/main/docker/zap-baseline.py), [how the scripts start ZAP](https://github.com/zaproxy/zaproxy/blob/main/docker/zap_common.py), [spider scope](https://github.com/zaproxy/zap-extensions/blob/main/addOns/spider/src/main/java/org/zaproxy/addon/spider/filters/DefaultFetchFilter.java), [context import](https://github.com/zaproxy/zaproxy/blob/main/zap/src/main/java/org/parosproxy/paros/model/Session.java), [spider settings](https://github.com/zaproxy/zap-extensions/blob/main/addOns/spider/src/main/java/org/zaproxy/addon/spider/SpiderParam.java), [automation job](https://github.com/zaproxy/zap-extensions/blob/main/addOns/spider/src/main/java/org/zaproxy/addon/spider/automation/SpiderJob.java), [OpenAPI import](https://github.com/zaproxy/zap-extensions/blob/main/addOns/openapi/src/main/java/org/zaproxy/zap/extension/openapi/network/Requestor.java)
- Schemathesis: [command line](https://schemathesis.readthedocs.io/en/stable/reference/cli/), [configuration](https://schemathesis.readthedocs.io/en/stable/reference/configuration/)
- Nuclei: [running](https://docs.projectdiscovery.io/opensource/nuclei/running), [templates](https://github.com/projectdiscovery/nuclei-templates), [port of a template](https://github.com/projectdiscovery/nuclei/blob/dev/pkg/protocols/common/contextargs/contextargs.go)
- testssl.sh: [manual](https://github.com/testssl/testssl.sh/blob/3.2/doc/testssl.1.md)
- [osv-scanner](https://google.github.io/osv-scanner/), [Trivy](https://trivy.dev/)
