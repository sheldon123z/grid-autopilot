# 设计: 微服务架构完善

## Context

Grid AutoPilot 项目包含 23 个微服务（GMCP 8个 + ISDP 8个 + FCDS 6个），在快速迭代开发过程中积累了一些技术债务和不一致性。本次改进旨在标准化代码模式，提高可维护性。

## Goals / Non-Goals

### Goals

1. **所有服务可启动** - 修复导入问题，确保每个服务都能成功导入
2. **文档准确性** - CLAUDE.md 与实际代码保持同步
3. **代码一致性** - 统一配置模式、导入模式
4. **依赖完整性** - 每个服务都有 requirements.txt

### Non-Goals

1. **增加测试覆盖率** - 本次不增加新测试（后续任务）
2. **功能增强** - 不添加新功能
3. **性能优化** - 不进行性能调优
4. **重构架构** - 保持现有架构，仅修复问题

## Decisions

### Decision 1: 导入修复策略

**方案选择**: 在子模块中使用绝对导入，依赖 main.py 的 sys.path 设置

**理由**:
- 已有的修复模式（alarm-fusion, situation）验证有效
- 最小化代码变更
- 保持与现有模式一致

**实施方式**:
```python
# 子模块 (如 monitor.py) 修改前:
from .models import ExecutionRecord

# 子模块 修改后:
from models import ExecutionRecord
```

### Decision 2: 配置命名统一

**方案选择**: 统一使用 `ServiceConfig` + `get_config()`

**理由**:
- 这是 21/23 服务使用的模式
- 符合项目约定
- 便于新开发者理解

**影响范围**:
- `gmcp/knowledge/config.py`
- `gmcp/data-ingestion/config.py`

### Decision 3: 端口冲突解决

**方案选择**: human-ai 保持 8112，chat 服务视为 human-ai 的扩展

**理由**:
- chat 服务实际上是 autopilot 库的 API 封装
- 可以将 chat 路由合并到 human-ai 服务
- 或者在文档中明确 chat 是 human-ai 的组成部分

**替代方案**: 为 chat 分配新端口 8113

### Decision 4: autopilot 架构决策

**方案选择**: 保持 autopilot 作为库模块，通过 chat/human-ai 服务暴露

**理由**:
- 最小化变更
- autopilot 核心逻辑复杂，作为库更灵活
- 符合微服务最佳实践（单一职责）

**文档更新**:
- CLAUDE.md 中说明 autopilot 不是独立服务
- 或将 "autopilot" 行从服务表中移除，添加说明

## Implementation Order

1. **导入修复** (P0) - 先确保服务能启动
2. **文档更新** (P0) - 同步修复状态
3. **配置统一** (P1) - 标准化命名
4. **依赖补充** (P1) - 添加缺失的 requirements.txt

## Rollback Plan

如果任何修改导致服务无法启动：
1. 使用 git 回滚具体文件
2. 单独测试每个变更
3. 逐步应用确认无问题的修改
