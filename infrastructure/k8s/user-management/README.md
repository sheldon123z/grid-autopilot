# User Management Service - Kubernetes Deployment

Production-ready Kubernetes manifests for the User Management Service with zero-downtime deployments, canary releases, and comprehensive monitoring.

## Directory Structure

```
user-management/
├── README.md                    # This file
├── deployment.yaml              # Backend deployment with HPA, PDB
├── frontend-deployment.yaml     # Frontend deployment with Nginx
└── (future configs)
    ├── network-policy.yaml      # Network security policies
    ├── servicemonitor.yaml      # Prometheus service monitor
    └── ingress.yaml             # Ingress configuration
```

## Quick Start

### Prerequisites

- Kubernetes cluster v1.24+
- kubectl configured with cluster access
- Namespace `grid-autopilot` created
- PostgreSQL and Redis deployed
- Docker images built and pushed to registry

### Deploy

```bash
# Apply all configurations
kubectl apply -f deployment.yaml
kubectl apply -f frontend-deployment.yaml

# Verify deployment
kubectl get pods -n grid-autopilot -l app=user-management
kubectl rollout status deployment/user-management -n grid-autopilot
```

## Configuration Files

### deployment.yaml

**Purpose**: Backend service deployment with production best practices.

**Key Features**:
- Zero-downtime rolling updates (maxSurge=1, maxUnavailable=0)
- Comprehensive health checks (liveness, readiness, startup probes)
- Resource limits and requests for predictable performance
- Horizontal Pod Autoscaler (3-10 replicas based on CPU/memory)
- Pod Disruption Budget (minimum 2 replicas always available)
- Security context (non-root user, read-only filesystem)
- Pod anti-affinity for high availability
- Init containers for dependency readiness checks

**Configuration Components**:
1. **ConfigMap** (`user-management-config`): Non-sensitive configuration
2. **Secret** (`user-management-secret`): Sensitive data (JWT keys, DB passwords)
3. **Deployment** (`user-management`): Main application deployment
4. **Service** (`user-management`): ClusterIP service for internal access
5. **Service** (`user-management-stable`): Stable version routing
6. **Service** (`user-management-canary`): Canary version routing
7. **PodDisruptionBudget**: Ensure availability during disruptions
8. **HorizontalPodAutoscaler**: Auto-scaling based on load

**Resource Allocation**:
- Requests: 500m CPU, 512Mi memory
- Limits: 2000m CPU, 1Gi memory
- Suitable for production workloads with moderate traffic

**Before Deploying**:
1. Update `JWT_SECRET_KEY` in Secret (base64 encoded)
2. Update `DATABASE_URL` with production database credentials
3. Update `REDIS_URL` with production Redis credentials
4. Update `CORS_ORIGINS` with your frontend domain
5. Update image registry URL: `your-registry/user-management:latest`

### frontend-deployment.yaml

**Purpose**: Frontend static site served by Nginx.

**Key Features**:
- Production-optimized Nginx configuration
- Static asset caching (1 year for immutable assets)
- Gzip compression
- Security headers (CSP, X-Frame-Options, etc.)
- Health check endpoint
- SPA routing support
- Non-root user execution
- Read-only root filesystem

**Configuration Components**:
1. **ConfigMap** (`frontend-nginx-config`): Nginx configuration
2. **Deployment** (`frontend`): Frontend deployment
3. **Service** (`frontend`): ClusterIP service
4. **PodDisruptionBudget**: Ensure availability
5. **HorizontalPodAutoscaler**: Auto-scaling (2-6 replicas)

**Resource Allocation**:
- Requests: 100m CPU, 128Mi memory
- Limits: 500m CPU, 256Mi memory
- Lightweight for static content serving

**Before Deploying**:
1. Update image registry URL: `your-registry/frontend:latest`
2. Update backend API URL in Nginx config (if proxying)
3. Update CSP and security headers with your domain

## Deployment Strategies

### 1. Standard Rolling Update

Default strategy for low-risk changes:

```bash
# Update image
kubectl set image deployment/user-management \
  user-management=your-registry/user-management:v2.0.0 \
  -n grid-autopilot

# Monitor rollout
kubectl rollout status deployment/user-management -n grid-autopilot
```

**Use When**:
- Minor version updates
- Bug fixes
- Non-breaking changes
- Well-tested changes in staging

### 2. Canary Deployment

Progressive rollout with traffic shifting (recommended for production):

```bash
# Use automated script
../../../scripts/canary-deploy.sh your-registry/user-management:v2.0.0 10

# Manual canary deployment
kubectl apply -f deployment-canary.yaml
kubectl scale deployment user-management-canary --replicas=1
# Monitor metrics, gradually increase replicas
```

**Traffic Progression**: 10% → 25% → 50% → 75% → 100%

**Use When**:
- Major version updates
- Breaking changes
- High-risk deployments
- New features
- Performance changes

### 3. Blue-Green Deployment

Full environment switch (requires additional setup):

```bash
# Deploy green environment
kubectl apply -f deployment-green.yaml

# Switch traffic
kubectl patch service user-management -p '{"spec":{"selector":{"version":"green"}}}'

# Verify and clean up blue
kubectl delete deployment user-management-blue
```

**Use When**:
- Critical updates requiring quick rollback
- Major infrastructure changes
- Zero-downtime database migrations

## Scaling

### Manual Scaling

```bash
# Scale to specific replica count
kubectl scale deployment user-management --replicas=5 -n grid-autopilot

# Scale frontend
kubectl scale deployment frontend --replicas=3 -n grid-autopilot
```

### Auto-Scaling (HPA)

Configured in manifests:

**Backend (user-management)**:
- Min replicas: 3
- Max replicas: 10
- Target CPU: 70%
- Target Memory: 80%

**Frontend**:
- Min replicas: 2
- Max replicas: 6
- Target CPU: 75%

**Monitoring HPA**:
```bash
kubectl get hpa -n grid-autopilot
kubectl describe hpa user-management-hpa -n grid-autopilot
```

## Monitoring

### Health Checks

```bash
# Check pod health
kubectl get pods -n grid-autopilot -l app=user-management

# Test health endpoint
kubectl exec -it <pod-name> -n grid-autopilot -- \
  curl http://localhost:8000/health
```

### Logs

```bash
# Recent logs
kubectl logs -n grid-autopilot -l app=user-management --tail=100

# Follow logs
kubectl logs -n grid-autopilot -l app=user-management -f

# Logs from specific container
kubectl logs <pod-name> -c user-management -n grid-autopilot
```

### Metrics

```bash
# Pod resource usage
kubectl top pods -n grid-autopilot -l app=user-management

# Node resource usage
kubectl top nodes

# HPA status
kubectl get hpa -n grid-autopilot
```

### Prometheus Metrics

Prometheus scrapes metrics from:
- Application: `http://<pod-ip>:9090/metrics`
- Service endpoint: `http://user-management:9090/metrics`

Configured via pod annotations:
```yaml
prometheus.io/scrape: "true"
prometheus.io/port: "9090"
prometheus.io/path: "/metrics"
```

## Troubleshooting

### Pods Not Starting

```bash
# Check pod status
kubectl describe pod <pod-name> -n grid-autopilot

# Common issues:
# - ImagePullBackOff: Image not found or registry auth failed
# - CrashLoopBackOff: Application crashing on startup
# - Pending: Insufficient resources or PVC issues
```

### Probes Failing

```bash
# Check probe configuration
kubectl describe pod <pod-name> -n grid-autopilot | grep -A 5 Liveness
kubectl describe pod <pod-name> -n grid-autopilot | grep -A 5 Readiness

# Test probes manually
kubectl exec <pod-name> -n grid-autopilot -- curl http://localhost:8000/health
```

### Database Connection Issues

```bash
# Check database service
kubectl get svc postgres -n grid-autopilot

# Test connection from pod
kubectl exec <pod-name> -n grid-autopilot -- nc -zv postgres 5432

# Check secrets
kubectl get secret user-management-secret -n grid-autopilot -o yaml
```

### High Resource Usage

```bash
# Check current usage
kubectl top pod <pod-name> -n grid-autopilot

# Review resource limits
kubectl describe pod <pod-name> -n grid-autopilot | grep -A 10 Limits

# Check for memory leaks in logs
kubectl logs <pod-name> -n grid-autopilot | grep -i "memory\|oom"
```

## Rollback

### Quick Rollback

```bash
# Rollback to previous version
kubectl rollout undo deployment/user-management -n grid-autopilot

# Rollback to specific revision
kubectl rollout history deployment/user-management -n grid-autopilot
kubectl rollout undo deployment/user-management -n grid-autopilot --to-revision=3
```

### Automated Rollback

```bash
# Use rollback script
../../../scripts/rollback-user-mgmt-k8s.sh
```

See [Deployment Checklist](../../../docs/deployment-checklist.md) for detailed rollback procedures.

## Security Best Practices

### Secrets Management

- **Never** commit secrets to Git
- Use Kubernetes Secrets or external secret managers (Vault, AWS Secrets Manager)
- Rotate secrets regularly
- Use RBAC to limit secret access

```bash
# Create secret from file
kubectl create secret generic user-management-secret \
  --from-literal=JWT_SECRET_KEY=your-secret-key \
  --from-literal=DATABASE_URL=postgresql://... \
  -n grid-autopilot

# Update secret
kubectl delete secret user-management-secret -n grid-autopilot
kubectl create secret generic user-management-secret \
  --from-literal=JWT_SECRET_KEY=new-secret-key \
  -n grid-autopilot
```

### Network Security

Deploy NetworkPolicy to restrict traffic:

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: user-management-netpol
  namespace: grid-autopilot
spec:
  podSelector:
    matchLabels:
      app: user-management
  policyTypes:
  - Ingress
  - Egress
  ingress:
  - from:
    - podSelector:
        matchLabels:
          app: ingress-nginx
    ports:
    - protocol: TCP
      port: 8000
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
          app: redis
    ports:
    - protocol: TCP
      port: 6379
```

### Image Security

- Use official base images
- Scan images for vulnerabilities
- Use specific image tags (not `latest`)
- Sign images with Cosign or Notary

```bash
# Scan image
trivy image your-registry/user-management:v1.0.0

# Sign image
cosign sign --key cosign.key your-registry/user-management:v1.0.0
```

## Maintenance

### Update ConfigMap

```bash
# Edit ConfigMap
kubectl edit configmap user-management-config -n grid-autopilot

# Restart pods to pick up changes
kubectl rollout restart deployment/user-management -n grid-autopilot
```

### Update Secrets

```bash
# Update secret
kubectl create secret generic user-management-secret \
  --from-literal=JWT_SECRET_KEY=new-key \
  --dry-run=client -o yaml | kubectl apply -f -

# Restart pods
kubectl rollout restart deployment/user-management -n grid-autopilot
```

### Clean Up

```bash
# Remove canary deployment
kubectl delete deployment user-management-canary -n grid-autopilot

# Remove old replica sets (keep last 5)
kubectl delete rs -n grid-autopilot \
  $(kubectl get rs -n grid-autopilot --sort-by=.metadata.creationTimestamp -o name | head -n -5)
```

## Production Checklist

Before deploying to production:

- [ ] Secrets updated with strong passwords
- [ ] Resource limits appropriate for load
- [ ] Monitoring and alerting configured
- [ ] Backup procedures in place
- [ ] Rollback plan tested
- [ ] Team trained on deployment procedures
- [ ] Documentation reviewed
- [ ] Staging deployment successful

## Additional Resources

- [Deployment Guide](../../../docs/deploy-user-management.md)
- [Deployment Checklist](../../../docs/deployment-checklist.md)
- [Canary Deployment Script](../../../scripts/canary-deploy.sh)
- [Rollback Script](../../../scripts/rollback-user-mgmt-k8s.sh)
- [Monitoring Alerts](../../monitoring/user-management-alerts.yaml)

## Support

For issues or questions:
- Check logs: `kubectl logs -n grid-autopilot -l app=user-management`
- Check events: `kubectl get events -n grid-autopilot --sort-by='.lastTimestamp'`
- Contact: DevOps team

---

**Last Updated**: 2026-01-23
**Version**: 1.0.0
