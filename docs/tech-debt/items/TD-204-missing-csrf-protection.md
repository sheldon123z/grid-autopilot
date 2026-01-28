---
id: TD-204
title: 缺少 CSRF 保护
status: pending
priority: P2
category: security
created: 2026-01-27
updated: 2026-01-28
assignee:
estimate: 4h
location: services/user-management/main.py:77-89
related: [TD-003]
tags: [csrf, cors, security]
source: docs/reviews/COMPREHENSIVE_REVIEW_2026-01-27.md
---

# TD-204: 缺少 CSRF 保护

## 问题描述

使用 `allow_credentials=True` 的 CORS 配置但无 CSRF token 验证。虽然 JWT Bearer token 提供了隐式保护（攻击者无法获取 Authorization header），但如果迁移到 httpOnly cookie（TD-003），则需要 CSRF 保护。

## 影响范围

- **功能影响**: 无
- **安全影响**: 低（当前 Bearer token 方式已有隐式保护）
- **性能影响**: 无

## 当前实现

```python
# services/user-management/main.py:77-89
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,  # 允许携带凭证
    allow_methods=["*"],
    allow_headers=["*"],
)
# 无 CSRF token 验证
```

## 修复方案

### 方案描述

对状态改变操作（POST/PUT/PATCH/DELETE）添加 CSRF token 验证。

### 修改文件

- `services/user-management/middleware/csrf.py`: 新增 CSRF 中间件
- `services/user-management/api/auth_routes.py`: 登录时返回 CSRF token
- `frontend/src/api/client.ts`: 请求时携带 CSRF token

### 代码示例

```python
# services/user-management/middleware/csrf.py
import secrets
from fastapi import Request, HTTPException, status

CSRF_TOKEN_NAME = "X-CSRF-Token"
CSRF_COOKIE_NAME = "csrf_token"

class CSRFMiddleware:
    def __init__(self, app, exempt_paths: list[str] = None):
        self.app = app
        self.exempt_paths = exempt_paths or ["/api/v1/auth/login", "/health"]

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)

        request = Request(scope, receive)

        # 跳过安全方法
        if request.method in ("GET", "HEAD", "OPTIONS"):
            return await self.app(scope, receive, send)

        # 跳过豁免路径
        if any(request.url.path.startswith(p) for p in self.exempt_paths):
            return await self.app(scope, receive, send)

        # 验证 CSRF token
        cookie_token = request.cookies.get(CSRF_COOKIE_NAME)
        header_token = request.headers.get(CSRF_TOKEN_NAME)

        if not cookie_token or not header_token or cookie_token != header_token:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="CSRF token missing or invalid"
            )

        return await self.app(scope, receive, send)

def generate_csrf_token() -> str:
    return secrets.token_urlsafe(32)
```

```typescript
// frontend/src/api/client.ts
function getCSRFToken(): string | null {
  const match = document.cookie.match(/csrf_token=([^;]+)/);
  return match ? match[1] : null;
}

const response = await fetch(url, {
  headers: {
    'X-CSRF-Token': getCSRFToken() || '',
    // ... other headers
  },
  credentials: 'include',
});
```

## 验证步骤

1. [ ] CSRF token 在登录时设置到 cookie
2. [ ] 状态改变请求需要携带 CSRF header
3. [ ] 缺少 CSRF token 时返回 403
4. [ ] GET 请求不需要 CSRF 验证
5. [ ] 豁免路径正常工作

## 依赖关系

此项与 TD-003（httpOnly cookie）相关：
- 如果保持 Bearer token 方式，此项优先级可降低
- 如果实施 httpOnly cookie，此项变为必须

## 进度日志

| 日期 | 状态 | 说明 | 提交 |
|------|------|------|------|
| 2026-01-27 | created | 从综合审查报告创建 | - |
| 2026-01-28 | pending | 迁移到技术债务系统 | - |

---

## 参考资料

- [OWASP CSRF Prevention](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html)
- [Double Submit Cookie Pattern](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html#double-submit-cookie)
