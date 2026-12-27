"""Data parser for ingestion pipeline.

Provides data parsing functionality for various formats.
"""

import json
from datetime import datetime
from enum import Enum, StrEnum
from typing import Any

from pydantic import BaseModel, Field


class ParseStatus(StrEnum):
    """Status of parse operation."""

    SUCCESS = "success"
    PARTIAL = "partial"
    FAILED = "failed"


class ParseResult(BaseModel):
    """Result of a parse operation."""

    status: ParseStatus = Field(description="Parse status")
    data: dict[str, Any] | None = Field(default=None, description="Parsed data")
    errors: list[str] = Field(default_factory=list, description="Parse errors")
    timestamp: datetime = Field(default_factory=datetime.now, description="Parse timestamp")
    source_type: str | None = Field(default=None, description="Source data type")


class DataParser:
    """Data parser for various input formats."""

    def __init__(self):
        """Initialize the data parser."""
        self._parsers = {
            "json": self._parse_json,
            "iec104": self._parse_iec104,
            "mqtt": self._parse_mqtt,
        }

    def parse(self, raw_data: str | bytes, source_type: str = "json") -> ParseResult:
        """Parse raw data into structured format.

        Args:
            raw_data: Raw input data
            source_type: Type of source data

        Returns:
            ParseResult with parsed data or errors
        """
        parser = self._parsers.get(source_type, self._parse_json)
        try:
            data = parser(raw_data)
            return ParseResult(
                status=ParseStatus.SUCCESS,
                data=data,
                source_type=source_type,
            )
        except Exception as e:
            return ParseResult(
                status=ParseStatus.FAILED,
                errors=[str(e)],
                source_type=source_type,
            )

    def _parse_json(self, raw_data: str | bytes) -> dict[str, Any]:
        """Parse JSON data."""
        if isinstance(raw_data, bytes):
            raw_data = raw_data.decode("utf-8")
        return json.loads(raw_data)

    def _parse_iec104(self, raw_data: bytes) -> dict[str, Any]:
        """Parse IEC 104 protocol data (mock implementation)."""
        # Mock implementation - real implementation would parse IEC 104 frames
        return {
            "protocol": "iec104",
            "raw_length": len(raw_data),
            "parsed": True,
        }

    def _parse_mqtt(self, raw_data: str | bytes) -> dict[str, Any]:
        """Parse MQTT message data."""
        if isinstance(raw_data, bytes):
            raw_data = raw_data.decode("utf-8")
        # Try JSON first, fall back to plain text
        try:
            return json.loads(raw_data)
        except json.JSONDecodeError:
            return {"message": raw_data}
