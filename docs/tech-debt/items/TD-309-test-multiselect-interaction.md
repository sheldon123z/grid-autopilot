---
id: TD-309
title: 测试 MultiSelect 交互问题
status: pending
priority: P3
category: quality
created: 2026-01-28
updated: 2026-01-28
assignee:
estimate: 2h
location: frontend/src/pages/admin/__tests__/UsersPage.test.tsx:419,516
related: []
tags: [testing, multiselect, react-testing-library]
source: 代码 TODO 注释扫描
---

# TD-309: 测试 MultiSelect 交互问题

## 问题描述

UsersPage 测试中有两处 MultiSelect 交互测试被标记为 TODO，onChange 回调未正确触发。

## 影响范围

- **功能影响**: 无（仅测试覆盖率）
- **测试质量**: 部分交互场景未覆盖

## 修复方案

排查 MultiSelect 组件的 testing-library 交互方式，使用 `userEvent` 或模拟 change 事件正确触发回调。

## 进度日志

| 日期 | 状态 | 说明 |
|------|------|------|
| 2026-01-28 | created | 代码 TODO 扫描发现 |
