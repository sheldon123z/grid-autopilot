---
id: TD-304
title: API 版本前缀不统一
status: pending
priority: P3
category: architecture
created: 2026-01-27
updated: 2026-01-28
assignee:
estimate: 8h
location: services/*/api/
related: []
tags: [api, versioning, consistency]
source: docs/reviews/COMPREHENSIVE_REVIEW_2026-01-27.md
---

# TD-304: API 版本前缀不统一

## 问题描述

部分服务使用 `/api/v1/`，部分使用 `/gmcp/`, `/fcds/` 等平台前缀。

## 影响范围

- **功能影响**: 无
- **一致性**: 前端需要处理不同的 URL 模式

## 修复方案

统一为 `/api/v1/{platform}/{service}/` 格式，需要前后端协调。

## 进度日志

| 日期 | 状态 | 说明 |
|------|------|------|
| 2026-01-27 | created | 从综合审查报告创建 |
