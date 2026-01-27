---
title: GMCP 服务认证集成
category: authentication
tags: [authentication, service-integration]
last_updated: 2026-01-27
status: current
review_cycle: quarterly
---

# GMCP 服务认证集成

> **说明**：本文档整合了所有服务的认证集成指南

## 目录

- [gmcp-data-ingestion](#gmcp-data-ingestion)
- [gmcp-time-series](#gmcp-time-series)
- [gmcp-nlp](#gmcp-nlp)
- [gmcp-topology](#gmcp-topology)
- [gmcp-vision](#gmcp-vision)
- [gmcp-knowledge](#gmcp-knowledge)
- [gmcp-digital-twin](#gmcp-digital-twin)
- [gmcp-consistency](#gmcp-consistency)

---

## gmcp-data-ingestion


# Authentication Integration Guide for gmcp/data-ingestion

## 1. Add JWT configuration to config.py

```python
# services/gmcp/data-ingestion/config.py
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
# services/gmcp/data-ingestion/main.py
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
        service_name="gmcp-data-ingestion"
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
    current_user: TokenData = Depends(require_permission("write:sources"))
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
- read:sources
- write:sources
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

## gmcp-time-series


# Authentication Integration Guide for gmcp/time-series

## 1. Add JWT configuration to config.py

```python
# services/gmcp/time-series/config.py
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
# services/gmcp/time-series/main.py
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
        service_name="gmcp-time-series"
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
    current_user: TokenData = Depends(require_permission("write:timeseries"))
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
- read:timeseries
- write:timeseries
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

## gmcp-nlp


# Authentication Integration Guide for gmcp/nlp

## 1. Add JWT configuration to config.py

```python
# services/gmcp/nlp/config.py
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
# services/gmcp/nlp/main.py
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
        service_name="gmcp-nlp"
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
    current_user: TokenData = Depends(require_permission("write:nlp"))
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
- read:nlp
- write:nlp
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

## gmcp-topology


# Authentication Integration Guide for gmcp/topology

## 1. Add JWT configuration to config.py

```python
# services/gmcp/topology/config.py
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
# services/gmcp/topology/main.py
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
        service_name="gmcp-topology"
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
    current_user: TokenData = Depends(require_permission("write:topology"))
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
- read:topology
- write:topology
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

## gmcp-vision


# Authentication Integration Guide for gmcp/vision

## 1. Add JWT configuration to config.py

```python
# services/gmcp/vision/config.py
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
# services/gmcp/vision/main.py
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
        service_name="gmcp-vision"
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
    current_user: TokenData = Depends(require_permission("write:vision"))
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
- read:vision
- write:vision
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

## gmcp-knowledge


# Authentication Integration Guide for gmcp/knowledge

## 1. Add JWT configuration to config.py

```python
# services/gmcp/knowledge/config.py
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
# services/gmcp/knowledge/main.py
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
        service_name="gmcp-knowledge"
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
    current_user: TokenData = Depends(require_permission("write:knowledge"))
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
- read:knowledge
- write:knowledge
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

## gmcp-digital-twin


# Authentication Integration Guide for gmcp/digital-twin

## 1. Add JWT configuration to config.py

```python
# services/gmcp/digital-twin/config.py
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
# services/gmcp/digital-twin/main.py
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
        service_name="gmcp-digital-twin"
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
    current_user: TokenData = Depends(require_permission("write:digital_twin"))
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
- read:digital_twin
- write:digital_twin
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

## gmcp-consistency


# Authentication Integration Guide for gmcp/consistency

## 1. Add JWT configuration to config.py

```python
# services/gmcp/consistency/config.py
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
# services/gmcp/consistency/main.py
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
        service_name="gmcp-consistency"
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
    current_user: TokenData = Depends(require_permission("write:consistency"))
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
- read:consistency
- write:consistency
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

