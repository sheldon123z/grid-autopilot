"""
Configuration for GMCP NLP Service.

Provides settings for NER, relation extraction, and text understanding.
"""

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings


class NERConfig(BaseSettings):
    """Named Entity Recognition configuration."""

    model_name: str = Field(
        default="bert-base-chinese",
        description="Base model for NER"
    )
    model_path: str = Field(
        default="/models/ner_power_grid.pt",
        description="Path to fine-tuned NER model"
    )
    max_length: int = Field(
        default=512,
        description="Maximum sequence length"
    )
    batch_size: int = Field(
        default=32,
        description="Inference batch size"
    )
    device: str = Field(
        default="cuda",
        description="Inference device"
    )

    # Entity types
    entity_types: list[str] = Field(
        default=[
            "EQUIPMENT",
            "LOCATION",
            "VOLTAGE_LEVEL",
            "MEASUREMENT",
            "EVENT",
            "TIME",
            "PERSON",
            "ORGANIZATION",
        ],
        description="Recognized entity types"
    )

    class Config:
        env_prefix = "NLP_NER_"


class RelationConfig(BaseSettings):
    """Relation extraction configuration."""

    model_path: str = Field(
        default="/models/relation_extractor.pt",
        description="Path to relation extraction model"
    )
    relation_types: list[str] = Field(
        default=[
            "CONNECTED_TO",
            "LOCATED_AT",
            "BELONGS_TO",
            "CAUSED_BY",
            "AFFECTS",
            "OPERATES",
        ],
        description="Relation types to extract"
    )

    class Config:
        env_prefix = "NLP_RELATION_"


class IntentConfig(BaseSettings):
    """Intent classification configuration."""

    model_path: str = Field(
        default="/models/intent_classifier.pt",
        description="Path to intent classifier"
    )
    intents: list[str] = Field(
        default=[
            "QUERY_STATUS",
            "REPORT_FAULT",
            "REQUEST_OPERATION",
            "QUERY_HISTORY",
            "GENERAL_INQUIRY",
        ],
        description="Recognized intents"
    )

    class Config:
        env_prefix = "NLP_INTENT_"


class ServiceConfig(BaseSettings):
    """Main NLP service configuration."""

    service_name: str = Field(default="gmcp-nlp")
    service_version: str = Field(default="1.0.0")
    host: str = Field(default="0.0.0.0")
    port: int = Field(default=8004)
    workers: int = Field(default=2)
    log_level: str = Field(default="INFO")
    debug: bool = Field(default=False)

    # JWT Authentication
    jwt_secret_key: str = Field(
        default="dev-secret-key-change-in-production",
        env="JWT_SECRET_KEY",
        description="JWT secret key for token verification"
    )

    # Performance targets
    target_ner_f1: float = Field(
        default=0.90,
        description="Target NER F1 score"
    )
    target_p99_latency_ms: float = Field(
        default=100.0,
        description="Target P99 latency in ms"
    )

    # Sub-configurations
    ner: NERConfig = Field(default_factory=NERConfig)
    relation: RelationConfig = Field(default_factory=RelationConfig)
    intent: IntentConfig = Field(default_factory=IntentConfig)

    class Config:
        env_prefix = "NLP_"


@lru_cache()
def get_config() -> ServiceConfig:
    """Get cached service configuration."""
    return ServiceConfig()
