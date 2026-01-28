---
id: TD-307
title: 缺少错误监控服务 (Sentry)
status: pending
priority: P3
category: observability
created: 2026-01-28
updated: 2026-01-28
assignee:
estimate: 4h
location: frontend/src/App.tsx:139
related: [TD-305]
tags: [sentry, monitoring, error-tracking, observability]
source: 代码 TODO 注释扫描
---

# TD-307: 缺少错误监控服务 (Sentry)

## 问题描述

前端 ErrorBoundary 中有 TODO 注释指出需要集成错误监控服务（如 Sentry），当前错误仅输出到 console。

## 影响范围

- **功能影响**: 无
- **运维**: 生产环境前端错误无法主动感知

## 修复方案

集成 Sentry 或类似服务，在 ErrorBoundary 和全局 unhandledrejection 中上报异常。

## 进度日志

| 日期 | 状态 | 说明 |
|------|------|------|
| 2026-01-28 | created | 代码 TODO 扫描发现 |
