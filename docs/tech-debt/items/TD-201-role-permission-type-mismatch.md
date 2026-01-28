---
id: TD-201
title: 角色权限类型不匹配
status: pending
priority: P2
category: compatibility
created: 2026-01-27
updated: 2026-01-28
assignee:
estimate: 2h
location: frontend/src/types/auth.ts, services/user-management/models/schemas.py
related: []
tags: [typescript, pydantic, api-contract]
source: docs/reviews/COMPREHENSIVE_REVIEW_2026-01-27.md
---

# TD-201: 角色权限类型不匹配

## 问题描述

前端定义 `permissions: string[]`，后端返回 `permissions: dict[str, Any]`。虽然前端已适配处理，但类型定义不一致可能导致未来维护困难。

## 影响范围

- **功能影响**: 无（前端已适配）
- **安全影响**: 无
- **性能影响**: 无

## 当前实现

```typescript
// frontend/src/types/auth.ts
interface Role {
  permissions: string[];  // 期望字符串数组
}
```

```python
# services/user-management/models/schemas.py
class RoleResponse(BaseModel):
    permissions: dict[str, Any]  # 实际返回字典
```

## 修复方案

### 方案描述

统一为字符串数组格式，更清晰且易于管理。

### 修改文件

- `services/user-management/models/schemas.py`: 改为 `list[str]`
- `services/user-management/services/role_service.py`: 调整权限序列化
- `services/user-management/api/role_routes.py`: 确保返回格式一致

### 代码示例

```python
# services/user-management/models/schemas.py
class RoleResponse(BaseModel):
    id: str
    name: str
    permissions: list[str]  # 统一为字符串数组
    description: Optional[str] = None
```

## 验证步骤

1. [ ] 后端 API 返回 `permissions` 为字符串数组
2. [ ] 前端类型检查通过
3. [ ] 现有权限检查逻辑正常工作
4. [ ] 角色管理页面正常显示

## 进度日志

| 日期 | 状态 | 说明 | 提交 |
|------|------|------|------|
| 2026-01-27 | created | 从综合审查报告创建 | - |
| 2026-01-28 | pending | 迁移到技术债务系统 | - |

---

## 参考资料

- [OpenAPI Schema 最佳实践](https://swagger.io/docs/specification/data-models/)
