# Values for CI and kubeconform

## Values in `ci/`

- `minimal-values.yaml`: only what an install needs. Empty when the defaults are enough.
- `all-values.yaml`: every option on, every list and map filled.
- `hardening-off-values.yaml`: `hardeningEnabled: false` with own security contexts.
- Every file renders on its own and its name ends in `-values.yaml`: `ct lint` skips other names.

## kubeconform

- Run `kubeconform -strict` on the output of `helm template`, once per file in `ci/`.
- Never skip a missing schema.
- Read the schemas through `kubeconform -cache .task/kubeconform`, the same locally and in CI. Create the folder first and keep it out of Git.
- Pin every schema source to a commit, never to a branch or `default`: the cache is keyed by URL.
- One `-schema-location` that picks the source by API group. With two, every CRD is requested from the first one in each run, because a 404 is not cached.
- List every CRD group the chart renders in the `eq`:

```text
https://raw.githubusercontent.com/{{if eq .Group "gateway.networking.k8s.io" "monitoring.coreos.com"}}datreeio/CRDs-catalog/<commit>/{{.Group}}/{{.ResourceKind}}_{{.ResourceAPIVersion}}{{else}}yannh/kubernetes-json-schema/<commit>/{{.NormalizedKubernetesVersion}}-standalone{{.StrictSuffix}}/{{.ResourceKind}}{{.KindSuffix}}{{end}}.json
```

- A chart without CRDs drops the `if` and uses only the `yannh/kubernetes-json-schema` URL: an `eq` without a group fails.

### Cache in CI

- `actions/cache` keeps the folder, before the step that runs the check:

```yaml
- uses: actions/cache@<hash> # <version>
  with:
    path: .task/kubeconform
    key: kubeconform-${{ hashFiles('Taskfile.yaml', 'scripts/chart_kubeconform.py', 'charts/**') }}
    restore-keys: kubeconform-
```

- The job has `timeout-minutes: 30`, so the pauses fit.

### Refused downloads

- `scripts/chart_kubeconform.py` runs the check and reads `-output json`.
- Stop one `kubeconform` run after 90 seconds. A stopped run counts as a refused download and ends the try: check no further file before the next pause.
- Repeat only for a stopped run, or for a resource with `statusError` and a message that starts with `failed downloading schema`. Pauses: 30, 60, 120, 240 and 480 seconds. The cache keeps what arrived.
- One series of pauses for all files in `ci/` together, not one per file: otherwise the job limit ends the check first.
- `statusInvalid`, `could not find schema` and every other error fail at once.
- A download still refused after the last pause fails the check and names the schema. After a stopped run it names the values file and the limit instead. Never report it as passed or skipped.
- The tests fake `kubeconform` and the pause: refused then fine, refused to the end, stopped then fine, stopped to the end, invalid, missing schema.

### Existing repositories

- A check that still downloads without the cache changes when it fails on a download or when the chart changes next.
