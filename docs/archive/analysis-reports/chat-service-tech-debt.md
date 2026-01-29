# ISDP Chat Service - Technical Debt Tracking

**Service**: isdp-chat
**Review Date**: 2026-01-28
**Last Updated**: 2026-01-28
**Status**: Active Tracking

---

## Executive Summary

Chat 服务的全面安全审查识别出多个安全漏洞和代码质量问题。本文档跟踪所有识别的技术债务项及其修复状态。

### Key Metrics

- **已修复 P0 问题**: 4/4 (100%) ✅
- **已修复 P1 问题**: 3/8 (38%)
- **总体风险评级**: 低 (从中降低)

---

## 🚨 P0 - Critical Issues (已修复/进行中)

### P0-1: CORS 通配符配置 ✅ 已修复

**文件**: `services/isdp/chat/main.py:183-197`

**问题**: 使用 `allow_origins=["*"]` 与 `allow_credentials=True` 组合是安全漏洞

**修复**: 改为从环境变量读取显式允许的源列表
```python
_cors_origins = os.environ.get(
    "CORS_ALLOWED_ORIGINS",
    "http://localhost:3000,http://localhost:5173,..."
).split(",")
```

**OWASP Reference**: A05:2021 - Security Misconfiguration

---

### P0-2: 用户 ID 欺骗 (IDOR) ✅ 已修复

**文件**: `services/isdp/chat/api/v1/agent_routes.py`

**问题**: 从请求体获取 user_id 允许攻击者伪造身份

**修复**: 使用 JWT 令牌中的 `current_user.user_id`
```python
# SECURITY FIX (P0-2): Use current_user.user_id instead of request.user_id
user_id = current_user.user_id
```

**OWASP Reference**: A01:2021 - Broken Access Control

---

### P0-3: 同步/异步死锁 ✅ 已修复

**文件**: `services/isdp/chat/api/v1/agent_routes.py`

**问题**: 在 FastAPI 异步路由中调用同步方法 `ensure_can_start()` 导致死锁

**修复**: 使用异步方法 `ensure_can_start_async()`
```python
# FIX (P0-3): Use async method to avoid sync/async deadlock
if isinstance(execution_store, PostgresExecutionStore):
    await execution_store.ensure_can_start_async(user_id, session_id)
```

---

### P0-4: 执行状态内存泄漏 ✅ 已修复

**文件**: `services/isdp/chat/agent/orchestrator.py`

**问题**: `_executions` 字典没有清理机制，长期运行会内存泄漏

**修复方案**:
- 添加 `ExecutionEntry` 模型跟踪创建时间和终端状态
- 实现 `_cleanup_loop()` 后台任务定期清理过期条目
- 添加 `_mark_execution_terminal()` 标记已完成执行
- 配置参数：保留时间 1 小时，最大条目 1000，清理间隔 5 分钟
- 在 `main.py` lifespan 中正确启动/停止清理任务

```python
class ExecutionEntry(BaseModel):
    state: dict[str, Any]
    status: str
    created_at: datetime
    updated_at: datetime
    is_terminal: bool = False  # completed/failed/cancelled
```

---

## ⚠️ P1 - High Priority Issues

### P1-1: WebSocket JWT Token 暴露 ⏳ 待修复

**文件**: `services/isdp/chat/api/v1/websocket_routes.py`

**问题**: JWT 令牌在 WebSocket URL 查询参数中传输，可能被日志记录

**建议修复**:
- 实现临时令牌交换机制
- 使用短期一次性令牌

**估计工时**: 8 小时

---

### P1-2: 授权检查缺失 ✅ 已修复

**文件**: `services/isdp/chat/api/v1/agent_routes.py`

**问题**: 多个端点缺少所有权验证

**修复**:
- 添加 `verify_execution_ownership()` 辅助函数
- 所有端点 (pause, resume, cancel, confirm, get_detail, get_events) 添加所有权检查
- `list_executions` 改为按用户过滤

---

### P1-3: 文件上传缺少认证 ✅ 已修复

**文件**: `services/isdp/chat/api/v1/file_routes.py`

**问题**: 所有文件端点无需认证即可访问

**修复**:
- 所有端点添加 `get_current_user_with_org` 依赖
- 添加 `_verify_file_ownership()` 所有权验证
- 文件元数据跟踪 `user_id`

---

### P1-4: LLM 调用超时 ⏳ 待修复

**文件**: `services/isdp/chat/services/llm_client.py`

**问题**: LLM API 调用缺少超时配置，可能无限等待

**建议修复**:
```python
async with httpx.AsyncClient(timeout=httpx.Timeout(60.0)) as client:
    response = await client.post(...)
```

**估计工时**: 2 小时

---

### P1-5: NotificationManager 全局锁竞争 ⏳ 待修复

**文件**: `services/isdp/chat/services/notification_manager.py`

**问题**: 全局锁在高并发下成为瓶颈

**建议修复**:
- 改用分段锁或无锁数据结构
- 使用 asyncio.Lock 替代 threading.Lock

**估计工时**: 4 小时

---

### P1-6: 前端 useCallback 依赖问题 ⏳ 待修复

**文件**: `frontend/src/pages/chat/components/*.tsx`

**问题**: useCallback 依赖数组不完整导致闭包过期

**估计工时**: 3 小时

---

### P1-7: WebSocketManager scheduleReconnect 方法缺失 ⏳ 待修复

**文件**: `frontend/src/services/WebSocketManager.ts`

**问题**: 重连逻辑中引用的方法未实现

**估计工时**: 2 小时

---

## 📊 修复进度摘要

| 优先级 | 总数 | 已修复 | 进行中 | 待修复 |
|--------|------|--------|--------|--------|
| P0     | 4    | 4      | 0      | 0      |
| P1     | 8    | 3      | 0      | 5      |
| **合计** | **12** | **7** | **0** | **5** |

---

## 🔧 已修复项目清单

### 2026-01-29 修复批次

6. ✅ **P0-4**: 执行状态内存泄漏
   - 文件: `agent/orchestrator.py`, `main.py`, `api/v1/agent_routes.py`
   - 修复: 添加 ExecutionEntry 模型、后台清理任务、TTL 过期机制
   - 提交: (pending)

### 2026-01-28 修复批次

1. ✅ **P0-1**: CORS 通配符配置
   - 文件: `main.py`
   - 提交: 已提交

2. ✅ **P0-2**: 用户 ID 欺骗
   - 文件: `agent_routes.py`
   - 提交: 已提交

3. ✅ **P0-3**: 同步/异步死锁
   - 文件: `agent_routes.py`
   - 提交: 已提交

4. ✅ **P1-2**: 授权检查缺失
   - 文件: `agent_routes.py`
   - 提交: 已提交

5. ✅ **P1-3**: 文件上传缺少认证
   - 文件: `file_routes.py`
   - 提交: 已提交

---

## 📋 下一步行动计划

### 立即 (本周)
- [x] P0-4: 执行状态内存泄漏修复 ✅
- [ ] P1-4: LLM 调用超时配置

### 短期 (2周内)
- [ ] P1-1: WebSocket JWT Token 交换机制
- [ ] P1-5: NotificationManager 锁优化

### 中期 (1月内)
- [ ] P1-6: 前端 useCallback 依赖修复
- [ ] P1-7: WebSocketManager 方法实现
- [ ] 完整单元测试覆盖

---

## 🔗 References

- OWASP Top 10 (2021): https://owasp.org/www-project-top-ten/
- OWASP API Security Top 10: https://owasp.org/www-project-api-security/
- FastAPI Security: https://fastapi.tiangolo.com/tutorial/security/

---

**Report Generated**: 2026-01-28
**Next Review**: 2026-02-07
