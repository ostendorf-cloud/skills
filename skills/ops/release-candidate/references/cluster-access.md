# Cluster access

- Cluster access, namespace and secret store address are configuration. Without them the workflow is skipped, not red.
- Read the cluster access from the secret store at run time, with a login bound to the workflow on the default branch. It has rights only in the test namespace.
- The namespace exists beforehand. The run neither creates nor deletes one.
- Secrets in the test namespace come from the secret store or are generated test values, never production ones.
