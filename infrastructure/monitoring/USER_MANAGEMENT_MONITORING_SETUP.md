# User Management Monitoring & Alerting Setup

## Overview

This document describes the comprehensive monitoring and alerting setup for the user-management service, including CI coverage checks, Prometheus alerts, and Grafana dashboards.

## Components

### 1. CI Coverage Check

**File:** `.github/workflows/ci.yml`

**Job:** `user-management-coverage`

The CI workflow now includes automated coverage checking for the user-management service:

- **Coverage Threshold:** 80% (fails if below)
- **Services:** PostgreSQL 15, Redis 7
- **Test Execution:** `pytest --cov=. --cov-report=xml --cov-report=term --cov-fail-under=80`
- **Coverage Upload:** Codecov integration with flags
- **Artifacts:** Coverage reports retained for 30 days

**Key Features:**
- Automatic database setup (PostgreSQL + Redis)
- Environment-specific configuration
- Codecov integration for historical tracking
- Coverage report artifacts for debugging
- Fails CI if coverage drops below 80%

### 2. Prometheus Alert Rules

**File:** `infrastructure/monitoring/user-management-alerts.yaml`

**Alert Groups:** 7 groups with 33 total rules

#### Security Alerts (Newly Added)

| Alert Name | Severity | Threshold | Description |
|------------|----------|-----------|-------------|
| `JWTSecretKeyInsecure` | Critical | - | JWT secret key doesn't meet security requirements (min 32 chars) |
| `HighAuthenticationFailureRate` | Warning | >30% | Authentication failure rate exceeds 30% for 10 minutes |
| `AccountLockoutSpike` | Warning | >10 in 5m | More than 10 accounts locked out in 5 minutes |
| `RateLimitExceeded` | Info | >100/s | Rate limit violations exceed 100/second |

#### API Performance Alerts

- **UserManagementHighErrorRate** (Critical): Error rate > 1% for 5m
- **UserManagementSlowAPI** (Critical): P95 latency > 1s for 10m
- **UserManagementP99LatencyHigh** (Critical): P99 latency > 2s for 5m

#### Database Alerts

- **UserManagementDBPoolExhausted** (Critical): Pool utilization > 95%
- **UserManagementSlowDBQueries** (Critical): P95 query time > 500ms
- **UserManagementDBConnectionErrors** (Critical): Connection errors > 0.5/s

#### Redis Cache Alerts

- **UserManagementRedisConnectionErrors** (Critical): Connection errors > 0.5/s
- **UserManagementLowCacheHitRate** (Warning): Cache hit rate < 70%

#### Resource & Availability Alerts

- **UserManagementHighCPU** (Critical): CPU usage > 90% for 10m
- **UserManagementHighMemory** (Critical): Memory usage > 90% for 10m
- **UserManagementServiceDown** (Critical): No healthy pods for 2m
- **UserManagementPodRestartLoop** (Critical): Pod restart rate > 0.1/15m

### 3. Grafana Dashboard

**File:** `infrastructure/monitoring/grafana/user-management-dashboard.json`

**Dashboard:** User Management Service - Monitoring Dashboard

**Panels:** 17 panels across multiple categories

#### Panel Categories

**API Performance (4 panels):**
1. API Request Rate - by endpoint
2. API Error Rate - 4xx and 5xx errors with alerts
3. API Latency (P95 & P99) - with threshold markers
4. Authentication Failures & Lockouts - security events

**Database Performance (3 panels):**
5. Database Connection Pool Status - size, checked out, overflow
6. Connection Pool Utilization - gauge with color thresholds
7. Database Query Performance (P95) - by query type

**Cache Performance (3 panels):**
8. Redis Cache Hit Rate - gauge with color thresholds
9. Redis Memory Usage - used vs max memory
10. Cache Operations Rate - hits vs misses

**Security Metrics (4 panels):**
11. Authentication Success Rate - stat with color thresholds
12. Total Failed Logins (1h) - stat counter
13. Account Lockouts (1h) - stat counter
14. Rate Limit Violations (1h) - stat counter

**Multi-Tenancy (1 panel):**
15. Active Users by Organization - table view

**Infrastructure (2 panels):**
16. Pod Resource Utilization - CPU - by pod with thresholds
17. Pod Resource Utilization - Memory - by pod with thresholds

#### Dashboard Features

- **Refresh Rate:** 30 seconds
- **Time Range:** Last 1 hour (configurable)
- **Annotations:** Integrated alert overlay
- **Thresholds:** Color-coded performance indicators
- **Alerts:** Embedded Grafana alerts for critical metrics
- **Multi-tenant Support:** Organization-level metrics

## Metrics Reference

### Custom Metrics (Expected from Application)

The monitoring setup expects the following custom metrics to be exposed by the user-management service:

#### Authentication Metrics
```prometheus
auth_login_attempts_total{status="success|failed"}
auth_account_lockouts_total
user_management_rate_limit_exceeded_total
user_management_jwt_secret_secure (gauge: 0 or 1)
```

#### Database Metrics
```prometheus
db_connection_pool_size
db_connection_pool_checked_out
db_connection_pool_overflow
db_connection_errors_total
db_query_duration_seconds_bucket{query_type}
db_transactions_total{status="commit|rollback"}
```

#### Cache Metrics
```prometheus
redis_cache_hits_total
redis_cache_misses_total
redis_connection_errors_total
```

#### HTTP Metrics (Standard)
```prometheus
http_requests_total{endpoint, status}
http_request_duration_seconds_bucket{endpoint}
```

#### Business Metrics
```prometheus
user_created_total
```

## Deployment

### Prerequisites

1. **Prometheus:** Deployed and scraping user-management service
2. **Grafana:** Deployed with Prometheus datasource configured
3. **AlertManager:** Configured for alert routing
4. **Codecov:** Token configured in GitHub secrets

### Installation Steps

#### 1. Deploy Prometheus Alert Rules

```bash
# Validate rules
promtool check rules infrastructure/monitoring/user-management-alerts.yaml

# Apply to Prometheus (K8s ConfigMap)
kubectl create configmap user-management-alerts \
  --from-file=infrastructure/monitoring/user-management-alerts.yaml \
  -n monitoring

# Reload Prometheus configuration
kubectl rollout restart deployment prometheus -n monitoring
```

#### 2. Import Grafana Dashboard

**Option A: Via UI**
1. Open Grafana UI
2. Navigate to Dashboards → Import
3. Upload `infrastructure/monitoring/grafana/user-management-dashboard.json`
4. Select Prometheus datasource
5. Click Import

**Option B: Via ConfigMap (GitOps)**
```bash
kubectl create configmap grafana-dashboard-user-management \
  --from-file=infrastructure/monitoring/grafana/user-management-dashboard.json \
  -n monitoring \
  --dry-run=client -o yaml | kubectl apply -f -
```

#### 3. Configure Codecov Token

Add `CODECOV_TOKEN` to GitHub repository secrets:

```bash
# In GitHub UI:
Settings → Secrets and variables → Actions → New repository secret
Name: CODECOV_TOKEN
Value: <your-codecov-token>
```

## Validation

### CI Workflow Validation

```bash
# Validate YAML syntax
python3 -c "import yaml; yaml.safe_load(open('.github/workflows/ci.yml'))"

# Local test run (requires PostgreSQL & Redis)
cd services/user_management
pytest --cov=. --cov-report=term --cov-fail-under=80
```

### Alert Rules Validation

```bash
# Validate with promtool (if available)
promtool check rules infrastructure/monitoring/user-management-alerts.yaml

# Validate YAML syntax
python3 -c "import yaml; yaml.safe_load(open('infrastructure/monitoring/user-management-alerts.yaml'))"
```

### Grafana Dashboard Validation

```bash
# Validate JSON syntax
python3 -c "import json; json.load(open('infrastructure/monitoring/grafana/user-management-dashboard.json'))"

# Count panels
python3 -c "import json; d=json.load(open('infrastructure/monitoring/grafana/user-management-dashboard.json')); print(f'Panels: {len(d[\"dashboard\"][\"panels\"])}')"
```

## Acceptance Criteria - Status

- [x] **CI Coverage Check:** Added to `.github/workflows/ci.yml` with 80% threshold
- [x] **Security Alerts:** 4 new security alerts added to `user-management-alerts.yaml`
  - JWT secret key insecure
  - High authentication failure rate
  - Account lockout spike
  - Rate limit exceeded
- [x] **Grafana Dashboard:** Created with 17 panels covering:
  - API performance (request rate, errors, latency)
  - Security events (auth failures, lockouts, rate limits)
  - Database performance (connection pool, query times)
  - Cache performance (Redis hit rate, memory usage)
- [x] **Validation:** All configuration files validated successfully
  - CI YAML syntax valid
  - Prometheus rules structure valid (33 rules across 7 groups)
  - Grafana dashboard JSON valid (17 panels)

## Monitoring Best Practices

### Alert Severity Guidelines

- **Critical:** Requires immediate action, affects SLA, pages on-call
- **Warning:** Needs attention within hours, may escalate
- **Info:** Informational, useful for trends and debugging

### Alert Naming Convention

Format: `{Service}{Component}{Condition}`
- Examples: `UserManagementHighErrorRate`, `UserManagementSlowAPI`

### Dashboard Design Principles

1. **Most Important First:** Critical metrics at the top
2. **Layered Detail:** Overview → Details → Diagnostics
3. **Color Coding:** Green (good), Yellow (warning), Red (critical)
4. **Actionable:** Each panel should inform a decision

### SLA Metrics

The following alerts are tagged with `sla: "yes"`:
- API error rate < 1% (99% success)
- API P95 latency < 1s
- Login P95 latency < 1s

## Troubleshooting

### Coverage CI Job Failing

**Issue:** Coverage below 80%
```bash
# Generate detailed coverage report
cd services/user_management
pytest --cov=. --cov-report=html --cov-report=term-missing

# View missing lines
open htmlcov/index.html
```

**Issue:** Database connection errors
```bash
# Check PostgreSQL health
docker ps | grep postgres
docker logs <postgres-container>

# Verify connection string
echo $DATABASE_URL
```

### Alerts Not Firing

**Issue:** Metrics not available
```bash
# Check Prometheus targets
curl http://prometheus:9090/api/v1/targets

# Verify service is being scraped
curl http://prometheus:9090/api/v1/query?query=up{job="user-management"}
```

**Issue:** Alert rule syntax error
```bash
# Check Prometheus logs
kubectl logs -n monitoring prometheus-0 | grep -i error

# Validate rules locally
promtool check rules infrastructure/monitoring/user-management-alerts.yaml
```

### Dashboard Not Showing Data

**Issue:** No data in panels
```bash
# Test queries in Prometheus
# Example: API request rate
sum(rate(http_requests_total{job="user-management"}[5m])) by (endpoint)

# Check datasource configuration in Grafana
curl -u admin:password http://grafana:3000/api/datasources
```

## Maintenance

### Regular Tasks

- **Weekly:** Review alert noise and adjust thresholds
- **Monthly:** Update dashboard based on new insights
- **Quarterly:** Review SLA metrics and adjust targets

### Updating Alerts

1. Edit `infrastructure/monitoring/user-management-alerts.yaml`
2. Validate with `promtool check rules`
3. Create PR and get review
4. Apply to Prometheus ConfigMap
5. Reload Prometheus

### Updating Dashboard

1. Edit in Grafana UI or JSON file
2. Export from Grafana (preserve formatting)
3. Save to `infrastructure/monitoring/grafana/user-management-dashboard.json`
4. Commit to repository
5. Update ConfigMap or re-import

## Related Documentation

- [User Management Service README](/services/user_management/README.md)
- [Prometheus Configuration](/infrastructure/monitoring/prometheus-config.yml)
- [Global Alerts Configuration](/infrastructure/monitoring/alerts.yml)
- [Service Deployment Guide](/infrastructure/k8s/README.md)

## Support

For issues or questions:
1. Check Grafana dashboards for current system state
2. Review Prometheus alerts for active issues
3. Check CI workflow logs for build failures
4. Contact DevOps team for infrastructure issues
