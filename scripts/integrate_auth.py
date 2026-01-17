#!/usr/bin/env python3
"""
Authentication Integration Script for Grid AutoPilot Services.

This script helps integrate authentication middleware into all microservices.
It generates the necessary code changes and provides a report.

Usage:
    python scripts/integrate_auth.py --dry-run  # Preview changes
    python scripts/integrate_auth.py --apply    # Apply changes
"""

import argparse
import sys
from pathlib import Path
from typing import List, Tuple

# Service definitions
SERVICES = {
    "gmcp": [
        "data-ingestion",
        "time-series",
        "vision",
        "nlp",
        "topology",
        "consistency",
        "knowledge",
        "digital-twin",
    ],
    "isdp": [
        "chat",
        "llm-engine",
        "retrieval",
        "scheduling",
        "risk-check",
        "ticket-gen",
        "task-graph",
    ],
    "fcds": [
        "alarm-fusion",
        "diagnosis",
        "decision",
        "situation",
    ],
}

# Permissions by service category
SERVICE_PERMISSIONS = {
    "gmcp": {
        "data-ingestion": ["read:sources", "write:sources", "admin"],
        "time-series": ["read:timeseries", "write:timeseries", "admin"],
        "vision": ["read:vision", "write:vision", "admin"],
        "nlp": ["read:nlp", "write:nlp", "admin"],
        "topology": ["read:topology", "write:topology", "admin"],
        "consistency": ["read:consistency", "write:consistency", "admin"],
        "knowledge": ["read:knowledge", "write:knowledge", "admin"],
        "digital-twin": ["read:digital_twin", "write:digital_twin", "admin"],
    },
    "isdp": {
        "chat": ["read:chat", "write:chat", "admin"],
        "llm-engine": ["read:llm", "write:llm", "admin"],
        "retrieval": ["read:retrieval", "admin"],
        "scheduling": ["read:schedules", "write:schedules", "execute:schedules", "admin"],
        "risk-check": ["read:risk", "execute:risk", "admin"],
        "ticket-gen": ["read:tickets", "write:tickets", "admin"],
        "task-graph": ["read:tasks", "write:tasks", "admin"],
    },
    "fcds": {
        "alarm-fusion": ["read:alarms", "write:alarms", "admin"],
        "diagnosis": ["read:diagnosis", "execute:diagnosis", "admin"],
        "decision": ["read:decisions", "execute:decisions", "admin"],
        "situation": ["read:situation", "admin"],
    },
}


def get_service_path(category: str, service: str) -> Path:
    """Get the main.py path for a service."""
    base_path = Path(__file__).parent.parent
    return base_path / "services" / category / service / "main.py"


def check_auth_integration(service_path: Path) -> Tuple[bool, List[str]]:
    """
    Check if authentication is already integrated in a service.

    Returns:
        Tuple of (is_integrated, missing_components)
    """
    if not service_path.exists():
        return False, ["Service file not found"]

    content = service_path.read_text()
    missing = []

    if "from auth import" not in content and "from shared.auth import" not in content:
        missing.append("Import auth module")

    if "get_current_user_with_org" not in content:
        missing.append("Use get_current_user_with_org dependency")

    if "setup_service_auth" not in content and "JWTConfig" not in content:
        missing.append("Initialize authentication in lifespan")

    if "jwt_secret_key" not in content:
        missing.append("Add JWT secret key configuration")

    return len(missing) == 0, missing


def generate_integration_guide(category: str, service: str) -> str:
    """Generate integration guide for a specific service."""
    permissions = SERVICE_PERMISSIONS.get(category, {}).get(service, ["admin"])

    guide = f"""
# Authentication Integration Guide for {category}/{service}

## 1. Add JWT configuration to config.py

```python
# services/{category}/{service}/config.py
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
# services/{category}/{service}/main.py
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
        service_name="{category}-{service}"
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
    current_user: TokenData = Depends(require_permission("{permissions[1] if len(permissions) > 1 else permissions[0]}"))
):
    resource = await repository.create(
        data,
        organization_id=current_user.organization_id
    )
    return resource
```

### For admin operations:
```python
@app.delete("/api/v1/resource/{{id}}")
async def delete_resource(
    id: str,
    current_user: TokenData = Depends(require_permission("admin"))
):
    await repository.delete(id, current_user.organization_id)
    return {{"status": "deleted"}}
```

## 5. Service-specific permissions

Recommended permissions for this service:
{chr(10).join(f"- {perm}" for perm in permissions)}

## 6. Test authentication

```bash
# Test unauthenticated access is rejected
curl -X GET http://localhost:PORT/api/v1/resource
# Should return 401 Unauthorized

# Test authenticated access
TOKEN="your-jwt-token"
curl -X GET http://localhost:PORT/api/v1/resource \\
  -H "Authorization: Bearer $TOKEN"
# Should return 200 OK with data

# Test permission-based access
curl -X POST http://localhost:PORT/api/v1/resource \\
  -H "Authorization: Bearer $TOKEN" \\
  -H "Content-Type: application/json" \\
  -d '{{"data": "..."}}'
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
"""
    return guide


def main():
    parser = argparse.ArgumentParser(description="Integrate authentication into services")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview changes without applying them"
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Apply authentication integration"
    )
    parser.add_argument(
        "--service",
        help="Specific service to integrate (e.g., gmcp/data-ingestion)"
    )
    parser.add_argument(
        "--generate-guides",
        action="store_true",
        help="Generate integration guides for all services"
    )

    args = parser.parse_args()

    if not (args.dry_run or args.apply or args.generate_guides):
        parser.print_help()
        return

    # Generate integration guides
    if args.generate_guides:
        guides_dir = Path(__file__).parent.parent / "docs" / "auth_integration_guides"
        guides_dir.mkdir(parents=True, exist_ok=True)

        for category, services in SERVICES.items():
            for service in services:
                guide_content = generate_integration_guide(category, service)
                guide_file = guides_dir / f"{category}_{service}_auth_integration.md"
                guide_file.write_text(guide_content)
                print(f"Generated guide: {guide_file}")

        print(f"\nIntegration guides generated in: {guides_dir}")
        return

    # Check authentication status
    print("Checking authentication integration status...\n")

    total_services = 0
    integrated_services = 0
    pending_services = []

    for category, services in SERVICES.items():
        # Filter by specific service if requested
        if args.service:
            requested_category, requested_service = args.service.split("/")
            if category != requested_category:
                continue
            services = [s for s in services if s == requested_service]

        for service in services:
            total_services += 1
            service_path = get_service_path(category, service)

            is_integrated, missing = check_auth_integration(service_path)

            status_icon = "✓" if is_integrated else "✗"
            status_text = "INTEGRATED" if is_integrated else "PENDING"

            print(f"{status_icon} {category}/{service}: {status_text}")

            if not is_integrated:
                for item in missing:
                    print(f"  - Missing: {item}")
                pending_services.append((category, service))
            else:
                integrated_services += 1

            print()

    # Summary
    print("=" * 60)
    print(f"Summary: {integrated_services}/{total_services} services integrated")
    print(f"Pending: {len(pending_services)} services")
    print("=" * 60)

    if pending_services and not args.dry_run:
        print("\nTo integrate authentication:")
        print("1. Run: python scripts/integrate_auth.py --generate-guides")
        print("2. Follow the generated guides in docs/auth_integration_guides/")
        print("3. Test each service after integration")
        print("\nOr integrate a specific service:")
        print(f"   python scripts/integrate_auth.py --service gmcp/data-ingestion --apply")


if __name__ == "__main__":
    main()
