# Change: 补全缺失服务并完善项目基础设施

## Why

项目审查发现三个关键服务缺失（human-ai、explanation、execution），多个现有服务缺少依赖配置和测试覆盖。TODO.md 中声明的完成度与实际状态存在 12-26% 的差距。需要系统性补全以达到生产就绪状态。

## What Changes

### 新增服务 (P0 - 严重缺失)
- **BREAKING**: 添加 `services/isdp/human_ai/` - 人机协同服务（反馈收集、审批流程、任务升级）
- **BREAKING**: 添加 `services/fcds/explanation/` - 方案解释服务（推理链可视化、风险分析）
- **BREAKING**: 添加 `services/fcds/execution/` - 执行监控服务（状态跟踪、回滚机制）

### 依赖配置补全 (P1)
- 为 6 个 GMCP 服务添加 `requirements.txt`
- 统一依赖版本管理

### 测试覆盖补全 (P1)
- 为 7 个 GMCP 服务添加 `tests/` 目录
- 每个服务至少 3 个基础测试用例

### 文档更新 (P2)
- 更新 `TODO.md` 反映实际完成状态
- 更新 `CLAUDE.md` 添加新服务描述

## Impact

- Affected specs: `backend-services`, `service-infrastructure` (新增)
- Affected code:
  - `services/isdp/human_ai/` (新增)
  - `services/fcds/explanation/` (新增)
  - `services/fcds/execution/` (新增)
  - `services/gmcp/*/requirements.txt` (新增)
  - `services/gmcp/*/tests/` (新增)
  - `TODO.md`, `CLAUDE.md` (更新)

## Success Criteria

1. 所有新服务通过健康检查
2. 所有服务有 `requirements.txt`
3. 单元测试覆盖率 >= 80%
4. TODO.md 与实际状态一致
