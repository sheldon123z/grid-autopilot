#!/usr/bin/env python3
"""
Technical Debt Scanner CLI.

Usage:
    python scripts/debt_scan.py                    # Scan services/ and shared/
    python scripts/debt_scan.py --paths src/ lib/  # Custom paths
    python scripts/debt_scan.py --quick            # Quick scan (TODO + smells only)
    python scripts/debt_scan.py --report           # Generate reports
    python scripts/debt_scan.py --json             # Output JSON to stdout
    python scripts/debt_scan.py --phase 1          # Scan Phase 1 services
    python scripts/debt_scan.py --service isdp-chat  # Scan specific service
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Optional

import yaml


def load_phase_config(project_root: Path) -> dict:
    """Load phase configuration from YAML file."""
    config_file = project_root / "configs" / "quality" / "phases.yaml"
    if config_file.exists():
        with open(config_file) as f:
            return yaml.safe_load(f)
    return {}


def get_phase_services(config: dict, phase: int) -> list[str]:
    """Get service paths for a specific phase."""
    phases = config.get("phases", {})
    phase_config = phases.get(phase, {})
    services = phase_config.get("services", [])
    return [s["path"] for s in services]


def get_phase_threshold(config: dict, phase: int) -> int:
    """Get health score threshold for a phase."""
    phases = config.get("phases", {})
    phase_config = phases.get(phase, {})
    return phase_config.get("thresholds", {}).get("health_score", 60)


def find_service_path(config: dict, service_name: str) -> Optional[str]:
    """Find service path by name across all phases."""
    for phase_num, phase_config in config.get("phases", {}).items():
        for service in phase_config.get("services", []):
            if service.get("name") == service_name:
                return service.get("path")
    return None


def update_progress_file(
    project_root: Path,
    service: str,
    status: str,
    health_score: float = 0,
) -> None:
    """Update the progress.json file with scan results."""
    import datetime

    progress_file = project_root / ".debt" / "progress.json"
    if not progress_file.exists():
        return

    try:
        with open(progress_file) as f:
            progress = json.load(f)

        if status == "completed":
            if service not in progress.get("completed_services", []):
                progress.setdefault("completed_services", []).append(service)
            if service in progress.get("pending_services", []):
                progress["pending_services"].remove(service)
            progress.setdefault("results", {})[service] = {
                "health_score": health_score,
                "scanned_at": datetime.datetime.utcnow().isoformat() + "Z",
            }

        progress["last_updated"] = datetime.datetime.utcnow().isoformat() + "Z"

        with open(progress_file, "w") as f:
            json.dump(progress, f, indent=2)
    except Exception:
        pass  # Ignore progress update errors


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
    parser.add_argument(
        "--phase",
        type=int,
        choices=[1, 2, 3, 4, 5],
        help="Scan services for a specific phase (1-5)",
    )
    parser.add_argument(
        "--service",
        type=str,
        help="Scan a specific service by name (e.g., isdp-chat)",
    )
    parser.add_argument(
        "--update-progress",
        action="store_true",
        help="Update progress.json after scan (for phase scanning)",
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

    # Load phase configuration
    phase_config = load_phase_config(project_root)

    # Determine paths to scan
    scan_paths = args.paths

    # Handle --phase argument
    if args.phase:
        phase_services = get_phase_services(phase_config, args.phase)
        if phase_services:
            scan_paths = phase_services
            print(f"Scanning Phase {args.phase} services...")
        else:
            print(f"Warning: No services found for Phase {args.phase}", file=sys.stderr)

    # Handle --service argument
    if args.service:
        service_path = find_service_path(phase_config, args.service)
        if service_path:
            scan_paths = [service_path]
            print(f"Scanning service: {args.service} ({service_path})")
        else:
            print(f"Warning: Service not found: {args.service}", file=sys.stderr)
            # Try using it as a direct path
            scan_paths = [args.service]

    # Validate paths
    valid_paths = []
    for path_str in scan_paths:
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
        print("Reports generated:")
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
    print("Scan complete!")
    print(f"  Auto-fixable items: {summary['auto_fixable_count']}")
    print(f"  Critical issues:    {summary['critical_count']}")
    print(f"  High issues:        {summary['high_count']}")
    print("=" * 60)

    # Update progress file if requested
    if args.update_progress and (args.service or args.phase):
        service_path = scan_paths[0] if len(scan_paths) == 1 else None
        if service_path:
            update_progress_file(
                project_root,
                service_path,
                "completed",
                snapshot.health_score,
            )

    # Check against phase threshold
    if args.phase:
        threshold = get_phase_threshold(phase_config, args.phase)
        if snapshot.health_score < threshold:
            print(
                f"\nWARNING: Health score {snapshot.health_score:.1f} "
                f"is below Phase {args.phase} threshold of {threshold}"
            )
            return 1

    # Return non-zero if critical issues found
    if summary["critical_count"] > 0:
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
