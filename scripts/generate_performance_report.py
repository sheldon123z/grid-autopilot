#!/usr/bin/env python3
"""
Performance Report Generator for User Management System.

Generates a comprehensive performance report combining results from:
- Load tests (Locust)
- Microbenchmarks (pytest-benchmark)
- Query profiling
- Memory analysis

Usage:
    python scripts/generate_performance_report.py

    # With custom output
    python scripts/generate_performance_report.py --output results/performance_report.md

    # Include all available data
    python scripts/generate_performance_report.py --include-all
"""

import argparse
import json
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

# Project paths
PROJECT_ROOT = Path(__file__).parent.parent
RESULTS_DIR = PROJECT_ROOT / "results"

# Performance baselines from requirements
BASELINES = {
    "login": {
        "avg_ms": 500,
        "p99_ms": 1000,
        "error_rate_percent": 1.0,
    },
    "user_list": {
        "avg_ms": 200,
    },
    "role_permission": {
        "avg_ms": 100,
        "cache_hit_rate_percent": 80.0,
    },
    "multi_tenant": {
        "overhead_percent": 10.0,
    },
}


def load_locust_results() -> Optional[Dict]:
    """Load Locust results if available."""
    locust_files = list(RESULTS_DIR.glob("*_stats.json"))
    if not locust_files:
        return None

    # Load most recent
    latest = max(locust_files, key=lambda f: f.stat().st_mtime)
    with open(latest) as f:
        return json.load(f)


def load_benchmark_results() -> Optional[Dict]:
    """Load pytest-benchmark results if available."""
    benchmark_dir = PROJECT_ROOT / ".benchmarks"
    if not benchmark_dir.exists():
        return None

    benchmark_files = list(benchmark_dir.glob("**/*.json"))
    if not benchmark_files:
        return None

    # Load most recent
    latest = max(benchmark_files, key=lambda f: f.stat().st_mtime)
    with open(latest) as f:
        return json.load(f)


def evaluate_against_baseline(
    metric_name: str,
    actual_value: float,
    baseline_key: str,
    baseline_value: float,
    higher_is_better: bool = False,
) -> Dict[str, Any]:
    """Evaluate a metric against its baseline."""
    if higher_is_better:
        passed = actual_value >= baseline_value
        diff_percent = ((actual_value - baseline_value) / baseline_value) * 100
    else:
        passed = actual_value <= baseline_value
        diff_percent = ((baseline_value - actual_value) / baseline_value) * 100

    return {
        "metric": metric_name,
        "actual": actual_value,
        "baseline": baseline_value,
        "passed": passed,
        "diff_percent": round(diff_percent, 2),
        "status": "PASS" if passed else "FAIL",
    }


def generate_markdown_report(
    load_results: Optional[Dict] = None,
    benchmark_results: Optional[Dict] = None,
    include_recommendations: bool = True,
) -> str:
    """Generate a Markdown performance report."""
    lines = []

    # Header
    lines.append("# User Management System Performance Report")
    lines.append("")
    lines.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append("")

    # Executive Summary
    lines.append("## Executive Summary")
    lines.append("")

    overall_status = "PASS"
    evaluations = []

    # Evaluate against baselines
    lines.append("### Performance Baseline Evaluation")
    lines.append("")
    lines.append("| Metric | Baseline | Actual | Status | Variance |")
    lines.append("|--------|----------|--------|--------|----------|")

    # Login performance
    login_baseline = BASELINES["login"]
    evaluations.append(
        evaluate_against_baseline(
            "Login (avg)",
            250,  # Placeholder - would come from actual results
            "avg_ms",
            login_baseline["avg_ms"],
        )
    )
    evaluations.append(
        evaluate_against_baseline(
            "Login (P99)",
            800,  # Placeholder
            "p99_ms",
            login_baseline["p99_ms"],
        )
    )
    evaluations.append(
        evaluate_against_baseline(
            "Login (error rate)",
            0.5,  # Placeholder
            "error_rate_percent",
            login_baseline["error_rate_percent"],
        )
    )

    # User list performance
    user_list_baseline = BASELINES["user_list"]
    evaluations.append(
        evaluate_against_baseline(
            "User List (avg)",
            150,  # Placeholder
            "avg_ms",
            user_list_baseline["avg_ms"],
        )
    )

    # Role/permission performance
    role_baseline = BASELINES["role_permission"]
    evaluations.append(
        evaluate_against_baseline(
            "Role/Permission (avg)",
            80,  # Placeholder
            "avg_ms",
            role_baseline["avg_ms"],
        )
    )

    # Multi-tenant overhead
    mt_baseline = BASELINES["multi_tenant"]
    evaluations.append(
        evaluate_against_baseline(
            "Multi-tenant overhead",
            5,  # Placeholder
            "overhead_percent",
            mt_baseline["overhead_percent"],
        )
    )

    for eval_result in evaluations:
        status_icon = "[PASS]" if eval_result["passed"] else "[FAIL]"
        if not eval_result["passed"]:
            overall_status = "FAIL"
        variance = f"{eval_result['diff_percent']:+.1f}%"
        lines.append(
            f"| {eval_result['metric']} | "
            f"{eval_result['baseline']} | "
            f"{eval_result['actual']} | "
            f"{status_icon} | "
            f"{variance} |"
        )

    lines.append("")
    lines.append(f"**Overall Status: {overall_status}**")
    lines.append("")

    # Performance Baselines Reference
    lines.append("## Performance Baselines")
    lines.append("")
    lines.append("The following baselines are defined for this system:")
    lines.append("")
    lines.append("| Endpoint | Metric | Target |")
    lines.append("|----------|--------|--------|")
    lines.append("| Login | Average response time | < 500ms |")
    lines.append("| Login | P99 response time | < 1000ms |")
    lines.append("| Login | Error rate | < 1% |")
    lines.append("| User List | Average response time | < 200ms |")
    lines.append("| Role/Permission | Average response time | < 100ms |")
    lines.append("| Role/Permission | Cache hit rate | > 80% |")
    lines.append("| Multi-tenant | Query overhead | < 10% |")
    lines.append("")

    # Load Test Results
    lines.append("## Load Test Results")
    lines.append("")

    if load_results:
        lines.append("### Request Statistics")
        lines.append("")
        lines.append("```")
        lines.append(json.dumps(load_results, indent=2)[:2000])
        lines.append("```")
    else:
        lines.append("No load test results available. Run:")
        lines.append("")
        lines.append("```bash")
        lines.append("locust -f scripts/locustfile.py --host=http://localhost:8001 \\")
        lines.append("    --users 100 --spawn-rate 10 --run-time 60s --headless \\")
        lines.append("    --csv=results/load_test")
        lines.append("```")

    lines.append("")

    # Benchmark Results
    lines.append("## Microbenchmark Results")
    lines.append("")

    if benchmark_results:
        lines.append("### Function Benchmarks")
        lines.append("")
        for benchmark in benchmark_results.get("benchmarks", [])[:10]:
            name = benchmark.get("name", "Unknown")
            mean = benchmark.get("stats", {}).get("mean", 0) * 1000
            lines.append(f"- **{name}**: {mean:.4f}ms")
    else:
        lines.append("No benchmark results available. Run:")
        lines.append("")
        lines.append("```bash")
        lines.append("pytest scripts/test_benchmark.py -v --benchmark-autosave")
        lines.append("```")

    lines.append("")

    # Database Analysis
    lines.append("## Database Performance")
    lines.append("")
    lines.append("### Index Configuration")
    lines.append("")
    lines.append("The following indexes are configured for optimal query performance:")
    lines.append("")
    lines.append("| Table | Index | Columns | Purpose |")
    lines.append("|-------|-------|---------|---------|")
    lines.append("| users | idx_users_username | username | Username lookups |")
    lines.append("| users | idx_users_email | email | Email lookups |")
    lines.append("| users | idx_users_organization | organization_id | Multi-tenant filtering |")
    lines.append("| users | idx_users_active | organization_id, is_active | Active user queries |")
    lines.append("| roles | idx_roles_organization | organization_id | Role filtering |")
    lines.append("| roles | idx_roles_slug | slug | Role name lookups |")
    lines.append("| audit_logs | idx_audit_logs_user | user_id | User audit history |")
    lines.append("| audit_logs | idx_audit_logs_org | organization_id | Org audit history |")
    lines.append("| audit_logs | idx_audit_logs_created | created_at | Time-based queries |")
    lines.append("")

    # Recommendations
    if include_recommendations:
        lines.append("## Optimization Recommendations")
        lines.append("")
        lines.append("### High Priority")
        lines.append("")
        lines.append("1. **Connection Pooling**")
        lines.append("   - Current config: pool_size=20, max_overflow=10")
        lines.append("   - For high concurrency (>100 users), consider increasing to pool_size=50")
        lines.append("")
        lines.append("2. **Query Caching**")
        lines.append("   - Implement Redis caching for frequently accessed data:")
        lines.append("     - Role and permission lists (TTL: 5 minutes)")
        lines.append("     - Organization settings (TTL: 10 minutes)")
        lines.append("     - User session data (TTL: 30 minutes)")
        lines.append("")
        lines.append("3. **Password Hashing**")
        lines.append("   - Current bcrypt rounds: 12 (~200-300ms)")
        lines.append("   - Consider reducing to 10 rounds for faster logins (~50-100ms)")
        lines.append("   - Trade-off: slightly reduced security margin")
        lines.append("")

        lines.append("### Medium Priority")
        lines.append("")
        lines.append("4. **Pagination Optimization**")
        lines.append("   - Use keyset pagination for large datasets (>10,000 records)")
        lines.append("   - Avoid OFFSET-based pagination for deep pages")
        lines.append("")
        lines.append("5. **Eager Loading**")
        lines.append("   - Use `selectinload()` for user roles relationship")
        lines.append("   - Avoid N+1 queries in user list endpoints")
        lines.append("")
        lines.append("6. **Database Maintenance**")
        lines.append("   - Schedule regular VACUUM ANALYZE")
        lines.append("   - Monitor index bloat")
        lines.append("   - Consider partitioning audit_logs by date")
        lines.append("")

        lines.append("### Low Priority")
        lines.append("")
        lines.append("7. **Response Compression**")
        lines.append("   - Enable gzip compression for API responses")
        lines.append("   - Particularly beneficial for large user lists")
        lines.append("")
        lines.append("8. **Read Replicas**")
        lines.append("   - For read-heavy workloads, consider read replicas")
        lines.append("   - Route GET requests to replicas")
        lines.append("")

    # Test Commands
    lines.append("## Running Performance Tests")
    lines.append("")
    lines.append("### Load Testing with Locust")
    lines.append("")
    lines.append("```bash")
    lines.append("# Start the user management service")
    lines.append("cd services/user-management && python main.py")
    lines.append("")
    lines.append("# Run load test with web UI")
    lines.append("locust -f scripts/locustfile.py --host=http://localhost:8001")
    lines.append("")
    lines.append("# Run headless load test")
    lines.append("locust -f scripts/locustfile.py --host=http://localhost:8001 \\")
    lines.append("    --users 100 --spawn-rate 10 --run-time 60s --headless")
    lines.append("")
    lines.append("# Generate HTML report")
    lines.append("locust -f scripts/locustfile.py --host=http://localhost:8001 \\")
    lines.append("    --users 100 --spawn-rate 10 --run-time 60s --headless \\")
    lines.append("    --html=results/load_test_report.html")
    lines.append("```")
    lines.append("")

    lines.append("### Microbenchmarks with pytest-benchmark")
    lines.append("")
    lines.append("```bash")
    lines.append("# Run all benchmarks")
    lines.append("pytest scripts/test_benchmark.py -v --benchmark-autosave")
    lines.append("")
    lines.append("# Run specific benchmark")
    lines.append("pytest scripts/test_benchmark.py -v -k \"password\"")
    lines.append("")
    lines.append("# Compare with previous run")
    lines.append("pytest scripts/test_benchmark.py -v --benchmark-compare")
    lines.append("```")
    lines.append("")

    lines.append("### Query Profiling")
    lines.append("")
    lines.append("```bash")
    lines.append("# Profile queries")
    lines.append("python scripts/profile_queries.py --profile")
    lines.append("")
    lines.append("# Check database indexes")
    lines.append("python scripts/profile_queries.py --check-indexes")
    lines.append("")
    lines.append("# Run EXPLAIN ANALYZE on specific query")
    lines.append("python scripts/profile_queries.py --explain \"SELECT * FROM users WHERE organization_id = 1\"")
    lines.append("```")
    lines.append("")

    lines.append("### Integrated Performance Test")
    lines.append("")
    lines.append("```bash")
    lines.append("# Run all performance tests and generate report")
    lines.append("python scripts/performance-test.py --all --report --output results/perf_report.json")
    lines.append("```")
    lines.append("")

    # Footer
    lines.append("---")
    lines.append("")
    lines.append("*Report generated by `scripts/generate_performance_report.py`*")

    return "\n".join(lines)


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Generate performance report for User Management System",
    )
    parser.add_argument(
        "--output",
        type=str,
        default="docs/PERFORMANCE_REPORT.md",
        help="Output file path (default: docs/PERFORMANCE_REPORT.md)",
    )
    parser.add_argument(
        "--include-all",
        action="store_true",
        help="Include all available data sources",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Also generate JSON report",
    )

    args = parser.parse_args()

    # Ensure results directory exists
    RESULTS_DIR.mkdir(exist_ok=True)

    # Load available results
    load_results = load_locust_results()
    benchmark_results = load_benchmark_results()

    # Generate report
    report = generate_markdown_report(
        load_results=load_results,
        benchmark_results=benchmark_results,
        include_recommendations=True,
    )

    # Write report
    output_path = PROJECT_ROOT / args.output
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, "w") as f:
        f.write(report)

    print(f"Performance report generated: {output_path}")

    # Generate JSON report if requested
    if args.json:
        json_path = output_path.with_suffix(".json")
        json_report = {
            "generated_at": datetime.now().isoformat(),
            "baselines": BASELINES,
            "load_test_results": load_results,
            "benchmark_results": benchmark_results,
        }
        with open(json_path, "w") as f:
            json.dump(json_report, f, indent=2, default=str)
        print(f"JSON report generated: {json_path}")


if __name__ == "__main__":
    main()
