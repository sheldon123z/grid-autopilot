"""
Response Parser for ISDP LLM Engine.

Provides utilities for parsing and extracting structured data from LLM responses,
including JSON extraction, action parsing, and validation.
"""

import json
import logging
import re
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Generic, Optional, TypeVar

logger = logging.getLogger(__name__)

T = TypeVar("T")


class ParseError(Exception):
    """Base exception for parsing errors."""

    pass


class JSONParseError(ParseError):
    """Raised when JSON parsing fails."""

    pass


class ValidationError(ParseError):
    """Raised when validation fails."""

    pass


class ActionType(str, Enum):
    """Action type enumeration for extracted actions."""

    SWITCH = "switch"
    ADJUST = "adjust"
    MONITOR = "monitor"
    NOTIFY = "notify"
    VERIFY = "verify"
    ISOLATE = "isolate"
    RESTORE = "restore"
    TRANSFER = "transfer"
    START = "start"
    STOP = "stop"
    UNKNOWN = "unknown"


@dataclass
class ExtractedAction:
    """Represents an extracted action from LLM response."""

    action_type: ActionType
    target: str
    parameters: dict[str, Any] = field(default_factory=dict)
    priority: int = 0
    preconditions: list[str] = field(default_factory=list)
    expected_result: Optional[str] = None
    safety_notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "action_type": self.action_type.value,
            "target": self.target,
            "parameters": self.parameters,
            "priority": self.priority,
            "preconditions": self.preconditions,
            "expected_result": self.expected_result,
            "safety_notes": self.safety_notes,
        }


@dataclass
class ParseResult(Generic[T]):
    """Result of parsing operation."""

    success: bool
    data: Optional[T] = None
    raw_text: str = ""
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "success": self.success,
            "data": self.data,
            "raw_text": self.raw_text,
            "errors": self.errors,
            "warnings": self.warnings,
            "metadata": self.metadata,
        }


class ResponseParser:
    """
    Parser for extracting structured data from LLM responses.
    """

    # Regex patterns for common extractions
    JSON_BLOCK_PATTERN = re.compile(r"```(?:json)?\s*\n?([\s\S]*?)\n?```", re.IGNORECASE)
    JSON_OBJECT_PATTERN = re.compile(r"\{[\s\S]*\}", re.MULTILINE)
    JSON_ARRAY_PATTERN = re.compile(r"\[[\s\S]*\]", re.MULTILINE)

    # Action extraction patterns
    ACTION_PATTERNS = {
        ActionType.SWITCH: re.compile(
            r"(?:open|close|switch|operate)\s+(?:the\s+)?([^,\.\n]+)", re.IGNORECASE
        ),
        ActionType.ADJUST: re.compile(
            r"(?:adjust|set|change|modify)\s+(?:the\s+)?([^,\.\n]+?)\s+(?:to|by)\s+([^,\.\n]+)",
            re.IGNORECASE,
        ),
        ActionType.MONITOR: re.compile(
            r"(?:monitor|watch|observe|check)\s+(?:the\s+)?([^,\.\n]+)", re.IGNORECASE
        ),
        ActionType.VERIFY: re.compile(
            r"(?:verify|confirm|ensure|check)\s+(?:that\s+)?([^,\.\n]+)", re.IGNORECASE
        ),
        ActionType.ISOLATE: re.compile(
            r"(?:isolate|disconnect|separate)\s+(?:the\s+)?([^,\.\n]+)", re.IGNORECASE
        ),
        ActionType.RESTORE: re.compile(
            r"(?:restore|reconnect|re-energize)\s+(?:the\s+)?([^,\.\n]+)", re.IGNORECASE
        ),
    }

    def __init__(self):
        """Initialize the response parser."""
        self._validators: dict[str, callable] = {}

    def register_validator(self, name: str, validator: callable) -> None:
        """
        Register a custom validator.

        Args:
            name: Validator name
            validator: Callable that takes data and returns (is_valid, errors)
        """
        self._validators[name] = validator

    def extract_json(
        self,
        text: str,
        strict: bool = False,
    ) -> ParseResult[dict | list]:
        """
        Extract JSON from LLM response text.

        Handles various formats including:
        - JSON code blocks (```json ... ```)
        - Naked JSON objects {...}
        - Naked JSON arrays [...]

        Args:
            text: Response text to parse
            strict: If True, fail on any parse error; if False, try fallbacks

        Returns:
            ParseResult with extracted JSON data
        """
        errors = []
        warnings = []

        # Try code block first
        code_blocks = self.JSON_BLOCK_PATTERN.findall(text)
        if code_blocks:
            for block in code_blocks:
                try:
                    data = json.loads(block.strip())
                    return ParseResult(
                        success=True,
                        data=data,
                        raw_text=text,
                        metadata={"extraction_method": "code_block"},
                    )
                except json.JSONDecodeError as e:
                    errors.append(f"JSON code block parse error: {e}")

        # Try naked JSON object
        object_matches = self.JSON_OBJECT_PATTERN.findall(text)
        if object_matches:
            # Try the longest match first (most complete JSON)
            for match in sorted(object_matches, key=len, reverse=True):
                try:
                    data = json.loads(match)
                    return ParseResult(
                        success=True,
                        data=data,
                        raw_text=text,
                        warnings=["Extracted JSON without code block markers"],
                        metadata={"extraction_method": "naked_object"},
                    )
                except json.JSONDecodeError:
                    continue

        # Try naked JSON array
        array_matches = self.JSON_ARRAY_PATTERN.findall(text)
        if array_matches:
            for match in sorted(array_matches, key=len, reverse=True):
                try:
                    data = json.loads(match)
                    return ParseResult(
                        success=True,
                        data=data,
                        raw_text=text,
                        warnings=["Extracted JSON array without code block markers"],
                        metadata={"extraction_method": "naked_array"},
                    )
                except json.JSONDecodeError:
                    continue

        # Try to repair common JSON issues if not strict
        if not strict:
            repaired = self._repair_json(text)
            if repaired:
                try:
                    data = json.loads(repaired)
                    return ParseResult(
                        success=True,
                        data=data,
                        raw_text=text,
                        warnings=["JSON was repaired before parsing"],
                        metadata={"extraction_method": "repaired"},
                    )
                except json.JSONDecodeError as e:
                    errors.append(f"Repaired JSON still invalid: {e}")

        errors.append("No valid JSON found in response")
        return ParseResult(
            success=False,
            raw_text=text,
            errors=errors,
            warnings=warnings,
        )

    def _repair_json(self, text: str) -> Optional[str]:
        """
        Attempt to repair common JSON issues.

        Args:
            text: Text that may contain broken JSON

        Returns:
            Repaired JSON string or None if repair failed
        """
        # Find potential JSON boundaries
        start = text.find("{")
        if start == -1:
            start = text.find("[")
        if start == -1:
            return None

        end = text.rfind("}")
        if end == -1:
            end = text.rfind("]")
        if end == -1:
            return None

        json_text = text[start : end + 1]

        # Common repairs
        repairs = [
            # Fix trailing commas
            (r",\s*([}\]])", r"\1"),
            # Fix single quotes to double quotes
            (r"'([^']*)':", r'"\1":'),
            (r":\s*'([^']*)'", r': "\1"'),
            # Fix unquoted keys
            (r"(\{|\,)\s*([a-zA-Z_][a-zA-Z0-9_]*)\s*:", r'\1 "\2":'),
            # Fix Python True/False/None
            (r"\bTrue\b", "true"),
            (r"\bFalse\b", "false"),
            (r"\bNone\b", "null"),
        ]

        for pattern, replacement in repairs:
            json_text = re.sub(pattern, replacement, json_text)

        return json_text

    def extract_actions(self, text: str) -> ParseResult[list[ExtractedAction]]:
        """
        Extract actions from LLM response text.

        Args:
            text: Response text to parse

        Returns:
            ParseResult with list of extracted actions
        """
        actions = []
        warnings = []

        # First try to extract from JSON structure
        json_result = self.extract_json(text, strict=False)
        if json_result.success and json_result.data:
            json_actions = self._extract_actions_from_json(json_result.data)
            if json_actions:
                return ParseResult(
                    success=True,
                    data=json_actions,
                    raw_text=text,
                    metadata={"extraction_method": "json"},
                )

        # Fall back to pattern matching
        for action_type, pattern in self.ACTION_PATTERNS.items():
            matches = pattern.findall(text)
            for match in matches:
                if isinstance(match, tuple):
                    target = match[0].strip()
                    params = {"value": match[1].strip()} if len(match) > 1 else {}
                else:
                    target = match.strip()
                    params = {}

                actions.append(
                    ExtractedAction(
                        action_type=action_type,
                        target=target,
                        parameters=params,
                    )
                )

        if not actions:
            warnings.append("No actions could be extracted from response")

        return ParseResult(
            success=len(actions) > 0,
            data=actions,
            raw_text=text,
            warnings=warnings,
            metadata={"extraction_method": "pattern_matching"},
        )

    def _extract_actions_from_json(
        self,
        data: dict | list,
    ) -> list[ExtractedAction]:
        """Extract actions from parsed JSON data."""
        actions = []

        # Handle list of actions
        if isinstance(data, list):
            for item in data:
                if isinstance(item, dict):
                    action = self._parse_action_dict(item)
                    if action:
                        actions.append(action)

        # Handle dict with actions key
        elif isinstance(data, dict):
            # Look for action-related keys
            action_keys = [
                "actions",
                "steps",
                "switching_steps",
                "operation_procedure",
                "immediate_actions",
                "corrective_actions",
            ]

            for key in action_keys:
                if key in data and isinstance(data[key], list):
                    for item in data[key]:
                        if isinstance(item, dict):
                            action = self._parse_action_dict(item)
                            if action:
                                actions.append(action)

        return actions

    def _parse_action_dict(self, data: dict) -> Optional[ExtractedAction]:
        """Parse a single action from a dictionary."""
        # Try to determine action type
        action_type = ActionType.UNKNOWN

        action_str = data.get("action", data.get("action_type", "")).lower()
        for at in ActionType:
            if at.value in action_str:
                action_type = at
                break

        # Get target
        target = data.get("target", data.get("equipment", data.get("equipment_id", "")))
        if not target:
            target = data.get("description", "")

        if not target:
            return None

        return ExtractedAction(
            action_type=action_type,
            target=str(target),
            parameters={
                k: v
                for k, v in data.items()
                if k not in ["action", "action_type", "target", "equipment"]
            },
            priority=data.get("priority", 0),
            preconditions=data.get("preconditions", []),
            expected_result=data.get("expected_result", data.get("expected_indication")),
            safety_notes=data.get("safety_notes", []),
        )

    def extract_schedule(self, text: str) -> ParseResult[dict]:
        """
        Extract schedule data from LLM response.

        Args:
            text: Response text to parse

        Returns:
            ParseResult with schedule data
        """
        json_result = self.extract_json(text)
        if not json_result.success:
            return ParseResult(
                success=False,
                raw_text=text,
                errors=json_result.errors,
            )

        data = json_result.data
        if not isinstance(data, dict):
            return ParseResult(
                success=False,
                raw_text=text,
                errors=["Schedule data must be a JSON object"],
            )

        # Validate schedule structure
        warnings = []
        required_keys = ["schedule_date", "hourly_dispatch"]
        for key in required_keys:
            if key not in data:
                warnings.append(f"Missing recommended key: {key}")

        return ParseResult(
            success=True,
            data=data,
            raw_text=text,
            warnings=warnings,
            metadata={"type": "schedule"},
        )

    def extract_ticket(self, text: str) -> ParseResult[dict]:
        """
        Extract ticket data from LLM response.

        Args:
            text: Response text to parse

        Returns:
            ParseResult with ticket data
        """
        json_result = self.extract_json(text)
        if not json_result.success:
            return ParseResult(
                success=False,
                raw_text=text,
                errors=json_result.errors,
            )

        data = json_result.data
        if not isinstance(data, dict):
            return ParseResult(
                success=False,
                raw_text=text,
                errors=["Ticket data must be a JSON object"],
            )

        # Validate ticket structure
        warnings = []
        required_keys = ["ticket_type", "equipment_id"]
        for key in required_keys:
            if key not in data:
                warnings.append(f"Missing recommended key: {key}")

        # Check for ticket number
        if "ticket_number" not in data:
            warnings.append("No ticket number assigned")

        return ParseResult(
            success=True,
            data=data,
            raw_text=text,
            warnings=warnings,
            metadata={"type": "ticket"},
        )

    def extract_diagnosis(self, text: str) -> ParseResult[dict]:
        """
        Extract diagnosis data from LLM response.

        Args:
            text: Response text to parse

        Returns:
            ParseResult with diagnosis data
        """
        json_result = self.extract_json(text)
        if not json_result.success:
            return ParseResult(
                success=False,
                raw_text=text,
                errors=json_result.errors,
            )

        data = json_result.data
        if not isinstance(data, dict):
            return ParseResult(
                success=False,
                raw_text=text,
                errors=["Diagnosis data must be a JSON object"],
            )

        # Validate diagnosis structure
        warnings = []
        if "root_cause" not in data:
            warnings.append("Missing root cause analysis")
        if "impact_assessment" not in data:
            warnings.append("Missing impact assessment")
        if "immediate_actions" not in data and "recommended_actions" not in data:
            warnings.append("Missing recommended actions")

        return ParseResult(
            success=True,
            data=data,
            raw_text=text,
            warnings=warnings,
            metadata={"type": "diagnosis"},
        )

    def validate_json_schema(
        self,
        data: dict | list,
        schema: dict,
    ) -> tuple[bool, list[str]]:
        """
        Validate JSON data against a schema.

        Args:
            data: Data to validate
            schema: JSON Schema (simplified subset)

        Returns:
            Tuple of (is_valid, list of errors)
        """
        errors = []

        def validate_value(value: Any, schema: dict, path: str) -> None:
            schema_type = schema.get("type")

            if schema_type == "object":
                if not isinstance(value, dict):
                    errors.append(f"{path}: Expected object, got {type(value).__name__}")
                    return

                # Check required properties
                for prop in schema.get("required", []):
                    if prop not in value:
                        errors.append(f"{path}: Missing required property '{prop}'")

                # Validate properties
                properties = schema.get("properties", {})
                for prop, prop_schema in properties.items():
                    if prop in value:
                        validate_value(value[prop], prop_schema, f"{path}.{prop}")

            elif schema_type == "array":
                if not isinstance(value, list):
                    errors.append(f"{path}: Expected array, got {type(value).__name__}")
                    return

                items_schema = schema.get("items", {})
                for i, item in enumerate(value):
                    validate_value(item, items_schema, f"{path}[{i}]")

            elif schema_type == "string":
                if not isinstance(value, str):
                    errors.append(f"{path}: Expected string, got {type(value).__name__}")

            elif schema_type == "number":
                if not isinstance(value, (int, float)):
                    errors.append(f"{path}: Expected number, got {type(value).__name__}")

            elif schema_type == "integer":
                if not isinstance(value, int) or isinstance(value, bool):
                    errors.append(f"{path}: Expected integer, got {type(value).__name__}")

            elif schema_type == "boolean":
                if not isinstance(value, bool):
                    errors.append(f"{path}: Expected boolean, got {type(value).__name__}")

        validate_value(data, schema, "$")
        return len(errors) == 0, errors

    def extract_structured_text(
        self,
        text: str,
        sections: list[str],
    ) -> dict[str, str]:
        """
        Extract structured sections from text.

        Args:
            text: Text to parse
            sections: List of section headers to extract

        Returns:
            Dictionary mapping section names to content
        """
        result = {}

        # Build pattern for section headers
        section_pattern = "|".join(re.escape(s) for s in sections)
        pattern = re.compile(
            rf"(?:^|\n)(?:#+\s*)?({section_pattern})[\s:]*\n([\s\S]*?)(?=\n(?:#+\s*)?(?:{section_pattern})[\s:]|\Z)",
            re.IGNORECASE | re.MULTILINE,
        )

        matches = pattern.findall(text)
        for section, content in matches:
            # Normalize section name
            normalized = section.strip().lower().replace(" ", "_")
            result[normalized] = content.strip()

        return result


# Global parser instance
_parser: Optional[ResponseParser] = None


def get_parser() -> ResponseParser:
    """Get the global response parser instance."""
    global _parser
    if _parser is None:
        _parser = ResponseParser()
    return _parser
