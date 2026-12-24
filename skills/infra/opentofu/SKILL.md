---
name: opentofu
description: "Rules for OpenTofu: one directory per root module, fixed file names, pinned providers, state and secrets, who applies. Use when writing or changing a .tf file."
paths: "**/*.tf, **/*.tfvars, **/.terraform.lock.hcl"
license: Apache-2.0
---

# opentofu

## Layout

- One directory and state per root module.
- Every root module has `providers.tf`, `variables.tf` and `outputs.tf`, even when empty.
- `providers.tf` holds the `terraform` block (`required_version`, `required_providers`, backend) and provider blocks.
- In a child module it holds only the `terraform` block, without a backend.
- Name resource files by topic: `repository.tf`, `dns_record.tf`.
- An `import` block that only adopts a resource lives in its module's `IMPORT.tf`. Delete it once applied.
- Before planning or writing one, check the provider's source at the pinned version: every resource type needs an importer. `tofu validate` does not check this.

## Code

- Pin `required_version` and provider versions exactly. Commit `.terraform.lock.hcl`.
- Names in snake_case. A resource name never repeats its type.
- Every variable and output has `description` and `type`.
- Alike resources use `for_each` over a map, never `count`.
- Tools and states share values only through the secret store: `references/values.md`.
- Generate secrets no third party issues, and write them to the secret store: `references/generated-secrets.md`.
- Other secrets are `sensitive` variables from the environment or secret store.

## Who does what

- An agent runs `tofu fmt`, `tofu init -backend=false`, `tofu validate` and `tflint`.
- With credentials it runs `tofu plan`, else asks the user.
- Only the user runs `tofu apply`.

## Never

- `main.tf`, `versions.tf`, `terraform_remote_state`.
- `tofu apply`, `tofu destroy`, `tofu state rm`, `tofu import` unless the user asks.
- A committed state, plan or `.tfvars` file with a secret.
- A literal secret, or one in a state without encryption and limited access.
- A manual change to what a resource can hold.
- `-target` as a habit. `-auto-approve`.

## Check

- `tofu fmt -check -recursive`, `tofu validate` and `tflint` pass per root module.
- A plan shows only intended changes.
