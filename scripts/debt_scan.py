#!/usr/bin/env python3
"""
Technical Debt Scanner CLI.

Usage:
    python scripts/debt_scan.py                    # Scan services/ and shared/
    python scripts/debt_scan.py --paths src/ lib/  # Custom paths
    python scripts/debt_scan.py --quick            # Quick scan (TODO + smells only)
    python scripts/debt_scan.py --report           # Generate reports
    python scripts/debt_scan.py --json             # Output JSON to stdout
"""

import argparse
import json
import sys
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(
        description="Technical Debt Scanner for Grid AutoPilot",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
    # Full scan with default paths
    python scripts/debt_scan.py

    # Quick scan (faster, less comprehensive)
    python scripts/debt_scan.py --quick

    # Scan specific paths
    python scripts/debt_scan.py --paths services/isdp/ shared/

    # Generate reports in multiple formats
    python scripts/debt_scan.py --report --output-dir reports/

    # JSON output for CI integration
    python scripts/debt_scan.py --json > debt.json
        """,
    )

    parser.add_argument(
        "--paths",
        nargs="+",
        default=["services/", "shared/"],
        help="Paths to scan (default: services/ shared/)",
    )
    parser.add_argument(
        "--quick",
        action="store_true",
        help="Run quick scan (TODO and smells only)",
    )
    parser.add_argument(
        "--report",
        action="store_true",
        help="Generate report files",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path(".debt/reports"),
        help="Output directory for reports (default: .debt/reports)",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output JSON to stdout",
    )
    parser.add_argument(
        "--save",
        action="store_true",
        help="Save snapshot to registry",
    )
    parser.add_argument(
        "--cc-threshold",
        type=int,
        default=10,
        help="Cyclomatic complexity threshold (default: 10)",
    )
    parser.add_argument(
        "--mi-threshold",
        type=float,
        default=20.0,
        help="Maintainability index threshold (default: 20.0)",
    )
    parser.add_argument(
        "--no-deps",
        action="store_true",
        help="Skip dependency vulnerability check",
    )
    parser.add_argument(
        "--no-complexity",
        action="store_true",
        help="Skip complexity analysis",
    )
    parser.add_argument(
        "--github-summary",
        action="store_true",
        help="Output GitHub Actions step summary",
    )

    args = parser.parse_args()

    # Add project root to path
    project_root = Path(__file__).parent.parent
    sys.path.insert(0, str(project_root))

    # Import after path setup
    from shared.debt.detection import DebtScanner
    from shared.debt.registry import DebtRegistry
    from shared.debt.reporter import DebtReporter
    from shared.debt.metrics import DebtMetrics

    # Validate paths
    valid_paths = []
    for path_str in args.paths:
        path = project_root / path_str
        if path.exists():
            valid_paths.append(str(path))
        else:
            print(f"Warning: Path not found: {path_str}", file=sys.stderr)

    if not valid_paths:
        print("Error: No valid paths to scan", file=sys.stderr)
        return 1

    # Initialize scanner
    scanner = DebtScanner(
        cc_threshold=args.cc_threshold,
        mi_threshold=args.mi_threshold,
        enable_dependencies=not args.no_deps,
        enable_complexity=not args.no_complexity,
    )

    # Initialize registry for history
    registry = DebtRegistry(project_root / ".debt")
    previous = registry.load_snapshot("latest")

    # Run scan
    print("=" * 60)
    print("Grid AutoPilot - Technical Debt Scanner")
    print("=" * 60)
    print()

    if args.quick:
        print("Running quick scan...")
        snapshot = scanner.scan_quick(valid_paths)
    else:
        print(f"Scanning paths: {', '.join(args.paths)}")
        snapshot = scanner.scan(valid_paths, previous_snapshot=previous)

    # Merge with history
    snapshot = registry.merge_snapshots(snapshot, previous)
    snapshot.calculate_statistics()

    print()
    print(f"Health Score: {snapshot.health_score:.1f}/100")
    print(f"Total Items:  {snapshot.total_items}")
    print(f"Trend:        {snapshot.trend}")
    print()

    # Output by severity
    print("By Severity:")
    for severity, count in sorted(snapshot.items_by_severity.items()):
        print(f"  {severity}: {count}")
    print()

    # Output by category
    print("By Category:")
    for category, count in sorted(snapshot.items_by_category.items()):
        print(f"  {category}: {count}")
    print()

    # JSON output
    if args.json:
        print(snapshot.model_dump_json(indent=2))
        return 0

    # Save snapshot
    if args.save:
        path = registry.save_snapshot(snapshot)
        print(f"Snapshot saved to: {path}")

    # Generate reports
    if args.report:
        reporter = DebtReporter(snapshot)
        paths = reporter.save(args.output_dir, formats=["json", "md", "html"])
        print(f"Reports generated:")
        for p in paths:
            print(f"  - {p}")

    # GitHub Actions summary
    if args.github_summary:
        import os
        summary_file = os.environ.get("GITHUB_STEP_SUMMARY")
        if summary_file:
            summary = registry.export_for_github_summary(snapshot)
            with open(summary_file, "a") as f:
                f.write(summary)
            print("GitHub summary written")

    # Export metrics
    metrics = DebtMetrics()
    metrics.update_from_snapshot(snapshot)
    summary = metrics.get_summary(snapshot)

    print("=" * 60)
    print(f"Scan complete!")
    print(f"  Auto-fixable items: {summary['auto_fixable_count']}")
    print(f"  Critical issues:    {summary['critical_count']}")
    print(f"  High issues:        {summary['high_count']}")
    print("=" * 60)

    # Return non-zero if critical issues found
    if summary["critical_count"] > 0:
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
