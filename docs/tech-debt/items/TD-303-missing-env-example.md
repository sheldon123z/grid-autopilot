---
id: TD-303
title: 缺少 .env.example 文件
status: pending
priority: P3
category: quality
created: 2026-01-27
updated: 2026-01-28
assignee:
estimate: 2h
location: services/*/
related: []
tags: [config, documentation, onboarding]
source: docs/reviews/COMPREHENSIVE_REVIEW_2026-01-27.md
---

# TD-303: 缺少 .env.example 文件

## 问题描述

20/23 个服务缺少 `.env.example` 文件，新开发者难以了解所需环境变量。

## 影响范围

- **功能影响**: 无
- **开发体验**: 降低开发者入门效率

## 修复方案

为每个服务创建 `.env.example` 文件，列出所有环境变量及默认值/说明。

## 进度日志

| 日期 | 状态 | 说明 |
|------|------|------|
| 2026-01-27 | created | 从综合审查报告创建 |
