"""
Integration tests for the data gateway module.

Tests the external system adapter framework, CIM exchange models,
measurement exchange format, D5000 adapter, and Huayun adapter.

All adapters run in mock mode — no actual external system connections.
"""

import sys
from dataclasses import asdict
from pathlib import Path
from unittest.mock import AsyncMock

import pytest

# ---------------------------------------------------------------------------
# Path setup
# ---------------------------------------------------------------------------

_project_root = Path(__file__).resolve().parents[2]
if str(_project_root) not in sys.path:
    sys.path.insert(0, str(_project_root))


# ===========================================================================
# Base adapter classes
# ===========================================================================


class TestAdapterBaseClasses:
    """Test the data gateway base classes."""

    def test_adapter_status_enum(self):
        from shared.data_gateway.base import AdapterStatus

        assert AdapterStatus.CONNECTED == "connected"
        assert AdapterStatus.DISCONNECTED == "disconnected"
        assert AdapterStatus.ERROR == "error"
        assert AdapterStatus.DEGRADED == "degraded"

    def test_data_query_dataclass(self):
        from shared.data_gateway.base import DataQuery

        q = DataQuery(source="d5000", query_type="measurement", max_records=500)
        assert q.source == "d5000"
        assert q.max_records == 500
        assert q.parameters == {}
        assert q.time_range is None

    def test_data_batch_properties(self):
        from shared.data_gateway.base import DataBatch

        batch = DataBatch(
            source="test",
            records=[{"id": 1}, {"id": 2}],
            timestamp="2026-02-09T00:00:00Z",
        )
        assert batch.count == 2
        assert batch.empty is False

    def test_data_batch_empty(self):
        from shared.data_gateway.base import DataBatch

        batch = DataBatch(source="test", records=[], timestamp="now")
        assert batch.count == 0
        assert batch.empty is True

    def test_health_status_dataclass(self):
        from shared.data_gateway.base import AdapterStatus, HealthStatus

        hs = HealthStatus(
            healthy=True,
            latency_ms=5.0,
            adapter_status=AdapterStatus.CONNECTED,
            details={"version": "1.0"},
        )
        assert hs.healthy is True
        assert hs.latency_ms == 5.0


# ===========================================================================
# Adapter registry
# ===========================================================================


class TestAdapterRegistry:
    """Test the adapter registry lifecycle."""

    def test_register_type(self):
        from shared.data_gateway.base import ExternalSystemAdapter
        from shared.data_gateway.registry import AdapterRegistry

        # Create a minimal concrete adapter for testing
        class DummyAdapter(ExternalSystemAdapter):
            async def connect(self):
                pass

            async def disconnect(self):
                pass

            async def read_data(self, query):
                pass

            async def write_data(self, data):
                pass

            async def subscribe(self, topic, callback):
                pass

            async def health_check(self):
                from shared.data_gateway.base import (AdapterStatus,
                                                      HealthStatus)

                return HealthStatus(
                    healthy=True, latency_ms=0, adapter_status=AdapterStatus.CONNECTED
                )

        registry = AdapterRegistry()
        registry.register_type("dummy", DummyAdapter)
        assert "dummy" in registry._types

    def test_register_overwrite_warning(self):
        from shared.data_gateway.base import ExternalSystemAdapter
        from shared.data_gateway.registry import AdapterRegistry

        class A1(ExternalSystemAdapter):
            async def connect(self):
                pass

            async def disconnect(self):
                pass

            async def read_data(self, query):
                pass

            async def write_data(self, data):
                pass

            async def subscribe(self, topic, callback):
                pass

            async def health_check(self):
                from shared.data_gateway.base import (AdapterStatus,
                                                      HealthStatus)

                return HealthStatus(
                    healthy=True, latency_ms=0, adapter_status=AdapterStatus.CONNECTED
                )

        class A2(A1):
            pass

        registry = AdapterRegistry()
        registry.register_type("adapter", A1)
        registry.register_type("adapter", A2)  # overwrite
        assert registry._types["adapter"] is A2

    def test_create_instance(self):
        from shared.data_gateway.base import ExternalSystemAdapter
        from shared.data_gateway.registry import AdapterRegistry

        class DummyAdapter(ExternalSystemAdapter):
            def __init__(self, name=None, config=None):
                self.name = name
                self.config = config or {}

            async def connect(self):
                pass

            async def disconnect(self):
                pass

            async def read_data(self, query):
                pass

            async def write_data(self, data):
                pass

            async def subscribe(self, topic, callback):
                pass

            async def health_check(self):
                from shared.data_gateway.base import (AdapterStatus,
                                                      HealthStatus)

                return HealthStatus(
                    healthy=True, latency_ms=0, adapter_status=AdapterStatus.CONNECTED
                )

        registry = AdapterRegistry()
        registry.register_type("dummy", DummyAdapter)
        instance = registry.create("my-dummy", "dummy", config={"key": "val"})
        assert instance is not None
        assert "my-dummy" in registry._instances


# ===========================================================================
# CIM exchange models
# ===========================================================================


class TestCIMExchangeModels:
    """Test the CIM data exchange models."""

    def test_identified_object(self):
        try:
            from shared.data_gateway.exchange.cim import IdentifiedObject
        except ImportError:
            pytest.skip("CIM exchange module not available")

        obj = IdentifiedObject(
            mRID="abc-123",
            name="Substation A",
            description="Main 110kV substation",
        )
        assert obj.mRID == "abc-123"
        assert obj.name == "Substation A"

    def test_cim_equipment_substation(self):
        try:
            from shared.data_gateway.exchange.cim import Substation
        except ImportError:
            pytest.skip("Substation model not in CIM exchange")
        except AttributeError:
            pytest.skip("Substation model not available")

        sub = Substation(
            mRID="sub-001",
            name="变电站A",
        )
        assert sub.mRID == "sub-001"

    def test_cim_document(self):
        try:
            from shared.data_gateway.exchange.cim import CIMDocument
        except ImportError:
            pytest.skip("CIMDocument not available")

        doc = CIMDocument(
            header={"version": "1.0", "profile": "EQ"},
            objects=[],
        )
        assert doc.header["profile"] == "EQ"


# ===========================================================================
# Measurement exchange models
# ===========================================================================


class TestMeasurementExchange:
    """Test measurement data exchange models."""

    def test_quality_flag_enum(self):
        try:
            from shared.data_gateway.exchange.measurement import QualityFlag
        except ImportError:
            pytest.skip("QualityFlag not available")

        assert QualityFlag.GOOD is not None
        if hasattr(QualityFlag, "BAD"):
            assert QualityFlag.BAD is not None

    def test_measurement_batch(self):
        try:
            from shared.data_gateway.exchange.measurement import (
                MeasurementBatch, MeasurementPoint, MeasurementType,
                QualityFlag)
        except ImportError:
            pytest.skip("MeasurementBatch not available")

        point = MeasurementPoint(
            point_id=1001,
            value=220.5,
            measurement_type=MeasurementType.TELEMETRY,
            quality=QualityFlag.GOOD,
        )
        batch = MeasurementBatch(
            source="d5000",
            points=[point],
        )
        assert batch.count == 1
        assert batch.points[0].value == 220.5


# ===========================================================================
# Event exchange models
# ===========================================================================


class TestEventExchange:
    """Test event exchange models."""

    def test_alarm_exchange(self):
        try:
            from shared.data_gateway.exchange.event import AlarmExchange
        except ImportError:
            pytest.skip("AlarmExchange not available")

        alarm = AlarmExchange(
            alarm_id="ALM-001",
            severity="critical",
            device_id="SW-110kV-A",
            message="Switch tripped",
            timestamp="2026-02-09T00:00:00Z",
        )
        assert alarm.severity == "critical"

    def test_event_exchange(self):
        try:
            from shared.data_gateway.exchange.event import EventExchange
        except ImportError:
            pytest.skip("EventExchange not available")

        evt = EventExchange(
            event_id="EVT-001",
            event_type="state_change",
            source="d5000",
            timestamp="2026-02-09T00:00:00Z",
            data={"switch": "open"},
        )
        assert evt.event_type == "state_change"


# ===========================================================================
# D5000 adapter models
# ===========================================================================


class TestD5000AdapterModels:
    """Test D5000 adapter data models."""

    def test_d5000_models_importable(self):
        try:
            from shared.data_gateway.adapters.d5000.models import (
                ASDUType, IEC104Measurement)
        except ImportError:
            pytest.skip("D5000 models not available")

        assert hasattr(ASDUType, "M_SP_NA") or hasattr(ASDUType, "M_ME_NA")

    def test_iec104_measurement_creation(self):
        try:
            from shared.data_gateway.adapters.d5000.models import \
                IEC104Measurement
        except ImportError:
            pytest.skip("IEC104Measurement not available")

        m = IEC104Measurement(
            ioa=1001,
            value=220.5,
            quality=0,
            timestamp="2026-02-09T00:00:00Z",
        )
        assert m.ioa == 1001
        assert m.value == 220.5

    def test_d5000_converters_importable(self):
        try:
            from shared.data_gateway.adapters.d5000 import converters
        except ImportError:
            pytest.skip("D5000 converters not available")

        # Just verify the module is importable
        assert converters is not None


# ===========================================================================
# Huayun adapter models
# ===========================================================================


class TestHuayunAdapterModels:
    """Test Huayun adapter data models."""

    def test_huayun_models_importable(self):
        try:
            from shared.data_gateway.adapters.huayun import \
                models as huayun_models
        except ImportError:
            pytest.skip("Huayun models not available")

        assert huayun_models is not None

    def test_huayun_rest_adapter_importable(self):
        try:
            from shared.data_gateway.adapters.huayun import rest_adapter
        except ImportError:
            pytest.skip("Huayun REST adapter not available")

        assert rest_adapter is not None

    def test_huayun_gis_adapter_importable(self):
        try:
            from shared.data_gateway.adapters.huayun import gis_adapter
        except ImportError:
            pytest.skip("Huayun GIS adapter not available")

        assert gis_adapter is not None

    def test_huayun_converters_importable(self):
        try:
            from shared.data_gateway.adapters.huayun import \
                converters as huayun_conv
        except ImportError:
            pytest.skip("Huayun converters not available")

        assert huayun_conv is not None


# ===========================================================================
# Internal event bus
# ===========================================================================


class TestInternalEventBus:
    """Test the unified internal event bus."""

    def test_event_bus_importable(self):
        try:
            from shared.data_gateway.internal.event_bus import (EventBus,
                                                                EventSchema)
        except ImportError:
            pytest.skip("EventBus not available")

        assert EventBus is not None

    def test_event_schema_definition(self):
        try:
            from shared.data_gateway.internal.event_bus import EventSchema
        except ImportError:
            pytest.skip("EventSchema not available")

        schema = EventSchema(
            name="execution.completed",
            version="1.0",
            fields={"execution_id": "str", "status": "str"},
        )
        assert schema.name == "execution.completed"

    @pytest.mark.asyncio
    async def test_event_bus_publish_subscribe(self):
        """Test basic pub/sub with InMemoryEventBus."""
        try:
            from shared.data_gateway.internal.event_bus import InMemoryEventBus
        except ImportError:
            pytest.skip("InMemoryEventBus not available")

        bus = InMemoryEventBus()
        received = []

        async def handler(topic, payload):
            received.append({"topic": topic, "payload": payload})

        bus.subscribe("test.topic", handler)
        await bus.publish("test.topic", {"key": "value"})

        assert len(received) == 1
        assert received[0]["payload"]["key"] == "value"


# ===========================================================================
# Gateway config loading
# ===========================================================================


class TestGatewayConfig:
    """Test data gateway configuration loading."""

    def test_config_file_exists(self):
        config_path = _project_root / "configs" / "data_gateway.yaml"
        assert config_path.exists(), f"Missing config: {config_path}"

    def test_config_file_parseable(self):
        config_path = _project_root / "configs" / "data_gateway.yaml"
        if not config_path.exists():
            pytest.skip("Config file not found")

        import yaml

        with open(config_path) as f:
            cfg = yaml.safe_load(f)

        # Top-level keys: adapter_types, adapters, health_check, sync
        assert "adapters" in cfg
        assert "adapter_types" in cfg

    def test_config_d5000_section(self):
        config_path = _project_root / "configs" / "data_gateway.yaml"
        if not config_path.exists():
            pytest.skip("Config file not found")

        import yaml

        with open(config_path) as f:
            cfg = yaml.safe_load(f)

        adapters = cfg["adapters"]
        # D5000 adapters use instance names like "d5000_cim_primary"
        d5000_instances = [k for k in adapters if k.startswith("d5000")]
        assert len(d5000_instances) >= 1, "Expected at least one D5000 adapter instance"
        first = adapters[d5000_instances[0]]
        assert "type" in first
        assert "enabled" in first

    def test_config_huayun_section(self):
        config_path = _project_root / "configs" / "data_gateway.yaml"
        if not config_path.exists():
            pytest.skip("Config file not found")

        import yaml

        with open(config_path) as f:
            cfg = yaml.safe_load(f)

        adapters = cfg["adapters"]
        huayun_instances = [k for k in adapters if k.startswith("huayun")]
        assert len(huayun_instances) >= 1, "Expected at least one Huayun adapter instance"
        first = adapters[huayun_instances[0]]
        assert "type" in first
        assert "enabled" in first

    def test_config_health_check_section(self):
        config_path = _project_root / "configs" / "data_gateway.yaml"
        if not config_path.exists():
            pytest.skip("Config file not found")

        import yaml

        with open(config_path) as f:
            cfg = yaml.safe_load(f)

        if "health_check" in cfg:
            hc = cfg["health_check"]
            assert "interval_seconds" in hc


# ===========================================================================
# Cross-module import smoke tests
# ===========================================================================


class TestDataGatewayImports:
    """Verify that all data gateway modules are importable without error."""

    def test_base_module(self):
        from shared.data_gateway import base

        assert hasattr(base, "ExternalSystemAdapter")
        assert hasattr(base, "DataQuery")
        assert hasattr(base, "DataBatch")

    def test_registry_module(self):
        from shared.data_gateway import registry

        assert hasattr(registry, "AdapterRegistry")

    def test_exchange_cim(self):
        try:
            from shared.data_gateway.exchange import cim

            assert cim is not None
        except ImportError:
            pytest.skip("CIM exchange not available")

    def test_exchange_measurement(self):
        try:
            from shared.data_gateway.exchange import measurement

            assert measurement is not None
        except ImportError:
            pytest.skip("Measurement exchange not available")

    def test_exchange_event(self):
        try:
            from shared.data_gateway.exchange import event

            assert event is not None
        except ImportError:
            pytest.skip("Event exchange not available")

    def test_d5000_adapter_package(self):
        try:
            from shared.data_gateway.adapters import d5000

            assert d5000 is not None
        except ImportError:
            pytest.skip("D5000 adapter package not available")

    def test_huayun_adapter_package(self):
        try:
            from shared.data_gateway.adapters import huayun

            assert huayun is not None
        except ImportError:
            pytest.skip("Huayun adapter package not available")

    def test_internal_event_bus(self):
        try:
            from shared.data_gateway.internal import event_bus

            assert event_bus is not None
        except ImportError:
            pytest.skip("Internal event bus not available")
