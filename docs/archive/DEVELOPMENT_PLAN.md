# 开发计划

## 1. 开发阶段总览

| 阶段 | 名称 | 周期 | 核心目标 |
|-----|------|-----|---------|
| Phase 1 | 基础设施与感知层 | M1-M6 | 完成基础设施搭建和GMCP核心能力 |
| Phase 2 | 决策层核心能力 | M7-M12 | 完成ISDP核心能力和LLM微调 |
| Phase 3 | 执行层与故障层 | M13-M18 | 完成自主巡航和FCDS核心能力 |
| Phase 4 | 协同决策与集成 | M19-M24 | 系统集成、测试和部署 |

---

## Phase 1: 基础设施与感知层 (M1-M6)

### Sprint 1.1: 基础设施搭建 (M1-M2)

#### 1.1.1 Kubernetes集群部署
**任务描述**: 搭建生产级Kubernetes集群

**详细任务**:
- [ ] 集群规划与资源评估
  - 节点规格确定 (Master 3节点, Worker 6+节点, GPU 2+节点)
  - 网络规划 (Pod CIDR, Service CIDR)
  - 存储规划 (本地存储, 分布式存储)
- [ ] 集群部署
  - 使用kubeadm或RKE2部署
  - 配置高可用etcd
  - 部署Calico网络插件
- [ ] 基础组件部署
  - Ingress Controller (Kong)
  - Cert-Manager (证书管理)
  - Metrics Server
  - Prometheus + Grafana (监控)
- [ ] GPU支持
  - NVIDIA GPU Operator安装
  - GPU资源调度配置

**技术栈**: Kubernetes 1.28+, Helm 3, Harbor

**交付物**:
- 生产级K8s集群
- 基础监控体系
- GPU调度能力

---

#### 1.1.2 消息中间件部署
**任务描述**: 部署Kafka消息队列集群

**详细任务**:
- [ ] Kafka集群部署
  - 3节点Kafka集群
  - Zookeeper集群或KRaft模式
  - 配置Topic自动创建策略
- [ ] Schema Registry部署
  - Confluent Schema Registry
  - Avro Schema定义
- [ ] Topic规划
  ```
  scada-raw          # SCADA原始数据
  pmu-raw            # PMU原始数据
  protection-events  # 保护动作事件
  switch-events      # 开关变位事件
  diagram-updates    # 图纸更新
  ledger-updates     # 台账更新
  feature-vectors    # 特征向量
  topology-updates   # 拓扑更新
  ```
- [ ] Kafka Connect配置
  - JDBC Source Connector
  - Debezium CDC Connector

**技术栈**: Apache Kafka 3.5+, Confluent Platform

**交付物**:
- Kafka集群
- Topic规划文档
- Connect配置

---

#### 1.1.3 数据存储层部署
**任务描述**: 部署多种数据库集群

**详细任务**:
- [ ] PostgreSQL集群
  - Patroni高可用方案
  - 主从复制配置
  - 连接池(PgBouncer)
- [ ] TimescaleDB集群
  - 时序数据分区策略
  - 数据保留策略
  - 连续聚合配置
- [ ] Neo4j集群
  - 因果集群(3节点)
  - APOC插件
  - 索引规划
- [ ] Milvus集群
  - 分布式部署(Milvus Cluster)
  - 依赖(etcd, MinIO)部署
  - Collection规划
- [ ] Redis集群
  - Redis Cluster模式
  - 持久化配置
  - 哨兵监控

**技术栈**: PostgreSQL 15, TimescaleDB 2.x, Neo4j 5, Milvus 2.3, Redis 7

**交付物**:
- 数据库集群
- 备份恢复方案
- 监控配置

---

#### 1.1.4 GPU推理服务部署
**任务描述**: 部署Triton Inference Server

**详细任务**:
- [ ] Triton部署
  - Kubernetes Deployment配置
  - GPU资源分配
  - 模型仓库结构设计
- [ ] 模型格式支持
  - PyTorch模型转换
  - ONNX模型优化
  - TensorRT编译
- [ ] 推理优化
  - 动态Batching配置
  - 模型并发配置
  - 内存优化

**技术栈**: Triton Inference Server 23.x, TensorRT

**交付物**:
- Triton推理服务
- 模型部署流程
- 性能基准

---

### Sprint 1.2: GMCP数据接入层 (M2-M3)

#### 1.2.1 SCADA/PMU数据适配器
**任务描述**: 开发SCADA/PMU数据接入服务

**详细任务**:
- [ ] 协议适配器开发
  - IEC 61850解析
  - IEC 104解析
  - DNP3解析(可选)
- [ ] 数据采集服务
  ```python
  # 服务结构
  services/gmcp/data_ingestion/
  ├── src/
  │   ├── adapters/
  │   │   ├── iec61850_adapter.py
  │   │   ├── iec104_adapter.py
  │   │   └── base_adapter.py
  │   ├── processors/
  │   │   ├── data_cleaner.py
  │   │   ├── normalizer.py
  │   │   └── validator.py
  │   ├── publishers/
  │   │   └── kafka_publisher.py
  │   └── main.py
  ├── tests/
  ├── Dockerfile
  └── requirements.txt
  ```
- [ ] 数据质量处理
  - 缺失值检测
  - 异常值过滤
  - 时间戳对齐
- [ ] Kafka发布
  - 消息格式定义(Avro)
  - 分区策略
  - 压缩配置

**技术栈**: Python, Kafka, Avro, AsyncIO

**交付物**:
- 数据接入服务
- 协议适配器
- 数据质量规则

---

#### 1.2.2 图纸解析服务
**任务描述**: 开发电网图纸自动解析服务

**详细任务**:
- [ ] 图纸预处理
  - PDF/CAD格式转换
  - 图像增强
  - 页面分割
- [ ] 符号检测模型
  - 数据标注(设备符号)
  - YOLOv8模型训练
  - 模型优化部署
- [ ] OCR识别
  - PaddleOCR集成
  - 文字区域定位
  - 识别结果后处理
- [ ] 结构解析
  - 连接关系推断
  - 拓扑结构提取
  - 属性信息关联

**技术栈**: YOLOv8, PaddleOCR, OpenCV, PyTorch

**交付物**:
- 图纸解析服务
- 符号检测模型
- 解析结果数据结构

---

#### 1.2.3 台账同步服务
**任务描述**: 开发设备台账数据同步服务

**详细任务**:
- [ ] CDC同步配置
  - Debezium配置
  - 表变更捕获
  - 增量同步策略
- [ ] 数据转换
  - 字段映射
  - 数据类型转换
  - 编码标准化
- [ ] 数据校验
  - 完整性检查
  - 一致性验证
  - 冲突处理

**技术栈**: Debezium, Kafka Connect, Python

**交付物**:
- CDC同步服务
- 数据映射规则
- 校验规则集

---

### Sprint 1.3: GMCP多模态编码器 (M3-M5)

#### 1.3.1 时序编码模型
**任务描述**: 训练SCADA/PMU时序编码器

**详细任务**:
- [ ] 数据准备
  - 历史数据收集
  - 数据清洗与对齐
  - 训练集/验证集划分
- [ ] 模型开发
  ```python
  # 模型结构
  class TemporalEncoder(nn.Module):
      def __init__(self, input_dim, d_model, nhead, num_layers):
          self.embedding = nn.Linear(input_dim, d_model)
          self.pos_encoding = PositionalEncoding(d_model)
          self.transformer = nn.TransformerEncoder(
              nn.TransformerEncoderLayer(d_model, nhead),
              num_layers
          )
          self.output_layer = nn.Linear(d_model, d_model)
  ```
- [ ] 模型训练
  - 预训练任务设计(MLM/对比学习)
  - 超参数调优
  - 模型评估
- [ ] 推理部署
  - ONNX导出
  - Triton配置
  - 性能测试

**技术栈**: PyTorch, Transformers, MLflow

**交付物**:
- 时序编码模型
- 训练代码
- 模型评估报告

---

#### 1.3.2 视觉编码模型
**任务描述**: 训练图纸/设备图像编码器

**详细任务**:
- [ ] 数据集构建
  - 图纸图像收集
  - 设备巡检图像收集
  - 数据标注
- [ ] 模型选型与训练
  - ViT-Base预训练权重
  - 领域微调
  - 对比学习增强
- [ ] 目标检测模型
  - YOLOv8训练配置
  - 设备符号类别定义
  - 模型评估

**技术栈**: PyTorch, Timm, Ultralytics

**交付物**:
- 视觉编码模型
- 检测模型
- 评估报告

---

#### 1.3.3 文本编码模型
**任务描述**: 训练电力领域文本编码器

**详细任务**:
- [ ] 语料准备
  - 电力规程文本
  - 运维记录文本
  - 台账描述文本
- [ ] 模型训练
  - 基于BERT继续预训练
  - 领域词汇扩展
  - MLM任务训练
- [ ] NER模型
  - 实体类别定义(设备、参数、动作等)
  - 标注数据准备
  - 模型训练

**技术栈**: Transformers, spaCy

**交付物**:
- 文本编码模型
- NER模型
- 领域词汇表

---

#### 1.3.4 多模态融合层
**任务描述**: 开发跨模态融合模块

**详细任务**:
- [ ] 投影层设计
  - 各模态投影到统一空间
  - 维度对齐
- [ ] 注意力融合
  - 跨模态注意力机制
  - 自适应权重学习
- [ ] 对比学习
  - 跨模态正负样本构建
  - 对比损失函数
  - 联合训练

**技术栈**: PyTorch

**交付物**:
- 融合模块代码
- 训练脚本
- 评估结果

---

### Sprint 1.4: GMCP拓扑识别引擎 (M4-M6)

#### 1.4.1 图神经网络模型
**任务描述**: 开发电网拓扑图神经网络

**详细任务**:
- [ ] 数据结构定义
  ```python
  # PyG数据结构
  class GridGraph(Data):
      node_features: Tensor  # 节点特征
      edge_index: Tensor     # 边索引
      edge_attr: Tensor      # 边属性
      node_type: Tensor      # 节点类型
  ```
- [ ] GNN模型开发
  ```python
  class TopologyGNN(nn.Module):
      def __init__(self):
          self.conv1 = GATConv(in_dim, hidden_dim, heads=4)
          self.conv2 = GATConv(hidden_dim*4, hidden_dim, heads=4)
          self.conv3 = GATConv(hidden_dim*4, out_dim, heads=1)

      def forward(self, x, edge_index, edge_attr):
          x = F.elu(self.conv1(x, edge_index, edge_attr))
          x = F.elu(self.conv2(x, edge_index, edge_attr))
          x = self.conv3(x, edge_index, edge_attr)
          return x
  ```
- [ ] 训练与评估
  - 节点分类任务
  - 边预测任务
  - 图分类任务

**技术栈**: PyTorch Geometric

**交付物**:
- GNN模型
- 训练代码
- 评估报告

---

#### 1.4.2 链路预测模型
**任务描述**: 开发拓扑补全链路预测模型

**详细任务**:
- [ ] SEAL模型实现
  - 子图提取
  - 节点标记
  - 分类器训练
- [ ] 训练数据构建
  - 正样本(已知边)
  - 负样本(随机采样)
- [ ] 模型评估
  - AUC-ROC
  - 精确率/召回率

**技术栈**: PyG, SEAL

**交付物**:
- 链路预测模型
- 评估结果

---

#### 1.4.3 拓扑服务API
**任务描述**: 开发拓扑查询与更新服务

**详细任务**:
- [ ] API设计
  ```yaml
  /api/v1/topology:
    GET: 查询当前拓扑
    POST: 拓扑更新请求
  /api/v1/topology/{node_id}:
    GET: 查询节点信息
  /api/v1/topology/predict:
    POST: 拓扑预测
  ```
- [ ] 服务开发
  - FastAPI应用
  - 数据库集成(Neo4j)
  - 缓存集成(Redis)
- [ ] 测试与部署

**技术栈**: FastAPI, Neo4j, Redis

**交付物**:
- 拓扑服务
- API文档
- 测试用例

---

## Phase 2: 决策层核心能力 (M7-M12)

### Sprint 2.1: GMCP图实校验引擎 (M7-M8)

#### 2.1.1 异常检测模型
- [ ] 基于对比学习的异常检测
- [ ] 时序异常检测(量测突变)
- [ ] 拓扑异常检测(结构异常)

#### 2.1.2 规则推理引擎
- [ ] Drools规则引擎集成
- [ ] 电网约束规则编写
  - 电压等级匹配规则
  - 潮流方向约束规则
  - N-1安全校验规则
  - 保护配合规则
- [ ] 规则库管理

#### 2.1.3 神经符号融合
- [ ] 神经网络异常分数
- [ ] 规则违反检测
- [ ] 融合决策机制

---

### Sprint 2.2: ISDP调度大模型 (M7-M10)

#### 2.2.1 领域预训练
- [ ] 电力语料收集
  - 调度规程
  - 运行日志
  - 操作票历史
  - 技术文档
- [ ] 继续预训练
  - Qwen2.5基座模型
  - 电力领域语料注入
  - 训练监控

#### 2.2.2 指令微调
- [ ] 指令数据构建
  - 调度指令-响应对
  - 多轮对话数据
  - 票据生成数据
- [ ] LoRA微调
  - LLaMA-Factory配置
  - 训练参数调优
  - 评估与迭代

#### 2.2.3 RAG系统构建
- [ ] 知识库构建
  - 规程文档处理
  - 向量化索引
  - Milvus入库
- [ ] 检索链设计
  - LangChain集成
  - 检索策略
  - 重排序配置
- [ ] RAG评估
  - 检索准确率
  - 生成质量评估

#### 2.2.4 模型部署优化
- [ ] vLLM部署
  - PagedAttention配置
  - 量化配置(INT8)
  - 批处理优化
- [ ] 性能测试
  - 吞吐量测试
  - 延迟测试
  - 并发测试

---

### Sprint 2.3: ISDP智能编排框架 (M9-M11)

#### 2.3.1 知识图谱构建
- [ ] 本体设计
  - 设备类层次
  - 关系类型
  - 属性定义
- [ ] 数据导入
  - 台账数据转换
  - 拓扑数据导入
  - 规程知识抽取
- [ ] 查询接口

#### 2.3.2 Multi-Agent框架
- [ ] LangGraph集成
  - 状态图定义
  - 节点实现
  - 边条件定义
- [ ] Agent实现
  - 意图解析Agent
  - 方式规划Agent
  - 检修协调Agent
  - 安全校核Agent
- [ ] 协同测试

#### 2.3.3 优化求解器
- [ ] OR-Tools集成
- [ ] 约束建模
- [ ] 求解配置

#### 2.3.4 数字孪生仿真
- [ ] PandaPower集成
- [ ] 仿真接口
- [ ] 结果验证

---

### Sprint 2.4: ISDP风险校核模块 (M11-M12)

#### 2.4.1 潮流计算服务
- [ ] PandaPower封装
- [ ] 批量计算支持
- [ ] 结果缓存

#### 2.4.2 安全校核引擎
- [ ] N-1校核实现
- [ ] N-2校核实现
- [ ] 稳定性评估

#### 2.4.3 规程校核引擎
- [ ] 规程规则库
- [ ] 校核接口
- [ ] 结果报告

---

## Phase 3: 执行层与故障层 (M13-M18)

### Sprint 3.1: ISDP票据生成模块 (M13-M14)

#### 3.1.1 票据模板引擎
- [ ] 模板设计
- [ ] 动态填充
- [ ] 格式标准化

#### 3.1.2 LLM语义生成
- [ ] 票据生成提示词
- [ ] Few-shot学习
- [ ] 生成质量评估

#### 3.1.3 多维校核集成
- [ ] 拓扑校核
- [ ] 顺序校核
- [ ] 安全校核

---

### Sprint 3.2: ISDP自主巡航引擎 (M14-M16)

#### 3.2.1 任务图谱建模
- [ ] DAG数据结构
- [ ] 状态机设计
- [ ] 持久化方案

#### 3.2.2 执行Agent群
- [ ] 状态感知Agent
- [ ] 执行监护Agent
- [ ] 风险预警Agent
- [ ] 应急协同Agent

#### 3.2.3 授权与审计
- [ ] RBAC权限模型
- [ ] 审计日志
- [ ] 追踪系统

#### 3.2.4 知识回流机制
- [ ] 执行结果收集
- [ ] 知识更新
- [ ] 模型微调

---

### Sprint 3.3: FCDS故障态势感知 (M15-M16)

#### 3.3.1 告警融合引擎
- [ ] Flink CEP规则
- [ ] 告警关联
- [ ] 去重去噪

#### 3.3.2 ST-GNN定位模型
- [ ] 时空编码器
- [ ] 故障定位头
- [ ] 影响评估

---

### Sprint 3.4: FCDS故障诊断引擎 (M16-M18)

#### 3.4.1 神经网络诊断
- [ ] 故障模式分类
- [ ] 特征提取
- [ ] 模型训练

#### 3.4.2 符号规则诊断
- [ ] 保护逻辑规则
- [ ] 因果推理
- [ ] 规则库

---

## Phase 4: 协同决策与集成 (M19-M24)

### Sprint 4.1: FCDS协同决策框架 (M19-M21)

#### 4.1.1 MARL算法实现
- [ ] MAPPO实现
- [ ] 奖励函数设计
- [ ] 训练环境

#### 4.1.2 仿真环境构建
- [ ] Gymnasium环境
- [ ] 电网仿真接口
- [ ] 故障注入

#### 4.1.3 方案评估排序
- [ ] 评估指标
- [ ] 排序算法
- [ ] 可视化

#### 4.1.4 LLM方案解释
- [ ] 解释生成
- [ ] 可视化呈现

---

### Sprint 4.2: 系统集成测试 (M21-M23)

#### 4.2.1 单元测试
- [ ] 各模块单测
- [ ] 覆盖率检查

#### 4.2.2 集成测试
- [ ] 跨服务测试
- [ ] 端到端测试

#### 4.2.3 性能测试
- [ ] 负载测试
- [ ] 压力测试

#### 4.2.4 安全测试
- [ ] 安全扫描
- [ ] 渗透测试

---

### Sprint 4.3: 示范部署与验收 (M23-M24)

#### 4.3.1 现场环境部署
- [ ] 环境准备
- [ ] 服务部署
- [ ] 数据迁移

#### 4.3.2 数据对接调试
- [ ] 接口联调
- [ ] 数据验证

#### 4.3.3 功能验证测试
- [ ] 场景测试
- [ ] 用户验收

#### 4.3.4 项目验收
- [ ] 文档整理
- [ ] 培训交付
- [ ] 验收报告

---

## 3. 依赖关系图

```
基础设施搭建 (1.1)
     │
     ├─→ 数据接入层 (1.2) ─→ 多模态编码器 (1.3) ─→ 拓扑识别引擎 (1.4)
     │                                                    │
     │                                                    ↓
     │                                            图实校验引擎 (2.1)
     │
     ├─→ 调度大模型 (2.2) ─→ 智能编排框架 (2.3) ─→ 风险校核模块 (2.4)
     │                                                    │
     │                                                    ↓
     │                                           票据生成模块 (3.1)
     │                                                    │
     │                                                    ↓
     │                                           自主巡航引擎 (3.2)
     │
     └─→ 故障态势感知 (3.3) ─→ 故障诊断引擎 (3.4) ─→ 协同决策框架 (4.1)
                                                          │
                                                          ↓
                                                   系统集成测试 (4.2)
                                                          │
                                                          ↓
                                                   示范部署验收 (4.3)
```

---

## 4. 风险与应对

| 风险 | 影响 | 概率 | 应对措施 |
|-----|-----|-----|---------|
| LLM效果不达预期 | 高 | 中 | 增加微调数据、优化Prompt、RAG增强 |
| 数据质量问题 | 高 | 高 | 数据治理、质量监控、人工校验 |
| 性能瓶颈 | 中 | 中 | 模型优化、缓存策略、异步处理 |
| 系统安全问题 | 高 | 低 | 安全审计、多级授权、回退机制 |
| 进度延期 | 中 | 中 | 敏捷迭代、优先级调整、资源增援 |
