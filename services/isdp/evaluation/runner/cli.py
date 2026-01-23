"""
CLI for running evaluation benchmarks.

Usage:
    python -m services.isdp.evaluation.runner.cli run [options]
"""

import argparse
import asyncio
import json
import sys
from pathlib import Path

from .benchmark import BenchmarkConfig, BenchmarkRunner


def _build_config(args: argparse.Namespace) -> BenchmarkConfig:
    return BenchmarkConfig(
        parallel_workers=args.parallel_workers,
        timeout_seconds=args.timeout_seconds,
        save_results=not args.no_save,
        results_dir=args.results_dir,
        compare_baseline=args.compare_baseline,
        baseline_version=args.baseline_version,
        categories=args.categories or None,
        regression_threshold=args.regression_threshold,
    )


def run_command(args: argparse.Namespace) -> int:
    """Run benchmark suite and emit results."""
    config = _build_config(args)
    runner = BenchmarkRunner(config=config)

    result = asyncio.run(runner.run(dataset_version=args.dataset_version))

    if args.output_json:
        output_path = Path(args.output_json)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "w") as f:
            json.dump(result.model_dump(), f, indent=2, default=str)

    if args.set_baseline:
        baseline_path = Path(config.results_dir) / f"baseline_{args.set_baseline}.json"
        baseline_path.parent.mkdir(parents=True, exist_ok=True)
        with open(baseline_path, "w") as f:
            json.dump(result.model_dump(), f, indent=2, default=str)

    if args.print_markdown:
        print(result.to_markdown())
    else:
        print(
            f"Benchmark {result.run_id} completed: "
            f"{result.passed_scenarios}/{result.total_scenarios} passed "
            f"(score {result.overall_score:.2%})"
        )

    if result.regressions:
        print("\nRegressions detected:")
        for reg in result.regressions:
            print(f"  - {reg}")
        return 2

    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run agent evaluation benchmarks",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    run_parser = subparsers.add_parser("run", help="Run benchmark suite")
    run_parser.add_argument("--dataset-version", help="Dataset version to use")
    run_parser.add_argument(
        "--categories",
        nargs="+",
        help="Benchmark categories to run (space-separated)",
    )
    run_parser.add_argument("--parallel-workers", type=int, default=4)
    run_parser.add_argument("--timeout-seconds", type=float, default=300.0)
    run_parser.add_argument("--results-dir", default="data/evaluation/results")
    run_parser.add_argument("--no-save", action="store_true", help="Disable result persistence")
    run_parser.add_argument("--compare-baseline", action="store_true")
    run_parser.add_argument("--baseline-version", help="Baseline version for regression comparison")
    run_parser.add_argument("--regression-threshold", type=float, default=0.05)
    run_parser.add_argument("--output-json", help="Write results JSON to path")
    run_parser.add_argument("--set-baseline", help="Save run as baseline with given version")
    run_parser.add_argument("--print-markdown", action="store_true")
    run_parser.set_defaults(func=run_command)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
