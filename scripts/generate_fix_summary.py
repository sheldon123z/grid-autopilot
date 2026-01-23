#!/usr/bin/env python3
"""
Generate a comprehensive fix plan for frontend-backend API inconsistencies
"""

import json
from pathlib import Path


def load_comparison_report():
    """Load the API comparison report"""
    report_file = Path(__file__).parent / "api_comparison_report.json"
    with open(report_file, "r") as f:
        return json.load(f)


def categorize_issues(report):
    """Categorize issues by priority and type"""
    issues = {"P0_CRITICAL": [], "P1_HIGH": [], "P2_MEDIUM": [], "P3_LOW": []}

    # Missing backend endpoints - CRITICAL
    for issue in report.get("missing_backend_endpoints", []):
        # Skip test files for P0
        if any("test" in f.lower() for f in issue.get("files", [])):
            issues["P2_MEDIUM"].append({"type": "MISSING_BACKEND_IN_TESTS", "details": issue})
        elif "client.ts" in issue.get("files", [""])[0]:
            issues["P1_HIGH"].append({"type": "MISSING_BACKEND_IN_CLIENT", "details": issue})
        else:
            issues["P0_CRITICAL"].append({"type": "MISSING_BACKEND", "details": issue})

    # Method mismatches
    for issue in report.get("missing_backend_endpoints", []):
        if issue.get("issue") == "METHOD_MISMATCH":
            issues["P2_MEDIUM"].append({"type": "METHOD_MISMATCH", "details": issue})

    # Hallucinations - depends on files
    for hall in report.get("potential_hallucinations", []):
        file = hall.get("file", "")
        if "client.ts" in file:
            issues["P1_HIGH"].append({"type": "HALLUCINATION_IN_CLIENT", "details": hall})
        elif "api.ts" in file:
            issues["P2_MEDIUM"].append({"type": "HALLUCINATION_IN_CONFIG", "details": hall})
        else:
            issues["P3_LOW"].append({"type": "POTENTIAL_HALLUCINATION", "details": hall})

    return issues


def generate_fix_summary():
    """Generate fix summary and recommendations"""
    report = load_comparison_report()
    issues = categorize_issues(report)

    print("\n" + "=" * 70)
    print("API CONSISTENCY FIX SUMMARY")
    print("=" * 70)

    print(f"\n📊 Overview:")
    print(f"  Matched endpoints: {report['summary']['matched_count']}")
    print(f"  Missing backend: {report['summary']['frontend_only_count']}")
    print(f"  Unused backend: {report['summary']['backend_only_count']}")
    print(f"  Potential hallucinations: {report['summary']['hallucinations_count']}")

    print(f"\n🔴 P0 CRITICAL Issues: {len(issues['P0_CRITICAL'])}")
    for item in issues["P0_CRITICAL"][:5]:
        det = item["details"]
        print(f"  - {det['method']} {det['path']}")
        print(f"    Files: {', '.join(det['files'][:2])}")
    if len(issues["P0_CRITICAL"]) > 5:
        print(f"  ... and {len(issues['P0_CRITICAL']) - 5} more")

    print(f"\n🟠 P1 HIGH Priority: {len(issues['P1_HIGH'])}")
    for item in issues["P1_HIGH"][:5]:
        det = item["details"]
        print(f"  - {det['method']} {det['path']}")
        print(f"    Issue: {det['issue']}")
    if len(issues["P1_HIGH"]) > 5:
        print(f"  ... and {len(issues['P1_HIGH']) - 5} more")

    print(f"\n🟡 P2 MEDIUM Priority: {len(issues['P2_MEDIUM'])}")
    for item in issues["P2_MEDIUM"][:3]:
        det = item["details"]
        print(f"  - {det['method']} {det['path']}")
    if len(issues["P2_MEDIUM"]) > 3:
        print(f"  ... and {len(issues['P2_MEDIUM']) - 3} more")

    print(f"\n🟢 P3 LOW Priority: {len(issues['P3_LOW'])}")

    print(f"\n" + "=" * 70)
    print("RECOMMENDATIONS")
    print("=" * 70)

    print("\n1. For P0 issues (Critical):")
    print("   - Fix immediately - these are breaking the application")
    print("   - Implement missing backend endpoints or remove frontend calls")

    print("\n2. For P1 issues (High):")
    print("   - Add service availability checks")
    print("   - Implement graceful fallbacks for unimplemented services")
    print("   - Update documentation to reflect current implementation status")

    print("\n3. For P2 issues (Medium):")
    print("   - Fix test files to use correct HTTP methods")
    print("   - Remove or comment out unused API definitions")

    print("\n4. For P3 issues (Low):")
    print("   - Document as technical debt")
    print("   - Plan for future implementation")

    # Save detailed report
    output_file = Path(__file__).parent / "api_fix_detailed_plan.json"
    with open(output_file, "w") as f:
        json.dump(issues, f, indent=2, ensure_ascii=False)

    print(f"\n📄 Detailed plan saved to: {output_file}")
    print("=" * 70)

    return issues


if __name__ == "__main__":
    generate_fix_summary()
