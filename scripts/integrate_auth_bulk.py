#!/usr/bin/env python3
"""
Bulk authentication integration script for Grid AutoPilot services.

This script automates the process of integrating authentication into all services
that haven't been integrated yet.
"""

import re
from pathlib import Path
from typing import List, Tuple

# Services that need integration
REMAINING_SERVICES = [
    "services/gmcp/consistency",
    "services/gmcp/knowledge",
    "services/gmcp/digital-twin",
    "services/isdp/chat",
    "services/isdp/llm-engine",
    "services/isdp/retrieval",
    "services/isdp/scheduling",
    "services/isdp/risk-check",
    "services/isdp/ticket-gen",
    "services/isdp/task-graph",
    "services/fcds/alarm-fusion",
    "services/fcds/diagnosis",
    "services/fcds/decision",
    "services/fcds/situation",
]


def add_jwt_to_config(config_path: Path) -> bool:
    """Add JWT secret key to config file if not present."""
    if not config_path.exists():
        print(f"  ⚠️  Config not found: {config_path}")
        return False

    content = config_path.read_text()

    # Check if already has jwt_secret_key
    if "jwt_secret_key" in content:
        print(f"  ✓  JWT already in config")
        return True

    # Find the ServiceConfig/ServiceSettings class
    service_config_pattern = r'(class Service(?:Config|Settings)\(BaseSettings\):.*?(?:log_level|debug).*?=.*?\n)'

    jwt_field = '''
    # JWT Authentication
    jwt_secret_key: str = Field(
        default="dev-secret-key-change-in-production",
        env="JWT_SECRET_KEY",
        description="JWT secret key for token verification"
    )'''

    # Try to add after debug field
    new_content = re.sub(
        r'(debug\s*:\s*bool\s*=\s*Field\([^)]+\))',
        r'\1' + jwt_field,
        content,
        count=1
    )

    if new_content != content:
        config_path.write_text(new_content)
        print(f"  ✓  Added JWT to config")
        return True

    print(f"  ⚠️  Could not add JWT to config (pattern not found)")
    return False


def add_auth_imports(main_path: Path) -> bool:
    """Add authentication imports to main.py."""
    if not main_path.exists():
        print(f"  ⚠️  Main file not found: {main_path}")
        return False

    content = main_path.read_text()

    # Check if already has auth imports
    if "from auth import" in content:
        print(f"  ✓  Auth imports already present")
        return True

    # Find telemetry imports section
    telemetry_pattern = r'(from telemetry import.*?\n)'

    auth_imports = '''from auth import (
    get_current_user_with_org,
    require_permission,
    TokenData,
)
from auth.integration_template import setup_service_auth

'''

    new_content = re.sub(
        telemetry_pattern,
        r'\1' + auth_imports,
        content,
        count=1
    )

    if new_content != content:
        # Also need to add Depends to FastAPI imports
        new_content = re.sub(
            r'from fastapi import (.*?)(\n)',
            lambda m: f'from fastapi import Depends, {m.group(1)}{m.group(2)}' if 'Depends' not in m.group(1) else m.group(0),
            new_content,
            count=1
        )
        main_path.write_text(new_content)
        print(f"  ✓  Added auth imports")
        return True

    print(f"  ⚠️  Could not add auth imports")
    return False


def add_auth_setup_to_lifespan(main_path: Path, service_name: str) -> bool:
    """Add authentication setup to lifespan function."""
    content = main_path.read_text()

    # Check if already has setup_service_auth
    if "setup_service_auth" in content:
        print(f"  ✓  Auth setup already in lifespan")
        return True

    # Find the lifespan function and add auth setup before tracing
    setup_code = f'''
    # Initialize authentication
    setup_service_auth(
        app,
        jwt_secret_key=_config.jwt_secret_key if hasattr(_config, 'jwt_secret_key') else _settings.jwt_secret_key,
        service_name="{service_name}"
    )
'''

    # Insert before "Initialize distributed tracing" or "Initialize tracing"
    new_content = re.sub(
        r'(\n    # Initialize (?:distributed )?tracing)',
        setup_code + r'\1',
        content,
        count=1
    )

    if new_content != content:
        main_path.write_text(new_content)
        print(f"  ✓  Added auth setup to lifespan")
        return True

    print(f"  ⚠️  Could not add auth setup to lifespan")
    return False


def add_auth_to_routes(main_path: Path) -> bool:
    """Add authentication to API routes."""
    content = main_path.read_text()

    # Pattern for routes without authentication
    route_pattern = r'@app\.(get|post|put|delete|patch)\("(/api/v1/[^"]+)"\)([^\n]*)\nasync def ([a-z_]+)\(([^)]*)\)'

    modified = False

    def replace_route(match):
        nonlocal modified
        method, path, decorators, func_name, params = match.groups()

        # Skip if already has current_user parameter
        if 'current_user' in params:
            return match.group(0)

        # Skip health and metrics endpoints
        if '/health' in path or '/metrics' in path:
            return match.group(0)

        # Add authentication dependency
        if params.strip():
            new_params = f'{params},\n    current_user: TokenData = Depends(get_current_user_with_org)'
        else:
            new_params = 'current_user: TokenData = Depends(get_current_user_with_org)'

        modified = True
        return f'@app.{method}("{path}"){decorators}\nasync def {func_name}({new_params})'

    new_content = re.sub(route_pattern, replace_route, content)

    if modified:
        main_path.write_text(new_content)
        print(f"  ✓  Added auth to API routes")
        return True

    print(f"  ℹ️  No routes needed auth updates")
    return True


def integrate_service(service_path: str, repo_root: Path) -> Tuple[bool, str]:
    """Integrate authentication into a single service."""
    service_dir = repo_root / service_path
    service_name = service_path.replace("services/", "").replace("/", "-")

    print(f"\n📦 Integrating {service_name}...")

    if not service_dir.exists():
        return False, f"Service directory not found: {service_dir}"

    main_py = service_dir / "main.py"
    config_py = service_dir / "config.py"

    # Step 1: Add JWT to config
    config_success = add_jwt_to_config(config_py)

    # Step 2: Add auth imports
    imports_success = add_auth_imports(main_py)

    # Step 3: Add auth setup to lifespan
    lifespan_success = add_auth_setup_to_lifespan(main_py, service_name)

    # Step 4: Add auth to routes
    routes_success = add_auth_to_routes(main_py)

    all_success = config_success and imports_success and lifespan_success and routes_success

    if all_success:
        return True, "✅ Integration complete"
    else:
        return False, "⚠️  Partial integration - manual review needed"


def main():
    """Main execution function."""
    repo_root = Path(__file__).resolve().parents[1]

    print("🚀 Starting bulk authentication integration...")
    print(f"📁 Repository root: {repo_root}")
    print(f"📋 Services to integrate: {len(REMAINING_SERVICES)}")

    results = []

    for service_path in REMAINING_SERVICES:
        success, message = integrate_service(service_path, repo_root)
        results.append((service_path, success, message))

    # Print summary
    print("\n" + "=" * 80)
    print("📊 INTEGRATION SUMMARY")
    print("=" * 80)

    successful = sum(1 for _, success, _ in results if success)

    for service_path, success, message in results:
        status = "✅" if success else "⚠️ "
        print(f"{status} {service_path}: {message}")

    print(f"\n✅ Successful: {successful}/{len(REMAINING_SERVICES)}")
    print(f"⚠️  Need Review: {len(REMAINING_SERVICES) - successful}/{len(REMAINING_SERVICES)}")

    print("\n📝 Next steps:")
    print("1. Review the changes in each service")
    print("2. Add audit logging (add_span_attribute) in route handlers")
    print("3. Add permission checks for write operations (use require_permission)")
    print("4. Test authentication with valid JWT tokens")
    print("5. Update environment variables with JWT_SECRET_KEY")


if __name__ == "__main__":
    main()
