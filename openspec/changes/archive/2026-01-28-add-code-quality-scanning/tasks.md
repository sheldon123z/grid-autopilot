# Tasks: Code Quality Scanning System

## 0. 基础设施准备

- [x] 0.1 创建配置目录结构 `configs/quality/`
- [x] 0.2 创建阶段配置文件 `configs/quality/phases.yaml`
- [x] 0.3 创建扫描报告目录 `.debt/reports/`, `.debt/phases/`
- [x] 0.4 更新 `.gitignore` 排除扫描报告目录

## 1. 阶段扫描脚本

- [x] 1.1 创建 `scripts/run_phase_scan.sh` 主脚本
- [x] 1.2 实现阶段服务映射（Phase 1-5）
- [x] 1.3 添加进度追踪文件 `.debt/progress.json`
- [x] 1.4 实现断点恢复功能（读取 progress.json）
- [x] 1.5 添加命令行参数解析（--phase, --resume, --quick）

## 2. 债务扫描器增强

- [x] 2.1 `scripts/debt_scan.py` 添加 `--phase` 参数
- [x] 2.2 添加 `--service` 参数支持单服务扫描
- [x] 2.3 实现阶段配置文件读取
- [x] 2.4 添加扫描进度写入 progress.json

## 3. 报告生成器增强

- [x] 3.1 `shared/debt/reporter.py` 添加阶段报告模板
- [x] 3.2 实现服务级别报告聚合
- [x] 3.3 添加 Markdown 阶段总结生成
- [x] 3.4 添加健康分数趋势对比
- [x] 3.5 实现 JSON Schema 标准化输出

## 4. Phase 1 扫描执行：核心路径服务

- [x] 4.1 扫描 `services/isdp/chat/` (17K 行) - Health: 47.5
- [x] 4.2 扫描 `services/isdp/autopilot/` (12K 行)
- [x] 4.3 扫描 `shared/agent/` (11K 行)
- [x] 4.4 生成 Phase 1 阶段报告 - **Health: 49.3, High: 242, Total: 3454**
- [x] 4.5 分类整理 Critical/High 问题 - 修复 E741, F401, E402, I 规则问题

## 5. Phase 2 扫描执行：基础设施层

- [x] 5.1 扫描 `shared/llm/` (6K 行)
- [x] 5.2 扫描 `shared/security/` (3K 行) - 修复 E741 变量名问题
- [x] 5.3 扫描 `shared/auth/` (1K 行)
- [x] 5.4 扫描 `shared/models/` (1K 行)
- [x] 5.5 生成 Phase 2 阶段报告 - **Health: 68.0, High: 47, Total: 1403**

## 6. Phase 3 扫描执行：GMCP 感知层

- [x] 6.1 扫描 `services/gmcp/digital_twin/` (8K 行) - 修复 E741 变量名问题
- [x] 6.2 扫描 `services/gmcp/topology/` (3K 行)
- [x] 6.3 扫描 `services/gmcp/knowledge/` (4K 行)
- [x] 6.4 扫描 `services/gmcp/consistency/` (1K 行)
- [x] 6.5 生成 Phase 3 阶段报告 - **Health: 46.2, High: 106, Total: 1258**

## 7. Phase 4 扫描执行：ISDP 决策层

- [x] 7.1 扫描 `services/isdp/scheduling/` (7K 行)
- [x] 7.2 扫描 `services/isdp/retrieval/` (4K 行)
- [x] 7.3 扫描 `services/isdp/risk_check/` (5K 行) - 修复 E741 变量名问题
- [x] 7.4 扫描 `services/isdp/ticket_gen/` (5K 行)
- [x] 7.5 扫描 `services/isdp/llm_engine/` (5K 行)
- [x] 7.6 生成 Phase 4 阶段报告 - **Health: 47.9, High: 173, Total: 2128**

## 8. Phase 5 扫描执行：FCDS 故障系统

- [x] 8.1 扫描 `services/fcds/diagnosis/` (3K 行)
- [x] 8.2 扫描 `services/fcds/alarm_fusion/` (4K 行)
- [x] 8.3 扫描 `services/fcds/situation/` (6K 行)
- [x] 8.4 扫描 `services/fcds/decision/` (6K 行)
- [x] 8.5 生成 Phase 5 阶段报告 - **Health: 50.4, High: 205, Total: 2652**

## 9. CI/CD 集成

- [x] 9.1 更新 `.github/workflows/tech-debt.yml` 添加矩阵扫描
- [x] 9.2 添加 PR 质量门禁（变更服务自动扫描）
- [x] 9.3 添加周报生成 workflow
- [x] 9.4 配置扫描结果上传到 GitHub Summary

## 10. 文档与验收

- [x] 10.1 更新 README 添加扫描使用说明
- [x] 10.2 创建 `docs/quality-scanning.md` 详细文档
- [x] 10.3 验证全流程：单阶段扫描 → 中断 → 恢复
- [x] 10.4 验证 CI 集成：PR 触发 → 报告生成
- [x] 10.5 生成最终全项目质量报告

## 11. 代码修复记录

### 已修复问题

1. **E741 (Ambiguous variable name)**: 14 处
   - `shared/security/audit.py`: `l` → `log`
   - `services/isdp/chat/services/memory_manager.py`: `l` → `log`
   - `services/gmcp/digital_twin/clients/risk_check_client.py`: `l` → `lf`
   - `services/gmcp/digital_twin/services/network_builder.py`: `l` → `line`
   - `services/gmcp/digital_twin/services/pandapower_solver.py`: `l` → `lr` (6处)
   - `services/isdp/autopilot/plugins/review.py`: `l` → `lesson`
   - `services/isdp/risk_check/contingency_analysis.py`: `l` → `line`
   - `services/isdp/risk_check/power_flow.py`: `l` → `lr` (3处)
   - `services/isdp/risk_check/risk_evaluator.py`: `l` → `ln` (2处)

2. **F401 (Unused imports)**: 185+ 处自动修复

3. **E402 (Import not at top)**: 多处自动修复

4. **I (isort)**: 导入排序自动修复

### 扫描器优化

1. **SmellScanner**: 添加 per-file-ignores 支持，排除测试文件的 S101
2. **RUFF_SEVERITY_MAP**: 优化严重度映射，区分风格问题和真正的错误
3. **_calculate_health_score()**: 重新设计健康分数计算公式，基于平均严重度

### 扫描结果汇总 (2026-01-23)

| Phase | Name | Health | High | Total |
|-------|------|--------|------|-------|
| 1 | Core Path | 49.3 | 242 | 3454 |
| 2 | Infrastructure | 68.0 | 47 | 1403 |
| 3 | GMCP | 46.2 | 106 | 1258 |
| 4 | ISDP Decision | 47.9 | 173 | 2128 |
| 5 | FCDS | 50.4 | 205 | 2652 |
