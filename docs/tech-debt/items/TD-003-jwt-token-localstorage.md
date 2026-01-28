---
id: TD-003
title: JWT Token 存储在 localStorage
status: pending
priority: P0
category: security
created: 2026-01-27
updated: 2026-01-28
assignee:
estimate: 8h
location: frontend/src/stores/authStore.ts:75-77
related: []
tags: [jwt, xss, httponly, cookie]
source: docs/reviews/COMPREHENSIVE_REVIEW_2026-01-27.md
---

# TD-003: JWT Token 存储在 localStorage

## 问题描述

当前 Access Token 存储在 localStorage 中，理论上容易受到 XSS 攻击。虽然项目使用 React（自动转义）和 CSP 保护，实际风险较低，但不符合安全最佳实践。

## 影响范围

- **功能影响**: 无
- **安全影响**: 低（有 CSP 保护）
- **性能影响**: 无

## 当前实现

```typescript
// frontend/src/stores/authStore.ts:75-77
localStorage.setItem('access_token', tokens.access_token);
localStorage.setItem('refresh_token', tokens.refresh_token);
```

## 修复方案

### 方案描述

1. 后端返回 token 时设置 httpOnly cookie
2. 前端不再存储 token，由浏览器自动发送 cookie
3. 配置 `Secure` 和 `SameSite=Strict` 属性

### 修改文件

- `services/user-management/api/auth_routes.py`: 登录响应设置 cookie
- `services/user-management/middleware/auth.py`: 从 cookie 读取 token
- `frontend/src/stores/authStore.ts`: 移除 localStorage 操作
- `frontend/src/api/client.ts`: 移除手动 Authorization header

### 代码示例

```python
# services/user-management/api/auth_routes.py
from fastapi import Response

@router.post("/login")
async def login(response: Response, ...):
    # ... 验证逻辑 ...

    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,
        secure=True,  # HTTPS only
        samesite="strict",
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        secure=True,
        samesite="strict",
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 86400,
        path="/api/v1/auth/refresh",  # 限制刷新 token 的路径
    )

    return {"message": "Login successful"}
```

```typescript
// frontend/src/api/client.ts
// 移除手动 header，使用 credentials: 'include'
const response = await fetch(url, {
  credentials: 'include',  // 自动发送 cookie
  // 移除 Authorization header
});
```

## 验证步骤

1. [ ] 登录后检查 cookie 是否设置为 httpOnly
2. [ ] 验证前端 JavaScript 无法访问 token
3. [ ] 测试跨域请求是否正确携带 cookie
4. [ ] 验证登出时 cookie 被清除
5. [ ] 安全扫描确认无 XSS 向量

## 前置条件

- 需要 HTTPS 环境（Secure cookie 要求）
- 需要更新 CORS 配置支持 credentials

## 进度日志

| 日期 | 状态 | 说明 | 提交 |
|------|------|------|------|
| 2026-01-27 | created | 从综合审查报告创建 | - |
| 2026-01-28 | pending | 迁移到技术债务系统 | - |

---

## 参考资料

- [OWASP Session Management](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html)
- [MDN: HttpOnly Cookie](https://developer.mozilla.org/en-US/docs/Web/HTTP/Cookies#restrict_access_to_cookies)
