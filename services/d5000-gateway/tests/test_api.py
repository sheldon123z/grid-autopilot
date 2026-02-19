import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from domain.measurement_service import MeasurementService
from mock.power_flow_engine import PowerFlowEngine


def test_measurement_service_get_latest():
    engine = PowerFlowEngine(network_size="case14")
    result = engine.run_once()
    measurements = engine.extract_measurements(result)
    service = MeasurementService()
    service.update(measurements)
    latest = service.get_latest()
    assert len(latest) > 0
    assert all(hasattr(m, "device_id") for m in latest)


def test_measurement_service_filter_by_type():
    from domain.models import MeasurementType

    engine = PowerFlowEngine(network_size="case14")
    result = engine.run_once()
    measurements = engine.extract_measurements(result)
    service = MeasurementService()
    service.update(measurements)
    voltages = service.get_latest(measurement_type=MeasurementType.VOLTAGE)
    assert all(m.measurement_type == MeasurementType.VOLTAGE for m in voltages)
    assert len(voltages) == 14
