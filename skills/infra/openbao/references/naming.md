# Names of mounts and paths

`<where it is valid>/<kind>/<account there>/<who uses it>`

| Part | Rule | Examples |
|---|---|---|
| Where it is valid | Domain of the provider, or the full name of the own service. Every environment has its own name. | `hetzner.cloud`, `github.com`, `nas.example.com`, `stage-api.example.com` |
| Kind | Plural, kebab-case, the word the provider uses. Never a collective word such as `logins`, `secrets`, `credentials`, `tokens`. | `api-tokens`, `s3-access-keys`, `users`, `clients`, `personal-access-tokens`, `origin-certificates` |
| Account there | The name one signs in with: a login name or the email of the account. Not a free label, never its number. Left out only where the service has no accounts. | `admin@example.com`, `example-user` |
| Part of the account | Only for a credential valid in one part, such as a workspace or a project, when the account has several. The name of that part, as one more part after the account. | `example-workspace`, `example-project` |
| Who uses it | Full name of the service that uses it. For code the repository with its host. For a user account the real login name. A machine is `<tool>@<machine>`. | `nas.example.com`, `github.com/example/infrastructure`, `opentofu`, `hcloud-cli@laptop` |

- The first two parts are the mount, the rest is the path.
- A label is custom metadata of the secret. Numbers, such as that of an account or a project, are labels.
- OpenTofu: a token or key carries the repository, a user account is named `opentofu`. Never `terraform`.

## GitHub Apps

A GitHub App has three mounts. The path in each is the name of the App as at GitHub.

| Mount | Holds |
|---|---|
| `github.com/apps/keys` | `private_key`, and the IDs of the App: `app_id`, `client_id` |
| `github.com/apps/secrets` | `client_secret` |
| `github.com/apps/user-tokens` | `token` |

These are the only mounts with three parts, and `github.com/apps/secrets` is the only one that ends in a collective word.

## Fields

| Credential | Fields |
|---|---|
| Token | `token` |
| User account | `username`, `password` |
| S3 access key | `access_key`, `secret_key` |
| OAuth client | `client_id`, `client_secret` |
| Key pair | `private_key`, `public_key` |

## Examples

| Secret | Mount | Path |
|---|---|---|
| API token of an account with one project, used by OpenTofu | `hetzner.cloud/api-tokens` | `admin@example.com/github.com/example/infrastructure` |
| The same token type for a CLI on a laptop | `hetzner.cloud/api-tokens` | `admin@example.com/hcloud-cli@laptop` |
| API key of one of several workspaces of an account | `linear.app/api-keys` | `admin@example.com/example-workspace/github.com/example/infrastructure` |
| User account of OpenTofu on an own service without accounts | `nas.example.com/users` | `opentofu` |

## A workplace

Several teams and environments, in Vault or OpenBao with namespaces:

- One namespace per team. The team is never part of a mount or a path.
- The schema applies unchanged inside each namespace.
- The environment is in the name of the own service, or in the name of the account or of its project at a provider. It is never a part added for it.
- A credential that several teams must share lies in the namespace of the team that rotates it.

| Namespace | Mount | Path |
|---|---|---|
| `payments` | `stage-api.example.com/clients` | `shop/stage-shop.example.com` |
| `payments` | `api.example.com/clients` | `shop/shop.example.com` |
| `platform` | `hetzner.cloud/api-tokens` | `platform@example.com/platform-stage/github.com/example/infrastructure` |
| `platform` | `hetzner.cloud/api-tokens` | `platform@example.com/platform-production/github.com/example/infrastructure` |
