# Values between tools and states

- Values pass between OpenTofu and Ansible, and between two OpenTofu states, only through the secret store.
- A module writes there what others need, also a value that is no secret. The reader reads it there.
- No remote state data source between modules. No playbook that reads `tofu output`. No generated variable file.
- Exception: what the secret store needs to start, its seal. A playbook may read it once from the output of the module that creates it. Document it as the bootstrap.
- A reader uses the login in the shell, a token from the login of the operator.
- A dedicated role per reader comes only when a pipeline logs in with its own identity.
