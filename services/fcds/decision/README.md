# FCDS Decision Service

Fault handling decision generation using Multi-Agent Proximal Policy Optimization (MAPPO).

## Overview

The Decision service generates coordinated, multi-step decision plans for grid fault handling. It uses reinforcement learning (MAPPO) to coordinate multiple agents that work together to:

- Isolate faulted equipment
- Restore service to affected loads
- Transfer loads to prevent overloads
- Reconfigure network topology
- Execute emergency control actions

All decisions are validated against safety, sequencing, resource, and topology constraints before execution.

## Architecture

### Components

```
┌─────────────────────────────────────────────────────┐
│                  Decision Service                    │
├─────────────────────────────────────────────────────┤
│                                                       │
│  ┌──────────────────┐      ┌───────────────────┐   │
│  │ MAPPO Coordinator│◄────►│ Grid Environment  │   │
│  │  (4 agents)      │      │  (Simulation)     │   │
│  └──────────────────┘      └───────────────────┘   │
│           │                          │              │
│           ▼                          ▼              │
│  ┌──────────────────┐      ┌───────────────────┐   │
│  │Decision Generator│      │ Reward Calculator │   │
│  └──────────────────┘      └───────────────────┘   │
│           │                                          │
│           ▼                                          │
│  ┌──────────────────┐                               │
│  │ Action Validator │                               │
│  └──────────────────┘                               │
│                                                       │
└─────────────────────────────────────────────────────┘
```

### Key Features

1. **Multi-Agent Coordination**: 4 MAPPO agents work together to generate coordinated actions
2. **Reward Shaping**: Multi-objective reward function balancing stability, speed, safety, and cost
3. **Action Validation**: Comprehensive validation against multiple constraint types
4. **Explainability**: Human-readable explanations of decision rationale
5. **Mock Implementation**: Full mock implementation for testing without real RL training

## API Endpoints

### POST /v1/decide

Generate a fault handling decision plan.

**Request:**
```json
{
  "fault_id": "FAULT_20260104_001",
  "fault_scenario": {
    "location": "Line_5",
    "type": "three_phase_short_circuit",
    "severity": "high"
  },
  "max_steps": 10,
  "constraints": {}
}
```

**Response:**
```json
{
  "decision": {
    "decision_id": "DEC_FAULT_20260104_001_000001",
    "fault_id": "FAULT_20260104_001",
    "decision_type": "isolation",
    "steps": [
      {
        "step_number": 1,
        "decision_type": "isolation",
        "actions": [
          {
            "agent_id": 0,
            "operation_type": "open_breaker",
            "target_element": "Breaker_5",
            "parameters": {}
          }
        ],
        "expected_outcome": "Execute 1x open breaker",
        "preconditions": [],
        "estimated_duration": 5.0,
        "priority": 10
      }
    ],
    "confidence_score": 0.85,
    "expected_load_restored": 450.0,
    "expected_cost": 15000.0,
    "risk_score": 0.3,
    "is_valid": true
  },
  "explanation": {
    "summary": "Isolation plan with 3 steps",
    "rationale": "...",
    "metrics": {...}
  }
}
```

### POST /v1/validate

Validate a decision plan against constraints.

**Request:**
```json
{
  "decision_id": "DEC_FAULT_20260104_001_000001",
  "decision": {...}
}
```

**Response:**
```json
{
  "decision_id": "DEC_FAULT_20260104_001_000001",
  "is_valid": true,
  "validation_summary": {
    "total_steps": 3,
    "valid_steps": 3,
    "total_violations": 0,
    "is_valid": true
  },
  "recommendations": []
}
```

### POST /v1/explain

Get detailed explanation of a decision.

**Request:**
```json
{
  "decision_id": "DEC_FAULT_20260104_001_000001",
  "decision": {...},
  "detail_level": "detailed"
}
```

**Response:**
```json
{
  "decision_id": "DEC_FAULT_20260104_001_000001",
  "explanation": {
    "summary": "Isolation plan with 3 steps",
    "rationale": "Fault isolation is required to prevent cascade failures...",
    "steps": [...],
    "metrics": {
      "confidence": 0.85,
      "risk": 0.3,
      "expected_duration": 15.0,
      "expected_cost": 15000.0
    }
  }
}
```

## Configuration

Configuration is managed through `config.py`:

```python
from services.fcds.decision import ServiceConfig, MAPPOConfig, EnvironmentConfig

config = ServiceConfig(
    host="0.0.0.0",
    port=8080,
    mappo=MAPPOConfig(
        hidden_dim=256,
        num_agents=4,
        lr_actor=3e-4,
        gamma=0.99
    ),
    environment=EnvironmentConfig(
        max_steps=50,
        num_substations=10,
        num_lines=20
    ),
    decision_mode="normal",
    max_decision_steps=10,
    safety_threshold=0.95,
    enable_validation=True,
    strict_mode=True
)
```

## MAPPO Agent

The MAPPO (Multi-Agent Proximal Policy Optimization) implementation includes:

- **Actor Network**: Policy network that selects actions
- **Critic Network**: Value network that estimates state values
- **Coordinator**: Manages multiple agents and their interactions
- **Memory Buffer**: Stores experiences for training

**Mock Implementation**: The current implementation uses mock networks for testing. In production, replace with real PyTorch/TensorFlow models.

## Reward Function

Multi-objective reward balancing:

- **Stability** (35%): Grid voltage and frequency stability
- **Speed** (25%): Restoration speed
- **Safety** (20%): Safety constraint satisfaction
- **Cost** (10%): Operational cost
- **Load Balance** (5%): Load distribution
- **Equipment Stress** (5%): Equipment stress minimization

## Action Validation

Four types of validation rules:

1. **SafetyRule**: Prevents unsafe operations (voltage limits, fault isolation)
2. **SequenceRule**: Ensures correct operation ordering
3. **ResourceRule**: Enforces resource constraints (capacity, simultaneous ops)
4. **TopologyRule**: Maintains network connectivity

## Decision Types

Five decision types:

- **ISOLATION**: Isolate faulted equipment
- **RESTORATION**: Restore service to loads
- **LOAD_TRANSFER**: Transfer loads between buses
- **TOPOLOGY_RECONFIGURATION**: Reconfigure network
- **EMERGENCY_CONTROL**: Emergency protective actions

## Running the Service

### Development

```bash
# Install dependencies
pip install fastapi uvicorn pydantic numpy

# Run service
python -m services.fcds.decision.main
```

### Docker

```bash
# Build image
docker build -t fcds-decision:latest -f services/fcds/decision/Dockerfile .

# Run container
docker run -p 8080:8080 fcds-decision:latest
```

### Kubernetes

```bash
# Deploy to cluster
kubectl apply -f infrastructure/k8s/fcds/decision/
```

## Testing

```python
import httpx

# Generate decision
response = httpx.post(
    "http://localhost:8080/v1/decide",
    json={
        "fault_id": "FAULT_001",
        "fault_scenario": {
            "location": "Line_5",
            "type": "three_phase_short_circuit"
        },
        "max_steps": 10
    }
)

decision = response.json()["decision"]
print(f"Generated decision with {len(decision['steps'])} steps")
print(f"Confidence: {decision['confidence_score']:.2f}")
print(f"Risk: {decision['risk_score']:.2f}")
```

## Production Considerations

### Replace Mock Components

For production deployment:

1. **Replace MockMAPPOAgent** with real PyTorch/RLlib agents
2. **Replace MockGridEnvironment** with real grid simulator (MATPOWER, PandaPower, PSS/E)
3. **Train agents** using real grid data and fault scenarios
4. **Implement model versioning** and A/B testing
5. **Add model monitoring** for drift detection

### Training Pipeline

```python
# Example training loop (pseudo-code)
from stable_baselines3 import PPO
from ray.rllib.algorithms.ppo import PPO as RayPPO

# Use Ray for distributed MAPPO training
config = {
    "env": GridEnvironment,
    "num_workers": 16,
    "num_gpus": 4,
    "multiagent": {
        "policies": {...},
        "policy_mapping_fn": lambda agent_id: f"policy_{agent_id}"
    }
}

trainer = RayPPO(config=config)
for i in range(1000):
    result = trainer.train()
    if i % 10 == 0:
        trainer.save(f"models/mappo_checkpoint_{i}")
```

### Model Serving

```python
# Load trained model
coordinator.load_all("models/mappo_production_v1")

# Use in service
decision = decision_generator.generate(request)
```

## Metrics and Monitoring

Key metrics to monitor:

- **Decision Quality**: Confidence score, risk score
- **Validation Rate**: Percentage of valid decisions
- **Decision Latency**: Time to generate decision
- **Step Count**: Average steps per decision
- **Success Rate**: Percentage of successful restorations (from execution feedback)

## Integration

The Decision service integrates with:

- **Diagnosis Service** (input): Receives fault diagnosis
- **Evaluation Service** (downstream): Sends decisions for evaluation
- **Explanation Service** (downstream): Provides decision rationale
- **Execution Service** (downstream): Monitors decision execution

## References

- [Multi-Agent Proximal Policy Optimization](https://arxiv.org/abs/2103.01955)
- [Proximal Policy Optimization](https://arxiv.org/abs/1707.06347)
- [Grid Fault Handling with RL](https://ieeexplore.ieee.org/)

## License

Copyright 2026 Grid AutoPilot Team
