# GMCP技术规范 - 服务模块规范

[返回目录](../00_README.md) | [上一章：系统架构](../02_architecture.md)

---

## 概述

本章节详细定义了GMCP平台各服务模块的技术规范，包括功能概述、模块架构、配置规范、接口定义等。

## 服务列表

| 序号 | 服务标识 | 服务名称 | 核心职责 | 详细规范 |
|------|---------|---------|---------|---------|
| 3.1 | gmcp-data-ingestion | 数据接入服务 | 多源异构数据采集、协议适配、数据清洗 | [data-ingestion.md](./data-ingestion.md) |
| 3.2 | gmcp-time-series | 时序分析服务 | SCADA/PMU时序数据编码、特征提取 | [time-series.md](./time-series.md) |
| 3.3 | gmcp-vision | 视觉识别服务 | 图纸解析、设备图像识别、OCR | [vision.md](./vision.md) |
| 3.4 | gmcp-nlp | 文本理解服务 | 台账解析、运维记录分析、实体抽取 | [nlp.md](./nlp.md) |
| 3.5 | gmcp-topology | 拓扑建模服务 | 电网图结构构建、拓扑识别、链路预测 | [topology.md](./topology.md) |
| 3.6 | gmcp-consistency | 图实校验服务 | 多源数据比对、一致性诊断、异常定位 | [consistency.md](./consistency.md) |
| 3.7 | gmcp-knowledge | 知识图谱服务 | 设备图谱构建、知识推理、关系查询 | [knowledge.md](./knowledge.md) |
| 3.8 | gmcp-digital-twin | 数字孪生服务 | 三维可视化、状态同步、仿真推演 | [digital-twin.md](./digital-twin.md) |

## 服务依赖关系

```
┌─────────────────────────────────────────────────────────────────────┐
│                       服务依赖关系图                                  │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│   data-ingestion ──┬──▶ time-series ──┐                            │
│                    │                   │                            │
│                    ├──▶ vision ────────┼──▶ topology ──┬──▶ consistency
│                    │                   │               │            │
│                    └──▶ nlp ───────────┘               │            │
│                                                        │            │
│                                                        ├──▶ knowledge
│                                                        │            │
│                                                        └──▶ digital-twin
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

---

[下一章：数据模型规范](../04_data_models.md)
