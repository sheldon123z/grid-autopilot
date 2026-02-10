# User Management Service Documentation

This directory contains comprehensive documentation for the User Management Service, including API reference, security guidelines, troubleshooting guides, and deployment instructions.

## Documentation Index

### Quick Start

- **[API_DOCUMENTATION.md](./API_DOCUMENTATION.md)** (1234 lines)
  - Complete API reference with 27 endpoints
  - Detailed authentication flow diagrams
  - Request/response examples for all operations
  - Error code reference with 20+ error types
  - Client integration examples (Python, JavaScript)
  - Testing strategies with curl, Postman, pytest

### Security & Configuration

- **[SECURITY.md](./SECURITY.md)** (621 lines)
  - JWT configuration best practices
  - Rate limiting setup and tuning
  - CORS configuration for different environments
  - Password and account protection settings
  - Database security configuration
  - HTTPS/SSL setup guide
  - OWASP Top 10 compliance checklist
  - Environment-specific security checklists (dev/staging/prod)

### Troubleshooting

- **[TROUBLESHOOTING.md](./TROUBLESHOOTING.md)** (763 lines)
  - Quick diagnostic checklist
  - Complete error code reference with solutions
  - Debugging techniques (correlation IDs, debug logging)
  - Log analysis patterns
  - 10+ common issues with step-by-step solutions
  - FAQ with practical examples
  - Client integration troubleshooting

### Technical Specifications

- **[API_DOCUMENTATION.md](./API_DOCUMENTATION.md)** - API endpoints and integration
- **[EXCEPTION_HANDLING.md](./EXCEPTION_HANDLING.md)** - Exception hierarchy and handling
- **[EXCEPTION_QUICK_REFERENCE.md](./EXCEPTION_QUICK_REFERENCE.md)** - Quick lookup for exceptions
- **[READ_WRITE_SPLIT.md](./READ_WRITE_SPLIT.md)** - Database optimization patterns
- **[RW_SPLIT_IMPLEMENTATION.md](./RW_SPLIT_IMPLEMENTATION.md)** - Implementation details
- **[DATA_MIGRATION_STRATEGY.md](./DATA_MIGRATION_STRATEGY.md)** - Data migration procedures
- **[DEFAULT_ORG_STRATEGY.md](./DEFAULT_ORG_STRATEGY.md)** - Organization management
- **[TEST_COVERAGE_SUMMARY.md](./TEST_COVERAGE_SUMMARY.md)** - Test coverage metrics

### Machine-Readable Formats

- **[openapi.json](./openapi.json)** - OpenAPI 3.1.0 specification
  - Use for code generation (OpenAPI Generator)
  - Import into Postman, Insomnia, or other tools
  - Machine-readable API contract

## Reading Guide by Role

### API Developers

**Getting Started**:
1. [API_DOCUMENTATION.md](./API_DOCUMENTATION.md) - Start here for API overview
2. [Authentication Flow](./API_DOCUMENTATION.md#authentication-flow) - Understand token-based auth
3. [Request/Response Examples](./API_DOCUMENTATION.md#requestresponse-examples) - Copy working examples
4. [Client Integration](./API_DOCUMENTATION.md#client-integration-examples) - Language-specific guides

**Reference**:
- [Error Code Reference](./API_DOCUMENTATION.md#error-code-reference) - 20+ error types with solutions
- [Pagination Guide](./API_DOCUMENTATION.md#pagination) - Handle large datasets
- [Rate Limiting](./API_DOCUMENTATION.md#rate-limiting) - Understand limits

**Troubleshooting**:
- [TROUBLESHOOTING.md](./TROUBLESHOOTING.md) - Common issues and solutions
- [Error Codes](./TROUBLESHOOTING.md#common-error-codes) - HTTP 401/403/404/429/500 reference

### DevOps & System Administrators

**Configuration**:
1. [SECURITY.md](./SECURITY.md) - Security hardening
2. [JWT Configuration](./SECURITY.md#jwt-configuration) - Token setup
3. [Rate Limiting](./SECURITY.md#rate-limiting-configuration) - DDoS protection
4. [HTTPS Setup](./SECURITY.md#https-configuration) - SSL/TLS certificates

**Deployment**:
- [Environment-Specific Checklists](./SECURITY.md#environment-specific-security-checklists)
- [Database Security](./SECURITY.md#database-security)
- [CORS Configuration](./SECURITY.md#cors-configuration)

**Troubleshooting**:
- [Debugging Techniques](./TROUBLESHOOTING.md#debugging-techniques)
- [Common Issues](./TROUBLESHOOTING.md#common-issues-and-solutions)
- [Health Checks](./TROUBLESHOOTING.md#monitor-service-health)

### Backend Engineers

**Implementation**:
1. [EXCEPTION_HANDLING.md](./EXCEPTION_HANDLING.md) - Exception hierarchy
2. [API_DOCUMENTATION.md](./API_DOCUMENTATION.md) - API contracts
3. [READ_WRITE_SPLIT.md](./READ_WRITE_SPLIT.md) - Database optimization
4. [DATA_MIGRATION_STRATEGY.md](./DATA_MIGRATION_STRATEGY.md) - Schema evolution

**Testing**:
- [TEST_COVERAGE_SUMMARY.md](./TEST_COVERAGE_SUMMARY.md) - Coverage metrics
- [API Testing Examples](./API_DOCUMENTATION.md#testing-apis) - Pytest, curl examples

**Security**:
- [SECURITY.md](./SECURITY.md) - OWASP compliance
- [JWT Best Practices](./SECURITY.md#jwt-security-best-practices)

### Frontend Engineers

**Integration**:
1. [Authentication Flow](./API_DOCUMENTATION.md#authentication-flow) - Token management
2. [Client Integration Examples](./API_DOCUMENTATION.md#client-integration-examples) - JavaScript code
3. [API Examples](./API_DOCUMENTATION.md#requestresponse-examples) - Copy-paste ready requests
4. [Error Handling](./API_DOCUMENTATION.md#error-code-reference) - Error responses

**Security**:
- [CORS Configuration](./SECURITY.md#cors-configuration) - Frontend origin setup
- [Token Management](./API_DOCUMENTATION.md#token-management-best-practices) - Storage and refresh

**Interactive Testing**:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`
- OpenAPI Schema: `/docs/openapi.json`

## Common Tasks

### How do I...

**...get started with the API?**
1. Read [Authentication Flow](./API_DOCUMENTATION.md#authentication-flow)
2. Follow the login example in [Login Response](./API_DOCUMENTATION.md#step-2-login-response)
3. Use the token to make API requests

**...generate client code?**
1. Use OpenAPI Generator with `docs/openapi.json`
2. See examples for [Python](./API_DOCUMENTATION.md#python-client) and [JavaScript](./API_DOCUMENTATION.md#javascripttypescript-client)

**...fix authentication errors?**
1. Check [401 Error Codes](./API_DOCUMENTATION.md#authentication-errors-401-unauthorized)
2. See solutions in [HTTP 401 Issue](./TROUBLESHOOTING.md#issue-401-unauthorized-on-valid-token)

**...configure for production?**
1. Follow [Production Security Checklist](./SECURITY.md#production-environment)
2. Set all required environment variables
3. Run security validation before deployment

**...troubleshoot a problem?**
1. Find your error in [Error Code Reference](./TROUBLESHOOTING.md#common-error-codes)
2. Follow troubleshooting steps
3. Use [Log Analysis](./TROUBLESHOOTING.md#log-analysis) to find root cause

**...set up rate limiting?**
1. Read [Rate Limiting Configuration](./SECURITY.md#rate-limiting-configuration)
2. Choose environment preset (dev/staging/prod)
3. Update `RATE_LIMIT_*` environment variables

**...implement CORS for my frontend?**
1. Check current origins: `grep CORS_ORIGINS .env`
2. Update origins for your environment: [CORS Configuration](./SECURITY.md#cors-configuration)
3. Restart service to apply changes

## Documentation Statistics

| Document | Lines | Topics | Examples |
|----------|-------|--------|----------|
| API_DOCUMENTATION.md | 1234 | 12 | 30+ |
| SECURITY.md | 621 | 15 | 25+ |
| TROUBLESHOOTING.md | 763 | 20+ | 40+ |
| EXCEPTION_HANDLING.md | 200+ | 5 | 10+ |
| Total | 2618+ | 50+ | 100+ |

## Quick Reference

### API Endpoints Summary

**Authentication** (4 endpoints)
- `POST /api/v1/auth/login` - Login with credentials
- `POST /api/v1/auth/logout` - Logout and invalidate token
- `POST /api/v1/auth/refresh` - Get new access token
- `POST /api/v1/auth/change-password` - Change password

**Users** (8 endpoints)
- `GET /api/v1/users` - List users with pagination
- `POST /api/v1/users` - Create new user
- `GET /api/v1/users/{user_id}` - Get user details
- `PUT /api/v1/users/{user_id}` - Update user
- `DELETE /api/v1/users/{user_id}` - Delete user (soft delete)
- `PATCH /api/v1/users/{user_id}/activate` - Activate user
- `PATCH /api/v1/users/{user_id}/deactivate` - Deactivate user
- `POST /api/v1/users/{user_id}/roles` - Assign role to user

**Roles** (6 endpoints)
- `GET /api/v1/roles` - List roles
- `POST /api/v1/roles` - Create role
- `GET /api/v1/roles/{role_id}` - Get role details
- `PUT /api/v1/roles/{role_id}` - Update role
- `DELETE /api/v1/roles/{role_id}` - Delete role
- `POST /api/v1/roles/{role_id}/permissions` - Assign permission

**Organizations** (5 endpoints)
- `GET /api/v1/organizations` - List organizations
- `POST /api/v1/organizations` - Create organization
- `GET /api/v1/organizations/{org_id}` - Get organization
- `PUT /api/v1/organizations/{org_id}` - Update organization
- `DELETE /api/v1/organizations/{org_id}` - Delete organization

**Other**
- `GET /api/v1/permissions` - List available permissions
- `GET /api/v1/audit/logs` - Get audit logs

### Error Codes Quick Lookup

| Status | Error Code | Meaning |
|--------|-----------|---------|
| 400 | `PASSWORD_VALIDATION_FAILED` | Password too short or weak |
| 401 | `INVALID_CREDENTIALS` | Wrong username or password |
| 401 | `INVALID_TOKEN` | Token expired or invalid |
| 403 | `ACCOUNT_LOCKED` | Too many failed login attempts |
| 403 | `ACCOUNT_INACTIVE` | User account disabled |
| 403 | `PERMISSION_DENIED` | Insufficient permissions |
| 404 | `USER_NOT_FOUND` | User doesn't exist |
| 404 | `ROLE_NOT_FOUND` | Role doesn't exist |
| 404 | `ORGANIZATION_NOT_FOUND` | Organization doesn't exist |
| 409 | `DUPLICATE_RESOURCE` | Resource already exists |
| 422 | `VALIDATION_ERROR` | Request validation failed |
| 429 | `RATE_LIMIT_EXCEEDED` | Too many requests |
| 500 | `INTERNAL_ERROR` | Server error - check logs |

## Environment Variables

### Critical Security Variables

```bash
# JWT Authentication (MUST be set in production)
JWT_SECRET_KEY=<generate with: python -c "import secrets; print(secrets.token_urlsafe(64))">
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=30
JWT_REFRESH_TOKEN_EXPIRE_DAYS=7

# Database Connection
DATABASE_URL=postgresql+asyncpg://user:password@host:5432/grid_autopilot

# Security
MAX_LOGIN_ATTEMPTS=5
ACCOUNT_LOCKOUT_MINUTES=30
RATE_LIMIT_LOGIN_MAX=5
RATE_LIMIT_API_MAX=100

# CORS (must match frontend origin)
CORS_ORIGINS=https://app.example.com,https://admin.example.com
```

See [SECURITY.md](./SECURITY.md) for complete configuration guide.

## Tools & Resources

### Interactive Documentation

- **Swagger UI**: `http://localhost:8000/docs` - Full API explorer with request testing
- **ReDoc**: `http://localhost:8000/redoc` - Clean, readable documentation

### API Code Generation

Generate client libraries from OpenAPI schema:

```bash
# Python
openapi-generator-cli generate -i docs/openapi.json -g python -o client/python

# JavaScript/TypeScript
openapi-generator-cli generate -i docs/openapi.json -g typescript-axios -o client/typescript

# Java
openapi-generator-cli generate -i docs/openapi.json -g java -o client/java
```

### Testing Tools

- **curl**: Command-line HTTP testing
- **Postman**: GUI HTTP client with collection import
- **Insomnia**: API testing and debugging
- **httpie**: User-friendly curl alternative
- **pytest**: Python automated testing

## Support & Feedback

- **Documentation Issues**: Submit corrections in GitHub issues
- **API Questions**: Ask in discussions or check TROUBLESHOOTING.md
- **Security Issues**: Email security@example.com (do not open public issues)
- **Bug Reports**: Include correlation_id from error responses

## Document Maintenance

This documentation is maintained alongside the codebase. When API changes occur:

1. Update `config.py` for configuration changes
2. Update `main.py` for startup/initialization changes
3. Regenerate `openapi.json` with: `python scripts/generate_openapi_schema.py`
4. Update relevant `.md` files in this directory
5. Create GitHub issue linking to documentation changes

## Version Information

- **Service Version**: See `/services/user_management/config.py` for `VERSION`
- **API Version**: v0.1.0
- **OpenAPI Version**: 3.1.0
- **Last Updated**: 2026-01-23
- **Documentation Version**: 1.0
