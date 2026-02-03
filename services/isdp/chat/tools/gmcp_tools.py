"""
GMCP Service Tools

Tool definitions for Grid Multi-modal Cognition Platform services.
Includes data ingestion, time series analysis, vision, NLP, topology,
consistency checking, knowledge graph, and digital twin tools.
"""

import os
from typing import Optional

from .base import (
    BaseTool,
    HttpToolAdapter,
    RiskLevel,
    ToolCategory,
)
from .registry import (
    GridToolRegistry,
    ToolDefinition,
    get_tool_registry,
)

# Default service endpoints (configurable via environment)
# Each GMCP service runs on its own port per CLAUDE.md port spec
GMCP_DATA_INGESTION_URL = os.getenv("GMCP_DATA_INGESTION_URL", "http://localhost:8001")
GMCP_TIME_SERIES_URL = os.getenv("GMCP_TIME_SERIES_URL", "http://localhost:8002")
GMCP_VISION_URL = os.getenv("GMCP_VISION_URL", "http://localhost:8003")
GMCP_TOPOLOGY_URL = os.getenv("GMCP_TOPOLOGY_URL", "http://localhost:8005")
GMCP_CONSISTENCY_URL = os.getenv("GMCP_CONSISTENCY_URL", "http://localhost:8006")
GMCP_KNOWLEDGE_URL = os.getenv("GMCP_KNOWLEDGE_URL", "http://localhost:8007")
GMCP_DIGITAL_TWIN_URL = os.getenv("GMCP_DIGITAL_TWIN_URL", "http://localhost:8008")


def create_gmcp_tools(registry: Optional[GridToolRegistry] = None) -> list[BaseTool]:
    """Create and register all GMCP tools"""
    if registry is None:
        registry = get_tool_registry()

    tools = []

    # ============ Data Ingestion Tools ============

    # Fetch realtime data
    fetch_realtime_data = HttpToolAdapter(
        name="fetch_realtime_data",
        description="获取电网实时量测数据，包括电压、电流、功率等。支持按设备ID、区域或设备类型过滤。",
        base_url=GMCP_DATA_INGESTION_URL,
        endpoint="/api/v1/data-ingestion/realtime",
        method="POST",
        category=ToolCategory.DATA_QUERY,
        parameters_schema={
            "type": "object",
            "properties": {
                "device_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "设备ID列表",
                },
                "region": {
                    "type": "string",
                    "description": "区域代码",
                },
                "device_type": {
                    "type": "string",
                    "enum": ["transformer", "breaker", "bus", "line", "capacitor"],
                    "description": "设备类型",
                },
                "metrics": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "量测类型列表（如voltage, current, power）",
                },
            },
            "required": [],
        },
    )
    registry.register(
        fetch_realtime_data,
        ToolDefinition(
            name="fetch_realtime_data",
            description="获取电网实时量测数据",
            module="gmcp",
            sub_module="data-ingestion",
            category=ToolCategory.DATA_QUERY,
            tags=["realtime", "measurement", "scada"],
        ),
    )
    tools.append(fetch_realtime_data)

    # Query historical data
    query_historical_data = HttpToolAdapter(
        name="query_historical_data",
        description="查询历史量测数据，支持时间范围、采样间隔等参数。",
        base_url=GMCP_DATA_INGESTION_URL,
        endpoint="/api/v1/data-ingestion/historical",
        method="POST",
        category=ToolCategory.DATA_QUERY,
        parameters_schema={
            "type": "object",
            "properties": {
                "device_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "设备ID列表",
                },
                "start_time": {
                    "type": "string",
                    "format": "date-time",
                    "description": "开始时间 (ISO 8601格式)",
                },
                "end_time": {
                    "type": "string",
                    "format": "date-time",
                    "description": "结束时间 (ISO 8601格式)",
                },
                "interval": {
                    "type": "string",
                    "enum": ["1m", "5m", "15m", "1h", "1d"],
                    "description": "采样间隔",
                },
                "metrics": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "量测类型列表",
                },
            },
            "required": ["device_ids", "start_time", "end_time"],
        },
    )
    registry.register(
        query_historical_data,
        ToolDefinition(
            name="query_historical_data",
            description="查询历史量测数据",
            module="gmcp",
            sub_module="data-ingestion",
            category=ToolCategory.DATA_QUERY,
            tags=["historical", "timeseries", "archive"],
        ),
    )
    tools.append(query_historical_data)

    # Query data sources
    query_data_sources = HttpToolAdapter(
        name="query_data_sources",
        description="查询可用的数据源列表及其状态。",
        base_url=GMCP_DATA_INGESTION_URL,
        endpoint="/api/v1/data-ingestion/sources",
        method="GET",
        category=ToolCategory.DATA_QUERY,
        parameters_schema={
            "type": "object",
            "properties": {
                "type": {
                    "type": "string",
                    "enum": ["scada", "pmu", "ems", "dms", "gis"],
                    "description": "数据源类型",
                },
                "status": {
                    "type": "string",
                    "enum": ["active", "inactive", "error"],
                    "description": "数据源状态",
                },
            },
            "required": [],
        },
    )
    registry.register(
        query_data_sources,
        ToolDefinition(
            name="query_data_sources",
            description="查询可用的数据源列表",
            module="gmcp",
            sub_module="data-ingestion",
            category=ToolCategory.DATA_QUERY,
            tags=["datasource", "status"],
        ),
    )
    tools.append(query_data_sources)

    # ============ Time Series Analysis Tools ============

    # Analyze trend
    analyze_trend = HttpToolAdapter(
        name="analyze_trend",
        description="分析时序数据趋势，检测上升、下降、周期性等模式。",
        base_url=GMCP_TIME_SERIES_URL,
        endpoint="/api/v1/time-series/analyze/trend",
        method="POST",
        category=ToolCategory.ANALYSIS,
        parameters_schema={
            "type": "object",
            "properties": {
                "device_id": {
                    "type": "string",
                    "description": "设备ID",
                },
                "metric": {
                    "type": "string",
                    "description": "量测类型",
                },
                "time_range": {
                    "type": "object",
                    "properties": {
                        "start": {"type": "string", "format": "date-time"},
                        "end": {"type": "string", "format": "date-time"},
                    },
                    "description": "时间范围",
                },
                "analysis_type": {
                    "type": "string",
                    "enum": ["linear", "seasonal", "decomposition"],
                    "description": "分析类型",
                },
            },
            "required": ["device_id", "metric"],
        },
    )
    registry.register(
        analyze_trend,
        ToolDefinition(
            name="analyze_trend",
            description="分析时序数据趋势",
            module="gmcp",
            sub_module="time-series",
            category=ToolCategory.ANALYSIS,
            tags=["trend", "timeseries", "prediction"],
        ),
    )
    tools.append(analyze_trend)

    # Detect anomaly
    detect_anomaly = HttpToolAdapter(
        name="detect_anomaly",
        description="检测时序数据中的异常点，支持多种异常检测算法。",
        base_url=GMCP_TIME_SERIES_URL,
        endpoint="/api/v1/time-series/detect/anomaly",
        method="POST",
        category=ToolCategory.ANALYSIS,
        parameters_schema={
            "type": "object",
            "properties": {
                "device_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "设备ID列表",
                },
                "metrics": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "量测类型列表",
                },
                "time_range": {
                    "type": "object",
                    "properties": {
                        "start": {"type": "string", "format": "date-time"},
                        "end": {"type": "string", "format": "date-time"},
                    },
                },
                "algorithm": {
                    "type": "string",
                    "enum": ["zscore", "isolation_forest", "autoencoder", "prophet"],
                    "description": "异常检测算法",
                },
                "sensitivity": {
                    "type": "number",
                    "minimum": 0,
                    "maximum": 1,
                    "description": "检测敏感度 (0-1)",
                },
            },
            "required": ["device_ids"],
        },
    )
    registry.register(
        detect_anomaly,
        ToolDefinition(
            name="detect_anomaly",
            description="检测时序数据异常",
            module="gmcp",
            sub_module="time-series",
            category=ToolCategory.ANALYSIS,
            tags=["anomaly", "detection", "monitoring"],
        ),
    )
    tools.append(detect_anomaly)

    # Forecast values
    forecast_values = HttpToolAdapter(
        name="forecast_values",
        description="预测未来时间段的量测值。",
        base_url=GMCP_TIME_SERIES_URL,
        endpoint="/api/v1/time-series/forecast",
        method="POST",
        category=ToolCategory.ANALYSIS,
        parameters_schema={
            "type": "object",
            "properties": {
                "device_id": {
                    "type": "string",
                    "description": "设备ID",
                },
                "metric": {
                    "type": "string",
                    "description": "量测类型",
                },
                "horizon": {
                    "type": "string",
                    "enum": ["1h", "6h", "24h", "7d"],
                    "description": "预测时间范围",
                },
                "model": {
                    "type": "string",
                    "enum": ["arima", "lstm", "transformer", "prophet"],
                    "description": "预测模型",
                },
            },
            "required": ["device_id", "metric", "horizon"],
        },
    )
    registry.register(
        forecast_values,
        ToolDefinition(
            name="forecast_values",
            description="预测未来量测值",
            module="gmcp",
            sub_module="time-series",
            category=ToolCategory.ANALYSIS,
            tags=["forecast", "prediction", "ml"],
        ),
    )
    tools.append(forecast_values)

    # ============ Vision Tools ============

    # Identify equipment
    identify_equipment = HttpToolAdapter(
        name="identify_equipment",
        description="从图像中识别电力设备，返回设备类型、位置和状态。",
        base_url=GMCP_VISION_URL,
        endpoint="/api/v1/vision/identify/equipment",
        method="POST",
        category=ToolCategory.ANALYSIS,
        timeout_seconds=60,
        parameters_schema={
            "type": "object",
            "properties": {
                "image_url": {
                    "type": "string",
                    "description": "图像URL或Base64编码",
                },
                "image_type": {
                    "type": "string",
                    "enum": ["visible", "infrared", "uv"],
                    "description": "图像类型",
                },
                "detection_targets": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "检测目标类型列表",
                },
            },
            "required": ["image_url"],
        },
    )
    registry.register(
        identify_equipment,
        ToolDefinition(
            name="identify_equipment",
            description="从图像识别电力设备",
            module="gmcp",
            sub_module="vision",
            category=ToolCategory.ANALYSIS,
            tags=["vision", "detection", "equipment"],
        ),
    )
    tools.append(identify_equipment)

    # Detect defect
    detect_defect = HttpToolAdapter(
        name="detect_defect",
        description="检测图像中的设备缺陷，如腐蚀、裂纹、过热等。",
        base_url=GMCP_VISION_URL,
        endpoint="/api/v1/vision/detect/defect",
        method="POST",
        category=ToolCategory.ANALYSIS,
        timeout_seconds=60,
        parameters_schema={
            "type": "object",
            "properties": {
                "image_url": {
                    "type": "string",
                    "description": "图像URL或Base64编码",
                },
                "device_type": {
                    "type": "string",
                    "description": "设备类型",
                },
                "defect_types": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": ["corrosion", "crack", "overheat", "discharge", "deformation"],
                    },
                    "description": "检测的缺陷类型",
                },
                "confidence_threshold": {
                    "type": "number",
                    "minimum": 0,
                    "maximum": 1,
                    "description": "置信度阈值",
                },
            },
            "required": ["image_url"],
        },
    )
    registry.register(
        detect_defect,
        ToolDefinition(
            name="detect_defect",
            description="检测设备缺陷",
            module="gmcp",
            sub_module="vision",
            category=ToolCategory.ANALYSIS,
            tags=["vision", "defect", "inspection"],
        ),
    )
    tools.append(detect_defect)

    # Read meter
    read_meter = HttpToolAdapter(
        name="read_meter",
        description="识别并读取仪表读数，支持数字表和指针表。",
        base_url=GMCP_VISION_URL,
        endpoint="/api/v1/vision/read/meter",
        method="POST",
        category=ToolCategory.ANALYSIS,
        parameters_schema={
            "type": "object",
            "properties": {
                "image_url": {
                    "type": "string",
                    "description": "图像URL或Base64编码",
                },
                "meter_type": {
                    "type": "string",
                    "enum": ["digital", "analog", "auto"],
                    "description": "仪表类型",
                },
            },
            "required": ["image_url"],
        },
    )
    registry.register(
        read_meter,
        ToolDefinition(
            name="read_meter",
            description="读取仪表读数",
            module="gmcp",
            sub_module="vision",
            category=ToolCategory.ANALYSIS,
            tags=["vision", "ocr", "meter"],
        ),
    )
    tools.append(read_meter)

    # ============ Topology Tools ============

    # Query topology
    query_topology = HttpToolAdapter(
        name="query_topology",
        description="查询电网拓扑结构，支持按区域、电压等级过滤。",
        base_url=GMCP_TOPOLOGY_URL,
        endpoint="/api/v1/topology/query",
        method="POST",
        category=ToolCategory.DATA_QUERY,
        parameters_schema={
            "type": "object",
            "properties": {
                "region": {
                    "type": "string",
                    "description": "区域代码",
                },
                "voltage_level": {
                    "type": "string",
                    "enum": ["500kV", "220kV", "110kV", "35kV", "10kV"],
                    "description": "电压等级",
                },
                "include_devices": {
                    "type": "boolean",
                    "description": "是否包含设备详情",
                },
                "depth": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 10,
                    "description": "查询深度",
                },
            },
            "required": [],
        },
    )
    registry.register(
        query_topology,
        ToolDefinition(
            name="query_topology",
            description="查询电网拓扑结构",
            module="gmcp",
            sub_module="topology",
            category=ToolCategory.DATA_QUERY,
            tags=["topology", "network", "structure"],
        ),
    )
    tools.append(query_topology)

    # Trace path
    trace_path = HttpToolAdapter(
        name="trace_path",
        description="追踪两个节点之间的电气路径。",
        base_url=GMCP_TOPOLOGY_URL,
        endpoint="/api/v1/topology/trace/path",
        method="POST",
        category=ToolCategory.ANALYSIS,
        parameters_schema={
            "type": "object",
            "properties": {
                "from_node": {
                    "type": "string",
                    "description": "起始节点ID",
                },
                "to_node": {
                    "type": "string",
                    "description": "目标节点ID",
                },
                "path_type": {
                    "type": "string",
                    "enum": ["shortest", "all", "primary"],
                    "description": "路径类型",
                },
                "exclude_nodes": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "排除的节点列表",
                },
            },
            "required": ["from_node", "to_node"],
        },
    )
    registry.register(
        trace_path,
        ToolDefinition(
            name="trace_path",
            description="追踪电气路径",
            module="gmcp",
            sub_module="topology",
            category=ToolCategory.ANALYSIS,
            tags=["topology", "path", "trace"],
        ),
    )
    tools.append(trace_path)

    # Find connected devices
    find_connected_devices = HttpToolAdapter(
        name="find_connected_devices",
        description="查找与指定设备相连的所有设备。",
        base_url=GMCP_TOPOLOGY_URL,
        endpoint="/api/v1/topology/connected",
        method="POST",
        category=ToolCategory.DATA_QUERY,
        parameters_schema={
            "type": "object",
            "properties": {
                "device_id": {
                    "type": "string",
                    "description": "设备ID",
                },
                "direction": {
                    "type": "string",
                    "enum": ["upstream", "downstream", "both"],
                    "description": "查询方向",
                },
                "max_depth": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 20,
                    "description": "最大深度",
                },
            },
            "required": ["device_id"],
        },
    )
    registry.register(
        find_connected_devices,
        ToolDefinition(
            name="find_connected_devices",
            description="查找相连设备",
            module="gmcp",
            sub_module="topology",
            category=ToolCategory.DATA_QUERY,
            tags=["topology", "connection", "network"],
        ),
    )
    tools.append(find_connected_devices)

    # ============ Consistency Tools ============

    # Check data consistency
    check_data_consistency = HttpToolAdapter(
        name="check_data_consistency",
        description="校验图模数据与实时量测的一致性。",
        base_url=GMCP_CONSISTENCY_URL,
        endpoint="/api/v1/consistency/check",
        method="POST",
        category=ToolCategory.VALIDATION,
        parameters_schema={
            "type": "object",
            "properties": {
                "device_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "设备ID列表",
                },
                "check_types": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": ["topology", "measurement", "parameter", "state"],
                    },
                    "description": "校验类型",
                },
                "tolerance": {
                    "type": "number",
                    "description": "误差容限",
                },
            },
            "required": [],
        },
    )
    registry.register(
        check_data_consistency,
        ToolDefinition(
            name="check_data_consistency",
            description="校验数据一致性",
            module="gmcp",
            sub_module="consistency",
            category=ToolCategory.VALIDATION,
            tags=["consistency", "validation", "quality"],
        ),
    )
    tools.append(check_data_consistency)

    # ============ Knowledge Tools ============

    # Query knowledge graph
    query_knowledge_graph = HttpToolAdapter(
        name="query_knowledge_graph",
        description="查询电网知识图谱，获取设备关系、规程等信息。",
        base_url=GMCP_KNOWLEDGE_URL,
        endpoint="/api/v1/knowledge/query",
        method="POST",
        category=ToolCategory.DATA_QUERY,
        parameters_schema={
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "自然语言查询或Cypher查询",
                },
                "query_type": {
                    "type": "string",
                    "enum": ["natural", "cypher", "sparql"],
                    "description": "查询类型",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "description": "返回结果数量限制",
                },
            },
            "required": ["query"],
        },
    )
    registry.register(
        query_knowledge_graph,
        ToolDefinition(
            name="query_knowledge_graph",
            description="查询电网知识图谱",
            module="gmcp",
            sub_module="knowledge",
            category=ToolCategory.DATA_QUERY,
            tags=["knowledge", "graph", "semantic"],
        ),
    )
    tools.append(query_knowledge_graph)

    # Search regulations
    search_regulations = HttpToolAdapter(
        name="search_regulations",
        description="搜索相关的规程和规定。",
        base_url=GMCP_KNOWLEDGE_URL,
        endpoint="/api/v1/knowledge/search/regulations",
        method="POST",
        category=ToolCategory.DATA_QUERY,
        parameters_schema={
            "type": "object",
            "properties": {
                "keywords": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "搜索关键词",
                },
                "category": {
                    "type": "string",
                    "enum": ["operation", "safety", "maintenance", "emergency"],
                    "description": "规程类别",
                },
                "equipment_type": {
                    "type": "string",
                    "description": "设备类型",
                },
            },
            "required": ["keywords"],
        },
    )
    registry.register(
        search_regulations,
        ToolDefinition(
            name="search_regulations",
            description="搜索规程规定",
            module="gmcp",
            sub_module="knowledge",
            category=ToolCategory.DATA_QUERY,
            tags=["knowledge", "regulation", "search"],
        ),
    )
    tools.append(search_regulations)

    # ============ Digital Twin Tools ============

    # Get twin state
    get_twin_state = HttpToolAdapter(
        name="get_twin_state",
        description="获取数字孪生设备的当前状态。",
        base_url=GMCP_DIGITAL_TWIN_URL,
        endpoint="/api/v1/digital-twin/state",
        method="GET",
        category=ToolCategory.DATA_QUERY,
        parameters_schema={
            "type": "object",
            "properties": {
                "device_id": {
                    "type": "string",
                    "description": "设备ID",
                },
                "include_history": {
                    "type": "boolean",
                    "description": "是否包含历史状态",
                },
            },
            "required": ["device_id"],
        },
    )
    registry.register(
        get_twin_state,
        ToolDefinition(
            name="get_twin_state",
            description="获取数字孪生状态",
            module="gmcp",
            sub_module="digital-twin",
            category=ToolCategory.DATA_QUERY,
            tags=["twin", "state", "simulation"],
        ),
    )
    tools.append(get_twin_state)

    # Run simulation
    run_simulation = HttpToolAdapter(
        name="run_simulation",
        description="运行数字孪生仿真场景。",
        base_url=GMCP_DIGITAL_TWIN_URL,
        endpoint="/api/v1/digital-twin/simulate",
        method="POST",
        category=ToolCategory.ANALYSIS,
        risk_level=RiskLevel.LOW,
        timeout_seconds=120,
        parameters_schema={
            "type": "object",
            "properties": {
                "scenario_id": {
                    "type": "string",
                    "description": "仿真场景ID",
                },
                "scenario_config": {
                    "type": "object",
                    "description": "场景配置参数",
                },
                "duration_seconds": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 3600,
                    "description": "仿真时长(秒)",
                },
            },
            "required": ["scenario_id"],
        },
    )
    registry.register(
        run_simulation,
        ToolDefinition(
            name="run_simulation",
            description="运行数字孪生仿真",
            module="gmcp",
            sub_module="digital-twin",
            category=ToolCategory.ANALYSIS,
            tags=["twin", "simulation", "scenario"],
        ),
    )
    tools.append(run_simulation)

    return tools


def init_gmcp_tools() -> int:
    """Initialize all GMCP tools and return count"""
    tools = create_gmcp_tools()
    return len(tools)
