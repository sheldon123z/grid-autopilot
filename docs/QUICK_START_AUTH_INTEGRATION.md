# Quick Start: Authentication Integration

This guide will help you quickly integrate authentication into a Grid AutoPilot service.

## Prerequisites

- Service already exists
- User Management service is running
- You have a JWT secret key

## 5-Minute Integration

### 1. Add JWT Config (30 seconds)

```python
# services/YOUR_CATEGORY/YOUR_SERVICE/config.py

from pydantic import Field

class ServiceSettings(BaseSettings):
    # ... existing fields ...

    jwt_secret_key: str = Field(
        default="dev-secret-key-change-in-production",
        env="JWT_SECRET_KEY"
    )
```

### 2. Add Imports (30 seconds)

```python
# services/YOUR_CATEGORY/YOUR_SERVICE/main.py

from shared.auth import get_current_user_with_org, require_permission, TokenData
from shared.auth.integration_template import setup_service_auth
```

### 3. Initialize Auth (1 minute)

```python
# In the lifespan function

@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    settings = get_settings()

    # Add this
    setup_service_auth(
        app,
        jwt_secret_key=settings.jwt_secret_key,
        service_name="your-category-your-service"
    )

    # ... rest of initialization ...
    yield
```

### 4. Protect Your Routes (3 minutes)

```python
# For read operations
@app.get("/api/v1/resources")
async def list_resources(
    current_user: TokenData = Depends(get_current_user_with_org)
):
    # Add organization_id filter
    return await repository.get_all(
        organization_id=current_user.organization_id
    )

# For write operations
@app.post("/api/v1/resources")
async def create_resource(
    data: ResourceCreate,
    current_user: TokenData = Depends(require_permission("write:resources"))
):
    return await repository.create(
        data,
        organization_id=current_user.organization_id
    )

# For admin operations
@app.delete("/api/v1/resources/{id}")
async def delete_resource(
    id: str,
    current_user: TokenData = Depends(require_permission("admin"))
):
    return await repository.delete(
        id,
        organization_id=current_user.organization_id
    )
```

## Test Your Integration

### Get a Token

```bash
# Login to get token
TOKEN=$(curl -X POST http://localhost:8001/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "admin", "password": "admin123"}' \
  | jq -r '.access_token')

echo $TOKEN
```

### Test Authenticated Access

```bash
# Should succeed
curl http://localhost:YOUR_PORT/api/v1/resources \
  -H "Authorization: Bearer $TOKEN"

# Should fail (no auth)
curl http://localhost:YOUR_PORT/api/v1/resources
```

## Common Permissions

| Permission | Use Case |
|------------|----------|
| `read:*` | Read access to all resources |
| `write:*` | Write access to all resources |
| `admin` | Full administrative access |
| `*` | Wildcard - all permissions |

## Need Help?

1. **Check integration status**:
   ```bash
   python scripts/integrate_auth.py --dry-run
   ```

2. **Generate detailed guide for your service**:
   ```bash
   python scripts/integrate_auth.py --generate-guides
   # See: docs/auth_integration_guides/
   ```

3. **Run integration tests**:
   ```bash
   pytest tests/integration/test_auth_integration.py -v
   ```

4. **View full documentation**:
   - [Authentication Integration Summary](./AUTHENTICATION_INTEGRATION_SUMMARY.md)
   - [Integration Template](../shared/auth/integration_template.py)

## Done!

Your service now has:
- ✅ JWT authentication
- ✅ Multi-tenant data isolation
- ✅ Permission-based access control
- ✅ Audit logging support
