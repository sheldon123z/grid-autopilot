# 规格: 文档与代码同步

## MODIFIED Requirements

### Requirement: CLAUDE.md 服务清单准确性

CLAUDE.md 中的服务清单必须与实际代码库 100% 匹配。

#### Scenario: FCDS 服务数量修正

- **WHEN** 查看 CLAUDE.md 的 FCDS 服务列表
- **THEN** 列出 6 个服务（alarm-fusion, situation, diagnosis, decision, explanation, execution）
- **AND** 不包含不存在的 "evaluation" 服务

#### Scenario: autopilot 架构澄清

- **WHEN** 查看 CLAUDE.md 的 autopilot 描述
- **THEN** 明确说明 autopilot 是通过 chat 服务（8112 端口）暴露的库模块
- **AND** 可选：创建独立的 autopilot main.py 使其成为独立服务

#### Scenario: 端口分配无冲突

- **WHEN** 查看 CLAUDE.md 的端口分配表
- **THEN** chat 服务和 human-ai 服务有明确不同的端口
- **AND** 无两个服务共用同一端口

### Requirement: TODO.md 状态同步

TODO.md 必须反映当前实际的任务完成状态。

#### Scenario: 导入修复状态更新

- **WHEN** 完成导入路径修复后
- **THEN** TODO.md 中相应任务标记为 `[x]` 已完成
- **AND** 版本号和日期更新
