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

### Obtaining a Token

```bash
curl -X POST "http://localhost:8000/api/v1/auth/login" \
  -H "Content-Type: application/json" \
  -d '{
    "username": "admin",
    "password": "your_password",
    "organization_slug": "your-org"
  }'
```

Response:
```json
{
  "access_token": "eyJ0eXAiOiJKV1QiLCJhbGc...",
  "refresh_token": "eyJ0eXAiOiJKV1QiLCJhbGc...",
  "token_type": "Bearer",
  "expires_in": 3600,
  "user": {
    "id": "user-123",
    "username": "admin",
    "email": "admin@example.com",
    ...
  }
}
```

### Using the Token

Include the access token in the `Authorization` header:

```bash
curl -X GET "http://localhost:8000/api/v1/users" \
  -H "Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGc..."
```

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

All errors follow a consistent format:

```json
{
  "detail": "Error message description",
  "status_code": 400
}
```

Common HTTP status codes:
- `200`: Success
- `201`: Created
- `400`: Bad Request (validation error)
- `401`: Unauthorized (authentication required)
- `403`: Forbidden (insufficient permissions)
- `404`: Not Found
- `429`: Too Many Requests (rate limit exceeded)
- `500`: Internal Server Error

## Pagination

List endpoints support pagination with query parameters:

```
GET /api/v1/users?page=1&size=20&search=john&sort_by=created_at&sort_order=desc
```

Parameters:
- `page`: Page number (default: 1)
- `size`: Items per page (default: 20, max: 100)
- `search`: Search query
- `sort_by`: Field to sort by
- `sort_order`: `asc` or `desc`

Response format:
```json
{
  "items": [...],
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

## Support

For API questions or issues:
1. Check the interactive documentation at `/docs`
2. Review the OpenAPI schema in `docs/openapi.json`
3. Refer to the service README in `services/user-management/README.md`
4. Submit issues to the project repository

## Version History

- **v0.1.0** (Current): Initial release with full CRUD operations for users, roles, organizations, and audit logs
