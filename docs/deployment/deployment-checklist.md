# User Management Service - Deployment Checklist

Complete checklist for production deployment, canary releases, and rollback procedures.

## Table of Contents

- [Pre-Deployment Checklist](#pre-deployment-checklist)
- [Deployment Steps](#deployment-steps)
- [Canary Deployment Checklist](#canary-deployment-checklist)
- [Post-Deployment Verification](#post-deployment-verification)
- [Rollback Procedures](#rollback-procedures)
- [Emergency Contacts](#emergency-contacts)

---

## Pre-Deployment Checklist

### Code Quality

- [ ] All tests passing (unit, integration, e2e)
- [ ] Code review completed and approved
- [ ] No critical security vulnerabilities (run `npm audit` and `safety check`)
- [ ] Linting and formatting checks passed
- [ ] Performance benchmarks within acceptable range

### Documentation

- [ ] CHANGELOG.md updated with new version
- [ ] API documentation updated (if API changes)
- [ ] README.md updated (if necessary)
- [ ] Migration guide created (for breaking changes)
- [ ] Deployment runbook reviewed

### Infrastructure

- [ ] Kubernetes cluster accessible and healthy
- [ ] Database backups verified and recent
- [ ] Monitoring dashboards configured
- [ ] Alert rules configured in Prometheus
- [ ] Log aggregation working (Loki/ELK)

### Configuration

- [ ] Environment variables reviewed
- [ ] Secrets updated in Kubernetes (if needed)
- [ ] ConfigMaps updated
- [ ] Database migrations tested in staging
- [ ] Feature flags configured (if applicable)

### Security

- [ ] JWT_SECRET_KEY rotated (if needed)
- [ ] Database credentials secured
- [ ] Redis password updated
- [ ] TLS certificates valid (check expiration)
- [ ] CORS origins configured correctly
- [ ] Rate limiting configured

### Dependencies

- [ ] All npm packages updated and audited
- [ ] Python dependencies pinned to specific versions
- [ ] Docker base images up to date
- [ ] Database version compatible
- [ ] Redis version compatible

### Team Coordination

- [ ] Deployment window scheduled
- [ ] Team notified (email, Slack, etc.)
- [ ] On-call engineer available
- [ ] Communication channels open
- [ ] Rollback plan reviewed with team

---

## Deployment Steps

### 1. Pre-Deployment Backup

```bash
# Create timestamp for this deployment
export DEPLOY_VERSION=$(date +%Y%m%d-%H%M%S)
export BACKUP_DIR="backups/${DEPLOY_VERSION}"

# Create backup directory
mkdir -p $BACKUP_DIR

# Backup database
kubectl exec -n grid-autopilot $(kubectl get pod -n grid-autopilot -l app=postgres -o jsonpath='{.items[0].metadata.name}') -- \
  pg_dump -U grid_user grid_autopilot | gzip > $BACKUP_DIR/database.sql.gz

# Backup current deployment config
kubectl get deployment user-management -n grid-autopilot -o yaml > $BACKUP_DIR/deployment.yaml

# Record current image version
kubectl get deployment user-management -n grid-autopilot -o jsonpath='{.spec.template.spec.containers[0].image}' > $BACKUP_DIR/image-version.txt

echo "Backup completed: $BACKUP_DIR"
```

**Checklist:**
- [ ] Database backup created and verified
- [ ] Deployment config backed up
- [ ] Current image version recorded
- [ ] Backup size reasonable (not corrupted)

### 2. Build and Push Images

```bash
# Set version
export VERSION="v1.2.0"
export REGISTRY="registry.example.com"

# Build backend
cd services/user_management
docker build -t $REGISTRY/user-management:$VERSION .
docker push $REGISTRY/user-management:$VERSION

# Build frontend
cd ../../frontend
docker build -f Dockerfile.production -t $REGISTRY/frontend:$VERSION .
docker push $REGISTRY/frontend:$VERSION

# Tag as latest (optional)
docker tag $REGISTRY/user-management:$VERSION $REGISTRY/user-management:latest
docker tag $REGISTRY/frontend:$VERSION $REGISTRY/frontend:latest
docker push $REGISTRY/user-management:latest
docker push $REGISTRY/frontend:latest
```

**Checklist:**
- [ ] Backend image built successfully
- [ ] Frontend image built successfully
- [ ] Images pushed to registry
- [ ] Image tags follow semantic versioning
- [ ] Images scanned for vulnerabilities

### 3. Update Kubernetes Configurations

```bash
# Update image in deployment
cd infrastructure/k8s/user-management

# Edit deployment.yaml to update image version
sed -i "s|image: .*user-management:.*|image: $REGISTRY/user-management:$VERSION|g" deployment.yaml
sed -i "s|image: .*frontend:.*|image: $REGISTRY/frontend:$VERSION|g" frontend-deployment.yaml

# Review changes
git diff deployment.yaml frontend-deployment.yaml
```

**Checklist:**
- [ ] Image versions updated in manifests
- [ ] ConfigMap changes reviewed
- [ ] Secret updates prepared (if needed)
- [ ] Resource limits appropriate
- [ ] Environment variables correct

### 4. Run Database Migrations (if needed)

```bash
# Run migrations in a job (safer than init container for large migrations)
kubectl apply -f - <<EOF
apiVersion: batch/v1
kind: Job
metadata:
  name: user-management-migration-${DEPLOY_VERSION}
  namespace: grid-autopilot
spec:
  template:
    spec:
      restartPolicy: Never
      containers:
      - name: migration
        image: $REGISTRY/user-management:$VERSION
        command: ["alembic", "upgrade", "head"]
        envFrom:
        - configMapRef:
            name: user-management-config
        - secretRef:
            name: user-management-secret
  backoffLimit: 3
EOF

# Wait for migration to complete
kubectl wait --for=condition=complete --timeout=300s job/user-management-migration-${DEPLOY_VERSION} -n grid-autopilot

# Check migration logs
kubectl logs job/user-management-migration-${DEPLOY_VERSION} -n grid-autopilot
```

**Checklist:**
- [ ] Migration job created
- [ ] Migration completed successfully
- [ ] Migration logs reviewed
- [ ] Database schema verified
- [ ] Rollback migration tested in staging

### 5. Deploy to Kubernetes

**Option A: Direct Deployment (Full Rollout)**

```bash
# Apply configurations
kubectl apply -f infrastructure/k8s/user-management/deployment.yaml
kubectl apply -f infrastructure/k8s/user-management/frontend-deployment.yaml

# Watch rollout
kubectl rollout status deployment/user-management -n grid-autopilot
kubectl rollout status deployment/frontend -n grid-autopilot
```

**Option B: Canary Deployment (Recommended for Production)**

See [Canary Deployment Checklist](#canary-deployment-checklist) below.

**Checklist:**
- [ ] Deployment applied successfully
- [ ] Rollout completed without errors
- [ ] New pods started successfully
- [ ] Old pods terminated gracefully

---

## Canary Deployment Checklist

### Prerequisites

- [ ] Canary deployment script reviewed: `scripts/canary-deploy.sh`
- [ ] Monitoring dashboards open
- [ ] Alert channels monitored
- [ ] Team ready to respond

### Execution

```bash
# Start canary deployment
./scripts/canary-deploy.sh $REGISTRY/user-management:$VERSION 10

# The script will guide you through:
# 1. Create canary deployment
# 2. Health checks
# 3. 10% traffic - monitor for 10 minutes
# 4. 25% traffic - monitor for 10 minutes
# 5. 50% traffic - monitor for 15 minutes
# 6. 75% traffic - monitor for 15 minutes
# 7. 100% traffic - monitor for 30 minutes
# 8. Promote canary to stable
```

### Traffic Shift Checkpoints

**At Each Traffic Percentage (10%, 25%, 50%, 75%, 100%):**

#### Health Checks
- [ ] All canary pods healthy and ready
- [ ] No pod restarts or crashes
- [ ] Memory usage normal (<80%)
- [ ] CPU usage normal (<70%)

#### Application Metrics
- [ ] Error rate < 1% (target: < 0.1%)
- [ ] P95 latency < 1s
- [ ] P99 latency < 2s
- [ ] Login success rate > 99%
- [ ] Token refresh working

#### Infrastructure Metrics
- [ ] Database connection pool < 80%
- [ ] Redis cache hit rate > 70%
- [ ] Network latency normal
- [ ] Disk I/O normal

#### Business Metrics
- [ ] User authentication working
- [ ] User management operations working
- [ ] Role assignments working
- [ ] Audit logs being created

#### Logs Review
- [ ] No ERROR level logs (except expected)
- [ ] No WARNING spikes
- [ ] No database errors
- [ ] No Redis connection errors

### Decision Points

At each traffic percentage, decide:

1. **Continue** - All metrics green, proceed to next percentage
2. **Pause** - Investigate warnings, may continue after resolution
3. **Rollback** - Critical issues detected, immediate rollback

**Rollback Triggers:**
- Error rate > 5%
- P95 latency > 2s
- Database connection failures
- Pod crash loop
- Memory leak detected
- Security incident

### Promotion

After 100% traffic and 30-minute soak period:

- [ ] All metrics stable
- [ ] No errors in logs
- [ ] User reports normal
- [ ] Team consensus to promote
- [ ] Promote canary to stable
- [ ] Clean up canary deployment
- [ ] Update monitoring labels

---

## Post-Deployment Verification

### Immediate Verification (0-5 minutes)

```bash
# Check deployment status
kubectl get deployment user-management -n grid-autopilot
kubectl get pods -n grid-autopilot -l app=user-management

# Check pod health
kubectl exec -it $(kubectl get pod -n grid-autopilot -l app=user-management -o jsonpath='{.items[0].metadata.name}') -n grid-autopilot -- \
  curl http://localhost:8000/health

# Check logs
kubectl logs -n grid-autopilot -l app=user-management --tail=100 -f
```

**Checklist:**
- [ ] All pods running and ready
- [ ] Health endpoints responding
- [ ] No errors in recent logs
- [ ] Service endpoints accessible

### Functional Verification (5-15 minutes)

```bash
# Test authentication
curl -X POST "https://api.gridautopilot.example.com/api/v1/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"username": "test", "password": "test"}'

# Test user list (with auth token)
curl -X GET "https://api.gridautopilot.example.com/api/v1/users" \
  -H "Authorization: Bearer $TOKEN"

# Test frontend
curl -I https://gridautopilot.example.com
```

**Checklist:**
- [ ] Login working
- [ ] Token generation working
- [ ] User operations working
- [ ] Frontend loading
- [ ] API documentation accessible

### Performance Verification (15-30 minutes)

Monitor these metrics:

**Application Metrics:**
- [ ] Request rate normal
- [ ] Error rate < 0.1%
- [ ] P50 latency < 200ms
- [ ] P95 latency < 500ms
- [ ] P99 latency < 1s

**Database Metrics:**
- [ ] Query performance normal
- [ ] Connection pool utilization < 70%
- [ ] No slow queries
- [ ] No deadlocks

**Redis Metrics:**
- [ ] Cache hit rate > 80%
- [ ] Memory usage normal
- [ ] No evictions

### Extended Monitoring (30-60 minutes)

- [ ] Monitor Prometheus alerts (should be green)
- [ ] Check Grafana dashboards
- [ ] Review application logs
- [ ] Monitor user feedback channels
- [ ] Check error tracking (Sentry/Rollbar)

### Sign-off

- [ ] Technical lead approval
- [ ] Operations team confirmation
- [ ] Product owner notified
- [ ] Deployment documented in changelog
- [ ] Post-deployment report created (if needed)

---

## Rollback Procedures

### Quick Rollback Decision Matrix

| Severity | Error Rate | Latency | Action | Timeline |
|----------|-----------|---------|--------|----------|
| P0 | > 10% | > 5s | Immediate rollback | < 2 min |
| P1 | 5-10% | 2-5s | Rollback | < 5 min |
| P2 | 1-5% | 1-2s | Investigate, likely rollback | < 15 min |
| P3 | < 1% | < 1s | Monitor, fix forward | N/A |

### Automated Rollback

```bash
# Use the automated rollback script
./scripts/rollback-user-mgmt-k8s.sh

# Or rollback to specific revision
./scripts/rollback-user-mgmt-k8s.sh 5
```

### Manual Rollback Steps

**1. Immediate Deployment Rollback**

```bash
# Rollback deployment to previous version
kubectl rollout undo deployment/user-management -n grid-autopilot

# Watch rollback progress
kubectl rollout status deployment/user-management -n grid-autopilot

# Verify rollback
kubectl get pods -n grid-autopilot -l app=user-management
```

**Checklist:**
- [ ] Rollback initiated
- [ ] Old pods starting
- [ ] New pods terminating
- [ ] Service stable

**2. Database Rollback (if needed)**

```bash
# Only if schema changes are incompatible

# Get postgres pod
PG_POD=$(kubectl get pods -n grid-autopilot -l app=postgres -o jsonpath='{.items[0].metadata.name}')

# Restore from backup
gunzip -c $BACKUP_DIR/database.sql.gz | \
  kubectl exec -i $PG_POD -n grid-autopilot -- \
  psql -U grid_user -d grid_autopilot

# Or rollback Alembic migration
kubectl exec -it deployment/user-management -n grid-autopilot -- \
  alembic downgrade -1
```

**Checklist:**
- [ ] Database backup restored OR
- [ ] Migration rolled back
- [ ] Schema compatible with rolled-back code
- [ ] Data integrity verified

**3. Canary Cleanup**

```bash
# If canary deployment exists
kubectl delete deployment user-management-canary -n grid-autopilot
```

**Checklist:**
- [ ] Canary deployment deleted
- [ ] Only stable pods running
- [ ] Traffic routing normal

**4. Verification After Rollback**

```bash
# Run deployment verification
./scripts/verify-deployment.sh

# Check specific functionality
curl https://api.gridautopilot.example.com/health
curl https://gridautopilot.example.com/health
```

**Checklist:**
- [ ] Health checks passing
- [ ] Login working
- [ ] User operations working
- [ ] Error rate normalized
- [ ] Latency normalized

### Post-Rollback Actions

- [ ] Incident report created
- [ ] Root cause analysis scheduled
- [ ] Fix identified and prioritized
- [ ] Team debriefed
- [ ] Documentation updated
- [ ] Users notified (if impacted)

---

## Monitoring and Alerts

### Key Dashboards

1. **Application Dashboard**
   - URL: https://grafana.example.com/d/user-management
   - Metrics: Request rate, error rate, latency

2. **Infrastructure Dashboard**
   - URL: https://grafana.example.com/d/infrastructure
   - Metrics: CPU, memory, disk, network

3. **Database Dashboard**
   - URL: https://grafana.example.com/d/postgres
   - Metrics: Queries, connections, locks

### Alert Channels

- Prometheus Alerts: https://prometheus.example.com/alerts
- PagerDuty: On-call engineer paged for P0/P1
- Slack: #alerts channel for all alerts
- Email: ops-team@example.com

---

## Emergency Contacts

| Role | Name | Contact | Availability |
|------|------|---------|-------------|
| Technical Lead | [Name] | [Phone/Slack] | 24/7 |
| DevOps Lead | [Name] | [Phone/Slack] | 24/7 |
| Database Admin | [Name] | [Phone/Slack] | Business hours |
| Security Team | [Name] | [Phone/Slack] | 24/7 |
| On-call Engineer | [PagerDuty] | [Link] | 24/7 |

---

## Deployment History Template

Keep a log of all deployments:

```markdown
### Deployment YYYY-MM-DD HH:MM

- **Version**: v1.2.0
- **Type**: Canary / Full Rollout
- **Duration**: 45 minutes
- **Status**: Success / Rolled Back
- **Issues**: None / [Description]
- **Rollback**: No / Yes (reason)
- **Notes**: [Any special notes]
```

---

## Additional Resources

- Deployment Guide: `docs/deploy-user-management.md`
- Canary Script: `scripts/canary-deploy.sh`
- Rollback Script: `scripts/rollback-user-mgmt-k8s.sh`
- Kubernetes Configs: `infrastructure/k8s/user-management/`
- Monitoring Alerts: `infrastructure/monitoring/user-management-alerts.yaml`

---

**Checklist Version**: 1.0.0
**Last Updated**: 2026-01-23
**Maintained By**: DevOps Team
