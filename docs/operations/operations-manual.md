# Grid AutoPilot - 运维手册 (Operations Manual)

> **版本**: v1.0.0
> **更新日期**: 2026-01-16
> **适用范围**: 生产环境、测试环境

---

## 目录

1. [系统概览](#系统概览)
2. [部署指南](#部署指南)
3. [配置管理](#配置管理)
4. [监控与告警](#监控与告警)
5. [日常运维](#日常运维)
6. [故障排查](#故障排查)
7. [备份与恢复](#备份与恢复)
8. [扩容与性能调优](#扩容与性能调优)
9. [安全加固](#安全加固)
10. [应急预案](#应急预案)

---

## 系统概览

### 架构组成

Grid AutoPilot 由 3 个主要子系统、18 个微服务组成:

**ISDP - 智能调度决策平台 (6 services)**
- isdp-llm-engine (8000) - 调度大模型服务
- isdp-retrieval (8001) - 知识检索服务
- isdp-scheduling (8002) - 计划编排服务
- isdp-risk-check (8003) - 风险校核服务
- isdp-ticket-gen (8004) - 票据生成服务
- isdp-task-graph (8005) - 任务图谱服务

**GMCP - 电网多模态认知平台 (8 services)**
- gmcp-data-ingestion (9000) - 数据接入服务
- gmcp-time-series (9001) - 时序分析服务
- gmcp-vision (9002) - 视觉识别服务
- gmcp-nlp (9003) - 文本理解服务
- gmcp-topology (9004) - 拓扑建模服务
- gmcp-consistency (9005) - 图实校验服务
- gmcp-knowledge (9006) - 知识图谱服务
- gmcp-digital-twin (9007) - 数字孪生服务

**FCDS - 故障协同处置系统 (4 services)**
- fcds-alarm-fusion (7000) - 告警融合服务
- fcds-situation (7003) - 态势感知服务
- fcds-diagnosis (7001) - 故障诊断服务
- fcds-decision (7002) - 处置决策服务

### 基础设施依赖

| 组件 | 版本 | 用途 |
|------|------|------|
| PostgreSQL | 15.x | 关系型数据库 |
| Redis | 7.x | 缓存与会话存储 |
| Kafka | 3.6.x | 消息队列 |
| Neo4j | 5.x | 知识图谱数据库 |
| Milvus | 2.3.x | 向量数据库 |
| Jaeger | 1.51 | 分布式追踪 |
| Prometheus | 2.48 | 指标采集 |
| Grafana | 10.2 | 监控可视化 |
| Loki | 2.9 | 日志聚合 |

### 资源需求

**开发环境 (最小配置)**
- CPU: 15 cores
- 内存: 40Gi
- 存储: 100Gi

**生产环境 (推荐配置)**
- CPU: 80 cores
- 内存: 200Gi
- 存储: 2Ti (SSD)
- 网络: 10Gbps

---

## 部署指南

### 前置条件

1. **Kubernetes 集群** (v1.25+)
   ```bash
   kubectl version --short
   ```

2. **Helm** (v3.12+)
   ```bash
   helm version
   ```

3. **Container Registry 访问权限**
   ```bash
   docker login <your-registry>
   ```

4. **kubectl 配置**
   ```bash
   kubectl config current-context
   ```

### 部署步骤

#### 1. 创建命名空间

```bash
kubectl create namespace grid-autopilot
kubectl create namespace grid-autopilot-dev
```

#### 2. 创建 Secrets

```bash
# PostgreSQL密码
kubectl create secret generic postgresql-secret \
  --from-literal=password=<your-postgresql-password> \
  -n grid-autopilot

# Neo4j密码
kubectl create secret generic neo4j-secret \
  --from-literal=password=<your-neo4j-password> \
  -n grid-autopilot

# API Keys (LLM等)
kubectl create secret generic api-keys \
  --from-literal=openai-api-key=<your-openai-key> \
  --from-literal=anthropic-api-key=<your-anthropic-key> \
  -n grid-autopilot
```

#### 3. 部署基础设施依赖

```bash
# 添加 Helm repos
helm repo add bitnami https://charts.bitnami.com/bitnami
helm repo add jaegertracing https://jaegertracing.github.io/helm-charts
helm repo update

# 安装依赖 (由 Grid AutoPilot chart 自动管理)
# 或手动安装:
helm install postgresql bitnami/postgresql -f values-postgresql.yaml -n grid-autopilot
helm install redis bitnami/redis -f values-redis.yaml -n grid-autopilot
helm install kafka bitnami/kafka -f values-kafka.yaml -n grid-autopilot
```

#### 4. 部署 Grid AutoPilot

**开发环境:**
```bash
helm install grid-autopilot ./infrastructure/helm/grid-autopilot \
  -f ./infrastructure/helm/grid-autopilot/values-dev.yaml \
  -n grid-autopilot-dev \
  --create-namespace
```

**生产环境:**
```bash
helm install grid-autopilot ./infrastructure/helm/grid-autopilot \
  -f ./infrastructure/helm/grid-autopilot/values-prod.yaml \
  -n grid-autopilot \
  --create-namespace
```

#### 5. 验证部署

```bash
# 检查所有 Pods 状态
kubectl get pods -n grid-autopilot

# 检查服务状态
kubectl get svc -n grid-autopilot

# 检查健康状态
kubectl get pods -n grid-autopilot -o json | \
  jq -r '.items[] | select(.status.phase=="Running") | .metadata.name' | \
  xargs -I {} kubectl exec -n grid-autopilot {} -- curl -s http://localhost:8000/health/ready | jq
```

### 使用 Kustomize 部署

```bash
# 开发环境
kubectl apply -k infrastructure/k8s/overlays/dev

# 生产环境
kubectl apply -k infrastructure/k8s/overlays/prod
```

### 升级部署

```bash
# 升级到新版本
helm upgrade grid-autopilot ./infrastructure/helm/grid-autopilot \
  -f ./infrastructure/helm/grid-autopilot/values-prod.yaml \
  -n grid-autopilot

# 回滚到上一个版本
helm rollback grid-autopilot -n grid-autopilot

# 查看发布历史
helm history grid-autopilot -n grid-autopilot
```

### 卸载

```bash
# 卸载应用
helm uninstall grid-autopilot -n grid-autopilot

# 删除 PVC (注意: 会删除所有数据!)
kubectl delete pvc -n grid-autopilot --all

# 删除命名空间
kubectl delete namespace grid-autopilot
```

---

## 配置管理

### ConfigMap 管理

```bash
# 查看当前配置
kubectl get configmap grid-autopilot-config -n grid-autopilot -o yaml

# 更新配置
kubectl edit configmap grid-autopilot-config -n grid-autopilot

# 重启服务以应用新配置
kubectl rollout restart deployment/isdp-llm-engine -n grid-autopilot
```

### 环境变量配置

主要配置项:

| 变量名 | 说明 | 默认值 |
|--------|------|--------|
| `LOG_LEVEL` | 日志级别 | `INFO` |
| `JAEGER_ENDPOINT` | Jaeger 追踪端点 | `http://jaeger-collector:14268/api/traces` |
| `OPENTELEMETRY_SAMPLING_RATE` | 追踪采样率 | `0.1` (生产), `1.0` (开发) |
| `POSTGRES_HOST` | PostgreSQL 主机 | `postgresql` |
| `REDIS_HOST` | Redis 主机 | `redis-master` |
| `KAFKA_BOOTSTRAP_SERVERS` | Kafka 地址 | `kafka:9092` |

### 服务特定配置

#### LLM Engine 配置

```yaml
# isdp-llm-engine ConfigMap
llm:
  default_model: "qwen2.5-72b"
  max_tokens: 2048
  temperature: 0.7
  vllm_endpoint: "http://vllm:8000"
  cache_ttl: 3600
```

#### 数字孪生配置

```yaml
# gmcp-digital-twin ConfigMap
simulation:
  time_step: 0.1
  max_iterations: 1000
  solver: "pandapower"
  parallel_simulations: 4
```

### 动态配置更新

```bash
# 更新 ConfigMap (无需重启)
kubectl patch configmap grid-autopilot-config -n grid-autopilot \
  --type merge -p '{"data":{"LOG_LEVEL":"DEBUG"}}'

# 触发配置重载 (如果服务支持热更新)
kubectl exec -n grid-autopilot isdp-llm-engine-0 -- \
  curl -X POST http://localhost:8000/admin/reload-config
```

---

## 监控与告警

### Prometheus 指标查询

**访问 Prometheus UI:**
```bash
kubectl port-forward -n grid-autopilot svc/prometheus 9090:9090
# 访问 http://localhost:9090
```

**常用 PromQL 查询:**

```promql
# 服务可用性
up{job=~"isdp-.*|gmcp-.*|fcds-.*"}

# 请求率 (qps)
sum(rate(http_requests_total[5m])) by (service_group, job)

# 错误率
sum(rate(http_requests_total{status=~"5.."}[5m])) by (job) /
sum(rate(http_requests_total[5m])) by (job) * 100

# P95 延迟
histogram_quantile(0.95, rate(http_request_duration_seconds_bucket[5m]))

# 内存使用
process_resident_memory_bytes / 1024 / 1024 / 1024  # GB
```

### Grafana 仪表盘

**访问 Grafana:**
```bash
kubectl port-forward -n grid-autopilot svc/grafana 3000:3000
# 访问 http://localhost:3000
# 用户名: admin, 密码: admin (首次登录需修改)
```

**预置仪表盘:**
1. **Grid AutoPilot - Overview**: 系统总览
2. **ISDP Services**: ISDP 服务详情
3. **GMCP Services**: GMCP 服务详情
4. **FCDS Services**: FCDS 服务详情

### Loki 日志查询

**访问 Loki:**
```bash
kubectl port-forward -n grid-autopilot svc/loki 3100:3100
```

**LogQL 查询示例:**

```logql
# 查看特定服务日志
{namespace="grid-autopilot", service_group="isdp", component="llm-engine"}

# 搜索错误日志
{namespace="grid-autopilot"} |= "error" or "ERROR"

# 统计错误数量
sum(count_over_time({namespace="grid-autopilot"} |= "error" [5m]))

# 查看最近的 100 条日志
{namespace="grid-autopilot"} | limit 100
```

### Jaeger 分布式追踪

**访问 Jaeger UI:**
```bash
kubectl port-forward -n grid-autopilot svc/jaeger-query 16686:16686
# 访问 http://localhost:16686
```

**追踪分析:**
1. 选择服务 (如 `isdp-llm-engine`)
2. 设置时间范围
3. 查找特定操作 (如 `POST /v1/completions`)
4. 分析调用链和延迟

### 告警规则

**查看当前告警:**
```bash
kubectl port-forward -n grid-autopilot svc/prometheus 9090:9090
# 访问 http://localhost:9090/alerts
```

**预置告警:**
1. **ServiceDown**: 服务宕机超过 1 分钟
2. **HighErrorRate**: 错误率 > 5% 持续 5 分钟
3. **HighLatency**: P95 延迟 > 1s 持续 5 分钟
4. **HighMemoryUsage**: 内存使用 > 7GB 持续 5 分钟

**配置 Alertmanager (可选):**
```yaml
# alertmanager-config.yaml
global:
  resolve_timeout: 5m

route:
  receiver: 'email'
  group_by: ['alertname', 'cluster']
  group_wait: 30s
  group_interval: 5m
  repeat_interval: 12h

receivers:
  - name: 'email'
    email_configs:
      - to: 'ops-team@example.com'
        from: 'alertmanager@example.com'
        smarthost: 'smtp.example.com:587'
        auth_username: 'alertmanager'
        auth_password: '<password>'
```

---

## 日常运维

### 服务健康检查

```bash
# 检查所有服务健康状态
for svc in isdp-llm-engine isdp-retrieval isdp-scheduling; do
  echo "=== $svc ==="
  kubectl exec -n grid-autopilot deploy/$svc -- \
    curl -s http://localhost:8000/health | jq
done

# 批量检查就绪状态
kubectl get pods -n grid-autopilot -o json | \
  jq -r '.items[] | select(.status.phase=="Running") |
  "\(.metadata.name): \(.status.conditions[] | select(.type=="Ready") | .status)"'
```

### 日志查看

```bash
# 查看实时日志
kubectl logs -f -n grid-autopilot deploy/isdp-llm-engine

# 查看所有副本日志
kubectl logs -f -n grid-autopilot -l app=isdp-llm-engine

# 查看最近 100 行日志
kubectl logs -n grid-autopilot deploy/isdp-llm-engine --tail=100

# 查看特定时间范围日志
kubectl logs -n grid-autopilot deploy/isdp-llm-engine --since=1h

# 导出日志到文件
kubectl logs -n grid-autopilot deploy/isdp-llm-engine > llm-engine.log
```

### 资源使用监控

```bash
# 查看 Pod 资源使用
kubectl top pods -n grid-autopilot

# 查看节点资源使用
kubectl top nodes

# 查看特定服务的资源限制
kubectl describe pod -n grid-autopilot -l app=isdp-llm-engine | grep -A5 "Limits\|Requests"
```

### 服务重启

```bash
# 滚动重启 Deployment
kubectl rollout restart deployment/isdp-llm-engine -n grid-autopilot

# 查看重启状态
kubectl rollout status deployment/isdp-llm-engine -n grid-autopilot

# 重启所有 ISDP 服务
kubectl rollout restart deployment -l service-group=isdp -n grid-autopilot
```

### 扩容/缩容

```bash
# 手动扩容
kubectl scale deployment/isdp-llm-engine --replicas=5 -n grid-autopilot

# 查看副本数
kubectl get deployment/isdp-llm-engine -n grid-autopilot

# 启用自动扩缩容 (HPA)
kubectl autoscale deployment/isdp-llm-engine \
  --min=2 --max=10 \
  --cpu-percent=70 \
  -n grid-autopilot

# 查看 HPA 状态
kubectl get hpa -n grid-autopilot
```

### 数据库维护

#### PostgreSQL

```bash
# 连接到 PostgreSQL
kubectl exec -it -n grid-autopilot postgresql-0 -- psql -U postgres

# 数据库备份
kubectl exec -n grid-autopilot postgresql-0 -- \
  pg_dump -U postgres grid_autopilot > backup-$(date +%Y%m%d).sql

# 查看数据库大小
kubectl exec -n grid-autopilot postgresql-0 -- \
  psql -U postgres -c "SELECT pg_database.datname, pg_size_pretty(pg_database_size(pg_database.datname)) FROM pg_database;"
```

#### Redis

```bash
# 连接到 Redis
kubectl exec -it -n grid-autopilot redis-master-0 -- redis-cli

# 查看 Redis 信息
kubectl exec -n grid-autopilot redis-master-0 -- redis-cli INFO

# 清空特定 key
kubectl exec -n grid-autopilot redis-master-0 -- \
  redis-cli DEL "cache:*"
```

#### Neo4j

```bash
# 连接到 Neo4j
kubectl exec -it -n grid-autopilot neo4j-0 -- cypher-shell -u neo4j -p <password>

# 查看节点数量
MATCH (n) RETURN count(n);

# 数据库备份
kubectl exec -n grid-autopilot neo4j-0 -- \
  neo4j-admin backup --from=localhost:6362 --backup-dir=/backups
```

### 定时任务

```bash
# 每日凌晨 2 点备份数据库
kubectl apply -f - <<EOF
apiVersion: batch/v1
kind: CronJob
metadata:
  name: daily-backup
  namespace: grid-autopilot
spec:
  schedule: "0 2 * * *"
  jobTemplate:
    spec:
      template:
        spec:
          containers:
          - name: backup
            image: postgres:15
            command:
            - /bin/sh
            - -c
            - pg_dump -h postgresql -U postgres grid_autopilot > /backups/backup-\$(date +\%Y\%m\%d).sql
            volumeMounts:
            - name: backups
              mountPath: /backups
          volumes:
          - name: backups
            persistentVolumeClaim:
              claimName: backup-pvc
          restartPolicy: OnFailure
EOF
```

---

## 故障排查

### 服务无法启动

**问题排查步骤:**

1. **检查 Pod 状态**
   ```bash
   kubectl describe pod -n grid-autopilot <pod-name>
   ```

2. **查看事件日志**
   ```bash
   kubectl get events -n grid-autopilot --sort-by='.lastTimestamp'
   ```

3. **检查容器日志**
   ```bash
   kubectl logs -n grid-autopilot <pod-name> --previous
   ```

4. **常见问题:**
   - **ImagePullBackOff**: 检查镜像名称、registry 访问权限
   - **CrashLoopBackOff**: 检查应用日志、环境变量配置
   - **Pending**: 检查资源配额、PVC 绑定状态

### 服务 503 错误

**排查步骤:**

1. **检查健康状态**
   ```bash
   kubectl exec -n grid-autopilot deploy/isdp-llm-engine -- \
     curl http://localhost:8000/health | jq
   ```

2. **检查依赖服务**
   ```bash
   # 检查数据库连接
   kubectl exec -n grid-autopilot deploy/isdp-llm-engine -- \
     nc -zv postgresql 5432

   # 检查 Redis 连接
   kubectl exec -n grid-autopilot deploy/isdp-llm-engine -- \
     nc -zv redis-master 6379
   ```

3. **查看详细日志**
   ```bash
   kubectl logs -n grid-autopilot deploy/isdp-llm-engine --tail=100 | grep -i "error\|exception"
   ```

### 性能问题

**排查步骤:**

1. **查看资源使用**
   ```bash
   kubectl top pods -n grid-autopilot
   ```

2. **查看 P95 延迟**
   ```promql
   histogram_quantile(0.95, rate(http_request_duration_seconds_bucket{job="isdp-llm-engine"}[5m]))
   ```

3. **分析慢请求**
   - 在 Jaeger UI 中搜索耗时 > 1s 的请求
   - 查看调用链中的瓶颈

4. **优化建议:**
   - 增加副本数
   - 调整资源限制 (CPU/Memory)
   - 启用缓存
   - 优化数据库查询

### 内存泄漏

**排查步骤:**

1. **监控内存使用趋势**
   ```promql
   process_resident_memory_bytes{job="isdp-llm-engine"} / 1024 / 1024 / 1024
   ```

2. **查看内存占用 Top 服务**
   ```bash
   kubectl top pods -n grid-autopilot --sort-by=memory
   ```

3. **生成内存 Dump (Python)**
   ```bash
   kubectl exec -n grid-autopilot <pod-name> -- \
     python -c "import gc; gc.collect(); print('GC done')"
   ```

4. **重启高内存 Pod**
   ```bash
   kubectl delete pod -n grid-autopilot <pod-name>
   ```

### 网络问题

**排查步骤:**

1. **测试服务间连通性**
   ```bash
   kubectl exec -n grid-autopilot deploy/isdp-llm-engine -- \
     curl -v http://isdp-retrieval:8001/health
   ```

2. **检查 DNS 解析**
   ```bash
   kubectl exec -n grid-autopilot deploy/isdp-llm-engine -- \
     nslookup isdp-retrieval
   ```

3. **查看 NetworkPolicy**
   ```bash
   kubectl get networkpolicy -n grid-autopilot
   ```

4. **抓包分析**
   ```bash
   kubectl exec -n grid-autopilot <pod-name> -- \
     tcpdump -i eth0 -w /tmp/capture.pcap
   ```

### 数据不一致

**排查步骤:**

1. **检查消息队列积压**
   ```bash
   kubectl exec -n grid-autopilot kafka-0 -- \
     kafka-consumer-groups.sh --bootstrap-server localhost:9092 --describe --group <group-id>
   ```

2. **验证数据库一致性**
   ```sql
   -- PostgreSQL
   SELECT COUNT(*) FROM tasks WHERE status = 'processing' AND updated_at < NOW() - INTERVAL '1 hour';
   ```

3. **检查分布式锁**
   ```bash
   kubectl exec -n grid-autopilot redis-master-0 -- redis-cli KEYS "lock:*"
   ```

---

## 备份与恢复

### PostgreSQL 备份

**完整备份:**
```bash
# 创建备份
kubectl exec -n grid-autopilot postgresql-0 -- \
  pg_dump -U postgres -Fc grid_autopilot > backup-full-$(date +%Y%m%d).dump

# 恢复备份
kubectl exec -i -n grid-autopilot postgresql-0 -- \
  pg_restore -U postgres -d grid_autopilot < backup-full-20260116.dump
```

**增量备份 (WAL archiving):**
```bash
# 配置 WAL 归档
kubectl exec -n grid-autopilot postgresql-0 -- \
  psql -U postgres -c "ALTER SYSTEM SET archive_mode = on;"
kubectl exec -n grid-autopilot postgresql-0 -- \
  psql -U postgres -c "ALTER SYSTEM SET archive_command = 'cp %p /archive/%f';"
```

### Neo4j 备份

```bash
# 在线备份
kubectl exec -n grid-autopilot neo4j-0 -- \
  neo4j-admin backup --from=localhost:6362 --backup-dir=/backups/neo4j-$(date +%Y%m%d)

# 离线备份 (需停止服务)
kubectl scale statefulset/neo4j --replicas=0 -n grid-autopilot
kubectl exec -n grid-autopilot neo4j-0 -- \
  tar czf /backups/neo4j-data-$(date +%Y%m%d).tar.gz /data
kubectl scale statefulset/neo4j --replicas=1 -n grid-autopilot
```

### Milvus 备份

```bash
# 导出集合
kubectl exec -n grid-autopilot milvus-0 -- \
  milvus-backup export --collection=embeddings --output=/backups/milvus-$(date +%Y%m%d)
```

### 配置备份

```bash
# 备份所有 ConfigMaps 和 Secrets
kubectl get configmap,secret -n grid-autopilot -o yaml > config-backup-$(date +%Y%m%d).yaml
```

### 灾难恢复流程

1. **评估损坏范围**
2. **停止受影响服务**
3. **恢复数据库**
4. **验证数据完整性**
5. **重启服务**
6. **验证功能**
7. **记录事故报告**

---

## 扩容与性能调优

### 水平扩容

**LLM Engine 扩容 (高并发场景):**
```bash
# 扩容到 5 个副本
kubectl scale deployment/isdp-llm-engine --replicas=5 -n grid-autopilot

# 或更新 Helm values
helm upgrade grid-autopilot ./infrastructure/helm/grid-autopilot \
  --set isdp.llmEngine.replicaCount=5 \
  -n grid-autopilot
```

**启用 HPA (自动扩容):**
```yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: isdp-llm-engine-hpa
  namespace: grid-autopilot
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: isdp-llm-engine
  minReplicas: 2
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

### 垂直扩容

**调整资源限制:**
```bash
# 增加 CPU 和内存
kubectl set resources deployment/isdp-llm-engine \
  --requests=cpu=2000m,memory=8Gi \
  --limits=cpu=4000m,memory=16Gi \
  -n grid-autopilot
```

### 数据库优化

**PostgreSQL 性能调优:**
```sql
-- 查看慢查询
SELECT query, calls, total_time, mean_time
FROM pg_stat_statements
ORDER BY mean_time DESC
LIMIT 10;

-- 创建索引
CREATE INDEX CONCURRENTLY idx_tasks_status ON tasks(status);
CREATE INDEX CONCURRENTLY idx_tasks_created_at ON tasks(created_at);

-- 分析表
ANALYZE tasks;

-- 清理vacuum
VACUUM ANALYZE;
```

**Redis 优化:**
```bash
# 设置内存淘汰策略
kubectl exec -n grid-autopilot redis-master-0 -- \
  redis-cli CONFIG SET maxmemory-policy allkeys-lru

# 启用持久化
kubectl exec -n grid-autopilot redis-master-0 -- \
  redis-cli CONFIG SET save "900 1 300 10 60 10000"
```

### 缓存策略

**LLM Response Caching:**
```python
# 在 isdp-llm-engine 中启用缓存
cache_config:
  enabled: true
  ttl: 3600  # 1 hour
  max_size: 10000
```

**向量检索缓存:**
```python
# 在 isdp-retrieval 中启用缓存
embedding_cache:
  enabled: true
  ttl: 86400  # 24 hours
```

### 负载均衡

**配置 Ingress:**
```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: grid-autopilot-ingress
  annotations:
    nginx.ingress.kubernetes.io/load-balance: "least_conn"
    nginx.ingress.kubernetes.io/upstream-hash-by: "$request_uri"
spec:
  rules:
  - host: api.grid-autopilot.example.com
    http:
      paths:
      - path: /v1/llm
        pathType: Prefix
        backend:
          service:
            name: isdp-llm-engine
            port:
              number: 8000
```

---

## 安全加固

### 网络隔离

**配置 NetworkPolicy:**
```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: isdp-llm-engine-policy
  namespace: grid-autopilot
spec:
  podSelector:
    matchLabels:
      app: isdp-llm-engine
  policyTypes:
  - Ingress
  - Egress
  ingress:
  - from:
    - podSelector:
        matchLabels:
          service-group: isdp
    ports:
    - protocol: TCP
      port: 8000
  egress:
  - to:
    - podSelector:
        matchLabels:
          app: redis
    ports:
    - protocol: TCP
      port: 6379
```

### RBAC 配置

**创建服务账户:**
```yaml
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
  resources: ["configmaps", "secrets"]
  verbs: ["get", "list"]
- apiGroups: [""]
  resources: ["pods"]
  verbs: ["get", "list", "watch"]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: grid-autopilot-rolebinding
  namespace: grid-autopilot
roleRef:
  apiGroup: rbac.authorization.k8s.io
  kind: Role
  name: grid-autopilot-role
subjects:
- kind: ServiceAccount
  name: grid-autopilot-sa
  namespace: grid-autopilot
```

### Secrets 加密

**启用 etcd 加密:**
```yaml
# encryption-config.yaml
apiVersion: apiserver.config.k8s.io/v1
kind: EncryptionConfiguration
resources:
  - resources:
    - secrets
    providers:
    - aescbc:
        keys:
        - name: key1
          secret: <base64-encoded-secret>
    - identity: {}
```

### 容器安全

**Pod Security Standards:**
```yaml
apiVersion: v1
kind: Namespace
metadata:
  name: grid-autopilot
  labels:
    pod-security.kubernetes.io/enforce: restricted
    pod-security.kubernetes.io/audit: restricted
    pod-security.kubernetes.io/warn: restricted
```

**镜像扫描:**
```bash
# 使用 Trivy 扫描镜像
trivy image grid-autopilot/isdp-llm-engine:latest

# 集成到 CI/CD
trivy image --exit-code 1 --severity HIGH,CRITICAL grid-autopilot/isdp-llm-engine:latest
```

### 审计日志

**启用 Kubernetes 审计:**
```yaml
# audit-policy.yaml
apiVersion: audit.k8s.io/v1
kind: Policy
rules:
- level: Metadata
  namespaces: ["grid-autopilot"]
  verbs: ["create", "update", "delete"]
- level: Request
  resources:
  - group: ""
    resources: ["secrets", "configmaps"]
```

---

## 应急预案

### 服务全部宕机

**应急步骤:**

1. **评估影响范围**
   ```bash
   kubectl get pods -n grid-autopilot --field-selector=status.phase!=Running
   ```

2. **检查底层资源**
   ```bash
   kubectl top nodes
   kubectl describe nodes
   ```

3. **快速恢复**
   ```bash
   # 重启所有 Deployment
   kubectl rollout restart deployment -n grid-autopilot --all
   ```

4. **通知利益相关方**
   - 发送故障通知
   - 更新状态页面

5. **根因分析 (事后)**
   - 收集日志和指标
   - 编写事故报告

### 数据库故障

**PostgreSQL 主库宕机:**

1. **检查健康状态**
   ```bash
   kubectl exec -n grid-autopilot postgresql-0 -- pg_isready
   ```

2. **故障切换到备库 (如果配置了主从)**
   ```bash
   # 提升备库为主库
   kubectl exec -n grid-autopilot postgresql-1 -- \
     pg_ctl promote -D /var/lib/postgresql/data
   ```

3. **修复原主库后重新加入**

### 存储满载

**应急清理:**

```bash
# 查看存储使用
kubectl exec -n grid-autopilot <pod-name> -- df -h

# 清理旧日志
kubectl exec -n grid-autopilot <pod-name> -- \
  find /var/log -name "*.log" -mtime +7 -delete

# 清理临时文件
kubectl exec -n grid-autopilot <pod-name> -- \
  rm -rf /tmp/*

# 扩展 PVC (如果支持动态扩容)
kubectl patch pvc data-pvc -n grid-autopilot \
  -p '{"spec":{"resources":{"requests":{"storage":"200Gi"}}}}'
```

### DDoS 攻击

**应急措施:**

1. **启用速率限制**
   ```yaml
   # Ingress rate limiting
   nginx.ingress.kubernetes.io/limit-rps: "100"
   nginx.ingress.kubernetes.io/limit-connections: "10"
   ```

2. **封禁恶意 IP**
   ```bash
   # 添加 IP 黑名单
   kubectl annotate ingress grid-autopilot-ingress \
     nginx.ingress.kubernetes.io/whitelist-source-range="0.0.0.0/0,!<malicious-ip>"
   ```

3. **启用 CDN 防护**

4. **扩容以应对负载**
   ```bash
   kubectl scale deployment --all --replicas=10 -n grid-autopilot
   ```

---

## 附录

### 常用命令速查

```bash
# 快速查看所有服务状态
kubectl get all -n grid-autopilot

# 查看资源使用
kubectl top pods -n grid-autopilot --sort-by=memory

# 查看最近事件
kubectl get events -n grid-autopilot --sort-by='.lastTimestamp' | tail -20

# 批量重启所有服务
kubectl rollout restart deployment -n grid-autopilot --all

# 导出所有资源配置
kubectl get all -n grid-autopilot -o yaml > grid-autopilot-backup.yaml
```

### 性能指标基线

| 指标 | 正常范围 | 告警阈值 |
|------|---------|---------|
| CPU 使用率 | < 60% | > 80% |
| 内存使用率 | < 70% | > 85% |
| P95 延迟 | < 500ms | > 1s |
| 错误率 | < 1% | > 5% |
| 可用性 | > 99.9% | < 99% |

### 联系方式

**运维团队:**
- 值班电话: xxx-xxxx-xxxx
- 邮箱: ops@example.com
- 钉钉/企业微信群: Grid AutoPilot 运维群

**升级流程:**
1. L1: 值班工程师 (15分钟响应)
2. L2: 高级工程师 (30分钟响应)
3. L3: 系统架构师 (1小时响应)

---

**版本历史**

| 版本 | 日期 | 变更说明 |
|------|------|---------|
| v1.0.0 | 2026-01-16 | 初始版本 |

---

**文档维护**: Grid AutoPilot 运维团队
**最后更新**: 2026-01-16
