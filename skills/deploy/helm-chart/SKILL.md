---
name: helm-chart
description: "Rules for a Helm chart that ships with its application: place, values, labels, security defaults, checks, publishing as OCI. Use when creating or changing a chart or its release."
paths: "charts/**"
license: Apache-2.0
---

# helm-chart

## Place

- One chart per application at `charts/<name>/`, named like `name` in `Chart.yaml`.
- Tests in `tests/`, values for CI in `ci/`.

## Values

- Keys in camelCase. Flat over nested, maps over lists. Quote strings.
- Every value has a `# -- ` comment for `helm-docs`.
- Ship `values.schema.json`, `NOTES.txt` and a `README.md` generated with `helm-docs`.
- The image tag defaults to `appVersion`. A digest value overrides it.
- A secret is the name of an existing Secret.

## Templates

- One resource per file, dashed file names. Helper names start with the chart name.
- Every resource has the `app.kubernetes.io` labels and `helm.sh/chart`.
- Selectors use `name`, `instance` and `component` only.
- Hardened defaults: non-root, read-only root file system, no capabilities, no privilege escalation, seccomp `RuntimeDefault`.
- Every container has both probes.
- `resources` is empty, with examples in the comment.
- Exposure offers an Ingress and a Gateway API HTTPRoute, both off by default. Never a Gateway.
- Host and path of each component are values.

## Version and release

- The release sets `version` and `appVersion` to the version of the application.
- Publish as an OCI artifact to `ghcr.io/<owner>/charts/<name>` after the images exist. Registry paths in lower case.
- Sign the chart digest with keyless `cosign`.

## Never

- A secret value in `values.yaml` or in a template.
- A floating image tag.
- A packaged `.tgz` in the repository.
- A chart repository on GitHub Pages.
- Overwriting a version.
- A CRD without need.

## Check

- Each its own `check:<name>`: `ct lint` without the version increment check, `helm unittest`, `kubeconform` on the rendered output, and that `helm-docs` changes no file.
- `ct install` on a throwaway cluster, with the images built from the branch and loaded into the cluster.
