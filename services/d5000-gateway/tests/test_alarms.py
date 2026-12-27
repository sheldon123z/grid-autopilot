import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from domain.alarm_service import AlarmService
from domain.models import Alarm, AlarmSeverity, AlarmType


def test_alarm_service_buffers_alarms():
    service = AlarmService(max_buffer=10)
    alarm = Alarm(
        alarm_type=AlarmType.LINE_TRIP,
        severity=AlarmSeverity.CRITICAL,
        device_id="LINE_005",
        message="线路5跳闸",
    )
    service.push(alarm)
    recent = service.get_recent(n=5)
    assert len(recent) == 1
    assert recent[0].device_id == "LINE_005"


def test_alarm_service_respects_max_buffer():
    service = AlarmService(max_buffer=3)
    for i in range(5):
        service.push(
            Alarm(
                alarm_type=AlarmType.LINE_TRIP,
                severity=AlarmSeverity.WARNING,
                device_id=f"LINE_{i:03d}",
            )
        )
    assert len(service.get_recent(n=10)) == 3
