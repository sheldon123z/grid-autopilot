---
id: TD-306
title: 缺少 NetworkPolicy
status: pending
priority: P3
category: security
created: 2026-01-27
updated: 2026-01-28
assignee:
estimate: 4h
location: infrastructure/k8s/
related: []
tags: [kubernetes, network-policy, security, isolation]
source: docs/reviews/COMPREHENSIVE_REVIEW_2026-01-27.md
---

# TD-306: 缺少 NetworkPolicy

## 问题描述

Kubernetes 部署缺少服务隔离策略，所有 Pod 可相互通信。

## 影响范围

- **功能影响**: 无
- **安全**: 横向移动风险

## 修复方案

为每个平台创建 NetworkPolicy，限制服务间通信：
- GMCP 服务只能被 ISDP/FCDS 访问
- 数据库只能被同平台服务访问
- 入口只开放必要的外部端口

## 进度日志

| 日期 | 状态 | 说明 |
|------|------|------|
| 2026-01-27 | created | 从综合审查报告创建 |
