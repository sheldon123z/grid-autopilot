"""
CLI tool for evaluation dataset management.

Usage:
    python -m services.isdp.evaluation.dataset.cli validate [--version VERSION]
    python -m services.isdp.evaluation.dataset.cli stats [--version VERSION]
    python -m services.isdp.evaluation.dataset.cli export --output FILE [--version VERSION]
"""

import argparse
import json
import sys
from pathlib import Path

from ..models.scenario import DifficultyLevel, ScenarioCategory
from .loader import DatasetLoader


def validate_command(args: argparse.Namespace) -> int:
    """Validate dataset integrity."""
    loader = DatasetLoader()
    scenarios = loader.load(args.version)

    if not scenarios:
        print(f"No scenarios found for version {args.version or 'latest'}")
        return 1

    is_valid, errors = loader.validate()

    print(f"Dataset Version: {loader.version.version if loader.version else 'unknown'}")
    print(f"Total Scenarios: {len(scenarios)}")
    print()

    if is_valid:
        print("Validation: PASSED")
        return 0
    else:
        print("Validation: FAILED")
        print("\nErrors:")
        for error in errors:
            print(f"  - {error}")
        return 1


def stats_command(args: argparse.Namespace) -> int:
    """Display dataset statistics."""
    loader = DatasetLoader()
    scenarios = loader.load(args.version)

    if not scenarios:
        print(f"No scenarios found for version {args.version or 'latest'}")
        return 1

    print(f"Dataset Version: {loader.version.version if loader.version else 'unknown'}")
    print(f"Total Scenarios: {len(scenarios)}")
    print()

    # By category
    print("By Category:")
    for category in ScenarioCategory:
        count = len(loader.get_by_category(category))
        print(f"  {category.value}: {count}")
    print()

    # By difficulty
    print("By Difficulty:")
    for difficulty in DifficultyLevel:
        count = len(loader.get_by_difficulty(difficulty.value))
        print(f"  {difficulty.value}: {count}")
    print()

    # Collect all tags
    all_tags: dict[str, int] = {}
    for scenario in scenarios:
        for tag in scenario.tags:
            all_tags[tag] = all_tags.get(tag, 0) + 1

    print("Top Tags:")
    for tag, count in sorted(all_tags.items(), key=lambda x: -x[1])[:10]:
        print(f"  {tag}: {count}")

    return 0


def export_command(args: argparse.Namespace) -> int:
    """Export dataset to a single JSON file."""
    loader = DatasetLoader()
    scenarios = loader.load(args.version)

    if not scenarios:
        print(f"No scenarios found for version {args.version or 'latest'}")
        return 1

    output = {
        "version": loader.version.model_dump() if loader.version else None,
        "scenarios": [s.model_dump() for s in scenarios],
    }

    output_path = Path(args.output)
    with open(output_path, "w") as f:
        json.dump(output, f, indent=2, default=str)

    print(f"Exported {len(scenarios)} scenarios to {output_path}")
    return 0


def main() -> int:
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Evaluation dataset management CLI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    # Validate command
    validate_parser = subparsers.add_parser("validate", help="Validate dataset integrity")
    validate_parser.add_argument("--version", "-v", help="Specific version to validate")
    validate_parser.set_defaults(func=validate_command)

    # Stats command
    stats_parser = subparsers.add_parser("stats", help="Display dataset statistics")
    stats_parser.add_argument("--version", "-v", help="Specific version")
    stats_parser.set_defaults(func=stats_command)

    # Export command
    export_parser = subparsers.add_parser("export", help="Export dataset to JSON file")
    export_parser.add_argument("--output", "-o", required=True, help="Output file path")
    export_parser.add_argument("--version", "-v", help="Specific version to export")
    export_parser.set_defaults(func=export_command)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
