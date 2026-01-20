# User Management System - Troubleshooting Guide

## Overview

This guide covers common issues, error messages, and solutions for the User Management and Authentication System.

---

## Table of Contents

1. [Authentication Issues](#authentication-issues)
2. [Database Problems](#database-problems)
3. [Permission Errors](#permission-errors)
4. [API Errors](#api-errors)
5. [Frontend Issues](#frontend-issues)
6. [Performance Problems](#performance-problems)
7. [Deployment Issues](#deployment-issues)
8. [Common Error Codes](#common-error-codes)

---

## Authentication Issues

### Unable to Login

**Symptom**: Login fails with "Invalid credentials" error

**Possible Causes:**
1. Incorrect username or password
2. Account is deactivated
3. Account is locked (too many failed attempts)
4. Wrong organization selected

**Solutions:**

**Check account status:**
```sql
-- Connect to database
psql -d grid_autopilot

-- Check user status
SELECT id, username, is_active, is_locked, failed_login_attempts
FROM users
WHERE username = 'problematic_username';
```

**Unlock account:**
```bash
curl -X PATCH "http://localhost:8000/api/v1/users/{user_id}/unlock" \
  -H "Authorization: Bearer ADMIN_TOKEN"
```

**Reset failed login attempts:**
```sql
UPDATE users
SET failed_login_attempts = 0,
    is_locked = false
WHERE username = 'problematic_username';
```

**Activate account:**
```bash
curl -X PATCH "http://localhost:8000/api/v1/users/{user_id}/activate" \
  -H "Authorization: Bearer ADMIN_TOKEN"
```

### Token Expired

**Symptom**: API requests return 401 Unauthorized with "Token expired" message

**Solution:**
Use refresh token to get new access token:

```bash
curl -X POST "http://localhost:8000/api/v1/auth/refresh" \
  -H "Content-Type: application/json" \
  -d '{
    "refresh_token": "YOUR_REFRESH_TOKEN"
  }'
```

**Frontend automatically handles this** - check browser console for errors if automatic refresh fails.

### Invalid Token

**Symptom**: "Invalid token" or "Token signature verification failed"

**Possible Causes:**
1. Token was modified
2. SECRET_KEY changed between token generation and verification
3. Token format is incorrect

**Solutions:**

**Verify SECRET_KEY is consistent:**
```bash
# Check environment variable
echo $SECRET_KEY

# Verify in backend logs
grep "SECRET_KEY" logs/app.log
```

**Decode token (debug only):**
```python
import jwt

token = "YOUR_TOKEN_HERE"
decoded = jwt.decode(token, options={"verify_signature": False})
print(decoded)
```

**Generate new token:**
```bash
# Login again to get fresh tokens
curl -X POST "http://localhost:8000/api/v1/auth/login" \
  -H "Content-Type: application/json" \
  -d '{
    "username": "your_username",
    "password": "your_password"
  }'
```

### Session Timeout

**Symptom**: User is logged out unexpectedly

**Possible Causes:**
1. Access token expired (default: 30 minutes)
2. Refresh token expired (default: 7 days)
3. Backend restarted (in-memory tokens lost without Redis)

**Solutions:**

**Check token expiration times:**
```python
# In backend config
ACCESS_TOKEN_EXPIRE_MINUTES=30  # Adjust as needed
REFRESH_TOKEN_EXPIRE_DAYS=7     # Adjust as needed
```

**Enable Redis for persistent tokens:**
```bash
# Set in .env
USE_REDIS=true
REDIS_URL=redis://localhost:6379/0
```

**Frontend: Increase token refresh frequency:**
```typescript
// In authStore or API client
const REFRESH_INTERVAL = 10 * 60 * 1000; // 10 minutes
```

---

## Database Problems

### Connection Refused

**Symptom**: "could not connect to server: Connection refused"

**Check database is running:**
```bash
# PostgreSQL
pg_isready -h localhost -p 5432

# Or check process
ps aux | grep postgres

# Or check Docker
docker ps | grep postgres
```

**Start database:**
```bash
# Local PostgreSQL
sudo systemctl start postgresql

# Docker
docker-compose up -d postgres

# Check connection
psql -h localhost -U grid_user -d grid_autopilot
```

**Verify DATABASE_URL:**
```bash
# Check environment variable
echo $DATABASE_URL

# Should be format:
# postgresql://user:password@host:port/database
```

### Migration Failed

**Symptom**: Alembic migration fails with error

**Common errors:**

**"relation already exists":**
```bash
# Check current migration version
alembic current

# Stamp database to match code
alembic stamp head

# Or rollback and retry
alembic downgrade -1
alembic upgrade head
```

**"column does not exist":**
```sql
-- Check actual table structure
\d+ users

-- Compare with expected schema in models/database.py
```

**"can't drop table that doesn't exist":**
```bash
# Create fresh database
dropdb grid_autopilot
createdb grid_autopilot

# Run migrations from scratch
alembic upgrade head
```

### Slow Queries

**Symptom**: API endpoints responding slowly

**Diagnose slow queries:**
```sql
-- Enable query logging
ALTER DATABASE grid_autopilot SET log_min_duration_statement = 1000; -- 1 second

-- Check slow queries
SELECT query, mean_exec_time, calls
FROM pg_stat_statements
WHERE mean_exec_time > 1000  -- > 1 second
ORDER BY mean_exec_time DESC
LIMIT 10;
```

**Common fixes:**

**Missing indexes:**
```sql
-- Check index usage
SELECT schemaname, tablename, indexname, idx_scan
FROM pg_stat_user_indexes
WHERE idx_scan = 0 AND indexname NOT LIKE 'pg_%';

-- Add missing indexes
CREATE INDEX idx_users_organization_id ON users(organization_id);
CREATE INDEX idx_users_username ON users(username);
CREATE INDEX idx_audit_logs_created_at ON audit_logs(created_at);
```

**Too many results:**
```bash
# Always use pagination
curl "http://localhost:8000/api/v1/users?page=1&size=20"
```

---

## Permission Errors

### 403 Forbidden

**Symptom**: "You don't have permission to access this resource"

**Check user permissions:**
```sql
-- Get user's roles and permissions
SELECT u.username, r.name as role, p.name as permission
FROM users u
JOIN user_roles ur ON u.id = ur.user_id
JOIN roles r ON ur.role_id = r.id
JOIN role_permissions rp ON r.id = rp.role_id
JOIN permissions p ON rp.permission_id = p.id
WHERE u.username = 'problematic_user';
```

**Assign required permissions:**
```bash
# Get role ID
ROLE_ID=$(curl -s "http://localhost:8000/api/v1/roles?search=operator" \
  -H "Authorization: Bearer $ADMIN_TOKEN" | jq -r '.items[0].id')

# Assign role to user
curl -X POST "http://localhost:8000/api/v1/users/{user_id}/roles" \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d "{\"role_ids\": [$ROLE_ID]}"
```

**Verify permission is in role:**
```bash
# Get role permissions
curl "http://localhost:8000/api/v1/roles/{role_id}" \
  -H "Authorization: Bearer $ADMIN_TOKEN" | jq '.permissions'
```

### Cross-Tenant Access Denied

**Symptom**: User cannot access data from another organization

**This is expected behavior** - multi-tenant isolation prevents cross-organization access.

**If access is needed:**
1. Add user to target organization
2. Use organization switching feature
3. Grant admin role with cross-tenant permissions

**Verify organization membership:**
```sql
SELECT u.username, o.name as organization
FROM users u
JOIN organizations o ON u.organization_id = o.id
WHERE u.username = 'username';
```

---

## API Errors

### 400 Bad Request

**Symptom**: "Validation error" or "Invalid input"

**Check request body format:**
```bash
# Use -v for verbose output
curl -v -X POST "http://localhost:8000/api/v1/users" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "username": "test",
    "email": "invalid-email",  # Missing @ symbol
    "password": "123"          # Too weak
  }'
```

**Common validation errors:**
- Email format invalid
- Password too weak
- Required fields missing
- Invalid field types
- Duplicate username/email

**Fix by matching API schema:**
```bash
# Check API documentation
curl http://localhost:8000/docs

# View schema for endpoint
# Look at "Request body" section
```

### 429 Too Many Requests

**Symptom**: "Rate limit exceeded"

**Cause**: Too many requests from same IP

**Default limits:**
- Login: 5 attempts per minute
- API calls: 100 requests per minute

**Solutions:**

**Wait and retry:**
```bash
# Check Retry-After header
curl -I "http://localhost:8000/api/v1/users"

# Wait specified seconds before retry
```

**Increase rate limits (if you control server):**
```python
# In backend config or middleware
RATE_LIMIT_LOGIN = 10  # requests per minute
RATE_LIMIT_API = 200
```

**Use Redis for distributed rate limiting:**
```bash
# Set in .env
USE_REDIS=true
REDIS_URL=redis://localhost:6379/0
```

### 500 Internal Server Error

**Symptom**: "Internal server error" - something went wrong

**Check backend logs:**
```bash
# Docker
docker-compose logs -f user-management

# Local
tail -f logs/app.log

# Systemd
journalctl -u user-management -f
```

**Common causes:**
- Database connection lost
- Redis unavailable (if configured)
- Unhandled exception in code
- Configuration error

**Temporary fix:**
```bash
# Restart service
docker-compose restart user-management

# Or
systemctl restart user-management
```

---

## Frontend Issues

### Login Page Not Loading

**Check browser console:**
```
F12 → Console tab
```

**Common errors:**

**"CORS error":**
```bash
# Backend .env - add frontend URL
CORS_ORIGINS=["http://localhost:3000", "http://localhost:5173"]
```

**"Cannot connect to backend":**
```bash
# Frontend .env - verify API URL
VITE_API_BASE_URL=http://localhost:8000

# Test backend is running
curl http://localhost:8000/health
```

**"404 Not Found":**
- Check frontend is built: `npm run build`
- Check web server is serving files correctly

### Infinite Redirect Loop

**Symptom**: Page keeps redirecting between /login and /

**Possible causes:**
1. Auth token invalid but not detected
2. AuthGuard misconfigured
3. Token not stored correctly

**Solutions:**

**Clear browser storage:**
```javascript
// Open browser console (F12)
localStorage.clear();
sessionStorage.clear();
// Refresh page
```

**Check token storage:**
```javascript
// Browser console
console.log(localStorage.getItem('auth-storage'));
```

**Verify AuthGuard logic:**
```typescript
// In AuthGuard component
const isAuthenticated = useAuthStore(state => state.isAuthenticated);

// Should redirect to /login if false
// Should allow access if true
```

### User List Not Displaying

**Check network tab:**
```
F12 → Network tab → Refresh page
```

**Look for API call:**
- Should see request to `/api/v1/users`
- Check status code
- Check response

**Common issues:**

**401 Unauthorized:**
- Token expired → Refresh token
- Not logged in → Login again

**403 Forbidden:**
- Missing permissions → Contact admin

**Empty response:**
- No users in database → Create test users
- Filters too restrictive → Clear filters

---

## Performance Problems

### Slow API Response

**Measure response time:**
```bash
curl -w "@curl-format.txt" -o /dev/null -s \
  "http://localhost:8000/api/v1/users" \
  -H "Authorization: Bearer $TOKEN"

# curl-format.txt:
# time_total:  %{time_total}s
# time_connect: %{time_connect}s
```

**Profile slow endpoints:**
```python
# Add to backend (development only)
import cProfile
import pstats

profiler = cProfile.Profile()
profiler.enable()
# ... endpoint code ...
profiler.disable()
stats = pstats.Stats(profiler)
stats.sort_stats('cumulative')
stats.print_stats(10)
```

**Common bottlenecks:**
1. Missing database indexes
2. N+1 query problem
3. Large result sets without pagination
4. Slow external API calls

### High Memory Usage

**Check backend memory:**
```bash
# Docker
docker stats user-management

# Process
ps aux | grep uvicorn | awk '{print $6}'  # RSS in KB
```

**Common causes:**
- Too many worker processes
- Memory leak (uncommon with Python/FastAPI)
- Large database result sets loaded into memory

**Solutions:**

**Reduce worker count:**
```bash
# In docker-compose.yml or startup command
gunicorn main:app --workers 2  # Reduce from 4
```

**Use pagination:**
```bash
# Always limit query results
curl "http://localhost:8000/api/v1/users?size=20"
```

**Stream large responses:**
```python
# For large exports
from fastapi.responses import StreamingResponse
```

---

## Deployment Issues

### Service Won't Start

**Check logs immediately:**
```bash
docker-compose logs user-management | tail -50
```

**Common startup errors:**

**"Address already in use":**
```bash
# Find process using port
lsof -i :8000

# Kill process
kill -9 <PID>

# Or change port
PORT=8001 uvicorn main:app
```

**"Cannot import module":**
```bash
# Reinstall dependencies
pip install -r requirements.txt

# Or rebuild Docker image
docker-compose build --no-cache user-management
```

**"Database connection failed":**
```bash
# Check database is running
docker-compose ps postgres

# Check DATABASE_URL is correct
docker-compose exec user-management env | grep DATABASE_URL
```

### Docker Compose Issues

**Services not communicating:**
```bash
# Check network
docker-compose ps
docker network ls

# Inspect network
docker network inspect grid-autopilot_default

# Use service names, not localhost
DATABASE_URL=postgresql://user:pass@postgres:5432/grid_autopilot
```

**Volume permissions:**
```bash
# Check volume ownership
docker-compose exec user-management ls -la /app

# Fix permissions
docker-compose exec user-management chown -R appuser:appuser /app
```

### Database Migration in Production

**Before migrating:**
```bash
# 1. Backup database
pg_dump grid_autopilot > backup_$(date +%Y%m%d_%H%M%S).sql

# 2. Test migration in staging
alembic upgrade head --sql > migration.sql
# Review migration.sql

# 3. Run migration
alembic upgrade head

# 4. Verify
alembic current
psql -d grid_autopilot -c "\d users"
```

**If migration fails:**
```bash
# 1. Check error in logs
alembic upgrade head 2>&1 | tee migration_error.log

# 2. Rollback if needed
alembic downgrade -1

# 3. Fix issue
# Edit migration file or database manually

# 4. Retry
alembic upgrade head
```

---

## Common Error Codes

### HTTP Status Codes

| Code | Meaning | Common Cause | Solution |
|------|---------|--------------|----------|
| 400 | Bad Request | Invalid input data | Check request format |
| 401 | Unauthorized | Token missing/expired | Login or refresh token |
| 403 | Forbidden | Insufficient permissions | Request permission grant |
| 404 | Not Found | Resource doesn't exist | Check URL and resource ID |
| 409 | Conflict | Duplicate resource | Use different username/email |
| 422 | Unprocessable Entity | Validation failed | Fix input according to schema |
| 429 | Too Many Requests | Rate limit hit | Wait and retry |
| 500 | Internal Server Error | Backend error | Check logs, report bug |
| 502 | Bad Gateway | Backend unreachable | Check backend is running |
| 503 | Service Unavailable | Backend overloaded | Wait and retry |

### Application Error Messages

**"User not found"**
- Check user ID is correct
- User may have been deleted

**"Organization not found"**
- Check organization exists
- User may not have access

**"Invalid credentials"**
- Username or password incorrect
- Check for typos, caps lock

**"Account locked"**
- Too many failed login attempts
- Wait 30 minutes or contact admin

**"Token blacklisted"**
- Token was explicitly invalidated
- Login again to get new token

**"Permission denied"**
- User lacks required permission
- Contact admin to grant permission

**"Role not found"**
- Role ID is incorrect
- Role may have been deleted

---

## Diagnostic Commands

### Quick Health Check

```bash
#!/bin/bash
# health-check.sh

echo "=== Service Health ==="
curl -s http://localhost:8000/health | jq

echo "\n=== Database Connection ==="
psql -h localhost -U grid_user -d grid_autopilot -c "SELECT 1;" > /dev/null 2>&1 \
  && echo "OK" || echo "FAILED"

echo "\n=== Redis Connection ==="
redis-cli ping > /dev/null 2>&1 \
  && echo "OK" || echo "Not running (optional)"

echo "\n=== Backend Logs (last 10 lines) ==="
docker-compose logs --tail=10 user-management

echo "\n=== API Test ==="
curl -s -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"test"}' | jq -r '.access_token' | head -c 20
```

### Debug Mode

**Enable detailed logging:**
```bash
# Backend .env
LOG_LEVEL=DEBUG
DEBUG=true

# Restart service
docker-compose restart user-management

# Watch logs
docker-compose logs -f user-management
```

**Frontend debug:**
```javascript
// Browser console
localStorage.setItem('debug', '*');

// Reload page
// Check console for detailed logs
```

---

## Getting Help

### Before Reporting Issues

1. **Check logs** - Most issues show clear error messages
2. **Search documentation** - Issue might be documented
3. **Try in clean environment** - Rule out local configuration issues
4. **Test with curl** - Isolate frontend vs backend issues

### Information to Include in Bug Reports

```markdown
## Environment
- OS: macOS/Linux/Windows
- Python version: 3.11.x
- Node version: 18.x.x
- Database: PostgreSQL 14.x
- Deployment: Docker/Manual

## Steps to Reproduce
1. Login as user X
2. Navigate to Y
3. Click Z
4. Error occurs

## Expected Behavior
Should show user list

## Actual Behavior
Shows 403 Forbidden error

## Logs
```
[Include relevant log excerpts]
```

## Screenshots
[If UI issue]
```

### Contact

- **GitHub Issues**: [repository]/issues
- **API Documentation**: http://localhost:8000/docs
- **Deployment Guide**: `docs/deploy-user-management.md`

---

**Version**: 0.1.0
**Last Updated**: 2026-01-20
