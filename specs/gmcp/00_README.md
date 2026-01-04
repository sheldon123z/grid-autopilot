# 电网多模态认知平台（GMCP）技术规范

**文档版本**: v1.0.0
**编制日期**: 2025年1月3日
**文档状态**: 初稿
**密级**: 内部公开

---

## 文档修订历史

| 版本号 | 修订日期 | 修订人 | 修订内容 |
|--------|---------|--------|---------|
| v1.0.0 | 2025-01-03 | Grid AutoPilot Team | 初始版本发布 |
| v1.1.0 | 2026-01-03 | Grid AutoPilot Team | 新增设计访谈结果，完善技术决策 |

---

## 目录

本技术规范按模块拆分为以下文档：

| 编号 | 文档 | 说明 |
|------|------|------|
| 01 | [概述](./01_overview.md) | 文档目的、系统定位、边界、术语定义 |
| 02 | [系统架构](./02_architecture.md) | 整体架构、服务组成、数据流、服务间通信 |
| 03 | [服务模块规范](./03_services/README.md) | 各服务模块详细规范 |
| 04 | [数据模型规范](./04_data_models.md) | 核心实体模型、量测数据模型 |
| 05 | [API接口规范](./05_api.md) | 内部gRPC接口规范 |
| 06 | [算法模型规范](./06_algorithms.md) | 模型生命周期管理、训练配置、性能基准 |
| 07 | [配置管理规范](./07_configuration.md) | 配置文件结构、环境变量规范 |
| 08 | [部署运维规范](./08_deployment.md) | K8s部署配置、监控告警配置 |
| 09 | [质量保证规范](./09_quality.md) | 代码质量标准、测试覆盖要求、CI/CD |
| 10 | [附录](./10_appendix.md) | 错误码定义、变更日志 |
| 11 | [设计访谈记录](./11_interview_insights.md) | 深度访谈结果、设计决策、技术风险 |

---

## 服务模块详细文档

服务模块规范包含以下子文档：

| 服务标识 | 服务名称 | 文档链接 |
|---------|---------|---------|
| gmcp-data-ingestion | 数据接入服务 | [data-ingestion.md](./03_services/data-ingestion.md) |
| gmcp-time-series | 时序分析服务 | [time-series.md](./03_services/time-series.md) |
| gmcp-vision | 视觉识别服务 | [vision.md](./03_services/vision.md) |
| gmcp-nlp | 文本理解服务 | [nlp.md](./03_services/nlp.md) |
| gmcp-topology | 拓扑建模服务 | [topology.md](./03_services/topology.md) |
| gmcp-consistency | 图实校验服务 | [consistency.md](./03_services/consistency.md) |
| gmcp-knowledge | 知识图谱服务 | [knowledge.md](./03_services/knowledge.md) |
| gmcp-digital-twin | 数字孪生服务 | [digital-twin.md](./03_services/digital-twin.md) |

---

*本规范文档由Grid AutoPilot项目组编制，如有疑问请联系技术负责人。*
