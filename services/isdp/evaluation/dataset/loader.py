"""
Dataset loader with versioning support.

Loads evaluation scenarios from files with version tracking and validation.
"""

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional

from pydantic import BaseModel, Field

from ..models.scenario import Scenario, ScenarioCategory

logger = logging.getLogger(__name__)


class DatasetVersion(BaseModel):
    """Dataset version metadata."""

    version: str = Field(..., description="Semantic version")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    description: str = Field("", description="Version description")
    scenario_count: int = Field(0, description="Number of scenarios")
    changes: list[str] = Field(default_factory=list, description="Changes from previous version")


class DatasetLoader:
    """Loads and manages evaluation datasets with versioning."""

    def __init__(self, base_path: Optional[Path] = None):
        """Initialize dataset loader.

        Args:
            base_path: Base directory for dataset files. Defaults to data/evaluation/.
        """
        if base_path is None:
            base_path = (
                Path(__file__).parent.parent.parent.parent.parent.parent / "data" / "evaluation"
            )
        self.base_path = Path(base_path)
        self._scenarios: dict[str, Scenario] = {}
        self._version: Optional[DatasetVersion] = None

    @property
    def version(self) -> Optional[DatasetVersion]:
        """Get current dataset version."""
        return self._version

    @property
    def scenarios(self) -> list[Scenario]:
        """Get all loaded scenarios."""
        return list(self._scenarios.values())

    def load(self, version: Optional[str] = None) -> list[Scenario]:
        """Load scenarios from dataset files.

        Args:
            version: Specific version to load. None loads latest.

        Returns:
            List of loaded scenarios.
        """
        version_dir = self._get_version_dir(version)
        if not version_dir.exists():
            logger.warning(f"Dataset directory not found: {version_dir}")
            return []

        # Load version metadata
        version_file = version_dir / "version.json"
        if version_file.exists():
            with open(version_file) as f:
                self._version = DatasetVersion(**json.load(f))
        else:
            self._version = DatasetVersion(version=version or "1.0.0")

        # Load scenarios from category directories
        self._scenarios = {}
        for category in ScenarioCategory:
            category_dir = version_dir / category.value
            if category_dir.exists():
                self._load_category(category_dir)

        # Also load from scenarios.json if present
        scenarios_file = version_dir / "scenarios.json"
        if scenarios_file.exists():
            self._load_scenarios_file(scenarios_file)

        logger.info(f"Loaded {len(self._scenarios)} scenarios from version {self._version.version}")
        return self.scenarios

    def _get_version_dir(self, version: Optional[str]) -> Path:
        """Get directory for a specific version."""
        if version:
            return self.base_path / f"v{version}"

        # Find latest version
        if not self.base_path.exists():
            return self.base_path / "v1.0.0"

        versions = [
            d.name for d in self.base_path.iterdir() if d.is_dir() and d.name.startswith("v")
        ]
        if not versions:
            return self.base_path / "v1.0.0"

        latest = sorted(versions, key=lambda v: [int(x) for x in v[1:].split(".")])[-1]
        return self.base_path / latest

    def _load_category(self, category_dir: Path) -> None:
        """Load scenarios from a category directory."""
        for scenario_file in category_dir.glob("*.json"):
            try:
                with open(scenario_file) as f:
                    data = json.load(f)
                    if isinstance(data, list):
                        for item in data:
                            scenario = Scenario(**item)
                            self._scenarios[scenario.id] = scenario
                    else:
                        scenario = Scenario(**data)
                        self._scenarios[scenario.id] = scenario
            except Exception as e:
                logger.error(f"Failed to load scenario from {scenario_file}: {e}")

    def _load_scenarios_file(self, filepath: Path) -> None:
        """Load scenarios from a single file."""
        try:
            with open(filepath) as f:
                data = json.load(f)
                scenarios = data.get("scenarios", data) if isinstance(data, dict) else data
                for item in scenarios:
                    scenario = Scenario(**item)
                    self._scenarios[scenario.id] = scenario
        except Exception as e:
            logger.error(f"Failed to load scenarios from {filepath}: {e}")

    def get_by_id(self, scenario_id: str) -> Optional[Scenario]:
        """Get scenario by ID."""
        return self._scenarios.get(scenario_id)

    def get_by_category(self, category: ScenarioCategory) -> list[Scenario]:
        """Get scenarios by category."""
        return [s for s in self._scenarios.values() if s.category == category]

    def get_by_difficulty(self, difficulty: str) -> list[Scenario]:
        """Get scenarios by difficulty level."""
        return [s for s in self._scenarios.values() if s.difficulty.value == difficulty]

    def get_by_tags(self, tags: list[str]) -> list[Scenario]:
        """Get scenarios matching any of the given tags."""
        tag_set = set(tags)
        return [s for s in self._scenarios.values() if tag_set.intersection(s.tags)]

    def validate(self) -> tuple[bool, list[str]]:
        """Validate all loaded scenarios.

        Returns:
            Tuple of (is_valid, list of error messages).
        """
        errors: list[str] = []

        # Check for duplicate IDs
        ids = [s.id for s in self._scenarios.values()]
        duplicates = [id for id in ids if ids.count(id) > 1]
        if duplicates:
            errors.append(f"Duplicate scenario IDs: {set(duplicates)}")

        # Validate each scenario
        for scenario in self._scenarios.values():
            # Check required fields
            if not scenario.input.user_query and not scenario.input.alarms:
                errors.append(f"Scenario {scenario.id}: Missing input (query or alarms)")

            # Validate rubric weights sum to 1
            total_weight = sum(d.weight for d in scenario.rubric.dimensions)
            if abs(total_weight - 1.0) > 0.01:
                errors.append(
                    f"Scenario {scenario.id}: Rubric weights sum to {total_weight}, expected 1.0"
                )

        return len(errors) == 0, errors

    def save_version(
        self, version: str, description: str = "", changes: Optional[list[str]] = None
    ) -> None:
        """Save current scenarios as a new version.

        Args:
            version: Version string (e.g., "1.1.0")
            description: Version description
            changes: List of changes from previous version
        """
        version_dir = self.base_path / f"v{version}"
        version_dir.mkdir(parents=True, exist_ok=True)

        # Group scenarios by category
        by_category: dict[ScenarioCategory, list[Scenario]] = {}
        for scenario in self._scenarios.values():
            by_category.setdefault(scenario.category, []).append(scenario)

        # Save each category
        for category, scenarios in by_category.items():
            category_dir = version_dir / category.value
            category_dir.mkdir(exist_ok=True)

            with open(category_dir / "scenarios.json", "w") as f:
                json.dump([s.model_dump() for s in scenarios], f, indent=2, default=str)

        # Save version metadata
        version_meta = DatasetVersion(
            version=version,
            description=description,
            scenario_count=len(self._scenarios),
            changes=changes or [],
        )
        with open(version_dir / "version.json", "w") as f:
            json.dump(version_meta.model_dump(), f, indent=2, default=str)

        self._version = version_meta
        logger.info(f"Saved dataset version {version} with {len(self._scenarios)} scenarios")
