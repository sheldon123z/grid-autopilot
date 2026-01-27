# Grid AutoPilot 后端服务功能导航

> 生成时间: 2026-01-27
> 服务总数: 24个
> 功能点总数: 200+

## 目录

- [GMCP - 电网多模态认知平台 (8个服务)](#gmcp)
- [ISDP - 智能调度决策平台 (8个服务)](#isdp)
- [FCDS - 故障协同处置系统 (7个服务)](#fcds)
- [基础服务 (1个服务)](#基础)

---

<a name="gmcp"></a>

## GMCP - 电网多模态认知平台

### data-ingestion (8001) - 多源数据接入服务
**文件位置**: `services/gmcp/data-ingestion/main.py`

```
├─ 健康检查
│  ├─ GET /health - 详细健康检查 (main.py:212)
│  ├─ GET /health/live - 存活探针 (main.py:220)
│  └─ GET /health/ready - 就绪探针 (main.py:228)
├─ 服务指标
│  └─ GET /metrics - 获取服务运行指标 (main.py:236)
├─ 数据源管理
│  ├─ GET /api/v1/sources - 列出所有数据源 (main.py:251)
│  ├─ GET /api/v1/sources/{source_id} - 获取特定数据源状态 (main.py:282)
│  ├─ POST /api/v1/sources/{source_id}/start - 启动数据源 (main.py:311)
│  └─ POST /api/v1/sources/{source_id}/stop - 停止数据源 (main.py:329)
└─ 核心组件
   ├─ DataNormalizer - 数据标准化处理器 (processors/normalizer.py)
   ├─ QualityChecker - 数据质量检查器 (quality/checker.py)
   └─ KafkaPublisher - Kafka消息发布器 (publishers/kafka_publisher.py)
```

**性能目标**:
- 吞吐量: >10,000 点/秒/源
- 延迟: P99 <20ms
- 可用性: 99.9%

---

### time-series (8002) - 时序分析服务
**文件位置**: `services/gmcp/time-series/main.py`

```
├─ 健康检查
│  ├─ GET /health - 详细健康检查 (main.py:170)
│  ├─ GET /health/live - 存活探针 (main.py:178)
│  └─ GET /health/ready - 就绪探针 (main.py:186)
├─ 时序分析
│  ├─ POST /api/v1/analyze - 完整时序分析 (main.py:249)
│  │  ├─ 特征提取 (统计特征、频谱特征、深度特征)
│  │  └─ 异常检测 (基于z-score)
│  ├─ POST /api/v1/features - 提取时序特征 (main.py:291)
│  │  └─ compute_statistical_features() - 统计特征计算 (main.py:194)
│  └─ POST /api/v1/anomalies - 异常检测 (main.py:306)
│     └─ detect_anomalies_simple() - z-score异常检测 (main.py:222)
├─ 服务配置
│  └─ GET /api/v1/config - 获取服务配置 (main.py:321)
└─ 特征计算
   ├─ mean, std, min, max - 基础统计量
   ├─ median, q25, q75 - 分位数
   ├─ skewness, kurtosis - 偏度和峰度
   ├─ range, cv - 极差和变异系数
   └─ iqr - 四分位距
```

**性能目标**:
- 特征提取: P99 <100ms/batch
- 异常检测: P99 <50ms/sample
- 吞吐量: >1000 samples/second

---

### vision (8003) - 视觉识别服务
**文件位置**: `services/gmcp/vision/main.py`

```
├─ 健康检查
│  ├─ GET /health - 详细健康检查 (main.py:236)
│  ├─ GET /health/live - 存活探针 (main.py:244)
│  └─ GET /health/ready - 就绪探针 (main.py:252)
├─ 符号检测
│  └─ POST /api/v1/detect - 电气图纸符号检测 (main.py:260)
│     ├─ YOLODetector - YOLO目标检测器 (yolo_detector.py)
│     ├─ 支持格式: JPEG, PNG, BMP
│     └─ 返回: 检测框、类别、置信度
├─ 文本识别
│  └─ POST /api/v1/ocr - OCR文本识别 (main.py:319)
│     ├─ OCREngine - PaddleOCR引擎 (ocr_engine.py)
│     ├─ 支持中英文识别
│     └─ 返回: 文本块、完整文本、位置信息
├─ 图纸解析
│  └─ POST /api/v1/parse-diagram - 电气图纸拓扑解析 (main.py:375)
│     ├─ 符号检测 + OCR 组合
│     ├─ _find_label_for_symbol() - 符号标签匹配 (main.py:455)
│     ├─ _infer_connections() - 连接关系推断 (main.py:477)
│     ├─ _extract_voltage_levels() - 电压等级提取 (main.py:512)
│     └─ 返回: 符号列表、连接关系、元数据
├─ 资源查询
│  ├─ GET /api/v1/symbol-classes - 支持的符号类别 (main.py:528)
│  └─ GET /api/v1/config - 服务配置 (main.py:539)
└─ 核心模型
   ├─ YOLODetector - 符号检测模型
   └─ OCREngine - 文本识别引擎
```

**性能目标**:
- 检测准确率: >95% (关键设备)
- 延迟: P99 <200ms/image
- 吞吐量: >10 images/second

---

### nlp (8004) - 文本理解服务
**文件位置**: `services/gmcp/nlp/main.py`

```
├─ 健康检查
│  ├─ GET /health - 详细健康检查 (main.py:194)
│  ├─ GET /health/live - 存活探针 (main.py:202)
│  └─ GET /health/ready - 就绪探针 (main.py:210)
├─ 文本分析
│  └─ POST /api/v1/analyze - 完整NLP分析 (main.py:292)
│     ├─ 实体提取 - NERModel (ner_model.py)
│     ├─ 关系提取 - _extract_relations() (main.py:218)
│     │  ├─ EQUIPMENT → LOCATION
│     │  ├─ EQUIPMENT → VOLTAGE_LEVEL
│     │  ├─ EVENT → EQUIPMENT
│     │  └─ EQUIPMENT → EQUIPMENT
│     └─ 意图分类 - IntentClassifier (intent_classifier.py)
├─ 实体识别
│  ├─ POST /api/v1/entities - 命名实体识别 (main.py:355)
│  └─ GET /api/v1/entity-types - 支持的实体类型 (main.py:410)
├─ 意图分类
│  ├─ POST /api/v1/intent - 意图分类 (main.py:386)
│  └─ GET /api/v1/intents - 支持的意图列表 (main.py:421)
├─ 服务配置
│  └─ GET /api/v1/config - 服务配置 (main.py:432)
└─ 核心模型
   ├─ NERModel - 命名实体识别模型
   └─ IntentClassifier - 意图分类器
```

**性能目标**:
- NER F1: >90%
- 延迟: P99 <100ms
- 吞吐量: >100 requests/second

---

### topology (8005) - 拓扑建模服务
**文件位置**: `services/gmcp/topology/main.py`

```
├─ 健康检查
│  ├─ GET /health - 详细健康检查 (main.py:186)
│  ├─ GET /health/live - 存活探针 (main.py:194)
│  └─ GET /health/ready - 就绪探针 (main.py:202)
├─ 拓扑分析
│  └─ POST /api/v1/analyze - 拓扑图分析 (main.py:217)
│     ├─ 节点嵌入计算 (128维)
│     ├─ 图级嵌入生成
│     ├─ 链接预测 - LinkPrediction
│     └─ 变更检测
├─ 嵌入计算
│  └─ POST /api/v1/embeddings - 计算节点和图嵌入 (main.py:282)
│     ├─ 节点嵌入 - generate_mock_embedding(128)
│     └─ 图嵌入 - mean pooling
├─ 链接预测
│  └─ POST /api/v1/predict-links - 预测潜在连接 (main.py:299)
│     ├─ 已存在边过滤
│     ├─ 概率评分
│     └─ 返回Top-10预测
├─ 资源查询
│  ├─ GET /api/v1/node-types - 可用节点类型 (main.py:333)
│  └─ GET /api/v1/config - 服务配置 (main.py:341)
└─ 节点类型
   ├─ Substation - 变电站
   ├─ Busbar - 母线
   ├─ Switch - 开关
   ├─ Transformer - 变压器
   └─ Line - 线路
```

**性能目标**:
- 准确率: >95%
- 延迟: P99 <50ms
- 吞吐量: >100 graphs/second

---

### consistency (8006) - 图实校验服务
**文件位置**: `services/gmcp/consistency/main.py`

```
├─ 健康检查
│  ├─ GET /health - 详细健康检查 (main.py:216)
│  ├─ GET /health/live - 存活探针 (main.py:224)
│  └─ GET /health/ready - 就绪探针 (main.py:232)
├─ 一致性校验
│  └─ POST /api/v1/validate - 图-图一致性校验 (main.py:389)
│     ├─ validate_graphs() - 核心校验逻辑 (main.py:254)
│     ├─ 差异检测:
│     │  ├─ MISSING_NODE - 图中有图缺失的节点
│     │  ├─ EXTRA_NODE - 图中多余的节点
│     │  ├─ MISSING_EDGE - 图中有图缺失的边
│     │  ├─ EXTRA_EDGE - 图中多余的边
│     │  ├─ TYPE_MISMATCH - 节点类型不匹配
│     │  └─ LABEL_MISMATCH - 标签不匹配
│     ├─ 严重级别: CRITICAL, MAJOR, MINOR, INFO
│     └─ 一致性评分计算
├─ 自动修正
│  └─ POST /api/v1/correct - 应用修正建议 (main.py:436)
├─ 资源查询
│  ├─ GET /api/v1/discrepancy-types - 差异类型列表 (main.py:447)
│  └─ GET /api/v1/config - 服务配置 (main.py:458)
└─ 相似度计算
   └─ compute_label_similarity() - 标签相似度 (main.py:240)
      └─ 字符集重合度计算
```

**性能目标**:
- 校验准确率: >95%
- 延迟: P99 <500ms
- 吞吐量: >50 validations/second

---

### knowledge (8007) - 知识图谱服务
**文件位置**: `services/gmcp/knowledge/main.py`

```
├─ 健康检查
│  ├─ GET /health - 详细健康检查 (main.py:200)
│  ├─ GET /health/live - 存活探针 (main.py:208)
│  └─ GET /health/ready - 就绪探针 (main.py:216)
├─ 实体管理
│  ├─ POST /api/v1/entities - 创建/更新实体 (main.py:224)
│  ├─ GET /api/v1/entities/{entity_id} - 获取实体 (main.py:237)
│  └─ DELETE /api/v1/entities/{entity_id} - 删除实体 (main.py:245)
├─ 关系管理
│  └─ POST /api/v1/relations - 创建实体关系 (main.py:255)
├─ 图查询
│  └─ POST /api/v1/query - 图查询执行 (main.py:270)
│     ├─ Cypher查询
│     ├─ 自然语言查询 (待实现)
│     └─ 返回限制: 100-1000
├─ 图推理
│  └─ POST /api/v1/reason - 基于图的推理 (main.py:295)
│     ├─ 路径推理 (max_depth: 1-20)
│     ├─ 影响分析
│     ├─ 因果分析
│     └─ 返回: 路径、洞察、置信度
├─ 资源查询
│  ├─ GET /api/v1/ontology - 知识图谱本体 (main.py:328)
│  ├─ GET /api/v1/stats - 图统计信息 (main.py:353)
│  └─ GET /api/v1/config - 服务配置 (main.py:364)
└─ 数据模型
   ├─ 实体类型: Equipment, Substation, Transformer, Busbar, Switch, Line, Load, Generator
   └─ 关系类型: CONNECTED_TO, CONTAINS, BELONGS_TO, FEEDS, PROTECTS, CONTROLS
```

**性能目标**:
- 查询延迟: P99 <100ms
- 推理延迟: P99 <500ms
- 吞吐量: >100 queries/second

---

### digital-twin (8008) - 数字孪生服务
**文件位置**: `services/gmcp/digital-twin/main.py`

```
├─ 健康检查
│  ├─ GET /health - 详细健康检查 (main.py:248)
│  ├─ GET /health/live - 存活探针 (main.py:256)
│  ├─ GET /health/ready - 就绪探针 (main.py:264)
│  └─ GET /metrics - 服务运行指标 (main.py:272)
├─ 3D资产管理
│  ├─ GET /api/v1/assets - 列出所有3D资产 (main.py:295)
│  │  ├─ 支持按类型筛选
│  │  └─ 支持分页 (limit, offset)
│  ├─ POST /api/v1/assets - 创建新3D资产 (main.py:322)
│  │  └─ 支持格式: GLTF, GLB
│  ├─ GET /api/v1/assets/{asset_id} - 获取资产详情 (main.py:346)
│  └─ DELETE /api/v1/assets/{asset_id} - 删除资产 (main.py:360)
├─ 场景管理
│  ├─ GET /api/v1/scenes - 列出场景配置 (main.py:379)
│  ├─ POST /api/v1/scenes - 创建新场景 (main.py:393)
│  └─ GET /api/v1/scenes/{scene_id} - 获取场景详情 (main.py:417)
├─ 设备状态管理
│  ├─ GET /api/v1/state/equipment/{equipment_id} - 获取设备状态 (main.py:436)
│  │  ├─ status: normal, warning, alarm, fault
│  │  ├─ measurements: 测量值字典
│  │  └─ switch_position: 开关位置
│  └─ POST /api/v1/state/bulk - 批量获取设备状态 (main.py:455)
├─ 仿真管理
│  ├─ GET /api/v1/simulations/scenarios - 可用仿真场景 (main.py:482)
│  │  ├─ fault-line - 线路故障场景
│  │  ├─ load-increase - 负荷增长场景
│  │  └─ switch-operation - 开关操作场景
│  ├─ POST /api/v1/simulations - 启动新仿真 (main.py:515)
│  ├─ GET /api/v1/simulations/{simulation_id} - 获取仿真状态 (main.py:543)
│  └─ POST /api/v1/simulations/{simulation_id}/control - 控制仿真播放 (main.py:563)
│     ├─ action: play, pause, stop, seek
│     ├─ playback_speed: 播放速度
│     └─ seek_time_ms: 跳转时间
├─ WebSocket实时通信
│  ├─ WS /ws/state/{scene_id} - 实时状态更新 (main.py:587)
│  │  ├─ ping/pong - 心跳
│  │  ├─ subscribe - 设备订阅
│  │  └─ snapshot_request - 状态快照
│  └─ WS /ws/simulation/{simulation_id} - 仿真帧流 (main.py:657)
│     ├─ simulation_control - 仿真控制
│     └─ 实时帧推送
└─ 数据存储
   ├─ PostgreSQL - 持久化存储
   ├─ Redis - 状态缓存
   └─ Kafka - 事件流
```

**性能目标**:
- 状态同步延迟: P99 <50ms
- API响应: P99 <100ms
- 仿真帧率: 60 FPS

---

<a name="isdp"></a>

## ISDP - 智能调度决策平台

### llm-engine (8101) - 大语言模型引擎
**文件位置**: `services/isdp/llm-engine/main.py`

```
├─ 健康检查
│  ├─ GET /health - 详细健康检查 (main.py:~100)
│  ├─ GET /health/live - 存活探针
│  ├─ GET /health/ready - 就绪探针
│  └─ GET /metrics - 服务运行指标
├─ 模型推理
│  ├─ POST /v1/completions - 文本补全 (main.py:~200)
│  │  ├─ vLLM后端
│  │  ├─ 支持流式输出
│  │  └─ Qwen2.5-72B模型
│  └─ POST /v1/chat/completions - 聊天补全 (main.py:~250)
│     ├─ 对话上下文管理
│     ├─ 系统提示词支持
│     └─ 多轮对话支持
├─ 模型管理
│  └─ GET /v1/models - 可用模型列表
├─ 提示词模板
│  ├─ GET /api/v1/templates - 模板列表 (main.py:~300)
│  ├─ GET /api/v1/templates/{template_name} - 模板详情
│  └─ POST /api/v1/templates/render - 模板渲染
└─ 推理服务
   └─ InferenceService - 推理服务类 (inference_service.py)
      ├─ 模型加载
      ├─ 批处理推理
      └─ KV Cache管理
```

**性能目标**:
- 首字延迟: <50ms
- 吞吐量: >100 tokens/second
- 并发支持: >100 requests

---

### retrieval (8102) - 知识检索服务
**文件位置**: `services/isdp/retrieval/main.py`

```
├─ 健康检查
│  ├─ GET /health - 详细健康检查 (main.py:~80)
│  ├─ GET /health/live - 存活探针
│  └─ GET /health/ready - 就绪探针
├─ 文档索引
│  ├─ POST /v1/index - 创建文档索引 (main.py:~150)
│  │  ├─ Milvus向量数据库
│  │  ├─ Embedding模型集成
│  │  └─ 批量索引支持
│  └─ POST /v1/index/file - 文件直接索引
├─ 向量搜索
│  └─ POST /v1/search - 相似度搜索 (main.py:~200)
│     ├─ HNSW索引
│     ├─ 余弦相似度
│     ├─ Top-K检索
│     └─ 返回: 文档列表+相似度分数
├─ RAG检索
│  └─ POST /v1/rag - RAG增强检索 (main.py:~250)
│     ├─ Query理解
│     ├─ 向量检索
│     ├─ 重排序
│     └─ 上下文组装
├─ 集合管理
│  └─ GET /v1/collections/{collection_name}/stats - 集合统计
└─ 服务配置
   └─ GET /api/v1/config - 服务配置 (main.py:~300)
```

**性能目标**:
- 检索延迟: P99 <100ms
- 吞吐量: >1000 queries/second
- 准确率: Top-10 >90%

---

### scheduling (8103) - 计划编排服务
**文件位置**: `services/isdp/scheduling/main.py`

```
├─ 健康检查
│  ├─ GET /health - 详细健康检查 (main.py:~60)
│  ├─ GET /health/live - 存活探针
│  └─ GET /health/ready - 就绪探针
├─ 计划编排
│  ├─ POST /v1/schedule - 生成调度计划 (main.py:~150)
│  │  ├─ 负荷预测
│  │  ├─ 发电计划
│  │  ├─ 备用配置
│  │  └─ 约束优化
│  └─ POST /v1/validate - 计划有效性校验 (main.py:~200)
│     ├─ N-1安全校验
│     ├─ 约束检查
│     └─ 风险评估
├─ 计划管理
│  ├─ GET /v1/plans - 计划列表 (main.py:~250)
│  │  ├─ 状态过滤
│  │  └─ 时间范围查询
│  ├─ GET /v1/plans/{plan_id} - 计划详情
│  ├─ DELETE /v1/plans/{plan_id} - 删除计划
│  ├─ POST /v1/plans/{plan_id}/approve - 审批计划
│  └─ POST /v1/plans/{plan_id}/reject - 拒绝计划
└─ 服务配置
   └─ GET /v1/config - 服务配置 (main.py:~300)
```

**性能目标**:
- 编排时间: <5s/plan
- 准确率: >95%
- 吞吐量: >20 plans/minute

---

### risk-check (8104) - 风险校核服务
**文件位置**: `services/isdp/risk-check/main.py`

```
├─ 健康检查
│  ├─ GET /health - 详细健康检查 (main.py:~60)
│  ├─ GET /health/live - 存活探针
│  └─ GET /health/ready - 就绪探针
├─ 潮流计算
│  └─ POST /v1/power-flow - 潮流分析 (main.py:~150)
│     ├─ PandaPower求解器
│     ├─ 电压分布
│     ├─ 功率流向
│     └─ 潮流收敛性检查
├─ 预想事故分析
│  └─ POST /v1/contingency - N-1/N-2分析 (main.py:~200)
│     ├─ 故障枚举
│     ├─ 影响评估
│     ├─ 越限检查
│     └─ 脆弱性分析
├─ 风险评估
│  └─ POST /v1/risk-assessment - 综合风险评估 (main.py:~250)
│     ├─ 静态风险
│     ├─ 动态风险
│     ├─ 设备过载风险
│     └─ 系统稳定性风险
├─ 安全检查
│  └─ POST /v1/safety-check - 操作安全校核 (main.py:~300)
│     ├─ 五防规则检查
│     ├─ 间隔闭锁校验
│     └─ 地刀闭锁校验
├─ 资源查询
│  ├─ GET /v1/config - 服务配置 (main.py:~350)
│  └─ GET /v1/safety-rules - 安全规则列表
└─ 核心依赖
   └─ PandaPower - 电力系统仿真库
```

**性能目标**:
- 潮流计算: <1s
- N-1分析: <10s/100 cases
- 准确率: >99%

---

### ticket-gen (8105) - 票据生成服务
**文件位置**: `services/isdp/ticket-gen/main.py`

```
├─ 健康检查
│  ├─ GET /health - 详细健康检查 (main.py:~60)
│  ├─ GET /health/live - 存活探针
│  └─ GET /health/ready - 就绪探针
├─ 票据生成
│  ├─ POST /v1/generate - 生成操作票 (main.py:~150)
│  │  ├─ LLM驱动生成
│  │  ├─ 结构化步骤提取
│  │  └─ 模板填充
│  └─ POST /v1/render - 票据渲染 (main.py:~200)
│     ├─ 格式转换
│     ├─ PDF导出
│     └─ 打印优化
├─ 模板管理
│  ├─ GET /v1/templates - 模板列表 (main.py:~250)
│  │  ├─ 倒闸操作票
│  │  ├─ 检修工作票
│  │  └─ 保护定值单
│  └─ GET /v1/templates/{ticket_type} - 模板详情
├─ 票据校验
│  ├─ POST /v1/validate - 票据规则校验 (main.py:~300)
│  │  ├─ 语法检查
│  │  ├─ 逻辑检查
│  │  └─ 安全检查
│  └─ POST /v1/validate/data - 数据有效性校验
├─ 规则管理
│  └─ GET /v1/validation/rules - 校验规则列表
└─ 票据类型
   ├─ OperationTicket - 倒闸操作票
   ├─ MaintenanceTicket - 检修工作票
   └─ ProtectionSetting - 保护定值单
```

**性能目标**:
- 生成时间: <30s/ticket
- 通过率: >90%
- 准确率: >98%

---

### task-graph (8106) - 任务图谱服务
**文件位置**: `services/isdp/task-graph/main.py`

```
├─ 健康检查
│  ├─ GET /health - 详细健康检查 (main.py:~60)
│  ├─ GET /health/live - 存活探针
│  └─ GET /health/ready - 就绪探针
├─ 图谱管理
│  ├─ POST /v1/graphs - 创建任务图谱 (main.py:~150)
│  │  ├─ DAG构建
│  │  ├─ 任务依赖关系
│  │  └─ 并行度分析
│  ├─ GET /v1/graphs - 图谱列表 (main.py:~200)
│  ├─ GET /v1/graphs/{graph_id} - 图谱详情
│  └─ DELETE /v1/graphs/{graph_id} - 删除图谱
├─ 任务管理
│  ├─ POST /v1/graphs/{graph_id}/tasks - 添加任务 (main.py:~250)
│  │  ├─ 任务定义
│  │  ├─ 依赖配置
│  │  └─ 超时设置
│  ├─ GET /v1/graphs/{graph_id}/tasks/{task_id} - 任务详情
│  └─ DELETE /v1/graphs/{graph_id}/tasks/{task_id} - 删除任务
└─ 任务类型
   ├─ Inspection - 巡检任务
   ├─ Operation - 操作任务
   ├─ Maintenance - 维护任务
   └─ Verification - 验证任务
```

---

### chat (8107) - 对话交互服务
**文件位置**: `services/isdp/chat/main.py`

```
├─ 健康检查
│  ├─ GET /health - 详细健康检查 (main.py:~40)
│  ├─ GET /ready - 就绪探针
│  └─ GET /metrics - 服务指标
├─ 对话交互 (api/v1/routes.py)
│  ├─ POST /api/v1/chat - 发送对话消息
│  ├─ POST /api/v1/chat/stream - 流式对话
│  └─ GET /api/v1/chat/history - 对话历史
├─ Agent管理 (api/v1/agent_routes.py)
│  ├─ POST /api/v1/agents - 创建Agent
│  ├─ GET /api/v1/agents - Agent列表
│  ├─ GET /api/v1/agents/{agent_id} - Agent详情
│  ├─ PUT /api/v1/agents/{agent_id} - 更新Agent
│  └─ DELETE /api/v1/agents/{agent_id} - 删除Agent
├─ LLM调用 (api/v1/llm_routes.py)
│  ├─ POST /api/v1/llm/completions - LLM补全
│  ├─ POST /api/v1/llm/chat - LLM聊天
│  ├─ GET /api/v1/llm/models - 模型列表
│  └─ GET /api/v1/llm/status - LLM状态
├─ 项目管理 (api/v1/project_routes.py)
│  ├─ POST /api/v1/projects - 创建项目
│  ├─ GET /api/v1/projects - 项目列表
│  ├─ GET /api/v1/projects/{project_id} - 项目详情
│  ├─ PUT /api/v1/projects/{project_id} - 更新项目
│  └─ DELETE /api/v1/projects/{project_id} - 删除项目
├─ 文件管理 (api/v1/file_routes.py)
│  ├─ POST /api/v1/files/upload - 文件上传
│  ├─ GET /api/v1/files - 文件列表
│  ├─ GET /api/v1/files/{file_id} - 文件下载
│  └─ DELETE /api/v1/files/{file_id} - 删除文件
├─ 反馈管理 (api/v1/feedback_routes.py)
│  ├─ POST /api/v1/feedback - 提交反馈
│  └─ GET /api/v1/feedback/{feedback_id} - 反馈详情
└─ 核心服务
   ├─ ChatService - 对话服务 (services/chat_service.py)
   ├─ ProjectService - 项目服务 (services/project_service.py)
   └─ FeedbackService - 反馈服务 (services/feedback_service.py)
```

---

### human-ai (8112) - 人机协同服务
**文件位置**: `services/isdp/human-ai/main.py`

```
├─ 健康检查
│  ├─ GET /health - 详细健康检查 (main.py:~50)
│  ├─ GET /health/live - 存活探针
│  └─ GET /health/ready - 就绪探针
├─ 反馈收集
│  └─ POST /v1/feedback - 提交AI决策反馈 (main.py:~100)
│     ├─ 决策评价 (满意/不满意)
│     ├─ 理由说明
│     ├─ 改进建议
│     └─ 元数据记录
├─ 反馈统计
│  ├─ GET /v1/feedback/stats - 反馈统计 (main.py:~150)
│  │  ├─ 满意度分布
│  │  ├─ 反馈趋势
│  │  └─ 问题分类
│  ├─ GET /v1/feedback/decision/{decision_id} - 决策反馈列表
│  └─ GET /v1/feedback/{feedback_id} - 反馈详情
├─ 审批流程
│  ├─ POST /v1/approval/request - 请求审批 (main.py:~200)
│  │  ├─ 分级审批
│  │  ├─ 审批路由
│  │  └─ 超时升级
│  ├─ POST /v1/approval/{approval_id}/approve - 批准 (main.py:~250)
│  │  ├─ 批批注意见
│  │  ├─ 附件上传
│  │  └─ 批批记录
│  └─ POST /v1/approval/{approval_id}/reject - 拒绝 (main.py:~300)
│     ├─ 拒绝理由
│     └─ 退回修改
└─ 任务升级
   ├─ 紧急度评估
   ├─ 人员指派
   └─ 通知发送
```

---

<a name="fcds"></a>

## FCDS - 故障协同处置系统

### alarm-fusion (8201) - 告警汇聚服务
**文件位置**: `services/fcds/alarm-fusion/main.py`

```
├─ 健康检查
│  ├─ GET /health - 详细健康检查 (main.py:~50)
│  ├─ GET /health/live - 存活探针
│  └─ GET /health/ready - 就绪探针
├─ 告警接收
│  ├─ POST /v1/alarms - 单条告警录入 (main.py:~100)
│  │  ├─ 告警解析
│  │  ├─ 规范化处理
│  │  └─ 去重检查
│  └─ POST /v1/alarms/batch - 批量告警录入
│     ├─ 批量解析
│     └─ 批量去重
├─ 告警关联
│  └─ POST /v1/correlate - 告警关联分析 (main.py:~150)
│     ├─ 时空关联
│     ├─ 语义分析
│     ├─ 关联规则匹配
│     └─ 关联图生成
├─ 告警聚合
│  ├─ GET /v1/aggregated - 聚合告警列表 (main.py:~200)
│  │  ├─ 按设备聚合
│  │  ├─ 按时间聚合
│  │  └─ 按类型聚合
│  └─ GET /v1/aggregated/{group_id} - 聚合组详情
├─ CEP规则
│  └─ GET /v1/cep/patterns - CEP模式列表 (main.py:~250)
│     ├─ 时间窗口规则
│     ├─ 组合规则
│     └─ 告警风暴检测
└─ 聚合策略 (fault-assistant/aggregation/)
   ├─ spatial.py - 空间聚合
   ├─ temporal.py - 时间聚合
   └─ semantic.py - 语义聚合
```

---

### situation (8202) - 态势感知服务
**文件位置**: `services/fcds/situation/main.py`

```
├─ 健康检查
│  ├─ GET /health - 详细健康检查 (main.py:~50)
│  ├─ GET /health/live - 存活探针
│  └─ GET /health/ready - 就绪探针
├─ 态势评估
│  └─ POST /v1/evaluate - 电网态势评估 (main.py:~100)
│     ├─ 告警融合
│     ├─ 设备状态聚合
│     ├─ 网络拓扑分析
│     └─ 风险等级计算
├─ 状态查询
│  └─ GET /v1/status - 当前态势状态 (main.py:~150)
│     ├─ 整体健康度
│     ├─ 区域状态
│     ├─ 关键设备状态
│     └─ 趋势指标
├─ 趋势预测
│  └─ POST /v1/predict - 态势趋势预测 (main.py:~200)
│     ├─ 短期预测 (5-15分钟)
│     ├─ 中期预测 (15-60分钟)
│     └─ 不确定性评估
└─ 核心算法
   └─ GAT - 图注意力网络模型
      ├─ 设备节点嵌入
      ├─ 时序特征融合
      └─ 异常得分计算
```

---

### diagnosis (8203) - 故障诊断服务
**文件位置**: `services/fcds/diagnosis/main.py`

```
├─ 健康检查
│  ├─ GET /health - 详细健康检查 (main.py:~50)
│  ├─ GET /health/live - 存活探针
│  └─ GET /health/ready - 就绪探针
├─ 故障诊断
│  └─ POST /v1/diagnose - 故障根因诊断 (main.py:~100)
│     ├─ 多源信息融合
│     ├─ 诊断推理
│     ├─ 置信度评估
│     └─ 候选根因排序
├─ 故障定位
│  └─ POST /v1/locate - 精准故障定位 (main.py:~150)
│     ├─ 区域定位
│     ├─ 设备定位
│     ├─ 部件定位
│     └─ 精度评估
├─ 历史记录
│  ├─ GET /v1/history - 诊断历史 (main.py:~200)
│  │  ├─ 时间范围查询
│  │  ├─ 设备筛选
│  │  └─ 类型筛选
│  └─ POST /v1/history/{event_id}/outcome - 结果反馈
├─ 统计分析
│  └─ GET /v1/statistics - 诊断统计 (main.py:~250)
│     ├─ 准确率统计
│     ├─ 诊断时效统计
│     ├─ 故障类型分布
│     └─ 模型性能指标
└─ 诊断方法
   ├─ 神经符号推理
   ├─ 因果图分析
   ├─ 贝叶斯网络
   └─ 知识图谱推理
```

---

### decision (8204) - 处置决策服务
**文件位置**: `services/fcds/decision/main.py`

```
├─ 健康检查
│  ├─ GET /health - 详细健康检查 (main.py:~50)
│  ├─ GET /health/live - 存活探针
│  └─ GET /health/ready - 就绪探针
├─ 决策生成
│  └─ POST /v1/decide - 生成处置决策 (main.py:~100)
│     ├─ 故障场景识别
│     ├─ 可选方案生成
│     ├─ 多目标优化
│     ├─ 推荐方案排序
│     └─ 风险评估
├─ 方案校验
│  └─ POST /v1/validate - 方案有效性校验 (main.py:~150)
│     ├─ 技术可行性
│     ├─ 安全性检查
│     ├─ 经济性评估
│     └─ 实施难度
├─ 方案解释
│  └─ POST /v1/explain - 决策解释生成 (main.py:~200)
│     ├─ 推理链说明
│     ├─ 关键因素解释
│     ├─ 假设条件
│     └─ 不确定性说明
└─ 核心算法
   ├─ PPO - 强化学习算法
   └─ LLM - 大语言模型推理
```

---

### evaluation (8205) - 方案评估服务
**文件位置**: `services/fcds/evaluation/main.py` (未找到，可能在其他位置)

```
├─ 方案评分 (推测功能)
│  ├─ 技术指标评分
│  ├─ 经济指标评分
│  ├─ 安全指标评分
│  ├─ 可靠性评分
│  └─ 综合评分计算
├─ 方案对比
│  ├─ 多方案对比
│  ├─ 敏感性分析
│  └─ 帕累托前沿分析
└─ 评估维度
   ├─ 技术可行性
   ├─ 经济合理性
   ├─ 安全可靠性
   ├─ 实施难度
   └─ 社会影响
```

---

### explanation (8113) - 方案解释服务
**文件位置**: `services/fcds/explanation/main.py`

```
├─ 健康检查
│  ├─ GET /health - 详细健康检查 (main.py:~50)
│  ├─ GET /health/live - 存活探针
│  └─ GET /health/ready - 就绪探针
├─ 方案解释
│  └─ POST /v1/explain - 生成方案解释 (main.py:~100)
│     ├─ 决策摘要生成
│     ├─ 推理链构建
│     ├─ 关键步骤说明
│     └─ 预期效果说明
├─ 风险分析
│  └─ POST /v1/explain/risks - 风险分析报告 (main.py:~150)
│     ├─ 识别潜在风险
│     ├─ 风险概率评估
│     ├─ 影响范围评估
│     ├─ 缓解措施建议
│     └─ 监控要点
├─ 方案对比
│  └─ POST /v1/explain/compare - 多方案对比解释 (main.py:~200)
│     ├─ 方案差异分析
│     ├─ 优劣势对比
│     ├─ 适用场景说明
│     └─ 推荐理由
└─ 核心组件
   ├─ Explainer - 解释器类 (explainer.py)
   └─ ReasoningChain - 推理链构建 (reasoning_chain.py)
```

---

### execution (8114) - 执行监控服务
**文件位置**: `services/fcds/execution/main.py`

```
├─ 健康检查
│  ├─ GET /health - 详细健康检查 (main.py:~50)
│  ├─ GET /health/live - 存活探针
│  └─ GET /health/ready - 就绪探针
├─ 执行管理
│  └─ POST /v1/execution/start - 启动执行 (main.py:~100)
│     ├─ 任务分解
│     ├─ 依赖分析
│     ├─ 执行计划生成
│     └─ 执行器调度
├─ 执行控制
│  ├─ POST /v1/execution/{execution_id}/pause - 暂停执行 (main.py:~150)
│  ├─ POST /v1/execution/{execution_id}/resume - 恢复执行
│  └─ POST /v1/execution/{execution_id}/cancel - 取消执行
├─ 步骤确认
│  └─ POST /v1/execution/{execution_id}/steps/{step_id}/confirm - 步骤确认 (main.py:~200)
│     ├─ 人工确认
│     ├─ 自动确认
│     └─ 超时处理
├─ 状态查询
│  ├─ GET /v1/execution/{execution_id}/status - 执行状态 (main.py:~250)
│  │  ├─ 总体进度
│  │  ├─ 当前步骤
│  │  ├─ 已完成步骤
│  │  └─ 异常信息
│  └─ GET /v1/execution/{execution_id}/logs - 执行日志 (main.py:~300)
│      ├─ 日志流查询
│      ├─ 关键事件
│      └─ 错误信息
└─ 回滚机制
   └─ Rollback - 回滚控制器 (rollback.py)
      ├─ 状态回滚
      ├─ 操作撤销
      └─ 快照恢复
```

---

### fault-assistant - 故障助手
**文件位置**: `services/fcds/fault-assistant/`

```
├─ 告警聚合 (aggregation/)
│  ├─ spatial.py - 空间聚合逻辑
│  │  ├─ 区域内告警聚合
│  │  ├─ 相邻区域告警聚合
│  │  └─ 层次化聚合
│  ├─ temporal.py - 时间聚合逻辑
│  │  ├─ 时间窗口聚合
│  │  ├─ 序列模式识别
│  │  └─ 趋势聚合
│  └─ semantic.py - 语义聚合逻辑
│     ├─ 相似告警聚合
│     ├─ 关联告警聚合
│     └─ 因果聚合
├─ 证据构建 (evidence/)
│  └─ builder.py - 证据构建器
│     ├─ 告警证据提取
│     ├─ 测量数据证据
│     ├─ 拓扑证据
│     └─ 历史证据
├─ 决策推荐 (recommendation/)
│  └─ engine.py - 推荐引擎
│     ├─ 规则推荐
│     ├─ 案例匹配
│     ├─ 模型推荐
│     └─ 混合推荐
├─ 数据模型 (models/)
│  ├─ alarm.py - 告警模型
│  ├─ evidence.py - 证据模型
│  └─ recommendation.py - 推荐模型
├─ 外部集成 (integration/)
│  └─ clients.py - 服务客户端
│     ├─ SCADA客户端
│     ├─ EMS客户端
│     └─ 故障信息系统
└─ 主服务
   └─ service.py - 故障助手主服务
      ├─ 聚合流程编排
      ├─ 证据收集
      └─ 推荐生成
```

---

<a name="基础"></a>

## 基础服务

### user-management (8000) - 用户管理服务
**文件位置**: `services/user-management/main.py`

```
├─ 健康检查
│  └─ GET /health - 健康检查
│     └─ 返回服务状态和版本
└─ 用户认证 (推测功能)
   ├─ 用户注册
   ├─ 用户登录
   ├─ JWT令牌签发
   ├─ 令牌刷新
   └─ 密码重置
```

**注**: 已部署到生产环境

---

## 共享模块

### shared/auth - 认证模块
```
├─ 认证机制
│  ├─ JWT令牌验证
│  ├─ 基于角色的访问控制 (RBAC)
│  └─ 组织级别权限
├─ 依赖注入
│  ├─ get_current_user_with_org - 获取当前用户和组织
│  └─ require_permission - 权限检查装饰器
└─ 集成模板
   └─ setup_service_auth - 服务认证初始化
```

### shared/health - 健康检查模块
```
├─ HealthChecker - 健康检查器类
│  ├─ add_check() - 注册健康检查
│  ├─ health() - 详细健康状态
│  ├─ liveness() - 存活探针
│  └─ readiness() - 就绪探针
└─ 检查类型
   ├─ 必需检查 (required_for_readiness=True)
   └─ 可选检查 (required_for_readiness=False)
```

### shared/telemetry - 遥测模块
```
├─ OpenTelemetry集成
│  ├─ setup_tracing() - 分布式追踪初始化
│  └─ setup_fastapi_tracing() - FastAPI追踪集成
├─ Span操作
│  ├─ add_span_attribute() - 添加Span属性
│  └─ add_span_event() - 添加Span事件
└─ 导出器
   ├─ Console导出 (开发环境)
   └─ Jaeger导出 (生产环境)
```

### shared/errors - 错误处理模块
```
├─ 自定义异常
│  ├─ ServiceUnavailableError - 服务不可用
│  └─ NotFoundError - 资源未找到
└─ 错误处理器
   └─ setup_fastapi_error_handlers() - FastAPI全局错误处理
```

---

## 服务间依赖关系

```
GMCP数据流:
data-ingestion (8001)
  ├─→ time-series (8002) - 时序数据
  ├─→ vision (8003) - 图纸图像
  ├─→ nlp (8004) - 文档文本
  └─→ topology (8005) - 拓扑构建
         ├─→ consistency (8006) - 图实校验
         ├─→ knowledge (8007) - 知识图谱
         └─→ digital-twin (8008) - 数字孪生

ISDP数据流:
llm-engine (8101)
  ├─→ retrieval (8102) - 知识检索
  └─→ chat (8107) - 对话服务
scheduling (8103)
  ├─→ risk-check (8104) - 风险校核
  └─→ ticket-gen (8105) - 票据生成
task-graph (8106)
  ├─→ autopilot (自主巡航)
  └─→ human-ai (8112) - 人机协同

FCDS数据流:
alarm-fusion (8201)
  ├─→ situation (8202) - 态势感知
  └─→ diagnosis (8203) - 故障诊断
         ├─→ decision (8204) - 处置决策
         ├─→ evaluation (8205) - 方案评估
         ├─→ explanation (8113) - 方案解释
         └─→ execution (8114) - 执行监控
                └─→ feedback → diagnosis (闭环)
```

---

## 技术栈总结

| 平台 | 服务数 | 端口范围 | 主要技术 |
|------|--------|----------|----------|
| **基础服务** | 1 | 8000 | FastAPI, JWT, PostgreSQL |
| **GMCP** | 8 | 8001-8008 | YOLOv8, PaddleOCR, BERT, GAT, Neo4j |
| **ISDP** | 8 | 8101-8112 | vLLM, Qwen2.5, Milvus, PandaPower, LangGraph |
| **FCDS** | 7 | 8201-8114 | PPO, GNN, Neo4j, Flink CEP |
| **共享模块** | - | - | OpenTelemetry, Pydantic, FastAPI |

---

## 使用说明

### 快速定位功能

1. **按平台查找**: 根据GMCP/ISDP/FCDS分类快速定位
2. **按服务查找**: 搜索服务名称，如 `data-ingestion`
3. **按API查找**: 搜索API路径，如 `POST /v1/diagnose`
4. **按文件查找**: 搜索文件路径，如 `main.py:212`

### 功能跳转

每个功能点都标注了源文件位置，格式为：
```
功能描述 (文件路径:行号)
```

例如：
```
POST /v1/diagnose - 故障根因诊断 (main.py:~100)
```

表示该功能在 `services/fcds/diagnosis/main.py` 文件的第100行左右实现。

### 开发者导航

- **主入口**: 各服务的 `main.py` 文件
- **业务逻辑**: 查看 `services/` 目录下的子模块
- **共享代码**: 查看 `shared/` 目录
- **配置文件**: 查看 `configs/` 目录
- **测试代码**: 查看 `tests/` 目录

---

## 维护信息

- **生成工具**: Claude AI
- **生成时间**: 2026-01-27
- **数据来源**: 实际代码库静态分析
- **更新频率**: 与代码变更同步

---

**文档版本**: 1.0
**最后更新**: 2026-01-27
