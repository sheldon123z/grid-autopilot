"""
Intent Classification Model for Power Grid Domain.

This module provides intent classification using BERT-based models.
Falls back to keyword-based mock implementation when transformers is not available.

Usage:
    classifier = IntentClassifier(config)
    result = classifier.classify(text)
"""

import logging
from dataclasses import dataclass, field
from typing import Any

from config import IntentConfig

logger = logging.getLogger(__name__)

# Try to import transformers
_TRANSFORMERS_AVAILABLE = False
try:
    from transformers import (
        AutoModelForSequenceClassification,
        AutoTokenizer,
        pipeline,
    )

    _TRANSFORMERS_AVAILABLE = True
    logger.info("transformers loaded successfully for intent classification")
except ImportError:
    logger.warning("transformers not available, using mock intent classifier")
    AutoModelForSequenceClassification = None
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
class IntentResult:
    """Intent classification result."""

    intent: str
    confidence: float
    slots: dict[str, Any] = field(default_factory=dict)
    all_intents: list[tuple[str, float]] = field(default_factory=list)


class RealIntentClassifier:
    """Real intent classifier using HuggingFace transformers."""

    def __init__(self, config: IntentConfig):
        self.config = config
        self.tokenizer = None
        self.model = None
        self.classifier_pipeline = None
        self._loaded = False

    def load_model(self) -> bool:
        """Load intent classification model."""
        if not _TRANSFORMERS_AVAILABLE or not _TORCH_AVAILABLE:
            logger.error("transformers or torch not available")
            return False

        try:
            import os

            # Determine device
            device = 0 if torch.cuda.is_available() else -1

            # Check if custom model exists
            if os.path.exists(self.config.model_path):
                logger.info(f"Loading custom intent model from {self.config.model_path}")
                self.tokenizer = AutoTokenizer.from_pretrained(self.config.model_path)
                self.model = AutoModelForSequenceClassification.from_pretrained(
                    self.config.model_path
                )

                # Create classification pipeline
                self.classifier_pipeline = pipeline(
                    "text-classification",
                    model=self.model,
                    tokenizer=self.tokenizer,
                    device=device,
                    top_k=len(self.config.intents),
                )
            else:
                logger.warning(f"Custom model not found at {self.config.model_path}")
                logger.info("Using zero-shot classification as fallback")

                # Use zero-shot classification as fallback
                try:
                    self.classifier_pipeline = pipeline(
                        "zero-shot-classification",
                        model="MoritzLaworski/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7",
                        device=device,
                    )
                except Exception as e:
                    logger.warning(f"Failed to load zero-shot model: {e}")
                    self.classifier_pipeline = None

            self._loaded = True
            logger.info("Intent classifier loaded successfully")
            return True

        except Exception as e:
            logger.error(f"Failed to load intent classifier: {e}")
            self._loaded = False
            return False

    def is_loaded(self) -> bool:
        """Check if model is loaded."""
        return self._loaded

    def classify(self, text: str) -> IntentResult:
        """
        Classify the intent of the text.

        Args:
            text: Input text to classify

        Returns:
            IntentResult with intent, confidence, and slots
        """
        if not self.is_loaded():
            raise RuntimeError("Intent classifier not loaded")

        if self.classifier_pipeline is None:
            # Fallback to keyword matching
            return MockIntentClassifier._classify_with_keywords(text, self.config.intents)

        try:
            # Check pipeline type
            if hasattr(self.classifier_pipeline, "task") and "zero-shot" in str(
                self.classifier_pipeline.task
            ):
                # Zero-shot classification
                result = self.classifier_pipeline(
                    text,
                    candidate_labels=self.config.intents,
                    hypothesis_template="This text is about {}",
                )

                all_intents = list(zip(result["labels"], result["scores"]))
                top_intent = all_intents[0]

                return IntentResult(
                    intent=top_intent[0],
                    confidence=float(top_intent[1]),
                    slots=self._extract_slots(text, top_intent[0]),
                    all_intents=all_intents,
                )
            else:
                # Standard classification
                results = self.classifier_pipeline(text)

                if isinstance(results, list) and len(results) > 0:
                    if isinstance(results[0], list):
                        results = results[0]

                all_intents = [(r["label"], r["score"]) for r in results]
                top_intent = all_intents[0]

                return IntentResult(
                    intent=top_intent[0],
                    confidence=float(top_intent[1]),
                    slots=self._extract_slots(text, top_intent[0]),
                    all_intents=all_intents,
                )

        except Exception as e:
            logger.error(f"Intent classification failed: {e}")
            # Fallback to keyword matching
            return MockIntentClassifier._classify_with_keywords(text, self.config.intents)

    def _extract_slots(self, text: str, intent: str) -> dict[str, Any]:
        """Extract slots based on intent."""
        slots = {}

        # Intent-specific slot extraction
        if intent == "REPORT_FAULT":
            # Extract fault type
            fault_keywords = {
                "接地": "ground_fault",
                "短路": "short_circuit",
                "过载": "overload",
                "跳闸": "trip",
            }
            for keyword, fault_type in fault_keywords.items():
                if keyword in text:
                    slots["fault_type"] = fault_type
                    break
            else:
                slots["fault_type"] = "unknown"

        elif intent == "REQUEST_OPERATION":
            # Extract operation type
            if "合闸" in text:
                slots["operation"] = "close"
            elif "分闸" in text:
                slots["operation"] = "open"
            elif "调整" in text:
                slots["operation"] = "adjust"

        elif intent == "QUERY_STATUS":
            # Extract target
            if "负荷" in text:
                slots["target"] = "load"
            elif "电压" in text:
                slots["target"] = "voltage"
            elif "电流" in text:
                slots["target"] = "current"

        return slots


class MockIntentClassifier:
    """Mock intent classifier using keyword matching."""

    def __init__(self, config: IntentConfig):
        self.config = config
        self._loaded = True

        # Intent keywords mapping
        self.intent_keywords = {
            "REPORT_FAULT": [
                "故障",
                "报警",
                "异常",
                "跳闸",
                "停电",
                "失压",
                "过载",
                "短路",
                "接地",
            ],
            "REQUEST_OPERATION": [
                "操作",
                "合闸",
                "分闸",
                "调整",
                "切换",
                "投入",
                "退出",
                "启动",
                "停止",
            ],
            "QUERY_STATUS": ["状态", "运行", "当前", "负荷", "电压", "电流", "功率", "温度"],
            "QUERY_HISTORY": ["历史", "记录", "曾经", "过去", "之前", "上次", "昨天", "上周"],
            "GENERAL_INQUIRY": ["什么", "如何", "怎么", "为什么", "是否", "能否", "请问"],
        }

        # Intent confidence weights
        self.intent_weights = {
            "REPORT_FAULT": 0.88,
            "REQUEST_OPERATION": 0.85,
            "QUERY_STATUS": 0.82,
            "QUERY_HISTORY": 0.80,
            "GENERAL_INQUIRY": 0.70,
        }

    def load_model(self) -> bool:
        """Mock model loading - always succeeds."""
        self._loaded = True
        logger.info("Mock intent classifier initialized")
        return True

    def is_loaded(self) -> bool:
        """Check if model is loaded."""
        return self._loaded

    def classify(self, text: str) -> IntentResult:
        """Classify intent using keyword matching."""
        return self._classify_with_keywords(text, self.config.intents)

    @staticmethod
    def _classify_with_keywords(text: str, valid_intents: list[str]) -> IntentResult:
        """Classify intent based on keywords."""
        text_lower = text.lower()

        # Intent keywords
        intent_keywords = {
            "REPORT_FAULT": [
                "故障",
                "报警",
                "异常",
                "跳闸",
                "停电",
                "失压",
                "过载",
                "短路",
                "接地",
            ],
            "REQUEST_OPERATION": [
                "操作",
                "合闸",
                "分闸",
                "调整",
                "切换",
                "投入",
                "退出",
                "启动",
                "停止",
            ],
            "QUERY_STATUS": ["状态", "运行", "当前", "负荷", "电压", "电流", "功率", "温度"],
            "QUERY_HISTORY": ["历史", "记录", "曾经", "过去", "之前", "上次", "昨天", "上周"],
            "GENERAL_INQUIRY": ["什么", "如何", "怎么", "为什么", "是否", "能否", "请问"],
        }

        # Base weights for each intent
        intent_weights = {
            "REPORT_FAULT": 0.88,
            "REQUEST_OPERATION": 0.85,
            "QUERY_STATUS": 0.82,
            "QUERY_HISTORY": 0.80,
            "GENERAL_INQUIRY": 0.70,
        }

        # Calculate scores for each intent
        scores = {}
        for intent in valid_intents:
            if intent not in intent_keywords:
                scores[intent] = 0.0
                continue

            keywords = intent_keywords[intent]
            matches = sum(1 for kw in keywords if kw in text_lower)

            if matches > 0:
                # Score based on number of matches and base weight
                base_weight = intent_weights.get(intent, 0.70)
                bonus = min(matches * 0.05, 0.15)  # Max 15% bonus
                scores[intent] = base_weight + bonus
            else:
                scores[intent] = 0.0

        # Sort by score
        sorted_intents = sorted(scores.items(), key=lambda x: -x[1])

        # Get top intent
        if sorted_intents and sorted_intents[0][1] > 0:
            top_intent, top_score = sorted_intents[0]
        else:
            top_intent = "GENERAL_INQUIRY"
            top_score = 0.70

        # Extract slots
        slots = MockIntentClassifier._extract_slots_from_text(text, top_intent)

        return IntentResult(
            intent=top_intent,
            confidence=top_score,
            slots=slots,
            all_intents=[(i, s) for i, s in sorted_intents if s > 0],
        )

    @staticmethod
    def _extract_slots_from_text(text: str, intent: str) -> dict[str, Any]:
        """Extract slots from text based on intent."""
        slots = {}

        if intent == "REPORT_FAULT":
            fault_types = {
                "接地": "ground_fault",
                "短路": "short_circuit",
                "过载": "overload",
                "跳闸": "trip",
                "失压": "voltage_loss",
            }
            for keyword, fault_type in fault_types.items():
                if keyword in text:
                    slots["fault_type"] = fault_type
                    break
            else:
                slots["fault_type"] = "unknown"

        elif intent == "REQUEST_OPERATION":
            if "合闸" in text:
                slots["operation"] = "close"
            elif "分闸" in text:
                slots["operation"] = "open"
            elif "调整" in text:
                slots["operation"] = "adjust"

        elif intent == "QUERY_STATUS":
            targets = ["负荷", "电压", "电流", "功率", "温度", "频率"]
            for target in targets:
                if target in text:
                    slots["target"] = target
                    break

        return slots


class IntentClassifier:
    """
    Intent Classifier Factory.

    Automatically selects real or mock implementation based on availability.
    """

    def __init__(self, config: IntentConfig, force_mock: bool = False):
        """
        Initialize intent classifier.

        Args:
            config: Intent configuration
            force_mock: Force use of mock classifier even if transformers available
        """
        self.config = config

        if force_mock or not _TRANSFORMERS_AVAILABLE or not _TORCH_AVAILABLE:
            self._impl = MockIntentClassifier(config)
            self._is_mock = True
        else:
            self._impl = RealIntentClassifier(config)
            self._is_mock = False

    @property
    def is_mock(self) -> bool:
        """Check if using mock implementation."""
        return self._is_mock

    def load_model(self) -> bool:
        """Load the classification model."""
        return self._impl.load_model()

    def is_loaded(self) -> bool:
        """Check if model is loaded."""
        return self._impl.is_loaded()

    def classify(self, text: str) -> IntentResult:
        """Classify the intent of the text."""
        return self._impl.classify(text)

    def classify_batch(self, texts: list[str]) -> list[IntentResult]:
        """Classify intents for multiple texts."""
        return [self.classify(text) for text in texts]

    @property
    def intents(self) -> list[str]:
        """Get supported intents."""
        return self.config.intents
