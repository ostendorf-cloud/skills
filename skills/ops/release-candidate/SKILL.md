---
name: release-candidate
description: "How the images of the default branch are installed into a test namespace of the real cluster before a release: candidate tag, workflow, cleanup. Use before merging a release pull request or when changing that test."
license: Apache-2.0
---

# release-candidate

- Rules: `releases`, `multi-arch-images`, and `helm-chart` for the CI install test.
- Before the user merges a release pull request, a candidate run on the default branch head is green.
- The run is the workflow `release-candidate`, started only with `workflow_dispatch` on the default branch.
- Every step is a task. `release:candidate` installs, tests, cleans up.
- The candidate tag is `candidate-` and the first 12 characters of the commit hash. It is the only tag of a candidate image.
- Build images like release images, push under the same name with the candidate tag. An existing tag is not rebuilt.
- A candidate is not signed.
- The chart comes from the working tree, with the candidate tag as image tag, unpublished.
- Cluster access, namespace and secret store address are configuration. Without them the workflow is skipped, not red.
- Read the cluster access from the secret store at run time, with a login bound to the workflow on the default branch. It has rights only in the test namespace.
- The namespace exists beforehand. The run neither creates nor deletes one.
- Secrets in the test namespace come from the secret store or are generated test values, never production ones.
- Install with production-like values, `--wait`, `--wait-for-jobs`, rollback on failure. Request every component, run `helm test`.
- On failure print pods, events, logs.
- Always uninstall the release at the end, also after a failure.

## Never

- A candidate tag that looks like a version, or `latest`.
- Make a candidate image the release.
- Install a candidate outside the test namespace.

## Check

- The run of the commit the release pull request is based on is green.
- After the run the namespace holds no resource of the release.
