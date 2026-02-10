# User Management Service - Troubleshooting Guide

## Overview

This guide helps developers and operators diagnose and resolve issues with the User Management Service. It includes common error codes, debugging techniques, log analysis, and frequently asked questions.

## Quick Diagnostic Checklist

Before diving into specific issues, verify the basics:

```
[ ] Service is running: curl http://localhost:8000/docs
[ ] Database is reachable: check DATABASE_URL and connectivity
[ ] Redis is accessible: if rate limiting enabled, verify Redis connection
[ ] Logs are being generated: check log files and console output
[ ] Network connectivity: check firewalls and network policies
[ ] Port bindings: ensure port 8000 is not in use: lsof -i :8000
[ ] Environment variables: verify all required variables are set
[ ] Database migrations: ensure schema is up to date
```

## Common Error Codes

### HTTP 401 - Unauthorized

| Error Code | HTTP | Description | Solution |
|------------|------|-------------|----------|
| `INVALID_CREDENTIALS` | 401 | Username or password is incorrect | Verify credentials, check username exists, verify password |
| `INVALID_TOKEN` | 401 | Access token is invalid or malformed | Refresh token or re-login, check token expiration |
| `AUTHENTICATION_FAILED` | 401 | General authentication failure | Check Authorization header format (Bearer <token>) |
| `ACCOUNT_INACTIVE` | 401 | User account is inactive/disabled | Contact administrator to activate account |

**Example Response**:
```json
{
  "error_code": "INVALID_CREDENTIALS",
  "message": "Invalid username or password",
  "details": {
    "attempts_remaining": 4
  },
  "correlation_id": "550e8400-e29b-41d4-a716-446655440000",
  "timestamp": "2026-01-23T12:00:00.000000"
}
```

**Debugging Steps**:
1. Verify user exists: `GET /api/v1/users?username=<username>`
2. Check user is not locked: Look for `locked_until` field
3. Verify password format (min 8 chars)
4. Check token expiration: Decode JWT at jwt.io

### HTTP 403 - Forbidden

| Error Code | HTTP | Description | Solution |
|------------|------|-------------|----------|
| `ACCOUNT_LOCKED` | 403 | Account locked due to failed attempts | Wait for lockout period or admin unlock |
| `PERMISSION_DENIED` | 403 | User lacks required permission | Grant permission via role assignment |
| `ACCOUNT_INACTIVE` | 403 | Account is deactivated | Reactivate account via PATCH endpoint |

**Example Response**:
```json
{
  "error_code": "ACCOUNT_LOCKED",
  "message": "Account temporarily locked after multiple failed login attempts",
  "details": {
    "locked_until": "2026-01-23T12:30:00Z",
    "remaining_minutes": 25
  },
  "correlation_id": "550e8400-e29b-41d4-a716-446655440000",
  "timestamp": "2026-01-23T12:05:00.000000"
}
```

**Debugging Steps**:
1. Check user's role: `GET /api/v1/users/<user_id>/roles`
2. Verify role has required permission: `GET /api/v1/roles/<role_id>/permissions`
3. Check account status: `locked_until` timestamp
4. Check organization assignment: User must belong to organization

### HTTP 404 - Not Found

| Error Code | HTTP | Description | Solution |
|------------|------|-------------|----------|
| `USER_NOT_FOUND` | 404 | User does not exist | Verify user_id or username exists |
| `ORGANIZATION_NOT_FOUND` | 404 | Organization does not exist | Create organization first |
| `ROLE_NOT_FOUND` | 404 | Role does not exist | Create role or verify role_id |
| `PERMISSION_NOT_FOUND` | 404 | Permission does not exist | Verify permission_id |

**Debugging Steps**:
```bash
# List all users to verify existence
curl -H "Authorization: Bearer <token>" \
  http://localhost:8000/api/v1/users

# Get specific user
curl -H "Authorization: Bearer <token>" \
  http://localhost:8000/api/v1/users/<user_id>

# Check audit logs
curl -H "Authorization: Bearer <token>" \
  http://localhost:8000/api/v1/audit/logs
```

### HTTP 409 - Conflict

| Error Code | HTTP | Description | Solution |
|------------|------|-------------|----------|
| `DUPLICATE_RESOURCE` | 409 | Resource already exists | Use unique identifier, update existing resource |

**Debugging Steps**:
1. Check username uniqueness: `GET /api/v1/users?username=<username>`
2. Check email uniqueness: `GET /api/v1/users?email=<email>`
3. Check organization uniqueness: `GET /api/v1/organizations?name=<name>`

### HTTP 422 - Unprocessable Entity

| Error Code | HTTP | Description | Solution |
|------------|------|-------------|----------|
| `VALIDATION_ERROR` | 422 | Request validation failed | Check request format, required fields, field types |
| `PASSWORD_VALIDATION_FAILED` | 400 | Password doesn't meet requirements | Check password length (min 8), complexity |

**Example Response**:
```json
{
  "error_code": "VALIDATION_ERROR",
  "message": "Validation failed",
  "details": {
    "field": "username",
    "constraint": "min_length",
    "required": 3,
    "provided": 2
  },
  "correlation_id": "550e8400-e29b-41d4-a716-446655440000",
  "timestamp": "2026-01-23T12:00:00.000000"
}
```

**Debugging Steps**:
1. Check field types in request body
2. Verify required fields are present
3. Validate field lengths and formats
4. Use Swagger UI to inspect schema: `http://localhost:8000/docs`

### HTTP 429 - Too Many Requests

| Error Code | HTTP | Description | Solution |
|------------|------|-------------|----------|
| `RATE_LIMIT_EXCEEDED` | 429 | Request limit exceeded | Wait for rate limit window to reset |

**Example Response**:
```json
{
  "error_code": "RATE_LIMIT_EXCEEDED",
  "message": "Too many login attempts. Please try again later.",
  "details": {
    "retry_after_seconds": 45,
    "limit": 5,
    "window_seconds": 60
  },
  "correlation_id": "550e8400-e29b-41d4-a716-446655440000",
  "timestamp": "2026-01-23T12:00:00.000000"
}
```

**Debugging Steps**:
1. Check rate limit configuration: `RATE_LIMIT_LOGIN_MAX`, `RATE_LIMIT_LOGIN_WINDOW`
2. Add IP to trusted list: `RATE_LIMIT_TRUSTED_IPS`
3. Distribute requests over time
4. Check if IP-based or account-based rate limiting

### HTTP 500 - Internal Server Error

| Error Code | HTTP | Description | Solution |
|------------|------|-------------|----------|
| `INTERNAL_ERROR` | 500 | Unexpected server error | Check logs, contact support with correlation ID |

**Debugging Steps**:
1. Get correlation ID from error response
2. Search logs: `grep "550e8400-e29b-41d4-a716-446655440000" logs/*`
3. Check database connectivity
4. Verify all required dependencies are running
5. Check available disk space and memory

### HTTP 503 - Service Unavailable

| Description | Solution |
|-------------|----------|
| Database connection failed | Check DATABASE_URL, verify PostgreSQL is running |
| Redis connection failed | Check Redis is running, verify REDIS_URL |
| Service degraded | Check resource usage (CPU, memory, disk) |

## Debugging Techniques

### Enable Debug Logging

Set environment variable to enable detailed logging:

```bash
# Development - Verbose logging
DEBUG=true
```

With `DEBUG=true`, the service logs:
- All SQL queries (if DB_ECHO=true)
- Authentication attempts
- Permission checks
- Rate limit hits
- Request/response details

### Using Correlation IDs

Every request has a unique correlation ID for tracking:

**Providing custom correlation ID**:
```bash
curl -H "X-Correlation-ID: my-debug-123" \
  -H "Authorization: Bearer <token>" \
  http://localhost:8000/api/v1/users
```

**Tracking requests through system**:
1. Client sends `X-Correlation-ID` in request header
2. Service includes it in response header
3. Service logs include correlation ID in all log messages
4. Search logs using correlation ID:
   ```bash
   grep "my-debug-123" logs/*.log
   ```

### Enable SQL Query Logging

Monitor database queries during debugging:

```bash
# config.py or environment variable
DB_ECHO=true
```

**Example output**:
```
SELECT users.id, users.username, users.email
FROM users
WHERE users.username = ?
2026-01-23 12:00:00,123 - sqlalchemy.engine - INFO - (...) [username='john']
```

### Test Authentication Flow

Verify authentication is working:

```bash
# 1. Login
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "username": "admin",
    "password": "password123"
  }' | jq .

# Output:
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "expires_in": 1800
}

# 2. Use token to access protected endpoint
TOKEN="eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:8000/api/v1/users | jq .

# 3. Verify token expiration
curl -X POST http://localhost:8000/api/v1/auth/refresh \
  -H "Authorization: Bearer $TOKEN" | jq .
```

### Test Rate Limiting

Verify rate limit configuration:

```bash
#!/bin/bash
# Simulate multiple login attempts

for i in {1..7}; do
  echo "Attempt $i:"
  curl -X POST http://localhost:8000/api/v1/auth/login \
    -H "Content-Type: application/json" \
    -d '{"username": "test", "password": "wrong"}' \
    -w "Status: %{http_code}\n" | jq .
  sleep 1
done

# Expect 5 failed attempts, then 429 status on 6th-7th
```

### Check Database Connectivity

Verify database connection:

```bash
# Test PostgreSQL connection
psql postgresql://postgres:password@localhost:5432/grid_autopilot -c "SELECT 1"

# Test from Python
python -c "
from sqlalchemy import create_engine
engine = create_engine('postgresql://postgres:password@localhost:5432/grid_autopilot')
with engine.connect() as conn:
    print('Database connection successful')
"
```

### Monitor Service Health

Check service status:

```bash
# Health check endpoint
curl http://localhost:8000/health

# Database health
curl http://localhost:8000/api/v1/health/db

# Check service version
curl http://localhost:8000/api/v1/version

# Get OpenAPI schema
curl http://localhost:8000/openapi.json | jq .
```

## Log Analysis

### Log Format

Default log format:
```
%(asctime)s - %(name)s - %(levelname)s - %(message)s
2026-01-23 12:00:00,123 - user_management.auth - INFO - User logged in
```

### Analyzing Common Log Patterns

**Authentication Logs**:
```
# Successful login
- INFO - User logged in: user_id=123, org_id=456

# Failed login
- WARNING - Failed login attempt: username=john, reason=invalid_credentials, attempts=1

# Account locked
- WARNING - Account locked: user_id=123, unlock_at=2026-01-23T12:30:00

# Token refresh
- INFO - Token refreshed: user_id=123
```

**Database Logs**:
```
# Slow query warning
- WARNING - Slow query: query_time=1523ms, query=SELECT ...

# Connection pool exhausted
- ERROR - Connection pool exhausted: pool_size=20, overflow=10

# Transaction deadlock
- ERROR - Deadlock detected: query=UPDATE users SET ...
```

**Rate Limit Logs**:
```
# Rate limit hit
- WARNING - Rate limit exceeded: ip=192.168.1.1, endpoint=/auth/login, attempts=5, window=60s

# Trusted IP bypass
- INFO - Request from trusted IP: ip=10.0.0.1, bypassed=true
```

### Search Logs by Correlation ID

```bash
# Find all logs for specific request
correlation_id="550e8400-e29b-41d4-a716-446655440000"
grep "$correlation_id" logs/*.log

# Follow logs in real-time with correlation ID
tail -f logs/app.log | grep "$correlation_id"

# Count errors for correlation ID
grep "$correlation_id" logs/*.log | grep ERROR | wc -l
```

### Search Logs by User

```bash
# Find all actions by specific user
grep "user_id=123" logs/*.log

# Find failed login attempts by user
grep "user_id=123" logs/*.log | grep "Failed login"

# Find permission denials for user
grep "user_id=123" logs/*.log | grep "PERMISSION_DENIED"
```

## Common Issues and Solutions

### Issue: 401 Unauthorized on Valid Token

**Symptoms**:
- Token works in Swagger UI
- Token fails in custom client
- Intermittent 401 errors

**Causes**:
1. Token expired between requests
2. Token not included in Authorization header
3. CORS causing rejection before auth check
4. Token from different service instance with different secret

**Solutions**:
```bash
# 1. Verify token format
curl -H "Authorization: Bearer $TOKEN" http://localhost:8000/api/v1/users

# 2. Check token expiration
# Decode token at jwt.io, verify "exp" claim

# 3. Verify JWT_SECRET_KEY consistency
# All instances must use same secret

# 4. Refresh token before expiration
curl -X POST http://localhost:8000/api/v1/auth/refresh \
  -H "Authorization: Bearer $REFRESH_TOKEN"
```

### Issue: Database Connection Timeout

**Symptoms**:
- "connect() timeout expired"
- "FATAL: too many connections"
- Connection pool errors

**Causes**:
1. Database is down or unreachable
2. Connection limit exceeded
3. Network connectivity issue
4. Database credentials incorrect

**Solutions**:
```bash
# 1. Check database status
psql postgresql://user:password@host:5432/grid_autopilot -c "SELECT 1"

# 2. Check current connections
psql postgresql://user:password@host/postgres -c \
  "SELECT count(*) FROM pg_stat_activity WHERE datname='grid_autopilot'"

# 3. Check connection pool configuration
grep "DB_POOL_SIZE\|DB_MAX_OVERFLOW" .env

# 4. Increase connection pool
DB_POOL_SIZE=50
DB_MAX_OVERFLOW=20

# 5. Recycle old connections
DB_POOL_RECYCLE=1800
```

### Issue: Service Won't Start - JWT Secret Error

**Symptoms**:
```
SECURITY CRITICAL: JWT_SECRET_KEY is insecure!
RuntimeError: SECURITY CRITICAL: Production requires secure JWT_SECRET_KEY
```

**Causes**:
- Running in production (DEBUG=false) with default JWT secret
- JWT secret is too short (< 32 characters)

**Solutions**:
```bash
# 1. Generate secure secret
python -c "import secrets; print(secrets.token_urlsafe(64))"

# 2. Set in environment
export JWT_SECRET_KEY="generated_secure_key_here"

# 3. Or enable DEBUG mode for development
export DEBUG=true

# 4. Verify secret is set
echo $JWT_SECRET_KEY | wc -c  # Should be 32+
```

### Issue: CORS Errors in Frontend

**Symptoms**:
```
Access to XMLHttpRequest blocked by CORS policy
No 'Access-Control-Allow-Origin' header
```

**Causes**:
1. Frontend origin not in CORS_ORIGINS
2. CORS_ORIGINS has wrong protocol (http vs https)
3. Port mismatch in CORS configuration

**Solutions**:
```bash
# 1. Check current CORS configuration
grep "CORS_ORIGINS" .env

# 2. Add frontend origin
# For development
CORS_ORIGINS=http://localhost:3000,http://localhost:5173

# For production
CORS_ORIGINS=https://app.example.com,https://admin.example.com

# 3. Verify exact URL matches
# Include protocol (http/https) and port
# Don't use wildcard (*) in production

# 4. Test CORS preflight
curl -i -H "Origin: http://localhost:3000" \
  -H "Access-Control-Request-Method: GET" \
  http://localhost:8000/api/v1/users
```

### Issue: Rate Limiting Blocking Legitimate Requests

**Symptoms**:
- 429 Too Many Requests on normal traffic
- Monitoring/automation tools blocked
- Internal services can't access API

**Causes**:
1. Rate limit threshold too low
2. Legitimate traffic from multiple IPs grouped
3. Internal service not whitelisted

**Solutions**:
```bash
# 1. Adjust rate limits higher
RATE_LIMIT_LOGIN_MAX=10
RATE_LIMIT_LOGIN_WINDOW=300
RATE_LIMIT_API_MAX=500
RATE_LIMIT_API_WINDOW=60

# 2. Add internal IPs to trusted list
RATE_LIMIT_TRUSTED_IPS=10.0.0.0/8,192.168.1.0/24

# 3. Enable Redis for distributed rate limiting
RATE_LIMIT_BACKEND=redis
RATE_LIMIT_REDIS_URL=redis://localhost:6379/0

# 4. Per-endpoint rate limiting configuration (if needed)
# Requires code modification
```

### Issue: Slow API Responses

**Symptoms**:
- API responses take > 500ms
- Database queries are slow
- Memory usage high

**Causes**:
1. Slow database queries (missing indexes)
2. N+1 query problem (loading relations in loops)
3. High database connection latency
4. Large result sets

**Solutions**:
```bash
# 1. Enable query logging
DB_ECHO=true
DEBUG=true

# 2. Check query performance
# Look for queries taking > 100ms

# 3. Verify database indexes exist
psql postgresql://user:password@host/grid_autopilot -c \
  "SELECT schemaname, tablename, indexname FROM pg_indexes WHERE tablename='users'"

# 4. Limit result set size
# Use pagination:
curl "http://localhost:8000/api/v1/users?page=1&per_page=20"

# 5. Check database statistics
# Run analyze to update query planner
psql postgresql://user:password@host/grid_autopilot -c "ANALYZE"
```

### Issue: Memory Leak or Growing Memory Usage

**Symptoms**:
- Memory usage increases over time
- Service becomes unresponsive
- OOM killer terminating process

**Causes**:
1. Connection pool not recycling old connections
2. Cached data not being cleared
3. Large result sets being held in memory
4. Database query results not properly freed

**Solutions**:
```bash
# 1. Check DB connection recycling
DB_POOL_RECYCLE=3600  # Recycle connections every hour

# 2. Enable server garbage collection
# Python uses automatic GC, but can force:
python -c "import gc; gc.collect()"

# 3. Monitor memory usage
# Use tools like: ps, htop, prometheus

# 4. Check for large queries
grep "LIMIT" logs/app.log | head -20

# 5. Restart service periodically
# Add to cron or orchestration:
# 0 2 * * * systemctl restart user-management
```

## FAQ - Frequently Asked Questions

### Q: How do I reset a forgotten user password?

**A**: Admin users can reset passwords:
```bash
curl -X POST "http://localhost:8000/api/v1/users/{user_id}/reset-password" \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"new_password": "NewSecurePassword123!"}'
```

Or user can self-reset:
```bash
# 1. Request password reset (no auth needed)
curl -X POST "http://localhost:8000/api/v1/auth/forgot-password" \
  -H "Content-Type: application/json" \
  -d '{"email": "user@example.com"}'

# 2. Check email for reset link/code

# 3. Reset password with code
curl -X POST "http://localhost:8000/api/v1/auth/reset-password" \
  -H "Content-Type: application/json" \
  -d '{
    "reset_code": "code_from_email",
    "new_password": "NewSecurePassword123!"
  }'
```

### Q: How do I unlock a locked account?

**A**: Admin can unlock user account:
```bash
curl -X PATCH "http://localhost:8000/api/v1/users/{user_id}/unlock" \
  -H "Authorization: Bearer $ADMIN_TOKEN"
```

Account auto-unlocks after lockout period (default: 30 minutes).

### Q: How do I assign roles to a user?

**A**:
```bash
# First create/get role ID
curl -H "Authorization: Bearer $TOKEN" \
  "http://localhost:8000/api/v1/roles?name=editor"

# Assign role to user
curl -X POST "http://localhost:8000/api/v1/users/{user_id}/roles" \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"role_id": "role-id-here"}'
```

### Q: How do I export audit logs?

**A**:
```bash
# Get audit logs
curl -H "Authorization: Bearer $TOKEN" \
  "http://localhost:8000/api/v1/audit/logs?start_date=2026-01-01&end_date=2026-01-31" \
  > audit_logs.json

# Get logs for specific user
curl -H "Authorization: Bearer $TOKEN" \
  "http://localhost:8000/api/v1/audit/logs?user_id={user_id}"
```

### Q: How do I check service version?

**A**:
```bash
# Via API
curl http://localhost:8000/api/v1/version

# From config
grep "VERSION" /services/user_management/config.py

# From environment
echo $VERSION
```

### Q: How do I migrate to a new database?

**A**: See `/services/user_management/docs/DATA_MIGRATION_STRATEGY.md`

### Q: How do I enable read-write split?

**A**: See `/services/user_management/docs/READ_WRITE_SPLIT.md`

### Q: Can I use this service with a different database?

**A**: Currently supports PostgreSQL. To use different database:

1. Update SQLAlchemy connection string: `DATABASE_URL`
2. Update database dialect in config (asyncpg for PostgreSQL, asyncmy for MySQL, etc.)
3. Ensure dialect supports async operations
4. Test migrations and operations thoroughly

## Getting Help

If you can't resolve the issue:

1. Gather information:
   - Error message and correlation ID
   - Logs (sanitized of secrets)
   - Configuration (sanitized)
   - Steps to reproduce

2. Check documentation:
   - `/services/user_management/docs/` directory
   - `/services/user_management/SECURITY_AUDIT_REPORT.md`
   - API documentation at `http://localhost:8000/docs`

3. Contact support:
   - Email: support@example.com
   - Include correlation ID in subject
   - Don't include passwords or secrets

4. Create GitHub issue:
   - Check existing issues first
   - Use correlation ID in title
   - Include minimal reproduction case

## Related Documentation

- [`/services/user_management/docs/API_DOCUMENTATION.md`](./API_DOCUMENTATION.md) - API reference
- [`/services/user_management/docs/SECURITY.md`](./SECURITY.md) - Security configuration
- [`/services/user_management/docs/EXCEPTION_HANDLING.md`](./EXCEPTION_HANDLING.md) - Exception details
- [`/services/user_management/config.py`](../config.py) - Configuration reference
- [`/services/user_management/main.py`](../main.py) - Application setup
