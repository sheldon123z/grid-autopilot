#!/usr/bin/env python3
"""
Comprehensive Authentication Integration Verification Script.

Verifies that all services have properly integrated authentication:
- JWT secret key configuration
- Auth imports
- Auth setup in lifespan
- Route protection (sample check)
"""

import sys
from pathlib import Path
from typing import Dict, List, Tuple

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


def check_service_integration(category: str, service: str) -> Tuple[bool, List[str]]:
    """
    Check if a service has properly integrated authentication.

    Returns:
        Tuple of (is_integrated, issues)
    """
    base_path = Path(__file__).parent.parent
    main_py = base_path / "services" / category / service / "main.py"
    config_py = base_path / "services" / category / service / "config.py"

    issues = []

    # Check if files exist
    if not main_py.exists():
        return False, [f"main.py not found at {main_py}"]

    # Read main.py content
    main_content = main_py.read_text()

    # Check 1: Auth imports (either "from auth import" or "from shared.auth import")
    if "from auth import" not in main_content and "from shared.auth import" not in main_content:
        issues.append("Missing auth imports")
    else:
        # Check for specific imports
        required_imports = ["get_current_user_with_org", "TokenData"]
        for imp in required_imports:
            if imp not in main_content:
                issues.append(f"Missing import: {imp}")

    # Check 2: Auth setup in lifespan
    if "setup_service_auth" not in main_content:
        issues.append("Missing setup_service_auth() call in lifespan")

    # Check 3: JWT secret key configuration
    if config_py.exists():
        config_content = config_py.read_text()
        if "jwt_secret_key" not in config_content:
            issues.append("Missing jwt_secret_key in config.py")
    else:
        issues.append(f"config.py not found at {config_py}")

    # Check 4: Route protection (sample - check if Depends is used with current_user)
    if "Depends(get_current_user_with_org)" not in main_content:
        issues.append(
            "Warning: No routes using get_current_user_with_org dependency (may need manual review)"
        )

    is_integrated = len(issues) == 0 or (len(issues) == 1 and "Warning:" in issues[0])

    return is_integrated, issues


def main():
    """Run verification for all services."""
    print("=" * 70)
    print("Authentication Integration Verification Report")
    print("=" * 70)
    print()

    results: Dict[str, Dict[str, Tuple[bool, List[str]]]] = {}
    total_services = 0
    integrated_services = 0

    for category, services in SERVICES.items():
        results[category] = {}
        print(f"📦 {category.upper()} Services")
        print("-" * 70)

        for service in services:
            total_services += 1
            is_integrated, issues = check_service_integration(category, service)
            results[category][service] = (is_integrated, issues)

            status = "✅" if is_integrated else "❌"
            print(f"  {status} {category}/{service}")

            if is_integrated:
                integrated_services += 1
                if issues:  # Warnings
                    for issue in issues:
                        print(f"     ⚠️  {issue}")
            else:
                for issue in issues:
                    print(f"     ❌ {issue}")

        print()

    # Summary
    print("=" * 70)
    print("Summary")
    print("=" * 70)
    print(f"Total services: {total_services}")
    print(f"Integrated: {integrated_services}")
    print(f"Pending: {total_services - integrated_services}")
    print(f"Integration rate: {integrated_services / total_services * 100:.1f}%")
    print()

    if integrated_services == total_services:
        print("🎉 All services have authentication integrated!")
        return 0
    else:
        print("⚠️  Some services still need integration work.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
