# User Management Security Guide

## Overview

This document provides comprehensive security configuration guidelines for the User Management Service. It covers JWT configuration, rate limiting, CORS settings, and production deployment security requirements.

## JWT Configuration

### Required Environment Variables

The service uses JWT (JSON Web Tokens) for authentication. Secure configuration is mandatory for production deployments.

#### `JWT_SECRET_KEY` (CRITICAL)
- **Type**: String
- **Default**: `CHANGE_THIS_IN_PRODUCTION_GENERATE_SECURE_KEY`
- **Minimum Length**: 32 characters
- **Requirement**: MUST be set via environment variable in production

**Security Implications**:
- The JWT secret is used to sign access and refresh tokens
- If compromised, attackers can forge valid tokens and impersonate any user
- Using weak or default secrets enables authentication bypass attacks

**Generating a Secure Key**:
```bash
# Method 1: Using Python (Recommended)
python -c "import secrets; print(secrets.token_urlsafe(64))"

# Method 2: Using OpenSSL
openssl rand -hex 32

# Method 3: Using /dev/urandom
head -c 32 /dev/urandom | base64

# Example output (use this as your JWT_SECRET_KEY)
V7Tq9X2kL4mN6pR8sZ1wA3bC5dE7fG9hJ0iK2nM4oP6qR8sT0uV1wX3yZ5
```

#### `JWT_ALGORITHM`
- **Type**: String
- **Default**: `HS256` (HMAC with SHA-256)
- **Allowed Values**: `HS256`, `HS384`, `HS512` (symmetric), `RS256`, `RS384`, `RS512` (asymmetric)
- **Recommendation**: Use `HS256` for symmetric key systems, `RS256` for key pairs

#### `JWT_ACCESS_TOKEN_EXPIRE_MINUTES`
- **Type**: Integer
- **Default**: `30` minutes
- **Recommended Range**: 15-60 minutes
- **Security Rationale**: Shorter token lifetime reduces exposure window if token is leaked

**Configuration Examples**:
```bash
# Short-lived access tokens (high security)
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=15

# Balanced approach
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=30

# Long-lived tokens (less secure, use with caution)
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=60
```

#### `JWT_REFRESH_TOKEN_EXPIRE_DAYS`
- **Type**: Integer
- **Default**: `7` days
- **Recommended Range**: 3-30 days
- **Security Rationale**: Refresh tokens live longer but are stored securely and not sent in requests

**Configuration Examples**:
```bash
# Short-lived refresh tokens
JWT_REFRESH_TOKEN_EXPIRE_DAYS=3

# Default (balanced)
JWT_REFRESH_TOKEN_EXPIRE_DAYS=7

# Extended sessions
JWT_REFRESH_TOKEN_EXPIRE_DAYS=30
```

### JWT Security Best Practices

1. **Token Storage**:
   - Store access tokens in memory or session storage (not localStorage for sensitive apps)
   - Store refresh tokens in secure HTTP-only cookies
   - Never expose tokens in URLs

2. **Token Transmission**:
   - Always use HTTPS for token transmission
   - Send tokens via `Authorization: Bearer <token>` header
   - Set `X-Requested-With: XMLHttpRequest` header to prevent CSRF

3. **Token Validation**:
   - Always validate token signature before using claims
   - Check token expiration time
   - Verify token audience and issuer claims

4. **Key Rotation**:
   - Rotate JWT secrets periodically (e.g., every 90 days)
   - Maintain old keys during rotation period for validation
   - Document key rotation process

### Production Checklist

```
Security Validation Steps (Run before deployment):

[ ] JWT_SECRET_KEY is at least 32 characters long
[ ] JWT_SECRET_KEY is NOT the default value
[ ] JWT_SECRET_KEY is generated using secure random method
[ ] JWT_SECRET_KEY is stored in secure vault (not in git/config files)
[ ] JWT_ALGORITHM is appropriate for your deployment
[ ] HTTPS is enabled for all endpoints
[ ] Token expiration times are appropriate for use case
[ ] No tokens are logged or exposed in error messages
[ ] Refresh token endpoint requires valid access token
```

## Rate Limiting Configuration

Rate limiting protects against brute force attacks and denial of service (DoS) attacks.

### Configuration Parameters

#### `RATE_LIMIT_LOGIN_MAX`
- **Type**: Integer
- **Default**: `5` attempts
- **Description**: Maximum number of login attempts allowed in the window
- **Use Case**: Prevent brute force password attacks

#### `RATE_LIMIT_LOGIN_WINDOW`
- **Type**: Integer (seconds)
- **Default**: `60` seconds (1 minute)
- **Description**: Time window for login attempt counting
- **Use Case**: Allow specified attempts every N seconds

#### `RATE_LIMIT_API_MAX`
- **Type**: Integer
- **Default**: `100` requests
- **Description**: Maximum API requests per window
- **Use Case**: Prevent API abuse and DoS attacks

#### `RATE_LIMIT_API_WINDOW`
- **Type**: Integer (seconds)
- **Default**: `60` seconds (1 minute)
- **Description**: Time window for API request counting
- **Use Case**: Allow specified requests every N seconds

#### `RATE_LIMIT_TRUSTED_IPS`
- **Type**: List of IP addresses
- **Default**: `[]` (empty)
- **Description**: IP addresses exempt from rate limiting
- **Use Case**: Whitelist internal services, load balancers, or monitoring systems

### Rate Limiting Configuration Examples

**Development Environment** (Permissive):
```bash
RATE_LIMIT_LOGIN_MAX=10
RATE_LIMIT_LOGIN_WINDOW=60
RATE_LIMIT_API_MAX=1000
RATE_LIMIT_API_WINDOW=60
RATE_LIMIT_TRUSTED_IPS=127.0.0.1,192.168.1.0/24
```

**Staging Environment** (Balanced):
```bash
RATE_LIMIT_LOGIN_MAX=5
RATE_LIMIT_LOGIN_WINDOW=60
RATE_LIMIT_API_MAX=200
RATE_LIMIT_API_WINDOW=60
RATE_LIMIT_TRUSTED_IPS=10.0.0.0/8
```

**Production Environment** (Strict):
```bash
RATE_LIMIT_LOGIN_MAX=3
RATE_LIMIT_LOGIN_WINDOW=300
RATE_LIMIT_API_MAX=100
RATE_LIMIT_API_WINDOW=60
RATE_LIMIT_TRUSTED_IPS=10.0.0.0/8,192.168.0.0/16
```

### Rate Limiting Error Responses

When a user exceeds rate limits, they receive a 429 Too Many Requests response:

```json
{
  "error_code": "RATE_LIMIT_EXCEEDED",
  "message": "Too many login attempts. Please try again later.",
  "details": {
    "retry_after_seconds": 45
  },
  "correlation_id": "550e8400-e29b-41d4-a716-446655440000",
  "timestamp": "2026-01-23T12:00:00.000000"
}
```

### Distributed Rate Limiting

For multi-instance deployments, use a distributed cache backend:

```python
# config.py example
RATE_LIMIT_BACKEND: str = "redis"  # or "memory" for single instance
RATE_LIMIT_REDIS_URL: str = "redis://localhost:6379/0"
```

**Redis Setup**:
```bash
# Deploy Redis
docker run -d -p 6379:6379 redis:7-alpine

# Or use Docker Compose
services:
  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
```

## CORS Configuration

CORS (Cross-Origin Resource Sharing) controls which domains can access your API.

### Configuration Parameters

#### `CORS_ORIGINS`
- **Type**: List of URLs
- **Default**: `["http://localhost:3000", "http://localhost:5173"]`
- **Format**: Full URLs including protocol

### CORS Configuration Examples

**Development Environment**:
```bash
CORS_ORIGINS=http://localhost:3000,http://localhost:5173,http://localhost:8080
```

**Staging Environment**:
```bash
CORS_ORIGINS=https://staging-app.example.com,https://staging-admin.example.com
```

**Production Environment**:
```bash
CORS_ORIGINS=https://app.example.com,https://admin.example.com
```

### Allowed Methods and Headers

The service automatically allows:

**Methods**:
- GET, POST, PUT, PATCH, DELETE, OPTIONS

**Headers**:
- Authorization
- Content-Type
- Accept
- Origin
- X-Requested-With
- X-Correlation-ID (for request tracing)

### CORS Error Examples

Invalid origin request:
```bash
curl -i -H "Origin: https://malicious.com" \
  -H "Access-Control-Request-Method: GET" \
  https://api.example.com/api/v1/users
```

Response: 403 Forbidden (CORS policy violation)

### CORS Best Practices

1. **Whitelist Specific Domains**:
   - Only allow known, trusted domains
   - Never use wildcard (*) in production
   - Specify full URLs including protocol and port

2. **Dynamic Origin Validation**:
   ```python
   # config.py
   CORS_ORIGINS: list[str] = os.getenv(
       "CORS_ORIGINS",
       "https://app.example.com"
   ).split(",")
   ```

3. **Credentials with CORS**:
   - The service allows credentials (cookies, authorization headers)
   - Ensure clients send credentials with requests:
     ```javascript
     fetch('/api/v1/users', {
       method: 'GET',
       credentials: 'include'  // Important!
     })
     ```

4. **Preflight Requests**:
   - Browser sends OPTIONS request before actual request
   - Service automatically handles preflight responses
   - Ensure OPTIONS is included in allowed methods

## Security Headers

The service includes essential security headers in all responses:

| Header | Value | Purpose |
|--------|-------|---------|
| X-Correlation-ID | UUID | Request tracing and debugging |
| X-Content-Type-Options | nosniff | Prevent MIME-type sniffing |
| X-Frame-Options | DENY | Prevent clickjacking attacks |
| Strict-Transport-Security | max-age=31536000 | Force HTTPS connections |

**To add custom security headers, update CORS middleware in main.py**:
```python
@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    return response
```

## Password Security Configuration

### Password Policy Settings

#### `PASSWORD_MIN_LENGTH`
- **Type**: Integer
- **Default**: `8` characters
- **Recommendation**: Minimum 12 characters for sensitive systems

#### `PASSWORD_BCRYPT_ROUNDS`
- **Type**: Integer
- **Default**: `12` (recommended)
- **Valid Range**: 10-14
- **Security Note**: Higher values = slower hashing = better protection against brute force

**Configuration Examples**:
```bash
# Standard security
PASSWORD_MIN_LENGTH=8
PASSWORD_BCRYPT_ROUNDS=12

# Enhanced security
PASSWORD_MIN_LENGTH=12
PASSWORD_BCRYPT_ROUNDS=13

# Maximum security (slower)
PASSWORD_MIN_LENGTH=16
PASSWORD_BCRYPT_ROUNDS=14
```

### Password Requirements

The service enforces:
- Minimum length as configured
- No reuse of last N passwords
- Expiration policies (if configured)
- Complexity requirements (uppercase, lowercase, numbers, special characters)

## Account Lockout Configuration

### Configuration Parameters

#### `MAX_LOGIN_ATTEMPTS`
- **Type**: Integer
- **Default**: `5` attempts
- **Description**: Number of failed logins before lockout
- **OWASP Reference**: Limits brute force attacks

#### `ACCOUNT_LOCKOUT_MINUTES`
- **Type**: Integer
- **Default**: `30` minutes
- **Description**: Duration of account lockout after max attempts exceeded

### Account Lockout Examples

**Configuration**:
```bash
MAX_LOGIN_ATTEMPTS=5
ACCOUNT_LOCKOUT_MINUTES=30
```

**Scenario**: User exceeds max attempts
1. After 5 failed logins in succession
2. Account is locked for 30 minutes
3. All login attempts fail with error:
   ```json
   {
     "error_code": "ACCOUNT_LOCKED",
     "message": "Account locked due to multiple failed login attempts. Try again later.",
     "details": {
       "unlock_at": "2026-01-23T12:30:00.000000"
     }
   }
   ```

### Account Lockout Response

```json
{
  "error_code": "ACCOUNT_LOCKED",
  "message": "Account temporarily locked after multiple failed login attempts",
  "details": {
    "locked_until": "2026-01-23T12:30:00Z",
    "remaining_minutes": 25,
    "contact_support": "support@example.com"
  },
  "correlation_id": "550e8400-e29b-41d4-a716-446655440000",
  "timestamp": "2026-01-23T12:05:00.000000"
}
```

## Database Security

### Connection Pool Configuration

#### `DB_POOL_SIZE`
- **Type**: Integer
- **Default**: `20` connections
- **Tuning**: Scale based on concurrent users and deployment size

#### `DB_MAX_OVERFLOW`
- **Type**: Integer
- **Default**: `10` overflow connections
- **Description**: Additional temporary connections when pool exhausted

#### `DB_POOL_RECYCLE`
- **Type**: Integer (seconds)
- **Default**: `3600` seconds (1 hour)
- **Purpose**: Prevent stale connections, handles database restarts

### Database Security Best Practices

1. **Use SSL/TLS for Database Connections**:
   ```bash
   # PostgreSQL with SSL
   DATABASE_URL=postgresql+asyncpg://user:password@host:5432/db?ssl=require
   ```

2. **Parameterized Queries**:
   - All queries use parameterized statements (SQL injection prevention)
   - Never concatenate user input into SQL

3. **Database User Permissions**:
   ```sql
   -- Create limited database user
   CREATE USER app_user WITH PASSWORD 'secure_password';
   GRANT CONNECT ON DATABASE grid_autopilot TO app_user;
   GRANT USAGE ON SCHEMA public TO app_user;
   GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO app_user;
   ```

4. **Backup and Recovery**:
   - Regular automated backups (daily minimum)
   - Test recovery procedures monthly
   - Store backups in secure, separate location

## HTTPS Configuration

### Production Requirement

**HTTPS is mandatory for all production deployments.**

### SSL/TLS Certificate Setup

**Using Let's Encrypt with Nginx**:
```bash
# Install certbot
sudo apt-get install certbot python3-certbot-nginx

# Generate certificate
sudo certbot certonly --nginx -d api.example.com

# Configure Nginx
server {
    listen 443 ssl http2;
    server_name api.example.com;

    ssl_certificate /etc/letsencrypt/live/api.example.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/api.example.com/privkey.pem;

    # Modern configuration with strong ciphers
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!MD5;
    ssl_prefer_server_ciphers on;
}
```

### HTTPS Headers for FastAPI

```python
# Enforce HTTPS and add security headers
from fastapi.middleware.trustedhost import TrustedHostMiddleware

app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=["api.example.com"]
)

# Add HSTS header
@app.middleware("http")
async def add_hsts_header(request: Request, call_next):
    response = await call_next(request)
    response.headers["Strict-Transport-Security"] = (
        "max-age=31536000; includeSubDomains; preload"
    )
    return response
```

## Environment-Specific Security Checklists

### Development Environment

```
[ ] DEBUG=true (for detailed error messages)
[ ] JWT_SECRET_KEY can be default value
[ ] CORS_ORIGINS includes localhost
[ ] Rate limiting is permissive
[ ] Database SSL optional
[ ] Logging includes DEBUG level
```

### Staging Environment

```
[ ] DEBUG=false
[ ] JWT_SECRET_KEY is secure random value
[ ] CORS_ORIGINS is restricted to staging domains
[ ] Rate limiting is moderate
[ ] Database SSL required
[ ] Logging at INFO level
[ ] HTTPS is enabled
[ ] Security headers are configured
```

### Production Environment

```
[ ] DEBUG=false
[ ] JWT_SECRET_KEY is secure (32+ chars, not default)
[ ] CORS_ORIGINS is restricted to production domains
[ ] Rate limiting is strict
[ ] Database SSL required
[ ] Logging at WARNING level (INFO for important events)
[ ] HTTPS with valid certificate is enforced
[ ] All security headers configured
[ ] Security headers pass OWASP grade A
[ ] Account lockout is enabled
[ ] WAF (Web Application Firewall) is configured
[ ] Secrets are stored in secure vault (not env files)
[ ] Regular security audits are scheduled
[ ] Incident response plan is documented
```

## OWASP Compliance

This service implements mitigations for OWASP Top 10 vulnerabilities:

| OWASP Vulnerability | Mitigation | Configuration |
|---------------------|-----------|----------------|
| A01: Injection | Parameterized queries, input validation | Database queries |
| A02: Broken Authentication | JWT with expiration, account lockout | JWT config, MAX_LOGIN_ATTEMPTS |
| A03: Sensitive Data Exposure | HTTPS, secure token storage | Database SSL, HTTPS enforcement |
| A04: XML External Entities | Input validation, no XML parsing | Validation layer |
| A05: Access Control | RBAC, permission validation | Role and permission system |
| A06: Security Misconfiguration | Secure defaults, security validation | JWT secret validation, HTTPS |
| A07: XSS | Output encoding, CSP headers | Response headers |
| A08: Insecure Deserialization | Type validation, schema validation | Pydantic models |
| A09: Using Components with Known Vulnerabilities | Regular dependency updates | pip audit, CI/CD checks |
| A10: Insufficient Logging | Correlation IDs, structured logging | Logging configuration |

## Security Incident Response

### Report Security Issues

If you discover a security vulnerability:

1. **Do NOT** open a public GitHub issue
2. **Email**: security@example.com with:
   - Description of vulnerability
   - Steps to reproduce
   - Potential impact
   - Your contact information

3. **Timeline**:
   - Acknowledge receipt within 24 hours
   - Provide initial assessment within 48 hours
   - Schedule fix and release within 7 days

### Security Update Process

1. Fix vulnerability in private branch
2. Audit fix for completeness
3. Create release with security patch
4. Publish advisory with CVSS score
5. Notify customers via email

## References

- [OWASP Top 10](https://owasp.org/Top10/)
- [OWASP Authentication Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html)
- [OWASP Session Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html)
- [JWT Best Practices](https://tools.ietf.org/html/rfc8949)
- [NIST Cybersecurity Framework](https://www.nist.gov/cyberframework)

## Further Reading

- `/services/user-management/docs/API_DOCUMENTATION.md` - API endpoint reference
- `/services/user-management/docs/EXCEPTION_HANDLING.md` - Error codes and handling
- `/services/user-management/SECURITY_AUDIT_REPORT.md` - Recent security audit results
- `/services/user-management/config.py` - Complete configuration reference
