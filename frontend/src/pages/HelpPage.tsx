// ============================================
// Grid AutoPilot - Help & Documentation Page
// Electric Control Room v3.0 Design
// ============================================

import { useState, useMemo, useRef, useEffect, useCallback } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { useMobile } from "../hooks/useMobile";
import {
  Search,
  Book,
  FileText,
  Code,
  Cpu,
  Database,
  Shield,
  ChevronRight,
  ChevronDown,
  BookOpen,
  Lightbulb,
  Rocket,
  ArrowRight,
  Send,
  Bot,
  User,
  Sparkles,
  X,
  ExternalLink,
  Clock,
  Tag,
  Hash,
} from "lucide-react";
import { useAppStore } from "../stores";
import { AnimatedGrid } from "../components/effects";

// ============================================
// Documentation Data Structure
// ============================================

interface DocSection {
  id: string;
  titleEn: string;
  titleZh: string;
  icon: React.ElementType;
  color: string;
  colorClass: string;
  items: DocItem[];
}

interface DocItem {
  id: string;
  titleEn: string;
  titleZh: string;
  descEn: string;
  descZh: string;
  tags?: string[];
  content: DocContent;
}

interface DocContent {
  titleEn: string;
  titleZh: string;
  sections: ContentSection[];
}

interface ContentSection {
  headingEn: string;
  headingZh: string;
  bodyEn: string;
  bodyZh: string;
  code?: string;
  list?: { en: string; zh: string }[];
}

// ============================================
// Comprehensive Documentation Configuration
// ============================================

const docSections: DocSection[] = [
  {
    id: "quickstart",
    titleEn: "Quick Start",
    titleZh: "快速入门",
    icon: Rocket,
    color: "#00F0FF",
    colorClass: "grid-accent",
    items: [
      {
        id: "intro",
        titleEn: "System Introduction",
        titleZh: "系统介绍",
        descEn: "Overview of Grid AutoPilot system architecture",
        descZh: "Grid AutoPilot 系统架构概述",
        tags: ["overview", "architecture"],
        content: {
          titleEn: "Grid AutoPilot System Introduction",
          titleZh: "Grid AutoPilot 系统介绍",
          sections: [
            {
              headingEn: "What is Grid AutoPilot?",
              headingZh: "什么是 Grid AutoPilot?",
              bodyEn: "Grid AutoPilot is an AI-powered autonomous grid scheduling and fault handling system designed for next-generation power systems. It implements a unified 'Perception-Cognition-Decision-Execution' intelligent scheduling technology framework.",
              bodyZh: "Grid AutoPilot 是面向新型电力系统的基于AI大模型的电网自主巡航系统，实现了「感知-认知-决策-执行」一体化的智能调度技术体系。",
            },
            {
              headingEn: "Three Core Platforms",
              headingZh: "三大核心平台",
              bodyEn: "The system consists of three major platforms working together:",
              bodyZh: "系统由三大平台协同工作：",
              list: [
                { en: "GMCP (Grid Multi-modal Cognition Platform) - Handles data perception and cognitive analysis", zh: "GMCP（电网多模态认知平台）- 负责数据感知与认知分析" },
                { en: "ISDP (Intelligent Scheduling Decision Platform) - Provides intelligent scheduling decisions", zh: "ISDP（智能调度决策平台）- 提供智能调度决策" },
                { en: "FCDS (Fault Collaborative Decision System) - Manages fault diagnosis and handling", zh: "FCDS（故障协同处置系统）- 管理故障诊断与处置" },
              ],
            },
            {
              headingEn: "Key Technology Stack",
              headingZh: "核心技术栈",
              bodyEn: "Built with cutting-edge AI and engineering technologies:",
              bodyZh: "采用前沿的AI与工程技术构建：",
              list: [
                { en: "LLM: Qwen2.5-72B with vLLM deployment", zh: "大语言模型：Qwen2.5-72B，vLLM部署" },
                { en: "GNN: PyTorch Geometric for topology analysis", zh: "图神经网络：PyTorch Geometric 拓扑分析" },
                { en: "Multi-modal: ViT + PaddleOCR + Temporal Transformer", zh: "多模态融合：ViT + PaddleOCR + Temporal Transformer" },
                { en: "Reinforcement Learning: MAPPO for multi-agent decisions", zh: "强化学习：MAPPO 多智能体决策" },
              ],
            },
          ],
        },
      },
      {
        id: "getting-started",
        titleEn: "Getting Started",
        titleZh: "开始使用",
        descEn: "Quick setup guide for development environment",
        descZh: "开发环境快速设置指南",
        tags: ["setup", "installation"],
        content: {
          titleEn: "Getting Started Guide",
          titleZh: "快速开始指南",
          sections: [
            {
              headingEn: "Prerequisites",
              headingZh: "环境要求",
              bodyEn: "Before you begin, ensure you have the following installed:",
              bodyZh: "开始之前，请确保已安装以下环境：",
              list: [
                { en: "Python 3.10 or higher", zh: "Python 3.10 或更高版本" },
                { en: "Node.js 18 or higher", zh: "Node.js 18 或更高版本" },
                { en: "Docker and Docker Compose", zh: "Docker 和 Docker Compose" },
                { en: "PostgreSQL 15+, Redis 7+", zh: "PostgreSQL 15+, Redis 7+" },
              ],
            },
            {
              headingEn: "Installation Steps",
              headingZh: "安装步骤",
              bodyEn: "Clone the repository and set up the development environment:",
              bodyZh: "克隆代码仓库并设置开发环境：",
              code: "# Clone the repository\ngit clone https://github.com/grid-autopilot/grid-autopilot.git\ncd grid-autopilot\n\n# Install Python dependencies\npip install -r requirements.txt\n\n# Install frontend dependencies\ncd services/isdp/human-ai/frontend\nnpm install\n\n# Start development services\nmake dev",
            },
            {
              headingEn: "Accessing the Dashboard",
              headingZh: "访问控制台",
              bodyEn: "Once started, access the dashboard at http://localhost:3000. Default credentials are admin/admin123.",
              bodyZh: "启动后，通过 http://localhost:3000 访问控制台。默认凭据为 admin/admin123。",
            },
          ],
        },
      },
      {
        id: "dashboard-guide",
        titleEn: "Dashboard Guide",
        titleZh: "控制台指南",
        descEn: "Navigate and use the main dashboard",
        descZh: "导航和使用主控制台",
        tags: ["dashboard", "navigation"],
        content: {
          titleEn: "Dashboard User Guide",
          titleZh: "控制台使用指南",
          sections: [
            {
              headingEn: "Dashboard Overview",
              headingZh: "控制台概览",
              bodyEn: "The main dashboard provides real-time visibility into your grid operations, including system status, active alarms, service health, and key metrics across all three platforms.",
              bodyZh: "主控制台提供电网运行的实时可视化，包括系统状态、活跃告警、服务健康状态，以及三大平台的关键指标。",
            },
            {
              headingEn: "Navigation",
              headingZh: "导航说明",
              bodyEn: "Use the sidebar to navigate between different modules:",
              bodyZh: "使用侧边栏在不同模块间导航：",
              list: [
                { en: "Dashboard - System overview and key metrics", zh: "控制台 - 系统概览和关键指标" },
                { en: "GMCP - Data ingestion, analysis, and topology", zh: "GMCP - 数据接入、分析和拓扑" },
                { en: "ISDP - AI assistant, scheduling, risk assessment", zh: "ISDP - AI助手、调度计划、风险评估" },
                { en: "FCDS - Alarms, diagnosis, situation awareness", zh: "FCDS - 告警、诊断、态势感知" },
              ],
            },
            {
              headingEn: "Keyboard Shortcuts",
              headingZh: "快捷键",
              bodyEn: "Use these shortcuts to work more efficiently:",
              bodyZh: "使用以下快捷键提高效率：",
              code: "Cmd + K    Open Command Palette / 打开命令面板\nCmd + B    Toggle Sidebar / 切换侧边栏\nCmd + /    Open AI Chat / 打开AI对话\nCmd + ,    Open Settings / 打开设置\nEsc        Close Modal / 关闭弹窗",
            },
          ],
        },
      },
    ],
  },
  {
    id: "gmcp",
    titleEn: "GMCP Platform",
    titleZh: "GMCP 数据认知平台",
    icon: Database,
    color: "#00D4AA",
    colorClass: "grid-gmcp",
    items: [
      {
        id: "gmcp-overview",
        titleEn: "Platform Overview",
        titleZh: "平台概述",
        descEn: "GMCP architecture and capabilities",
        descZh: "GMCP 架构与能力介绍",
        tags: ["gmcp", "overview"],
        content: {
          titleEn: "GMCP Platform Overview",
          titleZh: "GMCP 平台概述",
          sections: [
            {
              headingEn: "What is GMCP?",
              headingZh: "什么是 GMCP?",
              bodyEn: "GMCP (Grid Multi-modal Cognition Platform) is the perception and cognition layer of Grid AutoPilot. It handles multi-source data ingestion, time-series analysis, computer vision, NLP, topology modeling, and knowledge graph construction.",
              bodyZh: "GMCP（电网多模态认知平台）是 Grid AutoPilot 的感知认知层。负责多源数据接入、时序分析、计算机视觉、自然语言处理、拓扑建模和知识图谱构建。",
            },
            {
              headingEn: "Core Services",
              headingZh: "核心服务",
              bodyEn: "GMCP consists of the following microservices:",
              bodyZh: "GMCP 包含以下微服务：",
              list: [
                { en: "data-ingestion: Multi-source data acquisition (SCADA, PMU, DMS)", zh: "data-ingestion: 多源数据采集（SCADA、PMU、DMS）" },
                { en: "time-series: Time-series analysis and anomaly detection", zh: "time-series: 时序分析与异常检测" },
                { en: "vision: Equipment recognition and defect detection", zh: "vision: 设备识别与缺陷检测" },
                { en: "nlp: Document parsing and text understanding", zh: "nlp: 文档解析与文本理解" },
                { en: "topology: Grid topology modeling with GNN", zh: "topology: 基于GNN的电网拓扑建模" },
                { en: "knowledge: Neo4j-based knowledge graph", zh: "knowledge: 基于Neo4j的知识图谱" },
                { en: "consistency: Model-reality consistency verification", zh: "consistency: 图实一致性校验" },
              ],
            },
          ],
        },
      },
      {
        id: "data-ingestion",
        titleEn: "Data Ingestion",
        titleZh: "数据接入",
        descEn: "Connect and ingest data from various sources",
        descZh: "连接并接入各类数据源",
        tags: ["data", "scada", "pmu"],
        content: {
          titleEn: "Data Ingestion Service",
          titleZh: "数据接入服务",
          sections: [
            {
              headingEn: "Supported Data Sources",
              headingZh: "支持的数据源",
              bodyEn: "The data ingestion service supports multiple data source types:",
              bodyZh: "数据接入服务支持多种数据源类型：",
              list: [
                { en: "SCADA: Real-time supervisory control data via OPC-UA", zh: "SCADA: 通过OPC-UA获取实时监控数据" },
                { en: "PMU: Phasor measurement unit data via IEEE C37.118", zh: "PMU: 通过IEEE C37.118获取相量测量数据" },
                { en: "DMS/EMS: Distribution/Energy management system data", zh: "DMS/EMS: 配电/能量管理系统数据" },
                { en: "Files: CSV, JSON, Protocol Buffers formats", zh: "文件: CSV、JSON、Protocol Buffers格式" },
              ],
            },
            {
              headingEn: "Configuration Example",
              headingZh: "配置示例",
              bodyEn: "Configure data sources in the YAML configuration file:",
              bodyZh: "在YAML配置文件中配置数据源：",
              code: "# config/data-sources.yaml\nsources:\n  - name: scada-main\n    type: scada\n    endpoint: tcp://scada.grid.local:4840\n    protocol: opc-ua\n    interval: 1s\n    tags:\n      - voltage\n      - current\n      - power\n\n  - name: pmu-station-1\n    type: pmu\n    endpoint: tcp://pmu1.grid.local:4712\n    protocol: c37.118\n    sample_rate: 50Hz",
            },
            {
              headingEn: "Using the Data Source Manager",
              headingZh: "使用数据源管理器",
              bodyEn: "Navigate to GMCP > Data Sources to manage your data connections. You can add, edit, test, and monitor data sources through the UI.",
              bodyZh: "导航至 GMCP > 数据源管理 来管理数据连接。可以通过界面添加、编辑、测试和监控数据源。",
            },
          ],
        },
      },
      {
        id: "time-series",
        titleEn: "Time Series Analysis",
        titleZh: "时序分析",
        descEn: "Analyze temporal patterns in grid data",
        descZh: "分析电网数据的时序模式",
        tags: ["timeseries", "anomaly"],
        content: {
          titleEn: "Time Series Analysis Service",
          titleZh: "时序分析服务",
          sections: [
            {
              headingEn: "Capabilities",
              headingZh: "功能介绍",
              bodyEn: "The time-series service provides advanced analysis of temporal grid data:",
              bodyZh: "时序服务提供先进的时序电网数据分析：",
              list: [
                { en: "Anomaly Detection: Identify unusual patterns using Temporal Transformer", zh: "异常检测: 使用 Temporal Transformer 识别异常模式" },
                { en: "Trend Analysis: Track long-term patterns and seasonality", zh: "趋势分析: 跟踪长期模式和季节性" },
                { en: "Forecasting: Predict future values using deep learning", zh: "预测: 使用深度学习预测未来值" },
                { en: "Feature Extraction: Extract meaningful features for downstream tasks", zh: "特征提取: 为下游任务提取有意义的特征" },
              ],
            },
            {
              headingEn: "Anomaly Detection API",
              headingZh: "异常检测 API",
              bodyEn: "Use the anomaly detection endpoint to analyze time-series data:",
              bodyZh: "使用异常检测端点分析时序数据：",
              code: 'POST /api/v1/gmcp/time-series/anomaly-detect\n{\n  "source": "scada-main",\n  "metric": "voltage",\n  "window": "1h",\n  "threshold": 0.95\n}\n\n# Response\n{\n  "anomalies": [\n    {\n      "timestamp": "2024-01-15T10:30:00Z",\n      "value": 245.8,\n      "score": 0.98,\n      "type": "spike"\n    }\n  ]\n}',
            },
          ],
        },
      },
      {
        id: "topology",
        titleEn: "Topology Modeling",
        titleZh: "拓扑建模",
        descEn: "Grid topology visualization and GNN analysis",
        descZh: "电网拓扑可视化与GNN分析",
        tags: ["topology", "gnn"],
        content: {
          titleEn: "Topology Modeling Service",
          titleZh: "拓扑建模服务",
          sections: [
            {
              headingEn: "GNN-based Topology Analysis",
              headingZh: "基于GNN的拓扑分析",
              bodyEn: "The topology service uses Graph Neural Networks (PyTorch Geometric) to model and analyze the power grid structure:",
              bodyZh: "拓扑服务使用图神经网络（PyTorch Geometric）建模和分析电网结构：",
              list: [
                { en: "Node Embedding: Generate vector representations of grid nodes", zh: "节点嵌入: 生成电网节点的向量表示" },
                { en: "Link Prediction: Predict potential connections or failures", zh: "链路预测: 预测潜在连接或故障" },
                { en: "Community Detection: Identify grid regions and clusters", zh: "社区检测: 识别电网区域和集群" },
                { en: "Path Analysis: Find optimal paths for power flow", zh: "路径分析: 找到最优潮流路径" },
              ],
            },
            {
              headingEn: "Visualization",
              headingZh: "可视化",
              bodyEn: "Navigate to GMCP > Topology to view interactive grid topology visualization. Use the controls to zoom, pan, and filter by voltage level or region.",
              bodyZh: "导航至 GMCP > 拓扑可视化 查看交互式电网拓扑。使用控件缩放、平移，并按电压等级或区域筛选。",
            },
          ],
        },
      },
      {
        id: "knowledge-graph",
        titleEn: "Knowledge Graph",
        titleZh: "知识图谱",
        descEn: "Neo4j-based power grid knowledge graph",
        descZh: "基于Neo4j的电网知识图谱",
        tags: ["knowledge", "neo4j"],
        content: {
          titleEn: "Knowledge Graph Service",
          titleZh: "知识图谱服务",
          sections: [
            {
              headingEn: "Graph Structure",
              headingZh: "图结构",
              bodyEn: "The knowledge graph stores entities and relationships of the power grid:",
              bodyZh: "知识图谱存储电网的实体和关系：",
              list: [
                { en: "Entities: Substations, transformers, buses, lines, generators", zh: "实体: 变电站、变压器、母线、线路、发电机" },
                { en: "Relationships: CONNECTS_TO, BELONGS_TO, SUPPLIES, PROTECTS", zh: "关系: 连接、隶属、供电、保护" },
                { en: "Properties: Voltage levels, capacity, location, status", zh: "属性: 电压等级、容量、位置、状态" },
              ],
            },
            {
              headingEn: "Cypher Query Examples",
              headingZh: "Cypher 查询示例",
              bodyEn: "Query the knowledge graph using Cypher:",
              bodyZh: "使用Cypher查询知识图谱：",
              code: "// Find all 220kV substations\nMATCH (s:Substation {voltage: 220})\nRETURN s.name, s.location\n\n// Find path between two substations\nMATCH path = shortestPath(\n  (a:Substation {name: 'SubA'})-[*]-(b:Substation {name: 'SubB'})\n)\nRETURN path\n\n// Find equipment connected to a transformer\nMATCH (t:Transformer {id: 'TR-001'})-[:CONNECTS_TO]-(e)\nRETURN e.type, e.name, e.status",
            },
          ],
        },
      },
    ],
  },
  {
    id: "isdp",
    titleEn: "ISDP Platform",
    titleZh: "ISDP 智能调度平台",
    icon: Cpu,
    color: "#A855F7",
    colorClass: "grid-isdp",
    items: [
      {
        id: "isdp-overview",
        titleEn: "Platform Overview",
        titleZh: "平台概述",
        descEn: "ISDP architecture and intelligent scheduling",
        descZh: "ISDP 架构与智能调度介绍",
        tags: ["isdp", "overview"],
        content: {
          titleEn: "ISDP Platform Overview",
          titleZh: "ISDP 平台概述",
          sections: [
            {
              headingEn: "What is ISDP?",
              headingZh: "什么是 ISDP?",
              bodyEn: "ISDP (Intelligent Scheduling Decision Platform) is the decision-making core of Grid AutoPilot. It leverages large language models and reinforcement learning to provide intelligent scheduling recommendations.",
              bodyZh: "ISDP（智能调度决策平台）是 Grid AutoPilot 的决策核心。利用大语言模型和强化学习提供智能调度建议。",
            },
            {
              headingEn: "Core Services",
              headingZh: "核心服务",
              bodyEn: "ISDP consists of the following microservices:",
              bodyZh: "ISDP 包含以下微服务：",
              list: [
                { en: "llm-engine: Qwen2.5-72B based scheduling assistant", zh: "llm-engine: 基于Qwen2.5-72B的调度助手" },
                { en: "retrieval: RAG-based knowledge retrieval", zh: "retrieval: 基于RAG的知识检索" },
                { en: "scheduling: Schedule planning and optimization", zh: "scheduling: 计划编排与优化" },
                { en: "risk-check: N-1 contingency analysis", zh: "risk-check: N-1风险校核" },
                { en: "ticket-gen: Work ticket generation", zh: "ticket-gen: 工作票据生成" },
                { en: "autopilot: Autonomous operation mode", zh: "autopilot: 自主巡航模式" },
              ],
            },
          ],
        },
      },
      {
        id: "llm-assistant",
        titleEn: "AI Assistant",
        titleZh: "AI 助手",
        descEn: "Interact with the scheduling AI assistant",
        descZh: "与调度AI助手交互",
        tags: ["ai", "chat", "llm"],
        content: {
          titleEn: "AI Assistant Usage Guide",
          titleZh: "AI助手使用指南",
          sections: [
            {
              headingEn: "Capabilities",
              headingZh: "功能介绍",
              bodyEn: "The AI assistant can help with various scheduling tasks:",
              bodyZh: "AI助手可以协助各种调度任务：",
              list: [
                { en: "Answer questions about grid status and operations", zh: "回答关于电网状态和运行的问题" },
                { en: "Generate scheduling plans based on requirements", zh: "根据需求生成调度计划" },
                { en: "Explain AI decisions with reasoning chains", zh: "通过推理链解释AI决策" },
                { en: "Assist with fault analysis and recommendations", zh: "协助故障分析和建议" },
                { en: "Search and retrieve relevant regulations", zh: "搜索和检索相关规程" },
              ],
            },
            {
              headingEn: "How to Use",
              headingZh: "使用方法",
              bodyEn: "Access the AI assistant through multiple entry points:",
              bodyZh: "通过多种入口访问AI助手：",
              list: [
                { en: "Press Cmd + / to open the chat sidebar from anywhere", zh: "按 Cmd + / 从任何位置打开对话侧边栏" },
                { en: "Navigate to ISDP > AI Assistant for full interface", zh: "导航至 ISDP > AI助手 使用完整界面" },
                { en: "Select text and click 'Ask AI' to query about selection", zh: "选中文本后点击'询问AI'查询选中内容" },
                { en: "Use the floating chat button in bottom-right corner", zh: "使用右下角的悬浮对话按钮" },
              ],
            },
            {
              headingEn: "Example Prompts",
              headingZh: "示例提问",
              bodyEn: "Try these prompts to get started:",
              bodyZh: "尝试以下提问开始：",
              code: '# Scheduling queries / 调度查询\n"分析当前电网负荷情况，是否需要调整发电计划？"\n"生成明天08:00-12:00的检修计划，涉及220kV母线"\n\n# Status queries / 状态查询\n"当前有哪些告警未处理？"\n"变电站A的主变运行状态如何？"\n\n# Regulation queries / 规程查询\n"查询主变压器检修的安全规程"\n"操作票填写有哪些注意事项？"',
            },
          ],
        },
      },
      {
        id: "scheduling",
        titleEn: "Scheduling Plans",
        titleZh: "调度计划",
        descEn: "Create and manage scheduling plans",
        descZh: "创建和管理调度计划",
        tags: ["scheduling", "plans"],
        content: {
          titleEn: "Scheduling Plan Management",
          titleZh: "调度计划管理",
          sections: [
            {
              headingEn: "Plan Types",
              headingZh: "计划类型",
              bodyEn: "The system supports various scheduling plan types:",
              bodyZh: "系统支持多种调度计划类型：",
              list: [
                { en: "Maintenance Plans: Equipment inspection and repair", zh: "检修计划: 设备检查和维修" },
                { en: "Switching Plans: Grid topology changes", zh: "倒闸计划: 电网拓扑变更" },
                { en: "Generation Plans: Power generation scheduling", zh: "发电计划: 发电调度" },
                { en: "Emergency Plans: Fault response procedures", zh: "应急计划: 故障响应程序" },
              ],
            },
            {
              headingEn: "Creating a Plan",
              headingZh: "创建计划",
              bodyEn: "Navigate to ISDP > Scheduling to create new plans. The AI assistant can help generate plans based on natural language requirements.",
              bodyZh: "导航至 ISDP > 调度计划 创建新计划。AI助手可以根据自然语言需求帮助生成计划。",
            },
          ],
        },
      },
      {
        id: "risk-assessment",
        titleEn: "Risk Assessment",
        titleZh: "风险评估",
        descEn: "N-1 contingency analysis and risk evaluation",
        descZh: "N-1风险分析与评估",
        tags: ["risk", "n-1"],
        content: {
          titleEn: "Risk Assessment Module",
          titleZh: "风险评估模块",
          sections: [
            {
              headingEn: "N-1 Contingency Analysis",
              headingZh: "N-1校核分析",
              bodyEn: "The risk assessment module performs N-1 contingency analysis to evaluate grid security:",
              bodyZh: "风险评估模块执行N-1校核分析评估电网安全：",
              list: [
                { en: "Simulates single element outages", zh: "模拟单元件故障" },
                { en: "Calculates power flow redistribution", zh: "计算潮流重分布" },
                { en: "Identifies overload and voltage violations", zh: "识别过载和电压越限" },
                { en: "Generates risk heat maps", zh: "生成风险热力图" },
              ],
            },
            {
              headingEn: "Risk Indicators",
              headingZh: "风险指标",
              bodyEn: "Key risk indicators displayed in the dashboard:",
              bodyZh: "控制台显示的关键风险指标：",
              list: [
                { en: "Line Loading Rate: Current load vs. capacity", zh: "线路负载率: 当前负荷与容量比" },
                { en: "Voltage Deviation: Deviation from nominal voltage", zh: "电压偏差: 与额定电压的偏差" },
                { en: "Security Margin: Distance to operating limits", zh: "安全裕度: 与运行极限的距离" },
                { en: "Overall Risk Score: Composite risk assessment", zh: "综合风险分数: 复合风险评估" },
              ],
            },
          ],
        },
      },
    ],
  },
  {
    id: "fcds",
    titleEn: "FCDS Platform",
    titleZh: "FCDS 故障处置系统",
    icon: Shield,
    color: "#F59E0B",
    colorClass: "grid-fcds",
    items: [
      {
        id: "fcds-overview",
        titleEn: "Platform Overview",
        titleZh: "平台概述",
        descEn: "FCDS architecture and fault handling",
        descZh: "FCDS 架构与故障处置介绍",
        tags: ["fcds", "overview"],
        content: {
          titleEn: "FCDS Platform Overview",
          titleZh: "FCDS 平台概述",
          sections: [
            {
              headingEn: "What is FCDS?",
              headingZh: "什么是 FCDS?",
              bodyEn: "FCDS (Fault Collaborative Decision System) handles real-time fault detection, diagnosis, and coordinated response across the power grid.",
              bodyZh: "FCDS（故障协同处置系统）处理电网的实时故障检测、诊断和协同响应。",
            },
            {
              headingEn: "Core Services",
              headingZh: "核心服务",
              bodyEn: "FCDS consists of the following microservices:",
              bodyZh: "FCDS 包含以下微服务：",
              list: [
                { en: "alarm-fusion: Real-time alarm aggregation with Flink CEP", zh: "alarm-fusion: 使用Flink CEP的实时告警汇聚" },
                { en: "situation: ST-GNN based situation awareness", zh: "situation: 基于ST-GNN的态势感知" },
                { en: "diagnosis: AI-powered fault localization", zh: "diagnosis: AI驱动的故障定位" },
                { en: "decision: MAPPO-based multi-agent decision", zh: "decision: 基于MAPPO的多智能体决策" },
                { en: "evaluation: Scheme evaluation and ranking", zh: "evaluation: 方案评估与排序" },
                { en: "explanation: Decision explanation generation", zh: "explanation: 决策解释生成" },
              ],
            },
          ],
        },
      },
      {
        id: "alarm-center",
        titleEn: "Alarm Center",
        titleZh: "告警中心",
        descEn: "Monitor and manage system alarms",
        descZh: "监控和管理系统告警",
        tags: ["alarm", "monitoring"],
        content: {
          titleEn: "Alarm Center Guide",
          titleZh: "告警中心指南",
          sections: [
            {
              headingEn: "Alarm Processing",
              headingZh: "告警处理",
              bodyEn: "The alarm center provides comprehensive alarm management:",
              bodyZh: "告警中心提供全面的告警管理：",
              list: [
                { en: "Real-time alarm display with severity indicators", zh: "带严重程度指示的实时告警显示" },
                { en: "Automatic alarm correlation and deduplication", zh: "自动告警关联和去重" },
                { en: "Root cause analysis suggestions", zh: "根因分析建议" },
                { en: "Alarm acknowledgment and resolution tracking", zh: "告警确认和处理跟踪" },
              ],
            },
            {
              headingEn: "Severity Levels",
              headingZh: "严重程度级别",
              bodyEn: "Alarms are categorized by severity:",
              bodyZh: "告警按严重程度分类：",
              list: [
                { en: "Critical (Red): Immediate action required, system at risk", zh: "紧急（红色）: 需要立即处理，系统有风险" },
                { en: "Major (Orange): Significant issue, prompt attention needed", zh: "严重（橙色）: 重大问题，需要及时关注" },
                { en: "Minor (Yellow): Notable condition, monitor closely", zh: "一般（黄色）: 需要注意，密切监控" },
                { en: "Warning (Blue): Informational, for awareness", zh: "警告（蓝色）: 信息性，供参考" },
              ],
            },
          ],
        },
      },
      {
        id: "fault-diagnosis",
        titleEn: "Fault Diagnosis",
        titleZh: "故障诊断",
        descEn: "AI-powered fault localization and analysis",
        descZh: "AI驱动的故障定位和分析",
        tags: ["diagnosis", "ai"],
        content: {
          titleEn: "Fault Diagnosis Module",
          titleZh: "故障诊断模块",
          sections: [
            {
              headingEn: "Diagnosis Process",
              headingZh: "诊断流程",
              bodyEn: "The fault diagnosis module follows a systematic process:",
              bodyZh: "故障诊断模块遵循系统化流程：",
              list: [
                { en: "1. Alarm correlation: Group related alarms", zh: "1. 告警关联: 分组相关告警" },
                { en: "2. Topology analysis: Identify affected area", zh: "2. 拓扑分析: 识别受影响区域" },
                { en: "3. Pattern matching: Compare with historical faults", zh: "3. 模式匹配: 与历史故障对比" },
                { en: "4. Root cause inference: AI-based causality analysis", zh: "4. 根因推断: 基于AI的因果分析" },
                { en: "5. Confidence scoring: Rank diagnosis hypotheses", zh: "5. 置信度评分: 对诊断假设排序" },
              ],
            },
            {
              headingEn: "Viewing Diagnosis Results",
              headingZh: "查看诊断结果",
              bodyEn: "Navigate to FCDS > Diagnosis to view fault analysis results, including affected equipment, probable causes, and recommended actions.",
              bodyZh: "导航至 FCDS > 故障诊断 查看故障分析结果，包括受影响设备、可能原因和建议措施。",
            },
          ],
        },
      },
      {
        id: "situation-awareness",
        titleEn: "Situation Awareness",
        titleZh: "态势感知",
        descEn: "Real-time grid situation monitoring",
        descZh: "实时电网态势监控",
        tags: ["situation", "monitoring"],
        content: {
          titleEn: "Situation Awareness Module",
          titleZh: "态势感知模块",
          sections: [
            {
              headingEn: "ST-GNN Prediction",
              headingZh: "ST-GNN 预测",
              bodyEn: "The situation awareness module uses Spatial-Temporal Graph Neural Networks to predict grid state evolution:",
              bodyZh: "态势感知模块使用时空图神经网络预测电网状态演变：",
              list: [
                { en: "Short-term load forecasting (15min - 4h)", zh: "短期负荷预测（15分钟 - 4小时）" },
                { en: "Fault propagation prediction", zh: "故障传播预测" },
                { en: "Risk zone identification", zh: "风险区域识别" },
                { en: "Cascading failure analysis", zh: "连锁故障分析" },
              ],
            },
            {
              headingEn: "Visualization",
              headingZh: "可视化",
              bodyEn: "The situation awareness dashboard provides geographic and schematic views of the grid with real-time overlays for load, risk, and predictions.",
              bodyZh: "态势感知控制台提供电网的地理和原理图视图，并实时叠加负荷、风险和预测信息。",
            },
          ],
        },
      },
      {
        id: "decision-making",
        titleEn: "Decision Making",
        titleZh: "处置决策",
        descEn: "MAPPO-based multi-agent decision system",
        descZh: "基于MAPPO的多智能体决策系统",
        tags: ["decision", "mappo"],
        content: {
          titleEn: "Decision Making Module",
          titleZh: "处置决策模块",
          sections: [
            {
              headingEn: "MAPPO Multi-Agent System",
              headingZh: "MAPPO 多智能体系统",
              bodyEn: "The decision module uses Multi-Agent PPO (Proximal Policy Optimization) for coordinated fault response:",
              bodyZh: "决策模块使用多智能体PPO（近端策略优化）进行协调故障响应：",
              list: [
                { en: "Multiple agents represent different control areas", zh: "多个智能体代表不同控制区域" },
                { en: "Cooperative learning for system-wide optimization", zh: "协作学习实现全局优化" },
                { en: "Real-time action recommendation", zh: "实时动作建议" },
                { en: "Constraint satisfaction (safety limits)", zh: "约束满足（安全限制）" },
              ],
            },
            {
              headingEn: "Decision Explanation",
              headingZh: "决策解释",
              bodyEn: "All AI decisions come with explanations including reasoning chains, contributing factors, and confidence levels. Navigate to FCDS > Decision Center to view and approve recommended actions.",
              bodyZh: "所有AI决策都附带解释，包括推理链、影响因素和置信度。导航至 FCDS > 处置决策 查看和审批建议措施。",
            },
          ],
        },
      },
    ],
  },
  {
    id: "api",
    titleEn: "API Reference",
    titleZh: "API 参考",
    icon: Code,
    color: "#F59E0B",
    colorClass: "grid-warning",
    items: [
      {
        id: "rest-api",
        titleEn: "REST API",
        titleZh: "REST API",
        descEn: "HTTP API endpoints and usage",
        descZh: "HTTP API 端点和使用方法",
        tags: ["api", "rest"],
        content: {
          titleEn: "REST API Reference",
          titleZh: "REST API 参考",
          sections: [
            {
              headingEn: "Base URL and Authentication",
              headingZh: "基础URL和认证",
              bodyEn: "All API requests require authentication via Bearer token:",
              bodyZh: "所有API请求需要通过Bearer token认证：",
              code: '# Base URL\nDevelopment: http://localhost:8000/api/v1\nProduction: https://api.grid-autopilot.com/v1\n\n# Authentication Header\nAuthorization: Bearer <your-api-token>\n\n# Get token\nPOST /api/v1/auth/token\n{\n  "username": "admin",\n  "password": "your-password"\n}',
            },
            {
              headingEn: "Common Endpoints",
              headingZh: "常用端点",
              bodyEn: "Key API endpoints by platform:",
              bodyZh: "按平台分类的关键API端点：",
              code: "# GMCP Endpoints\nGET  /api/v1/gmcp/data-sources        # List data sources\nPOST /api/v1/gmcp/time-series/query   # Query time-series data\nGET  /api/v1/gmcp/topology/graph      # Get topology graph\n\n# ISDP Endpoints\nPOST /api/v1/isdp/chat/completions    # Chat with AI\nGET  /api/v1/isdp/schedules           # List schedules\nPOST /api/v1/isdp/risk/analyze        # Run risk analysis\n\n# FCDS Endpoints\nGET  /api/v1/fcds/alarms              # List alarms\nPOST /api/v1/fcds/diagnosis/analyze   # Run diagnosis\nGET  /api/v1/fcds/situation/current   # Get current situation",
            },
          ],
        },
      },
      {
        id: "websocket-api",
        titleEn: "WebSocket API",
        titleZh: "WebSocket API",
        descEn: "Real-time data streaming",
        descZh: "实时数据流",
        tags: ["api", "websocket"],
        content: {
          titleEn: "WebSocket API Reference",
          titleZh: "WebSocket API 参考",
          sections: [
            {
              headingEn: "Connection",
              headingZh: "连接方式",
              bodyEn: "Connect to the WebSocket endpoint for real-time updates:",
              bodyZh: "连接WebSocket端点获取实时更新：",
              code: "// Connect to WebSocket\nconst ws = new WebSocket('wss://api.grid-autopilot.com/ws');\n\n// Authenticate\nws.send(JSON.stringify({\n  type: 'auth',\n  token: 'your-api-token'\n}));\n\n// Subscribe to topics\nws.send(JSON.stringify({\n  type: 'subscribe',\n  topics: ['alarms', 'metrics', 'chat']\n}));",
            },
            {
              headingEn: "Event Types",
              headingZh: "事件类型",
              bodyEn: "Available WebSocket event types:",
              bodyZh: "可用的WebSocket事件类型：",
              list: [
                { en: "alarm.new: New alarm triggered", zh: "alarm.new: 新告警触发" },
                { en: "alarm.cleared: Alarm resolved", zh: "alarm.cleared: 告警清除" },
                { en: "metric.update: Real-time metric update", zh: "metric.update: 实时指标更新" },
                { en: "chat.message: AI chat response", zh: "chat.message: AI对话响应" },
                { en: "task.status: Task status change", zh: "task.status: 任务状态变更" },
              ],
            },
          ],
        },
      },
    ],
  },
];

// ============================================
// AI Chat Message Interface
// ============================================

interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  timestamp: Date;
}

// ============================================
// Search Suggestion Interface
// ============================================

interface SearchSuggestion {
  item: DocItem;
  section: DocSection;
  matchType: "title" | "description" | "content" | "tag";
}

// ============================================
// Help Page Component
// ============================================

export function HelpPage() {
  const { language } = useAppStore();
  const { isMobile, isTablet } = useMobile();
  const [searchQuery, setSearchQuery] = useState("");
  const [selectedItem, setSelectedItem] = useState<DocItem | null>(null);
  const [expandedSections, setExpandedSections] = useState<string[]>(["quickstart", "gmcp", "isdp", "fcds"]);
  const [isSearchFocused, setIsSearchFocused] = useState(false);
  const [scrollProgress, setScrollProgress] = useState(0);

  // AI Chat State
  const [showAIChat, setShowAIChat] = useState(false);
  const [chatMessages, setChatMessages] = useState<ChatMessage[]>([]);
  const [chatInput, setChatInput] = useState("");
  const [isAITyping, setIsAITyping] = useState(false);
  const chatEndRef = useRef<HTMLDivElement>(null);
  const contentRef = useRef<HTMLDivElement>(null);
  const sidebarRef = useRef<HTMLDivElement>(null);

  const t = (en: string, zh: string) => (language === "zh" ? zh : en);

  // Track scroll progress
  useEffect(() => {
    const handleScroll = () => {
      if (contentRef.current) {
        const { scrollTop, scrollHeight, clientHeight } = contentRef.current;
        const progress = scrollTop / (scrollHeight - clientHeight);
        setScrollProgress(Math.min(Math.max(progress, 0), 1));
      }
    };

    const content = contentRef.current;
    if (content) {
      content.addEventListener("scroll", handleScroll);
      return () => content.removeEventListener("scroll", handleScroll);
    }
  }, [selectedItem]);

  // Auto-scroll chat
  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [chatMessages]);

  // Search suggestions with highlighting
  const searchSuggestions = useMemo<SearchSuggestion[]>(() => {
    if (!searchQuery.trim() || searchQuery.length < 2) return [];

    const query = searchQuery.toLowerCase();
    const suggestions: SearchSuggestion[] = [];

    docSections.forEach((section) => {
      section.items.forEach((item) => {
        // Check tags first (highest priority)
        if (item.tags?.some((tag) => tag.toLowerCase().includes(query))) {
          suggestions.push({ item, section, matchType: "tag" });
        }
        // Check title
        else if (
          item.titleEn.toLowerCase().includes(query) ||
          item.titleZh.includes(query)
        ) {
          suggestions.push({ item, section, matchType: "title" });
        }
        // Check description
        else if (
          item.descEn.toLowerCase().includes(query) ||
          item.descZh.includes(query)
        ) {
          suggestions.push({ item, section, matchType: "description" });
        }
        // Check content
        else if (
          item.content.sections.some(
            (s) =>
              s.headingEn.toLowerCase().includes(query) ||
              s.headingZh.includes(query) ||
              s.bodyEn.toLowerCase().includes(query) ||
              s.bodyZh.includes(query)
          )
        ) {
          suggestions.push({ item, section, matchType: "content" });
        }
      });
    });

    return suggestions.slice(0, 8);
  }, [searchQuery]);

  // Filter documentation based on search
  const filteredSections = useMemo(() => {
    if (!searchQuery.trim()) return docSections;

    const query = searchQuery.toLowerCase();
    return docSections
      .map((section) => ({
        ...section,
        items: section.items.filter(
          (item) =>
            item.titleEn.toLowerCase().includes(query) ||
            item.titleZh.includes(query) ||
            item.descEn.toLowerCase().includes(query) ||
            item.descZh.includes(query) ||
            item.tags?.some((tag) => tag.toLowerCase().includes(query)) ||
            item.content.sections.some(
              (s) =>
                s.headingEn.toLowerCase().includes(query) ||
                s.headingZh.includes(query) ||
                s.bodyEn.toLowerCase().includes(query) ||
                s.bodyZh.includes(query)
            )
        ),
      }))
      .filter((section) => section.items.length > 0);
  }, [searchQuery]);

  const toggleSection = useCallback((sectionId: string) => {
    setExpandedSections((prev) =>
      prev.includes(sectionId)
        ? prev.filter((id) => id !== sectionId)
        : [...prev, sectionId]
    );
  }, []);

  const handleSelectSuggestion = useCallback((suggestion: SearchSuggestion) => {
    setSelectedItem(suggestion.item);
    setSearchQuery("");
    setIsSearchFocused(false);
    // Expand the section containing the item
    if (!expandedSections.includes(suggestion.section.id)) {
      setExpandedSections((prev) => [...prev, suggestion.section.id]);
    }
  }, [expandedSections]);

  // Highlight search matches in text
  const highlightText = useCallback((text: string, query: string) => {
    if (!query.trim()) return text;
    const parts = text.split(new RegExp(`(${query})`, "gi"));
    return parts.map((part, i) =>
      part.toLowerCase() === query.toLowerCase() ? (
        <mark key={i} className="bg-grid-accent/30 text-grid-accent rounded px-0.5">
          {part}
        </mark>
      ) : (
        part
      )
    );
  }, []);

  // Handle AI chat send
  const handleSendMessage = async () => {
    if (!chatInput.trim()) return;

    const userMessage: ChatMessage = {
      id: Date.now().toString(),
      role: "user",
      content: chatInput,
      timestamp: new Date(),
    };

    setChatMessages((prev) => [...prev, userMessage]);
    setChatInput("");
    setIsAITyping(true);

    // Simulate AI response with context-aware answer
    setTimeout(() => {
      const query = chatInput.toLowerCase();
      let response = "";

      // Simple keyword-based response (in production, this would call the LLM API)
      if (query.includes("gmcp") || query.includes("数据") || query.includes("认知")) {
        response = language === "zh"
          ? "GMCP（电网多模态认知平台）是Grid AutoPilot的感知认知层，负责多源数据接入、时序分析、计算机视觉、自然语言处理、拓扑建模和知识图谱构建。主要服务包括：data-ingestion（数据接入）、time-series（时序分析）、vision（视觉识别）、nlp（文本理解）、topology（拓扑建模）、knowledge（知识图谱）等。"
          : "GMCP (Grid Multi-modal Cognition Platform) is the perception and cognition layer of Grid AutoPilot. It handles multi-source data ingestion, time-series analysis, computer vision, NLP, topology modeling, and knowledge graph construction.";
      } else if (query.includes("isdp") || query.includes("调度") || query.includes("ai助手")) {
        response = language === "zh"
          ? "ISDP（智能调度决策平台）是Grid AutoPilot的决策核心。利用Qwen2.5-72B大语言模型提供智能调度建议。您可以通过以下方式使用AI助手：1）按 Cmd+/ 打开对话侧边栏；2）导航至 ISDP > AI助手；3）选中文本后点击'询问AI'。AI助手可以回答电网状态问题、生成调度计划、解释决策等。"
          : "ISDP (Intelligent Scheduling Decision Platform) is the decision-making core powered by Qwen2.5-72B LLM. Access the AI assistant via: 1) Press Cmd+/ to open chat; 2) Navigate to ISDP > AI Assistant; 3) Select text and click 'Ask AI'.";
      } else if (query.includes("fcds") || query.includes("故障") || query.includes("告警")) {
        response = language === "zh"
          ? "FCDS（故障协同处置系统）处理电网的实时故障检测、诊断和协同响应。主要功能包括：告警汇聚（使用Flink CEP实时处理告警）、态势感知（基于ST-GNN的状态预测）、故障诊断（AI驱动的根因分析）、处置决策（MAPPO多智能体决策）。导航至 FCDS > 告警中心 可以查看和管理系统告警。"
          : "FCDS (Fault Collaborative Decision System) handles real-time fault detection, diagnosis, and coordinated response. Features include alarm fusion with Flink CEP, ST-GNN situation awareness, AI fault diagnosis, and MAPPO multi-agent decision making.";
      } else if (query.includes("api") || query.includes("接口")) {
        response = language === "zh"
          ? "Grid AutoPilot提供REST API和WebSocket API。REST API基础URL为 http://localhost:8000/api/v1（开发环境），所有请求需要在Header中携带 Authorization: Bearer <token>。WebSocket用于实时数据推送，支持告警、指标、对话等事件订阅。详细文档请查看 API参考 部分。"
          : "Grid AutoPilot provides REST API and WebSocket API. REST base URL is http://localhost:8000/api/v1 (dev). All requests require Authorization: Bearer <token> header. WebSocket supports real-time events for alarms, metrics, and chat.";
      } else if (query.includes("快捷键") || query.includes("shortcut")) {
        response = language === "zh"
          ? "常用快捷键：Cmd+K 打开命令面板，Cmd+B 切换侧边栏，Cmd+/ 打开AI对话，Cmd+, 打开设置，Esc 关闭弹窗。您可以在设置中查看完整的快捷键列表。"
          : "Keyboard shortcuts: Cmd+K for command palette, Cmd+B to toggle sidebar, Cmd+/ to open AI chat, Cmd+, for settings, Esc to close modals. View full list in Settings > Shortcuts.";
      } else {
        response = language === "zh"
          ? `关于"${chatInput}"的问题，Grid AutoPilot系统由三大平台组成：GMCP（数据认知）、ISDP（智能调度）、FCDS（故障处置）。请告诉我您想了解哪个方面的详细信息，或者您可以在左侧文档目录中浏览相关主题。`
          : `Regarding "${chatInput}": Grid AutoPilot consists of three platforms: GMCP (Data Cognition), ISDP (Smart Scheduling), and FCDS (Fault Handling). Please specify which aspect you'd like to learn about, or browse topics in the documentation sidebar.`;
      }

      const aiMessage: ChatMessage = {
        id: (Date.now() + 1).toString(),
        role: "assistant",
        content: response,
        timestamp: new Date(),
      };

      setChatMessages((prev) => [...prev, aiMessage]);
      setIsAITyping(false);
    }, 1000);
  };

  return (
    <div className="relative min-h-[calc(100vh-4rem)] p-6 overflow-hidden">
      {/* Animated Grid Background (Subtle) - disabled on mobile for performance */}
      {!isMobile && <AnimatedGrid opacity={0.015} animate={true} />}

      {/* Header with centered search */}
      <div className="relative z-10 mb-8">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="text-center mb-6"
        >
          {/* Icon Container with Glow */}
          <div className="inline-flex items-center justify-center gap-4 mb-4">
            <motion.div
              className="relative"
              animate={{ scale: [1, 1.02, 1] }}
              transition={{ duration: 3, repeat: Infinity, ease: "easeInOut" }}
            >
              <div className="absolute inset-0 bg-grid-accent/40 rounded-2xl blur-xl" />
              <div className="relative p-4 bg-gradient-to-br from-grid-accent/20 to-grid-accent/5 rounded-2xl border border-grid-accent/40 shadow-electric">
                <BookOpen className="w-8 h-8 text-grid-accent" />
              </div>
            </motion.div>
          </div>
          <h1 className="text-3xl font-display font-bold text-grid-text tracking-wide">
            {t("Help & Documentation", "帮助与文档")}
          </h1>
          <p className="text-grid-muted mt-2 max-w-xl mx-auto">
            {t(
              "Complete guide to Grid AutoPilot - Search docs or ask AI for help",
              "Grid AutoPilot 完整指南 - 搜索文档或向 AI 提问获取帮助"
            )}
          </p>
        </motion.div>

        {/* Centered Search Bar with Glow Effect */}
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.1 }}
          className="max-w-2xl mx-auto relative"
        >
          <div className="relative">
            {/* Search Glow Effect */}
            <motion.div
              className="absolute -inset-1 rounded-2xl bg-grid-accent/20 blur-lg"
              animate={{
                opacity: isSearchFocused ? 0.6 : 0,
                scale: isSearchFocused ? 1.02 : 1,
              }}
              transition={{ duration: 0.3 }}
            />

            <div className="relative">
              <Search className={`absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 transition-colors duration-200 ${isSearchFocused ? "text-grid-accent" : "text-grid-muted"}`} />
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                onFocus={() => setIsSearchFocused(true)}
                onBlur={() => setTimeout(() => setIsSearchFocused(false), 200)}
                placeholder={t("Search documentation...", "搜索文档...")}
                className={`
                  w-full pl-12 pr-24 py-4 bg-grid-panel/80 backdrop-blur-md
                  border rounded-2xl text-grid-text
                  placeholder:text-grid-muted focus:outline-none
                  transition-all duration-300
                  ${isSearchFocused
                    ? "border-grid-accent shadow-electric"
                    : "border-grid-border hover:border-grid-border-bright"
                  }
                `}
              />
              <div className="absolute right-4 top-1/2 -translate-y-1/2 flex items-center gap-2">
                <motion.button
                  onClick={() => setShowAIChat(true)}
                  className="flex items-center gap-1.5 px-3 py-1.5 bg-grid-accent/20 text-grid-accent rounded-lg text-sm font-medium border border-grid-accent/30 transition-all duration-200"
                  whileHover={{ scale: 1.05, backgroundColor: "rgba(0, 240, 255, 0.3)" }}
                  whileTap={{ scale: 0.95 }}
                >
                  <Sparkles className="w-4 h-4" />
                  {t("Ask AI", "问 AI")}
                </motion.button>
              </div>
            </div>

            {/* Search Suggestions Dropdown */}
            <AnimatePresence>
              {isSearchFocused && searchSuggestions.length > 0 && (
                <motion.div
                  initial={{ opacity: 0, y: -10, scale: 0.98 }}
                  animate={{ opacity: 1, y: 0, scale: 1 }}
                  exit={{ opacity: 0, y: -10, scale: 0.98 }}
                  transition={{ duration: 0.2 }}
                  className="absolute top-full left-0 right-0 mt-2 bg-grid-surface/95 backdrop-blur-lg border border-grid-border rounded-xl shadow-elevated overflow-hidden z-50"
                >
                  {searchSuggestions.map((suggestion, index) => (
                    <motion.button
                      key={`${suggestion.section.id}-${suggestion.item.id}`}
                      initial={{ opacity: 0, x: -10 }}
                      animate={{ opacity: 1, x: 0 }}
                      transition={{ delay: index * 0.03 }}
                      onClick={() => handleSelectSuggestion(suggestion)}
                      className="w-full flex items-center gap-3 px-4 py-3 text-left hover:bg-grid-panel/50 transition-colors border-b border-grid-border/30 last:border-b-0 group"
                    >
                      <div
                        className="p-2 rounded-lg transition-all duration-200 group-hover:scale-110"
                        style={{ backgroundColor: `${suggestion.section.color}20` }}
                      >
                        <suggestion.section.icon
                          className="w-4 h-4"
                          style={{ color: suggestion.section.color }}
                        />
                      </div>
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-2">
                          <span className="text-sm font-medium text-grid-text truncate">
                            {highlightText(t(suggestion.item.titleEn, suggestion.item.titleZh), searchQuery)}
                          </span>
                          {suggestion.matchType === "tag" && (
                            <span className="px-1.5 py-0.5 text-2xs bg-grid-accent/20 text-grid-accent rounded">
                              <Tag className="w-3 h-3 inline mr-0.5" />
                              tag
                            </span>
                          )}
                        </div>
                        <p className="text-xs text-grid-muted truncate">
                          {t(suggestion.section.titleEn, suggestion.section.titleZh)} / {highlightText(t(suggestion.item.descEn, suggestion.item.descZh), searchQuery)}
                        </p>
                      </div>
                      <ChevronRight className="w-4 h-4 text-grid-muted group-hover:text-grid-accent group-hover:translate-x-1 transition-all" />
                    </motion.button>
                  ))}
                </motion.div>
              )}
            </AnimatePresence>
          </div>
        </motion.div>
      </div>

      {/* Main Content */}
      <div className={`relative z-10 ${isMobile ? 'flex flex-col gap-4' : 'grid grid-cols-12 gap-6'}`}>
        {/* Sidebar Navigation */}
        <motion.div
          ref={sidebarRef}
          initial={{ opacity: 0, x: -20 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ delay: 0.2 }}
          className={`${isMobile ? 'w-full' : 'col-span-3'} relative`}
        >
          {/* Scroll Progress Indicator */}
          {selectedItem && (
            <motion.div
              className="absolute left-0 top-0 w-1 bg-grid-accent/30 rounded-full"
              style={{ height: "calc(100vh - 280px)" }}
            >
              <motion.div
                className="w-full bg-grid-accent rounded-full"
                style={{ height: `${scrollProgress * 100}%` }}
                initial={{ height: 0 }}
                animate={{ height: `${scrollProgress * 100}%` }}
              />
            </motion.div>
          )}

          <div className="space-y-2 max-h-[calc(100vh-280px)] overflow-y-auto pr-2 pl-3 custom-scrollbar">
            {filteredSections.map((section, sectionIndex) => {
              const Icon = section.icon;
              const isExpanded = expandedSections.includes(section.id);

              return (
                <motion.div
                  key={section.id}
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: sectionIndex * 0.05 }}
                  className="rounded-xl overflow-hidden"
                >
                  <motion.button
                    onClick={() => toggleSection(section.id)}
                    className={`
                      w-full flex items-center justify-between p-3
                      bg-grid-panel/60 backdrop-blur-sm border border-grid-border
                      hover:bg-grid-panel/80 hover:border-grid-border-bright
                      transition-all duration-200
                      ${isExpanded ? "rounded-t-xl border-b-0" : "rounded-xl"}
                    `}
                    whileHover={{ scale: 1.01 }}
                    whileTap={{ scale: 0.99 }}
                  >
                    <div className="flex items-center gap-2">
                      <motion.div
                        className="p-1.5 rounded-lg"
                        style={{ backgroundColor: `${section.color}20` }}
                        whileHover={{ scale: 1.1, boxShadow: `0 0 12px ${section.color}40` }}
                      >
                        <Icon className="w-4 h-4" style={{ color: section.color }} />
                      </motion.div>
                      <span className="text-sm font-semibold text-grid-text">
                        {t(section.titleEn, section.titleZh)}
                      </span>
                    </div>
                    <motion.div
                      animate={{ rotate: isExpanded ? 180 : 0 }}
                      transition={{ duration: 0.2, ease: "easeOut" }}
                    >
                      <ChevronDown className="w-4 h-4 text-grid-muted" />
                    </motion.div>
                  </motion.button>

                  <AnimatePresence>
                    {isExpanded && (
                      <motion.div
                        initial={{ height: 0, opacity: 0 }}
                        animate={{ height: "auto", opacity: 1 }}
                        exit={{ height: 0, opacity: 0 }}
                        transition={{ duration: 0.25, ease: "easeOut" }}
                        className="bg-grid-bg/50 backdrop-blur-sm border border-grid-border border-t-0 rounded-b-xl overflow-hidden"
                      >
                        {section.items.map((item, itemIndex) => {
                          const isSelected = selectedItem?.id === item.id;
                          return (
                            <motion.button
                              key={item.id}
                              initial={{ opacity: 0, x: -10 }}
                              animate={{ opacity: 1, x: 0 }}
                              transition={{ delay: itemIndex * 0.03 }}
                              onClick={() => setSelectedItem(item)}
                              className={`
                                w-full flex items-center gap-2 px-3 py-2.5 text-left
                                transition-all duration-200
                                border-b border-grid-border/20 last:border-b-0
                                ${isSelected
                                  ? "bg-grid-accent/10 border-l-2 border-l-grid-accent"
                                  : "hover:bg-grid-panel/30"
                                }
                              `}
                            >
                              <FileText className={`w-3.5 h-3.5 flex-shrink-0 transition-colors ${isSelected ? "text-grid-accent" : "text-grid-muted"}`} />
                              <span className={`text-sm truncate transition-colors ${isSelected ? "text-grid-accent font-medium" : "text-grid-text"}`}>
                                {t(item.titleEn, item.titleZh)}
                              </span>
                              {isSelected && (
                                <motion.div
                                  layoutId="activeIndicator"
                                  className="ml-auto w-1.5 h-1.5 rounded-full bg-grid-accent"
                                  initial={{ scale: 0 }}
                                  animate={{ scale: 1 }}
                                />
                              )}
                            </motion.button>
                          );
                        })}
                      </motion.div>
                    )}
                  </AnimatePresence>
                </motion.div>
              );
            })}
          </div>
        </motion.div>

        {/* Content Area */}
        <motion.div
          initial={{ opacity: 0, x: 20 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ delay: 0.3 }}
          className={isMobile ? 'w-full' : 'col-span-9'}
        >
          <div
            ref={contentRef}
            className="relative bg-grid-panel/40 backdrop-blur-md border border-grid-border rounded-2xl p-8 min-h-[calc(100vh-280px)] max-h-[calc(100vh-280px)] overflow-y-auto shadow-panel custom-scrollbar"
          >
            {/* Corner Decorations */}
            <div className="absolute top-0 left-0 w-8 h-8 border-t-2 border-l-2 border-grid-accent/30 rounded-tl-2xl" />
            <div className="absolute top-0 right-0 w-8 h-8 border-t-2 border-r-2 border-grid-accent/30 rounded-tr-2xl" />
            <div className="absolute bottom-0 left-0 w-8 h-8 border-b-2 border-l-2 border-grid-accent/30 rounded-bl-2xl" />
            <div className="absolute bottom-0 right-0 w-8 h-8 border-b-2 border-r-2 border-grid-accent/30 rounded-br-2xl" />

            <AnimatePresence mode="wait">
              {selectedItem ? (
                <motion.div
                  key={selectedItem.id}
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, y: -20 }}
                  transition={{ duration: 0.25 }}
                >
                  {/* Document Header */}
                  <div className="flex items-start justify-between mb-6">
                    <div>
                      <h2 className="text-2xl font-display font-bold text-grid-text mb-2 flex items-center gap-3">
                        <motion.div
                          className="p-2 rounded-lg bg-grid-accent/20"
                          animate={{ boxShadow: ["0 0 0 0 rgba(0, 240, 255, 0)", "0 0 20px 4px rgba(0, 240, 255, 0.3)", "0 0 0 0 rgba(0, 240, 255, 0)"] }}
                          transition={{ duration: 2, repeat: Infinity }}
                        >
                          <Lightbulb className="w-6 h-6 text-grid-accent" />
                        </motion.div>
                        {t(selectedItem.content.titleEn, selectedItem.content.titleZh)}
                      </h2>
                      <p className="text-grid-muted">
                        {t(selectedItem.descEn, selectedItem.descZh)}
                      </p>
                    </div>

                    {/* Tags */}
                    {selectedItem.tags && selectedItem.tags.length > 0 && (
                      <div className="flex items-center gap-2 flex-wrap justify-end">
                        {selectedItem.tags.map((tag) => (
                          <span
                            key={tag}
                            className="flex items-center gap-1 px-2 py-1 text-xs font-mono bg-grid-surface/80 text-grid-muted rounded-lg border border-grid-border"
                          >
                            <Hash className="w-3 h-3" />
                            {tag}
                          </span>
                        ))}
                      </div>
                    )}
                  </div>

                  {/* Document Content */}
                  {selectedItem.content.sections.map((section, index) => (
                    <motion.div
                      key={index}
                      initial={{ opacity: 0, y: 10 }}
                      animate={{ opacity: 1, y: 0 }}
                      transition={{ delay: index * 0.08 }}
                      className="mb-8"
                    >
                      <h3 className="text-lg font-semibold text-grid-text mb-3 flex items-center gap-2">
                        <ArrowRight className="w-4 h-4 text-grid-accent" />
                        {t(section.headingEn, section.headingZh)}
                      </h3>
                      <p className="text-grid-muted leading-relaxed mb-4">
                        {t(section.bodyEn, section.bodyZh)}
                      </p>

                      {/* List Items */}
                      {section.list && (
                        <ul className="space-y-2 mb-4">
                          {section.list.map((item, i) => (
                            <motion.li
                              key={i}
                              initial={{ opacity: 0, x: -10 }}
                              animate={{ opacity: 1, x: 0 }}
                              transition={{ delay: 0.1 + i * 0.05 }}
                              className="flex items-start gap-2 text-grid-muted group"
                            >
                              <ChevronRight className="w-4 h-4 text-grid-accent mt-0.5 flex-shrink-0 group-hover:translate-x-1 transition-transform" />
                              <span>{t(item.en, item.zh)}</span>
                            </motion.li>
                          ))}
                        </ul>
                      )}

                      {/* Code Block with Dark Theme */}
                      {section.code && (
                        <motion.div
                          initial={{ opacity: 0, scale: 0.98 }}
                          animate={{ opacity: 1, scale: 1 }}
                          transition={{ delay: 0.15 }}
                          className="relative rounded-xl overflow-hidden border border-grid-border bg-[#0d1117]"
                        >
                          {/* Code Header */}
                          <div className="absolute top-0 left-0 right-0 h-10 bg-[#161b22] flex items-center justify-between px-4 border-b border-grid-border/50">
                            <div className="flex items-center gap-2">
                              <div className="flex items-center gap-1.5">
                                <div className="w-3 h-3 rounded-full bg-[#ff5f56]" />
                                <div className="w-3 h-3 rounded-full bg-[#ffbd2e]" />
                                <div className="w-3 h-3 rounded-full bg-[#27c93f]" />
                              </div>
                              <span className="ml-3 text-xs text-grid-dim font-mono">code</span>
                            </div>
                            <button
                              className="text-xs text-grid-muted hover:text-grid-text transition-colors flex items-center gap-1"
                              onClick={() => navigator.clipboard.writeText(section.code || "")}
                            >
                              <ExternalLink className="w-3 h-3" />
                              copy
                            </button>
                          </div>
                          <pre className="p-4 pt-14 overflow-x-auto custom-scrollbar">
                            <code className="text-sm font-mono text-[#e6edf3] whitespace-pre leading-relaxed">
                              {section.code.split("\n").map((line, i) => (
                                <div key={i} className="flex">
                                  <span className="select-none text-grid-dim/50 w-8 flex-shrink-0 text-right pr-4">{i + 1}</span>
                                  <span className={
                                    line.startsWith("#") || line.startsWith("//")
                                      ? "text-[#8b949e]"
                                      : line.includes(":")
                                        ? "text-[#7ee787]"
                                        : "text-[#e6edf3]"
                                  }>
                                    {line}
                                  </span>
                                </div>
                              ))}
                            </code>
                          </pre>
                        </motion.div>
                      )}
                    </motion.div>
                  ))}

                  {/* Footer */}
                  <div className="mt-8 pt-6 border-t border-grid-border/30 flex items-center justify-between text-sm text-grid-dim">
                    <div className="flex items-center gap-4">
                      <span className="flex items-center gap-1">
                        <Clock className="w-4 h-4" />
                        {t("Last updated", "最后更新")}: 2024-01-15
                      </span>
                    </div>
                    <motion.button
                      onClick={() => setShowAIChat(true)}
                      className="flex items-center gap-2 px-3 py-1.5 bg-grid-accent/10 text-grid-accent rounded-lg border border-grid-accent/20 hover:bg-grid-accent/20 transition-colors"
                      whileHover={{ scale: 1.02 }}
                      whileTap={{ scale: 0.98 }}
                    >
                      <Sparkles className="w-4 h-4" />
                      {t("Ask about this topic", "关于此主题提问")}
                    </motion.button>
                  </div>
                </motion.div>
              ) : (
                <motion.div
                  key="welcome"
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  exit={{ opacity: 0 }}
                  className="flex flex-col items-center justify-center h-full text-center py-16"
                >
                  <motion.div
                    className="relative mb-6"
                    animate={{ y: [0, -8, 0] }}
                    transition={{ duration: 3, repeat: Infinity, ease: "easeInOut" }}
                  >
                    <div className="absolute inset-0 bg-grid-accent/30 rounded-full blur-2xl" />
                    <div className="relative w-20 h-20 bg-gradient-to-br from-grid-accent/30 to-transparent rounded-2xl border border-grid-accent/40 flex items-center justify-center shadow-electric">
                      <Book className="w-10 h-10 text-grid-accent" />
                    </div>
                  </motion.div>
                  <h3 className="text-xl font-display font-bold text-grid-text mb-2">
                    {t("Select a topic", "选择一个主题")}
                  </h3>
                  <p className="text-grid-muted max-w-md mb-6">
                    {t(
                      "Choose a documentation topic from the sidebar, or use the AI assistant to ask questions directly.",
                      "从侧边栏选择文档主题，或使用AI助手直接提问。"
                    )}
                  </p>

                  <motion.button
                    onClick={() => setShowAIChat(true)}
                    className="flex items-center gap-2 px-5 py-2.5 bg-grid-accent/20 text-grid-accent rounded-xl border border-grid-accent/30 hover:bg-grid-accent/30 transition-colors font-medium"
                    whileHover={{ scale: 1.05, boxShadow: "0 0 20px rgba(0, 240, 255, 0.3)" }}
                    whileTap={{ scale: 0.95 }}
                  >
                    <Sparkles className="w-5 h-5" />
                    {t("Ask AI Assistant", "询问 AI 助手")}
                  </motion.button>

                  {/* Quick Links */}
                  <div className="mt-8 grid grid-cols-2 gap-3 w-full max-w-md">
                    {docSections.slice(0, 4).map((section) => {
                      const Icon = section.icon;
                      return (
                        <motion.button
                          key={section.id}
                          onClick={() => {
                            if (!expandedSections.includes(section.id)) {
                              setExpandedSections((prev) => [...prev, section.id]);
                            }
                            setSelectedItem(section.items[0]);
                          }}
                          className="flex items-center gap-2 p-3 bg-grid-panel/50 rounded-xl border border-grid-border hover:border-grid-border-bright hover:bg-grid-panel transition-all text-left group"
                          whileHover={{ scale: 1.02, y: -2 }}
                          whileTap={{ scale: 0.98 }}
                        >
                          <div
                            className="p-2 rounded-lg transition-all group-hover:scale-110"
                            style={{ backgroundColor: `${section.color}20` }}
                          >
                            <Icon className="w-4 h-4" style={{ color: section.color }} />
                          </div>
                          <span className="text-sm font-medium text-grid-text">
                            {t(section.titleEn, section.titleZh)}
                          </span>
                        </motion.button>
                      );
                    })}
                  </div>
                </motion.div>
              )}
            </AnimatePresence>
          </div>
        </motion.div>
      </div>

      {/* AI Chat Panel */}
      <AnimatePresence>
        {showAIChat && (
          <>
            {/* Backdrop */}
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              className="fixed inset-0 bg-black/60 backdrop-blur-sm z-50"
              onClick={() => setShowAIChat(false)}
            />

            {/* Chat Panel */}
            <motion.div
              initial={{ opacity: 0, x: 100 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: 100 }}
              transition={{ type: "spring", damping: 25, stiffness: 300 }}
              className={`fixed right-0 top-0 h-screen ${isMobile ? 'w-full' : 'w-[480px]'} bg-grid-surface border-l border-grid-border z-50 flex flex-col shadow-elevated`}
            >
              {/* Chat Header */}
              <div className="flex items-center justify-between p-4 border-b border-grid-border bg-grid-panel/50">
                <div className="flex items-center gap-3">
                  <motion.div
                    className="p-2 bg-grid-accent/20 rounded-xl"
                    animate={{ boxShadow: ["0 0 0 0 rgba(0, 240, 255, 0)", "0 0 15px 3px rgba(0, 240, 255, 0.3)", "0 0 0 0 rgba(0, 240, 255, 0)"] }}
                    transition={{ duration: 2, repeat: Infinity }}
                  >
                    <Sparkles className="w-5 h-5 text-grid-accent" />
                  </motion.div>
                  <div>
                    <h3 className="font-semibold text-grid-text">
                      {t("Documentation Assistant", "文档助手")}
                    </h3>
                    <p className="text-xs text-grid-muted">
                      {t("Ask me anything about Grid AutoPilot", "关于Grid AutoPilot的任何问题")}
                    </p>
                  </div>
                </div>
                <motion.button
                  onClick={() => setShowAIChat(false)}
                  className="p-2 text-grid-muted hover:text-grid-text hover:bg-grid-panel rounded-lg transition-colors"
                  whileHover={{ scale: 1.1 }}
                  whileTap={{ scale: 0.9 }}
                >
                  <X className="w-5 h-5" />
                </motion.button>
              </div>

              {/* Chat Messages */}
              <div className="flex-1 overflow-y-auto p-4 space-y-4 custom-scrollbar">
                {chatMessages.length === 0 && (
                  <div className="text-center py-8">
                    <motion.div
                      className="w-16 h-16 mx-auto mb-4 rounded-2xl bg-grid-accent/10 border border-grid-accent/20 flex items-center justify-center"
                      animate={{ y: [0, -5, 0] }}
                      transition={{ duration: 2, repeat: Infinity }}
                    >
                      <Bot className="w-8 h-8 text-grid-accent/60" />
                    </motion.div>
                    <p className="text-grid-muted text-sm mb-4">
                      {t(
                        "Ask me about GMCP, ISDP, FCDS, API usage, or any other topic!",
                        "询问关于GMCP、ISDP、FCDS、API使用或其他任何主题！"
                      )}
                    </p>
                    <div className="space-y-2">
                      {[
                        { en: "What is GMCP?", zh: "什么是GMCP？" },
                        { en: "How to use the AI assistant?", zh: "如何使用AI助手？" },
                        { en: "How does fault diagnosis work?", zh: "故障诊断如何工作？" },
                      ].map((q, i) => (
                        <motion.button
                          key={i}
                          initial={{ opacity: 0, y: 10 }}
                          animate={{ opacity: 1, y: 0 }}
                          transition={{ delay: i * 0.1 }}
                          onClick={() => {
                            setChatInput(t(q.en, q.zh));
                          }}
                          className="block w-full text-left px-4 py-3 bg-grid-panel/50 rounded-xl text-sm text-grid-muted hover:text-grid-text hover:bg-grid-panel border border-grid-border/50 hover:border-grid-border transition-all"
                        >
                          <ChevronRight className="w-4 h-4 inline mr-2 text-grid-accent" />
                          {t(q.en, q.zh)}
                        </motion.button>
                      ))}
                    </div>
                  </div>
                )}

                {chatMessages.map((msg, index) => (
                  <motion.div
                    key={msg.id}
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: index * 0.05 }}
                    className={`flex gap-3 ${msg.role === "user" ? "flex-row-reverse" : ""}`}
                  >
                    <div className={`p-2 rounded-xl flex-shrink-0 ${msg.role === "user" ? "bg-grid-accent/20" : "bg-grid-panel border border-grid-border"}`}>
                      {msg.role === "user" ? (
                        <User className="w-4 h-4 text-grid-accent" />
                      ) : (
                        <Bot className="w-4 h-4 text-grid-text" />
                      )}
                    </div>
                    <div
                      className={`
                        max-w-[80%] px-4 py-3 rounded-2xl text-sm leading-relaxed
                        ${msg.role === "user"
                          ? "bg-grid-accent text-grid-bg rounded-tr-sm"
                          : "bg-grid-panel text-grid-text rounded-tl-sm border border-grid-border/50"
                        }
                      `}
                    >
                      {msg.content}
                    </div>
                  </motion.div>
                ))}

                {isAITyping && (
                  <motion.div
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    className="flex gap-3"
                  >
                    <div className="p-2 rounded-xl bg-grid-panel border border-grid-border">
                      <Bot className="w-4 h-4 text-grid-text" />
                    </div>
                    <div className="bg-grid-panel px-4 py-3 rounded-2xl rounded-tl-sm border border-grid-border/50">
                      <div className="flex items-center gap-1">
                        {[0, 1, 2].map((i) => (
                          <motion.span
                            key={i}
                            className="w-2 h-2 bg-grid-accent rounded-full"
                            animate={{ y: [0, -6, 0] }}
                            transition={{ duration: 0.6, repeat: Infinity, delay: i * 0.15 }}
                          />
                        ))}
                      </div>
                    </div>
                  </motion.div>
                )}

                <div ref={chatEndRef} />
              </div>

              {/* Chat Input */}
              <div className="p-4 border-t border-grid-border bg-grid-panel/30">
                <div className="relative">
                  <input
                    type="text"
                    value={chatInput}
                    onChange={(e) => setChatInput(e.target.value)}
                    onKeyDown={(e) => e.key === "Enter" && handleSendMessage()}
                    placeholder={t("Ask a question...", "输入问题...")}
                    className="
                      w-full pl-4 pr-12 py-3 bg-grid-surface border border-grid-border rounded-xl
                      text-grid-text placeholder:text-grid-muted
                      focus:outline-none focus:ring-2 focus:ring-grid-accent/50 focus:border-grid-accent
                      transition-all duration-200
                    "
                  />
                  <motion.button
                    onClick={handleSendMessage}
                    disabled={!chatInput.trim() || isAITyping}
                    className="
                      absolute right-2 top-1/2 -translate-y-1/2
                      p-2 bg-grid-accent text-grid-bg rounded-lg
                      hover:bg-grid-accent-bright transition-colors
                      disabled:opacity-50 disabled:cursor-not-allowed
                    "
                    whileHover={{ scale: 1.05 }}
                    whileTap={{ scale: 0.95 }}
                  >
                    <Send className="w-4 h-4" />
                  </motion.button>
                </div>
                <p className="text-xs text-grid-dim mt-2 text-center">
                  {t(
                    "AI responses are based on documentation. For complex issues, consult support.",
                    "AI回复基于文档内容。复杂问题请咨询技术支持。"
                  )}
                </p>
              </div>
            </motion.div>
          </>
        )}
      </AnimatePresence>

      {/* Custom Scrollbar Styles */}
      <style>{`
        .custom-scrollbar::-webkit-scrollbar {
          width: 6px;
          height: 6px;
        }
        .custom-scrollbar::-webkit-scrollbar-track {
          background: transparent;
        }
        .custom-scrollbar::-webkit-scrollbar-thumb {
          background: rgba(0, 240, 255, 0.2);
          border-radius: 3px;
        }
        .custom-scrollbar::-webkit-scrollbar-thumb:hover {
          background: rgba(0, 240, 255, 0.4);
        }
      `}</style>
    </div>
  );
}

export default HelpPage;
