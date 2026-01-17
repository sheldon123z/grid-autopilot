# User Management Service - Quick Start Guide

## Installation & Setup (5 minutes)

### 1. Install Dependencies
```bash
cd services/user-management
pip install -r requirements.txt
```

### 2. Configure Database
```bash
# Create .env file
cat > .env << 'ENVEOF'
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/grid_autopilot
JWT_SECRET_KEY=change-this-to-a-secure-random-32-byte-key-in-production
DEBUG=True
ENVEOF
```

### 3. Run Migrations
```bash
# Apply database migrations
alembic upgrade head
```

### 4. Start Service
```bash
# Start the FastAPI server
python main.py

# Service will be available at:
# - API: http://localhost:8001
# - Docs: http://localhost:8001/docs
```

## Testing the API (2 minutes)

### Health Check
```bash
curl http://localhost:8001/health
```

### Create Initial Organization & User
```bash
# This will be done through migrations or seed script
# For now, you can use the API documentation at /docs
```

### Login
```bash
curl -X POST http://localhost:8001/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "username": "admin",
    "password": "Admin123!"
  }'
```

Response:
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "expires_in": 1800,
  "user": {
    "id": "uuid",
    "username": "admin",
    "email": "admin@example.com",
    "roles": ["admin"],
    "permissions": ["*:*"]
  }
}
```

### Use JWT Token
```bash
# Save token
export TOKEN="your-access-token-here"

# Get users
curl -X GET http://localhost:8001/api/v1/users \
  -H "Authorization: Bearer $TOKEN"
```

## Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=. --cov-report=html

# Open coverage report
open htmlcov/index.html
```

## API Documentation

Visit http://localhost:8001/docs for interactive API documentation (Swagger UI).

## Common Operations

### Create User
```bash
curl -X POST http://localhost:8001/api/v1/users \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "username": "newuser",
    "email": "newuser@example.com",
    "password": "SecurePass123!",
    "full_name": "New User",
    "organization_id": 1,
    "role_ids": [1]
  }'
```

### Create Role
```bash
curl -X POST http://localhost:8001/api/v1/roles \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Operator",
    "slug": "operator",
    "description": "System operator",
    "organization_id": 1,
    "permissions": {
      "users": ["read"],
      "data": ["read", "write"]
    }
  }'
```

### Get Audit Logs
```bash
curl -X GET "http://localhost:8001/api/v1/audit/logs?page=1&size=20" \
  -H "Authorization: Bearer $TOKEN"
```

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| DATABASE_URL | - | PostgreSQL connection string |
| JWT_SECRET_KEY | - | Secret key for JWT signing (32+ bytes) |
| JWT_ACCESS_TOKEN_EXPIRE_MINUTES | 30 | Access token lifetime |
| JWT_REFRESH_TOKEN_EXPIRE_DAYS | 7 | Refresh token lifetime |
| MAX_LOGIN_ATTEMPTS | 5 | Max failed login attempts before lockout |
| ACCOUNT_LOCKOUT_MINUTES | 30 | Account lockout duration |
| CORS_ORIGINS | ["http://localhost:3000"] | Allowed CORS origins |
| DEBUG | False | Enable debug mode |

## Troubleshooting

### Database Connection Error
```bash
# Check PostgreSQL is running
pg_isready

# Verify connection string
psql "postgresql://postgres:postgres@localhost:5432/grid_autopilot"
```

### Import Errors
```bash
# Ensure you're in the correct directory
cd services/user-management

# Check Python path
python -c "import sys; print(sys.path)"
```

### JWT Token Errors
- Ensure JWT_SECRET_KEY is set
- Check token hasn't expired (30 min default)
- Verify Authorization header format: "Bearer {token}"

## Next Steps

1. ✅ Backend is complete and running
2. 🔲 Create seed data (initial admin user, roles, permissions)
3. 🔲 Implement frontend (React + authStore)
4. 🔲 Connect frontend to backend
5. 🔲 Deploy to production

## Support

- API Documentation: http://localhost:8001/docs
- Implementation Details: See IMPLEMENTATION_COMPLETE.md
- Design Document: See openspec/changes/add-user-management-system/design.md
