# Grid AutoPilot Helm Chart

This Helm chart deploys the complete Grid AutoPilot system including all microservices and required infrastructure components.

## Prerequisites

- Kubernetes 1.23+
- Helm 3.8+
- kubectl configured to communicate with your cluster
- Sufficient cluster resources (see [Resource Requirements](#resource-requirements))

## Quick Start

### Development Environment

```bash
# Add dependency repositories
helm repo add jaegertracing https://jaegertracing.github.io/helm-charts
helm repo add bitnami https://charts.bitnami.com/bitnami
helm repo add neo4j https://helm.neo4j.com/neo4j
helm repo add zilliztech https://zilliztech.github.io/milvus-helm/
helm repo update

# Install with development values
helm install grid-autopilot ./infrastructure/helm/grid-autopilot \
  --values ./infrastructure/helm/grid-autopilot/values-dev.yaml \
  --namespace grid-autopilot-dev \
  --create-namespace

# Check deployment status
kubectl get pods -n grid-autopilot-dev
```

### Production Environment

```bash
# Create secrets first
kubectl create secret generic postgres-secrets \
  --from-literal=POSTGRES_PASSWORD=<your-password> \
  -n grid-autopilot

kubectl create secret generic neo4j-secrets \
  --from-literal=NEO4J_PASSWORD=<your-password> \
  -n grid-autopilot

kubectl create secret generic isdp-llm-engine-secrets \
  --from-literal=OPENAI_API_KEY=<your-key> \
  -n grid-autopilot

# Install with production values
helm install grid-autopilot ./infrastructure/helm/grid-autopilot \
  --values ./infrastructure/helm/grid-autopilot/values-prod.yaml \
  --namespace grid-autopilot \
  --create-namespace
```

## Architecture

### Service Groups

#### ISDP (Intelligent Scheduling Decision Platform)
- **llm-engine** (8000): LLM inference and prompt management
- **retrieval** (8001): Knowledge retrieval with RAG
- **scheduling** (8002): Planning and scheduling
- **risk-check** (8003): Risk verification
- **ticket-gen** (8004): Ticket generation
- **task-graph** (8005): Task graph modeling

#### GMCP (Grid Multi-modal Cognition Platform)
- **data-ingestion** (9000): Multi-source data ingestion
- **time-series** (9001): Time series analysis
- **vision** (9002): Visual recognition (YOLO, OCR)
- **nlp** (9003): Text understanding (NER, intent)
- **topology** (9004): Topology modeling (GAT)
- **consistency** (9005): Graph-reality validation
- **knowledge** (9006): Knowledge graph (Neo4j)
- **digital-twin** (9007/9008): Digital twin with WebSocket

#### FCDS (Fault Collaborative Decision System)
- **alarm-fusion** (7000/7001): Alarm aggregation with CEP
- **diagnosis** (7001): Fault diagnosis
- **decision** (7002): Decision-making (MAPPO)
- **situation** (7003): Situation awareness (ST-GNN)

### Infrastructure Components

- **Jaeger**: Distributed tracing
- **PostgreSQL**: Primary database
- **Redis**: Caching and sessions
- **Kafka**: Event streaming
- **Neo4j**: Knowledge graph database
- **Milvus**: Vector database for embeddings

## Configuration

### Common Parameters

| Parameter | Description | Default |
|-----------|-------------|---------|
| `common.environment` | Environment name | `production` |
| `common.logLevel` | Logging level | `INFO` |
| `common.samplingRate` | Tracing sampling rate | `0.1` |

### Service Parameters

Each service supports:
- `enabled`: Enable/disable service
- `replicaCount`: Number of replicas
- `image.repository`: Container image
- `image.tag`: Image tag
- `service.port`: Service port
- `resources.requests`: Resource requests
- `resources.limits`: Resource limits

### Example: Customize ISDP LLM Engine

```yaml
isdp:
  llmEngine:
    replicaCount: 5
    resources:
      requests:
        cpu: 1000m
        memory: 4Gi
      limits:
        cpu: 4000m
        memory: 16Gi
    autoscaling:
      enabled: true
      minReplicas: 5
      maxReplicas: 20
      targetCPUUtilizationPercentage: 70
```

## Resource Requirements

### Development (1 replica per service)

- **CPU**: ~15 cores
- **Memory**: ~40Gi
- **Storage**: ~200Gi

### Production (3 replicas per service)

- **CPU**: ~80 cores
- **Memory**: ~200Gi
- **Storage**: ~1Ti

## Health Checks

All services expose Kubernetes-compatible health endpoints:

- `/health/live`: Liveness probe
- `/health/ready`: Readiness probe
- `/health`: Detailed health status

## Monitoring

### Jaeger UI

Access tracing UI:

```bash
kubectl port-forward -n grid-autopilot svc/jaeger-query 16686:16686
```

Open http://localhost:16686

### Service Metrics

Services expose Prometheus metrics on `/metrics` endpoint.

## Upgrading

```bash
# Upgrade to new version
helm upgrade grid-autopilot ./infrastructure/helm/grid-autopilot \
  --values ./infrastructure/helm/grid-autopilot/values-prod.yaml \
  --namespace grid-autopilot

# Rollback if needed
helm rollback grid-autopilot -n grid-autopilot
```

## Uninstalling

```bash
helm uninstall grid-autopilot -n grid-autopilot
```

## Troubleshooting

### Check Pod Status

```bash
kubectl get pods -n grid-autopilot
kubectl describe pod <pod-name> -n grid-autopilot
```

### View Logs

```bash
kubectl logs <pod-name> -n grid-autopilot
kubectl logs <pod-name> -n grid-autopilot --previous  # Previous container logs
```

### Check Health Endpoints

```bash
kubectl port-forward -n grid-autopilot svc/isdp-llm-engine 8000:8000
curl http://localhost:8000/health
```

### Common Issues

#### Pods in CrashLoopBackOff

Check logs for error messages:
```bash
kubectl logs <pod-name> -n grid-autopilot
```

Common causes:
- Missing secrets (database passwords, API keys)
- Insufficient resources
- Database not ready

#### Services Not Ready

Check readiness probe:
```bash
kubectl get pods -n grid-autopilot
kubectl describe pod <pod-name> -n grid-autopilot
```

Ensure dependencies are healthy (PostgreSQL, Redis, Kafka, etc.)

## Security

### Secrets Management

Never commit secrets to version control. Use one of:

1. **Kubernetes Secrets** (as shown above)
2. **External Secrets Operator** with cloud providers
3. **Sealed Secrets** for GitOps
4. **Vault** for enterprise secret management

### Network Policies

Apply network policies to restrict inter-service communication:

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: grid-autopilot-policy
spec:
  podSelector:
    matchLabels:
      app.kubernetes.io/part-of: grid-autopilot-system
  policyTypes:
  - Ingress
  - Egress
```

## Support

For issues and questions:
- GitHub Issues: https://github.com/your-org/grid-autopilot/issues
- Documentation: https://docs.grid-autopilot.example.com
