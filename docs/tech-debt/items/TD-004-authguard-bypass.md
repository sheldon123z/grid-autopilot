---
id: TD-004
title: AuthGuard 认证完全绕过
status: completed
priority: P0
category: security
created: 2026-01-28
updated: 2026-01-28
assignee:
estimate: 1h
location: frontend/src/components/auth/AuthGuard.tsx:26-69
related: []
tags: [security, authentication, authguard, critical]
source: 代码扫描发现
---

# TD-004: AuthGuard 认证完全绕过

## 问题描述

`AuthGuard` 组件中存在临时调试代码 `return <>{children}</>`，直接跳过所有认证和权限检查，导致所有受保护路由对未认证用户完全开放。

## 影响范围

- **功能影响**: **严重** - 所有路由保护失效
- **安全影响**: **严重** - 未认证用户可访问任意受保护页面
- **受影响路由**: 所有使用 AuthGuard 包裹的路由

## 修复方案

移除临时绕过代码，恢复完整的认证逻辑：

1. 未认证 → 重定向到 `/login`
2. 角色检查 → `requiredRoles` 验证
3. 权限检查 (any) → `hasAnyPermission` 验证
4. 权限检查 (all) → `hasAllPermissions` 验证
5. 全部通过 → 渲染子组件

## 进度日志

| 日期 | 状态 | 说明 |
|------|------|------|
| 2026-01-28 | created | 代码扫描发现 |
| 2026-01-28 | completed | 移除绕过代码，恢复认证逻辑 |
