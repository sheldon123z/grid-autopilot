# GMCP技术规范 - 部署运维规范

[返回目录](./00_README.md) | [上一章：配置管理规范](./07_configuration.md)

---

## 8.1 Kubernetes部署配置

```yaml
# infrastructure/k8s/base/gmcp/deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: gmcp-topology
  namespace: gmcp
  labels:
    app: gmcp-topology
    subsystem: gmcp
spec:
  replicas: 3
  selector:
    matchLabels:
      app: gmcp-topology
  template:
    metadata:
      labels:
        app: gmcp-topology
      annotations:
        prometheus.io/scrape: "true"
        prometheus.io/port: "8000"
        prometheus.io/path: "/metrics"
    spec:
      containers:
      - name: gmcp-topology
        image: registry.example.com/gmcp/topology:v1.0.0
        ports:
        - containerPort: 8000
          name: http
        - containerPort: 50051
          name: grpc
        resources:
          requests:
            memory: "2Gi"
            cpu: "1000m"
          limits:
            memory: "4Gi"
            cpu: "2000m"
        env:
        - name: POSTGRES_HOST
          valueFrom:
            configMapKeyRef:
              name: gmcp-config
              key: postgres_host
        - name: POSTGRES_PASSWORD
          valueFrom:
            secretKeyRef:
              name: gmcp-secrets
              key: postgres_password
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /ready
            port: 8000
          initialDelaySeconds: 5
          periodSeconds: 5
        volumeMounts:
        - name: config
          mountPath: /app/config
          readOnly: true
      volumes:
      - name: config
        configMap:
          name: gmcp-topology-config
---
apiVersion: v1
kind: Service
metadata:
  name: gmcp-topology
  namespace: gmcp
spec:
  selector:
    app: gmcp-topology
  ports:
  - name: http
    port: 80
    targetPort: 8000
  - name: grpc
    port: 50051
    targetPort: 50051
---
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: gmcp-topology-hpa
  namespace: gmcp
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: gmcp-topology
  minReplicas: 3
  maxReplicas: 10
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
  - type: Resource
    resource:
      name: memory
      target:
        type: Utilization
        averageUtilization: 80
```

## 8.2 监控告警配置

```yaml
# infrastructure/monitoring/gmcp-alerts.yaml
apiVersion: monitoring.coreos.com/v1
kind: PrometheusRule
metadata:
  name: gmcp-alerts
  namespace: monitoring
spec:
  groups:
  - name: gmcp.rules
    rules:
    - alert: GMCPServiceDown
      expr: up{job=~"gmcp-.*"} == 0
      for: 5m
      labels:
        severity: critical
      annotations:
        summary: "GMCP service {{ $labels.job }} is down"
        description: "Service {{ $labels.job }} has been down for more than 5 minutes."

    - alert: GMCPHighLatency
      expr: histogram_quantile(0.99, rate(gmcp_request_duration_seconds_bucket[5m])) > 1
      for: 10m
      labels:
        severity: warning
      annotations:
        summary: "High latency detected in {{ $labels.service }}"
        description: "P99 latency is above 1 second for the last 10 minutes."

    - alert: GMCPHighErrorRate
      expr: rate(gmcp_request_total{status=~"5.."}[5m]) / rate(gmcp_request_total[5m]) > 0.05
      for: 5m
      labels:
        severity: critical
      annotations:
        summary: "High error rate in {{ $labels.service }}"
        description: "Error rate is above 5% for the last 5 minutes."

    - alert: GMCPModelInferenceError
      expr: rate(gmcp_model_inference_errors_total[5m]) > 10
      for: 5m
      labels:
        severity: warning
      annotations:
        summary: "Model inference errors in {{ $labels.model }}"
        description: "Model {{ $labels.model }} has more than 10 errors per minute."

    - alert: GMCPKafkaLag
      expr: kafka_consumer_group_lag{group=~"gmcp-.*"} > 10000
      for: 10m
      labels:
        severity: warning
      annotations:
        summary: "Kafka consumer lag is high"
        description: "Consumer group {{ $labels.group }} has a lag of {{ $value }}."
```

---

[下一章：质量保证规范](./09_quality.md)
