# Code-to-Documentation Mapping Rules

Complete mapping between code configuration locations and their documentation counterparts.

## Port Configuration Mapping

### ISDP Services (Intelligent Scheduling Decision Platform)

| Service | Config Location | Port Range | Documentation Targets |
|---------|-----------------|------------|----------------------|
| isdp-chat | `services/isdp/chat/config.py` | 8102 | service-ports.md:L20, CLAUDE.md:L115 |
| isdp-scheduling | `services/isdp/scheduling/config.py` | 8103 | service-ports.md:L21 |
| isdp-llm-engine | `services/isdp/llm_engine/config.py` | 8107 | service-ports.md:L22 |
| isdp-retrieval | `services/isdp/retrieval/config.py` | 8108 | service-ports.md:L23 |
| isdp-risk-check | `services/isdp/risk_check/config.py` | 8109 | service-ports.md:L24 |
| isdp-ticket-gen | `services/isdp/ticket_gen/config.py` | 8110 | service-ports.md:L25 |
| isdp-human-ai | `services/isdp/human_ai/config.py` | 8112 | service-ports.md:L26 |

### FCDS Services (Fault Collaborative Decision System)

| Service | Config Location | Port Range | Documentation Targets |
|---------|-----------------|------------|----------------------|
| fcds-alarm-fusion | `services/fcds/alarm_fusion/config.py` | 8104 | service-ports.md:L32 |
| fcds-diagnosis | `services/fcds/diagnosis/config.py` | 8105 | service-ports.md:L33 |
| fcds-situation | `services/fcds/situation/config.py` | 8106 | service-ports.md:L34 |
| fcds-decision | `services/fcds/decision/config.py` | 8111 | service-ports.md:L35 |
| fcds-explanation | `services/fcds/explanation/config.py` | 8113 | service-ports.md:L36 |
| fcds-execution | `services/fcds/execution/config.py` | 8114 | service-ports.md:L37 |

### GMCP Services (Grid Multimodal Cognition Platform)

| Service | Config Location | Port Range | Documentation Targets |
|---------|-----------------|------------|----------------------|
| gmcp-data-ingestion | `services/gmcp/data_ingestion/config.py` | 8201 | service-ports.md:L43 |
| gmcp-time-series | `services/gmcp/time_series/config.py` | 8202 | service-ports.md:L44 |
| gmcp-topology | `services/gmcp/topology/config.py` | 8203 | service-ports.md:L45 |
| gmcp-knowledge | `services/gmcp/knowledge/config.py` | 8204 | service-ports.md:L46 |
| gmcp-consistency | `services/gmcp/consistency/config.py` | 8205 | service-ports.md:L47 |
| gmcp-vision | `services/gmcp/vision/config.py` | 8206 | service-ports.md:L48 |
| gmcp-nlp | `services/gmcp/nlp/config.py` | 8207 | service-ports.md:L49 |

## Regex Patterns for Detection

### Port Extraction from Code

```python
# Pattern to match port definitions in config.py
port_pattern = r'port\s*[:=]\s*(?:Field\([^)]*default\s*=\s*)?(\d{4,5})'

# Example matches:
# port: int = Field(default=8102, ...)  → 8102
# port = 8201  → 8201
# port: int = 8015  → 8015
```

### Port Extraction from Markdown Tables

```python
# Pattern to match port in Markdown table row
table_row_pattern = r'\|\s*(\d{4,5})\s*\|\s*([\w-]+)\s*\|'

# Example matches:
# | 8102 | isdp-chat | ... |  → (8102, isdp-chat)
```

## Document Section Identifiers

### service-ports.md Structure

```
Line 16-26: ## ISDP Services
Line 28-37: ## FCDS Services
Line 39-49: ## GMCP Services
Line 51-55: ## Model Forge Service
Line 57-88: ## Frontend API Client Mapping
Line 89-105: ## Starting Services
```

### CLAUDE.md Structure

```
Line 95-123: ## 服务清单 (Service List Table)
Line 240-270: ## 常用命令 (Common Commands)
```

### operations-manual.md Structure

```
(Note: This file may have outdated ports - 9000 series instead of 8000 series)
Search for: ## 服务端口 or ## Service Ports
```

## Update Strategies

### Strategy 1: Full Row Replacement

For Markdown tables, replace entire row:
```
old: | 8020 | fcds-alarm-fusion | /api/v1/alarm-fusion | Alarm aggregation |
new: | 8104 | fcds-alarm-fusion | /api/v1/alarm-fusion | Alarm aggregation |
```

### Strategy 2: Targeted Cell Update

For inline port references:
```
old: uvicorn main:app --port 8020 --reload
new: uvicorn main:app --port 8104 --reload
```

### Strategy 3: Section Update

For adding new services, append to appropriate section:
```
# Add after last FCDS service row
| 8115 | fcds-new-service | /api/fcds/new | New service description |
```

## Cross-Reference Validation

After updates, validate consistency:

1. All ports in `service-ports.md` match code config
2. All ports in `CLAUDE.md` match `service-ports.md`
3. Command examples use correct ports
4. API paths match route definitions
