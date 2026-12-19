# Installation test

- The test is its own CI job, named like its check, and runs one task.
- The cluster runs k3s in a container, with the NetworkPolicy controller on. The default network of kind enforces no policy, so it passes a start-up that fails in production.
- A dependency, such as the database, runs in its own namespace behind a NetworkPolicy that allows only the namespace of the chart. The test proves that the policy blocks a pod of another namespace.
- The images come from the working tree, not from a registry.
- The Secrets are generated test values, never real ones.
- The values are close to production: NetworkPolicy, persistence and Ingress on.
- The install uses `--wait`, `--wait-for-jobs` and a rollback on failure, so a failed hook fails the job.
- After the install the job calls each component and runs `helm test`. Then it upgrades the chart, so the hooks run again, and tests again.
- On failure the job prints the pods, the events and the logs of the hook Jobs and of the workloads.
- Pin the cluster image by tag and digest.
