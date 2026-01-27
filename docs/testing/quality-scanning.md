# Code Quality Scanning Guide

## Overview

Grid AutoPilot 项目使用分阶段代码质量扫描系统来检测和管理技术债务。系统支持：

- **分阶段执行**：按服务优先级分 5 个阶段
- **中断恢复**：扫描可随时中断，下次从断点继续
- **标准化报告**：JSON + Markdown 格式输出
- **CI 集成**：PR 质量门禁和定期扫描

## Quick Start

```bash
# 扫描 Phase 1 (核心服务)
./scripts/run_phase_scan.sh 1

# 快速扫描模式
./scripts/run_phase_scan.sh 1 --quick

# 从中断点继续
./scripts/run_phase_scan.sh 1 --resume

# 查看扫描进度
./scripts/run_phase_scan.sh --status

# 扫描所有阶段
./scripts/run_phase_scan.sh --all
```

## Phases

| Phase | Name | Services | Threshold |
|-------|------|----------|-----------|
| 1 | Core Path Services | isdp/chat, isdp/autopilot, shared/agent | 60 |
| 2 | Infrastructure Layer | shared/llm, shared/security, shared/auth, shared/models | 65 |
| 3 | GMCP Perception Layer | gmcp/digital-twin, gmcp/topology, gmcp/knowledge | 70 |
| 4 | ISDP Decision Layer | isdp/scheduling, isdp/retrieval, isdp/risk-check | 75 |
| 5 | FCDS Fault System | fcds/diagnosis, fcds/alarm-fusion, fcds/situation | 80 |

## Direct Scanner Usage

```bash
# 扫描特定路径
python scripts/debt_scan.py --paths services/isdp/chat

# 按阶段扫描
python scripts/debt_scan.py --phase 1

# 扫描特定服务
python scripts/debt_scan.py --service isdp-chat

# 生成报告
python scripts/debt_scan.py --paths services/ --report --output-dir .debt/reports

# JSON 输出
python scripts/debt_scan.py --paths shared/ --json > report.json
```

## Configuration

阶段配置文件：`configs/quality/phases.yaml`

```yaml
phases:
  1:
    name: "Core Path Services"
    services:
      - path: "services/isdp/chat"
        name: "isdp-chat"
        priority: "P0"
    thresholds:
      health_score: 60
      max_critical: 0
      max_high: 20
```

## Health Score

健康分数计算公式：

```
Health Score = 100 - (weighted_debt_sum / 2)

Weights:
- CRITICAL: 10 points
- HIGH: 5 points
- MEDIUM: 2 points
- LOW: 1 point
- INFO: 0.5 points
```

## Report Locations

- **阶段报告**: `.debt/phases/phase{N}/`
- **服务报告**: `.debt/phases/phase{N}/{service}/`
- **进度文件**: `.debt/progress.json`
- **通用报告**: `.debt/reports/`

## CI/CD Integration

### PR Quality Gate

PR 触发时自动扫描变更的服务：
- Critical issues > 0 → 阻止合并
- 自动添加评论显示扫描结果

### Scheduled Scans

每周日 UTC 00:00 自动执行完整扫描。

### Manual Trigger

在 GitHub Actions 中手动触发，可选择：
- 扫描模式 (full/quick)
- 特定阶段 (1-5/all)
- 是否创建修复 PR

## Troubleshooting

### 扫描中断后如何继续？

```bash
./scripts/run_phase_scan.sh <phase> --resume
```

### 如何查看当前进度？

```bash
./scripts/run_phase_scan.sh --status
# 或查看 .debt/progress.json
```

### 如何重置扫描？

```bash
rm .debt/progress.json
./scripts/run_phase_scan.sh <phase>
```

## Related Files

- `scripts/run_phase_scan.sh` - 阶段扫描主脚本
- `scripts/debt_scan.py` - 债务扫描 CLI
- `configs/quality/phases.yaml` - 阶段配置
- `shared/debt/` - 扫描核心模块
- `.github/workflows/tech-debt.yml` - CI 工作流
