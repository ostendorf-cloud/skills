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

- Application namespaces set `pod-security.kubernetes.io/enforce` and `pod-security.kubernetes.io/warn` to `restricted`. A lower level has its reason in a comment.
- Probes and hardening follow `helm-chart`, also without a chart. Endpoints follow `service-operations`. A slow start gets a startup probe.
- One ServiceAccount per workload, never `default`. `automountServiceAccountToken: false` unless the pod calls the Kubernetes API.

## Network

- Every namespace denies ingress and egress by default. Each workload allows what it needs, DNS included.
- Test enforcement: a denied connection must fail. If it succeeds, keep the policies and tell the user they protect nothing.

## Secrets

- The project decides the way. Recommend a secret store with an operator or CSI driver. Accepted alternative: Sealed Secrets or SOPS.
- Mount a secret as a file when the program can read one.
- Secrets are encrypted at rest in etcd.

## Disruption

- Two or more replicas where downtime matters, spread over nodes and zones.
- They have a PodDisruptionBudget with `maxUnavailable: 1` and `unhealthyPodEvictionPolicy: AlwaysAllow`.

## Storage

- A storage class uses `reclaimPolicy: Delete`. `Retain` only for a single class the project chooses.
- Data that matters has a backup with a tested restore.
- A class for node-bound or zonal volumes uses `volumeBindingMode: WaitForFirstConsumer`.

## Agents

- Limit the access of an agent to what the project lets it do.

## Never

- A secret in plain text in Git. Base64 is plain text.
- A PodDisruptionBudget that allows no eviction.

## Check

- `kubeconform -strict` passes on rendered manifests.
- `kubectl apply --dry-run=server` shows no Pod Security warning.
