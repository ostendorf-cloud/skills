# Values for CI and kubeconform

## Values in `ci/`

- `minimal-values.yaml`: only what an install needs. Empty when the defaults are enough.
- `all-values.yaml`: every option on, every list and map filled.
- `hardening-off-values.yaml`: `hardeningEnabled: false` with own security contexts.
- Every file renders on its own and its name ends in `-values.yaml`: `ct lint` skips other names.

## kubeconform

- Run `kubeconform -strict` on the output of `helm template`, once per file in `ci/`.
- Schemas: `default`, then a CRD catalog for resources such as the HTTPRoute.
- Pin the catalog URL to a commit, never to a branch.
- Never skip a missing schema.
