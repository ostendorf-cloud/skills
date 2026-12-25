# Nuclei

Checked on 2026-12-23 against documentation and source code, not tried in a run. Read the help of the installed version before a run: options change.

The rules for every scanner are in `scanners.md`.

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

## Documentation

- Nuclei: [running](https://docs.projectdiscovery.io/opensource/nuclei/running), [templates](https://github.com/projectdiscovery/nuclei-templates), [port of a template](https://github.com/projectdiscovery/nuclei/blob/dev/pkg/protocols/common/contextargs/contextargs.go)
