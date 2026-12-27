"""
FCDS Fault Assistant Service

Intelligent fault collaborative assistant providing:
- Multi-source alarm semantic aggregation
- Evidence chain construction
- Procedure-based and case-based disposal recommendations
"""

from .aggregation.semantic import SemanticAggregator
from .aggregation.spatial import SpatialCorrelator
from .aggregation.temporal import TemporalGrouper
from .evidence.builder import EvidenceChainBuilder
from .integration import (AlarmStreamClient, ChatServiceClient, DecisionClient,
                          DiagnosisClient, alarm_event_to_raw)
from .models.alarm import AggregatedAlarm, AlarmCorrelation, AlarmGroup
from .models.evidence import EvidenceChain, EvidenceItem, EvidenceType
from .models.recommendation import DisposalRecommendation, RecommendationStep
from .recommendation.engine import RecommendationEngine
from .service import (FaultAssistantConfig, FaultAssistantResult,
                      FaultAssistantService)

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
