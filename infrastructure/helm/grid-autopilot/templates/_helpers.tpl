{{/*
==============================================================================
Grid AutoPilot Helm Chart - Template Helpers
==============================================================================
Common template functions for generating Kubernetes resources.
*/}}

{{/*
Expand the name of the chart.
*/}}
{{- define "grid-autopilot.name" -}}
{{- default .Chart.Name .Values.nameOverride | trunc 63 | trimSuffix "-" }}
{{- end }}

{{/*
Create a default fully qualified app name.
*/}}
{{- define "grid-autopilot.fullname" -}}
{{- if .Values.fullnameOverride }}
{{- .Values.fullnameOverride | trunc 63 | trimSuffix "-" }}
{{- else }}
{{- $name := default .Chart.Name .Values.nameOverride }}
{{- if contains $name .Release.Name }}
{{- .Release.Name | trunc 63 | trimSuffix "-" }}
{{- else }}
{{- printf "%s-%s" .Release.Name $name | trunc 63 | trimSuffix "-" }}
{{- end }}
{{- end }}
{{- end }}

{{/*
Create chart name and version as used by the chart label.
*/}}
{{- define "grid-autopilot.chart" -}}
{{- printf "%s-%s" .Chart.Name .Chart.Version | replace "+" "_" | trunc 63 | trimSuffix "-" }}
{{- end }}

{{/*
Common labels
*/}}
{{- define "grid-autopilot.labels" -}}
helm.sh/chart: {{ include "grid-autopilot.chart" . }}
{{ include "grid-autopilot.selectorLabels" . }}
{{- if .Chart.AppVersion }}
app.kubernetes.io/version: {{ .Chart.AppVersion | quote }}
{{- end }}
app.kubernetes.io/managed-by: {{ .Release.Service }}
{{- end }}

{{/*
Selector labels
*/}}
{{- define "grid-autopilot.selectorLabels" -}}
app.kubernetes.io/name: {{ include "grid-autopilot.name" . }}
app.kubernetes.io/instance: {{ .Release.Name }}
{{- end }}

{{/*
Service labels with platform and service name
*/}}
{{- define "grid-autopilot.serviceLabels" -}}
{{ include "grid-autopilot.labels" . }}
app.kubernetes.io/component: {{ .serviceName }}
grid-autopilot.io/platform: {{ .platform }}
{{- end }}

{{/*
Service selector labels
*/}}
{{- define "grid-autopilot.serviceSelectorLabels" -}}
{{ include "grid-autopilot.selectorLabels" . }}
app.kubernetes.io/component: {{ .serviceName }}
{{- end }}

{{/*
Create the name of a service
*/}}
{{- define "grid-autopilot.serviceName" -}}
{{- printf "%s-%s" (include "grid-autopilot.fullname" .) .serviceName | trunc 63 | trimSuffix "-" }}
{{- end }}

{{/*
Create image reference
*/}}
{{- define "grid-autopilot.image" -}}
{{- $registry := .global.imageRegistry | default "" -}}
{{- $repository := .image.repository -}}
{{- $tag := .image.tag | default "latest" -}}
{{- if $registry }}
{{- printf "%s/%s:%s" $registry $repository $tag }}
{{- else }}
{{- printf "%s:%s" $repository $tag }}
{{- end }}
{{- end }}

{{/*
Generate environment variables for a service
*/}}
{{- define "grid-autopilot.envVars" -}}
- name: SERVICE_NAME
  value: {{ .serviceName | quote }}
- name: SERVICE_PORT
  value: {{ .port | quote }}
- name: LOG_LEVEL
  valueFrom:
    configMapKeyRef:
      name: {{ include "grid-autopilot.fullname" .root }}-config
      key: LOG_LEVEL
- name: JAEGER_ENDPOINT
  valueFrom:
    configMapKeyRef:
      name: {{ include "grid-autopilot.fullname" .root }}-config
      key: JAEGER_ENDPOINT
- name: JWT_SECRET_KEY
  valueFrom:
    secretKeyRef:
      name: {{ include "grid-autopilot.fullname" .root }}-secrets
      key: JWT_SECRET_KEY
- name: DATABASE_URL
  valueFrom:
    secretKeyRef:
      name: {{ include "grid-autopilot.fullname" .root }}-secrets
      key: DATABASE_URL
      optional: true
- name: REDIS_URL
  valueFrom:
    secretKeyRef:
      name: {{ include "grid-autopilot.fullname" .root }}-secrets
      key: REDIS_URL
      optional: true
- name: KAFKA_BOOTSTRAP_SERVERS
  valueFrom:
    configMapKeyRef:
      name: {{ include "grid-autopilot.fullname" .root }}-config
      key: KAFKA_BOOTSTRAP_SERVERS
      optional: true
{{- end }}

{{/*
Generate health check probes
*/}}
{{- define "grid-autopilot.probes" -}}
livenessProbe:
  httpGet:
    path: /health/live
    port: http
  initialDelaySeconds: 30
  periodSeconds: 30
  timeoutSeconds: 10
  failureThreshold: 3
readinessProbe:
  httpGet:
    path: /health/ready
    port: http
  initialDelaySeconds: 10
  periodSeconds: 10
  timeoutSeconds: 5
  failureThreshold: 3
{{- end }}

{{/*
Generate resource limits
*/}}
{{- define "grid-autopilot.resources" -}}
{{- if .resources }}
resources:
  {{- if .resources.requests }}
  requests:
    {{- if .resources.requests.cpu }}
    cpu: {{ .resources.requests.cpu }}
    {{- end }}
    {{- if .resources.requests.memory }}
    memory: {{ .resources.requests.memory }}
    {{- end }}
  {{- end }}
  {{- if .resources.limits }}
  limits:
    {{- if .resources.limits.cpu }}
    cpu: {{ .resources.limits.cpu }}
    {{- end }}
    {{- if .resources.limits.memory }}
    memory: {{ .resources.limits.memory }}
    {{- end }}
  {{- end }}
{{- end }}
{{- end }}

{{/*
Generate security context for pod
*/}}
{{- define "grid-autopilot.podSecurityContext" -}}
securityContext:
  runAsNonRoot: true
  runAsUser: 1000
  runAsGroup: 1000
  fsGroup: 1000
{{- end }}

{{/*
Generate security context for container
*/}}
{{- define "grid-autopilot.containerSecurityContext" -}}
securityContext:
  allowPrivilegeEscalation: false
  readOnlyRootFilesystem: true
  capabilities:
    drop:
      - ALL
{{- end }}
