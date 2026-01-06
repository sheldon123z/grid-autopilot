# FCDS Situation Awareness Service

Real-time grid situation assessment using Spatio-Temporal Graph Neural Networks (ST-GNN).

## Overview

This service provides comprehensive grid situation analysis by combining:
- **Topology analysis**: Grid structure and connectivity assessment
- **Measurement analysis**: Real-time electrical parameter monitoring
- **Alarm analysis**: Active alarm correlation and severity assessment
- **Temporal analysis**: Historical trend analysis and future risk prediction

## Architecture

```
┌─────────────────┐
│  Grid Data      │
│  (Topology,     │
│   Measurements, │
│   Alarms)       │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Situation       │
│ Encoder         │
│ - Node features │
│ - Edge features │
│ - Temporal data │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ ST-GNN Model    │
│ - Spatial GNN   │
│ - Temporal Attn │
│ - Risk Scoring  │
└────────┬────────┘
         │
         ├──────────────────┐
         ▼                  ▼
┌─────────────────┐  ┌──────────────┐
│ Situation       │  │ Risk         │
│ Evaluator       │  │ Predictor    │
│ - Multi-factor  │  │ - Future     │
│   scoring       │  │   forecast   │
│ - Level assign  │  │ - Confidence │
│ - Recommend     │  │   metrics    │
└─────────────────┘  └──────────────┘
```

## Features

### Situation Evaluation
- **Multi-factor scoring**: Combines topology, measurements, alarms, and trends
- **Risk levels**: NORMAL, ATTENTION, WARNING, CRITICAL, EMERGENCY
- **Node-level analysis**: Individual device risk assessment
- **Actionable recommendations**: Context-aware operational guidance

### Risk Prediction
- **Multiple time horizons**: Immediate (5min), Short-term (15min), Long-term (60min)
- **Trend analysis**: INCREASING, STABLE, DECREASING, VOLATILE
- **Confidence metrics**: Prediction uncertainty quantification
- **Warning system**: Alerts for data quality and high-risk conditions

## API Endpoints

### Health Check
```bash
GET /health
```

Returns service status and configuration.

### Evaluate Situation
```bash
POST /v1/evaluate
```

Request body:
```json
{
  "situation": {
    "timestamp": "2024-01-01T12:00:00Z",
    "topology_state": {
      "node_states": {"bus1": 1, "bus2": 1},
      "edge_states": {"line1": 1},
      "device_types": {"bus1": "bus", "bus2": "bus"}
    },
    "measurement_state": {
      "voltages": {"bus1": 1.02, "bus2": 0.98},
      "currents": {"line1": 450.0},
      "active_powers": {"bus1": 50.0},
      "reactive_powers": {"bus1": 10.0},
      "frequencies": {"bus1": 50.0}
    },
    "alarm_state": {
      "active_alarms": [],
      "alarm_counts": {},
      "alarm_severities": {}
    }
  },
  "include_predictions": false
}
```

Response:
```json
{
  "score": {
    "timestamp": "2024-01-01T12:00:00Z",
    "overall_score": 0.15,
    "situation_level": "normal",
    "confidence": 0.85,
    "factor_scores": [...],
    "node_risks": {...},
    "high_risk_nodes": [],
    "recommendations": [...]
  }
}
```

### Predict Risk
```bash
POST /v1/predict
```

Request body:
```json
{
  "situation": {...},
  "time_horizon": "short_term",
  "all_horizons": false
}
```

Response:
```json
{
  "predictions": {
    "short_term": {
      "timestamp": "2024-01-01T12:00:00Z",
      "prediction_time": "2024-01-01T12:15:00Z",
      "time_horizon": "short_term",
      "current_risk": 0.15,
      "predicted_risk": 0.18,
      "risk_trend": "stable",
      "predicted_level": "normal",
      "prediction_confidence": 0.75,
      "uncertainty": 0.05,
      "node_predictions": [...],
      "risk_factors": {...},
      "warnings": [...]
    }
  }
}
```

### Get Status
```bash
GET /v1/status
```

Returns simplified current status (mock in current implementation).

## Configuration

Configuration is managed through `config.py`:

```python
from .config import config

# ST-GNN configuration
config.stgnn.hidden_dim = 128
config.stgnn.num_layers = 3
config.stgnn.temporal_window = 12

# Situation configuration
config.situation.risk_thresholds = {
    "normal": 0.3,
    "attention": 0.5,
    "warning": 0.7,
    "critical": 0.85,
    "emergency": 0.95
}

# Service configuration
config.host = "0.0.0.0"
config.port = 8080
```

## Running the Service

### Development Mode
```bash
# Install dependencies
pip install -r requirements.txt

# Run with auto-reload
uvicorn main:app --reload --host 0.0.0.0 --port 8080
```

### Production Mode
```bash
# Run with multiple workers
uvicorn main:app --host 0.0.0.0 --port 8080 --workers 4
```

### Docker
```bash
# Build image
docker build -t fcds-situation:latest .

# Run container
docker run -p 8080:8080 fcds-situation:latest
```

## Testing

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=. --cov-report=html

# Run specific test file
pytest tests/test_stgnn.py -v
```

## Model Details

### ST-GNN Architecture (Mock Implementation)

The current implementation uses a **mock ST-GNN** that simulates the behavior of a real Spatio-Temporal Graph Neural Network without requiring PyTorch. This enables testing and development without heavy ML dependencies.

**Production Implementation** would use:
- PyTorch Geometric for graph neural network layers
- Multi-head attention mechanisms for spatial and temporal modeling
- Real learned parameters trained on historical grid data

### Mock ST-GNN Features

1. **Spatial Processing**
   - Graph convolution with attention mechanism
   - Multi-layer message passing
   - Neighbor aggregation

2. **Temporal Processing**
   - Temporal attention over historical snapshots
   - Sequential pattern recognition
   - Trend extraction

3. **Risk Prediction**
   - Node-level risk scoring
   - Future state prediction
   - Uncertainty estimation

## Situation Encoding

The `SituationEncoder` converts raw grid data into graph-based features:

- **Node Features** (64-dim vector):
  - Device type encoding (4-dim one-hot)
  - Node state (1-dim binary)
  - Voltage measurement (1-dim normalized)
  - Current measurement (1-dim normalized)
  - Power measurements (2-dim normalized)
  - Frequency measurement (1-dim normalized)
  - Alarm information (3-dim)
  - Padding to 64 dimensions

- **Edge Connectivity**:
  - Extracted from topology edge states
  - Bidirectional edges for undirected graph
  - Only closed (active) edges included

- **Temporal Features**:
  - Historical measurement snapshots
  - Same feature encoding as current state
  - Organized as (nodes, time_window, features)

## Multi-Factor Scoring

The `SituationEvaluator` combines four key factors:

1. **Topology Factor** (25% weight)
   - Offline node ratio
   - Open edge ratio
   - Critical device risk

2. **Measurement Factor** (25% weight)
   - Voltage violations (< 0.95 or > 1.05 p.u.)
   - Current overloads (> 800A)
   - Frequency deviations (> 0.2 Hz)

3. **Alarm Factor** (30% weight)
   - Active alarm count
   - Average severity
   - Multi-alarm nodes

4. **Trend Factor** (20% weight)
   - Temporal pattern analysis
   - Deterioration rate
   - Attention shift

## Risk Prediction

The `RiskPredictor` forecasts future grid state:

- **Time Horizons**:
  - Immediate: 5 minutes ahead
  - Short-term: 15 minutes ahead
  - Long-term: 60 minutes ahead

- **Confidence Factors**:
  - Historical data availability
  - Data completeness
  - Prediction stability
  - Time horizon penalty

- **Risk Factors**:
  - Active alarms
  - Topology degradation
  - Measurement violations
  - Escalation rate
  - Spatial spread

## Integration

### With GMCP Services
```python
# Fetch grid data from GMCP
topology = gmcp_topology_client.get_topology()
measurements = gmcp_time_series_client.get_latest()
alarms = gmcp_consistency_client.get_alarms()

# Build situation
situation = GridSituation(
    topology_state=topology,
    measurement_state=measurements,
    alarm_state=alarms
)

# Evaluate
response = await evaluate_situation(EvaluateRequest(situation=situation))
```

### With FCDS Services
```python
# Forward to diagnosis service if critical
if response.score.situation_level in [SituationLevel.CRITICAL, SituationLevel.EMERGENCY]:
    await fcds_diagnosis_client.initiate_diagnosis(
        situation_score=response.score
    )
```

## Performance Metrics

Target performance characteristics:

- **Latency**: < 100ms for evaluation (p95)
- **Throughput**: > 100 evaluations/second
- **Accuracy**: > 95% situation level classification
- **Prediction Horizon**: Up to 60 minutes
- **Prediction Accuracy**: > 80% for 15-minute horizon

## Future Enhancements

1. **Real PyTorch ST-GNN**: Replace mock with trained model
2. **Online Learning**: Continuous model adaptation
3. **Multi-Grid Support**: Handle multiple grid regions
4. **Advanced Visualization**: Real-time situation dashboards
5. **Integration with SCADA**: Direct data streaming
6. **Anomaly Detection**: Unsupervised pattern recognition
7. **Causality Analysis**: Root cause identification
8. **What-If Analysis**: Scenario simulation

## License

Copyright (c) 2024 Grid AutoPilot Project
