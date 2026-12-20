"""
FCDS Fault Diagnosis Service

故障诊断服务 - 提供故障分类、定位和神经-符号推理能力。
"""

from .config import AppConfig, config
from .diagnosis_engine import (DiagnosisEngine, DiagnosisRequest,
                               DiagnosisResult, DiagnosisStatus)
from .fault_classifier import (AlarmInfo, ElectricalFeatures,
                               FaultClassification, FaultClassifier,
                               FaultSeverity, FaultType, MockFaultClassifier)
from .fault_locator import (FaultLocation, FaultLocator, LocationMethod,
                            MeasurementData, MockFaultLocator, TopologyInfo)
from .neural_symbolic import (ConfidenceLevel, EvidenceType, NeuralEvidence,
                              NeuralSymbolicReasoner, ReasoningChain,
                              SymbolicRule)

__version__ = "1.0.0"

__all__ = [
    # Config
    "config",
    "AppConfig",
    # Diagnosis Engine
    "DiagnosisEngine",
    "DiagnosisRequest",
    "DiagnosisResult",
    "DiagnosisStatus",
    # Classifier
    "FaultClassifier",
    "MockFaultClassifier",
    "FaultType",
    "FaultSeverity",
    "FaultClassification",
    "ElectricalFeatures",
    "AlarmInfo",
    # Locator
    "FaultLocator",
    "MockFaultLocator",
    "FaultLocation",
    "LocationMethod",
    "TopologyInfo",
    "MeasurementData",
    # Neural-Symbolic
    "NeuralSymbolicReasoner",
    "NeuralEvidence",
    "SymbolicRule",
    "ReasoningChain",
    "EvidenceType",
    "ConfidenceLevel",
]
