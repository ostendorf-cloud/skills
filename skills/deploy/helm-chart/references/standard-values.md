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
- `nameOverride`, `fullnameOverride`, `additionalLabels`, `additionalAnnotations`, `imagePullSecrets`, `networkPolicyEnabled`, `networkPolicyIngressFrom` and `networkPolicyMetricsFrom` stay at the top level.
- In a chart with several components, every other value belongs to each component: `<component>.podLabels`.
- On the same key, the value for the pod or the resource wins over the additional one. The chart's own labels win over both.
- `volumeClaimTemplates` of a StatefulSet get only the selector labels, because they are immutable.
- Never rename a standard value: it breaks existing installations.

## Helper

`app` stands for the chart name. `app.name` and `app.chart` are the usual name helpers.

```yaml
{{/* Argument: dict "root" . "component" "api" */}}
{{- define "app.selectorLabels" -}}
app.kubernetes.io/name: {{ include "app.name" .root }}
app.kubernetes.io/instance: {{ .root.Release.Name | quote }}
app.kubernetes.io/component: {{ .component }}
{{- end }}

{{- define "app.chartLabels" -}}
helm.sh/chart: {{ include "app.chart" .root }}
{{ include "app.selectorLabels" . }}
app.kubernetes.io/version: {{ .root.Chart.AppVersion | quote }}
app.kubernetes.io/managed-by: {{ .root.Release.Service }}
{{- end }}

{{/* Merges maps, a later one wins. Argument: a list of maps. */}}
{{- define "app.mergeMaps" -}}
{{- $merged := dict }}
{{- range . }}{{ range $key, $value := . }}{{ $_ := set $merged $key $value }}{{ end }}{{ end }}
{{- with $merged }}{{ toYaml . }}{{ end }}
{{- end }}

{{/* Argument: dict "root" . "component" "api", for a pod also "extra" .Values.podLabels */}}
{{- define "app.labels" -}}
{{- include "app.mergeMaps" (list .root.Values.additionalLabels .extra (include "app.chartLabels" . | fromYaml)) }}
{{- end }}

{{/* Argument: dict "root" ., with "extra" for the annotations of the pod or resource. Empty without any. */}}
{{- define "app.annotations" -}}
{{- include "app.mergeMaps" (list .root.Values.additionalAnnotations .extra) }}
{{- end }}
```

Merge maps, as the helper does. Labels appended as text can produce duplicate YAML keys, and Sprig's `merge` replaces an empty value such as `podLabels: {e: ""}`.

## Usage

```yaml
metadata:
  labels:
    {{- include "app.labels" (dict "root" . "component" "api") | nindent 4 }}
  {{- with include "app.annotations" (dict "root" .) }}
  annotations:
    {{- . | nindent 4 }}
  {{- end }}
spec:
  selector:
    matchLabels:
      {{- include "app.selectorLabels" (dict "root" . "component" "api") | nindent 6 }}
  template:
    metadata:
      labels:
        {{- include "app.labels" (dict "root" . "component" "api" "extra" .Values.podLabels) | nindent 8 }}
      {{- with include "app.annotations" (dict "root" . "extra" .Values.podAnnotations) }}
      annotations:
        {{- . | nindent 8 }}
      {{- end }}
```
