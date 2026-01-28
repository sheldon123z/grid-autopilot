---
id: TD-208
title: 共享数据库反模式
status: pending
priority: P2
category: architecture
created: 2026-01-27
updated: 2026-01-28
assignee:
estimate: 16h
location: services/*/config.py (DATABASE_URL)
related: [TD-209]
tags: [database, microservices, coupling, data-ownership]
source: docs/reviews/COMPREHENSIVE_REVIEW_2026-01-27.md
---

# TD-208: 共享数据库反模式

## 问题描述

多个服务共享同一数据库实例，违反了微服务"每服务一数据库"的最佳实践。这可能导致：
- 服务间紧耦合
- 数据模型变更影响多个服务
- 难以独立扩展
- 单点故障风险

## 影响范围

- **功能影响**: 无（当前规模下正常运行）
- **安全影响**: 低（数据隔离依赖应用层）
- **性能影响**: 高负载时可能有竞争

## 当前实现

```
┌─────────────┐ ┌─────────────┐ ┌─────────────┐
│   Chat      │ │   Autopilot │ │   Human-AI  │
│   Service   │ │   Service   │ │   Service   │
└──────┬──────┘ └──────┬──────┘ └──────┬──────┘
       │               │               │
       └───────────────┼───────────────┘
                       │
                       ▼
               ┌───────────────┐
               │   PostgreSQL  │
               │   (Shared)    │
               └───────────────┘
```

## 修复方案

### 方案描述

按平台分离数据库：
- GMCP 服务共享一个数据库
- ISDP 服务共享一个数据库
- FCDS 服务共享一个数据库
- user-management 独立数据库

### 目标架构

```
GMCP Services ──▶ gmcp_db (PostgreSQL)
ISDP Services ──▶ isdp_db (PostgreSQL)
FCDS Services ──▶ fcds_db (PostgreSQL)
User Mgmt     ──▶ user_db (PostgreSQL)
```

### 修改文件

- `infrastructure/docker-compose.yml`: 添加多个数据库服务
- `infrastructure/k8s/`: 更新数据库部署配置
- 各服务 `config.py`: 使用平台特定的 DATABASE_URL
- 数据迁移脚本

### 迁移步骤

1. 创建新的数据库实例
2. 同步表结构
3. 数据迁移
4. 更新服务配置
5. 验证功能
6. 删除旧共享数据库中的表

## 验证步骤

1. [ ] 各平台数据库独立运行
2. [ ] 服务正确连接到对应数据库
3. [ ] 数据完整性验证
4. [ ] 性能基准测试
5. [ ] 故障隔离测试

## 风险评估

- **迁移风险**: 高（数据丢失风险）
- **回滚难度**: 高
- **建议**: 分阶段迁移，每个平台单独处理

## 进度日志

| 日期 | 状态 | 说明 | 提交 |
|------|------|------|------|
| 2026-01-27 | created | 从综合审查报告创建 | - |
| 2026-01-28 | pending | 迁移到技术债务系统 | - |

---

## 参考资料

- [Microservices Database Patterns](https://microservices.io/patterns/data/database-per-service.html)
- [Database per Service](https://docs.microsoft.com/en-us/dotnet/architecture/microservices/architect-microservice-container-applications/data-sovereignty-per-microservice)
