# Check of the mount names

A precondition on the resource that creates the mounts. It compares the whole last part, so `api-tokens` passes and `tokens` fails. `tofu plan` evaluates it, `tofu validate` does not.

```hcl
resource "vault_mount" "this" {
  for_each = var.mounts

  path    = each.key
  type    = "kv"
  options = { version = "2" }

  lifecycle {
    precondition {
      condition = each.key == "github.com/apps/secrets" || !contains(
        ["logins", "secrets", "credentials", "tokens"],
        reverse(split("/", each.key))[0],
      )
      error_message = "The mount ${each.key} ends in a collective word. Name the kind as the provider does."
    }
  }
}
```
