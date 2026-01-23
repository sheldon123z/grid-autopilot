#!/usr/bin/env python3
"""
Compare frontend and backend API endpoints
Identify mismatches, missing endpoints, and hallucinated calls
"""

import json
from pathlib import Path
from collections import defaultdict


def load_data():
    """Load backend and frontend API data"""
    root = Path(__file__).parent

    with open(root / "backend_endpoints.json", "r") as f:
        backend = json.load(f)

    with open(root / "frontend_api_analysis.json", "r") as f:
        frontend = json.load(f)

    return backend, frontend


def normalize_path(path):
    """Normalize API path for comparison"""
    # Remove trailing slash
    path = path.rstrip("/")
    # Convert path parameters to consistent format
    path = path.replace("{id}", "{id}").replace("{user_id}", "{id}").replace("{org_id}", "{id}")
    return path


def normalize_method(method):
    """Normalize HTTP method"""
    return method.upper().strip()


def extract_frontend_endpoints(frontend_data):
    """Extract unique frontend endpoint calls"""
    unique_endpoints = {}

    for call in frontend_data.get("endpointCalls", []):
        path = normalize_path(call["path"])
        method = normalize_method(call["method"])

        # Clean up path - remove query params
        path = path.split("?")[0]

        key = f"{method} {path}"
        if key not in unique_endpoints:
            unique_endpoints[key] = {
                "method": method,
                "path": path,
                "files": set(),
                "call_count": 0,
            }
        unique_endpoints[key]["files"].add(call["file"])
        unique_endpoints[key]["call_count"] += 1

    # Convert sets to lists
    for key in unique_endpoints:
        unique_endpoints[key]["files"] = list(unique_endpoints[key]["files"])

    return list(unique_endpoints.values())


def extract_backend_endpoints_list(backend_data):
    """Extract backend endpoints as a list"""
    endpoints = []

    for service_name, service_data in backend_data.get("services", {}).items():
        for endpoint in service_data.get("endpoints", []):
            endpoints.append(
                {
                    "method": endpoint["method"],
                    "path": normalize_path(endpoint["full_path"]),
                    "function": endpoint.get("function_name", ""),
                    "file": endpoint.get("file", ""),
                    "service": service_name,
                }
            )

    return endpoints


def compare_endpoints(frontend_endpoints, backend_endpoints):
    """Compare frontend calls with backend implementations"""
    backend_map = {}
    for ep in backend_endpoints:
        key = f"{ep['method']} {ep['path']}"
        backend_map[key] = ep

    frontend_map = {}
    for ep in frontend_endpoints:
        key = f"{ep['method']} {ep['path']}"
        frontend_map[key] = ep

    results = {
        "matched": [],
        "frontend_only": [],  # Frontend calls but backend doesn't have
        "backend_only": [],  # Backend has but frontend doesn't call
        "total_frontend": len(frontend_endpoints),
        "total_backend": len(backend_endpoints),
    }

    # Check frontend calls
    for key, fe_ep in frontend_map.items():
        if key in backend_map:
            be_ep = backend_map[key]
            results["matched"].append(
                {
                    "method": fe_ep["method"],
                    "path": fe_ep["path"],
                    "frontend_files": fe_ep["files"],
                    "backend_file": be_ep["file"],
                    "backend_function": be_ep["function"],
                    "backend_service": be_ep["service"],
                }
            )
        else:
            # Try partial match (similar path with different method)
            similar = [
                be
                for be in backend_endpoints
                if normalize_path(be["path"]) == fe_ep["path"] and be["method"] != fe_ep["method"]
            ]
            if similar:
                results["frontend_only"].append(
                    {
                        "method": fe_ep["method"],
                        "path": fe_ep["path"],
                        "files": fe_ep["files"],
                        "call_count": fe_ep["call_count"],
                        "issue": "METHOD_MISMATCH",
                        "suggestion": f"Backend has: {similar[0]['method']} {similar[0]['path']}",
                    }
                )
            else:
                results["frontend_only"].append(
                    {
                        "method": fe_ep["method"],
                        "path": fe_ep["path"],
                        "files": fe_ep["files"],
                        "call_count": fe_ep["call_count"],
                        "issue": "NOT_IMPLEMENTED",
                        "suggestion": "Backend endpoint not implemented",
                    }
                )

    # Check backend only
    for key, be_ep in backend_map.items():
        if key not in frontend_map:
            results["backend_only"].append(
                {
                    "method": be_ep["method"],
                    "path": be_ep["path"],
                    "file": be_ep["file"],
                    "function": be_ep["function"],
                    "service": be_ep["service"],
                    "issue": "NOT_USED",
                    "suggestion": "Frontend does not use this endpoint",
                }
            )

    return results


def detect_hallucinations(frontend_data, backend_endpoints):
    """Detect potential hallucinated API calls"""
    backend_paths = {normalize_path(ep["path"]) for ep in backend_endpoints}

    hallucinations = []

    for call in frontend_data.get("endpointCalls", []):
        path = normalize_path(call["path"])

        # Check if path looks like an API call
        if not path.startswith("/"):
            continue

        # Check if any similar path exists in backend
        exact_match = path in backend_paths
        if not exact_match:
            # Try to find similar paths
            similar_paths = []
            for bp in backend_paths:
                if bp.split("/")[1:3] == path.split("/")[1:3]:  # Match first 2 segments
                    similar_paths.append(bp)

            if not similar_paths:
                hallucinations.append(
                    {
                        "method": call["method"],
                        "path": call["path"],
                        "file": call["file"],
                        "issue": "POTENTIAL_HALLUCINATION",
                        "suggestion": f"No matching backend endpoint found",
                    }
                )

    return hallucinations


def analyze_old_code_issues(frontend_endpoints, frontend_data):
    """Check for issues in old code (not today's code)"""
    import datetime

    today = datetime.date.today()
    old_issues = []

    # This is a simplified check - in reality you'd use git history
    # For now, we'll mark certain patterns as potentially old issues

    for fe_ep in frontend_endpoints:
        for file in fe_ep.get("files", []):
            # Check for old patterns
            if "test" in file.lower():
                continue  # Skip test files

            if fe_ep["call_count"] > 1 and "client.ts" in file:
                old_issues.append(
                    {
                        "file": file,
                        "method": fe_ep["method"],
                        "path": fe_ep["path"],
                        "issue": "MULTIPLE_CALLS_IN_CLIENT",
                        "suggestion": "This endpoint is called multiple times in client code - may indicate refactoring needed",
                    }
                )

    return old_issues


def generate_report():
    """Generate comprehensive API comparison report"""
    backend, frontend = load_data()

    frontend_endpoints = extract_frontend_endpoints(frontend)
    backend_endpoints = extract_backend_endpoints_list(backend)

    comparison = compare_endpoints(frontend_endpoints, backend_endpoints)
    hallucinations = detect_hallucinations(frontend, backend_endpoints)
    old_code_issues = analyze_old_code_issues(frontend_endpoints, frontend)

    report = {
        "summary": {
            "total_frontend_calls": comparison["total_frontend"],
            "total_backend_endpoints": comparison["total_backend"],
            "matched_count": len(comparison["matched"]),
            "frontend_only_count": len(comparison["frontend_only"]),
            "backend_only_count": len(comparison["backend_only"]),
            "hallucinations_count": len(hallucinations),
            "old_code_issues_count": len(old_code_issues),
        },
        "matched_endpoints": comparison["matched"],
        "missing_backend_endpoints": comparison["frontend_only"],
        "unused_backend_endpoints": comparison["backend_only"],
        "potential_hallucinations": hallucinations,
        "old_code_issues": old_code_issues,
    }

    output_file = Path(__file__).parent / "api_comparison_report.json"
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    # Print summary
    print("\n" + "=" * 60)
    print("API COMPARISON REPORT")
    print("=" * 60)
    print(f"\nFrontend API calls: {report['summary']['total_frontend_calls']}")
    print(f"Backend endpoints: {report['summary']['total_backend_endpoints']}")
    print(f"\nMatched: {report['summary']['matched_count']}")
    print(f"Missing backend: {report['summary']['frontend_only_count']}")
    print(f"Unused backend: {report['summary']['backend_only_count']}")
    print(f"Potential hallucinations: {report['summary']['hallucinations_count']}")
    print(f"Old code issues: {report['summary']['old_code_issues_count']}")

    # Show critical issues
    print("\n" + "=" * 60)
    print("CRITICAL ISSUES (Missing Backend Endpoints)")
    print("=" * 60)
    for issue in report["missing_backend_endpoints"][:10]:
        print(f"\n{issue['method']} {issue['path']}")
        print(f"  Files: {', '.join(issue['files'][:2])}")
        print(f"  Issue: {issue['issue']}")
        if issue["suggestion"]:
            print(f"  Suggestion: {issue['suggestion']}")

    if len(report["missing_backend_endpoints"]) > 10:
        print(f"\n... and {len(report['missing_backend_endpoints']) - 10} more")

    # Show hallucinations
    if report["potential_hallucinations"]:
        print("\n" + "=" * 60)
        print("POTENTIAL HALLUCINATIONS")
        print("=" * 60)
        for hall in report["potential_hallucinations"][:5]:
            print(f"\n{hall['method']} {hall['path']}")
            print(f"  File: {hall['file']}")
            print(f"  Issue: {hall['issue']}")

        if len(report["potential_hallucinations"]) > 5:
            print(f"\n... and {len(report['potential_hallucinations']) - 5} more")

    print(f"\n\nFull report saved to: {output_file}")
    print("=" * 60)

    return report


if __name__ == "__main__":
    generate_report()
