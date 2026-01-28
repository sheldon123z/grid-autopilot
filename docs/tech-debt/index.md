# 技术债务仪表板

> **更新日期**: 2026-01-28
> **完成率**: 50% (12/24)

---

## 📊 状态总览

| 优先级 | 总数 | ✅ 已完成 | 🔴 待处理 | 📁 归档 |
|--------|------|----------|----------|--------|
| **P0** Critical | 3 | 2 | 1 | 2 |
| **P1** High | 6 | 6 | 0 | 6 |
| **P2** Medium | 9 | 4 | 5 | 4 |
| **P3** Low | 6 | 0 | 6 | 0 |
| **合计** | **24** | **12** | **12** | **12** |

---

## 🔴 待处理债务项

### P0 - Critical

| ID | 标题 | 预估 | 分类 | 备注 |
|----|------|------|------|------|
| [TD-003](./items/TD-003-jwt-token-localstorage.md) | JWT Token 存储在 localStorage | 8h | security | 有 CSP 保护，实际风险低 |

### P2 - Medium

| ID | 标题 | 预估 | 分类 |
|----|------|------|------|
| [TD-201](./items/TD-201-role-permission-type-mismatch.md) | 角色权限类型不匹配 | 2h | compatibility |
| [TD-203](./items/TD-203-memory-token-blacklist.md) | 内存 Token 黑名单 | 4h | reliability |
| [TD-204](./items/TD-204-missing-csrf-protection.md) | 缺少 CSRF 保护 | 4h | security |
| [TD-207](./items/TD-207-config-structure-inconsistent.md) | 服务配置结构不一致 | 8h | architecture |
| [TD-208](./items/TD-208-shared-database-antipattern.md) | 共享数据库反模式 | 16h+ | architecture |
| [TD-209](./items/TD-209-missing-circuit-breaker.md) | 缺乏熔断器机制 | 8h | reliability |

### P3 - Low

| ID | 标题 | 预估 | 分类 |
|----|------|------|------|
| TD-301 | 代码重复 (authStore) | 2h | quality |
| TD-302 | 类型安全问题 (any 类型) | 4h | quality |
| TD-303 | 缺少 .env.example 文件 | 2h | quality |
| TD-304 | API 版本前缀不统一 | 8h | architecture |
| TD-305 | 日志格式未标准化 | 4h | observability |
| TD-306 | 缺少 NetworkPolicy | 4h | security |

---

## ✅ 已完成 (归档)

### P0 - Critical

| ID | 标题 | 完成日期 | 提交 |
|----|------|---------|------|
| ~~TD-001~~ | Agent 执行端点 HTTP 方法不匹配 | 2026-01-27 | - |
| ~~TD-002~~ | 生产环境不安全默认配置 | 2026-01-27 | `c39de50` |

### P1 - High

| ID | 标题 | 完成日期 | 提交 |
|----|------|---------|------|
| ~~TD-101~~ | Agent Confirm 请求体不匹配 | 2026-01-27 | `3e072de` |
| ~~TD-102~~ | 登出时 Token 未失效 | 2026-01-27 | `3e072de` |
| ~~TD-103~~ | Refresh Token 未轮换 | 2026-01-27 | `3e072de` |
| ~~TD-104~~ | 前端流式请求缺少 AbortController | 2026-01-28 | - |
| ~~TD-105~~ | WebSocket useEffect 依赖数组问题 | 2026-01-27 | `3e072de` |
| ~~TD-106~~ | GMCP 服务暴露原始异常信息 | 2026-01-27 | `3e072de` |

### P2 - Medium

| ID | 标题 | 完成日期 | 提交 |
|----|------|---------|------|
| ~~TD-202~~ | 聊天消息分页参数不匹配 | 2026-01-28 | `f792a29` |
| ~~TD-205~~ | SSE 解析可能因网络分片失败 | 2026-01-28 | `57b418d` |
| ~~TD-206~~ | WebSocket 心跳超时检测缺失 | 2026-01-28 | `0e8fa63` |

---

## 📈 趋势

```
2026-01-27  ████████████░░░░░░░░░░░░  50% (12/24)
            ▲ P0/P1 关键问题修复
```

---

## 🎯 下一步建议

1. **短期** (1-2 周):
   - TD-203 Redis 黑名单 (需要 Redis 基础设施)
   - TD-301-303 小型改进

2. **中期** (1 个月):
   - TD-201 类型统一
   - TD-304-305 标准化

3. **长期** (季度规划):
   - TD-207-209 架构改进
   - TD-306 安全加固

---

## 📚 相关文档

- [追踪规范](./TRACKING_GUIDE.md)
- [系统说明](./README.md)
- [综合审查报告](../reviews/COMPREHENSIVE_REVIEW_2026-01-27.md)
- [原始债务清单](../TECHNICAL_DEBT.md)
