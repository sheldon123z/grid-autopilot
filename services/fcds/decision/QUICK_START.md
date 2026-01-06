# FCDS Decision Service - Quick Start Guide

## 1. Installation

```bash
cd services/fcds/decision
pip install -r requirements.txt
```

## 2. Run Tests

```bash
# From project root
python services/fcds/decision/test_decision.py
```

Expected output:
```
================================================================================
  All tests completed successfully!
================================================================================
```

## 3. Start Service

```bash
# From project root
python -m services.fcds.decision.main
```

Or:
```bash
cd services/fcds/decision
uvicorn main:app --host 0.0.0.0 --port 8080
```

Service will be available at: http://localhost:8080

## 4. API Documentation

Once running, access interactive API docs:
- Swagger UI: http://localhost:8080/docs
- ReDoc: http://localhost:8080/redoc

## 5. Example Usage

### Generate Decision

```bash
curl -X POST http://localhost:8080/v1/decide \
  -H "Content-Type: application/json" \
  -d '{
    "fault_id": "FAULT_001",
    "fault_scenario": {
      "location": "Line_5",
      "type": "three_phase_short_circuit",
      "severity": "high"
    },
    "max_steps": 10
  }'
```

### Python Client Example

```python
import httpx

client = httpx.Client(base_url="http://localhost:8080")

# Generate decision
response = client.post("/v1/decide", json={
    "fault_id": "FAULT_001",
    "fault_scenario": {
        "location": "Line_5",
        "type": "three_phase_short_circuit",
        "severity": "high"
    },
    "max_steps": 10
})

decision = response.json()["decision"]
explanation = response.json()["explanation"]

print(f"Decision ID: {decision['decision_id']}")
print(f"Steps: {len(decision['steps'])}")
print(f"Confidence: {decision['confidence_score']:.2f}")
print(f"Risk: {decision['risk_score']:.2f}")
print(f"\nSummary: {explanation['summary']}")
```

## 6. Configuration

Edit `config.py` to customize:

```python
config = ServiceConfig(
    host="0.0.0.0",
    port=8080,

    # MAPPO settings
    mappo=MAPPOConfig(
        hidden_dim=256,
        num_agents=4,
        lr_actor=3e-4,
        gamma=0.99
    ),

    # Environment settings
    environment=EnvironmentConfig(
        max_steps=50,
        num_substations=10,
        num_lines=20
    ),

    # Decision settings
    decision_mode="normal",
    max_decision_steps=10,
    safety_threshold=0.95,
    enable_validation=True,
    strict_mode=True
)
```

## 7. Key Components

### Decision Generator
```python
from services.fcds.decision import DecisionGenerator, DecisionRequest

generator = DecisionGenerator()
request = DecisionRequest(
    fault_id="FAULT_001",
    fault_scenario={...},
    max_steps=10
)
decision = generator.generate(request)
```

### Action Validator
```python
from services.fcds.decision import ActionValidator

validator = ActionValidator(strict_mode=True)
result = validator.validate(actions, state)

if not result.valid:
    for violation in result.violations:
        print(f"{violation.rule_name}: {violation.message}")
```

### Reward Calculator
```python
from services.fcds.decision import RewardCalculator, GridMetrics

calculator = RewardCalculator()
metrics = GridMetrics(
    voltage_deviation=0.02,
    safety_violations=0,
    # ... other metrics
)
reward = calculator.calculate(metrics)
print(f"Total: {reward.total_reward:.3f}")
```

## 8. Integration Example

```python
from services.fcds.decision import (
    DecisionGenerator,
    DecisionRequest,
    ActionValidator,
    MAPPOCoordinator,
    MockGridEnvironment
)

# Initialize components
environment = MockGridEnvironment()
coordinator = MAPPOCoordinator(num_agents=4, ...)
validator = ActionValidator(strict_mode=True)
generator = DecisionGenerator(
    environment=environment,
    coordinator=coordinator,
    validator=validator
)

# Generate and validate decision
request = DecisionRequest(
    fault_id="FAULT_001",
    fault_scenario={
        "location": "Line_5",
        "type": "three_phase_short_circuit"
    }
)

decision = generator.generate(request)

# Get explanation
explanation = generator.explain_decision(decision)

# Validate
for step in decision.steps:
    if step.validation_result and not step.validation_result.valid:
        print(f"Step {step.step_number} has violations!")
```

## 9. Production Deployment

### Docker

```dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY services/fcds/decision/ ./services/fcds/decision/
COPY shared/ ./shared/

RUN pip install -r services/fcds/decision/requirements.txt

CMD ["python", "-m", "services.fcds.decision.main"]
```

Build and run:
```bash
docker build -t fcds-decision:latest .
docker run -p 8080:8080 fcds-decision:latest
```

### Kubernetes

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: fcds-decision
spec:
  replicas: 3
  template:
    spec:
      containers:
      - name: decision
        image: fcds-decision:latest
        ports:
        - containerPort: 8080
        env:
        - name: LOG_LEVEL
          value: "INFO"
```

## 10. Monitoring

### Health Check

```bash
curl http://localhost:8080/health
```

Response:
```json
{
  "status": "healthy",
  "service": "fcds-decision",
  "version": "1.0.0",
  "components": {
    "decision_generator": "initialized",
    "environment": "initialized",
    "coordinator": "initialized",
    "validator": "initialized"
  }
}
```

### Metrics to Monitor

- Decision generation latency
- Validation pass rate
- Average confidence score
- Average risk score
- Average steps per decision
- API request rate and errors

## 11. Troubleshooting

### Import Errors

Make sure you're running from project root:
```bash
export PYTHONPATH="${PYTHONPATH}:$(pwd)"
python services/fcds/decision/test_decision.py
```

### Port Already in Use

Change port in config.py or use environment variable:
```bash
export PORT=8081
python -m services.fcds.decision.main
```

### Validation Failures

Check validation rules in `action_validator.py`. For testing, disable strict mode:
```python
config = ServiceConfig(strict_mode=False)
```

## 12. Next Steps

1. **Integration**: Connect to Diagnosis Service for fault input
2. **Evaluation**: Connect to Evaluation Service for decision assessment
3. **Training**: Replace mock agents with trained MAPPO models
4. **Monitoring**: Add Prometheus metrics and Grafana dashboards
5. **Production**: Deploy to Kubernetes cluster

## 13. Support

- Documentation: See README.md
- Implementation Details: See IMPLEMENTATION_SUMMARY.md
- Issues: Create GitHub issue
- Questions: Contact project team

---

**Version**: 1.0.0
**Last Updated**: 2026-01-04
**Author**: Grid AutoPilot Team
