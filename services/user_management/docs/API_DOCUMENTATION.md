# User Management Service - API Documentation

## Overview

The User Management Service provides comprehensive REST APIs for user authentication, user management, role-based access control (RBAC), organization management, and audit logging with multi-tenant support.

**API Version**: 0.1.0
**OpenAPI Version**: 3.1.0
**Total Endpoints**: 27

## Interactive Documentation

### Swagger UI (Recommended)
Interactive API documentation with request/response testing:
- **URL**: `http://localhost:8000/docs`
- **Features**: Try out API calls, view schemas, authentication testing

### ReDoc
Alternative documentation with clean, readable interface:
- **URL**: `http://localhost:8000/redoc`
- **Features**: Clean layout, schema explorer, code samples

### OpenAPI Schema
Machine-readable API specification:
- **File**: `services/user-management/docs/openapi.json`
- **Format**: OpenAPI 3.1.0 JSON
- **Use Cases**: API client generation, testing automation, CI/CD integration

## API Endpoints Summary

### Authentication (`/api/v1/auth`)
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/auth/login` | User login with username/password |
| POST | `/api/v1/auth/logout` | User logout (invalidate token) |
| POST | `/api/v1/auth/refresh` | Refresh access token |
| POST | `/api/v1/auth/change-password` | Change user password |

### Users (`/api/v1/users`)
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/users` | List users (paginated, filterable) |
| POST | `/api/v1/users` | Create new user |
| GET | `/api/v1/users/{user_id}` | Get user by ID |
| PUT | `/api/v1/users/{user_id}` | Update user |
| DELETE | `/api/v1/users/{user_id}` | Delete user (soft delete) |
| PATCH | `/api/v1/users/{user_id}/activate` | Activate user |
| PATCH | `/api/v1/users/{user_id}/deactivate` | Deactivate user |
| POST | `/api/v1/users/{user_id}/roles` | Assign roles to user |

### Roles (`/api/v1/roles`)
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/roles` | List roles (paginated) |
| POST | `/api/v1/roles` | Create new role |
| GET | `/api/v1/roles/{role_id}` | Get role by ID |
| PUT | `/api/v1/roles/{role_id}` | Update role |
| DELETE | `/api/v1/roles/{role_id}` | Delete role |
| POST | `/api/v1/roles/{role_id}/permissions` | Assign permissions to role |

### Permissions (`/api/v1/permissions`)
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/permissions` | List all available permissions |

### Organizations (`/api/v1/organizations`)
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/organizations` | List organizations (paginated) |
| POST | `/api/v1/organizations` | Create new organization |
| GET | `/api/v1/organizations/{org_id}` | Get organization by ID |
| PUT | `/api/v1/organizations/{org_id}` | Update organization |
| DELETE | `/api/v1/organizations/{org_id}` | Delete organization |

### Audit Logs (`/api/v1/audit`)
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/audit/logs` | List audit logs (filterable by action, user, date) |

### Health Check
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Service health check |
| GET | `/` | Service info and status |

## Authentication

All API endpoints (except `/health`, `/`, `/docs`, `/redoc`, and `/api/v1/auth/login`) require JWT authentication.

### Authentication Flow

The User Management Service implements a standard OAuth 2.0-style authentication flow:

```
Client                          User Management Service
  |                                       |
  |-- 1. Login Request ----------------->|
  |     (username + password)             |
  |                                       |
  |<-- 2. Access + Refresh Tokens --------|
  |                                       |
  |-- 3. API Request + Access Token ---->|
  |                                       |
  |<-- 4. Protected Response -----------|
  |                                       |
  |     (After expiration)                |
  |                                       |
  |-- 5. Refresh Token Request -------->|
  |                                       |
  |<-- 6. New Access Token --------------|
```

### Step 1: Login Request

**Endpoint**: `POST /api/v1/auth/login`

**Request Headers**:
```
Content-Type: application/json
```

**Request Body**:
```json
{
  "username": "admin",
  "password": "your_secure_password",
  "organization_slug": "your-org"
}
```

**Example**:
```bash
curl -X POST "http://localhost:8000/api/v1/auth/login" \
  -H "Content-Type: application/json" \
  -d '{
    "username": "admin",
    "password": "MyPassword123!",
    "organization_slug": "main-org"
  }'
```

### Step 2: Login Response

**Success Response** (HTTP 200):
```json
{
  "access_token": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJ1c2VyLTEyMyIsImlhdCI6MTY3NDMyMDAwMCwiZXhwIjoxNjc0MzIxODAwLCJvcmdfaWQiOiJvcmctNDU2In0.signature_here",
  "refresh_token": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJ1c2VyLTEyMyIsImlhdCI6MTY3NDMyMDAwMCwiZXhwIjoxNjc0OTA4ODAwfQ.refresh_signature",
  "token_type": "bearer",
  "expires_in": 1800,
  "user": {
    "id": "user-123",
    "username": "admin",
    "email": "admin@example.com",
    "organization_id": "org-456",
    "organization_slug": "main-org",
    "roles": ["admin"],
    "is_active": true,
    "created_at": "2026-01-20T10:00:00.000000",
    "updated_at": "2026-01-23T12:00:00.000000"
  }
}
```

**Response Fields**:
- `access_token`: JWT token for API requests (expires in 30 minutes by default)
- `refresh_token`: Long-lived token for obtaining new access tokens (expires in 7 days)
- `token_type`: Token type (always "bearer")
- `expires_in`: Access token lifetime in seconds (1800 = 30 minutes)
- `user`: Current user details and permissions

**Error Response** (HTTP 401):
```json
{
  "error_code": "INVALID_CREDENTIALS",
  "message": "Invalid username or password",
  "details": {
    "attempts_remaining": 3
  },
  "correlation_id": "550e8400-e29b-41d4-a716-446655440000",
  "timestamp": "2026-01-23T12:00:00.000000"
}
```

### Step 3 & 4: Making Authenticated Requests

Include the access token in the `Authorization` header:

**Request Headers**:
```
Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...
Content-Type: application/json (if request has body)
```

**Example - List Users**:
```bash
curl -X GET "http://localhost:8000/api/v1/users?page=1&size=20" \
  -H "Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9..." \
  -H "Content-Type: application/json"
```

**Response** (HTTP 200):
```json
{
  "items": [
    {
      "id": "user-123",
      "username": "john_doe",
      "email": "john@example.com",
      "organization_id": "org-456",
      "is_active": true,
      "roles": [
        {
          "id": "role-1",
          "name": "editor",
          "description": "Can edit content"
        }
      ],
      "created_at": "2026-01-20T10:00:00.000000",
      "updated_at": "2026-01-23T11:30:00.000000"
    }
  ],
  "total": 42,
  "page": 1,
  "size": 20,
  "total_pages": 3
}
```

### Step 5 & 6: Refreshing Access Token

When access token expires, use refresh token to obtain a new one:

**Endpoint**: `POST /api/v1/auth/refresh`

**Request**:
```bash
curl -X POST "http://localhost:8000/api/v1/auth/refresh" \
  -H "Authorization: Bearer <refresh_token>" \
  -H "Content-Type: application/json"
```

**Response** (HTTP 200):
```json
{
  "access_token": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9.new_payload.new_signature",
  "refresh_token": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9.refresh_payload.refresh_signature",
  "token_type": "bearer",
  "expires_in": 1800
}
```

### Token Structure

The JWT access token contains the following claims:

```json
{
  "sub": "user-123",           // Subject (user ID)
  "iat": 1674320000,           // Issued at (Unix timestamp)
  "exp": 1674321800,           // Expiration (Unix timestamp)
  "org_id": "org-456",         // Organization ID
  "username": "admin",         // Username
  "email": "admin@example.com" // Email
}
```

To decode and inspect a token:

```bash
# Option 1: Use online tool
# Go to https://jwt.io and paste token in "Encoded" field

# Option 2: Use Python
python -c "
import jwt
token = 'your_token_here'
decoded = jwt.decode(token, options={'verify_signature': False})
print(decoded)
"
```

### Logout

**Endpoint**: `POST /api/v1/auth/logout`

Invalidates the current access token:

```bash
curl -X POST "http://localhost:8000/api/v1/auth/logout" \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json"
```

**Response** (HTTP 200):
```json
{
  "message": "Logged out successfully"
}
```

### Changing Password

**Endpoint**: `POST /api/v1/auth/change-password`

Requires current password and new password:

```bash
curl -X POST "http://localhost:8000/api/v1/auth/change-password" \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "current_password": "OldPassword123!",
    "new_password": "NewPassword456!"
  }'
```

**Request Validation**:
- `current_password`: Must be correct and match user's current password
- `new_password`: Must be at least 8 characters, different from current password

**Response** (HTTP 200):
```json
{
  "message": "Password changed successfully"
}
```

**Error - Wrong Current Password** (HTTP 401):
```json
{
  "error_code": "INVALID_CREDENTIALS",
  "message": "Current password is incorrect",
  "correlation_id": "550e8400-e29b-41d4-a716-446655440000",
  "timestamp": "2026-01-23T12:00:00.000000"
}
```

### Token Management Best Practices

1. **Store Tokens Securely**:
   - Access tokens: Store in memory or session storage
   - Refresh tokens: Store in secure HTTP-only cookies or secure storage
   - Never store sensitive tokens in localStorage in browser

2. **Handle Token Expiration**:
   ```javascript
   // Check token expiration before API calls
   function isTokenExpired(token) {
     const decoded = JWT.decode(token);
     return decoded.exp < Date.now() / 1000;
   }

   // Refresh before expiration
   if (isTokenExpired(accessToken)) {
     accessToken = await refreshToken(refreshToken);
   }
   ```

3. **Use Refresh Token Rotation**:
   - Each refresh request returns a new refresh token
   - Previous refresh token becomes invalid
   - Prevents token replay attacks

4. **Always Use HTTPS**:
   - Never send tokens over unencrypted connections
   - Browser automatically sends secure cookies only over HTTPS

5. **Clear Tokens on Logout**:
   - Call `/api/v1/auth/logout` to invalidate tokens
   - Clear tokens from client storage immediately

## Multi-Tenant Support

All API operations are scoped to the user's current organization. The `organization_id` is automatically extracted from the JWT token and used to filter data.

- Users can only access data within their organization
- Organization admins can manage users and roles within their organization
- Cross-organization access is prevented at the database query level

## Rate Limiting

API endpoints are rate-limited to prevent abuse:
- **Authentication endpoints**: 5 requests per minute per IP
- **General endpoints**: 100 requests per minute per user

Rate limit headers are included in responses:
- `X-RateLimit-Limit`: Maximum requests allowed
- `X-RateLimit-Remaining`: Remaining requests
- `X-RateLimit-Reset`: Time when limit resets

## Error Responses

All errors follow a standardized JSON format with error codes, messages, and optional details:

```json
{
  "error_code": "VALIDATION_ERROR",
  "message": "Validation failed: username must be at least 3 characters",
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

### Error Response Fields

- **error_code** (string): Machine-readable error identifier in SCREAMING_SNAKE_CASE
- **message** (string): Human-readable error description
- **details** (object, optional): Additional context information
- **correlation_id** (string): Unique request ID for tracing and debugging
- **timestamp** (string): ISO 8601 timestamp when error occurred

### Error Code Reference

#### Authentication Errors (401 Unauthorized)

| Error Code | HTTP | Description | Solution |
|------------|------|-------------|----------|
| `INVALID_CREDENTIALS` | 401 | Username or password incorrect | Verify credentials, check user exists |
| `INVALID_TOKEN` | 401 | Token is invalid or malformed | Refresh token or re-login |
| `AUTHENTICATION_FAILED` | 401 | General authentication error | Check Authorization header format |

**Example - Invalid Credentials**:
```bash
curl -X POST "http://localhost:8000/api/v1/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"username": "admin", "password": "wrong"}'
```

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

#### Authorization Errors (403 Forbidden)

| Error Code | HTTP | Description | Solution |
|------------|------|-------------|----------|
| `PERMISSION_DENIED` | 403 | User lacks required permission | Grant permission via role assignment |
| `ACCOUNT_LOCKED` | 403 | Account locked after failed logins | Wait for unlock period or admin reset |
| `ACCOUNT_INACTIVE` | 403 | User account is deactivated | Reactivate account via PATCH endpoint |

**Example - Permission Denied**:
```json
{
  "error_code": "PERMISSION_DENIED",
  "message": "You don't have permission to access this resource",
  "details": {
    "required_permission": "users:write",
    "user_role": "viewer"
  },
  "correlation_id": "550e8400-e29b-41d4-a716-446655440000",
  "timestamp": "2026-01-23T12:00:00.000000"
}
```

#### Not Found Errors (404)

| Error Code | HTTP | Description | Solution |
|------------|------|-------------|----------|
| `USER_NOT_FOUND` | 404 | User does not exist | Verify user_id or create user |
| `ORGANIZATION_NOT_FOUND` | 404 | Organization does not exist | Create organization or verify org_id |
| `ROLE_NOT_FOUND` | 404 | Role does not exist | Create role or verify role_id |
| `PERMISSION_NOT_FOUND` | 404 | Permission does not exist | Verify permission_id |

**Example - User Not Found**:
```json
{
  "error_code": "USER_NOT_FOUND",
  "message": "User not found",
  "details": {
    "user_id": "user-999",
    "search_field": "id"
  },
  "correlation_id": "550e8400-e29b-41d4-a716-446655440000",
  "timestamp": "2026-01-23T12:00:00.000000"
}
```

#### Conflict Errors (409)

| Error Code | HTTP | Description | Solution |
|------------|------|-------------|----------|
| `DUPLICATE_RESOURCE` | 409 | Resource already exists | Use unique identifier or update existing |

**Example - Duplicate User**:
```json
{
  "error_code": "DUPLICATE_RESOURCE",
  "message": "Resource already exists",
  "details": {
    "resource_type": "user",
    "field": "username",
    "value": "john_doe"
  },
  "correlation_id": "550e8400-e29b-41d4-a716-446655440000",
  "timestamp": "2026-01-23T12:00:00.000000"
}
```

#### Rate Limit Errors (429)

| Error Code | HTTP | Description | Solution |
|------------|------|-------------|----------|
| `RATE_LIMIT_EXCEEDED` | 429 | Request rate limit exceeded | Wait for window reset, check Retry-After |

**Example - Rate Limit**:
```json
{
  "error_code": "RATE_LIMIT_EXCEEDED",
  "message": "Too many login attempts. Please try again later.",
  "details": {
    "limit": 5,
    "window_seconds": 60,
    "retry_after_seconds": 45
  },
  "correlation_id": "550e8400-e29b-41d4-a716-446655440000",
  "timestamp": "2026-01-23T12:00:00.000000"
}
```

#### Validation Errors (400/422)

| Error Code | HTTP | Description | Solution |
|------------|------|-------------|----------|
| `VALIDATION_ERROR` | 422 | Request validation failed | Check field types, required fields, formats |
| `PASSWORD_VALIDATION_FAILED` | 400 | Password doesn't meet requirements | Increase length (min 8), check complexity |

**Example - Validation Error**:
```json
{
  "error_code": "VALIDATION_ERROR",
  "message": "Validation failed",
  "details": {
    "field": "email",
    "constraint": "invalid_format",
    "provided": "not-an-email"
  },
  "correlation_id": "550e8400-e29b-41d4-a716-446655440000",
  "timestamp": "2026-01-23T12:00:00.000000"
}
```

#### Server Errors (500/503)

| HTTP | Description | Solution |
|------|-------------|----------|
| 500 | Internal server error | Check logs using correlation_id |
| 503 | Service unavailable (database down) | Check database connection |

### Common HTTP Status Codes Summary

- `200 OK`: Request succeeded
- `201 Created`: Resource created successfully
- `204 No Content`: Request succeeded, no response body
- `400 Bad Request`: Malformed request or validation error
- `401 Unauthorized`: Authentication required or invalid
- `403 Forbidden`: Insufficient permissions
- `404 Not Found`: Resource does not exist
- `409 Conflict`: Resource already exists
- `422 Unprocessable Entity`: Validation failed
- `429 Too Many Requests`: Rate limit exceeded
- `500 Internal Server Error`: Unexpected server error
- `503 Service Unavailable`: Database or dependency unavailable

### Using Correlation IDs for Debugging

Every error response includes a `correlation_id` that uniquely identifies the request:

```bash
# Use correlation_id to trace request through logs
correlation_id="550e8400-e29b-41d4-a716-446655440000"
grep "$correlation_id" logs/*.log
```

## Request/Response Examples

### Create User

**Endpoint**: `POST /api/v1/users`

**Request**:
```bash
curl -X POST "http://localhost:8000/api/v1/users" \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "username": "jane_smith",
    "email": "jane@example.com",
    "password": "SecurePassword123!",
    "first_name": "Jane",
    "last_name": "Smith",
    "organization_id": "org-456"
  }'
```

**Response** (HTTP 201):
```json
{
  "id": "user-789",
  "username": "jane_smith",
  "email": "jane@example.com",
  "first_name": "Jane",
  "last_name": "Smith",
  "organization_id": "org-456",
  "roles": [],
  "is_active": true,
  "created_at": "2026-01-23T12:00:00.000000",
  "updated_at": "2026-01-23T12:00:00.000000"
}
```

### Update User

**Endpoint**: `PUT /api/v1/users/{user_id}`

**Request**:
```bash
curl -X PUT "http://localhost:8000/api/v1/users/user-789" \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "jane.smith@example.com",
    "first_name": "Jane",
    "last_name": "Smith"
  }'
```

**Response** (HTTP 200):
```json
{
  "id": "user-789",
  "username": "jane_smith",
  "email": "jane.smith@example.com",
  "first_name": "Jane",
  "last_name": "Smith",
  "organization_id": "org-456",
  "roles": [],
  "is_active": true,
  "created_at": "2026-01-23T12:00:00.000000",
  "updated_at": "2026-01-23T12:05:00.000000"
}
```

### Get User by ID

**Endpoint**: `GET /api/v1/users/{user_id}`

**Request**:
```bash
curl -X GET "http://localhost:8000/api/v1/users/user-789" \
  -H "Authorization: Bearer <token>"
```

**Response** (HTTP 200):
```json
{
  "id": "user-789",
  "username": "jane_smith",
  "email": "jane.smith@example.com",
  "first_name": "Jane",
  "last_name": "Smith",
  "organization_id": "org-456",
  "roles": [
    {
      "id": "role-editor",
      "name": "editor",
      "description": "Can edit content"
    }
  ],
  "is_active": true,
  "created_at": "2026-01-23T12:00:00.000000",
  "updated_at": "2026-01-23T12:05:00.000000"
}
```

### Assign Role to User

**Endpoint**: `POST /api/v1/users/{user_id}/roles`

**Request**:
```bash
curl -X POST "http://localhost:8000/api/v1/users/user-789/roles" \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "role_id": "role-editor"
  }'
```

**Response** (HTTP 200):
```json
{
  "message": "Role assigned successfully",
  "user_id": "user-789",
  "role_id": "role-editor",
  "assigned_at": "2026-01-23T12:10:00.000000"
}
```

### Activate User

**Endpoint**: `PATCH /api/v1/users/{user_id}/activate`

**Request**:
```bash
curl -X PATCH "http://localhost:8000/api/v1/users/user-789/activate" \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json"
```

**Response** (HTTP 200):
```json
{
  "id": "user-789",
  "is_active": true,
  "message": "User activated successfully"
}
```

### Deactivate User

**Endpoint**: `PATCH /api/v1/users/{user_id}/deactivate`

**Request**:
```bash
curl -X PATCH "http://localhost:8000/api/v1/users/user-789/deactivate" \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json"
```

**Response** (HTTP 200):
```json
{
  "id": "user-789",
  "is_active": false,
  "message": "User deactivated successfully"
}
```

### Create Role

**Endpoint**: `POST /api/v1/roles`

**Request**:
```bash
curl -X POST "http://localhost:8000/api/v1/roles" \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "content_manager",
    "description": "Can manage all content",
    "organization_id": "org-456"
  }'
```

**Response** (HTTP 201):
```json
{
  "id": "role-content-manager",
  "name": "content_manager",
  "description": "Can manage all content",
  "organization_id": "org-456",
  "permissions": [],
  "created_at": "2026-01-23T12:00:00.000000",
  "updated_at": "2026-01-23T12:00:00.000000"
}
```

### Assign Permission to Role

**Endpoint**: `POST /api/v1/roles/{role_id}/permissions`

**Request**:
```bash
curl -X POST "http://localhost:8000/api/v1/roles/role-editor/permissions" \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "permission_id": "perm-content-write"
  }'
```

**Response** (HTTP 200):
```json
{
  "message": "Permission assigned successfully",
  "role_id": "role-editor",
  "permission_id": "perm-content-write",
  "assigned_at": "2026-01-23T12:15:00.000000"
}
```

### Create Organization

**Endpoint**: `POST /api/v1/organizations`

**Request**:
```bash
curl -X POST "http://localhost:8000/api/v1/organizations" \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Tech Company Inc",
    "slug": "tech-company",
    "description": "Leading technology company"
  }'
```

**Response** (HTTP 201):
```json
{
  "id": "org-999",
  "name": "Tech Company Inc",
  "slug": "tech-company",
  "description": "Leading technology company",
  "created_at": "2026-01-23T12:00:00.000000",
  "updated_at": "2026-01-23T12:00:00.000000"
}
```

### Get Audit Logs

**Endpoint**: `GET /api/v1/audit/logs`

**Request with Filters**:
```bash
curl -X GET "http://localhost:8000/api/v1/audit/logs?action=user_login&user_id=user-123&start_date=2026-01-20&end_date=2026-01-24" \
  -H "Authorization: Bearer <token>"
```

**Response** (HTTP 200):
```json
{
  "items": [
    {
      "id": "audit-001",
      "action": "user_login",
      "user_id": "user-123",
      "organization_id": "org-456",
      "resource_type": "user",
      "resource_id": "user-123",
      "changes": {
        "last_login": "2026-01-23T12:00:00.000000"
      },
      "ip_address": "192.168.1.100",
      "timestamp": "2026-01-23T12:00:00.000000"
    }
  ],
  "total": 5,
  "page": 1,
  "size": 20,
  "total_pages": 1
}
```

## Pagination

List endpoints support pagination with query parameters:

```
GET /api/v1/users?page=1&size=20&search=john&sort_by=created_at&sort_order=desc
```

Parameters:
- `page`: Page number (default: 1)
- `size`: Items per page (default: 20, max: 100)
- `search`: Search query (searches username, email, first_name, last_name)
- `sort_by`: Field to sort by (e.g., created_at, username, email)
- `sort_order`: `asc` (ascending) or `desc` (descending, default)

Response format:
```json
{
  "items": [
    {
      "id": "user-123",
      "username": "john_doe",
      "email": "john@example.com",
      "first_name": "John",
      "last_name": "Doe",
      "organization_id": "org-456",
      "is_active": true,
      "roles": [],
      "created_at": "2026-01-20T10:00:00.000000",
      "updated_at": "2026-01-23T11:30:00.000000"
    }
  ],
  "total": 100,
  "page": 1,
  "size": 20,
  "total_pages": 5
}
```

## Security Features

- **JWT Authentication**: Secure token-based authentication
- **Password Hashing**: bcrypt with configurable rounds
- **Account Locking**: Automatic lockout after failed login attempts
- **Token Blacklisting**: Logout invalidates tokens
- **Rate Limiting**: Protection against brute force attacks
- **CORS Configuration**: Restricted to configured origins
- **SQL Injection Prevention**: Parameterized queries with SQLAlchemy
- **XSS Protection**: Input validation and output encoding
- **HTTPS Only**: Cookies marked as secure in production

## Code Generation

The OpenAPI schema (`openapi.json`) can be used to generate client libraries:

### Python Client
```bash
openapi-generator-cli generate \
  -i docs/openapi.json \
  -g python \
  -o client/python
```

### TypeScript/JavaScript Client
```bash
openapi-generator-cli generate \
  -i docs/openapi.json \
  -g typescript-axios \
  -o client/typescript
```

### Java Client
```bash
openapi-generator-cli generate \
  -i docs/openapi.json \
  -g java \
  -o client/java
```

## Development

### Running the Service
```bash
cd services/user-management
uvicorn main:app --reload --port 8000
```

### Regenerating OpenAPI Schema
```bash
cd services/user-management
python scripts/generate_openapi_schema.py
```

### Testing APIs
Use the Swagger UI at `http://localhost:8000/docs` for interactive testing, or use tools like:
- **curl**: Command-line HTTP client
- **Postman**: GUI HTTP client
- **httpie**: User-friendly CLI HTTP client
- **pytest**: Automated API testing

## Client Integration Examples

### Python Client

```python
import requests
from typing import Optional

class UserManagementClient:
    def __init__(self, base_url: str, username: str, password: str):
        self.base_url = base_url
        self.token = None
        self.login(username, password)

    def login(self, username: str, password: str):
        """Authenticate and obtain access token."""
        response = requests.post(
            f"{self.base_url}/api/v1/auth/login",
            json={"username": username, "password": password}
        )
        response.raise_for_status()
        self.token = response.json()["access_token"]

    def get_users(self, page: int = 1, size: int = 20) -> dict:
        """List users with pagination."""
        headers = {"Authorization": f"Bearer {self.token}"}
        response = requests.get(
            f"{self.base_url}/api/v1/users",
            params={"page": page, "size": size},
            headers=headers
        )
        response.raise_for_status()
        return response.json()

    def create_user(self, username: str, email: str, password: str) -> dict:
        """Create new user."""
        headers = {"Authorization": f"Bearer {self.token}"}
        response = requests.post(
            f"{self.base_url}/api/v1/users",
            json={
                "username": username,
                "email": email,
                "password": password
            },
            headers=headers
        )
        response.raise_for_status()
        return response.json()

# Usage
client = UserManagementClient(
    "http://localhost:8000",
    "admin",
    "password"
)
users = client.get_users()
```

### JavaScript/TypeScript Client

```typescript
class UserManagementClient {
  private baseUrl: string;
  private accessToken: string | null = null;

  constructor(baseUrl: string) {
    this.baseUrl = baseUrl;
  }

  async login(username: string, password: string): Promise<void> {
    const response = await fetch(
      `${this.baseUrl}/api/v1/auth/login`,
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ username, password })
      }
    );

    if (!response.ok) {
      throw new Error(`Login failed: ${response.statusText}`);
    }

    const data = await response.json();
    this.accessToken = data.access_token;
  }

  async getUsers(page: number = 1, size: number = 20): Promise<any> {
    const response = await fetch(
      `${this.baseUrl}/api/v1/users?page=${page}&size=${size}`,
      {
        method: 'GET',
        headers: {
          'Authorization': `Bearer ${this.accessToken}`,
          'Content-Type': 'application/json'
        }
      }
    );

    if (!response.ok) {
      throw new Error(`Request failed: ${response.statusText}`);
    }

    return response.json();
  }

  async createUser(
    username: string,
    email: string,
    password: string
  ): Promise<any> {
    const response = await fetch(
      `${this.baseUrl}/api/v1/users`,
      {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${this.accessToken}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({ username, email, password })
      }
    );

    if (!response.ok) {
      throw new Error(`Create user failed: ${response.statusText}`);
    }

    return response.json();
  }
}

// Usage
const client = new UserManagementClient('http://localhost:8000');
await client.login('admin', 'password');
const users = await client.getUsers();
```

## Testing APIs

### Using curl

```bash
# Set variables
API_URL="http://localhost:8000"
USERNAME="admin"
PASSWORD="password"

# 1. Login
TOKEN=$(curl -s -X POST "$API_URL/api/v1/auth/login" \
  -H "Content-Type: application/json" \
  -d "{\"username\":\"$USERNAME\",\"password\":\"$PASSWORD\"}" \
  | jq -r '.access_token')

echo "Access Token: $TOKEN"

# 2. List users
curl -X GET "$API_URL/api/v1/users" \
  -H "Authorization: Bearer $TOKEN"

# 3. Get specific user
curl -X GET "$API_URL/api/v1/users/user-123" \
  -H "Authorization: Bearer $TOKEN"
```

### Using Postman

1. Import OpenAPI schema:
   - Open Postman
   - Click "Import" button
   - Select "Link" tab
   - Paste: `http://localhost:8000/openapi.json`
   - Click "Import"

2. Set up authentication:
   - Create variable: `base_url = http://localhost:8000`
   - Create variable: `access_token` (leave blank)
   - In "Pre-request Script" of Login request:
     ```javascript
     pm.environment.set("access_token", pm.response.json().access_token);
     ```

3. Use token in requests:
   - Set Authorization header to: `Bearer {{access_token}}`

### Using Python pytest

```python
import pytest
import requests

@pytest.fixture
def api_client():
    """Fixture for API client with authentication."""
    client = requests.Session()
    response = client.post(
        "http://localhost:8000/api/v1/auth/login",
        json={"username": "admin", "password": "password"}
    )
    token = response.json()["access_token"]
    client.headers.update({"Authorization": f"Bearer {token}"})
    return client

def test_list_users(api_client):
    """Test listing users."""
    response = api_client.get("http://localhost:8000/api/v1/users")
    assert response.status_code == 200
    data = response.json()
    assert "items" in data
    assert "total" in data

def test_create_user(api_client):
    """Test creating new user."""
    response = api_client.post(
        "http://localhost:8000/api/v1/users",
        json={
            "username": "testuser",
            "email": "test@example.com",
            "password": "TestPass123!"
        }
    )
    assert response.status_code == 201
    data = response.json()
    assert data["username"] == "testuser"
```

## Support

For API questions or issues:

1. **Interactive Documentation**: `http://localhost:8000/docs` (Swagger UI)
2. **Alternative Documentation**: `http://localhost:8000/redoc` (ReDoc)
3. **OpenAPI Schema**: `/services/user-management/docs/openapi.json`
4. **Troubleshooting Guide**: `/services/user-management/docs/TROUBLESHOOTING.md`
5. **Security Guide**: `/services/user-management/docs/SECURITY.md`
6. **Exception Reference**: `/services/user-management/docs/EXCEPTION_HANDLING.md`
7. **Service README**: `/services/user-management/README.md`
8. **GitHub Issues**: Submit issues with correlation IDs from error responses

### Common Issues

See [TROUBLESHOOTING.md](./TROUBLESHOOTING.md) for solutions to:
- 401 Unauthorized errors
- 403 Forbidden errors
- 404 Not Found errors
- Rate limiting issues
- Database connection problems

## Version History

- **v0.1.0** (Current - 2026-01-23):
  - Full CRUD operations for users, roles, organizations
  - JWT authentication with access and refresh tokens
  - Role-based access control (RBAC)
  - Audit logging for all operations
  - Rate limiting and account lockout protection
  - Multi-tenant support with organization isolation
  - Read-write database split support
  - Comprehensive error handling with correlation IDs
  - RESTful API with comprehensive documentation

### Migration Guides

- [Data Migration Strategy](./DATA_MIGRATION_STRATEGY.md)
- [Default Organization Strategy](./DEFAULT_ORG_STRATEGY.md)
- [Read-Write Split Configuration](./READ_WRITE_SPLIT.md)
