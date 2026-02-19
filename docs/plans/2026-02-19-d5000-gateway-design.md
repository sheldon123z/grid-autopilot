# D5000 Gateway 集成设计文档

**日期**: 2026-02-19
**状态**: 已批准，待实施
**作者**: 架构专家团队 + Claude
**相关调研**: `docs/国家电网调度系统调研总索引.md`

---

## 背景与动机

### 现状问题

当前 Grid AutoPilot 项目的 23 个微服务中，数据流上存在一个关键的"翻译缺口"：

```
D5000 IEC 104 数据
    ↓
RawDataPoint { point_id: "ioa_10001", value: 513.2 }
    ↓
AI 服务（scheduling / autopilot / alarm-fusion）
```

`data-ingestion` 的 IEC 104 适配器生成的 `point_id` 是裸的 IOA 地址（`ioa_10001`），而 `shared/models/equipment.py` 中已定义好 `Substation`、`Switch`、`Line` 等业务模型，两者之间没有映射桥接。

这导致：
- `alarm-fusion` 的 CEP 规则无法用设备名称编写，只能用 IOA 号
- `autopilot` 的 Agent 看不到"城北500kV变电站/5012断路器"这样有意义的上下文
- `scheduling` 的 SCUC/SCED 无法关联电气量与拓扑位置

### 目标

1. 构建 `d5000-gateway` 服务，作为 D5000 与所有 AI 服务之间的**反腐层（Anti-Corruption Layer）**
2. 将 IEC 104 协议细节、CIM 模型解析、OMS 操作票接口统一封装
3. 内置 PandaPower Mock，让全链路在无真实 D5000 的情况下可运行和测试
4. 环境变量一键切换 Mock/Real，对下游服务透明

---

## 架构设计

### 整体数据流

```
┌─────────────────────────────────────────────────────────────────┐
│                    真实 D5000 系统（未来）                        │
│  IEC 104 TCP :2404  │  CIM/E XML REST  │  OMS HTTP API          │
└──────────────────────────────────────────────────────────────────┘
           │（目前用 Mock 替代）
           ▼
┌─────────────────────────────────────────────────────────────────┐
│              d5000-gateway  (port 8300)  【新建】                │
│                                                                  │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────┐  │
│  │ IEC104Client │  │  CIMParser   │  │    OMSClient         │  │
│  │  (从现有     │  │  (lxml XML   │  │  (HTTP REST)         │  │
│  │  iec104.py   │  │  流式解析)   │  │                      │  │
│  │  迁移增强)   │  │              │  │                      │  │
│  └──────────────┘  └──────────────┘  └──────────────────────┘  │
│         │ Mock 模式（D5000_MODE=mock）                           │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │  PandaPower Simulator                                     │   │
│  │  - case118 网络（118节点标准测试网）                       │   │
│  │  - 每2秒潮流计算，生成有物理意义的遥测遥信                  │   │
│  │  - 场景注入 API：N-1故障/过载/新能源波动/级联跳闸          │   │
│  └──────────────────────────────────────────────────────────┘   │
│                                                                  │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │  内部 API（业务语言，与 D5000 协议无关）                    │   │
│  │  REST: /api/v1/measurements  /topology/snapshot          │   │
│  │  REST: /api/v1/work-orders   /alarms/stream (SSE)        │   │
│  │  Kafka: d5000.measurements.realtime                      │   │
│  │         d5000.topology.change                            │   │
│  │         d5000.alarms                                     │   │
│  └──────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
           │
           ▼
┌──────────────────────────────────────────────────────────────────┐
│  data-ingestion（职责重建）                                       │
│  - 不再直接连 IEC 104 TCP                                         │
│  - 从 d5000-gateway 轮询/SSE 获取数据                             │
│  - 继续承担：数据质量检查、正规化、Kafka 发布                      │
└──────────────────────────────────────────────────────────────────┘
           │  Kafka Topics（topology / time-series / alarm-fusion）
           ▼
    其余 21 个 AI 微服务（无需改动）
```

### 安全区域合规

根据调研（《电力监控系统安全防护规定》2024年27号令）：

```
[真实环境]
  D5000 系统 → 安全 I 区（生产控制大区）
  d5000-gateway → 安全 II 区（非实时生产控制）
  Grid AutoPilot AI 服务 → 安全 II 区
  I区 → II区数据：经正向隔离装置单向传输

[当前开发/测试环境]
  d5000-gateway 内置 Mock，模拟 I 区数据输出
  所有服务均在开发网络运行
```

---

## 服务接口设计

### REST API（供下游服务主动查询）

**1. 实时量测值**
```
GET /api/v1/measurements?substation_id=SUB001&type=voltage,active_power

{
  "data": [{
    "device_id": "SUB001_BUS_1A",     ← 业务设备ID，非IOA号
    "device_name": "500kV I母",
    "measurement_type": "voltage",
    "value": 513.2,
    "unit": "kV",
    "quality": "good",
    "timestamp": "2026-02-19T10:30:00.123Z",
    "ioa": 10001                       ← IOA号仅作内部参考字段
  }]
}
```

**2. 拓扑快照（CIM 模型）**
```
GET /api/v1/topology/snapshot

{
  "substations": [{
    "id": "SUB001",
    "name": "城北500kV变电站",
    "voltage_levels": ["500kV", "220kV"],
    "switches": [{"id": "SW_5012", "name": "5012断路器", "position": "closed"}],
    "busbars": [{"id": "BUS_1A", "name": "500kV I母", "status": "energized"}]
  }],
  "lines": [{"id": "LINE_001_002", "name": "城北-城南500kV一回", ...}]
}
```

**3. 操作票（OMS）**
```
GET /api/v1/work-orders?status=pending

{
  "work_orders": [{
    "ticket_id": "WO_2026_0219_001",
    "title": "城北变电站母线倒合操作",
    "steps": [{"step_no": 1, "action": "open", "device_id": "SW_5012"}]
  }]
}
```

**4. 告警流（SSE）**
```
GET /api/v1/alarms/stream
Accept: text/event-stream

event: alarm
data: {"alarm_type": "overload", "device_id": "LINE_001_002", "severity": "warning", ...}
```

**5. 场景注入（Mock专用，CI/CD用）**
```
POST /api/v1/scenarios/inject
{"fault_type": "transformer_fault", "target_element": "trafo:0", "duration_s": 60}

POST /api/v1/scenarios/preset/n-1_line_trip
POST /api/v1/scenarios/preset/renewable_cliff
POST /api/v1/scenarios/preset/cascade_failure
```

### Kafka Topics（异步事件）

| Topic | 生产者 | 消费者 | 频率 |
|-------|--------|--------|------|
| `d5000.measurements.realtime` | d5000-gateway | data-ingestion、time-series | 2秒/批 |
| `d5000.topology.change` | d5000-gateway | topology、consistency | 变化时 |
| `d5000.alarms` | d5000-gateway | alarm-fusion | 实时 |
| `d5000.work_orders` | d5000-gateway | human-ai、ticket-gen | 变化时 |

---

## 模块结构

```
services/d5000-gateway/
├── main.py                          # FastAPI 入口（port 8300）
├── config.py                        # D5000_MODE=mock|real 配置
├── requirements.txt
│
├── adapters/                        # D5000 协议适配器（仅 real 模式使用）
│   ├── iec104_client.py             # 从 data-ingestion/adapters/iec104.py 迁移增强
│   │                                # 新增：多变电站并发连接池、IOA→设备ID映射表
│   ├── cim_parser.py                # CIM/E XML 流式解析（lxml iterparse）
│   │                                # 输出：TopologySnapshot（业务模型）
│   ├── oms_client.py                # OMS HTTP 客户端
│   └── history_client.py           # 历史数据查询（可选）
│
├── mock/                            # PandaPower Mock（D5000_MODE=mock 时激活）
│   ├── simulator.py                 # 潮流计算引擎（case118，2秒周期）
│   ├── load_variation.py            # 日负荷曲线 + ±3% 随机扰动
│   ├── scenario_injector.py         # 场景注入器
│   └── presets/                     # 预置场景 YAML
│       ├── n1_line_trip.yaml
│       ├── transformer_fault.yaml
│       ├── renewable_cliff.yaml
│       └── cascade_failure.yaml
│
├── domain/                          # 业务逻辑层（protocol-agnostic）
│   ├── topology_service.py          # CIM 模型缓存、变更检测（5分钟TTL）
│   ├── measurement_service.py       # 量测值聚合、死区过滤
│   └── alarm_service.py             # 告警去重、格式标准化
│
├── publishers/
│   └── kafka_publisher.py           # Kafka 事件发布（复用 shared/ 模式）
│
├── api/v1/
│   ├── measurements.py
│   ├── topology.py
│   ├── work_orders.py
│   ├── alarms.py                    # SSE 端点
│   └── scenarios.py                 # 场景注入（仅 mock 模式暴露）
│
└── tests/
    ├── test_iec104_client.py
    ├── test_cim_parser.py
    ├── test_simulator.py
    └── test_scenarios.py
```

---

## data-ingestion 职责重建

| 职责 | 变更前 | 变更后 |
|------|--------|--------|
| IEC 104 TCP 连接 | ✅ 直接连接 | ❌ 迁移到 d5000-gateway |
| IEC 61850 GOOSE | ✅ 直接连接 | ❌ 迁移到 d5000-gateway |
| 数据质量检查 | ✅ | ✅ 保留 |
| 数据正规化 | ✅ | ✅ 保留 |
| Kafka 发布 | ✅ | ✅ 保留 |
| 非D5000数据源（MQTT等） | ✅ | ✅ 保留 |
| 数据来源 | D5000 直接 | 从 d5000-gateway 获取 |

**改动量**：`data-ingestion/main.py` 新增一个 `D5000GatewaySource` 适配器（~100行），替换原有的直连 IEC 104 逻辑。原有 `iec104.py` 迁移到 d5000-gateway，不删除（保留历史），标注为 deprecated。

---

## Mock 数据真实性保障

基于 PandaPower case118（IEEE 118节点标准测试系统）：

| 数据类型 | 生成方式 | 物理意义 |
|---------|---------|---------|
| 母线电压（遥测） | 潮流计算 res_bus.vm_pu × 基准电压 | 真实的电压分布 |
| 线路有功功率（遥测） | 潮流计算 res_line.p_from_mw | 真实的功率潮流 |
| 断路器状态（遥信） | switch.closed 布尔值 | 与拓扑一致 |
| 负荷变化 | 24小时标准负荷曲线 + ±3%高斯噪声 | 模拟真实电网波动 |
| 告警事件 | 场景注入 → 潮流不收敛 or 过载检测 | 有物理因果关系 |

**故障场景库**（预置4个核心场景）：

| 场景 | 触发方式 | 验证目标 |
|------|---------|---------|
| N-1 线路跳闸 | 断开 line:5 | alarm-fusion CEP告警 → diagnosis 故障定位 |
| 变压器保护动作 | trafo:0 退出运行 | FCDS 全链路处置流程 |
| 新能源出力骤降 | sgen 出力降低70% | scheduling 重新规划 |
| 级联故障 | 顺序注入多个 N-1 | autopilot 自主巡航响应 |

---

## 测试策略

### 单元测试（无网络依赖）
- `test_iec104_client.py`：使用 `pytest-asyncio` + `unittest.mock.patch`，mock `asyncio.open_connection`，注入预置 APDU 字节序列
- `test_cim_parser.py`：使用项目内置 `tests/fixtures/d5000_cim_sample.xml` 验证解析正确性
- `test_simulator.py`：验证 PandaPower case118 初始化正常，潮流收敛，2秒周期性能 < 50ms

### 集成测试（Docker Compose）
```yaml
services:
  d5000-gateway:
    environment: D5000_MODE=mock
  data-ingestion:
    environment: D5000_GATEWAY_URL=http://d5000-gateway:8300
```

关键集成测试用例：
1. `test_iec104_data_flow`：d5000-gateway → data-ingestion → Kafka → time-series
2. `test_alarm_full_chain`：场景注入 → d5000-gateway alarm SSE → alarm-fusion CEP → diagnosis
3. `test_topology_sync`：d5000-gateway topology → topology 服务 CIM 导入

---

## 实施阶段规划

### Phase 1（1-2周）：Gateway 骨架 + 静态 Mock
- 新建 `services/d5000-gateway/` 服务
- 迁移 `iec104.py` 并增强（多变电站、IOA映射表）
- 静态拓扑快照（hardcoded PandaPower case118 拓扑）
- 基础 REST API：`/measurements`、`/topology/snapshot`
- data-ingestion 改为从 gateway 获取数据

### Phase 2（1-2周）：动态 Mock + 场景注入
- PandaPower 实时潮流计算（2秒周期）
- 负荷曲线 + 随机扰动
- 4个核心场景注入预置
- Kafka 事件发布
- alarm-fusion 接入 d5000.alarms topic

### Phase 3（1周）：全链路集成测试
- Docker Compose 集成测试环境
- CI/CD Pipeline（GitHub Actions）
- 端到端测试：N-1故障 → 完整 FCDS 处置链

### Phase 4（待真实 D5000 可用时）：Real 模式
- 验证 CIM/E 文件解析兼容性
- IOA 地址映射表配置
- 网络安全区域配置（与 OT 团队协作）
- 环境变量切换：`D5000_MODE=real`

---

## 关键决策记录

| 决策 | 选择 | 理由 |
|------|------|------|
| 方案选择 | 方案2（Gateway 适配器层） | 解决 IOA→业务模型翻译缺口，Mock/Real 统一切换 |
| Mock 位置 | 内置于 Gateway（不独立服务） | 减少服务数量，Mock 与 Real 共享接口定义 |
| IEC 104 库 | 迁移现有 iec104.py | 已有完整实现，避免引入新依赖 |
| PandaPower 网络 | case118（118节点） | 足够复杂体现真实电网特性，< 20ms 潮流计算 |
| data-ingestion 改造 | 最小改动（新增 Gateway 数据源） | 保留质量检查/正规化/Kafka 发布，不破坏下游 |
| CIM 解析位置 | d5000-gateway（不放 topology） | 拓扑业务逻辑与协议解析分离 |

---

## 参考资料

- `docs/D5000_TECHNICAL_RESEARCH_REPORT.md` - D5000 系统架构深度报告
- `docs/GRID_DISPATCH_ARCHITECTURE.md` - 数据通信与安全防护架构
- `docs/GRID_DISPATCH_TECHNICAL_SPECS.md` - IEC 104 协议规范
- `services/gmcp/data-ingestion/adapters/iec104.py` - 现有 IEC 104 实现（迁移源）
- `shared/models/equipment.py` - 现有业务模型定义（d5000-gateway 的输出目标格式）
