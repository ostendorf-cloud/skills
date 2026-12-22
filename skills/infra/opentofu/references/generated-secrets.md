# Generated secrets

## Which way

| Secret | How |
|---|---|
| Only has to be random, or is a key pair | A resource generates it: `random_password`, `tls_private_key`, `age_secret_key` |
| Issued by a third party whose API a provider covers | A resource issues it. One token with wide permissions is made by hand for that provider |
| Issued by a third party, no resource for it | By hand into the secret store |

- The value then lies in the state. Generate or issue it only in a module whose state is encrypted and readable only by those who may read the secret.
- Consumers read the secret store, never the state.

## Pattern

One map entry per secret. `version` is the version that the next write creates in the secret store.

```hcl
variable "generated_secrets" {
  description = "Secrets generated here, by name. Raise version to rotate one. Set adopt to keep a value that exists."
  type = map(object({
    mount   = string
    path    = string
    version = optional(number, 1)
    adopt   = optional(bool, false)
  }))
}

resource "random_password" "generated" {
  for_each = { for name, secret in var.generated_secrets : name => secret if !secret.adopt }

  length  = 48
  special = false
  keepers = { version = each.value.version }
}

data "vault_kv_secret_v2" "adopted" {
  for_each = { for name, secret in var.generated_secrets : name => secret if secret.adopt }

  mount = each.value.mount
  name  = each.value.path
}

resource "vault_kv_secret_v2" "generated" {
  for_each = var.generated_secrets

  mount   = each.value.mount
  name    = each.value.path
  options = { cas = each.value.version - 1 }
  data_json = each.value.adopt ? data.vault_kv_secret_v2.adopted[each.key].data_json : jsonencode({
    password = random_password.generated[each.key].result
  })

  lifecycle {
    prevent_destroy = true
  }
}

# IMPORT.tf
import {
  for_each = { for name, secret in var.generated_secrets : name => secret if secret.adopt }
  to       = vault_kv_secret_v2.generated[each.key]
  id       = "${each.value.mount}/data/${each.value.path}"
}
```

## An existing value

- The first apply never replaces it. `options.cas` makes the write fail when the path holds another version than expected. The argument `cas` of the resource does not: the store ignores it.
- Adopt it with `adopt = true` and `version` set to the current version plus one. The apply writes the same value once more.
- Rotate only on purpose: raise `version` by one, and for an adopted value remove `adopt`. Name what the new value interrupts in the pull request.
- The example writes only the field `password`. Before rotating an adopted secret, put its field names and its other fields into `data_json`. The write drops every field missing there.
- After a failed rotation the next plan can show no changes although the store holds the old value. Set `version` to the current version in the store plus one and apply with `-replace='random_password.generated["<name>"]'`.
- A key that encrypts data or identifies a cluster is adopted, never generated again.
