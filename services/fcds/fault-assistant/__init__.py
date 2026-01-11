"""
FCDS Fault Assistant Service

Intelligent fault collaborative assistant providing:
- Multi-source alarm semantic aggregation
- Evidence chain construction
- Procedure-based and case-based disposal recommendations
"""

from .models.alarm import AggregatedAlarm, AlarmGroup, AlarmCorrelation
from .models.evidence import EvidenceChain, EvidenceItem, EvidenceType
from .models.recommendation import DisposalRecommendation, RecommendationStep
from .aggregation.semantic import SemanticAggregator
from .aggregation.temporal import TemporalGrouper
from .aggregation.spatial import SpatialCorrelator
from .evidence.builder import EvidenceChainBuilder
from .recommendation.engine import RecommendationEngine
from .service import FaultAssistantService, FaultAssistantConfig, FaultAssistantResult
from .integration import (
    AlarmStreamClient,
    DiagnosisClient,
    DecisionClient,
    ChatServiceClient,
    alarm_event_to_raw,
)

__all__ = [
    # Models
    "AggregatedAlarm",
    "AlarmGroup",
    "AlarmCorrelation",
    "EvidenceChain",
    "EvidenceItem",
    "EvidenceType",
    "DisposalRecommendation",
    "RecommendationStep",
    # Aggregation
    "SemanticAggregator",
    "TemporalGrouper",
    "SpatialCorrelator",
    # Evidence
    "EvidenceChainBuilder",
    # Recommendation
    "RecommendationEngine",
    # Integration service
    "FaultAssistantService",
    "FaultAssistantConfig",
    "FaultAssistantResult",
    "AlarmStreamClient",
    "DiagnosisClient",
    "DecisionClient",
    "ChatServiceClient",
    "alarm_event_to_raw",
]
