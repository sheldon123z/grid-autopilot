# Service Port Reference

> **Last Updated**: 2026-01-26
> **Frontend Dev Server**: http://localhost:3000

## Port Allocation Overview

| Port Range | System | Description |
|------------|--------|-------------|
| 3000 | Frontend | Vite dev server |
| 8000 | Gateway | API Gateway |
| 8088 | Model Forge | 3D model generation service |
| 8102-8114 | ISDP/FCDS | Core platform services |
| 8201-8207 | GMCP | Multimodal cognition services |

## ISDP Services (Intelligent Scheduling Decision Platform)

| Port | Service | API Path | Description |
|------|---------|----------|-------------|
| 8102 | isdp-chat | `/api/v1/chat` | Chat/dialogue service (SSE) |
| 8103 | isdp-scheduling | `/api/v1/scheduling`, `/api/v1/agent` | Task scheduling & agent sessions |
| 8107 | isdp-llm-engine | `/api/isdp/llm` | LLM inference service |
| 8108 | isdp-retrieval | `/api/isdp/retrieval` | RAG retrieval service |
| 8109 | isdp-risk-check | `/api/isdp/risk` | Risk evaluation service |
| 8110 | isdp-ticket-gen | `/api/isdp/ticket` | Ticket generation service |
| 8112 | isdp-human-ai | `/api/isdp/human-ai` | Human-AI collaboration & approval (SSE/WebSocket) |

## FCDS Services (Fault Collaborative Decision System)

| Port | Service | API Path | Description |
|------|---------|----------|-------------|
| 8104 | fcds-alarm-fusion | `/api/v1/alarm-fusion`, `/api/fcds/alarm` | Alarm aggregation (WebSocket) |
| 8105 | fcds-diagnosis | `/api/v1/diagnosis`, `/api/fcds/diagnosis` | Fault diagnosis engine |
| 8106 | fcds-situation | `/api/v1/situation`, `/api/fcds/situation` | Situation awareness |
| 8111 | fcds-decision | `/api/fcds/decision` | Decision generation (MAPPO) |
| 8113 | fcds-explanation | `/api/fcds/explanation` | Explanation and reasoning (LLM-powered) |
| 8114 | fcds-execution | `/api/fcds/execution` | Execution monitoring and state machine |

## GMCP Services (Grid Multimodal Cognition Platform)

| Port | Service | API Path | Description |
|------|---------|----------|-------------|
| 8201 | gmcp-data-ingestion | `/api/gmcp/data-ingestion` | Data ingestion pipeline |
| 8202 | gmcp-time-series | `/api/gmcp/time-series` | Time series analysis |
| 8203 | gmcp-topology | `/api/gmcp/topology` | Grid topology modeling |
| 8204 | gmcp-knowledge | `/api/gmcp/knowledge` | Knowledge graph service |
| 8205 | gmcp-consistency | `/api/gmcp/consistency` | Graph-model consistency |
| 8206 | gmcp-vision | `/api/gmcp/vision` | Vision/image recognition |
| 8207 | gmcp-nlp | `/api/gmcp/nlp` | NLP text processing |

## Model Forge Service (3D Model Generation)

| Port | Service | API Path | Description |
|------|---------|----------|-------------|
| 8088 | model-forge | `/api/v1/generate` | Text-to-3D model generation (Gemini + ARK) |

## Frontend API Client Mapping

### Modern API Clients (`services/isdp/human-ai/frontend/src/services/`)

| File | Store | Backend Service |
|------|-------|-----------------|
| `chatApi.ts` | `chatStore.ts` | isdp-chat (8102) |
| `schedulingApi.ts` | `schedulingStore.ts` | isdp-scheduling (8103) |
| `agentApi.ts` | `agentStore.ts` | isdp-scheduling (8103) |
| `alarmApi.ts` | `faultStore.ts` | fcds-alarm-fusion (8104) |
| `diagnosisApi.ts` | `faultStore.ts` | fcds-diagnosis (8105) |
| `situationApi.ts` | `decisionStore.ts` | fcds-situation (8106) |

### Legacy API Client (`services/isdp/human-ai/frontend/src/api/client.ts`)

Comprehensive client covering all services:
- `healthApi` - Service health checks
- `dataIngestionApi` - GMCP data ingestion
- `timeSeriesApi` - GMCP time series
- `topologyApi` - GMCP topology
- `knowledgeApi` - GMCP knowledge graph
- `consistencyApi` - GMCP consistency
- `llmApi` - ISDP LLM engine
- `schedulingApi` - ISDP scheduling
- `retrievalApi` - ISDP retrieval
- `riskApi` - ISDP risk check
- `ticketApi` - ISDP ticket generation
- `alarmApi` - FCDS alarm fusion
- `diagnosisApi` - FCDS diagnosis
- `situationApi` - FCDS situation
- `decisionApi` - FCDS decision

## Starting Services

```bash
# Start all services (development)
make dev

# Start individual service
cd services/isdp/chat && uvicorn main:app --port 8102 --reload
cd services/fcds/alarm-fusion && uvicorn main:app --port 8104 --reload
cd services/gmcp/data-ingestion && uvicorn main:app --port 8201 --reload

# Start frontend
cd services/isdp/human-ai/frontend && npm run dev
```

## Vite Proxy Configuration

All service proxies are configured in `services/isdp/human-ai/frontend/vite.config.ts`.

The proxy handles:
1. API path rewriting (e.g., `/api/gmcp/vision` -> `http://localhost:8206/`)
2. WebSocket connections for real-time alarms
3. CORS header management via `changeOrigin: true`
