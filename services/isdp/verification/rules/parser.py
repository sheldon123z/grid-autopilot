"""
Rule parser and loader.

Parses verification rules from various formats (JSON, YAML) and loads them
into the rule engine.
"""

import json
import logging
from pathlib import Path
from typing import Optional

import yaml

from ..models.rule import Rule, RuleType

logger = logging.getLogger(__name__)


class RuleParser:
    """Parses and loads verification rules from files."""

    def __init__(self, rules_dir: Optional[Path] = None):
        """Initialize rule parser.

        Args:
            rules_dir: Directory containing rule files. Defaults to data/rules/.
        """
        if rules_dir is None:
            rules_dir = Path(__file__).parent.parent.parent.parent.parent / "data" / "rules"
        self.rules_dir = Path(rules_dir)
        self._rules: dict[str, Rule] = {}

    @property
    def rules(self) -> list[Rule]:
        """Get all loaded rules."""
        return list(self._rules.values())

    def load_all(self) -> list[Rule]:
        """Load all rules from the rules directory.

        Returns:
            List of loaded rules
        """
        if not self.rules_dir.exists():
            logger.warning(f"Rules directory not found: {self.rules_dir}")
            return []

        # Load from JSON files
        for json_file in self.rules_dir.glob("**/*.json"):
            self._load_json_file(json_file)

        # Load from YAML files
        for yaml_file in self.rules_dir.glob("**/*.yaml"):
            self._load_yaml_file(yaml_file)
        for yml_file in self.rules_dir.glob("**/*.yml"):
            self._load_yaml_file(yml_file)

        logger.info(f"Loaded {len(self._rules)} rules from {self.rules_dir}")
        return self.rules

    def _load_json_file(self, filepath: Path) -> None:
        """Load rules from a JSON file."""
        try:
            with open(filepath) as f:
                data = json.load(f)

            rules = data if isinstance(data, list) else data.get("rules", [data])
            for rule_data in rules:
                rule = self._parse_rule(rule_data)
                if rule:
                    self._rules[rule.id] = rule
        except Exception as e:
            logger.error(f"Failed to load rules from {filepath}: {e}")

    def _load_yaml_file(self, filepath: Path) -> None:
        """Load rules from a YAML file."""
        try:
            with open(filepath) as f:
                data = yaml.safe_load(f)

            if data is None:
                return

            rules = data if isinstance(data, list) else data.get("rules", [data])
            for rule_data in rules:
                rule = self._parse_rule(rule_data)
                if rule:
                    self._rules[rule.id] = rule
        except Exception as e:
            logger.error(f"Failed to load rules from {filepath}: {e}")

    def _parse_rule(self, data: dict) -> Optional[Rule]:
        """Parse a single rule from dictionary.

        Args:
            data: Rule data dictionary

        Returns:
            Parsed Rule or None if invalid
        """
        try:
            # Validate required fields
            if "id" not in data or "name" not in data:
                logger.warning(f"Rule missing required fields: {data}")
                return None

            # Convert type string to enum
            if "type" in data and isinstance(data["type"], str):
                data["type"] = RuleType(data["type"])

            return Rule(**data)
        except Exception as e:
            logger.error(f"Failed to parse rule: {e}")
            return None

    def load_from_string(self, content: str, format: str = "json") -> list[Rule]:
        """Load rules from a string.

        Args:
            content: Rule content as string
            format: Content format ('json' or 'yaml')

        Returns:
            List of parsed rules
        """
        rules = []

        try:
            if format == "json":
                data = json.loads(content)
            elif format in ("yaml", "yml"):
                data = yaml.safe_load(content)
            else:
                raise ValueError(f"Unsupported format: {format}")

            rule_list = data if isinstance(data, list) else data.get("rules", [data])
            for rule_data in rule_list:
                rule = self._parse_rule(rule_data)
                if rule:
                    rules.append(rule)
                    self._rules[rule.id] = rule

        except Exception as e:
            logger.error(f"Failed to parse rules from string: {e}")

        return rules

    def get_by_id(self, rule_id: str) -> Optional[Rule]:
        """Get a rule by its ID."""
        return self._rules.get(rule_id)

    def get_by_type(self, rule_type: RuleType) -> list[Rule]:
        """Get all rules of a specific type."""
        return [r for r in self._rules.values() if r.type == rule_type]

    def validate_rules(self) -> tuple[bool, list[str]]:
        """Validate all loaded rules for consistency.

        Returns:
            Tuple of (is_valid, list of error messages)
        """
        errors = []

        # Check for duplicate IDs (shouldn't happen since we use dict)
        ids = [r.id for r in self._rules.values()]
        if len(ids) != len(set(ids)):
            errors.append("Duplicate rule IDs detected")

        # Validate each rule
        for rule in self._rules.values():
            # Check conditions are not empty
            if not rule.conditions:
                errors.append(f"Rule {rule.id} has no conditions")

            # Check action is valid
            if not rule.action.message:
                errors.append(f"Rule {rule.id} has empty action message")

        return len(errors) == 0, errors

    def export_to_json(self, filepath: Path) -> None:
        """Export all rules to a JSON file.

        Args:
            filepath: Path to output file
        """
        rules_data = [r.model_dump() for r in self._rules.values()]
        with open(filepath, "w") as f:
            json.dump({"rules": rules_data}, f, indent=2, default=str)

        logger.info(f"Exported {len(rules_data)} rules to {filepath}")
