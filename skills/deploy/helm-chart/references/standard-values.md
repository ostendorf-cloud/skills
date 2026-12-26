# Standard values

| Value | Type, default | Applies to |
|---|---|---|
| `nameOverride` | string, `""` | Chart name in resource names and in `app.kubernetes.io/name` |
| `fullnameOverride` | string, `""` | Base name of every resource |
| `additionalLabels` | map, `{}` | Metadata of every resource, and pod templates |
| `additionalAnnotations` | map, `{}` | Metadata of every resource, and pod templates |
| `imagePullSecrets` | list, `[]` | Every pod |
| `imageRepository` | string, set by the chart | Container of the component |
| `imageTag` | string, `""` | Same container. Empty means `appVersion` |
| `imageDigest` | string, `""` | Same container. Overrides the tag |
| `imagePullPolicy` | string, `"IfNotPresent"` | Same container |
| `replicaCount` | int, `1` | Deployment or StatefulSet |
| `shutdownDrainSeconds` | int, `5` | Container and grace period, see `service.md` |
| `podLabels` | map, `{}` | Pod template only |
| `podAnnotations` | map, `{}` | Pod template only, for example for a secret injector |
| `serviceAccountCreate` | bool, `true` | Whether the chart creates the ServiceAccount |
| `serviceAccountName` | string, `""` | ServiceAccount and pod. Empty means the generated name |
| `serviceAccountAnnotations` | map, `{}` | ServiceAccount only |
| `serviceType` | string, `"ClusterIP"` | Service |
| `serviceAnnotations` | map, `{}` | Service only |
| `ingressEnabled` | bool, `false` | Whether the chart creates the Ingress |
| `ingressClassName` | string, `""` | Ingress |
| `ingressAnnotations` | map, `{}` | Ingress only |
| `httpRouteEnabled` | bool, `false` | Whether the chart creates the HTTPRoute |
| `httpRouteParentRefs` | list, `[]` | HTTPRoute |
| `httpRouteAnnotations` | map, `{}` | HTTPRoute only |
| `networkPolicyEnabled` | bool, `false` | Whether the chart creates the NetworkPolicy, see `service.md` |
| `networkPolicyIngressFrom` | list, `[]` | HTTP port. Empty allows every source |
| `networkPolicyMetricsFrom` | list, `[]` | Metrics port. Empty allows none |
| `resources` | map, `{}` | Container. Examples in the comment |
| `extraEnv` | list, `[]` | Container |
| `extraVolumes` | list, `[]` | Pod |
| `extraVolumeMounts` | list, `[]` | Container |
| `hardeningEnabled` | bool, `true` | Pod and container, see `hardening.md` |
| `podSecurityContext` | map, `{}` | Pod, only with hardening off |
| `securityContext` | map, `{}` | Container, only with hardening off |
| `nodeSelector` | map, `{}` | Pod |
| `tolerations` | list, `[]` | Pod |
| `affinity` | map, `{}` | Pod |
| `topologySpreadConstraints` | list, `[]` | Pod |
| `priorityClassName` | string, `""` | Pod |

## Rules

- A value for a resource exists only when the chart has that resource.
- With `httpRouteEnabled` on and `httpRouteParentRefs` empty, the chart fails at render time. The message names both values, and a unit test covers it.
- `nameOverride`, `fullnameOverride`, `additionalLabels`, `additionalAnnotations`, `imagePullSecrets`, `networkPolicyEnabled`, `networkPolicyIngressFrom` and `networkPolicyMetricsFrom` stay at the top level.
- In a chart with several components, every other value belongs to each component: `<component>.podLabels`.
- On the same key, the value for the pod or the resource wins over the additional one. The chart's own labels win over both.
- `volumeClaimTemplates` of a StatefulSet get only the selector labels, because they are immutable.
- Rename a standard value only in this list first, then in each chart by the skill `compatibility`.
