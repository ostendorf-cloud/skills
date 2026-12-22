---
name: opentofu
description: "Rules for OpenTofu: one directory per root module, fixed file names, pinned providers, state and secrets, who applies. Use when writing or changing a .tf file."
paths: "**/*.tf, **/*.tfvars, **/.terraform.lock.hcl"
license: Apache-2.0
---

# opentofu

## Layout

- One directory and one state per root module.
- Every root module has `providers.tf`, `variables.tf` and `outputs.tf`, even when empty.
- `providers.tf` holds the `terraform` block (`required_version`, `required_providers`, backend) and the provider blocks.
- A child module's `providers.tf` holds only the `terraform` block, without a backend.
- Resources live in files named by topic: `repository.tf`, `dns_record.tf`.
- Commit `.terraform.lock.hcl`.
- An `import` block that only adopts a resource lives in `IMPORT.tf` of its module. Delete it once applied.

## Code

- Pin `required_version` and every provider version exactly.
- Names in snake_case. A resource name never repeats its type.
- Every variable and output has a `description` and a `type`.
- Alike resources come from `for_each` over a map, never `count`.
- Tools and states share values only through the secret store: `references/values.md`.
- Generate a secret that no third party issues, and write it to the secret store: `references/generated-secrets.md`.
- Any other secret is a `sensitive` variable, fed from the environment or the secret store.

## Who does what

- An agent runs `tofu fmt`, `tofu init -backend=false`, `tofu validate` and `tflint`.
- It runs `tofu plan` when its environment has credentials, else asks the user.
- Only the user runs `tofu apply`.

## Never

- `main.tf`, `versions.tf`.
- `terraform_remote_state`.
- `tofu apply`, `tofu destroy`, `tofu state rm`, `tofu import` unless the user asks.
- A state, plan or `.tfvars` file with a secret in the repository.
- A secret as a literal, or in a state without encryption and limited access.
- A setting changed by hand that a resource can hold.
- `-target` as a habit. `-auto-approve`.

## Check

- `tofu fmt -check -recursive`, `tofu validate` and `tflint` pass for every root module.
- A plan shows only what the change intends.
