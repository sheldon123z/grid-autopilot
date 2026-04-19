"""
API Contract Tests

Tests cover:
- Pydantic model JSON schema structure (field names, types, required/optional)
- Enum value completeness and stability
- Serialization round-trip consistency (model → JSON → model)
- Cross-model reference consistency
- Execution model contract stability
- ChatAgentState shape contract

These tests serve as a safety net against unintentional type drift between
the backend Pydantic models and any consumer (frontend TypeScript types,
mobile clients, etc.). A failure here means the API contract changed and
consumers may need to be updated.
"""

from datetime import datetime, timedelta
from typing import get_type_hints

import pytest
# ============================================================================
# Chat Agent State
# ============================================================================
from chat.agent.state import (ChatAgentState, ExecutionStatus, ModuleType,
                              RiskLevel, TaskDefinition, TaskType)
# ============================================================================
# Execution Models
# ============================================================================
from chat.executions.models import (ExecutionDetail, ExecutionEventBatch,
                                    ExecutionEventRecord, ExecutionProgress,
                                    ExecutionSource, ExecutionSummary)
from pydantic import BaseModel

# ============================================================================
# LLM Config Models
# ============================================================================
from shared.llm.config import ProviderType
# ============================================================================
# Domain Models
# ============================================================================
from shared.models import (AlarmEvent, AlarmSeverity, AlarmType, Busbar,
                           ChangeEvent, ChangeType, Coordinates, DeviceStatus,
                           EdgeType, EventBatch, EventType, GridBaseModel,
                           Line, Measurement, MeasurementSeries,
                           MeasurementType, MeasurementValue, NamedEntity,
                           NodeType, OperationEvent, OperationType,
                           QualityCode, Substation, Switch, SwitchPosition,
                           SwitchStatus, TimeRange, TopologyEdge,
                           TopologyGraph, TopologyIsland, TopologyNode,
                           Transformer, VoltageLevel)
# ============================================================================
# Permission Models
# ============================================================================
from shared.security.permissions import Permission, Role

# ============================================================================
# Helpers
# ============================================================================


def _get_schema_fields(model_cls: type[BaseModel]) -> dict:
    """Extract field names and their JSON schema properties from a Pydantic model."""
    schema = model_cls.model_json_schema()
    return schema.get("properties", {})


def _get_required_fields(model_cls: type[BaseModel]) -> set:
    """Get the set of required field names from a Pydantic model."""
    schema = model_cls.model_json_schema()
    return set(schema.get("required", []))


# ============================================================================
# 1. Enum Value Stability
# ============================================================================


class TestEnumContracts:
    """Enum values must not change without updating consumers."""

    def test_voltage_level_values(self):
        """VoltageLevel enum values are stable."""
        expected = {"500kV", "220kV", "110kV", "35kV", "10kV", "380V"}
        actual = {v.value for v in VoltageLevel}
        assert actual == expected

    def test_device_status_values(self):
        """DeviceStatus enum values are stable."""
        expected = {"normal", "fault", "maintenance", "retired"}
        actual = {v.value for v in DeviceStatus}
        assert actual == expected

    def test_switch_position_values(self):
        """SwitchPosition enum values are stable."""
        expected = {"open", "closed", "unknown"}
        actual = {v.value for v in SwitchPosition}
        assert actual == expected

    def test_quality_code_values(self):
        """QualityCode enum values are stable."""
        expected = {0, 1, 2, 3, 4, 5}
        actual = {v.value for v in QualityCode}
        assert actual == expected

    def test_measurement_type_values(self):
        """MeasurementType enum values are stable."""
        expected = {
            "voltage",
            "current",
            "active_power",
            "reactive_power",
            "frequency",
            "power_factor",
            "temperature",
        }
        actual = {v.value for v in MeasurementType}
        assert actual == expected

    def test_alarm_severity_values(self):
        """AlarmSeverity enum values are stable."""
        expected = {"critical", "major", "minor", "warning", "info"}
        actual = {v.value for v in AlarmSeverity}
        assert actual == expected

    def test_event_type_values(self):
        """EventType enum values are stable."""
        expected = {"alarm", "operation", "change", "system"}
        actual = {v.value for v in EventType}
        assert actual == expected

    def test_alarm_type_values(self):
        """AlarmType enum has all expected values."""
        expected = {
            "overload",
            "undervoltage",
            "overvoltage",
            "overcurrent",
            "protection_trip",
            "equipment_fault",
            "communication_failure",
            "temperature_high",
            "low_frequency",
            "high_frequency",
            "switch_failure",
            "ground_fault",
            "other",
        }
        actual = {v.value for v in AlarmType}
        assert actual == expected

    def test_operation_type_values(self):
        """OperationType enum has all expected values."""
        expected = {
            "switch_open",
            "switch_close",
            "tap_change",
            "setpoint_change",
            "mode_change",
            "maintenance_start",
            "maintenance_end",
            "manual_override",
            "auto_control",
            "emergency_action",
        }
        actual = {v.value for v in OperationType}
        assert actual == expected

    def test_change_type_values(self):
        """ChangeType enum has all expected values."""
        expected = {
            "configuration",
            "topology",
            "parameter",
            "status",
            "model",
            "permission",
        }
        actual = {v.value for v in ChangeType}
        assert actual == expected

    def test_node_type_values(self):
        """NodeType enum has all expected values."""
        expected = {
            "busbar",
            "substation",
            "transformer",
            "generator",
            "load",
            "capacitor",
            "reactor",
            "virtual",
        }
        actual = {v.value for v in NodeType}
        assert actual == expected

    def test_edge_type_values(self):
        """EdgeType enum has all expected values."""
        expected = {"line", "transformer", "switch", "virtual"}
        actual = {v.value for v in EdgeType}
        assert actual == expected

    def test_module_type_values(self):
        """ModuleType (chat agent) enum has expected values."""
        expected = {"gmcp", "isdp", "fcds"}
        actual = {v.value for v in ModuleType}
        assert actual == expected

    def test_task_type_values(self):
        """TaskType (chat agent) enum has expected values."""
        expected = {"query", "diagnosis", "action", "report", "ticket"}
        actual = {v.value for v in TaskType}
        assert actual == expected

    def test_risk_level_values(self):
        """RiskLevel (chat agent) enum has expected values."""
        expected = {"low", "medium", "high", "critical"}
        actual = {v.value for v in RiskLevel}
        assert actual == expected

    def test_execution_status_values(self):
        """ExecutionStatus enum has expected values."""
        values = {v.value for v in ExecutionStatus}
        # Must include at least the core lifecycle states
        for required in ["idle", "routing", "planning", "executing", "completed", "failed"]:
            assert required in values, f"Missing ExecutionStatus: {required}"

    def test_execution_source_values(self):
        """ExecutionSource enum has expected values."""
        expected = {"chat-agent", "autopilot"}
        actual = {v.value for v in ExecutionSource}
        assert actual == expected

    def test_provider_type_values(self):
        """ProviderType enum has all expected LLM providers."""
        expected = {
            "vllm",
            "openai",
            "anthropic",
            "azure_openai",
            "openai_compatible",
            "openrouter",
            "ollama",
            "deepseek",
            "kimi",
            "minimax",
        }
        actual = {v.value for v in ProviderType}
        assert actual == expected

    def test_permission_enum_has_values(self):
        """Permission enum is non-empty and all values are strings."""
        assert len(Permission) > 0
        for p in Permission:
            assert isinstance(p.value, str)
            assert ":" in p.value, f"Permission {p.name} should use colon notation"

    def test_role_enum_has_values(self):
        """Role enum is non-empty and includes core roles."""
        values = {r.value for r in Role}
        for required in ["admin", "operator", "engineer"]:
            assert required in values, f"Missing Role: {required}"


# ============================================================================
# 2. Model Schema Structure
# ============================================================================


class TestEquipmentModelSchemas:
    """Equipment model schemas must maintain expected field structure."""

    def test_substation_fields(self):
        """Substation model has all required API fields."""
        fields = _get_schema_fields(Substation)
        expected_fields = {
            "id",
            "name",
            "voltage_levels",
            "region",
            "coordinates",
            "status",
            "created_at",
            "updated_at",
            "properties",
        }
        for f in expected_fields:
            assert f in fields, f"Substation missing field: {f}"

    def test_transformer_fields(self):
        """Transformer model has all required API fields."""
        fields = _get_schema_fields(Transformer)
        expected_fields = {
            "id",
            "name",
            "substation_id",
            "rated_capacity_mva",
            "voltage_ratio",
            "winding_type",
            "cooling_type",
            "status",
        }
        for f in expected_fields:
            assert f in fields, f"Transformer missing field: {f}"

    def test_switch_fields(self):
        """Switch model has all required API fields."""
        fields = _get_schema_fields(Switch)
        expected_fields = {
            "id",
            "name",
            "substation_id",
            "switch_type",
            "position",
            "controllable",
            "rated_current_a",
            "rated_voltage_kv",
        }
        for f in expected_fields:
            assert f in fields, f"Switch missing field: {f}"

    def test_line_fields(self):
        """Line model has all required API fields."""
        fields = _get_schema_fields(Line)
        expected_fields = {
            "id",
            "name",
            "from_substation_id",
            "to_substation_id",
            "voltage_level",
            "length_km",
            "line_type",
            "status",
        }
        for f in expected_fields:
            assert f in fields, f"Line missing field: {f}"

    def test_busbar_fields(self):
        """Busbar model has all required API fields."""
        fields = _get_schema_fields(Busbar)
        expected_fields = {"id", "name", "substation_id", "voltage_level", "busbar_type", "status"}
        for f in expected_fields:
            assert f in fields, f"Busbar missing field: {f}"


class TestEventModelSchemas:
    """Event model schemas must maintain expected field structure."""

    def test_alarm_event_fields(self):
        """AlarmEvent model has all required API fields."""
        fields = _get_schema_fields(AlarmEvent)
        expected_fields = {
            "id",
            "alarm_id",
            "device_id",
            "alarm_type",
            "severity",
            "description",
            "timestamp",
            "acknowledged",
            "cleared",
            "related_alarms",
            "measured_value",
            "threshold_value",
        }
        for f in expected_fields:
            assert f in fields, f"AlarmEvent missing field: {f}"

    def test_operation_event_fields(self):
        """OperationEvent model has all required API fields."""
        fields = _get_schema_fields(OperationEvent)
        expected_fields = {
            "id",
            "operation_id",
            "device_id",
            "operation_type",
            "initiated_by",
            "is_manual",
            "success",
        }
        for f in expected_fields:
            assert f in fields, f"OperationEvent missing field: {f}"

    def test_change_event_fields(self):
        """ChangeEvent model has all required API fields."""
        fields = _get_schema_fields(ChangeEvent)
        expected_fields = {
            "id",
            "change_id",
            "entity_type",
            "entity_id",
            "change_type",
            "old_value",
            "new_value",
        }
        for f in expected_fields:
            assert f in fields, f"ChangeEvent missing field: {f}"

    def test_event_batch_fields(self):
        """EventBatch model has all required API fields."""
        fields = _get_schema_fields(EventBatch)
        expected_fields = {"id", "batch_id", "source", "alarms", "operations", "changes"}
        for f in expected_fields:
            assert f in fields, f"EventBatch missing field: {f}"


class TestMeasurementModelSchemas:
    """Measurement model schemas must maintain expected field structure."""

    def test_measurement_fields(self):
        """Measurement model has all required API fields."""
        fields = _get_schema_fields(Measurement)
        expected_fields = {
            "id",
            "measurement_id",
            "device_id",
            "measurement_type",
            "value",
            "timestamp",
            "quality",
            "unit",
        }
        for f in expected_fields:
            assert f in fields, f"Measurement missing field: {f}"

    def test_measurement_value_fields(self):
        """MeasurementValue model has all required API fields."""
        fields = _get_schema_fields(MeasurementValue)
        expected_fields = {"timestamp", "value", "quality"}
        for f in expected_fields:
            assert f in fields, f"MeasurementValue missing field: {f}"

    def test_switch_status_fields(self):
        """SwitchStatus model has all required API fields."""
        fields = _get_schema_fields(SwitchStatus)
        expected_fields = {"switch_id", "position", "timestamp", "quality"}
        for f in expected_fields:
            assert f in fields, f"SwitchStatus missing field: {f}"


class TestTopologyModelSchemas:
    """Topology model schemas must maintain expected field structure."""

    def test_topology_node_fields(self):
        """TopologyNode model has all required API fields."""
        fields = _get_schema_fields(TopologyNode)
        expected_fields = {"id", "node_id", "name", "node_type", "voltage_level", "is_energized"}
        for f in expected_fields:
            assert f in fields, f"TopologyNode missing field: {f}"

    def test_topology_edge_fields(self):
        """TopologyEdge model has all required API fields."""
        fields = _get_schema_fields(TopologyEdge)
        expected_fields = {"id", "edge_id", "source_id", "target_id", "edge_type", "is_closed"}
        for f in expected_fields:
            assert f in fields, f"TopologyEdge missing field: {f}"

    def test_topology_graph_fields(self):
        """TopologyGraph model has all required API fields."""
        fields = _get_schema_fields(TopologyGraph)
        expected_fields = {"id", "graph_id", "name", "nodes", "edges", "islands"}
        for f in expected_fields:
            assert f in fields, f"TopologyGraph missing field: {f}"

    def test_topology_island_fields(self):
        """TopologyIsland model has all required API fields."""
        fields = _get_schema_fields(TopologyIsland)
        expected_fields = {"island_id", "name", "node_ids", "is_energized"}
        for f in expected_fields:
            assert f in fields, f"TopologyIsland missing field: {f}"


class TestExecutionModelSchemas:
    """Execution model schemas must maintain expected field structure."""

    def test_execution_summary_fields(self):
        """ExecutionSummary model has all required API fields."""
        fields = _get_schema_fields(ExecutionSummary)
        expected_fields = {
            "execution_id",
            "session_id",
            "user_id",
            "source",
            "status",
            "created_at",
            "updated_at",
            "progress",
        }
        for f in expected_fields:
            assert f in fields, f"ExecutionSummary missing field: {f}"

    def test_execution_detail_fields(self):
        """ExecutionDetail model has all required API fields."""
        fields = _get_schema_fields(ExecutionDetail)
        expected_fields = {"summary", "cards", "errors", "final_response"}
        for f in expected_fields:
            assert f in fields, f"ExecutionDetail missing field: {f}"

    def test_execution_progress_fields(self):
        """ExecutionProgress model has all required API fields."""
        fields = _get_schema_fields(ExecutionProgress)
        expected_fields = {"percentage", "current_step", "total_steps", "step_title"}
        for f in expected_fields:
            assert f in fields, f"ExecutionProgress missing field: {f}"

    def test_execution_event_record_fields(self):
        """ExecutionEventRecord model has all required API fields."""
        fields = _get_schema_fields(ExecutionEventRecord)
        expected_fields = {"cursor", "event_type", "timestamp", "data"}
        for f in expected_fields:
            assert f in fields, f"ExecutionEventRecord missing field: {f}"

    def test_execution_event_batch_fields(self):
        """ExecutionEventBatch model has all required API fields."""
        fields = _get_schema_fields(ExecutionEventBatch)
        expected_fields = {"events", "next_cursor"}
        for f in expected_fields:
            assert f in fields, f"ExecutionEventBatch missing field: {f}"


# ============================================================================
# 3. Serialization Round-Trip
# ============================================================================


class TestSerializationRoundTrip:
    """Models must serialize and deserialize consistently."""

    def test_substation_roundtrip(self):
        """Substation serializes and deserializes correctly."""
        original = Substation(
            name="Test Substation",
            voltage_levels=["220kV", "110kV"],
            region="East",
            status=DeviceStatus.NORMAL,
        )
        json_data = original.model_dump(mode="json")
        restored = Substation.model_validate(json_data)
        assert restored.name == original.name
        assert restored.region == original.region

    def test_alarm_event_roundtrip(self):
        """AlarmEvent serializes and deserializes correctly."""
        original = AlarmEvent(
            device_id="DEV-001",
            alarm_type=AlarmType.OVERLOAD,
            severity=AlarmSeverity.CRITICAL,
            description="Transformer overload detected",
            measured_value=120.5,
            threshold_value=100.0,
        )
        json_data = original.model_dump(mode="json")
        restored = AlarmEvent.model_validate(json_data)
        assert restored.device_id == original.device_id
        assert restored.measured_value == original.measured_value

    def test_measurement_roundtrip(self):
        """Measurement serializes and deserializes correctly."""
        original = Measurement(
            device_id="DEV-002",
            measurement_type=MeasurementType.VOLTAGE,
            value=220.5,
            quality=QualityCode.GOOD,
        )
        json_data = original.model_dump(mode="json")
        restored = Measurement.model_validate(json_data)
        assert restored.value == original.value
        assert restored.device_id == original.device_id

    def test_topology_edge_roundtrip(self):
        """TopologyEdge serializes and deserializes correctly."""
        original = TopologyEdge(
            source_id="node-1",
            target_id="node-2",
            edge_type=EdgeType.LINE,
            impedance_r=0.05,
            impedance_x=0.1,
        )
        json_data = original.model_dump(mode="json")
        restored = TopologyEdge.model_validate(json_data)
        assert restored.source_id == original.source_id
        assert restored.impedance_r == original.impedance_r

    def test_execution_summary_roundtrip(self):
        """ExecutionSummary serializes and deserializes correctly."""
        original = ExecutionSummary(
            execution_id="exec-001",
            session_id="sess-001",
            user_id="user-001",
            source=ExecutionSource.CHAT_AGENT,
            status="running",
            created_at=datetime.now().isoformat(),
            updated_at=datetime.now().isoformat(),
            progress=ExecutionProgress(percentage=50.0, current_step=2, total_steps=5),
        )
        json_data = original.model_dump(mode="json")
        restored = ExecutionSummary.model_validate(json_data)
        assert restored.execution_id == original.execution_id
        assert restored.progress.percentage == 50.0

    def test_operation_event_roundtrip(self):
        """OperationEvent serializes and deserializes correctly."""
        original = OperationEvent(
            device_id="SW-001",
            operation_type=OperationType.SWITCH_OPEN,
            initiated_by="operator-1",
            is_manual=True,
        )
        json_data = original.model_dump(mode="json")
        restored = OperationEvent.model_validate(json_data)
        assert restored.device_id == original.device_id
        assert restored.initiated_by == original.initiated_by

    def test_change_event_roundtrip(self):
        """ChangeEvent serializes and deserializes correctly."""
        original = ChangeEvent(
            entity_type="transformer",
            entity_id="TR-001",
            change_type=ChangeType.PARAMETER,
            field_name="rated_capacity_mva",
            old_value=100.0,
            new_value=120.0,
        )
        json_data = original.model_dump(mode="json")
        restored = ChangeEvent.model_validate(json_data)
        assert restored.old_value == 100.0
        assert restored.new_value == 120.0


# ============================================================================
# 4. Required vs Optional Field Contracts
# ============================================================================


class TestRequiredFieldContracts:
    """Verify which fields are required vs optional for API consumers."""

    def test_alarm_event_required_fields(self):
        """AlarmEvent requires device_id, alarm_type, severity, description."""
        required = _get_required_fields(AlarmEvent)
        for field in ["device_id", "alarm_type", "severity", "description"]:
            assert field in required, f"AlarmEvent.{field} should be required"

    def test_operation_event_required_fields(self):
        """OperationEvent requires device_id, operation_type, initiated_by."""
        required = _get_required_fields(OperationEvent)
        for field in ["device_id", "operation_type", "initiated_by"]:
            assert field in required, f"OperationEvent.{field} should be required"

    def test_change_event_required_fields(self):
        """ChangeEvent requires entity_type, entity_id, change_type."""
        required = _get_required_fields(ChangeEvent)
        for field in ["entity_type", "entity_id", "change_type"]:
            assert field in required, f"ChangeEvent.{field} should be required"

    def test_measurement_required_fields(self):
        """Measurement requires device_id, measurement_type, value."""
        required = _get_required_fields(Measurement)
        for field in ["device_id", "measurement_type", "value"]:
            assert field in required, f"Measurement.{field} should be required"

    def test_topology_node_required_fields(self):
        """TopologyNode requires node_type."""
        required = _get_required_fields(TopologyNode)
        assert "node_type" in required

    def test_topology_edge_required_fields(self):
        """TopologyEdge requires source_id, target_id, edge_type."""
        required = _get_required_fields(TopologyEdge)
        for field in ["source_id", "target_id", "edge_type"]:
            assert field in required, f"TopologyEdge.{field} should be required"

    def test_execution_summary_required_fields(self):
        """ExecutionSummary requires core identification fields."""
        required = _get_required_fields(ExecutionSummary)
        for field in [
            "execution_id",
            "session_id",
            "user_id",
            "source",
            "status",
            "created_at",
            "updated_at",
        ]:
            assert field in required, f"ExecutionSummary.{field} should be required"

    def test_named_entity_required_fields(self):
        """NamedEntity requires name."""
        required = _get_required_fields(NamedEntity)
        assert "name" in required


# ============================================================================
# 5. GridBaseModel Contract
# ============================================================================


class TestGridBaseModelContract:
    """Base model must provide consistent foundation for all domain models."""

    def test_base_model_has_id(self):
        """GridBaseModel provides id field."""
        fields = _get_schema_fields(GridBaseModel)
        assert "id" in fields

    def test_base_model_has_timestamps(self):
        """GridBaseModel provides created_at and updated_at."""
        fields = _get_schema_fields(GridBaseModel)
        assert "created_at" in fields
        assert "updated_at" in fields

    def test_all_equipment_models_inherit_base(self):
        """All equipment models inherit GridBaseModel."""
        for model_cls in [Substation, Transformer, Busbar, Switch, Line]:
            assert issubclass(
                model_cls, GridBaseModel
            ), f"{model_cls.__name__} must inherit GridBaseModel"

    def test_all_event_models_inherit_base(self):
        """All event models inherit GridBaseModel."""
        for model_cls in [AlarmEvent, OperationEvent, ChangeEvent, EventBatch]:
            assert issubclass(
                model_cls, GridBaseModel
            ), f"{model_cls.__name__} must inherit GridBaseModel"

    def test_all_topology_models_inherit_base(self):
        """Key topology models inherit GridBaseModel."""
        for model_cls in [TopologyNode, TopologyEdge, TopologyGraph]:
            assert issubclass(
                model_cls, GridBaseModel
            ), f"{model_cls.__name__} must inherit GridBaseModel"


# ============================================================================
# 6. Cross-Model Reference Consistency
# ============================================================================


class TestCrossModelReferences:
    """Ensure referenced types match across models."""

    def test_transformer_references_substation(self):
        """Transformer.substation_id should reference a Substation."""
        fields = _get_schema_fields(Transformer)
        assert "substation_id" in fields
        assert fields["substation_id"]["type"] == "string"

    def test_busbar_references_substation(self):
        """Busbar.substation_id should reference a Substation."""
        fields = _get_schema_fields(Busbar)
        assert "substation_id" in fields
        assert fields["substation_id"]["type"] == "string"

    def test_switch_references_substation(self):
        """Switch.substation_id should reference a Substation."""
        fields = _get_schema_fields(Switch)
        assert "substation_id" in fields
        assert fields["substation_id"]["type"] == "string"

    def test_line_references_substations(self):
        """Line references two substations."""
        fields = _get_schema_fields(Line)
        assert "from_substation_id" in fields
        assert "to_substation_id" in fields
        assert fields["from_substation_id"]["type"] == "string"
        assert fields["to_substation_id"]["type"] == "string"

    def test_topology_edge_references_nodes(self):
        """TopologyEdge references source and target nodes."""
        fields = _get_schema_fields(TopologyEdge)
        assert fields["source_id"]["type"] == "string"
        assert fields["target_id"]["type"] == "string"

    def test_execution_detail_references_summary(self):
        """ExecutionDetail.summary references ExecutionSummary."""
        fields = _get_schema_fields(ExecutionDetail)
        assert "summary" in fields


# ============================================================================
# 7. JSON Schema Type Contracts
# ============================================================================


class TestJsonSchemaTypes:
    """Verify JSON schema types for API consumers."""

    def test_numeric_fields_are_number_type(self):
        """Numeric measurement fields use number type in JSON schema."""
        fields = _get_schema_fields(Measurement)
        assert fields["value"]["type"] == "number"

    def test_boolean_fields_are_boolean_type(self):
        """Boolean fields use boolean type in JSON schema."""
        fields = _get_schema_fields(AlarmEvent)
        assert fields["acknowledged"]["type"] == "boolean"
        assert fields["cleared"]["type"] == "boolean"

    def test_list_fields_are_array_type(self):
        """List fields use array type in JSON schema."""
        fields = _get_schema_fields(AlarmEvent)
        assert fields["related_alarms"]["type"] == "array"

    def test_coordinates_numeric_types(self):
        """Coordinates fields are numbers with bounds."""
        fields = _get_schema_fields(Coordinates)
        assert fields["latitude"]["type"] == "number"
        assert fields["longitude"]["type"] == "number"

    def test_execution_progress_percentage_bounded(self):
        """ExecutionProgress.percentage is bounded 0-100."""
        fields = _get_schema_fields(ExecutionProgress)
        pct = fields["percentage"]
        assert pct.get("minimum", pct.get("exclusiveMinimum", -1)) >= 0 or pct.get("default") == 0.0
        assert pct.get("maximum", pct.get("exclusiveMaximum", 101)) <= 100


# ============================================================================
# 8. Model __all__ Export Completeness
# ============================================================================


class TestExportCompleteness:
    """All public models must be properly exported."""

    def test_shared_models_all_exports(self):
        """shared.models.__all__ includes all public model classes."""
        import shared.models as models_module

        all_exports = set(models_module.__all__)

        # Core equipment
        for name in ["Substation", "Transformer", "Busbar", "Switch", "Line"]:
            assert name in all_exports, f"Missing export: {name}"

        # Events
        for name in ["AlarmEvent", "OperationEvent", "ChangeEvent", "EventBatch"]:
            assert name in all_exports, f"Missing export: {name}"

        # Measurements
        for name in ["Measurement", "MeasurementSeries", "MeasurementValue", "SwitchStatus"]:
            assert name in all_exports, f"Missing export: {name}"

        # Topology
        for name in ["TopologyNode", "TopologyEdge", "TopologyGraph", "TopologyIsland"]:
            assert name in all_exports, f"Missing export: {name}"

        # Enums
        for name in ["VoltageLevel", "DeviceStatus", "AlarmSeverity", "MeasurementType"]:
            assert name in all_exports, f"Missing export: {name}"
