#!/usr/bin/env python3
"""
Simplified backend API endpoint extractor
"""

import re
import json
from pathlib import Path
from collections import defaultdict


def extract_endpoints_from_file(file_path):
    """Extract API endpoints using regex"""
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()
    except:
        return []

    endpoints = []

    # Find router prefix
    prefix_match = re.search(r'APIRouter\([^)]*prefix=["\']([^"\']+)["\']', content)
    prefix = prefix_match.group(1) if prefix_match else ""

    # Find all @router decorators with endpoints
    pattern = (
        r'@router\.(get|post|put|delete|patch|options|head)\s*\(\s*["\']([^"\']+)["\']([^)]*)\)'
    )

    for match in re.finditer(pattern, content, re.MULTILINE):
        method = match.group(1).upper()
        path = match.group(2)
        decorator_args = match.group(3)

        # Find the next function definition
        func_match = re.search(r"def\s+(\w+)\s*\(", content[match.end() :])
        func_name = func_match.group(1) if func_match else "unknown"

        # Extract response_model from decorator args
        response_model = None
        model_match = re.search(r"response_model\s*=\s*(\w+)", decorator_args)
        if model_match:
            response_model = model_match.group(1)

        endpoints.append(
            {
                "method": method,
                "path": path,
                "full_path": f"{prefix}{path}",
                "function_name": func_name,
                "prefix": prefix,
                "response_model": response_model,
                "file": str(file_path.relative_to(Path.cwd())),
            }
        )

    return endpoints


def analyze_all_services():
    """Analyze all services for API endpoints"""
    root = Path.cwd()
    services_dir = root / "services"

    results = {"services": {}, "total_endpoints": 0}

    if not services_dir.exists():
        print(f"Services directory not found: {services_dir}")
        return results

    for service in services_dir.iterdir():
        if not service.is_dir() or service.name.startswith("."):
            continue

        api_files = list(service.rglob("**/*routes*.py"))
        if not api_files:
            api_files = list(service.rglob("api/**/*.py"))

        if not api_files:
            continue

        service_endpoints = []
        for api_file in api_files:
            if "__pycache__" in str(api_file) or "__init__" in api_file.name:
                continue

            endpoints = extract_endpoints_from_file(api_file)
            if endpoints:
                service_endpoints.extend(endpoints)

        if service_endpoints:
            results["services"][service.name] = {
                "endpoints": service_endpoints,
                "count": len(service_endpoints),
            }
            results["total_endpoints"] += len(service_endpoints)

    return results


if __name__ == "__main__":
    results = analyze_all_services()

    output_file = Path(__file__).parent / "backend_endpoints.json"
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    print(f"\n=== Backend API Endpoints ===")
    print(f"Services: {len(results['services'])}")
    print(f"Total endpoints: {results['total_endpoints']}")

    for service, data in results["services"].items():
        print(f"\n{service}: {data['count']} endpoints")
        for ep in data["endpoints"][:5]:
            print(f"  {ep['method']} {ep['full_path']}")
        if data["count"] > 5:
            print(f"  ... and {data['count'] - 5} more")

    print(f"\nSaved to: {output_file}")
