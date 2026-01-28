# Design: Phased Code Quality Scanning System

## Context

Grid AutoPilot 项目包含 446 个 Python 文件，130K+ 行代码，分布在 3 个主要平台（ISDP、GMCP、FCDS）和 21+ 微服务中。现有 `shared/debt/` 模块提供了技术债务检测能力，但缺乏：
- 分阶段执行和中断恢复
- 服务级别的配置和报告
- 进度追踪

## Goals / Non-Goals

### Goals
- 可复用的分阶段扫描模板
- 支持中断恢复的扫描执行
- 标准化的报告格式和聚合
- CI 集成和质量门禁

### Non-Goals
- 不修改现有 `shared/debt/` 核心逻辑
- 不引入新的扫描工具（复用现有 radon, ruff, vulture）
- 不实现实时 UI 仪表盘

## Decisions

### 1. 阶段配置使用 YAML 文件

**决定**: 使用 `configs/quality/phases.yaml` 存储阶段配置

**原因**: YAML 可读性好，易于编辑，支持复杂结构

```yaml
# configs/quality/phases.yaml
phases:
  1:
    name: "Core Path Services"
    services:
      - path: "services/isdp/chat"
        name: "isdp-chat"
        priority: "P0"
      - path: "services/isdp/autopilot"
        name: "isdp-autopilot"
        priority: "P0"
    thresholds:
      health_score: 60
      max_critical: 0
      max_high: 20
```

### 2. 进度追踪使用 JSON 文件

**决定**: 使用 `.debt/progress.json` 追踪扫描进度

**原因**: JSON 易于程序读写，支持状态恢复

```json
{
  "current_phase": 1,
  "completed_services": ["services/isdp/chat"],
  "pending_services": ["services/isdp/autopilot", "shared/agent"],
  "last_scan_time": "2024-01-23T10:30:00Z",
  "results": {
    "services/isdp/chat": {
      "health_score": 72,
      "issues": { "critical": 0, "high": 15 }
    }
  }
}
```

### 3. 扫描脚本使用 Bash + Python 混合

**决定**:
- `run_phase_scan.sh` 负责阶段编排和服务循环
- `debt_scan.py` 负责具体扫描逻辑

**原因**: Bash 适合编排，Python 适合复杂逻辑

### 4. 报告格式标准化

**决定**: 采用统一 JSON Schema，同时生成 Markdown 摘要

**Schema 核心字段**:
```json
{
  "metadata": { "scan_id", "timestamp", "phase", "service" },
  "summary": { "health_score", "items_by_severity", "items_by_category" },
  "items": [{ "file", "line", "severity", "category", "message" }]
}
```

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     CLI Layer                                │
│  scripts/run_phase_scan.sh    scripts/debt_scan.py          │
└─────────────────┬───────────────────────┬───────────────────┘
                  │                       │
┌─────────────────▼───────────────────────▼───────────────────┐
│                   Configuration Layer                        │
│  configs/quality/phases.yaml    .debt/progress.json          │
└─────────────────┬───────────────────────────────────────────┘
                  │
┌─────────────────▼───────────────────────────────────────────┐
│                   Detection Layer                            │
│  shared/debt/detection/scanner.py                            │
│  ├── complexity.py (radon)                                   │
│  ├── smell.py (ruff, vulture)                               │
│  ├── dependency.py (pip-audit)                              │
│  └── todo.py                                                │
└─────────────────┬───────────────────────────────────────────┘
                  │
┌─────────────────▼───────────────────────────────────────────┐
│                   Reporting Layer                            │
│  shared/debt/reporter.py                                     │
│  └── output: .debt/reports/{phase}/{service}/               │
└─────────────────────────────────────────────────────────────┘
```

## File Changes

| 文件 | 变更类型 | 说明 |
|------|----------|------|
| `scripts/run_phase_scan.sh` | 新增 | 阶段扫描主脚本 |
| `scripts/debt_scan.py` | 修改 | 添加 --phase, --service 参数 |
| `configs/quality/phases.yaml` | 新增 | 阶段配置 |
| `shared/debt/reporter.py` | 修改 | 添加阶段报告生成 |
| `.github/workflows/tech-debt.yml` | 修改 | 添加矩阵扫描 |

## Risks / Trade-offs

| 风险 | 缓解措施 |
|------|----------|
| YAML 配置可能与代码不同步 | CI 验证配置中的路径存在 |
| 大规模扫描可能超时 | 分服务并行执行，支持中断恢复 |
| 报告文件可能过大 | 配置 .gitignore 排除，仅保留最新快照 |

## Migration Plan

1. **Phase 0**: 创建基础设施（配置目录、脚本框架）
2. **Phase 1-5**: 逐阶段执行扫描，边扫描边修复
3. **Integration**: 集成到 CI，建立质量门禁

## Open Questions

- [ ] 是否需要 Web UI 查看扫描报告？（暂定否）
- [ ] 扫描报告保留多长时间？（建议最近 4 周）
- [ ] 是否需要 Slack/邮件通知？（可后续增加）
