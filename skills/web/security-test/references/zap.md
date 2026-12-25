# ZAP

Checked on 2026-12-23 against documentation and source code, not tried in a run. Read the help of the installed version before a run: options change.

The rules for every scanner are in `scanners.md`.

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

## Documentation

- ZAP: [baseline scan](https://www.zaproxy.org/docs/docker/baseline-scan/), [API scan](https://www.zaproxy.org/docs/docker/api-scan/), [script with `--autooff`](https://github.com/zaproxy/zaproxy/blob/main/docker/zap-baseline.py), [how the scripts start ZAP](https://github.com/zaproxy/zaproxy/blob/main/docker/zap_common.py), [spider scope](https://github.com/zaproxy/zap-extensions/blob/main/addOns/spider/src/main/java/org/zaproxy/addon/spider/filters/DefaultFetchFilter.java), [context import](https://github.com/zaproxy/zaproxy/blob/main/zap/src/main/java/org/parosproxy/paros/model/Session.java), [spider settings](https://github.com/zaproxy/zap-extensions/blob/main/addOns/spider/src/main/java/org/zaproxy/addon/spider/SpiderParam.java), [automation job](https://github.com/zaproxy/zap-extensions/blob/main/addOns/spider/src/main/java/org/zaproxy/addon/spider/automation/SpiderJob.java), [OpenAPI import](https://github.com/zaproxy/zap-extensions/blob/main/addOns/openapi/src/main/java/org/zaproxy/zap/extension/openapi/network/Requestor.java)
