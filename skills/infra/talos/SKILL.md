---
name: talos
description: "Rules for the life of a Talos cluster: machine configuration, secrets bundle, upgrades of Talos and Kubernetes, etcd snapshots. Use when creating, configuring, upgrading or restoring a Talos cluster."
license: Apache-2.0
---

# talos

Workloads: `kubernetes`.

## Configuration

- The project chooses the tool for machine configs.
- Git holds the inputs: patches, versions, Image Factory schematics. Machine configs are generated from them.
- Pin the Talos version, the Kubernetes version and the version contract. Raise the contract only on purpose.
- No field that the running Talos version deprecates.
- Select the install disk by a stable property, not `/dev/sdX`.

## Cluster

- Three control plane nodes behind a stable API endpoint: load balancer or DNS.
- Run `talosctl bootstrap` once, on one node.
- Turn on network policies in Flannel, or install a CNI that enforces them.
- Before the first install, ask the user whether to encrypt `STATE` and `EPHEMERAL`. Later it needs a wipe.

## Secrets

- The secrets bundle and `talosconfig` live in the secret store.
- A tool state that holds them is encrypted and equally restricted.
- Renew `talosconfig` at least yearly.
- An agent gets its own `talosconfig` with the smallest role. Reading: `os:reader`.

## Upgrades

- Upgrade Talos and Kubernetes separately, within the support matrix.
- Take patches promptly, a new Talos minor from its first patch release.
- Go through the latest patch of every minor in between.
- Installer image: Image Factory, with the schematic of the node.
- One node at a time. `talosctl health` passes before the next.
- Kubernetes: `talosctl upgrade-k8s`, first with `--dry-run`. Then update the version in Git.

## etcd

- Snapshot daily, and before every upgrade or control plane change. Store it encrypted outside the cluster.
- Test the restore.

## Never

- A secrets bundle, `talosconfig` or generated machine config in Git, not even encrypted.

## Check

- `talosctl health` passes after every change.
- A regenerated config matches the nodes.
