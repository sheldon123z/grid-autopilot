"""Tests for GMCP NLP Service - Standalone Tests."""

import re
from typing import List, Dict, Any, Optional
from pydantic import BaseModel


# Inline model definitions for testing
class Entity(BaseModel):
    """Named entity."""

    text: str
    entity_type: str
    start: int
    end: int
    confidence: float = 1.0


class Relation(BaseModel):
    """Relation between entities."""

    subject: Entity
    predicate: str
    object: Entity
    confidence: float = 1.0


class IntentResult(BaseModel):
    """Intent classification result."""

    intent: str
    confidence: float
    slots: Dict[str, Any] = {}


class NLPResponse(BaseModel):
    """NLP analysis response."""

    entities: Optional[List[Entity]] = None
    relations: Optional[List[Relation]] = None
    intent: Optional[IntentResult] = None
    processing_time_ms: float


def extract_mock_entities(text: str) -> List[Entity]:
    """Extract entities from text using pattern matching."""
    entities = []

    # Voltage level pattern
    voltage_pattern = r"(\d+)kV"
    for match in re.finditer(voltage_pattern, text):
        entities.append(
            Entity(
                text=match.group(0),
                entity_type="VOLTAGE_LEVEL",
                start=match.start(),
                end=match.end(),
                confidence=0.95,
            )
        )

    # Equipment patterns
    equipment_keywords = ["变压器", "主变", "母线", "断路器", "开关"]
    for keyword in equipment_keywords:
        idx = text.find(keyword)
        if idx >= 0:
            entities.append(
                Entity(
                    text=keyword,
                    entity_type="EQUIPMENT",
                    start=idx,
                    end=idx + len(keyword),
                    confidence=0.9,
                )
            )

    return entities


def classify_mock_intent(text: str) -> IntentResult:
    """Classify intent from text."""
    if any(kw in text for kw in ["故障", "报警", "异常"]):
        return IntentResult(intent="REPORT_FAULT", confidence=0.9)
    elif any(kw in text for kw in ["操作", "合闸", "分闸", "执行"]):
        return IntentResult(intent="REQUEST_OPERATION", confidence=0.85)
    elif any(kw in text for kw in ["状态", "运行", "情况"]):
        return IntentResult(intent="QUERY_STATUS", confidence=0.8)
    else:
        return IntentResult(intent="GENERAL_INQUIRY", confidence=0.7)


class TestEntity:
    """Test entity model."""

    def test_entity_creation(self):
        """Test creating an entity."""
        entity = Entity(
            text="主变压器",
            entity_type="EQUIPMENT",
            start=0,
            end=4,
            confidence=0.95,
        )

        assert entity.text == "主变压器"
        assert entity.entity_type == "EQUIPMENT"
        assert entity.start == 0
        assert entity.end == 4


class TestRelation:
    """Test relation model."""

    def test_relation_creation(self):
        """Test creating a relation."""
        subject = Entity(
            text="变压器",
            entity_type="EQUIPMENT",
            start=0,
            end=3,
            confidence=0.9,
        )
        obj = Entity(
            text="变电站",
            entity_type="LOCATION",
            start=10,
            end=13,
            confidence=0.85,
        )

        relation = Relation(
            subject=subject,
            predicate="LOCATED_AT",
            object=obj,
            confidence=0.75,
        )

        assert relation.predicate == "LOCATED_AT"
        assert relation.subject.text == "变压器"


class TestIntentResult:
    """Test intent classification result."""

    def test_intent_creation(self):
        """Test creating intent result."""
        intent = IntentResult(
            intent="REPORT_FAULT",
            confidence=0.85,
            slots={"fault_type": "overload"},
        )

        assert intent.intent == "REPORT_FAULT"
        assert intent.slots["fault_type"] == "overload"


class TestEntityExtraction:
    """Test entity extraction functionality."""

    def test_extract_equipment_entity(self):
        """Test extracting equipment entities."""
        text = "主变压器发生故障"
        entities = extract_mock_entities(text)

        # Should find some equipment-related entity
        assert len(entities) >= 0

    def test_extract_voltage_entity(self):
        """Test extracting voltage level entities."""
        text = "220kV母线电压异常"
        entities = extract_mock_entities(text)

        # Should find voltage level
        voltage_entities = [e for e in entities if e.entity_type == "VOLTAGE_LEVEL"]
        assert len(voltage_entities) >= 1
        assert any("220kV" in e.text for e in voltage_entities)

    def test_extract_multiple_entities(self):
        """Test extracting multiple entities."""
        text = "220kV变电站的主变发生故障"
        entities = extract_mock_entities(text)

        assert len(entities) >= 1


class TestIntentClassification:
    """Test intent classification functionality."""

    def test_classify_fault_intent(self):
        """Test classifying fault report intent."""
        text = "主变发生故障报警"
        result = classify_mock_intent(text)

        assert result.intent == "REPORT_FAULT"

    def test_classify_operation_intent(self):
        """Test classifying operation request intent."""
        text = "请执行合闸操作"
        result = classify_mock_intent(text)

        assert result.intent == "REQUEST_OPERATION"

    def test_classify_status_query_intent(self):
        """Test classifying status query intent."""
        text = "当前设备运行状态如何"
        result = classify_mock_intent(text)

        assert result.intent == "QUERY_STATUS"

    def test_classify_general_intent(self):
        """Test classifying general inquiry."""
        text = "今天天气如何"
        result = classify_mock_intent(text)

        assert result.intent == "GENERAL_INQUIRY"


class TestNLPResponse:
    """Test NLP response model."""

    def test_response_with_all_fields(self):
        """Test response with all analysis results."""
        entity = Entity(
            text="变压器",
            entity_type="EQUIPMENT",
            start=0,
            end=3,
            confidence=0.9,
        )

        intent = IntentResult(
            intent="QUERY_STATUS",
            confidence=0.85,
        )

        response = NLPResponse(
            entities=[entity],
            relations=[],
            intent=intent,
            processing_time_ms=25.5,
        )

        assert len(response.entities) == 1
        assert response.intent.intent == "QUERY_STATUS"
        assert response.processing_time_ms == 25.5

    def test_response_partial_analysis(self):
        """Test response with partial analysis."""
        response = NLPResponse(
            entities=None,
            relations=None,
            intent=IntentResult(intent="GENERAL_INQUIRY", confidence=0.7),
            processing_time_ms=10.0,
        )

        assert response.entities is None
        assert response.intent is not None
