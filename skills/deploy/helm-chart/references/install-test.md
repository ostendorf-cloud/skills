# Installation test

- The test is its own CI job, named like its check, and runs one task.
- The cluster runs k3s in a container, with the NetworkPolicy controller on. The default network of kind enforces no policy, so it passes a start-up that fails in production.
- A dependency, such as the database, runs in its own namespace behind a NetworkPolicy that allows only the namespace of the chart. The test proves that the policy blocks a pod of another namespace.
- The policy of the chart gets the same proof, with a control: first a pod from an allowed source reaches the component, then a pod of another namespace with the same image and command fails. Without the control, a broken image passes as blocked.
- A new pod waits about two seconds before the policy controller lets it through. Both pods retry for the same bounded time, so the blocked one does not fail only because it is new.
- Build application images from the working tree.
- Read shared fixture images from Compose.
- Read existing test images from the chart’s `values.yaml`.
- The Secrets are generated test values, never real ones.
- The values are close to production: NetworkPolicy, persistence and Ingress on.
- The install uses `--wait`, `--wait-for-jobs` and a rollback on failure, so a failed hook fails the job.
- After the install the job calls each component and runs `helm test`. Then it upgrades the chart, so the hooks run again, and tests again.
- After every `helm test` the job reads the phase of the test pod and expects `Succeeded`. `helm test` also passes when the chart has no test.
- On failure the job prints the pods, the events and the logs of the hook Jobs and of the workloads.
- In `scripts/chart_install.py` or `scripts/check_chart_install.py`, pin the cluster image as `K3S_IMAGE = "rancher/k3s:<tag>@sha256:<digest>"` so Renovate detects it.
- To wrap the pin, put two adjacent strings in parentheses. End the first string with `@`. Keep `sha256:` and all 64 hex digits together in the second string.
