---
title: FCDS 服务认证集成
category: authentication
tags: [authentication, service-integration]
last_updated: 2026-01-27
status: current
review_cycle: quarterly
---

# FCDS 服务认证集成

> **说明**：本文档整合了所有服务的认证集成指南

## 目录

- [fcds-diagnosis](#fcds-diagnosis)
- [fcds-alarm-fusion](#fcds-alarm-fusion)
- [fcds-decision](#fcds-decision)
- [fcds-situation](#fcds-situation)

---

## fcds-diagnosis


# Authentication Integration Guide for fcds/diagnosis

## 1. Add JWT configuration to config.py

```python
# services/fcds/diagnosis/config.py
from pydantic import Field

class ServiceSettings(BaseSettings):
    # ... existing fields ...

    # JWT Authentication
    jwt_secret_key: str = Field(
        default="dev-secret-key-change-in-production",
        env="JWT_SECRET_KEY",
        description="JWT secret key for token verification"
    )
```

## 2. Update main.py imports

```python
# services/fcds/diagnosis/main.py
from shared.auth import (
    get_current_user_with_org,
    require_permission,
    TokenData,
)
from shared.auth.integration_template import setup_service_auth
```

## 3. Initialize authentication in lifespan

```python
@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    settings = get_settings()

    # Initialize authentication
    setup_service_auth(
        app,
        jwt_secret_key=settings.jwt_secret_key,
        service_name="fcds-diagnosis"
    )

    # ... rest of initialization ...
    yield
    # ... cleanup ...
```

## 4. Add authentication to API routes

### For read operations:
```python
@app.get("/api/v1/resource")
async def get_resources(
    current_user: TokenData = Depends(get_current_user_with_org)
):
    # Use organization_id for multi-tenant filtering
    resources = await repository.get_all(
        organization_id=current_user.organization_id
    )
    return resources
```

### For write operations:
```python
@app.post("/api/v1/resource")
async def create_resource(
    data: ResourceCreate,
    current_user: TokenData = Depends(require_permission("execute:diagnosis"))
):
    resource = await repository.create(
        data,
        organization_id=current_user.organization_id
    )
    return resource
```

### For admin operations:
```python
@app.delete("/api/v1/resource/{id}")
async def delete_resource(
    id: str,
    current_user: TokenData = Depends(require_permission("admin"))
):
    await repository.delete(id, current_user.organization_id)
    return {"status": "deleted"}
```

## 5. Service-specific permissions

Recommended permissions for this service:
- read:diagnosis
- execute:diagnosis
- admin

## 6. Test authentication

```bash
# Test unauthenticated access is rejected
curl -X GET http://localhost:PORT/api/v1/resource
# Should return 401 Unauthorized

# Test authenticated access
TOKEN="your-jwt-token"
curl -X GET http://localhost:PORT/api/v1/resource \
  -H "Authorization: Bearer $TOKEN"
# Should return 200 OK with data

# Test permission-based access
curl -X POST http://localhost:PORT/api/v1/resource \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"data": "..."}'
# Should return 200 OK if user has required permission
```

## 7. Update environment variables

```bash
# .env
JWT_SECRET_KEY=your-production-secret-key-here  # MUST be same across all services
```

## 8. Verify multi-tenant isolation

Ensure all database queries include organization_id filtering:
```python
# Good - multi-tenant filtering
data = await repository.get_all(organization_id=current_user.organization_id)

# Bad - no filtering (security risk!)
data = await repository.get_all()
```


---

## fcds-alarm-fusion


# Authentication Integration Guide for fcds/alarm-fusion

## 1. Add JWT configuration to config.py

```python
# services/fcds/alarm-fusion/config.py
from pydantic import Field

class ServiceSettings(BaseSettings):
    # ... existing fields ...

    # JWT Authentication
    jwt_secret_key: str = Field(
        default="dev-secret-key-change-in-production",
        env="JWT_SECRET_KEY",
        description="JWT secret key for token verification"
    )
```

## 2. Update main.py imports

```python
# services/fcds/alarm-fusion/main.py
from shared.auth import (
    get_current_user_with_org,
    require_permission,
    TokenData,
)
from shared.auth.integration_template import setup_service_auth
```

## 3. Initialize authentication in lifespan

```python
@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    settings = get_settings()

    # Initialize authentication
    setup_service_auth(
        app,
        jwt_secret_key=settings.jwt_secret_key,
        service_name="fcds-alarm-fusion"
    )

    # ... rest of initialization ...
    yield
    # ... cleanup ...
```

## 4. Add authentication to API routes

### For read operations:
```python
@app.get("/api/v1/resource")
async def get_resources(
    current_user: TokenData = Depends(get_current_user_with_org)
):
    # Use organization_id for multi-tenant filtering
    resources = await repository.get_all(
        organization_id=current_user.organization_id
    )
    return resources
```

### For write operations:
```python
@app.post("/api/v1/resource")
async def create_resource(
    data: ResourceCreate,
    current_user: TokenData = Depends(require_permission("write:alarms"))
):
    resource = await repository.create(
        data,
        organization_id=current_user.organization_id
    )
    return resource
```

### For admin operations:
```python
@app.delete("/api/v1/resource/{id}")
async def delete_resource(
    id: str,
    current_user: TokenData = Depends(require_permission("admin"))
):
    await repository.delete(id, current_user.organization_id)
    return {"status": "deleted"}
```

## 5. Service-specific permissions

Recommended permissions for this service:
- read:alarms
- write:alarms
- admin

## 6. Test authentication

```bash
# Test unauthenticated access is rejected
curl -X GET http://localhost:PORT/api/v1/resource
# Should return 401 Unauthorized

# Test authenticated access
TOKEN="your-jwt-token"
curl -X GET http://localhost:PORT/api/v1/resource \
  -H "Authorization: Bearer $TOKEN"
# Should return 200 OK with data

# Test permission-based access
curl -X POST http://localhost:PORT/api/v1/resource \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"data": "..."}'
# Should return 200 OK if user has required permission
```

## 7. Update environment variables

```bash
# .env
JWT_SECRET_KEY=your-production-secret-key-here  # MUST be same across all services
```

## 8. Verify multi-tenant isolation

Ensure all database queries include organization_id filtering:
```python
# Good - multi-tenant filtering
data = await repository.get_all(organization_id=current_user.organization_id)

# Bad - no filtering (security risk!)
data = await repository.get_all()
```


---

## fcds-decision


# Authentication Integration Guide for fcds/decision

## 1. Add JWT configuration to config.py

```python
# services/fcds/decision/config.py
from pydantic import Field

class ServiceSettings(BaseSettings):
    # ... existing fields ...

    # JWT Authentication
    jwt_secret_key: str = Field(
        default="dev-secret-key-change-in-production",
        env="JWT_SECRET_KEY",
        description="JWT secret key for token verification"
    )
```

## 2. Update main.py imports

```python
# services/fcds/decision/main.py
from shared.auth import (
    get_current_user_with_org,
    require_permission,
    TokenData,
)
from shared.auth.integration_template import setup_service_auth
```

## 3. Initialize authentication in lifespan

```python
@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    settings = get_settings()

    # Initialize authentication
    setup_service_auth(
        app,
        jwt_secret_key=settings.jwt_secret_key,
        service_name="fcds-decision"
    )

    # ... rest of initialization ...
    yield
    # ... cleanup ...
```

## 4. Add authentication to API routes

### For read operations:
```python
@app.get("/api/v1/resource")
async def get_resources(
    current_user: TokenData = Depends(get_current_user_with_org)
):
    # Use organization_id for multi-tenant filtering
    resources = await repository.get_all(
        organization_id=current_user.organization_id
    )
    return resources
```

### For write operations:
```python
@app.post("/api/v1/resource")
async def create_resource(
    data: ResourceCreate,
    current_user: TokenData = Depends(require_permission("execute:decisions"))
):
    resource = await repository.create(
        data,
        organization_id=current_user.organization_id
    )
    return resource
```

### For admin operations:
```python
@app.delete("/api/v1/resource/{id}")
async def delete_resource(
    id: str,
    current_user: TokenData = Depends(require_permission("admin"))
):
    await repository.delete(id, current_user.organization_id)
    return {"status": "deleted"}
```

## 5. Service-specific permissions

Recommended permissions for this service:
- read:decisions
- execute:decisions
- admin

## 6. Test authentication

```bash
# Test unauthenticated access is rejected
curl -X GET http://localhost:PORT/api/v1/resource
# Should return 401 Unauthorized

# Test authenticated access
TOKEN="your-jwt-token"
curl -X GET http://localhost:PORT/api/v1/resource \
  -H "Authorization: Bearer $TOKEN"
# Should return 200 OK with data

# Test permission-based access
curl -X POST http://localhost:PORT/api/v1/resource \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"data": "..."}'
# Should return 200 OK if user has required permission
```

## 7. Update environment variables

```bash
# .env
JWT_SECRET_KEY=your-production-secret-key-here  # MUST be same across all services
```

## 8. Verify multi-tenant isolation

Ensure all database queries include organization_id filtering:
```python
# Good - multi-tenant filtering
data = await repository.get_all(organization_id=current_user.organization_id)

# Bad - no filtering (security risk!)
data = await repository.get_all()
```


---

## fcds-situation


# Authentication Integration Guide for fcds/situation

## 1. Add JWT configuration to config.py

```python
# services/fcds/situation/config.py
from pydantic import Field

class ServiceSettings(BaseSettings):
    # ... existing fields ...

    # JWT Authentication
    jwt_secret_key: str = Field(
        default="dev-secret-key-change-in-production",
        env="JWT_SECRET_KEY",
        description="JWT secret key for token verification"
    )
```

## 2. Update main.py imports

```python
# services/fcds/situation/main.py
from shared.auth import (
    get_current_user_with_org,
    require_permission,
    TokenData,
)
from shared.auth.integration_template import setup_service_auth
```

## 3. Initialize authentication in lifespan

```python
@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    settings = get_settings()

    # Initialize authentication
    setup_service_auth(
        app,
        jwt_secret_key=settings.jwt_secret_key,
        service_name="fcds-situation"
    )

    # ... rest of initialization ...
    yield
    # ... cleanup ...
```

## 4. Add authentication to API routes

### For read operations:
```python
@app.get("/api/v1/resource")
async def get_resources(
    current_user: TokenData = Depends(get_current_user_with_org)
):
    # Use organization_id for multi-tenant filtering
    resources = await repository.get_all(
        organization_id=current_user.organization_id
    )
    return resources
```

### For write operations:
```python
@app.post("/api/v1/resource")
async def create_resource(
    data: ResourceCreate,
    current_user: TokenData = Depends(require_permission("admin"))
):
    resource = await repository.create(
        data,
        organization_id=current_user.organization_id
    )
    return resource
```

### For admin operations:
```python
@app.delete("/api/v1/resource/{id}")
async def delete_resource(
    id: str,
    current_user: TokenData = Depends(require_permission("admin"))
):
    await repository.delete(id, current_user.organization_id)
    return {"status": "deleted"}
```

## 5. Service-specific permissions

Recommended permissions for this service:
- read:situation
- admin

## 6. Test authentication

```bash
# Test unauthenticated access is rejected
curl -X GET http://localhost:PORT/api/v1/resource
# Should return 401 Unauthorized

# Test authenticated access
TOKEN="your-jwt-token"
curl -X GET http://localhost:PORT/api/v1/resource \
  -H "Authorization: Bearer $TOKEN"
# Should return 200 OK with data

# Test permission-based access
curl -X POST http://localhost:PORT/api/v1/resource \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"data": "..."}'
# Should return 200 OK if user has required permission
```

## 7. Update environment variables

```bash
# .env
JWT_SECRET_KEY=your-production-secret-key-here  # MUST be same across all services
```

## 8. Verify multi-tenant isolation

Ensure all database queries include organization_id filtering:
```python
# Good - multi-tenant filtering
data = await repository.get_all(organization_id=current_user.organization_id)

# Bad - no filtering (security risk!)
data = await repository.get_all()
```


---

