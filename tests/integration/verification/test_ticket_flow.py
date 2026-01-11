from fastapi import FastAPI
from fastapi.testclient import TestClient

from services.isdp.verification.api.router import router


app = FastAPI()
app.include_router(router)

client = TestClient(app)


def test_sequence_validation_flow():
    payload = {
        "sequence": {
            "ticket_id": "T-001",
            "operation_type": "switching",
            "steps": [
                {
                    "step_number": 1,
                    "action": "open_breaker",
                    "target": "BRK-1",
                    "preconditions": [],
                    "postconditions": ["breaker open"],
                    "safety_notes": [],
                },
                {
                    "step_number": 2,
                    "action": "open_disconnector",
                    "target": "DIS-1",
                    "preconditions": ["breaker open"],
                    "postconditions": [],
                    "safety_notes": [],
                },
            ],
            "equipment_involved": ["BRK-1", "DIS-1"],
            "isolation_points": ["DIS-1"],
            "grounding_points": [],
            "safety_zone": "Zone-A",
        },
        "context": {"voltage_level": "220kV"},
    }
    res = client.post("/api/v1/verification/validate", json=payload)
    assert res.status_code == 200
    data = res.json()
    assert data["verification_type"] == "sequence_validation"
    assert "violations" in data


def test_ticket_validation_and_auto_complete_flow():
    ticket_payload = {
        "ticket": {
            "device_id": "DEV-100",
            "scheduled_start": "2024-06-01T10:00:00",
            "scheduled_end": "2024-06-01T12:00:00",
            "responsible_person": "operator_a",
            "safety_measures": "isolation, lockout",
        },
        "ticket_type": "maintenance",
        "context": {"substation": "Alpha"},
    }
    res = client.post("/api/v1/verification/validate-ticket", json=ticket_payload)
    assert res.status_code == 200
    data = res.json()
    assert "missing_fields" in data
    assert isinstance(data["missing_fields"], list)

    res = client.post("/api/v1/verification/auto-complete", json=ticket_payload)
    assert res.status_code == 200
    auto_data = res.json()
    assert "completed_ticket" in auto_data
    assert "fields_added" in auto_data
