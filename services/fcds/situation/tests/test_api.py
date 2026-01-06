"""Tests for FastAPI endpoints"""

import pytest
from httpx import AsyncClient
from datetime import datetime

from ..main import app
from ..situation_encoder import (
    GridSituation,
    TopologyState,
    MeasurementState,
    AlarmState,
    DeviceType
)
from ..risk_predictor import TimeHorizon


@pytest.fixture
def sample_situation():
    """Create sample grid situation for testing"""
    return GridSituation(
        timestamp=datetime.now(),
        topology_state=TopologyState(
            node_states={
                "bus1": 1,
                "bus2": 1,
                "bus3": 1,
                "transformer1": 1,
                "breaker1": 1
            },
            edge_states={
                "line1": 1,
                "line2": 1,
                "line3": 1
            },
            device_types={
                "bus1": DeviceType.BUS,
                "bus2": DeviceType.BUS,
                "bus3": DeviceType.BUS,
                "transformer1": DeviceType.TRANSFORMER,
                "breaker1": DeviceType.BREAKER
            }
        ),
        measurement_state=MeasurementState(
            voltages={
                "bus1": 1.02,
                "bus2": 0.98,
                "bus3": 1.00
            },
            currents={
                "line1": 450.0,
                "line2": 320.0,
                "line3": 280.0
            },
            active_powers={
                "bus1": 50.0,
                "bus2": 30.0,
                "bus3": 20.0
            },
            reactive_powers={
                "bus1": 10.0,
                "bus2": 5.0,
                "bus3": 3.0
            },
            frequencies={
                "bus1": 50.0,
                "bus2": 50.0,
                "bus3": 50.0
            }
        ),
        alarm_state=AlarmState(
            active_alarms=[],
            alarm_counts={},
            alarm_severities={}
        )
    )


@pytest.fixture
def critical_situation():
    """Create critical situation for testing"""
    return GridSituation(
        timestamp=datetime.now(),
        topology_state=TopologyState(
            node_states={
                "bus1": 1,
                "bus2": 0,  # Offline
                "bus3": 1,
                "transformer1": 1,
                "breaker1": 0  # Offline
            },
            edge_states={
                "line1": 1,
                "line2": 0,  # Open
                "line3": 1
            },
            device_types={
                "bus1": DeviceType.BUS,
                "bus2": DeviceType.BUS,
                "bus3": DeviceType.BUS,
                "transformer1": DeviceType.TRANSFORMER,
                "breaker1": DeviceType.BREAKER
            }
        ),
        measurement_state=MeasurementState(
            voltages={
                "bus1": 0.92,  # Violation
                "bus2": 0.0,
                "bus3": 1.08   # Violation
            },
            currents={
                "line1": 850.0,  # Overload
                "line2": 0.0,
                "line3": 920.0   # Overload
            },
            active_powers={
                "bus1": 80.0,
                "bus3": 50.0
            },
            reactive_powers={
                "bus1": 20.0,
                "bus3": 15.0
            },
            frequencies={
                "bus1": 50.3,  # Deviation
                "bus3": 49.7   # Deviation
            }
        ),
        alarm_state=AlarmState(
            active_alarms=["alarm1", "alarm2", "alarm3"],
            alarm_counts={
                "bus1": 2,
                "bus3": 1,
                "transformer1": 1
            },
            alarm_severities={
                "bus1": 0.8,
                "bus3": 0.6,
                "transformer1": 0.9
            }
        )
    )


@pytest.mark.asyncio
class TestHealthEndpoint:
    """Test health check endpoint"""

    async def test_health_check(self):
        """Test health check returns correct information"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            response = await client.get("/health")

        assert response.status_code == 200
        data = response.json()

        assert data["status"] == "healthy"
        assert "timestamp" in data
        assert "version" in data
        assert "model_info" in data

        # Check model info
        model_info = data["model_info"]
        assert "hidden_dim" in model_info
        assert "num_layers" in model_info
        assert "temporal_window" in model_info


@pytest.mark.asyncio
class TestEvaluateEndpoint:
    """Test situation evaluation endpoint"""

    async def test_evaluate_normal_situation(self, sample_situation):
        """Test evaluation of normal situation"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            response = await client.post(
                "/v1/evaluate",
                json={
                    "situation": sample_situation.model_dump(mode="json"),
                    "include_predictions": False
                }
            )

        assert response.status_code == 200
        data = response.json()

        # Check response structure
        assert "score" in data
        score = data["score"]

        assert "timestamp" in score
        assert "overall_score" in score
        assert "situation_level" in score
        assert "confidence" in score
        assert "factor_scores" in score
        assert "node_risks" in score
        assert "high_risk_nodes" in score
        assert "recommendations" in score

        # Check score is in valid range
        assert 0.0 <= score["overall_score"] <= 1.0
        assert 0.0 <= score["confidence"] <= 1.0

        # Normal situation should have low score
        assert score["overall_score"] < 0.5
        assert score["situation_level"] in ["normal", "attention"]

    async def test_evaluate_critical_situation(self, critical_situation):
        """Test evaluation of critical situation"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            response = await client.post(
                "/v1/evaluate",
                json={
                    "situation": critical_situation.model_dump(mode="json"),
                    "include_predictions": False
                }
            )

        assert response.status_code == 200
        data = response.json()

        score = data["score"]

        # Critical situation should have higher score
        assert score["overall_score"] > 0.3
        assert score["situation_level"] in ["attention", "warning", "critical", "emergency"]

        # Should have high-risk nodes
        assert len(score["high_risk_nodes"]) > 0

        # Should have recommendations
        assert len(score["recommendations"]) > 0

    async def test_evaluate_with_predictions(self, sample_situation):
        """Test evaluation with predictions included"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            response = await client.post(
                "/v1/evaluate",
                json={
                    "situation": sample_situation.model_dump(mode="json"),
                    "include_predictions": True
                }
            )

        assert response.status_code == 200
        data = response.json()

        # Check predictions are included
        assert "predictions" in data
        assert data["predictions"] is not None

        predictions = data["predictions"]

        # Should have all time horizons
        assert "immediate" in predictions
        assert "short_term" in predictions
        assert "long_term" in predictions

        # Check prediction structure
        for horizon, pred in predictions.items():
            assert "timestamp" in pred
            assert "prediction_time" in pred
            assert "time_horizon" in pred
            assert "current_risk" in pred
            assert "predicted_risk" in pred
            assert "risk_trend" in pred
            assert "prediction_confidence" in pred
            assert "node_predictions" in pred

    async def test_evaluate_invalid_request(self):
        """Test evaluation with invalid request"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            response = await client.post(
                "/v1/evaluate",
                json={"invalid": "data"}
            )

        # Should return validation error
        assert response.status_code == 422


@pytest.mark.asyncio
class TestStatusEndpoint:
    """Test status endpoint"""

    async def test_get_status(self):
        """Test getting grid status"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            response = await client.get("/v1/status")

        assert response.status_code == 200
        data = response.json()

        # Check response structure
        assert "timestamp" in data
        assert "situation_level" in data
        assert "overall_score" in data
        assert "confidence" in data
        assert "high_risk_nodes" in data
        assert "recommendations" in data

        # Check values are valid
        assert 0.0 <= data["overall_score"] <= 1.0
        assert 0.0 <= data["confidence"] <= 1.0
        assert isinstance(data["high_risk_nodes"], list)
        assert isinstance(data["recommendations"], list)


@pytest.mark.asyncio
class TestPredictEndpoint:
    """Test risk prediction endpoint"""

    async def test_predict_single_horizon(self, sample_situation):
        """Test prediction for single time horizon"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            response = await client.post(
                "/v1/predict",
                json={
                    "situation": sample_situation.model_dump(mode="json"),
                    "time_horizon": "short_term",
                    "all_horizons": False
                }
            )

        assert response.status_code == 200
        data = response.json()

        assert "predictions" in data
        predictions = data["predictions"]

        # Should only have requested horizon
        assert len(predictions) == 1
        assert "short_term" in predictions

        pred = predictions["short_term"]

        # Check prediction structure
        assert pred["time_horizon"] == "short_term"
        assert "current_risk" in pred
        assert "predicted_risk" in pred
        assert "risk_trend" in pred
        assert "prediction_confidence" in pred
        assert "uncertainty" in pred
        assert "node_predictions" in pred
        assert "risk_factors" in pred
        assert "warnings" in pred

        # Check values are valid
        assert 0.0 <= pred["current_risk"] <= 1.0
        assert 0.0 <= pred["predicted_risk"] <= 1.0
        assert 0.0 <= pred["prediction_confidence"] <= 1.0
        assert pred["uncertainty"] >= 0.0

    async def test_predict_all_horizons(self, sample_situation):
        """Test prediction for all time horizons"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            response = await client.post(
                "/v1/predict",
                json={
                    "situation": sample_situation.model_dump(mode="json"),
                    "time_horizon": "short_term",
                    "all_horizons": True
                }
            )

        assert response.status_code == 200
        data = response.json()

        predictions = data["predictions"]

        # Should have all three horizons
        assert len(predictions) == 3
        assert "immediate" in predictions
        assert "short_term" in predictions
        assert "long_term" in predictions

        # Check each prediction
        for horizon in ["immediate", "short_term", "long_term"]:
            pred = predictions[horizon]
            assert pred["time_horizon"] == horizon

    async def test_predict_different_horizons(self, sample_situation):
        """Test prediction with different time horizons"""
        horizons = ["immediate", "short_term", "long_term"]

        async with AsyncClient(app=app, base_url="http://test") as client:
            for horizon in horizons:
                response = await client.post(
                    "/v1/predict",
                    json={
                        "situation": sample_situation.model_dump(mode="json"),
                        "time_horizon": horizon,
                        "all_horizons": False
                    }
                )

                assert response.status_code == 200
                data = response.json()

                pred = data["predictions"][horizon]
                assert pred["time_horizon"] == horizon

    async def test_predict_invalid_horizon(self, sample_situation):
        """Test prediction with invalid time horizon"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            response = await client.post(
                "/v1/predict",
                json={
                    "situation": sample_situation.model_dump(mode="json"),
                    "time_horizon": "invalid_horizon",
                    "all_horizons": False
                }
            )

        # Should return validation error
        assert response.status_code == 422

    async def test_predict_critical_situation(self, critical_situation):
        """Test prediction for critical situation"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            response = await client.post(
                "/v1/predict",
                json={
                    "situation": critical_situation.model_dump(mode="json"),
                    "time_horizon": "short_term",
                    "all_horizons": True
                }
            )

        assert response.status_code == 200
        data = response.json()

        predictions = data["predictions"]

        # Critical situation should have high predicted risk
        for horizon, pred in predictions.items():
            assert pred["current_risk"] > 0.3  # Should be elevated
            # Should have warnings
            assert len(pred["warnings"]) > 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
