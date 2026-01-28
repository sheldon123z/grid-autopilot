## ADDED Requirements

### Requirement: Phased Code Quality Scanning

系统 SHALL 提供分阶段代码质量扫描能力，支持以下功能：
- 按阶段执行服务扫描（Phase 1-5）
- 支持中断和恢复
- 生成标准化报告

#### Scenario: Execute single phase scan
- **WHEN** 用户执行 `./scripts/run_phase_scan.sh 1`
- **THEN** 系统扫描 Phase 1 中定义的所有服务
- **AND** 生成阶段报告到 `.debt/phases/phase1/`

#### Scenario: Resume interrupted scan
- **WHEN** 扫描中断后用户执行 `./scripts/run_phase_scan.sh 1 --resume`
- **THEN** 系统从 `.debt/progress.json` 读取进度
- **AND** 从上次中断点继续扫描

#### Scenario: Generate phase report
- **WHEN** 阶段扫描完成
- **THEN** 生成 JSON 格式详细报告
- **AND** 生成 Markdown 格式摘要报告
- **AND** 报告包含健康分数和问题分类

### Requirement: Service-level Scanning Configuration

系统 SHALL 通过配置文件定义服务级别的扫描规则。

#### Scenario: Load phase configuration
- **WHEN** 扫描脚本启动
- **THEN** 从 `configs/quality/phases.yaml` 加载阶段配置
- **AND** 配置包含服务路径、优先级和阈值

#### Scenario: Validate service thresholds
- **WHEN** 服务扫描完成
- **THEN** 对比健康分数与阈值
- **AND** 输出通过/失败状态

### Requirement: Quality Report Standardization

系统 SHALL 使用标准化格式生成扫描报告。

#### Scenario: Generate JSON report
- **WHEN** 服务扫描完成
- **THEN** 生成符合 JSON Schema 的报告
- **AND** 包含 metadata、summary、items 三个顶级字段

#### Scenario: Aggregate phase reports
- **WHEN** 阶段所有服务扫描完成
- **THEN** 聚合所有服务报告生成阶段总结
- **AND** 计算阶段平均健康分数

### Requirement: CI Integration for Quality Gates

系统 SHALL 在 CI 中实现代码质量门禁。

#### Scenario: PR triggers affected service scan
- **WHEN** PR 提交且修改了服务代码
- **THEN** CI 自动扫描受影响的服务
- **AND** Critical 问题数 > 0 时阻止合并

#### Scenario: Matrix service scanning
- **WHEN** tech-debt workflow 触发
- **THEN** 并行扫描多个服务（使用 GitHub Actions matrix）
- **AND** 结果聚合到 GitHub Summary

### Requirement: Health Score Calculation

系统 SHALL 使用加权公式计算代码健康分数。

#### Scenario: Calculate service health score
- **WHEN** 服务扫描完成
- **THEN** 使用公式 `100 - (weighted_debt_sum / 2)` 计算健康分
- **AND** 权重为 CRITICAL=10, HIGH=5, MEDIUM=2, LOW=1, INFO=0.5

#### Scenario: Track health score trend
- **WHEN** 新扫描完成且存在历史记录
- **THEN** 对比前次扫描结果
- **AND** 输出趋势（improving/stable/degrading）
