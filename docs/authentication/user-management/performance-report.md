# User Management Service - Performance Validation Report

## Overview

This document outlines the performance monitoring and validation infrastructure implemented for the user-management service as part of Tasks 2.8.2.5 - 2.8.7.7.

**Document Version**: 1.0.0
**Last Updated**: 2026-01-23
**Status**: Implementation Complete

---

## Performance SLA Targets

| API Endpoint | Target (P95) | Measurement Method |
|-------------|--------------|-------------------|
| Login API (`/api/v1/auth/login`) | < 500ms | HTTP response time |
| User List API (`/api/v1/users`) | < 200ms | HTTP response time |
| Role/Permission API (`/api/v1/roles/*`) | < 100ms | HTTP response time |
| User Detail API (`/api/v1/users/me`) | < 100ms | HTTP response time |
| Organization API (`/api/v1/organizations`) | < 150ms | HTTP response time |
| Audit Log API (`/api/v1/audit`) | < 200ms | HTTP response time |

---

## Implemented Monitoring Scripts

### 1. Performance Validation (`scripts/performance_validation.py`)

**Tasks Covered**: 2.8.2.5, 2.8.7.6

Validates that API endpoints meet the defined SLA targets.

```bash
# Run validation against a running service
python scripts/performance_validation.py --url http://localhost:8001

# Custom thresholds
python scripts/performance_validation.py --login-threshold 400 --list-threshold 150

# Generate JSON report
python scripts/performance_validation.py --output performance_report.json

# Dry run (show targets)
python scripts/performance_validation.py --dry-run
```

**Features**:
- Automated testing of all key endpoints
- Warmup phase to avoid cold-start bias
- Statistical metrics (P50, P95, P99, avg, std_dev)
- Pass/fail determination based on P95 latency
- Detailed failure analysis
- JSON export for CI/CD integration

---

### 2. Index Monitoring (`scripts/index_monitoring.py`)

**Tasks Covered**: 2.8.2.5, 2.8.2.6

Monitors database index usage and performance.

```bash
# Full index analysis
python scripts/index_monitoring.py

# Check unused indexes
python scripts/index_monitoring.py --check-unused

# Filter to specific table
python scripts/index_monitoring.py --table users

# Continuous monitoring
python scripts/index_monitoring.py --monitor --interval 60

# Generate JSON report
python scripts/index_monitoring.py --output index_report.json
```

**Features**:
- Index usage statistics (scans, tuples read/fetched)
- Unused index detection
- Table size analysis
- Query plan analysis for key queries
- Sequential scan detection
- Automatic recommendations

**Monitored Tables**:
- `users`
- `roles`
- `permissions`
- `user_roles`
- `role_permissions`
- `organizations`
- `audit_logs`

---

### 3. Connection Pool Monitor (`scripts/connection_pool_monitor.py`)

**Tasks Covered**: 2.8.3.4, 2.8.3.5

Monitors and validates database connection pool configuration.

```bash
# Validate configuration
python scripts/connection_pool_monitor.py --validate

# Real-time monitoring
python scripts/connection_pool_monitor.py --monitor --interval 5

# Stress test
python scripts/connection_pool_monitor.py --stress-test --connections 50

# Generate report
python scripts/connection_pool_monitor.py --output pool_report.json
```

**Features**:
- Pool size and utilization tracking
- Connection checkout time measurement
- Overflow connection monitoring
- Configuration validation against best practices
- Benchmark testing
- Stress testing capability

**Recommended Configuration** (from `services/user-management/config.py`):
```python
DB_POOL_SIZE: int = 20
DB_MAX_OVERFLOW: int = 10
DB_POOL_RECYCLE: int = 3600  # 1 hour
pool_pre_ping: bool = True
```

---

### 4. Slow Query Profiler (`scripts/slow_query_profiler.py`)

**Tasks Covered**: 2.8.7.7

Identifies and analyzes slow database queries.

```bash
# Full profiling report
python scripts/slow_query_profiler.py

# Custom threshold (50ms)
python scripts/slow_query_profiler.py --threshold 50

# Analyze specific query
python scripts/slow_query_profiler.py --analyze "SELECT * FROM users WHERE ..."

# Continuous profiling
python scripts/slow_query_profiler.py --continuous --interval 60

# Generate JSON report
python scripts/slow_query_profiler.py --output slow_queries.json
```

**Features**:
- Integration with `pg_stat_statements` extension
- Query execution plan analysis (EXPLAIN ANALYZE)
- Cache hit ratio tracking
- Automatic optimization recommendations
- Table maintenance status (VACUUM/ANALYZE needed)
- Continuous monitoring mode

**Prerequisites**:
```sql
-- Enable pg_stat_statements extension
CREATE EXTENSION IF NOT EXISTS pg_stat_statements;
```

---

## Cache Metrics Module

**Task Covered**: 2.8.4.5

Location: `shared/monitoring/cache_metrics.py`

### Usage

```python
from shared.monitoring import (
    track_cache_hit,
    track_cache_miss,
    track_cache_set,
    get_cache_hit_rate,
    get_cache_report,
    cache_metrics,
)

# Track cache operations
track_cache_hit("redis", "user")
track_cache_miss("redis", "user")
track_cache_set("redis", "user")

# Get current hit rate
hit_rate = get_cache_hit_rate("redis")
print(f"Redis hit rate: {hit_rate}%")

# Get comprehensive report
report = get_cache_report()

# Use decorator for automatic tracking
@cache_metrics.track_operation("redis", "user", "get")
def get_user_from_cache(user_id):
    return redis.get(f"user:{user_id}")
```

### Prometheus Metrics Exposed

| Metric | Type | Description |
|--------|------|-------------|
| `cache_hits_total` | Counter | Total cache hits by type and prefix |
| `cache_misses_total` | Counter | Total cache misses |
| `cache_hit_rate_percent` | Gauge | Rolling hit rate percentage |
| `cache_operation_duration_seconds` | Histogram | Operation latency |
| `cache_size_bytes` | Gauge | Current cache size |
| `cache_evictions_total` | Counter | Total evictions by reason |

---

## Database Indexes

The following indexes were added for performance optimization (Migration 002):

### Users Table
```sql
idx_users_organization_id          -- Filter by org
idx_users_org_username             -- Login queries
idx_users_org_email                -- Email lookups
idx_users_org_list                 -- List queries (covering index)
```

### Roles Table
```sql
idx_roles_organization_id          -- Filter by org
idx_roles_org_slug                 -- Role lookups (unique)
```

### Permissions Table
```sql
idx_permissions_organization_id    -- Filter by org
```

### Audit Logs Table
```sql
idx_audit_logs_org_created         -- Time-range queries
idx_audit_logs_org_action_user     -- Filtered audit queries
```

### Junction Tables
```sql
idx_user_roles_user_org            -- User role lookups
idx_role_permissions_role          -- Permission lookups
```

---

## Monitoring Integration

### Prometheus Metrics Endpoint

The service exposes metrics at `/metrics`:

```bash
curl http://localhost:8001/metrics
```

### Key Metrics

```
# API Performance
http_request_duration_seconds{method="POST",endpoint="/api/v1/auth/login"}
http_request_duration_seconds{method="GET",endpoint="/api/v1/users"}
http_request_duration_seconds{method="GET",endpoint="/api/v1/roles"}

# Database
db_connection_pool_size
db_connection_pool_checked_out
db_query_duration_seconds{query_type="user_list"}

# Cache
cache_hit_rate_percent{cache_type="redis"}
cache_operation_duration_seconds{cache_type="redis",operation="get"}

# Authentication
auth_login_attempts_total{status="success"}
auth_login_attempts_total{status="failed"}
```

### Grafana Dashboard (Recommended)

Create a dashboard with the following panels:

1. **API Response Times** - `http_request_duration_seconds` histogram
2. **Cache Hit Rate** - `cache_hit_rate_percent` gauge
3. **Connection Pool** - `db_connection_pool_*` metrics
4. **Login Success Rate** - `auth_login_attempts_total` counters
5. **Slow Queries** - `db_query_duration_seconds` histogram

---

## CI/CD Integration

### Performance Gate

Add to your CI pipeline:

```yaml
- name: Performance Validation
  run: |
    python scripts/performance_validation.py \
      --url ${{ env.SERVICE_URL }} \
      --output performance_report.json

- name: Check Performance Results
  run: |
    if [ $? -ne 0 ]; then
      echo "Performance validation failed!"
      exit 1
    fi
```

### Nightly Index Analysis

```yaml
- name: Index Health Check
  run: |
    python scripts/index_monitoring.py \
      --check-unused \
      --output index_report.json
```

---

## Troubleshooting

### High API Latency

1. Run performance validation to identify slow endpoints:
   ```bash
   python scripts/performance_validation.py
   ```

2. Check for slow queries:
   ```bash
   python scripts/slow_query_profiler.py --threshold 50
   ```

3. Verify index usage:
   ```bash
   python scripts/index_monitoring.py
   ```

### Connection Pool Exhaustion

1. Monitor pool utilization:
   ```bash
   python scripts/connection_pool_monitor.py --monitor
   ```

2. Stress test to find limits:
   ```bash
   python scripts/connection_pool_monitor.py --stress-test --connections 100
   ```

3. Adjust pool configuration if needed:
   ```python
   DB_POOL_SIZE = 30  # Increase from 20
   DB_MAX_OVERFLOW = 15  # Increase from 10
   ```

### Low Cache Hit Rate

1. Check cache metrics:
   ```python
   from shared.monitoring import get_cache_report
   report = get_cache_report()
   print(report)
   ```

2. Verify cache TTL settings are appropriate
3. Check for cache invalidation patterns
4. Consider cache warming strategies

---

## Task Completion Summary

| Task | Description | Status | Script/Module |
|------|-------------|--------|---------------|
| 2.8.2.5 | Test index performance improvement | Complete | `scripts/index_monitoring.py` |
| 2.8.2.6 | Monitor index usage statistics | Complete | `scripts/index_monitoring.py` |
| 2.8.3.4 | Validate connection pool configuration | Complete | `scripts/connection_pool_monitor.py` |
| 2.8.3.5 | Monitor connection pool usage rate | Complete | `scripts/connection_pool_monitor.py` |
| 2.8.4.5 | Monitor cache hit rate | Complete | `shared/monitoring/cache_metrics.py` |
| 2.8.7.6 | Validate metrics meet targets | Complete | `scripts/performance_validation.py` |
| 2.8.7.7 | Use profiling tools to identify slow queries | Complete | `scripts/slow_query_profiler.py` |

---

## References

- [PostgreSQL Index Documentation](https://www.postgresql.org/docs/current/indexes.html)
- [SQLAlchemy Connection Pooling](https://docs.sqlalchemy.org/en/20/core/pooling.html)
- [Prometheus Python Client](https://github.com/prometheus/client_python)
- [pg_stat_statements](https://www.postgresql.org/docs/current/pgstatstatements.html)
