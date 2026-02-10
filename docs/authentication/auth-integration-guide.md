## Authentication Integration for GMCP, ISDP, and FCDS Services

**Status**: Implementation Complete - Integration Phase

This document provides a comprehensive summary of the authentication middleware integration for all Grid AutoPilot microservices.

---

## Executive Summary

Authentication and multi-tenant support has been added to the shared authentication library. The integration follows a standardized approach that ensures:

1. **JWT-based Authentication** - Stateless token-based authentication
2. **Multi-tenant Data Isolation** - Organization-level data segregation
3. **Role-Based Access Control (RBAC)** - Permission-based endpoint protection
4. **Consistent Implementation** - Same patterns across all services

### Implementation Progress

| Component | Status | Details |
|-----------|--------|---------|
| Shared Auth Library | ✅ Complete | Added `get_current_user_with_org`, `require_permission` |
| Integration Template | ✅ Complete | Standardized integration pattern |
| Integration Script | ✅ Complete | Automated integration checking and guide generation |
| Integration Guides | ✅ Complete | Per-service documentation (19 services) |
| Integration Tests | ✅ Complete | Comprehensive test suite |
| Example Implementation | ✅ Complete | gmcp/data-ingestion service integrated |
| Remaining Services | 🔄 Pending | 18 services awaiting integration |

---

## Architecture Overview

### Authentication Flow

```
┌─────────────┐
│   Client    │
└──────┬──────┘
       │ 1. Login (username + password)
       ▼
┌──────────────────┐
│ User Management  │
│    Service       │
└──────┬───────────┘
       │ 2. Returns JWT Token (includes organization_id)
       ▼
┌──────────────────┐
│     Client       │
│  (stores token)  │
└──────┬───────────┘
       │ 3. API Request + Token in Authorization header
       ▼
┌──────────────────┐
│  GMCP/ISDP/FCDS  │
│     Service      │
│                  │
│  ┌────────────┐  │
│  │   Verify   │  │ 4. Verify JWT signature
│  │    JWT     │  │
│  └─────┬──────┘  │
│        │         │
│        ▼         │
│  ┌────────────┐  │
│  │  Extract   │  │ 5. Extract user_id, organization_id, roles, permissions
│  │   Claims   │  │
│  └─────┬──────┘  │
│        │         │
│        ▼         │
│  ┌────────────┐  │
│  │   Check    │  │ 6. Verify permissions for endpoint
│  │ Permissions│  │
│  └─────┬──────┘  │
│        │         │
│        ▼         │
│  ┌────────────┐  │
│  │  Execute   │  │ 7. Filter data by organization_id
│  │  Business  │  │
│  │   Logic    │  │
│  └────────────┘  │
└──────────────────┘
```

### Multi-Tenant Data Filtering

All database queries automatically filter by `organization_id`:

```python
# BaseRepository automatically adds organization_id filter
async def get_all(self, organization_id: int | None = None):
    query = select(self.model)

    # Multi-tenant filtering
    if organization_id is not None and hasattr(self.model, "organization_id"):
        query = query.where(self.model.organization_id == organization_id)

    result = await self.session.execute(query)
    return list(result.scalars().all())
```

---

## Key Components

### 1. Enhanced JWT Authentication

**File**: `shared/auth/jwt_auth.py`

**Changes**:
- Added `organization_id` to `TokenData` model
- Updated `create_access_token()` to include `organization_id` claim
- Added `get_current_user_with_org()` dependency (validates organization context)
- Added `require_permission()` decorator for permission-based access control

**Usage**:
```python
from shared.auth import get_current_user_with_org, require_permission, TokenData

# Require authentication with organization context
@app.get("/api/v1/data")
async def get_data(current_user: TokenData = Depends(get_current_user_with_org)):
    return await repository.get_all(organization_id=current_user.organization_id)

# Require specific permission
@app.post("/api/v1/data")
async def create_data(
    data: DataCreate,
    current_user: TokenData = Depends(require_permission("write:data"))
):
    return await repository.create(data, current_user.organization_id)
```

### 2. Integration Template

**File**: `shared/auth/integration_template.py`

Provides:
- `setup_service_auth()` function for easy initialization
- Comprehensive integration checklist
- Permission naming conventions
- Best practices and examples

### 3. Integration Script

**File**: `scripts/integrate_auth.py`

Features:
- Check integration status across all services
- Generate per-service integration guides
- Automated integration validation
- Service-specific permission recommendations

**Commands**:
```bash
# Check integration status
python scripts/integrate_auth.py --dry-run

# Generate integration guides
python scripts/integrate_auth.py --generate-guides

# Check specific service
python scripts/integrate_auth.py --service gmcp/data-ingestion --dry-run
```

### 4. Integration Tests

**File**: `tests/integration/test_auth_integration.py`

Test Coverage:
- ✅ Authentication basics (valid/invalid/expired tokens)
- ✅ Multi-tenant data isolation
- ✅ Cross-organization access denial
- ✅ Permission-based access control
- ✅ Health/metrics endpoints remain public

---

## Service Integration Status

### GMCP Services (8 total)

| Service | Status | Priority | Notes |
|---------|--------|----------|-------|
| data-ingestion | ✅ **Integrated** | P0 | Reference implementation |
| time-series | 🔄 Pending | P0 | Core data service |
| vision | 🔄 Pending | P1 | Image processing |
| nlp | 🔄 Pending | P1 | Text analysis |
| topology | 🔄 Pending | P0 | Network modeling |
| consistency | 🔄 Pending | P1 | Data validation |
| knowledge | 🔄 Pending | P1 | Knowledge graph |
| digital-twin | 🔄 Pending | P2 | Visualization |

**Recommended Permissions**:
- `read:sources`, `write:sources` - Data source management
- `read:timeseries`, `write:timeseries` - Time series data
- `read:topology`, `write:topology` - Network topology
- `admin` - Administrative operations

### ISDP Services (7 total)

| Service | Status | Priority | Notes |
|---------|--------|----------|-------|
| chat | 🔄 Pending | P0 | User-facing chat |
| llm-engine | 🔄 Pending | P0 | LLM processing |
| retrieval | 🔄 Pending | P1 | Knowledge retrieval |
| scheduling | 🔄 Pending | P0 | Operation scheduling |
| risk-check | 🔄 Pending | P0 | Safety validation |
| ticket-gen | 🔄 Pending | P1 | Ticket generation |
| task-graph | 🔄 Pending | P1 | Task orchestration |

**Recommended Permissions**:
- `read:chat`, `write:chat` - Chat operations
- `read:schedules`, `write:schedules`, `execute:schedules` - Schedule management
- `read:risk`, `execute:risk` - Risk assessment
- `admin` - Administrative operations

### FCDS Services (4 total)

| Service | Status | Priority | Notes |
|---------|--------|----------|-------|
| alarm-fusion | 🔄 Pending | P0 | Alarm processing |
| diagnosis | 🔄 Pending | P0 | Fault diagnosis |
| decision | 🔄 Pending | P0 | Decision support |
| situation | 🔄 Pending | P1 | Situation awareness |

**Recommended Permissions**:
- `read:alarms`, `write:alarms` - Alarm management
- `read:diagnosis`, `execute:diagnosis` - Diagnosis operations
- `read:decisions`, `execute:decisions` - Decision execution
- `admin` - Administrative operations

---

## Integration Steps

For each service, follow these steps:

### Step 1: Add JWT Configuration

```python
# services/{category}/{service}/config.py
from pydantic import Field, BaseSettings

class ServiceSettings(BaseSettings):
    # Existing fields...

    # JWT Authentication
    jwt_secret_key: str = Field(
        default="dev-secret-key-change-in-production",
        env="JWT_SECRET_KEY"
    )
```

### Step 2: Initialize Authentication

```python
# services/{category}/{service}/main.py
from shared.auth.integration_template import setup_service_auth

@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    settings = get_settings()

    # Initialize authentication
    setup_service_auth(
        app,
        jwt_secret_key=settings.jwt_secret_key,
        service_name="category-service"
    )

    yield
```

### Step 3: Add Authentication to Routes

```python
from shared.auth import get_current_user_with_org, require_permission, TokenData

# Read operations - require authentication
@app.get("/api/v1/resources")
async def list_resources(
    current_user: TokenData = Depends(get_current_user_with_org)
):
    return await repository.get_all(organization_id=current_user.organization_id)

# Write operations - require permission
@app.post("/api/v1/resources")
async def create_resource(
    data: ResourceCreate,
    current_user: TokenData = Depends(require_permission("write:resources"))
):
    return await repository.create(data, current_user.organization_id)

# Admin operations - require admin permission
@app.delete("/api/v1/resources/{id}")
async def delete_resource(
    id: str,
    current_user: TokenData = Depends(require_permission("admin"))
):
    return await repository.delete(id, current_user.organization_id)
```

### Step 4: Test Integration

```bash
# Run integration tests
pytest tests/integration/test_auth_integration.py -k "service_name" -v

# Manual testing
# 1. Test unauthenticated access (should fail)
curl http://localhost:PORT/api/v1/resources

# 2. Get a token from user-management service
TOKEN=$(curl -X POST http://localhost:8001/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "admin", "password": "admin123"}' \
  | jq -r '.access_token')

# 3. Test authenticated access (should succeed)
curl http://localhost:PORT/api/v1/resources \
  -H "Authorization: Bearer $TOKEN"

# 4. Test cross-organization access (should fail)
# Use token from different organization
```

---

## Security Considerations

### 1. JWT Secret Key

⚠️ **CRITICAL**: All services MUST use the same JWT secret key.

```bash
# .env (same across all services)
JWT_SECRET_KEY=production-secret-key-at-least-32-characters

# Kubernetes Secret
kubectl create secret generic jwt-secret \
  --from-literal=JWT_SECRET_KEY=production-secret-key
```

### 2. Multi-Tenant Isolation

✅ **ALWAYS** filter by `organization_id`:

```python
# Good - secure
data = await repository.get_all(organization_id=current_user.organization_id)

# Bad - SECURITY RISK!
data = await repository.get_all()  # Returns data from all organizations
```

### 3. Permission Checks

✅ **Use** `require_permission()` for sensitive operations:

```python
# Good - permission-protected
@app.delete("/api/v1/resources/{id}")
async def delete_resource(
    id: str,
    current_user: TokenData = Depends(require_permission("admin"))
):
    # Only admins can delete
    pass

# Bad - no permission check
@app.delete("/api/v1/resources/{id}")
async def delete_resource(
    id: str,
    current_user: TokenData = Depends(get_current_user_with_org)
):
    # Any authenticated user can delete!
    pass
```

### 4. Audit Logging

✅ **Always** log security-sensitive operations:

```python
from telemetry import add_span_attribute, add_span_event

@app.post("/api/v1/critical-operation")
async def critical_operation(
    current_user: TokenData = Depends(require_permission("admin"))
):
    # Add audit context
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))
    add_span_event("critical_operation_executed")

    # Perform operation
    pass
```

---

## Testing Strategy

### Unit Tests

Test authentication dependencies in isolation:

```python
def test_require_permission_allows_authorized():
    """Test that require_permission allows users with permission."""
    user = TokenData(
        user_id="test",
        username="test",
        organization_id=1,
        permissions=["write:data"]
    )

    # Should not raise
    dependency = require_permission("write:data")
    result = dependency(user)
    assert result == user
```

### Integration Tests

Test authentication across service boundaries:

```python
def test_cross_service_authentication():
    """Test that token from user-management works in other services."""
    # Login to user-management
    auth_response = client.post("/api/v1/auth/login", json={
        "username": "testuser",
        "password": "testpass"
    })
    token = auth_response.json()["access_token"]

    # Use token in GMCP service
    headers = {"Authorization": f"Bearer {token}"}
    gmcp_response = gmcp_client.get("/api/v1/sources", headers=headers)
    assert gmcp_response.status_code == 200

    # Use token in ISDP service
    isdp_response = isdp_client.get("/api/v1/chat/sessions", headers=headers)
    assert isdp_response.status_code == 200
```

### Multi-Tenant Tests

Test data isolation:

```python
def test_organization_data_isolation():
    """Test that users can only see their organization's data."""
    # Create data with org1 user
    org1_token = create_token(organization_id=1)
    headers_org1 = {"Authorization": f"Bearer {org1_token}"}
    client.post("/api/v1/data", json={"name": "org1-data"}, headers=headers_org1)

    # Try to access with org2 user
    org2_token = create_token(organization_id=2)
    headers_org2 = {"Authorization": f"Bearer {org2_token}"}
    response = client.get("/api/v1/data", headers=headers_org2)

    # Verify org2 user can't see org1 data
    data = response.json()
    assert all("org1" not in item["name"] for item in data["items"])
```

---

## Deployment Checklist

Before deploying authentication to production:

- [ ] All services use the same JWT_SECRET_KEY
- [ ] JWT_SECRET_KEY is at least 32 characters and randomly generated
- [ ] JWT_SECRET_KEY is stored in Kubernetes Secrets (not in code)
- [ ] All database models have `organization_id` column (where applicable)
- [ ] All database queries include `organization_id` filter
- [ ] Permission checks are in place for sensitive operations
- [ ] Audit logging is enabled for critical operations
- [ ] Integration tests pass for all services
- [ ] Multi-tenant isolation tests pass
- [ ] Health/metrics endpoints remain public
- [ ] Documentation is updated

---

## Next Steps

1. **Integrate Remaining Services** (Priority Order):
   ```bash
   # P0 - Critical services
   - gmcp/time-series
   - gmcp/topology
   - isdp/chat
   - isdp/llm-engine
   - isdp/scheduling
   - isdp/risk-check
   - fcds/alarm-fusion
   - fcds/diagnosis
   - fcds/decision

   # P1 - Important services
   - gmcp/vision
   - gmcp/nlp
   - gmcp/consistency
   - gmcp/knowledge
   - isdp/retrieval
   - isdp/ticket-gen
   - isdp/task-graph
   - fcds/situation

   # P2 - Supporting services
   - gmcp/digital-twin
   ```

2. **Run Integration Tests**:
   ```bash
   pytest tests/integration/test_auth_integration.py -v
   ```

3. **Performance Testing**:
   ```bash
   # Test authentication overhead
   python scripts/performance-test.py --test auth-overhead

   # Test multi-tenant query performance
   python scripts/performance-test.py --test multi-tenant
   ```

4. **Production Deployment**:
   ```bash
   # Generate JWT secret
   openssl rand -base64 32

   # Create Kubernetes secret
   kubectl create secret generic jwt-secret \
     --from-literal=JWT_SECRET_KEY=$(openssl rand -base64 32)

   # Deploy services
   kubectl apply -f infrastructure/k8s/
   ```

---

## Troubleshooting

### Issue: Token verification fails across services

**Cause**: Services using different JWT secret keys

**Solution**:
```bash
# Verify all services have same JWT_SECRET_KEY
kubectl get secret jwt-secret -o jsonpath='{.data.JWT_SECRET_KEY}' | base64 -d
```

### Issue: Cross-organization access not blocked

**Cause**: Missing `organization_id` filter in repository

**Solution**:
```python
# Add organization_id parameter to repository methods
async def get_all(self, organization_id: int | None = None):
    return await super().get_all(organization_id=organization_id)
```

### Issue: Permission checks not working

**Cause**: User token missing required permissions

**Solution**:
```bash
# Decode token to inspect claims
python -c "import jwt; print(jwt.decode('$TOKEN', options={'verify_signature': False}))"

# Update user permissions in user-management service
curl -X POST http://localhost:8001/api/v1/users/{user_id}/roles \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  -d '{"role_id": "admin-role-id"}'
```

---

## References

- [Authentication Integration Template](/Users/xiaodongzheng/exps/grid-autopilot/shared/auth/integration_template.py)
- [Integration Script](/Users/xiaodongzheng/exps/grid-autopilot/scripts/integrate_auth.py)
- [Integration Tests](/Users/xiaodongzheng/exps/grid-autopilot/tests/integration/test_auth_integration.py)
- [Per-Service Integration Guides](/Users/xiaodongzheng/exps/grid-autopilot/docs/auth_integration_guides/)
- [User Management System](/Users/xiaodongzheng/exps/grid-autopilot/services/user_management/README.md)

---

**Created**: 2026-01-17
**Status**: Ready for Integration
**Next Review**: After 5 services integrated
