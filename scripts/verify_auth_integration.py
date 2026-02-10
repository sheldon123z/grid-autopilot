#!/usr/bin/env python3
"""
Authentication Integration Verification Script.

Verifies that all services have authentication properly integrated.
"""

import re
from pathlib import Path
from typing import Dict, Tuple

# All services that should have auth
ALL_SERVICES = [
    # GMCP services
    "services/gmcp/data_ingestion",
    "services/gmcp/time_series",
    "services/gmcp/vision",
    "services/gmcp/nlp",
    "services/gmcp/topology",
    "services/gmcp/consistency",
    "services/gmcp/knowledge",
    "services/gmcp/digital_twin",
    # ISDP services
    "services/isdp/chat",
    "services/isdp/llm_engine",
    "services/isdp/retrieval",
    "services/isdp/scheduling",
    "services/isdp/risk_check",
    "services/isdp/ticket_gen",
    "services/isdp/task_graph",
    # FCDS services
    "services/fcds/alarm_fusion",
    "services/fcds/diagnosis",
    "services/fcds/decision",
    "services/fcds/situation",
]


def check_jwt_in_config(config_path: Path) -> Tuple[bool, str]:
    """Check if config has JWT secret key."""
    if not config_path.exists():
        return False, "Config file not found"

    content = config_path.read_text()

    if "jwt_secret_key" in content:
        return True, "JWT secret key present"

    return False, "JWT secret key MISSING"


def check_auth_imports(main_path: Path) -> Tuple[bool, str]:
    """Check if main.py has auth imports."""
    if not main_path.exists():
        return False, "Main file not found"

    content = main_path.read_text()

    has_auth_import = "from auth import" in content or "from shared.auth import" in content
    has_setup_import = "setup_service_auth" in content or "get_jwt_auth" in content

    if has_auth_import and has_setup_import:
        return True, "Auth imports present"
    elif has_auth_import:
        return False, "Auth imports present but setup missing"
    else:
        return False, "Auth imports MISSING"


def check_auth_setup_in_lifespan(main_path: Path) -> Tuple[bool, str]:
    """Check if lifespan has auth setup."""
    if not main_path.exists():
        return False, "Main file not found"

    content = main_path.read_text()

    has_setup = "setup_service_auth" in content or "get_jwt_auth" in content

    if has_setup:
        # Check if it's in the lifespan function
        lifespan_pattern = r"async def lifespan.*?yield"
        match = re.search(lifespan_pattern, content, re.DOTALL)
        if match and ("setup_service_auth" in match.group(0) or "get_jwt_auth" in match.group(0)):
            return True, "Auth setup in lifespan"
        else:
            return False, "Auth setup found but not in lifespan"

    return False, "Auth setup MISSING"


def check_protected_routes(main_path: Path) -> Tuple[bool, str, int, int]:
    """Check if API routes have authentication."""
    if not main_path.exists():
        return False, "Main file not found", 0, 0

    content = main_path.read_text()

    # Find all API routes (excluding health/metrics)
    route_pattern = r'@app\.(get|post|put|delete|patch)\("(/api/v1/[^"]+)"\)'
    routes = re.findall(route_pattern, content)

    # Filter out health and metrics
    api_routes = [r for r in routes if "/health" not in r[1] and "/metrics" not in r[1]]

    # Find routes with authentication
    auth_route_pattern = r'@app\.(get|post|put|delete|patch)\("(/api/v1/[^"]+)"\)([^\n]*)\nasync def [a-z_]+\([^)]*current_user[^)]*\)'
    auth_routes = re.findall(auth_route_pattern, content)

    total_routes = len(api_routes)
    protected_routes = len(auth_routes)

    if total_routes == 0:
        return True, "No API routes found", 0, 0
    elif protected_routes == total_routes:
        return True, f"All {total_routes} routes protected", total_routes, protected_routes
    elif protected_routes > 0:
        return (
            False,
            f"Some routes unprotected ({protected_routes}/{total_routes})",
            total_routes,
            protected_routes,
        )
    else:
        return (
            False,
            f"No routes protected ({protected_routes}/{total_routes})",
            total_routes,
            protected_routes,
        )


def verify_service(service_path: str, repo_root: Path) -> Dict[str, any]:
    """Verify authentication integration for a single service."""
    service_dir = repo_root / service_path
    service_name = service_path.replace("services/", "")

    result = {
        "service": service_name,
        "path": service_path,
        "checks": {},
        "overall": True,
    }

    # Check 1: JWT in config
    config_py = service_dir / "config.py"
    jwt_ok, jwt_msg = check_jwt_in_config(config_py)
    result["checks"]["jwt_config"] = {"ok": jwt_ok, "message": jwt_msg}
    result["overall"] = result["overall"] and jwt_ok

    # Check 2: Auth imports
    main_py = service_dir / "main.py"
    imports_ok, imports_msg = check_auth_imports(main_py)
    result["checks"]["auth_imports"] = {"ok": imports_ok, "message": imports_msg}
    result["overall"] = result["overall"] and imports_ok

    # Check 3: Auth setup in lifespan
    lifespan_ok, lifespan_msg = check_auth_setup_in_lifespan(main_py)
    result["checks"]["auth_setup"] = {"ok": lifespan_ok, "message": lifespan_msg}
    result["overall"] = result["overall"] and lifespan_ok

    # Check 4: Protected routes
    routes_ok, routes_msg, total, protected = check_protected_routes(main_py)
    result["checks"]["protected_routes"] = {
        "ok": routes_ok,
        "message": routes_msg,
        "total": total,
        "protected": protected,
    }
    # Don't fail overall if no routes (some services use routers)
    if total > 0:
        result["overall"] = result["overall"] and routes_ok

    return result


def print_service_result(result: Dict[str, any]):
    """Print verification result for a service."""
    status = "✅" if result["overall"] else "⚠️ "
    print(f"\n{status} {result['service']}")
    print("  " + "─" * 60)

    for check_name, check_result in result["checks"].items():
        check_status = "✓" if check_result["ok"] else "✗"
        print(f"  {check_status} {check_name}: {check_result['message']}")

        if check_name == "protected_routes" and check_result.get("total", 0) > 0:
            print(f"    Routes: {check_result['protected']}/{check_result['total']} protected")


def main():
    """Main execution function."""
    repo_root = Path(__file__).resolve().parents[1]

    print("=" * 80)
    print("🔐 AUTHENTICATION INTEGRATION VERIFICATION")
    print("=" * 80)
    print(f"📁 Repository: {repo_root}")
    print(f"📋 Services to verify: {len(ALL_SERVICES)}")

    results = []

    for service_path in ALL_SERVICES:
        result = verify_service(service_path, repo_root)
        results.append(result)
        print_service_result(result)

    # Print summary
    print("\n" + "=" * 80)
    print("📊 VERIFICATION SUMMARY")
    print("=" * 80)

    fully_integrated = sum(1 for r in results if r["overall"])
    needs_attention = len(results) - fully_integrated

    print(f"\n✅ Fully Integrated: {fully_integrated}/{len(ALL_SERVICES)}")
    print(f"⚠️  Needs Attention: {needs_attention}/{len(ALL_SERVICES)}")

    # List services needing attention
    if needs_attention > 0:
        print("\n⚠️  Services needing attention:")
        for result in results:
            if not result["overall"]:
                print(f"  - {result['service']}")
                for check_name, check_result in result["checks"].items():
                    if not check_result["ok"]:
                        print(f"      ✗ {check_name}: {check_result['message']}")

    # Check breakdown
    print("\n📋 Check Breakdown:")
    jwt_ok = sum(1 for r in results if r["checks"]["jwt_config"]["ok"])
    imports_ok = sum(1 for r in results if r["checks"]["auth_imports"]["ok"])
    setup_ok = sum(1 for r in results if r["checks"]["auth_setup"]["ok"])
    routes_ok = sum(1 for r in results if r["checks"]["protected_routes"]["ok"])

    print(f"  JWT Config: {jwt_ok}/{len(ALL_SERVICES)}")
    print(f"  Auth Imports: {imports_ok}/{len(ALL_SERVICES)}")
    print(f"  Auth Setup: {setup_ok}/{len(ALL_SERVICES)}")
    print(f"  Protected Routes: {routes_ok}/{len(ALL_SERVICES)}")

    # Exit code
    if needs_attention > 0:
        print("\n⚠️  Some services need attention. Review the issues above.")
        exit(1)
    else:
        print("\n✅ All services have authentication properly integrated!")
        exit(0)


if __name__ == "__main__":
    main()
