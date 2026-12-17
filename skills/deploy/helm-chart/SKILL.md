---
name: helm-chart
description: "Rules for a Helm chart that ships with its application: place, values, labels, security defaults, checks, publishing as OCI. Use when creating or changing a chart or its release."
paths: "charts/**"
license: Apache-2.0
---

# helm-chart

## Place

- One chart per application at `charts/<name>/`. The directory name equals `name` in `Chart.yaml`.
- Chart tests in `charts/<name>/tests/`, values for CI in `charts/<name>/ci/`.

## Values

- Keys in camelCase. Flat over nested, maps over lists. Quote strings.
- Every value has a `# -- ` comment, the form `helm-docs` reads.
- Ship `values.schema.json`, `NOTES.txt` and a `README.md` generated with `helm-docs`.
- The image tag defaults to `appVersion`. A digest value overrides it.
- A secret is a reference to an existing Secret by name.

## Templates

- One resource per file, dashed file names. Helper names start with the chart name.
- Every resource has `app.kubernetes.io/name`, `instance`, `version`, `component`, `managed-by` and `helm.sh/chart`.
- Selectors use `name`, `instance` and `component` only.
- Hardened defaults: non-root, read-only root file system, all capabilities dropped, no privilege escalation, seccomp `RuntimeDefault`.
- Every container has liveness and readiness probes.
- `resources` is empty, with examples in the comment.

## Version and release

- `version` and `appVersion` equal the release version of the application. The release sets both.
- Publish as an OCI artifact to `ghcr.io/<owner>/charts/<name>` in the release workflow, after the images exist. Registry paths in lower case.
- Sign the chart digest with keyless `cosign`.

## Never

- A secret value in `values.yaml` or in a template.
- A floating image tag.
- A packaged `.tgz` in the repository.
- A classic chart repository on GitHub Pages.
- Overwriting a published version.
- A CRD without need.

## Check

- Each its own `check:<name>`: `ct lint` without the version increment check, `helm unittest`, `kubeconform` on the rendered output, and that `helm-docs` changes no file.
- `ct install` on a throwaway cluster, with the images built from the branch and loaded into the cluster.
