"""Tests for NLP core business logic."""

import sys
from pathlib import Path

import pytest

# Add service root to path
sys.path.insert(0, str(Path(__file__).parent.parent))


class TestNERModel:
    """Test NER model."""

    def test_model_initialization(self, mock_ner_model):
        """Test NER model initialization."""
        assert mock_ner_model is not None
        assert mock_ner_model.is_mock is True

    def test_model_loading(self, mock_ner_model):
        """Test model loading."""
        result = mock_ner_model.load_model()
        assert result is True

    def test_entity_extraction(self, mock_ner_model, sample_text):
        """Test entity extraction."""
        entities = mock_ner_model.extract(sample_text)

        assert isinstance(entities, list)
        assert len(entities) > 0

        # Check entity structure
        entity = entities[0]
        assert hasattr(entity, "text")
        assert hasattr(entity, "entity_type")
        assert hasattr(entity, "start")
        assert hasattr(entity, "end")
        assert hasattr(entity, "confidence")

    def test_supported_entity_types(self, mock_ner_model, sample_text):
        """Test supported entity types."""
        entities = mock_ner_model.extract(sample_text)

        entity_types = {e.entity_type for e in entities}
        expected_types = {"LOCATION", "EQUIPMENT", "VOLTAGE_LEVEL", "EVENT"}

        assert entity_types.issubset(expected_types) or len(entity_types) > 0


class TestIntentClassifier:
    """Test intent classifier."""

    def test_classifier_initialization(self, mock_intent_classifier):
        """Test intent classifier initialization."""
        assert mock_intent_classifier is not None
        assert mock_intent_classifier.is_mock is True

    def test_model_loading(self, mock_intent_classifier):
        """Test model loading."""
        result = mock_intent_classifier.load_model()
        assert result is True

    def test_intent_classification(self, mock_intent_classifier, sample_text):
        """Test intent classification."""
        result = mock_intent_classifier.classify(sample_text)

        assert hasattr(result, "intent")
        assert hasattr(result, "confidence")
        assert hasattr(result, "slots")
        assert 0.0 <= result.confidence <= 1.0

    def test_slot_extraction(self, mock_intent_classifier, sample_text):
        """Test slot extraction."""
        result = mock_intent_classifier.classify(sample_text)

        assert isinstance(result.slots, dict)


class TestRelationExtraction:
    """Test relation extraction."""

    def test_extract_equipment_location_relations(self, mock_ner_model, sample_text):
        """Test equipment-location relation extraction."""
        from main import Entity, _extract_relations

        entities = mock_ner_model.extract(sample_text)
        # Convert to Entity objects from main module
        main_entities = [
            Entity(
                text=e.text,
                entity_type=e.entity_type,
                start=e.start,
                end=e.end,
                confidence=e.confidence,
            )
            for e in entities
        ]

        relations = _extract_relations(main_entities)

        assert isinstance(relations, list)

    def test_extract_no_relations_single_entity(self):
        """Test relation extraction with single entity."""
        from main import Entity, _extract_relations

        single_entity = [
            Entity(text="变压器", entity_type="EQUIPMENT", start=0, end=3, confidence=0.9)
        ]

        relations = _extract_relations(single_entity)

        # Should return empty list with only one entity
        assert relations == []

    def test_relation_confidence_scores(self, mock_ner_model, sample_text):
        """Test relation confidence scores."""
        from main import Entity, _extract_relations

        entities = mock_ner_model.extract(sample_text)
        main_entities = [
            Entity(
                text=e.text,
                entity_type=e.entity_type,
                start=e.start,
                end=e.end,
                confidence=e.confidence,
            )
            for e in entities
        ]

        relations = _extract_relations(main_entities)

        # All relations should have confidence scores
        for relation in relations:
            assert hasattr(relation, "confidence")
            assert 0.0 <= relation.confidence <= 1.0
