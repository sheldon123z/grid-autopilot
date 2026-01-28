---
id: TD-301
title: 代码重复 (authStore localStorage)
status: pending
priority: P3
category: quality
created: 2026-01-27
updated: 2026-01-28
assignee:
estimate: 2h
location: frontend/src/stores/authStore.ts
related: [TD-003]
tags: [dry, zustand, localStorage]
source: docs/reviews/COMPREHENSIVE_REVIEW_2026-01-27.md
---

# TD-301: 代码重复 (authStore localStorage)

## 问题描述

`authStore.ts` 中 localStorage 操作与 Zustand persist 中间件功能重复。

## 影响范围

- **功能影响**: 无
- **代码质量**: 重复逻辑，维护成本

## 修复方案

移除手动 localStorage 操作，完全依赖 Zustand persist 中间件。

## 进度日志

| 日期 | 状态 | 说明 |
|------|------|------|
| 2026-01-27 | created | 从综合审查报告创建 |
