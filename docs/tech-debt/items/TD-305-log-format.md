---
id: TD-305
title: 日志格式未标准化
status: pending
priority: P3
category: observability
created: 2026-01-27
updated: 2026-01-28
assignee:
estimate: 4h
location: services/*/
related: []
tags: [logging, json, observability]
source: docs/reviews/COMPREHENSIVE_REVIEW_2026-01-27.md
---

# TD-305: 日志格式未标准化

## 问题描述

各服务日志格式不统一，建议采用结构化 JSON 日志便于日志聚合和分析。

## 影响范围

- **功能影响**: 无
- **运维**: 日志分析困难

## 修复方案

1. 统一使用 `python-json-logger` 或类似库
2. 定义标准日志字段 (timestamp, level, service, trace_id 等)
3. 配置日志输出到 stdout (容器环境最佳实践)

## 进度日志

| 日期 | 状态 | 说明 |
|------|------|------|
| 2026-01-27 | created | 从综合审查报告创建 |
