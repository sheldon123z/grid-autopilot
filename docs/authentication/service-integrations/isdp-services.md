---
title: ISDP 服务认证集成
category: authentication
tags: [authentication, service-integration]
last_updated: 2026-01-27
status: current
review_cycle: quarterly
---

# ISDP 服务认证集成

> **说明**：本文档整合了所有服务的认证集成指南

## 目录

- [isdp-llm-engine](#isdp-llm-engine)
- [isdp-task-graph](#isdp-task-graph)
- [isdp-risk-check](#isdp-risk-check)
- [isdp-ticket-gen](#isdp-ticket-gen)
- [isdp-retrieval](#isdp-retrieval)
- [isdp-scheduling](#isdp-scheduling)
- [isdp-chat](#isdp-chat)

---

## isdp-llm-engine


# Authentication Integration Guide for isdp/llm-engine

## 1. Add JWT configuration to config.py

```python
# services/isdp/llm-engine/config.py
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
# services/isdp/llm-engine/main.py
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
        service_name="isdp-llm-engine"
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
    current_user: TokenData = Depends(require_permission("write:llm"))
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
- read:llm
- write:llm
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

## isdp-task-graph


# Authentication Integration Guide for isdp/task-graph

## 1. Add JWT configuration to config.py

```python
# services/isdp/task-graph/config.py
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
# services/isdp/task-graph/main.py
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
        service_name="isdp-task-graph"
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
    current_user: TokenData = Depends(require_permission("write:tasks"))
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
- read:tasks
- write:tasks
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

## isdp-risk-check


# Authentication Integration Guide for isdp/risk-check

## 1. Add JWT configuration to config.py

```python
# services/isdp/risk-check/config.py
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
# services/isdp/risk-check/main.py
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
        service_name="isdp-risk-check"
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
    current_user: TokenData = Depends(require_permission("execute:risk"))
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
- read:risk
- execute:risk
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

## isdp-ticket-gen


# Authentication Integration Guide for isdp/ticket-gen

## 1. Add JWT configuration to config.py

```python
# services/isdp/ticket-gen/config.py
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
# services/isdp/ticket-gen/main.py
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
        service_name="isdp-ticket-gen"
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
    current_user: TokenData = Depends(require_permission("write:tickets"))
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
- read:tickets
- write:tickets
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

## isdp-retrieval


# Authentication Integration Guide for isdp/retrieval

## 1. Add JWT configuration to config.py

```python
# services/isdp/retrieval/config.py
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
# services/isdp/retrieval/main.py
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
        service_name="isdp-retrieval"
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
- read:retrieval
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

## isdp-scheduling


# Authentication Integration Guide for isdp/scheduling

## 1. Add JWT configuration to config.py

```python
# services/isdp/scheduling/config.py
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
# services/isdp/scheduling/main.py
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
        service_name="isdp-scheduling"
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
    current_user: TokenData = Depends(require_permission("write:schedules"))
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
- read:schedules
- write:schedules
- execute:schedules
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

## isdp-chat


# Authentication Integration Guide for isdp/chat

## 1. Add JWT configuration to config.py

```python
# services/isdp/chat/config.py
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
# services/isdp/chat/main.py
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
        service_name="isdp-chat"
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
    current_user: TokenData = Depends(require_permission("write:chat"))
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
- read:chat
- write:chat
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

