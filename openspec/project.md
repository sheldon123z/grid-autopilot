# Project Context

## Purpose

Grid AutoPilot (电网自主巡航系统) is an intelligent power grid dispatching system that implements "perception-cognition-decision-execution" integrated technology for modern power systems. The project supports AI-driven autonomous scheduling, fault handling, and human-AI collaboration for electrical grid operations.

**Core Goals:**
- Enable autonomous operation of power grid scheduling tasks
- Provide multi-modal perception (time-series, vision, NLP, topology)
- Support intelligent fault diagnosis and collaborative decision-making
- Ensure safety through risk verification and human oversight

## Tech Stack

### Backend (Python 3.11+)
- **Web Framework**: FastAPI, Uvicorn
- **Data Validation**: Pydantic v2
- **HTTP Client**: httpx
- **Database ORMs**: SQLAlchemy 2.0, asyncpg

### AI/ML Stack
- **LLM Framework**: LangChain 0.3+, LangGraph 0.2+
- **LLM Providers**: OpenAI, Anthropic (via langchain-openai, langchain-anthropic)
- **Deep Learning**: PyTorch 2.1+, Transformers
- **Graph Neural Networks**: PyTorch Geometric
- **Scientific Computing**: pandas, numpy, scikit-learn

### Frontend (TypeScript)
- **Framework**: React 18, Vite 5
- **State Management**: Zustand
- **Styling**: TailwindCSS 3.4
- **UI Components**: Radix UI primitives
- **3D Visualization**: React Three Fiber, Three.js
- **Charts**: Recharts
- **Testing**: Vitest, Testing Library

### Databases
- **Relational**: PostgreSQL (with TimescaleDB for time-series)
- **Graph**: Neo4j
- **Vector**: Milvus
- **Cache**: Redis

### Infrastructure
- **Container**: Docker, Docker Compose
- **Orchestration**: Kubernetes, Helm
- **CI/CD**: GitHub Actions

## Project Conventions

### Code Style

**Python:**
- Formatter: Black (line-length=100)
- Linter: Ruff (with pycodestyle, pyflakes, isort, flake8-bugbear)
- Type Checker: mypy
- Target: Python 3.11+

**TypeScript/React:**
- ESLint + Prettier
- Strict TypeScript configuration

### Architecture Patterns

**Microservices Structure:**
```
services/
├── gmcp/     # Multi-modal Cognition Platform (感知认知层)
├── isdp/     # Intelligent Scheduling Decision Platform (决策层)
└── fcds/     # Fault Collaborative Decision System (故障处置)
```

**Service Patterns:**
- Each service is self-contained with its own dependencies
- FastAPI for REST APIs
- gRPC for inter-service communication (defined in shared/proto/)
- Event-driven patterns via Kafka for streaming data

**Data Flow:**
```
data-ingestion → time-series/vision/nlp → topology → consistency/knowledge/digital-twin
```

### Testing Strategy

| Test Type | Coverage Requirement | Command |
|-----------|---------------------|---------|
| Unit Tests | >= 80% | `make test` |
| Integration Tests | >= 60% | `make test-integration` |
| E2E Tests | Critical paths 100% | `make test-e2e` |

**Testing Tools:**
- Python: pytest, pytest-asyncio, pytest-cov
- Frontend: Vitest, Testing Library, jsdom

### Git Workflow

**Branches:**
- `main`: Production-ready code
- `develop`: Integration branch
- `feature/*`: New features
- `hotfix/*`: Production fixes

**Commit Convention:** Conventional Commits
```
feat(scope): add new feature
fix(scope): fix bug
docs(scope): update documentation
refactor(scope): code restructuring
test(scope): add/update tests
chore(scope): maintenance tasks
```

**PR Requirements:**
- Must be linked to an Issue
- All CI checks must pass
- Minimum 1 code review approval

## Domain Context

### Power Grid Terminology

| Term | Chinese | Description |
|------|---------|-------------|
| Main Transformer | 主变 | Primary substation transformer |
| Circuit Breaker | 断路器 | Switching device for protection |
| Busbar | 母线 | Conductor for power distribution |
| Reactor | 电抗器 | Inductive component |
| Protection Relay | 保护继电器 | Fault detection device |

### Three Subsystems

1. **GMCP (Grid Multi-modal Cognition Platform)**: Handles data ingestion, perception (vision, NLP, time-series), topology modeling, and digital twin representation

2. **ISDP (Intelligent Scheduling Decision Platform)**: Powers LLM-based scheduling, knowledge retrieval, plan generation, risk verification, and autonomous operation

3. **FCDS (Fault Collaborative Decision System)**: Manages alarm fusion, fault diagnosis, situation awareness, and coordinated fault response

### AI Model KPIs

| Device Category | Recognition Accuracy |
|-----------------|---------------------|
| Critical (主变、断路器) | >= 99% |
| Important (母线、电抗器) | >= 97% |
| General Equipment | >= 95% |

## Important Constraints

### Safety Requirements
- All AI decisions MUST pass risk verification before execution
- Critical operations REQUIRE human confirmation
- Audit logging for all automated actions
- Rollback capability for all system changes

### Performance Requirements
- LLM inference latency optimization required (vLLM/TensorRT)
- Real-time data processing for grid monitoring
- Sub-second response for critical alarms

### Regulatory Compliance
- Power grid safety regulations compliance
- Data privacy and sensitive data masking
- Full decision explainability (AI reasoning chains must be traceable)

## External Dependencies

### LLM Services
- OpenAI API (GPT-4)
- Anthropic API (Claude)
- Self-hosted Qwen2.5-72B via vLLM

### Data Sources
- SCADA systems (real-time grid data)
- EMS/DMS systems (energy/distribution management)
- Surveillance cameras (visual inspection)
- Historical dispatch records

### Infrastructure Services
- Kafka (event streaming)
- Triton Inference Server (model serving)
- Harbor (container registry)

## Key Files Reference

| File | Purpose |
|------|---------|
| `CLAUDE.md` | AI assistant instructions and project overview |
| `TODO.md` | Project task tracking |
| `pyproject.toml` | Python dependencies and tool configuration |
| `Makefile` | Common development commands |
| `specs/` | Technical specification documents |
