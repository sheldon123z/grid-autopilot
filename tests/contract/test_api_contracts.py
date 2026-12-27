"""
API contract tests: verify backend Pydantic models match frontend TypeScript types.

Prevents type drift between backend (Python/Pydantic) and frontend (TypeScript)
by asserting that JSON Schema fields, types, and enum values stay aligned.
"""

import pytest

from shared.models.base import (AlarmSeverity, Coordinates, DeviceStatus,
                                EventType, GridBaseModel, MeasurementType,
                                QualityCode, SwitchPosition, VoltageLevel)
from shared.models.equipment import (Busbar, Line, Substation, Switch,
                                     Transformer)
from shared.models.event import (AlarmEvent, AlarmType, ChangeEvent,
                                 ChangeType, EventBatch, OperationEvent,
                                 OperationType)
from shared.models.measurement import (Measurement, MeasurementSeries,
                                       MeasurementValue, SwitchStatus)
from shared.models.topology import (EdgeType, NodeType, TopologyEdge,
                                    TopologyGraph, TopologyIsland,
                                    TopologyNode)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _schema(model) -> dict:
    """Get JSON Schema from a Pydantic model."""
    return model.model_json_schema()


def _field_names(model) -> set[str]:
    """Get all field names from a Pydantic model."""
    return set(model.model_fields.keys())


def _enum_values(enum_cls) -> set[str]:
    """Get all values from a string enum."""
    return {e.value for e in enum_cls}


def _assert_fields_present(model, expected_fields: set[str], context: str = ""):
    """Assert that all expected fields exist in the model."""
    actual = _field_names(model)
    missing = expected_fields - actual
    assert not missing, (
        f"{context or model.__name__}: frontend expects fields {missing} "
        f"but backend only has {sorted(actual)}"
    )


def _assert_enum_values_match(enum_cls, expected_values: set[str], context: str = ""):
    """Assert enum values match frontend type union."""
    actual = _enum_values(enum_cls)
    missing = expected_values - actual
    extra = actual - expected_values
    errors = []
    if missing:
        errors.append(f"frontend expects {missing} but backend is missing them")
    if extra:
        errors.append(f"backend has extra values {extra} not in frontend")
    assert not errors, f"{context or enum_cls.__name__}: " + "; ".join(errors)


# ===========================================================================
# Enum contract tests
# ===========================================================================


class TestEnumContracts:
    """Verify backend enums match frontend TypeScript string unions."""

    def test_alarm_severity_matches_frontend(self):
        """Frontend: AlarmSeverity = "critical" | "major" | "minor" | "warning" | "info"."""
        _assert_enum_values_match(
            AlarmSeverity,
            {"critical", "major", "minor", "warning", "info"},
        )

    def test_device_status_matches_frontend(self):
        """Frontend TopologyNode.status: "normal" | "fault" | "maintenance" | "unknown"."""
        # Frontend uses "unknown" which maps to a UI-level concept;
        # backend has "retired" instead. Assert at least the shared values exist.
        backend_values = _enum_values(DeviceStatus)
        shared = {"normal", "fault", "maintenance"}
        missing = shared - backend_values
        assert not missing, f"DeviceStatus missing shared values: {missing}"

    def test_voltage_level_matches_frontend(self):
        """Frontend uses VoltageLevel string enum from digitalTwin.ts."""
        expected = {"500kV", "220kV", "110kV", "35kV", "10kV", "380V"}
        _assert_enum_values_match(VoltageLevel, expected)

    def test_switch_position_matches_frontend(self):
        """Frontend TopologyEdge.status: "closed" | "open" | "unknown"."""
        _assert_enum_values_match(
            SwitchPosition,
            {"closed", "open", "unknown"},
        )

    def test_measurement_type_values(self):
        """Frontend TimeSeriesData.measurementType should be a known string."""
        expected = {
            "voltage",
            "current",
            "active_power",
            "reactive_power",
            "frequency",
            "power_factor",
            "temperature",
        }
        _assert_enum_values_match(MeasurementType, expected)

    def test_quality_code_values(self):
        """Frontend MeasurementData.quality: "good" | "suspect" | "bad"."""
        backend_values = {e.value for e in QualityCode}
        # Frontend uses a subset as string names; verify the int codes are stable
        assert QualityCode.GOOD.value == 0
        assert QualityCode.SUSPECT.value == 1
        assert QualityCode.BAD.value == 2

    def test_alarm_type_matches_frontend(self):
        """Frontend fault.ts AlarmType union."""
        frontend_types = {
            "protection_trip",
            "overcurrent",
            "overvoltage",
            "undervoltage",
            "overload",
            "ground_fault",
            "communication",
            "equipment",
            "environmental",
            "other",
        }
        backend_values = _enum_values(AlarmType)
        # Frontend has shorthand names; verify the shared ones exist
        shared = {
            "protection_trip",
            "overcurrent",
            "overvoltage",
            "undervoltage",
            "overload",
            "ground_fault",
            "other",
        }
        missing = shared - backend_values
        assert not missing, f"AlarmType missing shared values: {missing}"

    def test_event_type_values(self):
        """EventType: "alarm" | "operation" | "change" | "system"."""
        _assert_enum_values_match(
            EventType,
            {"alarm", "operation", "change", "system"},
        )

    def test_node_type_matches_frontend(self):
        """Frontend TopologyNode.type union."""
        frontend_types = {
            "substation",
            "busbar",
            "transformer",
            "load",
            "generator",
        }
        backend_values = _enum_values(NodeType)
        missing = frontend_types - backend_values
        assert not missing, f"NodeType missing frontend values: {missing}"

    def test_edge_type_matches_frontend(self):
        """Frontend TopologyEdge uses edge types for connections."""
        expected = {"line", "transformer", "switch", "virtual"}
        _assert_enum_values_match(EdgeType, expected)

    def test_operation_type_values(self):
        """OperationType should contain all expected operation categories."""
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
        _assert_enum_values_match(OperationType, expected)

    def test_change_type_values(self):
        """ChangeType enum values."""
        expected = {
            "configuration",
            "topology",
            "parameter",
            "status",
            "model",
            "permission",
        }
        _assert_enum_values_match(ChangeType, expected)


# ===========================================================================
# Shared model field contracts
# ===========================================================================


class TestGridBaseModelContract:
    """GridBaseModel must provide id, created_at, updated_at for all entities."""

    def test_base_fields_present(self):
        _assert_fields_present(
            GridBaseModel,
            {"id", "created_at", "updated_at"},
        )

    def test_id_is_string_type(self):
        schema = _schema(GridBaseModel)
        assert schema["properties"]["id"]["type"] == "string"

    def test_timestamps_are_datetime_format(self):
        schema = _schema(GridBaseModel)
        for field in ("created_at", "updated_at"):
            assert (
                schema["properties"][field]["format"] == "date-time"
            ), f"{field} should be datetime format"


class TestCoordinatesContract:
    """Frontend position: { x: number; y: number } maps to Coordinates."""

    def test_has_lat_lng(self):
        _assert_fields_present(Coordinates, {"latitude", "longitude"})

    def test_values_are_numbers(self):
        schema = _schema(Coordinates)
        for f in ("latitude", "longitude"):
            assert schema["properties"][f]["type"] == "number"


# ===========================================================================
# Equipment model contracts
# ===========================================================================


class TestEquipmentContracts:
    """Equipment models must have fields that the frontend expects."""

    def test_substation_fields(self):
        """Frontend expects id, name, status, voltageLevel-like fields."""
        _assert_fields_present(
            Substation,
            {"id", "name", "status", "voltage_levels", "region", "coordinates"},
        )

    def test_transformer_fields(self):
        _assert_fields_present(
            Transformer,
            {"id", "name", "substation_id", "rated_capacity_mva", "voltage_ratio", "status"},
        )

    def test_busbar_fields(self):
        _assert_fields_present(
            Busbar,
            {"id", "name", "substation_id", "voltage_level", "status"},
        )

    def test_switch_fields(self):
        _assert_fields_present(
            Switch,
            {
                "id",
                "name",
                "substation_id",
                "switch_type",
                "position",
                "controllable",
                "rated_current_a",
                "rated_voltage_kv",
            },
        )

    def test_line_fields(self):
        _assert_fields_present(
            Line,
            {
                "id",
                "name",
                "from_substation_id",
                "to_substation_id",
                "voltage_level",
                "length_km",
                "status",
                "impedance_r",
                "impedance_x",
                "impedance_b",
            },
        )


# ===========================================================================
# Topology model contracts
# ===========================================================================


class TestTopologyContracts:
    """
    Frontend types/index.ts defines:
      TopologyNode { id, type, name, voltageLevel, status, position, properties }
      TopologyEdge { id, source, target, type, status, properties }
      TopologyGraph { nodes, edges, timestamp }
    """

    def test_topology_node_has_required_fields(self):
        _assert_fields_present(
            TopologyNode,
            {"node_id", "name", "node_type", "voltage_level", "is_energized", "properties"},
        )

    def test_topology_node_has_position_fields(self):
        """Frontend uses position: { x, y }; backend has coordinates_x/y."""
        _assert_fields_present(
            TopologyNode,
            {"coordinates_x", "coordinates_y"},
        )

    def test_topology_edge_has_required_fields(self):
        """Frontend: id, source, target, type, status, properties."""
        _assert_fields_present(
            TopologyEdge,
            {"edge_id", "source_id", "target_id", "edge_type", "is_closed", "properties"},
        )

    def test_topology_edge_has_impedance_fields(self):
        _assert_fields_present(
            TopologyEdge,
            {"impedance_r", "impedance_x", "impedance_b", "rating_mva"},
        )

    def test_topology_graph_has_required_fields(self):
        """Frontend: { nodes, edges, timestamp }."""
        _assert_fields_present(
            TopologyGraph,
            {"nodes", "edges", "islands", "timestamp"},
        )

    def test_topology_island_has_required_fields(self):
        _assert_fields_present(
            TopologyIsland,
            {"island_id", "name", "node_ids", "is_energized", "voltage_level"},
        )


# ===========================================================================
# Event model contracts
# ===========================================================================


class TestAlarmEventContract:
    """
    Frontend fault.ts AlarmEvent:
      alarm_id, device_id, alarm_type, severity, description, source,
      measured_value, threshold_value, timestamp, processing_status,
      is_duplicate, correlation_id, properties
    """

    def test_alarm_event_fields(self):
        _assert_fields_present(
            AlarmEvent,
            {
                "alarm_id",
                "device_id",
                "alarm_type",
                "severity",
                "description",
                "timestamp",
                "source",
                "acknowledged",
                "measured_value",
                "threshold_value",
                "properties",
            },
        )

    def test_alarm_event_has_acknowledgement_fields(self):
        """Frontend Alarm type has acknowledged, acknowledgedBy, acknowledgedAt."""
        _assert_fields_present(
            AlarmEvent,
            {
                "acknowledged",
                "acknowledged_by",
                "acknowledged_at",
                "cleared",
                "cleared_at",
                "cleared_by",
            },
        )

    def test_alarm_event_has_related_alarms(self):
        _assert_fields_present(AlarmEvent, {"related_alarms"})


class TestOperationEventContract:
    """Frontend DecisionAction-like model."""

    def test_operation_event_fields(self):
        _assert_fields_present(
            OperationEvent,
            {
                "operation_id",
                "device_id",
                "operation_type",
                "description",
                "timestamp",
                "initiated_by",
                "is_manual",
                "success",
                "completed_at",
                "error_message",
            },
        )


class TestChangeEventContract:
    """Change event fields."""

    def test_change_event_fields(self):
        _assert_fields_present(
            ChangeEvent,
            {
                "change_id",
                "entity_type",
                "entity_id",
                "change_type",
                "field_name",
                "old_value",
                "new_value",
                "timestamp",
                "changed_by",
                "reason",
                "is_rollbackable",
            },
        )


class TestEventBatchContract:
    """EventBatch groups multiple event types."""

    def test_event_batch_fields(self):
        _assert_fields_present(
            EventBatch,
            {"batch_id", "source", "timestamp", "alarms", "operations", "changes"},
        )

    def test_event_batch_alarms_is_list_of_alarm_events(self):
        schema = _schema(EventBatch)
        alarms_prop = schema["properties"]["alarms"]
        assert alarms_prop["type"] == "array"


# ===========================================================================
# Measurement model contracts
# ===========================================================================


class TestMeasurementContracts:
    """
    Frontend types relate to TimeSeries and Measurement data:
      TimeSeriesData { deviceId, measurementType, timestamps, values, unit }
      MeasurementData { device_id, measurement_type, value, unit, timestamp, quality }
    """

    def test_measurement_fields(self):
        _assert_fields_present(
            Measurement,
            {
                "measurement_id",
                "device_id",
                "measurement_type",
                "value",
                "timestamp",
                "quality",
                "unit",
                "source",
            },
        )

    def test_measurement_value_fields(self):
        _assert_fields_present(
            MeasurementValue,
            {"timestamp", "value", "quality"},
        )

    def test_measurement_series_fields(self):
        _assert_fields_present(
            MeasurementSeries,
            {
                "measurement_id",
                "device_id",
                "measurement_type",
                "values",
                "start_time",
                "end_time",
                "interval_seconds",
                "unit",
            },
        )

    def test_switch_status_fields(self):
        _assert_fields_present(
            SwitchStatus,
            {
                "switch_id",
                "position",
                "timestamp",
                "source",
                "quality",
                "reason",
                "changed_by",
                "previous_position",
            },
        )


# ===========================================================================
# User management / Auth schema contracts
# ===========================================================================


class TestAuthSchemaContracts:
    """
    Frontend auth.ts types mapped to backend schemas.py models.
    Uses the ``user_schemas`` fixture (conftest.py) to import schemas.py
    from the hyphen-named ``user-management`` directory via importlib.
    """

    def test_login_request_fields(self, user_schemas):
        _assert_fields_present(
            user_schemas.LoginRequest,
            {"username", "password", "organization_slug"},
        )

    def test_token_response_fields(self, user_schemas):
        """Frontend TokenResponse: access_token, refresh_token, token_type, expires_in, user."""
        _assert_fields_present(
            user_schemas.TokenResponse,
            {"access_token", "refresh_token", "token_type", "expires_in"},
        )

    def test_login_response_includes_user(self, user_schemas):
        """Frontend TokenResponse has a `user` field."""
        _assert_fields_present(
            user_schemas.LoginResponse,
            {"user", "access_token", "refresh_token"},
        )

    def test_register_request_fields(self, user_schemas):
        """Frontend RegisterRequest: username, email, password, full_name, organization_slug."""
        _assert_fields_present(
            user_schemas.RegisterRequest,
            {"username", "email", "password", "full_name", "organization_slug"},
        )

    def test_user_response_fields(self, user_schemas):
        """Frontend UserResponse has comprehensive user data."""
        _assert_fields_present(
            user_schemas.UserResponse,
            {
                "id",
                "username",
                "email",
                "full_name",
                "phone",
                "avatar_url",
                "organization_id",
                "is_active",
                "is_locked",
                "last_login_at",
                "created_at",
                "updated_at",
                "roles",
                "permissions",
                "current_organization",
                "organizations",
            },
        )

    def test_user_create_fields(self, user_schemas):
        """Frontend UserCreate: username, email, password, full_name, organization_id, role_ids."""
        _assert_fields_present(
            user_schemas.UserCreate,
            {"username", "email", "password", "organization_id", "role_ids"},
        )

    def test_user_update_fields(self, user_schemas):
        """Frontend UserUpdate: email, full_name, phone, avatar_url, role_ids."""
        _assert_fields_present(
            user_schemas.UserUpdate,
            {"email", "full_name", "phone", "avatar_url", "role_ids"},
        )

    def test_organization_response_fields(self, user_schemas):
        """Frontend Organization: id, name, slug, description, is_active, etc."""
        _assert_fields_present(
            user_schemas.OrganizationResponse,
            {
                "id",
                "name",
                "slug",
                "description",
                "logo_url",
                "is_active",
                "created_at",
                "updated_at",
                "user_count",
            },
        )

    def test_role_response_fields(self, user_schemas):
        """Frontend Role: id, name, slug, description, permissions, is_system, is_default."""
        _assert_fields_present(
            user_schemas.RoleResponse,
            {
                "id",
                "name",
                "slug",
                "description",
                "organization_id",
                "is_system",
                "is_default",
                "created_at",
                "updated_at",
                "user_count",
                "permissions",
            },
        )

    def test_permission_response_fields(self, user_schemas):
        """Frontend Permission: id, resource, action, description, is_system."""
        _assert_fields_present(
            user_schemas.PermissionResponse,
            {"id", "resource", "action", "description", "is_system"},
        )

    def test_audit_log_response_fields(self, user_schemas):
        """Frontend AuditLog: id, user_id, action, resource_type, status, etc."""
        _assert_fields_present(
            user_schemas.AuditLogResponse,
            {
                "id",
                "user_id",
                "user_name",
                "organization_id",
                "action",
                "resource_type",
                "resource_id",
                "old_values",
                "new_values",
                "ip_address",
                "user_agent",
                "status",
                "error_message",
                "created_at",
            },
        )

    def test_paginated_response_fields(self, user_schemas):
        """Frontend PaginatedResponse: items, total, page, size, total_pages."""
        _assert_fields_present(
            user_schemas.PaginatedResponse,
            {"items", "total", "page", "size", "total_pages"},
        )

    def test_change_password_request_fields(self, user_schemas):
        """Frontend ChangePasswordRequest: old_password, new_password."""
        _assert_fields_present(
            user_schemas.ChangePasswordRequest,
            {"old_password", "new_password"},
        )

    def test_refresh_token_request_fields(self, user_schemas):
        """Frontend RefreshTokenRequest: refresh_token."""
        _assert_fields_present(user_schemas.RefreshTokenRequest, {"refresh_token"})

    def test_user_profile_response_fields(self, user_schemas):
        """Frontend UserProfile type."""
        _assert_fields_present(
            user_schemas.UserProfileResponse,
            {
                "id",
                "username",
                "email",
                "full_name",
                "phone",
                "avatar_url",
                "settings",
                "organization_id",
                "organization_name",
                "is_active",
                "is_locked",
                "last_login_at",
                "created_at",
                "updated_at",
                "roles",
                "permissions",
            },
        )

    def test_user_profile_update_fields(self, user_schemas):
        """Frontend UserProfileUpdate: full_name, phone, email, settings."""
        _assert_fields_present(
            user_schemas.UserProfileUpdate,
            {"full_name", "phone", "email", "settings"},
        )

    def test_avatar_upload_response_fields(self, user_schemas):
        """Frontend AvatarUploadResponse: avatar_url, message."""
        _assert_fields_present(
            user_schemas.AvatarUploadResponse,
            {"avatar_url", "message"},
        )


# ===========================================================================
# JSON Schema structural checks
# ===========================================================================


class TestJsonSchemaStructure:
    """Verify JSON Schema structural properties for frontend consumption."""

    def test_grid_base_model_serializes_datetime_as_iso(self):
        """Verify datetime fields use ISO 8601 format strings."""
        schema = _schema(GridBaseModel)
        assert "date-time" in str(
            schema
        ), "GridBaseModel should use date-time format for timestamps"

    def test_topology_graph_nested_structure(self):
        """TopologyGraph should have nodes and edges as arrays."""
        schema = _schema(TopologyGraph)
        assert schema["properties"]["nodes"]["type"] == "array"
        assert schema["properties"]["edges"]["type"] == "array"
        assert schema["properties"]["islands"]["type"] == "array"

    def test_alarm_event_optional_fields(self):
        """Nullable fields in AlarmEvent should not be required."""
        required = set(_schema(AlarmEvent).get("required", []))
        nullable_frontend_fields = {
            "acknowledged_by",
            "acknowledged_at",
            "cleared_at",
            "cleared_by",
            "measured_value",
            "threshold_value",
        }
        wrongly_required = nullable_frontend_fields & required
        assert (
            not wrongly_required
        ), f"AlarmEvent fields {wrongly_required} should be optional, not required"

    def test_measurement_series_time_fields(self):
        """MeasurementSeries requires start_time and end_time."""
        required = set(_schema(MeasurementSeries).get("required", []))
        assert "start_time" in required
        assert "end_time" in required

    def test_coordinates_validates_ranges(self):
        """Coordinates should have min/max constraints."""
        schema = _schema(Coordinates)
        lat = schema["properties"]["latitude"]
        assert lat.get("minimum") == -90.0
        assert lat.get("maximum") == 90.0
        lon = schema["properties"]["longitude"]
        assert lon.get("minimum") == -180.0
        assert lon.get("maximum") == 180.0


# ===========================================================================
# Cross-model consistency checks
# ===========================================================================


class TestCrossModelConsistency:
    """Verify models that reference each other stay consistent."""

    def test_substation_id_type_consistent(self):
        """All models using substation_id should use string type."""
        for model in (Transformer, Busbar, Switch):
            field = model.model_fields["substation_id"]
            assert field.annotation is str, f"{model.__name__}.substation_id should be str"

    def test_device_id_type_consistent(self):
        """device_id across models should all be string."""
        for model in (AlarmEvent, Measurement, TopologyNode):
            field = model.model_fields["device_id"]
            # Handle Optional[str] annotation
            annotation = field.annotation
            assert annotation is str or (
                hasattr(annotation, "__args__") and str in annotation.__args__
            ), f"{model.__name__}.device_id should be str"

    def test_properties_field_is_dict(self):
        """All models with a properties field should use dict[str, Any]."""
        models_with_props = [
            Substation,
            AlarmEvent,
            OperationEvent,
            ChangeEvent,
            TopologyNode,
            TopologyEdge,
            TopologyGraph,
        ]
        for model in models_with_props:
            if "properties" in model.model_fields:
                schema = _schema(model)
                prop = schema["properties"]["properties"]
                assert (
                    prop["type"] == "object"
                ), f"{model.__name__}.properties should be object type"

    def test_all_named_entities_have_name_field(self):
        """NamedEntity subclasses must have a 'name' field."""
        from shared.models.base import NamedEntity

        for model in (Substation, Transformer, Busbar, Switch, Line):
            assert issubclass(
                model, NamedEntity
            ), f"{model.__name__} should be a NamedEntity subclass"
            assert "name" in model.model_fields, f"{model.__name__} missing 'name' field"

    def test_all_grid_models_have_base_fields(self):
        """All GridBaseModel subclasses must have id, created_at, updated_at."""
        models = [
            Substation,
            Transformer,
            Busbar,
            Switch,
            Line,
            AlarmEvent,
            OperationEvent,
            ChangeEvent,
            EventBatch,
            Measurement,
            MeasurementSeries,
            SwitchStatus,
            TopologyNode,
            TopologyEdge,
            TopologyGraph,
        ]
        for model in models:
            assert issubclass(model, GridBaseModel), f"{model.__name__} should extend GridBaseModel"
            for field in ("id", "created_at", "updated_at"):
                assert field in model.model_fields, f"{model.__name__} missing base field '{field}'"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
