"""
GMCP NLP Service - Natural language processing for power grid domain.

This module provides:
- Named Entity Recognition (NER) for power grid entities
- Intent classification for dispatch commands
- Relation extraction between entities

Components:
- NERModel: BERT-based NER with pattern-matching mock fallback
- IntentClassifier: BERT-based classifier with keyword mock fallback
- main: FastAPI application entry point
"""

__version__ = "1.0.0"
