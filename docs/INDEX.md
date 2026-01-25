# Documentation Index

*更新日期: 2026-01-25*

## 核心文档

### Root

- [README - 文档中心首页](README.md)
- [Architecture - 系统架构](ARCHITECTURE.md)
- [Project Overview - 项目概述](PROJECT_OVERVIEW.md)
- [Service Ports - 服务端口参考](SERVICE_PORTS.md)
- [Technology Stack - 技术栈说明](TECHNOLOGY_STACK.md)

### 运维文档

- [Operations Manual - 运维手册](OPERATIONS_MANUAL.md)
- [Config Hot Reload Guide - 配置热更新指南](CONFIG_HOT_RELOAD_GUIDE.md)
- [Infrastructure Integration Guide - 基础设施集成指南](INFRASTRUCTURE_INTEGRATION_GUIDE.md)
- [Rollback Procedures - 回滚流程](ROLLBACK_PROCEDURES.md)

### 认证与用户管理

- [Authentication Integration Summary - 认证集成概览](AUTHENTICATION_INTEGRATION_SUMMARY.md)
- [Quick Start Auth Integration - 快速接入认证](QUICK_START_AUTH_INTEGRATION.md)
- [User Management Guide - 用户管理指南](user-management-guide.md)
- [User Management Quickstart - 用户管理快速入门](user-management-quickstart.md)
- [Troubleshooting Auth - 认证问题排查](troubleshooting-auth.md)
- [Initial Admin Setup Guide - 初始管理员配置](initial-admin-setup-guide.md)

### 部署相关

- [Deployment Checklist - 部署检查清单](deployment-checklist.md)
- [Deployment Summary - 部署总结](deployment-summary.md)
- [Deploy User Management - 用户管理部署](deploy-user-management.md)
- [Security Fixes Recommendations - 安全修复建议](security-fixes-recommendations.md)

### 性能与测试

- [Performance Report - 性能报告](PERFORMANCE_REPORT.md)
- [User Management Performance Report - 用户管理性能报告](user-management-performance-report.md)
- [E2E Test Guide - 端到端测试指南](e2e-test-guide.md)
- [Quality Scanning - 质量扫描](quality-scanning.md)

---

## API 文档

- [API Specification - API 规范](api/API_SPECIFICATION.md)
- [Phase5 Services - Phase 5 服务接口](api/PHASE5_SERVICES.md)
- [API README - API 索引](api/README.md)

---

## 架构文档

- [Multi Agent Orchestration - 多智能体编排](architecture/MULTI_AGENT_ORCHESTRATION.md)
- [Service Details - 服务详细设计](architecture/SERVICE_DETAILS.md)

---

## 使用指南

- [Deployment - 部署指南](guides/DEPLOYMENT.md)
- [Development - 开发指南](guides/DEVELOPMENT.md)
- [Documentation Automation - 文档自动化](guides/DOCUMENTATION_AUTOMATION.md)
- [Evaluation Benchmarks - 评估基准指南](guides/EVALUATION_BENCHMARKS.md)
- [Feedback Security Review - 反馈安全复核](guides/FEEDBACK_SECURITY_REVIEW.md)
- [Feedback System - 反馈系统指南](guides/FEEDBACK_SYSTEM.md)
- [Quickstart - 快速开始](guides/QUICKSTART.md)

---

## 认证集成指南 (各服务)

- [GMCP Data-Ingestion 认证集成](auth_integration_guides/gmcp_data-ingestion_auth_integration.md)
- [GMCP Time-Series 认证集成](auth_integration_guides/gmcp_time-series_auth_integration.md)
- [GMCP Vision 认证集成](auth_integration_guides/gmcp_vision_auth_integration.md)
- [GMCP NLP 认证集成](auth_integration_guides/gmcp_nlp_auth_integration.md)
- [GMCP Topology 认证集成](auth_integration_guides/gmcp_topology_auth_integration.md)
- [GMCP Consistency 认证集成](auth_integration_guides/gmcp_consistency_auth_integration.md)
- [GMCP Knowledge 认证集成](auth_integration_guides/gmcp_knowledge_auth_integration.md)
- [GMCP Digital-Twin 认证集成](auth_integration_guides/gmcp_digital-twin_auth_integration.md)
- [ISDP Chat 认证集成](auth_integration_guides/isdp_chat_auth_integration.md)
- [ISDP LLM-Engine 认证集成](auth_integration_guides/isdp_llm-engine_auth_integration.md)
- [ISDP Retrieval 认证集成](auth_integration_guides/isdp_retrieval_auth_integration.md)
- [ISDP Scheduling 认证集成](auth_integration_guides/isdp_scheduling_auth_integration.md)
- [ISDP Risk-Check 认证集成](auth_integration_guides/isdp_risk-check_auth_integration.md)
- [ISDP Ticket-Gen 认证集成](auth_integration_guides/isdp_ticket-gen_auth_integration.md)
- [ISDP Task-Graph 认证集成](auth_integration_guides/isdp_task-graph_auth_integration.md)
- [FCDS Alarm-Fusion 认证集成](auth_integration_guides/fcds_alarm-fusion_auth_integration.md)
- [FCDS Diagnosis 认证集成](auth_integration_guides/fcds_diagnosis_auth_integration.md)
- [FCDS Decision 认证集成](auth_integration_guides/fcds_decision_auth_integration.md)
- [FCDS Situation 认证集成](auth_integration_guides/fcds_situation_auth_integration.md)

---

## 归档文档

归档文档位于 `archive/` 目录，按类别组织：

### Ralph 迭代记录 (ralph-iterations/) - 25个文件

Ralph 循环任务的迭代总结文档。

### 根目录临时文档 (root-temp-docs/) - 33个文件

从项目根目录归档的临时性文档，包括：
- 用户管理相关 (ADD_USER_MANAGEMENT_*, USER_MANAGEMENT_*)
- 认证集成相关 (AUTHENTICATION_*, AUTH_*)
- 前端实现相关 (FRONTEND_*)
- 项目状态相关 (PROJECT_*, PHASE4_*, AGENTS_*)
- 其他实现报告 (IMPLEMENTATION_*, VERIFICATION_*, etc.)

### 进度报告 (progress-reports/) - 5个文件

- IMPLEMENTATION_COMPLETE.md
- PHASE1_PROGRESS.md
- PHASE1_SUMMARY.md
- PHASE4_INFRASTRUCTURE_STATUS.md
- SESSION_PROGRESS_2026-01-16.md

### 状态报告 (status-reports/) - 2个文件

- e2e-test-status.md
- frontend-test-status.md

### 设计方案 (design-plans/) - 5个文件

- 2026-01-22-chat-enhancement-design.md
- 2026-01-23-user-management-optimization-design.md
- chat-enhancement-brainstorm.md
- performance-optimization-plan.md
- read-write-separation-design.md

### 分析报告 (analysis-reports/) - 3个文件

- performance-analysis.md
- security-audit-report.md
- tech-debt-report.md

### 历史文档 - 5个文件

- DEVELOPMENT_PLAN.md
- SYSTEM_ARCHITECTURE.md
- backend_architecture_assessment.md
- chat-feature-design.md
- frontend-backend-integration-report.md

---

## 相关项目文档

以下文档位于项目根目录：

- [CLAUDE.md](../CLAUDE.md) - Claude Code 项目说明
- [TODO.md](../TODO.md) - 项目任务清单
- [CONTRIBUTING.md](../CONTRIBUTING.md) - 贡献指南

---

*此索引手动维护，如有文档新增或变更请同步更新。*
