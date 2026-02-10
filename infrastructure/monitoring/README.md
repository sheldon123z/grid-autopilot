# Monitoring Infrastructure

This directory contains monitoring and alerting configurations for the Grid AutoPilot platform services.

## Directory Structure

```
monitoring/
├── README.md                              # This file
├── USER_MANAGEMENT_MONITORING_SETUP.md    # Detailed user-management monitoring guide
├── validate_monitoring.sh                 # Validation script for monitoring configs
├── prometheus-config.yml                  # Main Prometheus configuration
├── alerts.yml                             # Global alert rules
├── user-management-alerts.yaml            # User-management service alerts (33 rules)
├── grafana-dashboard.json                 # Legacy/global Grafana dashboard
└── grafana/                               # Service-specific Grafana dashboards
    └── user-management-dashboard.json     # User-management monitoring dashboard
```

## Quick Start

### 1. Validate Configurations

```bash
# Run automated validation
./infrastructure/monitoring/validate_monitoring.sh

# Manual validation
python3 -c "import yaml; yaml.safe_load(open('infrastructure/monitoring/user-management-alerts.yaml'))"
python3 -c "import json; json.load(open('infrastructure/monitoring/grafana/user-management-dashboard.json'))"
```

### 2. Deploy Alert Rules

```bash
# Apply to Kubernetes
kubectl create configmap user-management-alerts \
  --from-file=infrastructure/monitoring/user-management-alerts.yaml \
  -n monitoring

# Reload Prometheus
kubectl rollout restart deployment prometheus -n monitoring
```

### 3. Import Dashboards

**Via Grafana UI:**
1. Navigate to Dashboards → Import
2. Upload `grafana/user-management-dashboard.json`
3. Select Prometheus datasource
4. Click Import

**Via ConfigMap (GitOps):**
```bash
kubectl create configmap grafana-dashboard-user-management \
  --from-file=grafana/user-management-dashboard.json \
  -n monitoring
```

## Service Monitoring Configurations

### User Management Service

**Alert Rules:** `user-management-alerts.yaml`
- 7 alert groups with 33 total rules
- Severity levels: Critical, Warning, Info
- Categories: API Performance, Security, Database, Cache, Resources, Availability, Business

**Dashboard:** `grafana/user-management-dashboard.json`
- 17 panels covering all critical metrics
- Security event monitoring
- Multi-tenant support
- Resource utilization tracking

**CI Coverage:** `.github/workflows/ci.yml`
- Job: `user-management-coverage`
- Coverage threshold: 80%
- Automated Codecov upload

**Documentation:** `USER_MANAGEMENT_MONITORING_SETUP.md`

## Alert Severity Levels

| Severity | Description | Response Time | Example |
|----------|-------------|---------------|---------|
| **Critical** | Service degradation or outage | Immediate (page on-call) | API down, high error rate |
| **Warning** | Potential issue, may escalate | Within hours | Elevated latency, low cache hit rate |
| **Info** | Informational, useful for trends | As needed | No user activity, rate limit notices |

## Monitoring Best Practices

### Alert Design
- **Actionable:** Every alert should have a clear action
- **Meaningful:** Reduce noise, alert on symptoms not causes
- **Contextual:** Include runbook links and dashboard URLs

### Dashboard Design
- **User-focused:** Most important metrics first
- **Layered:** Overview → Details → Diagnostics
- **Visual:** Use color coding and thresholds effectively

### Metrics Naming
Format: `{service}_{component}_{metric}_{unit}`
- Example: `user_management_auth_login_attempts_total`
- Use Prometheus naming conventions
- Include labels for dimensionality

## Common Tasks

### Add New Alert Rule

1. Edit `user-management-alerts.yaml`
2. Add rule to appropriate group
3. Validate: `./validate_monitoring.sh`
4. Create PR and get review
5. Deploy to cluster

### Update Dashboard

1. Edit in Grafana UI or JSON file
2. Export from Grafana (JSON format)
3. Save to `grafana/user-management-dashboard.json`
4. Validate: `./validate_monitoring.sh`
5. Commit to repository

### Add New Service Monitoring

1. Create `{service}-alerts.yaml`
2. Create `grafana/{service}-dashboard.json`
3. Update this README
4. Create service-specific setup guide
5. Update `validate_monitoring.sh`

## Troubleshooting

### Alerts Not Firing

**Check Prometheus targets:**
```bash
curl http://prometheus:9090/api/v1/targets | jq '.data.activeTargets[] | select(.labels.job=="user-management")'
```

**Verify metrics are exposed:**
```bash
curl http://user-management:8000/metrics | grep -E "auth_login|http_requests"
```

**Check alert rule status:**
```bash
curl http://prometheus:9090/api/v1/rules | jq '.data.groups[] | select(.name | contains("user_management"))'
```

### Dashboard Showing No Data

**Test Prometheus query:**
```bash
# In Prometheus UI, run:
sum(rate(http_requests_total{job="user-management"}[5m])) by (endpoint)
```

**Check datasource:**
- Grafana → Configuration → Data Sources → Prometheus
- Test connection
- Verify URL and authentication

**Check time range:**
- Ensure dashboard time range includes data
- Check if metrics exist for selected time period

### CI Coverage Failing

**View detailed report:**
```bash
cd services/user_management
pytest --cov=. --cov-report=html --cov-report=term-missing
open htmlcov/index.html
```

**Check missing coverage:**
```bash
# Shows which lines are not covered
pytest --cov=. --cov-report=term-missing
```

## Metrics Reference

### Required Metrics by Service

Each service should expose these standard metrics:

**HTTP Metrics:**
- `http_requests_total{method, endpoint, status}`
- `http_request_duration_seconds_bucket{method, endpoint}`

**Application Metrics:**
- `{service}_errors_total{type, severity}`
- `{service}_operations_total{operation, status}`

**Infrastructure Metrics:**
- Database connection pool
- Cache hit/miss rates
- Resource utilization (via Kubernetes)

See service-specific documentation for detailed metric definitions.

## Integration with CI/CD

### GitHub Actions Integration

Coverage checks are integrated into CI workflows:
- **Trigger:** On push to main/develop, pull requests
- **Threshold:** Service-specific (e.g., 80% for user-management)
- **Upload:** Codecov for historical tracking
- **Artifacts:** Coverage reports retained for 30 days

### Deployment Pipeline

1. **Build:** Run tests with coverage
2. **Validate:** Check monitoring configurations
3. **Deploy:** Update ConfigMaps for alerts/dashboards
4. **Verify:** Check metrics are being scraped
5. **Monitor:** Watch dashboards for anomalies

## Related Documentation

- [User Management Monitoring Setup](./USER_MANAGEMENT_MONITORING_SETUP.md)
- [Prometheus Documentation](https://prometheus.io/docs/)
- [Grafana Dashboard Best Practices](https://grafana.com/docs/grafana/latest/best-practices/)
- [AlertManager Configuration](https://prometheus.io/docs/alerting/latest/configuration/)

## Maintenance Schedule

- **Daily:** Check critical alerts
- **Weekly:** Review alert noise and adjust thresholds
- **Monthly:** Update dashboards based on insights
- **Quarterly:** Review SLA metrics and update targets

## Support

For monitoring infrastructure issues:
1. Check service-specific documentation
2. Review Prometheus and Grafana logs
3. Verify metric exposition and scraping
4. Contact DevOps team for infrastructure support

---

**Last Updated:** 2026-01-23
**Maintainer:** Grid AutoPilot DevOps Team
