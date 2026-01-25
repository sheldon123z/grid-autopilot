# Technical Design: Service Completion

## Context

项目审查发现以下问题需要解决：
- 3 个服务完全缺失 (human-ai, explanation, execution)
- 6 个 GMCP 服务缺少 requirements.txt
- 7 个 GMCP 服务缺少测试目录
- TODO.md 完成度与实际状态有 12-26% 差距

**约束条件：**
- 必须与现有服务架构模式保持一致
- 必须支持 Python 3.11+
- 必须集成现有的认证和遥测系统

## Goals / Non-Goals

**Goals:**
- 创建功能完整的 human-ai、explanation、execution 服务
- 统一所有服务的依赖管理
- 提升测试覆盖率到 80%+
- 确保文档准确性

**Non-Goals:**
- 不修改现有服务的核心逻辑
- 不进行大规模重构
- 不引入新的技术栈

## Decisions

### Decision 1: Human-AI 服务架构

**选择:** 事件驱动 + 内存存储（初始版本）

**原因:**
- 快速实现核心功能
- 后续可扩展到 PostgreSQL 持久化
- 与现有服务模式一致

**替代方案:**
- Kafka 事件总线（复杂度过高）
- 直接持久化（初始版本不需要）

### Decision 2: Explanation 服务设计

**选择:** 模板 + LLM 混合生成

**原因:**
- 模板保证关键信息完整性
- LLM 提供自然语言流畅性
- 可降级为纯模板模式

**替代方案:**
- 纯 LLM 生成（成本高、不可控）
- 纯模板（不够灵活）

### Decision 3: Execution 服务状态机

**选择:** 有限状态机 (FSM) 模式

```
PENDING → RUNNING → COMPLETED
           ↓           ↓
        PAUSED     FAILED
           ↓
        ROLLBACK
```

**原因:**
- 状态转换明确
- 易于测试和调试
- 支持回滚操作

### Decision 4: 依赖版本策略

**选择:** 最小版本约束 (>=)

**原因:**
- 允许安全更新
- 避免版本冲突
- 与现有服务一致

## Risks / Trade-offs

| 风险 | 缓解措施 |
|------|---------|
| 新服务可能与现有服务集成问题 | 使用相同的 shared/ 模块 |
| 测试补全可能发现隐藏 bug | 分阶段实施，优先核心功能 |
| 依赖版本冲突 | 使用 pip-tools 锁定版本 |

## Migration Plan

1. **Phase 1 (Day 1-3):** 创建 human-ai 服务
2. **Phase 2 (Day 4-6):** 创建 explanation + execution 服务
3. **Phase 3 (Day 7-8):** 补全 GMCP 依赖配置
4. **Phase 4 (Day 9-10):** 补全测试覆盖
5. **Phase 5 (Day 11):** 更新文档和验收

**回滚策略:** 每个 Phase 独立提交，可单独回滚

## Open Questions

1. human-ai 服务是否需要集成现有的通知系统？
2. explanation 服务的 LLM 调用是否需要缓存？
3. execution 服务的状态持久化优先级如何？

---

## 附录: 服务间依赖关系

```
                     ┌─────────────┐
                     │  autopilot  │
                     └──────┬──────┘
                            │
           ┌────────────────┼────────────────┐
           │                │                │
           ▼                ▼                ▼
    ┌──────────┐     ┌───────────┐    ┌───────────┐
    │ human-ai │     │ diagnosis │    │ decision  │
    └──────────┘     └─────┬─────┘    └─────┬─────┘
                           │                │
                           ▼                ▼
                    ┌────────────┐   ┌───────────┐
                    │explanation │   │ execution │
                    └────────────┘   └───────────┘
```
