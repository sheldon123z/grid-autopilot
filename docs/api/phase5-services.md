# Phase 5 API Quick Reference

This document summarizes the Phase 5 service surfaces introduced in the
Intelligent Agent Enhancement workstream.

## Agent Evaluation & Observability

### Benchmark CLI

```bash
make benchmark

# Or run directly
python -m services.isdp.evaluation.runner.cli run \
  --dataset-version latest \
  --categories fault_diagnosis scheduling
```

### Quality Metrics Job

```bash
python -m services.isdp.evaluation.metrics.quality \
  --results-dir data/evaluation/results \
  --feedback-file data/feedback/feedback.json
```

Output defaults to `data/evaluation/metrics/quality_metrics.json`.

## Procedure Verification Service

Base path: `/api/v1/verification`

| Method | Path | Description |
|--------|------|-------------|
| POST | `/validate` | Validate operation sequence |
| POST | `/validate-ticket` | Validate ticket fields |
| POST | `/auto-complete` | Auto-complete ticket fields |
| POST | `/interpret` | Regulation interpretation |
| GET | `/regulations` | Regulation search |
| POST | `/regulations/updates` | Record regulation update |
| GET | `/regulations/updates` | List updates |
| POST | `/regulations/updates/{id}/ack` | Acknowledge update |
| GET | `/rules` | List rules |
| GET | `/health` | Health check |

### WebSocket

- `/api/v1/verification/ws` emits real-time validation feedback events.

## Feedback Collection Service

Base path: `/api/v1/feedback`

| Method | Path | Description |
|--------|------|-------------|
| POST | `/rating` | Submit star rating + tags |
| POST | `/correction` | Submit correction feedback |
| POST | `/rejection` | Submit rejection feedback |
| GET | `/summary` | Aggregate feedback metrics |
| GET | `/recent` | Latest feedback entries |

Feedback is persisted to `data/feedback/feedback.json` by default.

## Fault Assistant Integration

Fault assistant orchestration is exposed via Python service classes:

- `FaultAssistantService` in `services/fcds/fault-assistant/service.py`
- Integration clients in `services/fcds/fault-assistant/integration/`

These components connect to:

- Alarm Fusion WebSocket: `ws://localhost:8030/ws/alarms`
- Diagnosis API: `http://localhost:8040/v1/diagnose`
- Decision API: `http://localhost:8050/v1/decide`
- Chat API: `http://localhost:8005/api/v1/chat/...`

## Feature Flags

| Feature | Flag | Default |
|---------|------|---------|
| Multi-agent tool | `FEATURE_MULTI_AGENT` | `true` |
| Fault assistant | `FEATURE_FAULT_ASSISTANT` | `true` |
| Feedback collection | `CHAT_FEEDBACK__ENABLED` | `true` |
