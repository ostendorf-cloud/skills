# Label helper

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
