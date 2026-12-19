---
name: opentofu
description: "Rules for OpenTofu: one directory per root module, fixed file names, pinned providers, state and secrets, who applies. Use when writing or changing a .tf file."
paths: "**/*.tf, **/*.tfvars, **/.terraform.lock.hcl"
license: Apache-2.0
---

# opentofu

## Layout

- One directory per root module, for example `github/`, `cloudflare/`, `hetzner/`. Each has its own state.
- Every root module has `providers.tf`, `variables.tf` and `outputs.tf`, also when one is empty.
- `providers.tf` holds the `terraform` block (`required_version`, `required_providers`, backend) and the provider blocks.
- Resources live in files named by topic: `repository.tf`, `ruleset.tf`, `dns_record.tf`.
- Commit `.terraform.lock.hcl`.
- An `import` block that only adopts a resource lives in `IMPORT.tf` of its module. Delete it once applied.

## Code

- Pin `required_version` and every provider version exactly.
- Names in snake_case. A resource name never repeats its type.
- Every variable and output has a `description` and a `type`.
- Many alike resources come from one `for_each` over a map, never from `count`.
- Tools and states share values only through the secret store: `references/values.md`.
- A secret is a variable with `sensitive = true`, fed from the environment or the secret store.

## Who does what

- An agent writes code and runs `tofu fmt`, `tofu init -backend=false`, `tofu validate` and `tflint`.
- It runs `tofu plan` with credentials in its environment, else asks the user for the plan.
- Only the user runs `tofu apply`.

## Never

- `main.tf`, `versions.tf`.
- `terraform_remote_state`.
- `tofu apply`, `tofu destroy`, `tofu state rm`, `tofu import` without the user asking for that command.
- A state file, a plan file or a `.tfvars` file with a secret in the repository.
- A secret as a literal.
- A setting changed by hand in a web console or with a CLI that a resource can hold.
- `-target` as a habit. `-auto-approve`.

## Check

- `tofu fmt -check -recursive`, `tofu validate` and `tflint` pass for every root module.
- A plan after the change shows only what the change intends.
