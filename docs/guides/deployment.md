# Grid AutoPilot 部署指南

本指南详细介绍 Grid AutoPilot 的部署流程,包括 Docker 部署、Kubernetes 部署、生产环境配置、监控和运维。

## 学习目标

完成本指南后,您将能够:

- 使用 Docker 构建和部署 Grid AutoPilot 服务
- 在 Kubernetes 集群中部署完整系统
- 配置生产环境的高可用和安全性
- 设置监控告警和日志收集
- 执行常见的运维操作

## 预计时间

- Docker 部署: 30 分钟
- Kubernetes 部署: 1-2 小时
- 生产环境配置: 2-3 小时

## 部署架构

### 部署拓扑

```
┌─────────────────────────────────────────────────────────────┐
│                        Load Balancer                        │
│                     (Nginx/Ingress)                         │
└────────────────────────┬────────────────────────────────────┘
                         │
        ┌────────────────┼────────────────┐
        │                │                │
┌───────▼──────┐  ┌──────▼──────┐  ┌─────▼───────┐
│  GMCP Pods   │  │  ISDP Pods  │  │  FCDS Pods  │
│  (多副本)     │  │  (多副本)    │  │  (多副本)    │
└──────┬───────┘  └──────┬──────┘  └──────┬──────┘
       │                 │                │
       └─────────────────┼────────────────┘
                         │
        ┌────────────────┼────────────────┐
        │                │                │
┌───────▼──────┐  ┌──────▼──────┐  ┌─────▼───────┐
│  PostgreSQL  │  │    Kafka    │  │   Redis     │
│  (Stateful)  │  │ (Stateful)  │  │  (Cluster)  │
└──────────────┘  └─────────────┘  └─────────────┘
        │                 │                │
┌───────▼──────┐  ┌──────▼──────┐  ┌─────▼───────┐
│    Neo4j     │  │   Milvus    │  │   MinIO     │
│  (Cluster)   │  │  (Cluster)  │  │  (Cluster)  │
└──────────────┘  └─────────────┘  └─────────────┘
```

### 环境分层

| 环境 | 用途 | 配置 | 副本数 |
|------|------|------|--------|
| **开发 (dev)** | 本地开发测试 | 单机 Docker Compose | 1 |
| **测试 (staging)** | 集成测试、预发布 | K8s 小规模集群 | 2 |
| **生产 (prod)** | 正式运行环境 | K8s 高可用集群 | 3-5 |

## Docker 部署

### 构建镜像

#### 单个服务构建

```bash
# 构建数据接入服务镜像
cd services/gmcp/data-ingestion
docker build -t grid-autopilot/gmcp-data-ingestion:v0.1.0 .

# 查看镜像
docker images | grep grid-autopilot
```

#### 批量构建所有服务

```bash
# 使用 Makefile 批量构建
export VERSION=v0.1.0
make docker-build

# 自定义镜像仓库
export REGISTRY=ghcr.io
export IMAGE_PREFIX=your-org/grid-autopilot
make docker-build
```

**构建过程示例**:

```dockerfile
# 示例 Dockerfile (services/gmcp/data-ingestion/Dockerfile)

# 第一阶段:构建依赖
FROM python:3.11-slim as builder

WORKDIR /app

# 安装构建依赖
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    g++ \
    && rm -rf /var/lib/apt/lists/*

# 复制依赖文件
COPY requirements.txt .
RUN pip install --user --no-cache-dir -r requirements.txt

# 第二阶段:运行镜像
FROM python:3.11-slim

WORKDIR /app

# 从构建阶段复制依赖
COPY --from=builder /root/.local /root/.local

# 复制共享代码
COPY shared/ /app/shared/

# 复制服务代码
COPY services/gmcp/data-ingestion/ /app/services/gmcp/data-ingestion/

# 设置环境变量
ENV PATH=/root/.local/bin:$PATH
ENV PYTHONPATH=/app

# 健康检查
HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --retries=3 \
  CMD curl -f http://localhost:8001/health || exit 1

# 暴露端口
EXPOSE 8001

# 运行服务
CMD ["python", "-m", "services.gmcp.data_ingestion.main"]
```

### 推送镜像到仓库

```bash
# 登录镜像仓库
docker login ghcr.io -u your-username

# 推送所有镜像
export REGISTRY=ghcr.io
export IMAGE_PREFIX=your-org/grid-autopilot
export VERSION=v0.1.0
make docker-push

# 或手动推送单个镜像
docker push ghcr.io/your-org/grid-autopilot/gmcp-data-ingestion:v0.1.0
```

### 使用 Docker Compose 部署

#### 开发环境部署

```bash
# 启动所有依赖服务
docker-compose -f infrastructure/docker/docker-compose.dev.yml up -d

# 查看服务状态
docker-compose -f infrastructure/docker/docker-compose.dev.yml ps

# 查看日志
docker-compose -f infrastructure/docker/docker-compose.dev.yml logs -f

# 停止服务
docker-compose -f infrastructure/docker/docker-compose.dev.yml down

# 停止并删除数据卷
docker-compose -f infrastructure/docker/docker-compose.dev.yml down -v
```

#### 生产级 Docker Compose

创建 `docker-compose.prod.yml`:

```yaml
version: '3.8'

services:
  # 数据接入服务
  gmcp-data-ingestion:
    image: ghcr.io/your-org/grid-autopilot/gmcp-data-ingestion:v0.1.0
    container_name: gmcp-data-ingestion
    restart: always
    ports:
      - "8001:8001"
    environment:
      - KAFKA_BOOTSTRAP_SERVERS=kafka:9092
      - POSTGRES_DSN=postgresql://grid_autopilot:${DB_PASSWORD}@postgres:5432/grid_autopilot
      - REDIS_URL=redis://redis:6379/0
      - LOG_LEVEL=INFO
      - ENVIRONMENT=production
    depends_on:
      - postgres
      - kafka
      - redis
    volumes:
      - ./configs/prod:/app/configs
      - ./logs:/app/logs
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8001/health"]
      interval: 30s
      timeout: 10s
      retries: 3
    networks:
      - grid-autopilot-network
    deploy:
      resources:
        limits:
          cpus: '2'
          memory: 4G
        reservations:
          cpus: '1'
          memory: 2G

  # 其他服务...
  # (省略,参考 docker-compose.dev.yml 添加其他服务)

networks:
  grid-autopilot-network:
    driver: bridge

volumes:
  postgres_data:
  kafka_data:
  redis_data:
```

**部署生产环境**:

```bash
# 设置环境变量
export DB_PASSWORD="your_secure_password"

# 启动生产环境
docker-compose -f docker-compose.prod.yml up -d

# 检查健康状态
docker ps --filter "name=gmcp" --format "table {{.Names}}\t{{.Status}}"
```

## Kubernetes 部署

### 前置条件

确保您有:

- Kubernetes 集群 (版本 >= 1.24)
- kubectl 命令行工具
- Helm 3.x (可选,用于 Chart 部署)
- 足够的集群资源 (推荐:16 vCPU, 32GB RAM)

### 验证集群

```bash
# 检查 kubectl 连接
kubectl cluster-info

# 查看节点状态
kubectl get nodes

# 查看可用资源
kubectl top nodes
```

### 创建命名空间

```bash
# 创建专用命名空间
kubectl create namespace grid-autopilot

# 设置为默认命名空间
kubectl config set-context --current --namespace=grid-autopilot

# 验证
kubectl config view --minify | grep namespace
```

### 配置 Secrets

```bash
# 创建数据库密码
kubectl create secret generic postgres-secret \
  --from-literal=username=grid_autopilot \
  --from-literal=password='your_secure_password' \
  -n grid-autopilot

# 创建镜像拉取凭证
kubectl create secret docker-registry ghcr-secret \
  --docker-server=ghcr.io \
  --docker-username=your-username \
  --docker-password=your-token \
  --docker-email=your-email@example.com \
  -n grid-autopilot

# 创建应用配置
kubectl create configmap app-config \
  --from-file=configs/prod/app.yaml \
  -n grid-autopilot

# 查看 Secrets
kubectl get secrets -n grid-autopilot
```

### 部署有状态服务

#### PostgreSQL StatefulSet

```yaml
# infrastructure/k8s/base/postgres-statefulset.yaml

apiVersion: v1
kind: Service
metadata:
  name: postgres
  namespace: grid-autopilot
spec:
  clusterIP: None  # Headless service
  selector:
    app: postgres
  ports:
    - port: 5432
      targetPort: 5432
---
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: postgres
  namespace: grid-autopilot
spec:
  serviceName: postgres
  replicas: 1
  selector:
    matchLabels:
      app: postgres
  template:
    metadata:
      labels:
        app: postgres
    spec:
      containers:
      - name: postgres
        image: postgres:15-alpine
        ports:
        - containerPort: 5432
        env:
        - name: POSTGRES_USER
          valueFrom:
            secretKeyRef:
              name: postgres-secret
              key: username
        - name: POSTGRES_PASSWORD
          valueFrom:
            secretKeyRef:
              name: postgres-secret
              key: password
        - name: POSTGRES_DB
          value: grid_autopilot
        - name: PGDATA
          value: /var/lib/postgresql/data/pgdata
        volumeMounts:
        - name: postgres-storage
          mountPath: /var/lib/postgresql/data
        resources:
          requests:
            memory: "2Gi"
            cpu: "1000m"
          limits:
            memory: "4Gi"
            cpu: "2000m"
  volumeClaimTemplates:
  - metadata:
      name: postgres-storage
    spec:
      accessModes: [ "ReadWriteOnce" ]
      storageClassName: standard  # 根据集群修改
      resources:
        requests:
          storage: 50Gi
```

**部署 PostgreSQL**:

```bash
kubectl apply -f infrastructure/k8s/base/postgres-statefulset.yaml

# 查看状态
kubectl get statefulset postgres -n grid-autopilot
kubectl get pvc -n grid-autopilot
```

#### Redis Cluster

```bash
# 使用 Helm 部署 Redis 集群
helm repo add bitnami https://charts.bitnami.com/bitnami
helm repo update

helm install redis bitnami/redis \
  --namespace grid-autopilot \
  --set auth.password=your_redis_password \
  --set master.persistence.size=10Gi \
  --set replica.replicaCount=2 \
  --set replica.persistence.size=10Gi

# 查看 Redis 状态
kubectl get pods -l app.kubernetes.io/name=redis -n grid-autopilot
```

#### Kafka Cluster

```bash
# 使用 Strimzi Operator 部署 Kafka
kubectl create namespace kafka
kubectl apply -f 'https://strimzi.io/install/latest?namespace=kafka'

# 创建 Kafka 集群
cat <<EOF | kubectl apply -f -
apiVersion: kafka.strimzi.io/v1beta2
kind: Kafka
metadata:
  name: grid-autopilot-kafka
  namespace: grid-autopilot
spec:
  kafka:
    version: 3.5.0
    replicas: 3
    listeners:
      - name: plain
        port: 9092
        type: internal
        tls: false
      - name: tls
        port: 9093
        type: internal
        tls: true
    config:
      offsets.topic.replication.factor: 3
      transaction.state.log.replication.factor: 3
      transaction.state.log.min.isr: 2
    storage:
      type: persistent-claim
      size: 100Gi
      deleteClaim: false
  zookeeper:
    replicas: 3
    storage:
      type: persistent-claim
      size: 10Gi
      deleteClaim: false
  entityOperator:
    topicOperator: {}
    userOperator: {}
EOF

# 查看 Kafka 状态
kubectl get kafka grid-autopilot-kafka -n grid-autopilot
kubectl get pods -l strimzi.io/cluster=grid-autopilot-kafka -n grid-autopilot
```

### 部署应用服务

#### Deployment 配置

```yaml
# infrastructure/k8s/base/gmcp-data-ingestion-deployment.yaml

apiVersion: apps/v1
kind: Deployment
metadata:
  name: gmcp-data-ingestion
  namespace: grid-autopilot
  labels:
    app: gmcp-data-ingestion
    tier: gmcp
spec:
  replicas: 3
  selector:
    matchLabels:
      app: gmcp-data-ingestion
  template:
    metadata:
      labels:
        app: gmcp-data-ingestion
        tier: gmcp
    spec:
      imagePullSecrets:
      - name: ghcr-secret
      containers:
      - name: data-ingestion
        image: ghcr.io/your-org/grid-autopilot/gmcp-data-ingestion:v0.1.0
        imagePullPolicy: IfNotPresent
        ports:
        - containerPort: 8001
          name: http
        env:
        - name: ENVIRONMENT
          value: "production"
        - name: LOG_LEVEL
          value: "INFO"
        - name: KAFKA_BOOTSTRAP_SERVERS
          value: "grid-autopilot-kafka-kafka-bootstrap:9092"
        - name: POSTGRES_DSN
          value: "postgresql://$(POSTGRES_USER):$(POSTGRES_PASSWORD)@postgres:5432/grid_autopilot"
        - name: POSTGRES_USER
          valueFrom:
            secretKeyRef:
              name: postgres-secret
              key: username
        - name: POSTGRES_PASSWORD
          valueFrom:
            secretKeyRef:
              name: postgres-secret
              key: password
        - name: REDIS_URL
          value: "redis://:$(REDIS_PASSWORD)@redis-master:6379/0"
        - name: REDIS_PASSWORD
          valueFrom:
            secretKeyRef:
              name: redis
              key: redis-password
        resources:
          requests:
            memory: "1Gi"
            cpu: "500m"
          limits:
            memory: "2Gi"
            cpu: "1000m"
        livenessProbe:
          httpGet:
            path: /health
            port: 8001
          initialDelaySeconds: 30
          periodSeconds: 10
          timeoutSeconds: 5
          failureThreshold: 3
        readinessProbe:
          httpGet:
            path: /ready
            port: 8001
          initialDelaySeconds: 10
          periodSeconds: 5
          timeoutSeconds: 3
          failureThreshold: 3
---
apiVersion: v1
kind: Service
metadata:
  name: gmcp-data-ingestion
  namespace: grid-autopilot
spec:
  type: ClusterIP
  selector:
    app: gmcp-data-ingestion
  ports:
  - port: 8001
    targetPort: 8001
    protocol: TCP
    name: http
```

**部署应用**:

```bash
# 部署所有应用服务
kubectl apply -f infrastructure/k8s/base/

# 查看部署状态
kubectl get deployments -n grid-autopilot
kubectl get pods -n grid-autopilot

# 查看服务
kubectl get svc -n grid-autopilot
```

### 配置 Ingress

```yaml
# infrastructure/k8s/base/ingress.yaml

apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: grid-autopilot-ingress
  namespace: grid-autopilot
  annotations:
    nginx.ingress.kubernetes.io/rewrite-target: /
    cert-manager.io/cluster-issuer: letsencrypt-prod
spec:
  ingressClassName: nginx
  tls:
  - hosts:
    - api.grid-autopilot.example.com
    secretName: grid-autopilot-tls
  rules:
  - host: api.grid-autopilot.example.com
    http:
      paths:
      - path: /api/v1/gmcp/ingest
        pathType: Prefix
        backend:
          service:
            name: gmcp-data-ingestion
            port:
              number: 8001
      - path: /api/v1/isdp/schedule
        pathType: Prefix
        backend:
          service:
            name: isdp-scheduling
            port:
              number: 8002
      # 添加其他服务路由...
```

**部署 Ingress**:

```bash
# 安装 NGINX Ingress Controller
kubectl apply -f https://raw.githubusercontent.com/kubernetes/ingress-nginx/main/deploy/static/provider/cloud/deploy.yaml

# 部署 Ingress 规则
kubectl apply -f infrastructure/k8s/base/ingress.yaml

# 查看 Ingress
kubectl get ingress -n grid-autopilot

# 获取外部 IP
kubectl get svc -n ingress-nginx
```

### 使用 Kustomize 管理多环境

#### 目录结构

```
infrastructure/k8s/
├── base/                       # 基础配置
│   ├── kustomization.yaml
│   ├── postgres-statefulset.yaml
│   ├── gmcp-data-ingestion-deployment.yaml
│   └── ...
└── overlays/                   # 环境覆盖
    ├── dev/
    │   ├── kustomization.yaml
    │   └── patch-replicas.yaml
    ├── staging/
    │   ├── kustomization.yaml
    │   └── patch-replicas.yaml
    └── prod/
        ├── kustomization.yaml
        ├── patch-replicas.yaml
        └── patch-resources.yaml
```

#### 基础配置

```yaml
# infrastructure/k8s/base/kustomization.yaml

apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization

namespace: grid-autopilot

resources:
  - postgres-statefulset.yaml
  - gmcp-data-ingestion-deployment.yaml
  - isdp-scheduling-deployment.yaml
  - fcds-diagnosis-deployment.yaml
  - ingress.yaml

commonLabels:
  app.kubernetes.io/name: grid-autopilot
  app.kubernetes.io/managed-by: kustomize
```

#### 生产环境覆盖

```yaml
# infrastructure/k8s/overlays/prod/kustomization.yaml

apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization

bases:
  - ../../base

namespace: grid-autopilot

patchesStrategicMerge:
  - patch-replicas.yaml
  - patch-resources.yaml

images:
  - name: ghcr.io/your-org/grid-autopilot/gmcp-data-ingestion
    newTag: v0.1.0

configMapGenerator:
  - name: app-config
    files:
      - configs/app.yaml
```

```yaml
# infrastructure/k8s/overlays/prod/patch-replicas.yaml

apiVersion: apps/v1
kind: Deployment
metadata:
  name: gmcp-data-ingestion
spec:
  replicas: 5
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: isdp-scheduling
spec:
  replicas: 3
```

**部署到生产环境**:

```bash
# 查看生成的配置(不应用)
kubectl kustomize infrastructure/k8s/overlays/prod

# 部署到生产环境
make k8s-deploy-prod

# 或手动部署
kubectl apply -k infrastructure/k8s/overlays/prod

# 查看部署状态
kubectl get all -n grid-autopilot
```

## 监控和日志

### Prometheus 监控

#### 安装 Prometheus Stack

```bash
# 添加 Helm 仓库
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo update

# 安装 kube-prometheus-stack
helm install prometheus prometheus-community/kube-prometheus-stack \
  --namespace monitoring \
  --create-namespace \
  --set prometheus.prometheusSpec.serviceMonitorSelectorNilUsesHelmValues=false

# 查看监控组件
kubectl get pods -n monitoring
```

#### 配置 ServiceMonitor

```yaml
# infrastructure/k8s/base/servicemonitor.yaml

apiVersion: monitoring.coreos.com/v1
kind: ServiceMonitor
metadata:
  name: gmcp-data-ingestion
  namespace: grid-autopilot
  labels:
    app: gmcp-data-ingestion
spec:
  selector:
    matchLabels:
      app: gmcp-data-ingestion
  endpoints:
  - port: http
    path: /metrics
    interval: 30s
```

#### 应用代码暴露指标

```python
# services/gmcp/data_ingestion/main.py

from prometheus_client import Counter, Histogram, generate_latest
from fastapi import FastAPI

app = FastAPI()

# 定义指标
REQUEST_COUNT = Counter(
    'http_requests_total',
    'Total HTTP requests',
    ['method', 'endpoint', 'status']
)

REQUEST_DURATION = Histogram(
    'http_request_duration_seconds',
    'HTTP request duration',
    ['method', 'endpoint']
)

@app.get("/metrics")
async def metrics():
    """Prometheus 指标端点"""
    return Response(generate_latest(), media_type="text/plain")

@app.middleware("http")
async def monitor_requests(request: Request, call_next):
    """监控中间件"""
    with REQUEST_DURATION.labels(
        method=request.method,
        endpoint=request.url.path
    ).time():
        response = await call_next(request)
        REQUEST_COUNT.labels(
            method=request.method,
            endpoint=request.url.path,
            status=response.status_code
        ).inc()
    return response
```

#### 访问 Grafana

```bash
# 获取 Grafana 密码
kubectl get secret -n monitoring prometheus-grafana \
  -o jsonpath="{.data.admin-password}" | base64 --decode

# 端口转发
kubectl port-forward -n monitoring svc/prometheus-grafana 3000:80

# 访问 http://localhost:3000
# 用户名: admin
# 密码: <上面获取的密码>
```

导入预设 Dashboard:
1. 进入 Grafana → Dashboards → Import
2. 输入 Dashboard ID: `12740` (Kubernetes 集群监控)
3. 输入 Dashboard ID: `7587` (PostgreSQL)

### 日志收集

#### 安装 Loki Stack

```bash
# 安装 Loki + Promtail
helm install loki grafana/loki-stack \
  --namespace monitoring \
  --set grafana.enabled=false \
  --set prometheus.enabled=false \
  --set promtail.enabled=true

# 查看 Loki 服务
kubectl get svc loki -n monitoring
```

#### 配置 Grafana 数据源

1. Grafana → Configuration → Data Sources → Add data source
2. 选择 Loki
3. URL: `http://loki:3100`
4. Save & Test

#### 查询日志

```
# Loki 查询语法示例

# 查看特定 Pod 的日志
{pod="gmcp-data-ingestion-xxxxx"}

# 查看特定命名空间的所有日志
{namespace="grid-autopilot"}

# 过滤包含 "error" 的日志
{namespace="grid-autopilot"} |= "error"

# 正则表达式过滤
{app="gmcp-data-ingestion"} |~ "ERROR|FATAL"

# 统计错误数
sum(rate({namespace="grid-autopilot"} |= "error" [5m])) by (pod)
```

### 告警配置

```yaml
# infrastructure/k8s/base/prometheusrule.yaml

apiVersion: monitoring.coreos.com/v1
kind: PrometheusRule
metadata:
  name: grid-autopilot-alerts
  namespace: grid-autopilot
spec:
  groups:
  - name: grid-autopilot
    interval: 30s
    rules:
    - alert: HighErrorRate
      expr: |
        sum(rate(http_requests_total{status=~"5.."}[5m])) by (app)
        /
        sum(rate(http_requests_total[5m])) by (app)
        > 0.05
      for: 5m
      labels:
        severity: warning
      annotations:
        summary: "High error rate detected in {{ $labels.app }}"
        description: "Error rate is {{ $value | humanizePercentage }}"

    - alert: PodCrashLooping
      expr: rate(kube_pod_container_status_restarts_total[15m]) > 0
      for: 5m
      labels:
        severity: critical
      annotations:
        summary: "Pod {{ $labels.pod }} is crash looping"
        description: "Pod has restarted {{ $value }} times in last 15 minutes"

    - alert: HighMemoryUsage
      expr: |
        (sum(container_memory_working_set_bytes) by (pod)
        /
        sum(container_spec_memory_limit_bytes) by (pod)) > 0.9
      for: 5m
      labels:
        severity: warning
      annotations:
        summary: "High memory usage in {{ $labels.pod }}"
        description: "Memory usage is {{ $value | humanizePercentage }}"
```

## 运维操作

### 滚动更新

```bash
# 更新镜像版本
kubectl set image deployment/gmcp-data-ingestion \
  data-ingestion=ghcr.io/your-org/grid-autopilot/gmcp-data-ingestion:v0.2.0 \
  -n grid-autopilot

# 查看更新状态
kubectl rollout status deployment/gmcp-data-ingestion -n grid-autopilot

# 查看更新历史
kubectl rollout history deployment/gmcp-data-ingestion -n grid-autopilot

# 回滚到上一版本
kubectl rollout undo deployment/gmcp-data-ingestion -n grid-autopilot

# 回滚到特定版本
kubectl rollout undo deployment/gmcp-data-ingestion --to-revision=2 -n grid-autopilot
```

### 扩缩容

```bash
# 手动扩容
kubectl scale deployment gmcp-data-ingestion --replicas=5 -n grid-autopilot

# 配置 HPA (水平自动扩缩容)
kubectl autoscale deployment gmcp-data-ingestion \
  --min=3 \
  --max=10 \
  --cpu-percent=70 \
  -n grid-autopilot

# 查看 HPA 状态
kubectl get hpa -n grid-autopilot
```

### 备份和恢复

#### PostgreSQL 备份

```bash
# 创建备份任务
kubectl run postgres-backup --rm -i --tty \
  --image=postgres:15-alpine \
  --namespace=grid-autopilot \
  --command -- /bin/bash

# 在容器内执行备份
pg_dump -h postgres -U grid_autopilot -d grid_autopilot > /backup/dump_$(date +%Y%m%d).sql

# 复制备份文件到本地
kubectl cp grid-autopilot/postgres-0:/backup/dump_20260104.sql ./backup/
```

#### 使用 Velero 备份整个命名空间

```bash
# 安装 Velero
velero install \
  --provider aws \
  --bucket grid-autopilot-backups \
  --secret-file ./credentials-velero

# 备份命名空间
velero backup create grid-autopilot-backup-$(date +%Y%m%d) \
  --include-namespaces grid-autopilot

# 查看备份
velero backup get

# 恢复
velero restore create --from-backup grid-autopilot-backup-20260104
```

### 故障排查

```bash
# 查看 Pod 日志
kubectl logs -f gmcp-data-ingestion-xxxxx -n grid-autopilot

# 查看最近的事件
kubectl get events -n grid-autopilot --sort-by='.lastTimestamp'

# 进入容器调试
kubectl exec -it gmcp-data-ingestion-xxxxx -n grid-autopilot -- /bin/bash

# 查看资源使用情况
kubectl top pods -n grid-autopilot
kubectl top nodes

# 描述资源详情
kubectl describe pod gmcp-data-ingestion-xxxxx -n grid-autopilot
```

## 安全加固

### RBAC 配置

```yaml
# infrastructure/k8s/base/rbac.yaml

apiVersion: v1
kind: ServiceAccount
metadata:
  name: grid-autopilot-sa
  namespace: grid-autopilot
---
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: grid-autopilot-role
  namespace: grid-autopilot
rules:
- apiGroups: [""]
  resources: ["pods", "services", "configmaps"]
  verbs: ["get", "list", "watch"]
- apiGroups: ["apps"]
  resources: ["deployments", "statefulsets"]
  verbs: ["get", "list"]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: grid-autopilot-rolebinding
  namespace: grid-autopilot
subjects:
- kind: ServiceAccount
  name: grid-autopilot-sa
  namespace: grid-autopilot
roleRef:
  kind: Role
  name: grid-autopilot-role
  apiGroup: rbac.authorization.k8s.io
```

### NetworkPolicy

```yaml
# infrastructure/k8s/base/networkpolicy.yaml

apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-gmcp-to-db
  namespace: grid-autopilot
spec:
  podSelector:
    matchLabels:
      tier: gmcp
  policyTypes:
  - Egress
  egress:
  - to:
    - podSelector:
        matchLabels:
          app: postgres
    ports:
    - protocol: TCP
      port: 5432
  - to:
    - podSelector:
        matchLabels:
          app: kafka
    ports:
    - protocol: TCP
      port: 9092
```

## 性能优化

### 资源配置建议

| 服务 | CPU Request | CPU Limit | Memory Request | Memory Limit | 副本数 (生产) |
|------|------------|-----------|----------------|--------------|--------------|
| gmcp-data-ingestion | 500m | 1000m | 1Gi | 2Gi | 3-5 |
| gmcp-topology | 1000m | 2000m | 2Gi | 4Gi | 2-3 |
| isdp-llm-engine | 4000m | 8000m | 16Gi | 32Gi | 2 |
| isdp-scheduling | 1000m | 2000m | 2Gi | 4Gi | 3 |
| fcds-diagnosis | 1000m | 2000m | 2Gi | 4Gi | 2-3 |

### 数据库优化

```sql
-- PostgreSQL 性能优化配置

-- 连接池配置
ALTER SYSTEM SET max_connections = 200;
ALTER SYSTEM SET shared_buffers = '4GB';
ALTER SYSTEM SET effective_cache_size = '12GB';

-- 查询优化
ALTER SYSTEM SET work_mem = '64MB';
ALTER SYSTEM SET maintenance_work_mem = '512MB';

-- 日志配置
ALTER SYSTEM SET log_min_duration_statement = 1000;  -- 记录慢查询
```

## 常见问题

### Q1: Pod 无法启动,一直 Pending

**检查**:
```bash
kubectl describe pod <pod-name> -n grid-autopilot
```

**常见原因**:
- 资源不足 → 扩容节点或减少资源请求
- PVC 无法绑定 → 检查 StorageClass
- 镜像拉取失败 → 检查 imagePullSecrets

### Q2: 服务间无法通信

**检查**:
```bash
# 测试 DNS 解析
kubectl run -it --rm debug --image=busybox -n grid-autopilot -- nslookup postgres

# 测试网络连接
kubectl run -it --rm debug --image=nicolaka/netshoot -n grid-autopilot -- telnet postgres 5432
```

### Q3: 性能下降

**排查步骤**:
1. 查看资源使用: `kubectl top pods -n grid-autopilot`
2. 检查日志错误: `kubectl logs <pod> -n grid-autopilot | grep -i error`
3. 查看数据库连接: 检查连接池配置
4. 分析慢查询: 查看数据库慢查询日志

## 总结

本指南涵盖了 Grid AutoPilot 的完整部署流程。关键要点:

- **Docker 部署**:适合开发和小规模测试
- **Kubernetes 部署**:生产环境推荐,支持高可用和弹性扩缩容
- **监控告警**:使用 Prometheus + Grafana 实时监控系统状态
- **日志收集**:使用 Loki 集中管理日志
- **安全加固**:配置 RBAC、NetworkPolicy、Secrets 管理

## 下一步

- 查看 [运维手册](../operations/) 了解日常运维操作
- 查看 [故障排查指南](../troubleshooting/) 学习问题诊断
- 查看 [性能调优指南](../performance/) 优化系统性能

如有问题,请联系运维团队或提交 Issue。
