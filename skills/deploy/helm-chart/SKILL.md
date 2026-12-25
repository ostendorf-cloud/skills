---
name: helm-chart
description: "Rules for a Helm chart that ships with its application: place, values, labels, security defaults, checks, publishing as OCI. Use when creating or changing a chart or its release."
paths: "charts/**"
license: Apache-2.0
---

# helm-chart

## Place

- One chart per application at `charts/<name>/`, named as in `Chart.yaml`.
- Tests in `tests/`, values for CI in `ci/`: `references/checks.md`.

## Values

- Keys in camelCase. Flat over nested, maps over lists. Quote strings. Renaming one: `compatibility`.
- Every value has a `# -- ` comment for `helm-docs`.
- Ship `values.schema.json`, `NOTES.txt` and a `helm-docs` `README.md`.
- A secret is an existing Secret's name.
- Standard values: `references/standard-values.md`. Label helper: `references/label-helper.md`.

## Templates

- One resource per file, dashed names. Helper names start with the chart name.
- Every resource has `app.kubernetes.io` labels, `helm.sh/chart` and `additionalLabels`.
- `podLabels` and `podAnnotations` go on the pod template, never on the Deployment.
- Selectors use `name`, `instance` and `component` only, never an additional label.
- Hardening is on by default: non-root, read-only root file system, no capabilities, no privilege escalation, seccomp `RuntimeDefault`. `hardeningEnabled` switches it off: `references/hardening.md`.
- Every container has both probes.
- Shutdown, NetworkPolicy and test pod: `references/service.md`.
- Offer an Ingress and a Gateway API HTTPRoute, both off by default. Never a Gateway.
- Host and path of each component are values.

## Version and release

- The release sets `version` and `appVersion` to the application version.
- Publish as OCI to `ghcr.io/<owner>/charts/<name>` after the images exist, in lower case.
- Sign the digest with keyless `cosign`.

## Never

- A secret value in `values.yaml` or in a template.
- A floating image tag.
- A packaged `.tgz` in the repository.
- A chart repository on GitHub Pages.
- Overwriting a version.
- A CRD without need.

## Check

- Each its own `check:<name>`: `ct lint` without version increment check, `helm unittest`, `kubeconform`, `helm-docs` changing no file.
- Installation test in CI: `references/install-test.md`.
- Install into a real cluster before the first release.
