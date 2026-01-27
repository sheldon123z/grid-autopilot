# User Management Service - Deployment Guide

## Overview

This guide covers deploying the User Management Service with authentication, RBAC, and multi-tenant support to development, staging, and production environments.

**Service Components:**
- Backend: FastAPI user-management service
- Frontend: React TypeScript dashboard
- Database: PostgreSQL with multi-tenant schema
- Cache: Redis (optional, recommended for production)

---

## Prerequisites

### Required Software
- Python 3.11+
- Node.js 18+ and npm
- PostgreSQL 14+
- Redis 7+ (recommended for production)
- Docker and Docker Compose (recommended)

### Required Environment Variables

**Backend (.env):**
```bash
# Database
DATABASE_URL=postgresql://user:password@localhost:5432/grid_autopilot

# JWT Configuration
SECRET_KEY=your-secret-key-min-32-chars  # CHANGE IN PRODUCTION
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=7

# Redis (Optional)
REDIS_URL=redis://localhost:6379/0
USE_REDIS=true  # Set to false for development without Redis

# CORS
CORS_ORIGINS=["http://localhost:3000"]

# Environment
ENVIRONMENT=development  # or staging, production
```

**Frontend (.env):**
```bash
VITE_API_BASE_URL=http://localhost:8000
VITE_ENABLE_AUTH=true
```

---

## Deployment Options

### Option 1: Docker Compose (Recommended)

**1. Build and Start Services:**
```bash
# From project root
docker-compose up -d user-management postgres redis

# Check service health
docker-compose ps
curl http://localhost:8000/health
```

**2. Run Database Migrations:**
```bash
docker-compose exec user-management alembic upgrade head
```

**3. Create Initial Admin User:**
```bash
docker-compose exec user-management python scripts/create_admin.py \
  --username admin \
  --password YourSecurePassword \
  --email admin@example.com \
  --org-name "Default Organization"
```

**4. Start Frontend:**
```bash
cd frontend
npm install
npm run build
npm run preview  # or serve the dist/ folder
```

### Option 2: Manual Deployment

#### Backend Deployment

**1. Install Dependencies:**
```bash
cd services/user-management
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

**2. Configure Environment:**
```bash
cp .env.example .env
# Edit .env with your configuration
```

**3. Run Database Migrations:**
```bash
alembic upgrade head
```

**4. Create Initial Data:**
```bash
python scripts/create_admin.py \
  --username admin \
  --password YourSecurePassword \
  --email admin@example.com \
  --org-name "Default Organization"
```

**5. Start Service:**
```bash
# Development
uvicorn main:app --host 0.0.0.0 --port 8000 --reload

# Production (with Gunicorn)
gunicorn main:app \
  --workers 4 \
  --worker-class uvicorn.workers.UvicornWorker \
  --bind 0.0.0.0:8000 \
  --access-logfile - \
  --error-logfile -
```

#### Frontend Deployment

**1. Install Dependencies:**
```bash
cd frontend
npm install
```

**2. Configure Environment:**
```bash
cp .env.example .env
# Edit .env with your backend API URL
```

**3. Build for Production:**
```bash
npm run build
```

**4. Serve Static Files:**
```bash
# Option A: Using serve
npm install -g serve
serve -s dist -l 3000

# Option B: Using Nginx
# Copy dist/ contents to /var/www/html or your web root
```

### Option 3: Kubernetes Deployment

**1. Create Namespace:**
```bash
kubectl create namespace user-management
```

**2. Apply Configurations:**
```bash
cd infrastructure/k8s

# Apply in order
kubectl apply -f postgres-pvc.yaml
kubectl apply -f postgres-deployment.yaml
kubectl apply -f redis-deployment.yaml
kubectl apply -f user-management-deployment.yaml
kubectl apply -f frontend-deployment.yaml
kubectl apply -f ingress.yaml
```

**3. Run Migrations:**
```bash
kubectl exec -it deployment/user-management -n user-management -- \
  alembic upgrade head
```

**4. Create Admin User:**
```bash
kubectl exec -it deployment/user-management -n user-management -- \
  python scripts/create_admin.py \
    --username admin \
    --password YourSecurePassword \
    --email admin@example.com \
    --org-name "Default Organization"
```

---

## Database Setup

### PostgreSQL Configuration

**1. Create Database:**
```sql
CREATE DATABASE grid_autopilot;
CREATE USER grid_user WITH ENCRYPTED PASSWORD 'your_password';
GRANT ALL PRIVILEGES ON DATABASE grid_autopilot TO grid_user;
```

**2. Enable Required Extensions:**
```sql
\c grid_autopilot
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";  -- For text search
```

**3. Run Migrations:**
```bash
cd services/user-management
alembic upgrade head
```

**4. Verify Tables:**
```sql
\dt
-- Should show: users, roles, permissions, organizations, audit_logs, etc.
```

### Migration Rollback

**Rollback one migration:**
```bash
alembic downgrade -1
```

**Rollback to specific version:**
```bash
alembic downgrade <revision_id>
```

**Rollback all migrations:**
```bash
alembic downgrade base
```

---

## Redis Configuration (Optional but Recommended)

Redis is used for:
- Token blacklisting (logout)
- Rate limiting
- Session management
- Cache layer

**Start Redis:**
```bash
# Docker
docker run -d --name redis -p 6379:6379 redis:7-alpine

# Local
redis-server
```

**Test Connection:**
```bash
redis-cli ping
# Should return: PONG
```

**Without Redis:**
If Redis is not available, the service will use in-memory storage (not suitable for production with multiple instances).

---

## Production Checklist

### Security Configuration

- [ ] **Change SECRET_KEY** - Generate a secure random key:
  ```bash
  python -c "import secrets; print(secrets.token_urlsafe(32))"
  ```

- [ ] **Use HTTPS** - Configure SSL/TLS certificates
  ```bash
  # Let's Encrypt with Certbot
  certbot --nginx -d your-domain.com
  ```

- [ ] **Enable CORS Properly** - Set specific origins, not "*"
  ```python
  CORS_ORIGINS=["https://your-frontend-domain.com"]
  ```

- [ ] **Database Security**
  - Use strong passwords
  - Restrict database access to application servers only
  - Enable SSL for database connections
  - Regular backups

- [ ] **Rate Limiting**
  - Ensure Redis is running
  - Configure rate limits in config.py
  - Monitor for abuse

### Performance Configuration

- [ ] **Database Optimization**
  - Create indexes on frequently queried columns
  - Configure connection pooling
  - Enable query logging in development

- [ ] **Application Scaling**
  - Run multiple Gunicorn workers (2-4 x CPU cores)
  - Use load balancer (Nginx, HAProxy)
  - Configure health checks

- [ ] **Caching**
  - Enable Redis for token blacklist
  - Configure cache TTLs appropriately
  - Monitor cache hit rates

### Monitoring Setup

- [ ] **Application Logging**
  ```python
  # Configure in main.py
  import logging
  logging.basicConfig(
      level=logging.INFO,
      format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
  )
  ```

- [ ] **Health Checks**
  ```bash
  # Add to monitoring system
  curl http://localhost:8000/health
  ```

- [ ] **Database Monitoring**
  - Monitor connection pool usage
  - Track slow queries
  - Set up alerts for high load

- [ ] **Metrics Collection**
  - Request count and latency
  - Error rates
  - Active users
  - Database query performance

---

## Environment-Specific Configuration

### Development

```bash
ENVIRONMENT=development
DEBUG=true
LOG_LEVEL=DEBUG
CORS_ORIGINS=["http://localhost:3000", "http://localhost:5173"]
ACCESS_TOKEN_EXPIRE_MINUTES=60
USE_REDIS=false  # Optional
```

### Staging

```bash
ENVIRONMENT=staging
DEBUG=false
LOG_LEVEL=INFO
CORS_ORIGINS=["https://staging.your-domain.com"]
ACCESS_TOKEN_EXPIRE_MINUTES=30
USE_REDIS=true
DATABASE_URL=postgresql://user:pass@staging-db:5432/grid_autopilot
REDIS_URL=redis://staging-redis:6379/0
```

### Production

```bash
ENVIRONMENT=production
DEBUG=false
LOG_LEVEL=WARNING
CORS_ORIGINS=["https://your-domain.com"]
ACCESS_TOKEN_EXPIRE_MINUTES=15
REFRESH_TOKEN_EXPIRE_DAYS=7
USE_REDIS=true
DATABASE_URL=postgresql://user:pass@prod-db:5432/grid_autopilot
REDIS_URL=redis://prod-redis:6379/0
```

---

## Post-Deployment Verification

### 1. Service Health Check

```bash
# Check backend
curl http://localhost:8000/health
# Expected: {"status": "healthy", ...}

# Check API docs
curl http://localhost:8000/docs
# Should return Swagger UI HTML
```

### 2. Test Authentication

```bash
# Login
curl -X POST "http://localhost:8000/api/v1/auth/login" \
  -H "Content-Type: application/json" \
  -d '{
    "username": "admin",
    "password": "YourSecurePassword"
  }'

# Should return: {"access_token": "...", "refresh_token": "...", ...}
```

### 3. Test Authorization

```bash
# Get users (requires authentication)
curl -X GET "http://localhost:8000/api/v1/users" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"

# Should return paginated user list
```

### 4. Verify Database Migrations

```bash
# Check migration status
alembic current

# Should show latest revision
```

### 5. Test Frontend

```bash
# Open browser
open http://localhost:3000

# Login with admin credentials
# Verify:
# - Login page loads
# - Authentication works
# - User management page accessible
# - Role management works
```

---

## Backup and Recovery

### Database Backup

**Create Backup:**
```bash
# Full backup
pg_dump -U grid_user -d grid_autopilot -F c -f backup_$(date +%Y%m%d_%H%M%S).dump

# Schema only
pg_dump -U grid_user -d grid_autopilot -s -f schema_backup.sql

# Data only
pg_dump -U grid_user -d grid_autopilot -a -f data_backup.sql
```

**Restore Backup:**
```bash
# From custom format
pg_restore -U grid_user -d grid_autopilot -c backup.dump

# From SQL file
psql -U grid_user -d grid_autopilot < backup.sql
```

### Automated Backups

**Cron Job Example:**
```bash
# Add to crontab (daily at 2 AM)
0 2 * * * pg_dump -U grid_user grid_autopilot | gzip > /backups/db_$(date +\%Y\%m\%d).sql.gz
```

---

## Troubleshooting

### Service Won't Start

**Check logs:**
```bash
# Docker
docker-compose logs user-management

# Systemd
journalctl -u user-management -f

# Direct
tail -f logs/app.log
```

**Common issues:**
- Database connection failed → Check DATABASE_URL
- Redis connection failed → Check REDIS_URL or set USE_REDIS=false
- Port already in use → Change port or kill conflicting process

### Database Migration Errors

**Check current version:**
```bash
alembic current
```

**Manually fix migration:**
```bash
# Rollback
alembic downgrade -1

# Fix migration file
# Re-run
alembic upgrade head
```

### Authentication Not Working

**Verify SECRET_KEY:**
- Must be the same across all instances
- Minimum 32 characters
- Never commit to version control

**Check token expiration:**
```bash
# Decode JWT token (without verification)
python -c "import jwt; print(jwt.decode('YOUR_TOKEN', options={'verify_signature': False}))"
```

---

## Scaling Considerations

### Horizontal Scaling

**Multiple Backend Instances:**
```yaml
# docker-compose.yml
services:
  user-management-1:
    image: user-management:latest
    ports: ["8001:8000"]

  user-management-2:
    image: user-management:latest
    ports: ["8002:8000"]

  nginx:
    image: nginx:alpine
    ports: ["80:80"]
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf
```

**Load Balancer Configuration:**
```nginx
upstream backend {
    server user-management-1:8000;
    server user-management-2:8000;
}

server {
    listen 80;
    location /api {
        proxy_pass http://backend;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

### Database Scaling

**Read Replicas:**
- Configure PostgreSQL streaming replication
- Route read queries to replicas
- Master for writes only

**Connection Pooling:**
```python
# In database/connection.py
engine = create_engine(
    DATABASE_URL,
    pool_size=20,
    max_overflow=10,
    pool_pre_ping=True
)
```

---

## Monitoring and Alerts

### Prometheus Metrics

**Add to main.py:**
```python
from prometheus_fastapi_instrumentator import Instrumentator

Instrumentator().instrument(app).expose(app)
```

**Access metrics:**
```bash
curl http://localhost:8000/metrics
```

### Grafana Dashboard

Import dashboard for:
- Request rate
- Error rate
- Response time
- Database connections
- Cache hit rate

### Alert Rules

```yaml
# Example Prometheus alert
groups:
  - name: user-management
    rules:
      - alert: HighErrorRate
        expr: rate(http_requests_total{status=~"5.."}[5m]) > 0.1
        for: 5m
        annotations:
          summary: "High error rate detected"
```

---

## Canary Deployment (灰度发布)

Canary deployment allows progressive rollout with traffic shifting to minimize risk.

### Overview

Canary deployment strategy:
1. Deploy new version alongside stable version
2. Gradually shift traffic: 10% → 25% → 50% → 75% → 100%
3. Monitor metrics at each step
4. Rollback immediately if issues detected

### Prerequisites

- Kubernetes cluster with metrics-server
- Prometheus for monitoring
- kubectl access to production namespace

### Automated Canary Deployment

Use the automated script:

```bash
# Execute canary deployment
./scripts/canary-deploy.sh registry.example.com/user-management:v2.0.0 10

# The script will:
# 1. Create canary deployment with new image
# 2. Wait for canary pods to be ready
# 3. Perform health checks
# 4. Progressively shift traffic (10% → 25% → 50% → 75% → 100%)
# 5. Pause at each step for manual verification
# 6. Promote canary to stable if successful
```

### Manual Canary Deployment Steps

**Step 1: Create Canary Deployment**

```bash
# Apply canary deployment
kubectl apply -f infrastructure/k8s/user-management/deployment.yaml

# Edit to set version label to "canary" and update image
kubectl set image deployment/user-management-canary \
  user-management=registry.example.com/user-management:v2.0.0 \
  -n grid-autopilot
```

**Step 2: Monitor Canary Health**

```bash
# Check pod status
kubectl get pods -n grid-autopilot -l version=canary

# Check logs
kubectl logs -n grid-autopilot -l version=canary -f

# Test health endpoint
kubectl exec -it <canary-pod> -n grid-autopilot -- \
  curl http://localhost:8000/health
```

**Step 3: Shift Traffic Gradually**

Traffic is controlled by replica count:

```bash
# 10% traffic to canary (1 canary, 9 stable)
kubectl scale deployment user-management-canary -n grid-autopilot --replicas=1
kubectl scale deployment user-management -n grid-autopilot --replicas=9

# 25% traffic (1 canary, 3 stable)
kubectl scale deployment user-management-canary --replicas=1
kubectl scale deployment user-management --replicas=3

# 50% traffic (3 canary, 3 stable)
kubectl scale deployment user-management-canary --replicas=3
kubectl scale deployment user-management --replicas=3

# Monitor metrics at each step
kubectl top pods -n grid-autopilot -l app=user-management
```

**Step 4: Monitor Metrics**

Check Prometheus metrics:

```bash
# Error rate
curl -s "http://prometheus:9090/api/v1/query?query=rate(http_requests_total{version=\"canary\",status=~\"5..\"}[5m])"

# Latency P95
curl -s "http://prometheus:9090/api/v1/query?query=histogram_quantile(0.95, http_request_duration_seconds{version=\"canary\"})"

# Or use Grafana dashboard
open https://grafana.example.com/d/user-management
```

**Step 5: Promote or Rollback**

If canary is healthy, promote to stable:

```bash
# Update stable deployment with canary image
kubectl set image deployment/user-management \
  user-management=registry.example.com/user-management:v2.0.0 \
  -n grid-autopilot

# Wait for rollout
kubectl rollout status deployment/user-management -n grid-autopilot

# Delete canary deployment
kubectl delete deployment user-management-canary -n grid-autopilot
```

If canary has issues, rollback:

```bash
# Delete canary deployment
kubectl delete deployment user-management-canary -n grid-autopilot

# Ensure stable deployment is healthy
kubectl rollout status deployment/user-management -n grid-autopilot
```

### Canary Deployment Checklist

- [ ] New image tested in staging
- [ ] Database migrations are backward compatible
- [ ] Monitoring dashboards ready
- [ ] Rollback plan prepared
- [ ] Team notified about deployment
- [ ] Create canary deployment
- [ ] Verify canary pods healthy
- [ ] 10% traffic - Monitor for 10 minutes
- [ ] 25% traffic - Monitor for 10 minutes
- [ ] 50% traffic - Monitor for 15 minutes
- [ ] 75% traffic - Monitor for 15 minutes
- [ ] 100% traffic - Monitor for 30 minutes
- [ ] Promote canary to stable
- [ ] Clean up canary deployment
- [ ] Update documentation

---

## Rollback Procedures

### Kubernetes Rollback (Automated)

Use the automated rollback script:

```bash
# Interactive rollback
./scripts/rollback-user-mgmt-k8s.sh

# Non-interactive rollback to specific revision
./scripts/rollback-user-mgmt-k8s.sh 3

# The script provides options:
# 1. Rollback deployment to previous version
# 2. Rollback deployment to specific version
# 3. Rollback deployment + database
# 4. Cancel
```

### Quick Deployment Rollback

Rollback to previous deployment version:

```bash
# Rollback to previous version
kubectl rollout undo deployment/user-management -n grid-autopilot

# Rollback to specific revision
kubectl rollout history deployment/user-management -n grid-autopilot
kubectl rollout undo deployment/user-management -n grid-autopilot --to-revision=3

# Monitor rollback progress
kubectl rollout status deployment/user-management -n grid-autopilot

# Verify rollback
kubectl get pods -n grid-autopilot -l app=user-management
kubectl logs -n grid-autopilot -l app=user-management --tail=50
```

### Database Rollback

If database schema changes need to be reverted:

```bash
# Get PostgreSQL pod
PG_POD=$(kubectl get pods -n grid-autopilot -l app=postgres -o jsonpath='{.items[0].metadata.name}')

# Create backup of current state (IMPORTANT)
kubectl exec $PG_POD -n grid-autopilot -- \
  pg_dump -U grid_user grid_autopilot | gzip > backup-before-rollback-$(date +%Y%m%d-%H%M%S).sql.gz

# Rollback Alembic migration
kubectl exec -it deployment/user-management -n grid-autopilot -- \
  alembic downgrade -1

# Or rollback to specific version
kubectl exec -it deployment/user-management -n grid-autopilot -- \
  alembic downgrade <revision_id>

# Restart pods to pick up schema changes
kubectl rollout restart deployment/user-management -n grid-autopilot
```

### Full System Rollback

For critical issues requiring complete rollback:

```bash
# 1. Stop new traffic (optional - set replicas to 0)
kubectl scale deployment user-management -n grid-autopilot --replicas=0

# 2. Restore database from backup
gunzip -c backups/<backup-version>/database.sql.gz | \
  kubectl exec -i $PG_POD -n grid-autopilot -- \
  psql -U grid_user -d grid_autopilot

# 3. Rollback deployment
kubectl rollout undo deployment/user-management -n grid-autopilot --to-revision=<stable-revision>

# 4. Wait for rollout
kubectl rollout status deployment/user-management -n grid-autopilot

# 5. Restore traffic
kubectl scale deployment user-management -n grid-autopilot --replicas=3

# 6. Verify system health
./scripts/verify-deployment.sh
```

### Rollback Verification

After rollback, verify system health:

```bash
# Check deployment status
kubectl get deployment user-management -n grid-autopilot
kubectl get pods -n grid-autopilot -l app=user-management

# Check application logs
kubectl logs -n grid-autopilot -l app=user-management --tail=100

# Test health endpoint
kubectl exec -it <pod-name> -n grid-autopilot -- \
  curl http://localhost:8000/health

# Test API functionality
curl -X POST "https://api.gridautopilot.example.com/api/v1/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"username": "test", "password": "test"}'

# Check metrics
kubectl top pods -n grid-autopilot -l app=user-management
```

### Rollback Decision Matrix

| Scenario | Action | Priority |
|----------|--------|----------|
| Error rate > 5% | Immediate rollback | P0 |
| P95 latency > 2s | Rollback within 5 min | P1 |
| Failed login spike | Investigate, rollback if attack | P1 |
| Database errors | Immediate rollback | P0 |
| Memory leak detected | Rollback within 15 min | P1 |
| Minor UI bug | Fix forward, no rollback | P3 |

### Rollback Communication Template

```
Subject: [ROLLBACK] User Management Service v2.0.0 → v1.9.0

Status: COMPLETE / IN PROGRESS / FAILED
Time: YYYY-MM-DD HH:MM UTC
Duration: XX minutes

Reason:
- [Describe issue that triggered rollback]

Actions Taken:
- Deployment rolled back to revision X
- Database [rolled back / unchanged]
- Canary deployment [deleted / N/A]

Current Status:
- All pods healthy: X/X
- Health checks: PASSING
- Error rate: X%
- Latency P95: XXXms

Next Steps:
- [Post-mortem scheduled]
- [Fix in progress for next release]
```

---

## Security Best Practices

1. **Never commit secrets** - Use environment variables or secret managers
2. **Use HTTPS** - Always in production
3. **Regular updates** - Keep dependencies updated
4. **Audit logging** - All authentication events are logged
5. **Rate limiting** - Prevent brute force attacks
6. **Input validation** - All inputs validated by Pydantic
7. **SQL injection prevention** - Use SQLAlchemy ORM
8. **XSS prevention** - Frontend sanitizes user input
9. **CSRF protection** - JWT tokens in Authorization header

---

## Support and Maintenance

### Regular Maintenance Tasks

**Weekly:**
- [ ] Review audit logs
- [ ] Check error logs
- [ ] Monitor disk space
- [ ] Verify backups

**Monthly:**
- [ ] Update dependencies
- [ ] Review security advisories
- [ ] Analyze performance metrics
- [ ] Clean up old audit logs

**Quarterly:**
- [ ] Security audit
- [ ] Load testing
- [ ] Disaster recovery drill
- [ ] Documentation review

---

## Additional Resources

- **API Documentation**: `services/user-management/docs/API_DOCUMENTATION.md`
- **Test Coverage**: `services/user-management/docs/TEST_COVERAGE_SUMMARY.md`
- **OpenAPI Schema**: `services/user-management/docs/openapi.json`
- **Swagger UI**: `http://localhost:8000/docs` (when running)
- **Migration Guide**: `docs/MIGRATION_GUIDE.md`

---

**Deployment Version**: 1.0.0
**Last Updated**: 2026-01-23
**Changelog**:
- Added Canary Deployment procedures
- Added comprehensive Rollback procedures
- Added Kubernetes deployment configurations
- Added production-ready monitoring alerts
