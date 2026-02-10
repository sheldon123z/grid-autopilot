"""Data cleaner for ingestion pipeline.

Provides data cleaning and preprocessing functionality.
"""

from typing import Any

from pydantic import BaseModel, Field


class CleanerConfig(BaseModel):
    """Configuration for data cleaner."""

    remove_nulls: bool = Field(default=True, description="Remove null values")
    trim_strings: bool = Field(default=True, description="Trim string values")
    remove_duplicates: bool = Field(default=True, description="Remove duplicate records")
    max_string_length: int = Field(default=10000, description="Maximum string length")


class DataCleaner:
    """Data cleaner for preprocessing ingested data."""

    def __init__(self, config: CleanerConfig | None = None):
        """Initialize the data cleaner.

        Args:
            config: Cleaner configuration
        """
        self.config = config or CleanerConfig()

    def clean(self, data: dict[str, Any]) -> dict[str, Any]:
        """Clean the input data.

        Args:
            data: Raw data dictionary

        Returns:
            Cleaned data dictionary
        """
        result = {}

        for key, value in data.items():
            # Skip null values if configured
            if value is None and self.config.remove_nulls:
                continue

            # Trim strings if configured
            if isinstance(value, str) and self.config.trim_strings:
                value = value.strip()
                # Truncate long strings
                if len(value) > self.config.max_string_length:
                    value = value[: self.config.max_string_length]

            result[key] = value

        return result

    def clean_batch(self, records: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Clean a batch of records.

        Args:
            records: List of raw data dictionaries

        Returns:
            List of cleaned data dictionaries
        """
        cleaned = [self.clean(record) for record in records]

        # Remove duplicates if configured
        if self.config.remove_duplicates:
            seen = set()
            unique = []
            for record in cleaned:
                # Create hashable key from record
                key = tuple(sorted(record.items()))
                if key not in seen:
                    seen.add(key)
                    unique.append(record)
            return unique

        return cleaned
