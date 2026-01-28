---
id: TD-308
title: LegacyAdapter Provider 迁移待办
status: pending
priority: P3
category: quality
created: 2026-01-28
updated: 2026-01-28
assignee:
estimate: 2h
location: frontend/src/features/llm/stores/legacyAdapter.ts:62
related: []
tags: [refactor, migration, zustand, provider]
source: 代码 TODO 注释扫描
---

# TD-308: LegacyAdapter Provider 迁移待办

## 问题描述

`legacyAdapter.ts` 中 `availableProviders` 字段设为空数组并标注 TODO，需要迁移到 `providerStore`。

## 影响范围

- **功能影响**: 低（可能影响 Provider 列表显示）
- **代码质量**: 遗留适配层应逐步清理

## 修复方案

将 `availableProviders` 逻辑迁移到 `providerStore`，移除 legacyAdapter 中的占位代码。

## 进度日志

| 日期 | 状态 | 说明 |
|------|------|------|
| 2026-01-28 | created | 代码 TODO 扫描发现 |
