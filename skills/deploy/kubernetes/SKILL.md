---
name: kubernetes
description: "What every workload in a Kubernetes cluster needs: resources, probes, security, network policies, secrets, disruption, storage. Use when writing or changing a manifest, chart values, a namespace or a storage class."
license: Apache-2.0
---

# kubernetes

Charts: `helm-chart`. Talos: `talos`.

## Resources

- Every container has a CPU and a memory request. The memory limit equals the request. No CPU limit.
- Set them per environment, from measured use, not chart defaults.

## Security

- Application namespaces set `pod-security.kubernetes.io/enforce` and `pod-security.kubernetes.io/warn` to `restricted`. A comment explains a lower level.
- Probes and hardening follow `helm-chart`, also without a chart. Endpoints follow `service-operations`. A slow start gets a startup probe.
- One ServiceAccount per workload, never `default`. `automountServiceAccountToken: false` unless the pod calls the Kubernetes API.
- An agent gets only the access the project allows.

## Network

- Every namespace denies ingress and egress by default. Each workload allows what it needs, DNS included.
- Route with an HTTPRoute when the cluster has the Gateway API, otherwise with an Ingress.
- Test that a denied connection fails. If not, keep the policies and tell the user they protect nothing.

## Secrets

- The project decides. Recommend a secret store with an operator or CSI driver, else Sealed Secrets or SOPS.
- Mount a secret as a file when the program can read one.
- Secrets are encrypted at rest in etcd.
- Annotations of a secret injector go on the pod template only.

## Disruption

- Two or more replicas where downtime matters, spread over nodes and zones.
- They have a PodDisruptionBudget with `maxUnavailable: 1` and `unhealthyPodEvictionPolicy: AlwaysAllow`.

## Storage

- Storage classes use `reclaimPolicy: Delete`, `Retain` only for one class the project chooses.
- Data that matters has a backup with a tested restore.
- Node-bound or zonal volumes use `volumeBindingMode: WaitForFirstConsumer`.

## Never

- A secret in plain text or Base64 in Git.

## Check

- `kubeconform -strict` passes on rendered manifests.
- `kubectl apply --dry-run=server` shows no Pod Security warning.
