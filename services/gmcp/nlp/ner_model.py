"""
Named Entity Recognition Model for Power Grid Domain.

This module provides NER capabilities using BERT-based models from HuggingFace.
Falls back to pattern-based mock implementation when transformers is not available.

Usage:
    model = NERModel(config)
    entities = model.extract(text)
"""

import logging
import re
from dataclasses import dataclass
from typing import Any

from config import NERConfig

logger = logging.getLogger(__name__)

# Try to import transformers
_TRANSFORMERS_AVAILABLE = False
try:
    from transformers import (
        AutoModelForTokenClassification,
        AutoTokenizer,
        pipeline,
    )
    _TRANSFORMERS_AVAILABLE = True
    logger.info("transformers loaded successfully")
except ImportError:
    logger.warning("transformers not available, using mock NER model")
    AutoModelForTokenClassification = None
    AutoTokenizer = None
    pipeline = None

# Try to import torch
_TORCH_AVAILABLE = False
try:
    import torch
    _TORCH_AVAILABLE = True
except ImportError:
    torch = None


@dataclass
class Entity:
    """Extracted named entity."""
    text: str
    entity_type: str
    start: int
    end: int
    confidence: float
    raw_label: str = ""


class RealNERModel:
    """Real NER model using HuggingFace transformers."""

    def __init__(self, config: NERConfig):
        self.config = config
        self.tokenizer = None
        self.model = None
        self.ner_pipeline = None
        self._loaded = False

        # Label mapping for power grid domain
        # Map from BIO labels to entity types
        self.label_map = {
            "B-EQUIPMENT": "EQUIPMENT",
            "I-EQUIPMENT": "EQUIPMENT",
            "B-LOCATION": "LOCATION",
            "I-LOCATION": "LOCATION",
            "B-VOLTAGE": "VOLTAGE_LEVEL",
            "I-VOLTAGE": "VOLTAGE_LEVEL",
            "B-MEASUREMENT": "MEASUREMENT",
            "I-MEASUREMENT": "MEASUREMENT",
            "B-EVENT": "EVENT",
            "I-EVENT": "EVENT",
            "B-TIME": "TIME",
            "I-TIME": "TIME",
            "B-PERSON": "PERSON",
            "I-PERSON": "PERSON",
            "B-ORG": "ORGANIZATION",
            "I-ORG": "ORGANIZATION",
        }

    def load_model(self) -> bool:
        """Load NER model from HuggingFace or local path."""
        if not _TRANSFORMERS_AVAILABLE or not _TORCH_AVAILABLE:
            logger.error("transformers or torch not available")
            return False

        try:
            import os

            # Determine device
            device = 0 if self.config.device == "cuda" and torch.cuda.is_available() else -1

            # Check if custom model exists
            if os.path.exists(self.config.model_path):
                logger.info(f"Loading custom NER model from {self.config.model_path}")
                self.tokenizer = AutoTokenizer.from_pretrained(self.config.model_path)
                self.model = AutoModelForTokenClassification.from_pretrained(self.config.model_path)
            else:
                # Fall back to pretrained Chinese NER model
                logger.warning(f"Custom model not found at {self.config.model_path}")
                logger.info(f"Loading pretrained model: {self.config.model_name}")

                # Use a pretrained Chinese NER model for demonstration
                # In production, this would be a fine-tuned model for power grid domain
                model_name = "ckiplab/bert-base-chinese-ner"
                try:
                    self.tokenizer = AutoTokenizer.from_pretrained(model_name)
                    self.model = AutoModelForTokenClassification.from_pretrained(model_name)
                except Exception:
                    # If specific model not available, use base BERT with generic NER
                    model_name = self.config.model_name
                    self.tokenizer = AutoTokenizer.from_pretrained(model_name)
                    self.model = None
                    logger.warning(f"Using base model without NER head: {model_name}")

            # Create NER pipeline if model loaded successfully
            if self.model is not None:
                self.ner_pipeline = pipeline(
                    "ner",
                    model=self.model,
                    tokenizer=self.tokenizer,
                    device=device,
                    aggregation_strategy="simple",
                )

            self._loaded = True
            logger.info("NER model loaded successfully")
            return True

        except Exception as e:
            logger.error(f"Failed to load NER model: {e}")
            self._loaded = False
            return False

    def is_loaded(self) -> bool:
        """Check if model is loaded."""
        return self._loaded

    def extract(self, text: str) -> list[Entity]:
        """
        Extract named entities from text.

        Args:
            text: Input text to analyze

        Returns:
            List of Entity objects
        """
        if not self.is_loaded():
            raise RuntimeError("NER model not loaded")

        if self.ner_pipeline is None:
            # Fallback to mock if pipeline not available
            return self._extract_with_patterns(text)

        try:
            # Run NER pipeline
            results = self.ner_pipeline(text)

            entities = []
            for result in results:
                # Map label to entity type
                raw_label = result.get("entity_group", result.get("entity", ""))
                entity_type = self._map_label(raw_label)

                if entity_type:
                    entity = Entity(
                        text=result["word"],
                        entity_type=entity_type,
                        start=result["start"],
                        end=result["end"],
                        confidence=float(result["score"]),
                        raw_label=raw_label,
                    )
                    entities.append(entity)

            return entities

        except Exception as e:
            logger.error(f"NER extraction failed: {e}")
            # Fallback to pattern matching
            return self._extract_with_patterns(text)

    def _map_label(self, label: str) -> str | None:
        """Map model label to entity type."""
        # Direct mapping
        if label in self.label_map:
            return self.label_map[label]

        # Try without B-/I- prefix
        label_upper = label.upper()
        for key, value in self.label_map.items():
            if label_upper in key or key.endswith(label_upper):
                return value

        # Check if it's a recognized type
        if label_upper in self.config.entity_types:
            return label_upper

        return None

    def _extract_with_patterns(self, text: str) -> list[Entity]:
        """Fallback pattern-based extraction."""
        return MockNERModel._extract_entities(text, self.config.entity_types)


class MockNERModel:
    """Mock NER model using pattern matching."""

    def __init__(self, config: NERConfig):
        self.config = config
        self._loaded = True

        # Power grid domain patterns
        self.patterns = {
            "EQUIPMENT": [
                (r"主变压器?\s*[#＃]?\s*\d*", 0.95),
                (r"\d+号?\s*主变", 0.95),
                (r"断路器\s*[A-Z]*\s*\d*", 0.93),
                (r"开关\s*[A-Z]*\s*\d*", 0.90),
                (r"母线\s*[IⅠⅡ]*", 0.92),
                (r"电容器组?", 0.90),
                (r"电抗器", 0.90),
                (r"变压器", 0.92),
                (r"发电机", 0.92),
                (r"线路\s*\d*", 0.88),
            ],
            "VOLTAGE_LEVEL": [
                (r"\d+\.?\d*\s*[kK][vV]", 0.98),
                (r"高压侧", 0.85),
                (r"低压侧", 0.85),
                (r"中压侧", 0.85),
            ],
            "LOCATION": [
                (r"[\u4e00-\u9fa5]+变电站", 0.92),
                (r"[\u4e00-\u9fa5]+站", 0.88),
                (r"[\u4e00-\u9fa5]+区", 0.85),
            ],
            "MEASUREMENT": [
                (r"\d+\.?\d*\s*[AaＡ]", 0.90),  # Current
                (r"\d+\.?\d*\s*[MmＭ][Ww]", 0.90),  # Power
                (r"\d+\.?\d*\s*[Hh][Zz]", 0.92),  # Frequency
                (r"\d+\.?\d*\s*℃", 0.90),  # Temperature
            ],
            "EVENT": [
                (r"故障", 0.88),
                (r"跳闸", 0.90),
                (r"报警", 0.85),
                (r"异常", 0.82),
                (r"停电", 0.88),
                (r"检修", 0.85),
            ],
            "TIME": [
                (r"\d{4}[-/年]\d{1,2}[-/月]\d{1,2}[日]?", 0.95),
                (r"\d{1,2}[时点:：]\d{1,2}[分]?", 0.92),
                (r"今[天日]", 0.88),
                (r"昨[天日]", 0.88),
                (r"[上下]午", 0.85),
            ],
        }

    def load_model(self) -> bool:
        """Mock model loading - always succeeds."""
        self._loaded = True
        logger.info("Mock NER model initialized")
        return True

    def is_loaded(self) -> bool:
        """Check if model is loaded."""
        return self._loaded

    def extract(self, text: str) -> list[Entity]:
        """Extract entities using pattern matching."""
        return self._extract_entities(text, self.config.entity_types)

    @staticmethod
    def _extract_entities(text: str, valid_types: list[str]) -> list[Entity]:
        """Extract entities using regex patterns."""
        entities = []
        seen_spans = set()

        # Define patterns
        patterns = {
            "EQUIPMENT": [
                (r"主变压器?\s*[#＃]?\s*\d*", 0.95),
                (r"\d+号?\s*主变", 0.95),
                (r"断路器\s*[A-Z]*\s*\d*", 0.93),
                (r"开关\s*[A-Z]*\s*\d*", 0.90),
                (r"母线\s*[IⅠⅡ]*", 0.92),
                (r"电容器组?", 0.90),
                (r"电抗器", 0.90),
                (r"变压器", 0.92),
                (r"发电机", 0.92),
                (r"线路\s*\d*", 0.88),
            ],
            "VOLTAGE_LEVEL": [
                (r"\d+\.?\d*\s*[kK][vV]", 0.98),
                (r"高压侧", 0.85),
                (r"低压侧", 0.85),
            ],
            "LOCATION": [
                (r"[\u4e00-\u9fa5]+变电站", 0.92),
                (r"[\u4e00-\u9fa5]+站", 0.88),
            ],
            "MEASUREMENT": [
                (r"\d+\.?\d*\s*[AaＡ](?![a-zA-Z])", 0.90),
                (r"\d+\.?\d*\s*[MmＭ][Ww]", 0.90),
                (r"\d+\.?\d*\s*[Hh][Zz]", 0.92),
            ],
            "EVENT": [
                (r"故障", 0.88),
                (r"跳闸", 0.90),
                (r"报警", 0.85),
                (r"异常", 0.82),
            ],
            "TIME": [
                (r"\d{4}[-/年]\d{1,2}[-/月]\d{1,2}[日]?", 0.95),
                (r"\d{1,2}[时点:：]\d{1,2}[分]?", 0.92),
            ],
        }

        for entity_type, type_patterns in patterns.items():
            if entity_type not in valid_types:
                continue

            for pattern, base_conf in type_patterns:
                for match in re.finditer(pattern, text):
                    span = (match.start(), match.end())

                    # Skip overlapping spans
                    if any(
                        not (span[1] <= s[0] or span[0] >= s[1])
                        for s in seen_spans
                    ):
                        continue

                    seen_spans.add(span)

                    entities.append(Entity(
                        text=match.group().strip(),
                        entity_type=entity_type,
                        start=match.start(),
                        end=match.end(),
                        confidence=base_conf,
                    ))

        # Sort by position
        entities.sort(key=lambda e: e.start)

        return entities


class NERModel:
    """
    NER Model Factory.

    Automatically selects real or mock implementation based on availability.
    """

    def __init__(self, config: NERConfig, force_mock: bool = False):
        """
        Initialize NER model.

        Args:
            config: NER configuration
            force_mock: Force use of mock model even if transformers available
        """
        self.config = config

        if force_mock or not _TRANSFORMERS_AVAILABLE or not _TORCH_AVAILABLE:
            self._impl = MockNERModel(config)
            self._is_mock = True
        else:
            self._impl = RealNERModel(config)
            self._is_mock = False

    @property
    def is_mock(self) -> bool:
        """Check if using mock implementation."""
        return self._is_mock

    def load_model(self) -> bool:
        """Load the NER model."""
        return self._impl.load_model()

    def is_loaded(self) -> bool:
        """Check if model is loaded."""
        return self._impl.is_loaded()

    def extract(self, text: str) -> list[Entity]:
        """Extract named entities from text."""
        return self._impl.extract(text)

    def extract_batch(self, texts: list[str]) -> list[list[Entity]]:
        """Extract entities from multiple texts."""
        return [self.extract(text) for text in texts]

    @property
    def entity_types(self) -> list[str]:
        """Get supported entity types."""
        return self.config.entity_types
