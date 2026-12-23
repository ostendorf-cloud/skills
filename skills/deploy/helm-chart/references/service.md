# Shutdown, NetworkPolicy and test pod

## Shutdown

- `terminationGracePeriodSeconds` is the drain delay plus 30 seconds. A helper computes it from `shutdownDrainSeconds`, it is not a value.
- The shutdown deadline of the server is shorter than these 30 seconds.

## NetworkPolicy

- `networkPolicyEnabled` creates one policy per component. It limits ingress to the ports named here.
- One rule admits the pod of `helm test` to the HTTP port, by the selector labels of that pod. It does not depend on `networkPolicyIngressFrom`.
- One rule opens the HTTP port to `networkPolicyIngressFrom`. Empty allows every source.
- The metrics port gets a rule only when `networkPolicyMetricsFrom` has entries. A rule with an empty `from` would admit everyone.

## Test pod

For an image with a `healthcheck` subcommand:

- The pod of `helm test` runs the image of the workload with `healthcheck`, pointed at the Service, not at localhost.
- `restartPolicy: OnFailure`: a Service needs a moment to route to a new pod. A real failure ends at the timeout of `helm test`.
- `helm.sh/hook-delete-policy: before-hook-creation`, so the pod stays after a pass and the installation test can read its phase.
- Its component label is not the one of the workload, so the Service never routes to it.
- It has the hardening and the `imagePullSecrets` of the workload.
