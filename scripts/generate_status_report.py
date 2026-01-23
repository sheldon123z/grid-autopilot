#!/usr/bin/env python3
"""
Generate comprehensive API implementation status report
"""

import json
from pathlib import Path
from collections import defaultdict
from datetime import datetime


def load_data():
    """Load all analysis data"""
    script_dir = Path(__file__).parent

    with open(script_dir / "backend_endpoints.json", "r") as f:
        backend = json.load(f)

    with open(script_dir / "frontend_api_analysis.json", "r") as f:
        frontend = json.load(f)

    with open(script_dir / "api_comparison_report.json", "r") as f:
        comparison = json.load(f)

    return backend, frontend, comparison


def categorize_implementation_status():
    """Categorize API implementation status"""
    backend_data, frontend_data, comparison = load_data()

    status = {
        "implemented": [],
        "planned_with_mock": [],
        "planned_without_mock": [],
        "inconsistent": [],
        "unused_backend": [],
    }

    # Map service names to categories
    service_implemented = {
        "user-management": True,
        "isdp": {
            "chat": True,
            "llm": True,
            "agent": True,
            "scheduling": False,
            "retrieval": False,
            "risk": False,
            "ticket": False,
        },
        "model-forge": True,
        "gmcp": {
            "data-ingestion": False,
            "time-series": False,
            "topology": False,
            "knowledge": False,
            "consistency": False,
            "digital-twin": False,
        },
        "fcds": {
            "alarm-fusion": False,
            "diagnosis": False,
            "situation": False,
            "decision": False,
        },
    }

    # Analyze each service
    for service_name, service_data in backend_data.get("services", {}).items():
        if service_name == "isdp":
            # ISDP has multiple sub-services
            for endpoint in service_data.get("endpoints", []):
                path = endpoint.get("full_path", "")
                if "/llm/" in path:
                    status["implemented"].append(
                        {
                            "service": "ISDP LLM Engine",
                            "service_key": "isdpLLM",
                            "endpoint": endpoint,
                            "status": "✅ Implemented",
                            "has_mock": False,
                        }
                    )
                elif "/chat/" in path or "/sessions/" in path:
                    status["implemented"].append(
                        {
                            "service": "ISDP Chat Service",
                            "service_key": "isdpChat",
                            "endpoint": endpoint,
                            "status": "✅ Implemented",
                            "has_mock": False,
                        }
                    )
                elif "/agent/" in path or "/files/" in path:
                    status["implemented"].append(
                        {
                            "service": "ISDP Agent Service",
                            "service_key": "isdpAgent",
                            "endpoint": endpoint,
                            "status": "✅ Implemented",
                            "has_mock": False,
                        }
                    )
                else:
                    status["planned_with_mock"].append(
                        {
                            "service": f"ISDP ({path.split('/')[2]})",
                            "service_key": f"isdp{path.split('/')[2].capitalize()}",
                            "endpoint": endpoint,
                            "status": "📋 Planned (with Mock)",
                            "has_mock": True,
                        }
                    )
        elif service_name == "model-forge":
            for endpoint in service_data.get("endpoints", []):
                status["implemented"].append(
                    {
                        "service": "Model Forge",
                        "service_key": "modelForge",
                        "endpoint": endpoint,
                        "status": "✅ Implemented",
                        "has_mock": False,
                    }
                )
        elif service_name == "user-management":
            for endpoint in service_data.get("endpoints", []):
                status["implemented"].append(
                    {
                        "service": "User Management",
                        "service_key": "userManagement",
                        "endpoint": endpoint,
                        "status": "✅ Implemented",
                        "has_mock": False,
                    }
                )
        else:
            # GMCP and FCDS services - all planned with mock
            for endpoint in service_data.get("endpoints", []):
                service_key = service_name.replace("-", "")
                status["planned_with_mock"].append(
                    {
                        "service": service_name.capitalize().replace("-", " "),
                        "service_key": service_key,
                        "endpoint": endpoint,
                        "status": "📋 Planned (with Mock)",
                        "has_mock": True,
                    }
                )

    # Add unused backend endpoints
    for issue in comparison.get("unused_backend_endpoints", []):
        status["unused_backend"].append(
            {
                "service": issue.get("service", ""),
                "method": issue.get("method", ""),
                "path": issue.get("path", ""),
                "function": issue.get("function", ""),
                "file": issue.get("file", ""),
            }
        )

    return status


def generate_statistics(status):
    """Generate implementation statistics"""
    stats = {
        "summary": {
            "total_services": 0,
            "implemented_services": 0,
            "planned_services": 0,
            "total_endpoints": 0,
            "implemented_endpoints": 0,
            "planned_endpoints": 0,
        },
        "by_service": defaultdict(
            lambda: {
                "implemented": 0,
                "planned": 0,
                "total": 0,
                "has_mock": True,
            }
        ),
    }

    # Implemented
    for item in status["implemented"]:
        key = item["service_key"]
        stats["by_service"][key]["implemented"] += 1
        stats["by_service"][key]["total"] += 1
        stats["by_service"][key]["has_mock"] = False
        stats["summary"]["implemented_endpoints"] += 1
        stats["summary"]["total_endpoints"] += 1

    # Planned with mock
    for item in status["planned_with_mock"]:
        key = item["service_key"]
        stats["by_service"][key]["planned"] += 1
        stats["by_service"][key]["total"] += 1
        stats["by_service"][key]["has_mock"] = True
        stats["summary"]["planned_endpoints"] += 1
        stats["summary"]["total_endpoints"] += 1

    # Calculate service counts
    unique_services = set()
    for key in stats["by_service"]:
        unique_services.add(key)
        if stats["by_service"][key]["implemented"] > 0:
            stats["summary"]["implemented_services"] += 1
        elif stats["by_service"][key]["planned"] > 0:
            stats["summary"]["planned_services"] += 1

    stats["summary"]["total_services"] = len(unique_services)

    return stats


def generate_markdown_report(status, stats):
    """Generate markdown report"""
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    report = f"""# 前后端API实现状态报告

生成时间：{now}

---

## 📊 总体统计

### 服务统计
- **总服务数**: {stats["summary"]["total_services"]}
- **已实现服务**: {stats["summary"]["implemented_services"]} ✅
- **已规划服务**: {stats["summary"]["planned_services"]} 📋

### 端点统计
- **总端点数**: {stats["summary"]["total_endpoints"]}
- **已实现端点**: {stats["summary"]["implemented_endpoints"]} ✅
- **规划中端点**: {stats["summary"]["planned_endpoints"]} 📋
- **未使用后端端点**: {len(status["unused_backend"])}

### 实现率
- **服务实现率**: {stats["summary"]["implemented_services"] / stats["summary"]["total_services"] * 100:.1f}%
- **端点实现率**: {stats["summary"]["implemented_endpoints"] / stats["summary"]["total_endpoints"] * 100:.1f}%

---

## ✅ 已实现的服务

### 1. User Management (用户管理服务)
- **状态**: ✅ 已实现
- **端点数**: {stats["by_service"]["userManagement"]["implemented"]}
- **说明**: 完整的用户、角色、权限、组织和审计管理功能

### 2. ISDP LLM Engine (LLM引擎)
- **状态**: ✅ 已实现
- **端点数**: {stats["by_service"]["isdpLLM"]["implemented"]}
- **说明**: 多Provider支持（Ollama、vLLM、OpenAI等），模型管理，模板功能

### 3. ISDP Chat Service (聊天服务)
- **状态**: ✅ 已实现
- **端点数**: {stats["by_service"]["isdpChat"]["implemented"]}
- **说明**: 会话管理、消息管理、文件上传

### 4. ISDP Agent Service (Agent服务)
- **状态**: ✅ 已实现
- **端点数**: {stats["by_service"]["isdpAgent"]["implemented"]}
- **说明**: Agent执行管理、会话管理、事件流

### 5. Model Forge (3D模型生成)
- **状态**: ✅ 已实现
- **端点数**: {stats["by_service"]["modelForge"]["implemented"]}
- **说明**: 3D模型生成和渲染服务

---

## 📋 已规划服务（带Mock数据）

以下服务为预留接口，已创建完整的Mock数据支持前端开发和测试：

### GMCP平台服务

#### 1. Data Ingestion (数据接入)
- **状态**: 📋 规划中（有Mock）
- **端点数**: {stats["by_service"].get("gmcpdataingestion", {}).get("planned", 0)}
- **Mock数据**: 包含SCADA、PMU、OMS等数据源
- **说明**: 多源异构数据接入服务

#### 2. Time Series (时序分析)
- **状态**: 📋 规划中（有Mock）
- **端点数**: {stats["by_service"].get("gmcpTimeseries", {}).get("planned", 0)}
- **Mock数据**: 包含时序分析、异常检测、特征提取
- **说明**: 电网量测数据时序特征分析与异常检测

#### 3. Topology (拓扑建模)
- **状态**: 📋 规划中（有Mock）
- **端点数**: {stats["by_service"].get("gmcpTopology", {}).get("planned", 0)}
- **Mock数据**: 包含变电站、线路、开关等拓扑节点和边
- **说明**: 电网拓扑动态建模与分析

#### 4. Knowledge Graph (知识图谱)
- **状态**: 📋 规划中（有Mock）
- **端点数**: {stats["by_service"].get("gmcpKnowledge", {}).get("planned", 0)}
- **Mock数据**: 包含实体、关系、本体等知识图谱元素
- **说明**: 电网知识图谱管理

#### 5. Consistency Check (一致性校验)
- **状态**: 📋 规划中（有Mock）
- **端点数**: {stats["by_service"].get("gmcpConsistency", {}).get("planned", 0)}
- **Mock数据**: 包含拓扑与状态一致性检查结果
- **说明**: 图实一致性校验服务

#### 6. Digital Twin (数字孪生)
- **状态**: 📋 规划中（有Mock）
- **端点数**: {stats["by_service"].get("gmcpDigitaltwin", {}).get("planned", 0)}
- **说明**: 电网数字孪生可视化与仿真

### ISDP平台服务

#### 7. Scheduling (调度计划)
- **状态**: 📋 规划中（有Mock）
- **端点数**: {stats["by_service"].get("isdpScheduling", {}).get("planned", 0)}
- **Mock数据**: 包含调度计划、操作、约束等
- **说明**: 调度计划智能编排与安全校核

#### 8. Retrieval/RAG (知识检索)
- **状态**: 📋 规划中（有Mock）
- **端点数**: {stats["by_service"].get("isdpRetrieval", {}).get("planned", 0)}
- **Mock数据**: 包含搜索结果、RAG响应等
- **说明**: 基于向量数据库的知识检索与增强

#### 9. Risk Check (风险校核)
- **状态**: 📋 规划中（有Mock）
- **端点数**: {stats["by_service"].get("isdpRisk", {}).get("planned", 0)}
- **Mock数据**: 包含潮流计算、预想事故、风险评估等
- **说明**: 调度方案风险评估与安全校核

#### 10. Ticket Generation (票据生成)
- **状态**: 📋 规划中（有Mock）
- **端点数**: {stats["by_service"].get("isdpTicket", {}).get("planned", 0)}
- **Mock数据**: 包含工作票、倒闸操作票模板和生成
- **说明**: 智能操作票生成与校核

### FCDS平台服务

#### 11. Alarm Fusion (告警融合)
- **状态**: 📋 规划中（有Mock）
- **端点数**: {stats["by_service"].get("fcdsAlarmfusion", {}).get("planned", 0)}
- **Mock数据**: 包含告警、告警分组、CEP模式等
- **说明**: 多源告警汇聚与关联分析

#### 12. Diagnosis (故障诊断)
- **状态**: 📋 规划中（有Mock）
- **端点数**: {stats["by_service"].get("fcdsDiagnosis", {}).get("planned", 0)}
- **Mock数据**: 包含故障诊断、定位、统计等
- **说明**: 神经符号融合的故障诊断

#### 13. Situation Awareness (情况感知)
- **状态**: 📋 规划中（有Mock）
- **端点数**: {stats["by_service"].get("fcdsSituation", {}).get("planned", 0)}
- **Mock数据**: 包含态势评估、预测等
- **说明**: 电网运行态势评估与预测

#### 14. Decision (决策支持)
- **状态**: 📋 规划中（有Mock）
- **端点数**: {stats["by_service"].get("fcdsDecision", {}).get("planned", 0)}
- **Mock数据**: 包含决策方案、解释等
- **说明**: 故障处置方案生成与可解释性

---

## 📝 Mock数据说明

### Mock数据特性
- ✅ **真实场景**: Mock数据基于真实电网业务场景设计
- ✅ **完整结构**: 包含完整的响应结构和字段
- ✅ **分页支持**: 支持分页查询返回正确格式的数据
- ✅ **错误处理**: 包含正常和异常场景的Mock响应
- ✅ **状态一致性**: 数据之间保持逻辑一致性

### Mock数据文件位置
- `frontend/src/config/mockData.ts` - Mock数据定义
- `frontend/src/config/serviceStatus.ts` - 服务状态配置
- `frontend/src/core/http/serviceAwareClient.ts` - 服务感知HTTP客户端

### Mock数据使用方式

#### 1. 自动降级
当调用未实现服务时，客户端自动返回Mock数据：

```typescript
// 前端代码无需修改
const sources = await dataIngestionApi.getSources();
// 服务未实现时，自动返回Mock数据
```

#### 2. 显式Mock
可以显式指定使用Mock数据：

```typescript
import {{ getMockResponse }} from '@/config/mockData';

const mockData = getMockResponse('dataIngestion', 'getSources');
```

#### 3. 分页Mock
支持分页查询：

```typescript
import {{ getPaginatedMockData }} from '@/config/mockData';

const result = await getPaginatedMockData(
  'alarm',
  'getAggregated',
  1,  // page
  20  // pageSize
);
```

---

## 🔍 未使用的后端端点

以下后端端点未被前端调用（{len(status["unused_backend"])}个）：

"""

    # Add unused endpoints (first 10)
    for i, item in enumerate(status["unused_backend"][:10]):
        report += f"{i + 1}. `{item['method']} {item['path']}`\n"
        report += f"   - Service: {item['service']}\n"
        report += f"   - Function: {item['function']}\n"
        report += f"   - File: {item['file']}\n\n"

    if len(status["unused_backend"]) > 10:
        report += f"... 还有 {len(status['unused_backend']) - 10} 个\n\n"

    report += f"""
---

## 📋 各服务详细端点清单

### User Management
- ✅ 已实现 {stats["by_service"]["userManagement"]["implemented"]} 个端点
- 包括：用户CRUD、角色管理、权限管理、组织管理、审计日志

### ISDP Chat
- ✅ 已实现 {stats["by_service"]["isdpChat"]["implemented"]} 个端点
- 包括：会话管理、消息管理、文件上传

### ISDP LLM
- ✅ 已实现 {stats["by_service"]["isdpLLM"]["implemented"]} 个端点
- 包括：Provider管理、模型管理、聊天补全、Ollama集成

### ISDP Agent
- ✅ 已实现 {stats["by_service"]["isdpAgent"]["implemented"]} 个端点
- 包括：Agent执行、会话管理、事件流

### Model Forge
- ✅ 已实现 {stats["by_service"]["modelForge"]["implemented"]} 个端点
- 包括：3D模型生成、任务管理

### GMCP Services (Planned)
- 📋 Data Ingestion: {stats["by_service"].get("gmcpdataingestion", {}).get("planned", 0)} 个端点
- 📋 Time Series: {stats["by_service"].get("gmcpTimeseries", {}).get("planned", 0)} 个端点
- 📋 Topology: {stats["by_service"].get("gmcpTopology", {}).get("planned", 0)} 个端点
- 📋 Knowledge Graph: {stats["by_service"].get("gmcpKnowledge", {}).get("planned", 0)} 个端点
- 📋 Consistency Check: {stats["by_service"].get("gmcpConsistency", {}).get("planned", 0)} 个端点
- 📋 Digital Twin: {stats["by_service"].get("gmcpDigitaltwin", {}).get("planned", 0)} 个端点

### ISDP Services (Planned)
- 📋 Scheduling: {stats["by_service"].get("isdpScheduling", {}).get("planned", 0)} 个端点
- 📋 Retrieval/RAG: {stats["by_service"].get("isdpRetrieval", {}).get("planned", 0)} 个端点
- 📋 Risk Check: {stats["by_service"].get("isdpRisk", {}).get("planned", 0)} 个端点
- 📋 Ticket Generation: {stats["by_service"].get("isdpTicket", {}).get("planned", 0)} 个端点

### FCDS Services (Planned)
- 📋 Alarm Fusion: {stats["by_service"].get("fcdsAlarmfusion", {}).get("planned", 0)} 个端点
- 📋 Diagnosis: {stats["by_service"].get("fcdsDiagnosis", {}).get("planned", 0)} 个端点
- 📋 Situation Awareness: {stats["by_service"].get("fcdsSituation", {}).get("planned", 0)} 个端点
- 📋 Decision: {stats["by_service"].get("fcdsDecision", {}).get("planned", 0)} 个端点

---

## 🎯 下一步行动建议

### 优先级P0 - 关键功能
1. ✅ 已完成：用户管理系统
2. ✅ 已完成：LLM引擎
3. ✅ 已完成：聊天服务

### 优先级P1 - 核心功能（建议按以下顺序实现）
1. GMCP Data Ingestion - 数据是基础
2. ISDP Scheduling - 核心业务
3. FCDS Alarm Fusion - 故障处理入口
4. ISDP Risk Check - 安全保障

### 优先级P2 - 增强功能
1. GMCP Time Series
2. GMCP Topology
3. ISDP Retrieval/RAG
4. FCDS Diagnosis

### 优先级P3 - 高级功能
1. GMCP Knowledge Graph
2. GMCP Consistency Check
3. GMCP Digital Twin
4. ISDP Ticket Generation
5. FCDS Situation Awareness
6. FCDS Decision

---

## 📄 相关文档

- API对比分析：`scripts/api_comparison_report.json`
- 后端端点清单：`scripts/backend_endpoints.json`
- 前端API分析：`scripts/frontend_api_analysis.json`
- 修复计划：`scripts/api_fix_detailed_plan.json`

---

*报告生成工具：scripts/generate_status_report.py*
*最后更新：{now}*
"""

    return report


if __name__ == "__main__":
    status = categorize_implementation_status()
    stats = generate_statistics(status)
    report = generate_markdown_report(status, stats)

    # Save report
    output_file = Path(__file__).parent / "api_implementation_status_report.md"
    with open(output_file, "w", encoding="utf-8") as f:
        f.write(report)

    print(f"\n✅ 报告已生成：{output_file}")
    print(f"\n📊 统计摘要：")
    print(f"  总服务数：{stats['summary']['total_services']}")
    print(f"  已实现：{stats['summary']['implemented_services']} ✅")
    print(f"  已规划：{stats['summary']['planned_services']} 📋")
    print(f"  端点总数：{stats['summary']['total_endpoints']}")
    print(f"  已实现端点：{stats['summary']['implemented_endpoints']} ✅")
    print(f"  规划中端点：{stats['summary']['planned_endpoints']} 📋")
    print(f"  未使用端点：{len(status['unused_backend'])}")
