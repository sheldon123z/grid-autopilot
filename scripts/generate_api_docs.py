#!/usr/bin/env python3
"""
Generate OpenAPI documentation for all Grid AutoPilot services.

This script imports each FastAPI service and exports its OpenAPI schema to JSON.
"""

import json
import sys
from pathlib import Path
from typing import Any, Dict, List

# Add service paths
BASE_DIR = Path(__file__).parent.parent
sys.path.insert(0, str(BASE_DIR))
sys.path.insert(0, str(BASE_DIR / "shared"))


def get_service_info() -> list[dict[str, Any]]:
    """Get information about all services."""
    return [
        # ISDP Services
        {
            "name": "isdp-llm-engine",
            "module": "services.isdp.llm-engine.main",
            "app_var": "app",
            "path": BASE_DIR / "services/isdp/llm-engine",
            "group": "ISDP",
            "description": "调度大模型服务 - LLM inference and completion API",
        },
        {
            "name": "isdp-retrieval",
            "module": "services.isdp.retrieval.main",
            "app_var": "app",
            "path": BASE_DIR / "services/isdp/retrieval",
            "group": "ISDP",
            "description": "知识检索服务 - Knowledge retrieval and RAG",
        },
        {
            "name": "isdp-scheduling",
            "module": "services.isdp.scheduling.main",
            "app_var": "app",
            "path": BASE_DIR / "services/isdp/scheduling",
            "group": "ISDP",
            "description": "计划编排服务 - Scheduling and planning",
        },
        {
            "name": "isdp-risk-check",
            "module": "services.isdp.risk-check.main",
            "app_var": "app",
            "path": BASE_DIR / "services/isdp/risk-check",
            "group": "ISDP",
            "description": "风险校核服务 - Risk assessment and power flow analysis",
        },
        {
            "name": "isdp-ticket-gen",
            "module": "services.isdp.ticket-gen.main",
            "app_var": "app",
            "path": BASE_DIR / "services/isdp/ticket-gen",
            "group": "ISDP",
            "description": "票据生成服务 - Ticket generation and rendering",
        },
        {
            "name": "isdp-task-graph",
            "module": "services.isdp.task-graph.main",
            "app_var": "app",
            "path": BASE_DIR / "services/isdp/task-graph",
            "group": "ISDP",
            "description": "任务图谱服务 - Task graph modeling and scheduling",
        },
        # GMCP Services
        {
            "name": "gmcp-data-ingestion",
            "module": "services.gmcp.data-ingestion.main",
            "app_var": "app",
            "path": BASE_DIR / "services/gmcp/data-ingestion",
            "group": "GMCP",
            "description": "数据接入服务 - Data ingestion and normalization",
        },
        {
            "name": "gmcp-time-series",
            "module": "services.gmcp.time-series.main",
            "app_var": "app",
            "path": BASE_DIR / "services/gmcp/time-series",
            "group": "GMCP",
            "description": "时序分析服务 - Time series prediction",
        },
        {
            "name": "gmcp-vision",
            "module": "services.gmcp.vision.main",
            "app_var": "app",
            "path": BASE_DIR / "services/gmcp/vision",
            "group": "GMCP",
            "description": "视觉识别服务 - Visual recognition (YOLO + OCR)",
        },
        {
            "name": "gmcp-nlp",
            "module": "services.gmcp.nlp.main",
            "app_var": "app",
            "path": BASE_DIR / "services/gmcp/nlp",
            "group": "GMCP",
            "description": "文本理解服务 - NLP (NER + Intent classification)",
        },
        {
            "name": "gmcp-topology",
            "module": "services.gmcp.topology.main",
            "app_var": "app",
            "path": BASE_DIR / "services/gmcp/topology",
            "group": "GMCP",
            "description": "拓扑建模服务 - Topology modeling",
        },
        {
            "name": "gmcp-consistency",
            "module": "services.gmcp.consistency.main",
            "app_var": "app",
            "path": BASE_DIR / "services/gmcp/consistency",
            "group": "GMCP",
            "description": "图实校验服务 - Graph-reality validation",
        },
        {
            "name": "gmcp-knowledge",
            "module": "services.gmcp.knowledge.main",
            "app_var": "app",
            "path": BASE_DIR / "services/gmcp/knowledge",
            "group": "GMCP",
            "description": "知识图谱服务 - Knowledge graph (Neo4j)",
        },
        {
            "name": "gmcp-digital-twin",
            "module": "services.gmcp.digital-twin.main",
            "app_var": "app",
            "path": BASE_DIR / "services/gmcp/digital-twin",
            "group": "GMCP",
            "description": "数字孪生服务 - Digital twin simulation",
        },
        # FCDS Services
        {
            "name": "fcds-alarm-fusion",
            "module": "services.fcds.alarm-fusion.main",
            "app_var": "app",
            "path": BASE_DIR / "services/fcds/alarm-fusion",
            "group": "FCDS",
            "description": "告警融合服务 - Alarm fusion and aggregation",
        },
        {
            "name": "fcds-situation",
            "module": "services.fcds.situation.main",
            "app_var": "app",
            "path": BASE_DIR / "services/fcds/situation",
            "group": "FCDS",
            "description": "态势感知服务 - Situation awareness (ST-GNN)",
        },
        {
            "name": "fcds-diagnosis",
            "module": "services.fcds.diagnosis.main",
            "app_var": "app",
            "path": BASE_DIR / "services/fcds/diagnosis",
            "group": "FCDS",
            "description": "故障诊断服务 - Fault diagnosis",
        },
        {
            "name": "fcds-decision",
            "module": "services.fcds.decision.main",
            "app_var": "app",
            "path": BASE_DIR / "services/fcds/decision",
            "group": "FCDS",
            "description": "处置决策服务 - Decision making (MAPPO)",
        },
    ]


def extract_openapi_schema(service_info: dict[str, Any]) -> dict[str, Any] | None:
    """
    Extract OpenAPI schema from a service's FastAPI app.

    Args:
        service_info: Service information dict

    Returns:
        OpenAPI schema dict or None if extraction fails
    """
    service_name = service_info["name"]
    service_path = service_info["path"]

    print(f"\n{'='*60}")
    print(f"Processing: {service_name}")
    print(f"Path: {service_path}")

    try:
        # Add service path to sys.path
        sys.path.insert(0, str(service_path))
        sys.path.insert(0, str(service_path.parent))

        # Import the main module
        import importlib

        module_path = str(service_path / "main.py")

        # Load the service's main.py
        spec = importlib.util.spec_from_file_location("service_main", module_path)
        if spec is None or spec.loader is None:
            raise ImportError(f"Could not load spec for {module_path}")

        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        # Get the FastAPI app
        if not hasattr(module, service_info["app_var"]):
            print(f"  ⚠️  Warning: No '{service_info['app_var']}' variable found")
            return None

        app = getattr(module, service_info["app_var"])

        # Get OpenAPI schema
        openapi_schema = app.openapi()

        # Add service metadata
        openapi_schema["info"]["x-service-name"] = service_name
        openapi_schema["info"]["x-service-group"] = service_info["group"]
        openapi_schema["info"]["x-description-zh"] = service_info["description"]

        print("  ✓ Successfully extracted OpenAPI schema")
        print(f"  - Title: {openapi_schema['info'].get('title', 'N/A')}")
        print(f"  - Version: {openapi_schema['info'].get('version', 'N/A')}")
        print(f"  - Endpoints: {len(openapi_schema.get('paths', {}))}")

        return openapi_schema

    except Exception as e:
        print(f"  ✗ Error: {type(e).__name__}: {e}")
        return None
    finally:
        # Clean up sys.path
        if str(service_path) in sys.path:
            sys.path.remove(str(service_path))
        if str(service_path.parent) in sys.path:
            sys.path.remove(str(service_path.parent))


def save_schema(schema: dict[str, Any], output_path: Path):
    """Save OpenAPI schema to JSON file."""
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(schema, f, indent=2, ensure_ascii=False)
    print(f"  → Saved to: {output_path}")


def generate_api_index(services: list[dict[str, Any]], output_dir: Path):
    """Generate an index page for all API documentation."""
    index_content = """# Grid AutoPilot - API Documentation

> Generated API documentation for all Grid AutoPilot microservices

## Service Groups

### ISDP - Intelligent Scheduling Decision Platform (智能调度决策平台)

| Service | Description | OpenAPI Schema | Interactive Docs |
|---------|-------------|----------------|------------------|
"""

    # Group services by service group
    groups = {}
    for service in services:
        group = service["group"]
        if group not in groups:
            groups[group] = []
        groups[group].append(service)

    for group_name, group_services in groups.items():
        if group_name != "ISDP":
            group_headers = {
                "GMCP": "\n### GMCP - Grid Multi-modal Cognition Platform (电网多模态认知平台)\n\n",
                "FCDS": "\n### FCDS - Fault Collaborative Decision System (故障协同处置系统)\n\n",
            }
            index_content += group_headers.get(group_name, f"\n### {group_name}\n\n")
            index_content += "| Service | Description | OpenAPI Schema | Interactive Docs |\n"
            index_content += "|---------|-------------|----------------|------------------|\n"

        for service in group_services:
            service_name = service["name"]
            description = service["description"]
            schema_file = f"{service_name}-openapi.json"

            index_content += f"| `{service_name}` | {description} | [Schema](./{schema_file}) | [Swagger UI](./swagger/?url=../{schema_file}) |\n"

    index_content += """

## Usage

### View Interactive Documentation

1. **Using Swagger UI:**
   ```bash
   # Serve docs locally
   python -m http.server 8080 --directory docs/api
   # Open http://localhost:8080/swagger/
   ```

2. **Using ReDoc:**
   ```bash
   redoc-cli serve docs/api/<service>-openapi.json
   ```

3. **Using FastAPI built-in docs:**
   ```bash
   # Run any service locally
   cd services/<group>/<service>
   python main.py
   # Open http://localhost:<port>/docs (Swagger UI)
   # Open http://localhost:<port>/redoc (ReDoc)
   ```

### Generate Documentation

```bash
# Generate OpenAPI schemas for all services
python scripts/generate_api_docs.py

# Generate HTML documentation
scripts/build_api_docs.sh
```

## Service Ports

| Service | Port |
|---------|------|
| isdp-llm-engine | 8000 |
| isdp-retrieval | 8001 |
| isdp-scheduling | 8002 |
| isdp-risk-check | 8003 |
| isdp-ticket-gen | 8004 |
| isdp-task-graph | 8005 |
| gmcp-data-ingestion | 9000 |
| gmcp-time-series | 9001 |
| gmcp-vision | 9002 |
| gmcp-nlp | 9003 |
| gmcp-topology | 9004 |
| gmcp-consistency | 9005 |
| gmcp-knowledge | 9006 |
| gmcp-digital-twin | 9007 |
| fcds-alarm-fusion | 7000 |
| fcds-situation | 7003 |
| fcds-diagnosis | 7001 |
| fcds-decision | 7002 |

## API Standards

All Grid AutoPilot APIs follow these conventions:

- **Authentication:** JWT Bearer tokens (to be implemented)
- **Content-Type:** `application/json`
- **Health Endpoints:**
  - `GET /health/live` - Liveness probe (K8s compatible)
  - `GET /health/ready` - Readiness probe (K8s compatible)
  - `GET /health` - Detailed health with checks
- **Error Format:**
  ```json
  {
    "error": "ErrorType",
    "message": "Human-readable message",
    "status_code": 400,
    "timestamp": "2024-01-01T00:00:00Z"
  }
  ```

## Generated

- Date: {timestamp}
- Generator: `scripts/generate_api_docs.py`
- Services: {service_count}
"""

    from datetime import datetime

    index_content = index_content.replace("{timestamp}", datetime.utcnow().isoformat())
    index_content = index_content.replace("{service_count}", str(len(services)))

    index_path = output_dir / "README.md"
    with open(index_path, "w", encoding="utf-8") as f:
        f.write(index_content)

    print(f"\n{'='*60}")
    print(f"Generated API index: {index_path}")


def main():
    """Main documentation generation function."""
    print("\n" + "=" * 60)
    print("Grid AutoPilot - OpenAPI Documentation Generator")
    print("=" * 60)

    # Create output directory
    output_dir = BASE_DIR / "docs/api"
    output_dir.mkdir(parents=True, exist_ok=True)

    # Get all services
    services = get_service_info()
    print(f"\nFound {len(services)} services to process\n")

    # Extract schemas
    successful = 0
    failed = 0

    for service_info in services:
        schema = extract_openapi_schema(service_info)

        if schema:
            # Save schema
            output_file = output_dir / f"{service_info['name']}-openapi.json"
            save_schema(schema, output_file)
            successful += 1
        else:
            failed += 1

    # Generate index
    generate_api_index(services, output_dir)

    # Summary
    print(f"\n{'='*60}")
    print("Summary:")
    print(f"  ✓ Successful: {successful}/{len(services)}")
    print(f"  ✗ Failed: {failed}/{len(services)}")
    print(f"  → Output directory: {output_dir}")
    print("=" * 60 + "\n")

    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
