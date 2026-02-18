# 标准规范与Grid AutoPilot系统模块映射指南

**用途**: 明确每个开发模块应该遵循哪些标准规范
**最后更新**: 2026-02-18

---

## 项目模块架构与标准对应

```
Grid AutoPilot系统架构:

┌────────────────────────────────────────────────────────────┐
│                  API Gateway & Frontend                     │
│              (前端应用、REST API层)                        │
├────────────────────────────────────────────────────────────┤
│                                                            │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐    │
│  │  Chat Driver │  │  Scheduling  │  │  Decision    │    │
│  │   Agent      │  │  Optimizer   │  │  Engine      │    │
│  │  (LangGraph) │  │  (LLM)       │  │  (PPO/MAPPO) │    │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘    │
│         │                 │                 │             │
│         └─────────────────┼─────────────────┘             │
│                           │                              │
│                    ┌──────▼─────────┐                    │
│                    │  Unified State │                    │
│                    │   Management   │                    │
│                    │  (Event Bus)   │                    │
│                    └──────┬─────────┘                    │
│                           │                              │
├───────────┬──────────────┬┼──────────────┬───────────────┤
│           │              ││              │               │
│  GMCP平台 │   ISDP平台   ││  FCDS故障    │   Integration │
│  (认知层) │   (决策层)   ││  处置平台    │    Modules    │
│           │              ││              │               │
└─────────────────────────────────────────────────────────┘
```

---

## 一、前端应用层 (Frontend)

### 模块职责
- Web用户界面与交互
- 调度员操作面板
- 数据可视化与制图
- API调用与状态管理

### 适用标准

| 标准 | 内容 | 实施方案 |
|------|------|---------|
| **DL/T 860** | 智能变电站通信 | 电网拓扑SVG绘制, 设备图形库 |
| **GB/T 22239** | 等保四级 | 前端输入验证, CSRF防护, CSP策略 |
| **Q/GDW 1597** | 软件安全 | 敏感数据脱敏显示, HTML转义, 无密钥硬编码 |
| **IEC 61968-8** | 消费者操作接口 | REST API设计, 图形化配置界面 |

### 关键实施要点

**DL/T 860 - 变电站图形化**
```javascript
// 支持IEC 61850设备模型的SVG绘制
const deviceTypes = {
  'Transformer': { icon: 'transformer.svg', category: 'Equipment' },
  'Breaker': { icon: 'breaker.svg', category: 'ConductingEquipment' },
  'DisconnectSwitch': { icon: 'disconnector.svg', category: 'Switch' },
  'LoadBreakSwitch': { icon: 'loadbreak.svg', category: 'Switch' },
  'CurrentTransformer': { icon: 'ct.svg', category: 'Instrument' },
  'VoltageTransformer': { icon: 'vt.svg', category: 'Instrument' }
};

// 根据CIM模型动态生成拓扑图
class SubstationGraphics {
  constructor(cimModel) {
    this.cimModel = cimModel;
    this.svg = this.generateSVG();
  }

  generateSVG() {
    // 遍历VoltageLevel → Bay → Equipment
    // 绘制标准IEC 61850符号库
  }
}
```

**GB/T 22239 - 前端安全**
```typescript
// 1. 输入验证 (防注入/XSS)
function validateInput(userInput: string, type: 'text'|'number'|'email'): boolean {
  const patterns = {
    text: /^[a-zA-Z0-9_\-]{1,100}$/,
    number: /^-?\d+(\.\d{1,6})?$/,
    email: /^[^\s@]+@[^\s@]+\.[^\s@]+$/
  };
  return patterns[type].test(userInput);
}

// 2. XSS防护 (HTML转义)
function escapeHtml(text: string): string {
  const div = document.createElement('div');
  div.textContent = text;
  return div.innerHTML;  // 安全的HTML
}

// 3. 敏感数据脱敏
function maskSensitiveData(data: any, sensitiveFields: string[]): any {
  const masked = { ...data };
  sensitiveFields.forEach(field => {
    if (field in masked) {
      const value = String(masked[field]);
      masked[field] = value.substring(0, 2) + '*'.repeat(value.length - 4) + value.substring(value.length - 2);
    }
  });
  return masked;
}

// 4. CSRF防护 (SameSite Cookie)
res.cookie('token', jwtToken, {
  httpOnly: true,
  secure: true,  // HTTPS only
  sameSite: 'Strict',  // CSRF防护
  maxAge: 3600000  // 1小时
});

// 5. CSP策略 (内容安全策略)
app.use((req, res, next) => {
  res.setHeader('Content-Security-Policy',
    "default-src 'self'; " +
    "script-src 'self' 'unsafe-inline'; " +
    "style-src 'self' 'unsafe-inline'; " +
    "img-src 'self' data: https:; " +
    "font-src 'self' data:"
  );
  next();
});
```

**Q/GDW 1597 - 敏感操作确认**
```typescript
// 高危操作需要二次确认 + 审计
class OperationController {
  async executeRemoteControl(
    deviceId: string,
    command: 'open'|'close',
    operatorId: string
  ) {
    // 第一步: 权限检查
    const permissions = await this.getOperatorPermissions(operatorId);
    if (!permissions.includes(`control_${deviceId}`)) {
      this.auditLog.error(`Unauthorized control attempt by ${operatorId}`);
      throw new UnauthorizedError();
    }

    // 第二步: 操作确认
    const confirmId = await this.sendConfirmation(operatorId, {
      device: deviceId,
      action: command,
      timestamp: Date.now()
    });

    // 第三步: 等待确认 (30秒超时)
    const confirmed = await this.waitForConfirmation(confirmId, 30000);
    if (!confirmed) {
      this.auditLog.warn(`Remote control timeout for ${deviceId}`);
      throw new TimeoutError();
    }

    // 第四步: 执行操作
    const result = await this.scadaProxy.sendRemoteControl(deviceId, command);

    // 第五步: 审计记录
    this.auditLog.info({
      action: 'remote_control',
      device: deviceId,
      command,
      operator: operatorId,
      result: result.status,
      timestamp: Date.now()
    });

    return result;
  }
}
```

---

## 二、API网关 (API Gateway & REST Interface)

### 模块职责
- RESTful API提供
- 请求路由与负载均衡
- 认证与授权处理
- 请求/响应日志与监控

### 适用标准

| 标准 | 内容 | 实施方案 |
|------|------|---------|
| **Q/GDW 1597** | 软件安全 | API鉴权, 请求签名, 日志审计 |
| **GB/T 22239** | 等保四级 | TLS加密, 访问控制, 审计日志 |
| **IEC 61970-401** | 数据交换格式 | JSON/XML两种格式支持 |
| **DL/T 2614** | 网络安全 | WAF规则, 速率限制, IP黑名单 |

### 关键实施要点

**API认证与授权** (RBAC)
```typescript
// 基于JWT + 角色的访问控制
class AuthMiddleware {
  async authenticate(req: Request, res: Response, next: NextFunction) {
    const token = req.headers.authorization?.split(' ')[1];
    if (!token) {
      return res.status(401).json({ error: 'Missing authentication token' });
    }

    try {
      const decoded = jwt.verify(token, process.env.JWT_SECRET);
      req.user = decoded;
      next();
    } catch (error) {
      this.auditLog.warn(`Invalid token attempt from ${req.ip}`);
      return res.status(401).json({ error: 'Invalid token' });
    }
  }

  async authorize(requiredRoles: string[]) {
    return (req: Request, res: Response, next: NextFunction) => {
      const userRoles = req.user?.roles || [];
      if (!requiredRoles.some(role => userRoles.includes(role))) {
        this.auditLog.warn(
          `Unauthorized access by ${req.user?.id} to ${req.path}`
        );
        return res.status(403).json({ error: 'Insufficient permissions' });
      }
      next();
    };
  }
}

// 使用示例
router.post('/api/v1/remote-control',
  authMiddleware.authenticate,
  authMiddleware.authorize(['dispatcher', 'operator']),
  remoteControlHandler
);
```

**API请求签名与校验** (Q/GDW 1597)
```typescript
// 调度命令签名校验 (防篡改)
class CommandSignature {
  // 发送端: 对命令进行签名
  signCommand(command: DispatchCommand, privateKey: string): string {
    const payload = JSON.stringify(command);
    const signature = crypto
      .createSign('sha256')
      .update(payload)
      .sign(privateKey, 'hex');
    return signature;
  }

  // 接收端: 验证签名
  verifyCommand(command: DispatchCommand, signature: string, publicKey: string): boolean {
    const payload = JSON.stringify(command);
    return crypto
      .createVerify('sha256')
      .update(payload)
      .verify(publicKey, signature, 'hex');
  }
}

// API请求体示例
POST /api/v1/schedule/remote-control
{
  "command": {
    "device_id": "BK001_500kV",
    "action": "trip",
    "timestamp": 1708234567890,
    "operator_id": "OP_001"
  },
  "signature": "3f8d9e2c1b...",  // RSA-2048签名
  "cert": "-----BEGIN CERTIFICATE-----..."  // 运算符证书
}
```

**API速率限制与DDoS防护** (DL/T 2614)
```typescript
// Token Bucket算法实现速率限制
class RateLimiter {
  private buckets = new Map<string, { tokens: number; lastRefill: number }>();

  async checkLimit(clientId: string, limit: number = 100, windowMs: number = 60000): Promise<boolean> {
    const now = Date.now();
    let bucket = this.buckets.get(clientId);

    if (!bucket) {
      bucket = { tokens: limit, lastRefill: now };
      this.buckets.set(clientId, bucket);
      return true;
    }

    // 计算补充的token数
    const refillRate = limit / (windowMs / 1000);  // token/s
    const timePassed = (now - bucket.lastRefill) / 1000;
    bucket.tokens = Math.min(limit, bucket.tokens + refillRate * timePassed);
    bucket.lastRefill = now;

    if (bucket.tokens >= 1) {
      bucket.tokens -= 1;
      return true;
    }

    return false;
  }
}

// 中间件使用
app.use(async (req, res, next) => {
  const clientId = req.ip;
  const allowed = await rateLimiter.checkLimit(clientId, 100, 60000);

  if (!allowed) {
    this.auditLog.warn(`Rate limit exceeded for ${clientId}`);
    return res.status(429).json({ error: 'Too many requests' });
  }

  next();
});
```

---

## 三、数据模型层 (Data Model - CIM)

### 模块职责
- CIM数据模型导入导出
- 电网拓扑表示与管理
- 设备属性与关系定义
- 数据版本与变更跟踪

### 适用标准

| 标准 | 内容 | 实施方案 |
|------|------|---------|
| **DL/T 890-1** | CIM数据模型 ⭐⭐⭐ | 标准CIM对象、属性、关系 |
| **IEC 61970-501** | 完整CIM模型 | RDF语义定义 |
| **IEC TS 61970-555** | CIM/E高效交换 | 二进制格式传输优化 |
| **IEC TS 61970-556** | CIM/G图形交换 | SVG图形坐标同步 |

### 关键实施要点

**DL/T 890 CIM模型树**
```java
// Core CIM对象模型 (DL/T 890-1 规范)
abstract class IdentifiedObject {
  String mRID;  // 全局唯一标识 (Mnemonic RID)
  String name;
  String description;
  String aliasName;  // 中文别名
}

// 电力系统资源基类
class PowerSystemResource extends IdentifiedObject {
  List<Equipment> equipments;
  LocalDateTime modificationDate;
}

// 变电站对象
class Substation extends PowerSystemResource {
  String region;  // 所属区域 (华东、华北等)
  double longitude;
  double latitude;
  List<VoltageLevel> voltageLevels;

  String getFullName() {
    // 示例: "华东网-浙江-杭州-220kV城西站"
    return String.format("%s-%s-%s-%skV%s",
      region, province, city, voltage, name);
  }
}

// 电压级
class VoltageLevel extends PowerSystemResource {
  double nominalVoltage;  // 额定电压 (kV)
  List<Bay> bays;
  Substation substation;
}

// 间隔 (馈线、主变间隔等)
class Bay extends PowerSystemResource {
  String bayType;  // 主变、馈线、母线等
  VoltageLevel voltageLevel;
  List<ConductingEquipment> equipments;
}

// 导电设备基类
abstract class ConductingEquipment extends Equipment {
  double ratedVoltage;  // kV
  double ratedCurrent;  // A
}

// 具体设备类
class Transformer extends ConductingEquipment {
  double ratedS;  // MVA
  double ratedU1;  // 一次电压 (kV)
  double ratedU2;  // 二次电压 (kV)
  double impedanceZ;
}

class Breaker extends ConductingEquipment {
  String status;  // "Closed" 或 "Open"
  double ratedS;  // MVA
  LocalDateTime lastOperationTime;
}

class GeneratingUnit extends ConductingEquipment {
  double ratedSGenerator;  // MVA
  String generatorType;  // "Thermal", "Hydro", "Wind", "Solar"
  double maxOperatingP;  // MW
  double minOperatingP;  // MW
}

// 测量值
class Measurement {
  String mRID;
  String name;
  String measurementType;  // "Frequency", "PositiveSequenceVoltage" 等
  Terminal terminal;
  double value;
  LocalDateTime timestamp;
}
```

**CIM导入/导出** (IEC 61970-401 RDF/XML格式)
```xml
<!-- CIM/E RDF格式示例 -->
<?xml version="1.0" encoding="UTF-8"?>
<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#"
         xmlns:cim="http://iec.ch/TC57/2013/CIM-schema-cim16#">

  <!-- 浙江杭州220kV城西变电站 -->
  <cim:Substation rdf:ID="Substation_100004">
    <cim:name>杭州城西220kV站</cim:name>
    <cim:aliasName>杭州西220</cim:aliasName>
    <cim:IdentifiedObject.mRID>GDW.110402.220-2402001</cim:IdentifiedObject.mRID>
    <cim:longitude>120.0954</cim:longitude>
    <cim:latitude>30.2723</cim:latitude>
    <cim:Substation.voltageLevels rdf:resource="#VoltageLevel_100004"/>
  </cim:Substation>

  <!-- 220kV电压级 -->
  <cim:VoltageLevel rdf:ID="VoltageLevel_100004">
    <cim:name>220kV母线</cim:name>
    <cim:nominalVoltage>220.0</cim:nominalVoltage>
    <cim:VoltageLevel.bays rdf:resource="#Bay_MT01"/>
    <cim:VoltageLevel.bays rdf:resource="#Bay_FL01"/>
    <cim:VoltageLevel.substation rdf:resource="#Substation_100004"/>
  </cim:VoltageLevel>

  <!-- 主变间隔 -->
  <cim:Bay rdf:ID="Bay_MT01">
    <cim:name>MT01-220/110kV主变间隔</cim:name>
    <cim:IdentifiedObject.mRID>GDW.110402.220-MT01</cim:IdentifiedObject.mRID>
    <cim:Bay.bayType>MainTransformer</cim:Bay.bayType>
    <cim:Bay.voltageLevel rdf:resource="#VoltageLevel_100004"/>
    <cim:Bay.equipments rdf:resource="#Transformer_MT01"/>
  </cim:Bay>

  <!-- 主变设备 -->
  <cim:PowerTransformer rdf:ID="Transformer_MT01">
    <cim:name>MT01-220/110</cim:name>
    <cim:IdentifiedObject.mRID>GDW.110402.220-MT01-01</cim:IdentifiedObject.mRID>
    <cim:ConductingEquipment.ratedVoltage>220.0</cim:ConductingEquipment.ratedVoltage>
    <cim:PowerTransformer.ratedS>150.0</cim:PowerTransformer.ratedS>
  </cim:PowerTransformer>

</rdf:RDF>
```

**CIM模型版本管理**
```typescript
class CIMModelManager {
  // 支持多个CIM版本并行
  private models = new Map<string, CIMVersion>();

  async loadModel(modelId: string, version: string): Promise<CIMModel> {
    const key = `${modelId}:${version}`;
    if (!this.models.has(key)) {
      const model = await this.parseCIMXml(modelId, version);
      this.models.set(key, new CIMVersion(model, version));
    }
    return this.models.get(key).model;
  }

  async updateModel(modelId: string, changes: CIMDelta): Promise<string> {
    const currentVersion = await this.getLatestVersion(modelId);
    const newVersion = this.incrementVersion(currentVersion);

    // 记录变更 (用于追溯)
    await this.recordChange({
      modelId,
      version: newVersion,
      timestamp: Date.now(),
      changes,
      operatorId: getCurrentOperator()
    });

    // 与EMS同步
    await this.syncWithEMS(modelId, newVersion);

    return newVersion;
  }
}
```

---

## 四、通信接口层 (Communication - SCADA/GOOSE)

### 模块职责
- SCADA协议实现 (遥测、遥信、遥控)
- GOOSE快速报文处理
- MMS应用层通信
- 通信可靠性与重试机制

### 适用标准

| 标准 | 内容 | 实施方案 |
|------|------|---------|
| **GB/T 35718.2** | SCADA质量码 ⭐⭐⭐ | 遥测<1s, 遥控<500ms |
| **IEC 61850-8-1** | MMS报文 | 异步命令通信 |
| **IEC 61850-8-2** | GOOSE报文 | <4ms快速保护信号 |
| **DL/T 5157** | 调度通信网设计 | 通信网络拓扑与隔离 |

### 关键实施要点

**SCADA遥测采集** (GB/T 35718.2)
```python
# SCADA遥测采集流程 (目标延迟: <1s)
class SCADADataCollector:
    def __init__(self):
        self.data_queue = queue.PriorityQueue()  # 优先级队列
        self.telemetry_cache = {}
        self.last_update = {}

    async def collect_telemetry(self, rtu_id: str, poll_interval: float = 0.1):
        """
        SCADA遥测采集主循环
        参考: GB/T 35718.2 周期性采样要求
        """
        while True:
            try:
                # 1. 发送查询请求 (Modbus RTU / IEC 61850)
                query_start = time.time()
                response = await self.send_query(rtu_id, timeout=0.5)

                # 2. 解析响应
                data = self.parse_response(response)

                # 3. 质量码检查 (GB/T 35718.2)
                quality = self.check_quality_code(data)

                # 4. 数据有效性检验
                if self.validate_data(data, quality):
                    # 5. 时间戳标记 (精度<1ms)
                    timestamp = time.time_ns() // 1_000_000  # ms

                    # 6. 缓存与发布
                    for point in data['points']:
                        self.telemetry_cache[point['id']] = {
                            'value': point['value'],
                            'timestamp': timestamp,
                            'quality': quality,
                            'source': rtu_id
                        }

                    # 7. 发事件 (Kafka/EventBus)
                    await self.publish_event('telemetry.update', {
                        'rtu_id': rtu_id,
                        'data': self.telemetry_cache,
                        'timestamp': timestamp
                    })

                # 计算延迟 (应<1s)
                elapsed = time.time() - query_start
                if elapsed > 1.0:
                    logger.warning(f"SCADA延迟超限: {elapsed:.2f}s (RTU: {rtu_id})")

                # 等待下次采样
                await asyncio.sleep(max(0, poll_interval - elapsed))

            except asyncio.TimeoutError:
                logger.error(f"SCADA查询超时: {rtu_id}")
            except Exception as e:
                logger.error(f"SCADA采集错误: {e}")
                await asyncio.sleep(1)  # 错误后延迟重试
```

**SCADA遥控执行** (IEC 61850-8-1 MMS)
```typescript
// SCADA遥控执行流程 (目标延迟: <500ms)
class RemoteControlExecutor {
  async executeControl(
    deviceId: string,
    command: 'open' | 'close',
    operatorId: string,
    confirmToken: string
  ): Promise<RemoteControlResult> {

    const startTime = Date.now();
    const maxLatency = 500;  // ms

    try {
      // 1. 权限验证 (<50ms)
      await this.verifyPermissions(operatorId, deviceId);

      // 2. 状态检查 (<50ms)
      const currentStatus = await this.getDeviceStatus(deviceId);
      if (currentStatus === command) {
        return {
          status: 'success',
          message: `Device already in ${command} state`,
          latency: Date.now() - startTime
        };
      }

      // 3. 生成遥控指令 (IEC 61850 ACSI 模型)
      const mmsMessage = this.generateMMSCommand({
        device: deviceId,
        action: command,
        timestamp: startTime,
        correlationId: confirmToken
      });

      // 4. 加密与签名 (<50ms)
      const signedMessage = await this.signMessage(mmsMessage);

      // 5. 发送到RTU (<100ms)
      const rtaTime = Date.now();
      const rtuResponse = await this.sendToRTU(
        this.getDeviceRTU(deviceId),
        signedMessage,
        { timeout: 100 }  // RTU应在100ms内响应
      );
      const rtuLatency = Date.now() - rtaTime;

      if (rtuLatency > 100) {
        logger.warn(`RTU响应延迟: ${rtuLatency}ms (超过100ms目标)`);
      }

      // 6. 确认状态反馈 (<100ms)
      const statusChange = await this.waitForStatusChange(
        deviceId,
        command,
        { timeout: 100 }
      );

      // 7. 完整性验证
      const actualStatus = await this.getDeviceStatus(deviceId);
      const success = actualStatus === command;

      const totalLatency = Date.now() - startTime;

      // 8. 审计日志
      await this.auditLog.recordRemoteControl({
        device: deviceId,
        command,
        operator: operatorId,
        result: success ? 'success' : 'failed',
        latency: totalLatency,
        timestamp: startTime
      });

      // 检查延迟是否超限
      if (totalLatency > maxLatency) {
        logger.warn(
          `Remote control latency exceeded: ${totalLatency}ms ` +
          `(max: ${maxLatency}ms). Device: ${deviceId}`
        );
      }

      return {
        status: success ? 'success' : 'failed',
        latency: totalLatency,
        deviceStatus: actualStatus,
        details: {
          rtuLatency,
          totalTime: totalLatency
        }
      };

    } catch (error) {
      const totalLatency = Date.now() - startTime;

      await this.auditLog.recordRemoteControl({
        device: deviceId,
        command,
        operator: operatorId,
        result: 'error',
        error: error.message,
        latency: totalLatency
      });

      throw new RemoteControlError(
        `Remote control failed for ${deviceId}: ${error.message}`,
        { originalError: error, latency: totalLatency }
      );
    }
  }
}

// IEC 61850 ACSI (Abstract Communication Service Interface) 模型
interface MMSCommand {
  invokeId: string;           // 调用ID (用于响应匹配)
  commandType: 'control' | 'select' | 'cancel';
  deviceRef: string;          // IEC 61850设备引用 (LDName/LNClass/LNInstance.DO)
  objectName: string;         // 控制对象 (如 "Pos" for Position)
  value: boolean | number;    // 控制值
  timestamp: number;          // 时间戳 (ms)
  operationTime?: number;     // 操作持续时间 (ms)
  priority?: number;          // 优先级 (1-255)
}
```

**GOOSE快速保护信号** (<4ms, IEC 61850-8-2)
```c
// GOOSE报文格式 (硬件级实现, 超时<4ms)
#include <stdio.h>
#include <time.h>
#include <libiec61850/iec61850_server.h>

// GOOSE发送端 (保护装置)
void publishProtectionTrip() {
    // 创建GOOSE报文
    struct timespec ts;
    clock_gettime(CLOCK_REALTIME, &ts);

    // GOOSE报文结构
    struct {
        uint32_t appId;           // 应用ID
        uint32_t sqNum;           // 序列号
        uint32_t timeAllowedMs;   // 允许时间 (通常4ms)
        uint32_t timeStampMs;     // 时间戳
        uint8_t test;             // 测试标志
        struct {
            char* name;           // 数据对象名
            uint8_t boolean;      // 布尔值 (跳闸/不跳)
        } data[4];
    } gooseMsg;

    // 从保护装置数据集中获取数据
    gooseMsg.appId = 0x4000;      // GOOSE appId
    gooseMsg.sqNum = ++lastSeqNum;
    gooseMsg.timeAllowedMs = 4;   // 4ms
    gooseMsg.timeStampMs = ts.tv_sec * 1000 + ts.tv_nsec / 1000000;

    // 保护信号
    gooseMsg.data[0].name = "TripSignal";
    gooseMsg.data[0].boolean = shouldTrip ? 1 : 0;

    // 其他信号...

    // 直接在MAC层发送 (实现<4ms延迟)
    sendGooseFrame(GOOSE_DEST_MAC, &gooseMsg);
}

// GOOSE接收端 (间隔层/过程层)
void handleGooseMessage(uint8_t* frame, uint16_t length) {
    struct timespec ts;
    clock_gettime(CLOCK_REALTIME, &ts);
    uint64_t receiveTime = ts.tv_sec * 1000 + ts.tv_nsec / 1000000;

    // 解析GOOSE报文
    struct GooseMsg gooseMsg;
    parseGooseFrame(frame, length, &gooseMsg);

    // 计算延迟
    uint64_t latency = receiveTime - gooseMsg.timeStampMs;

    if (latency > 4) {
        // 超过4ms延迟警告
        logWarning("GOOSE延迟超限: %llu ms", latency);
    }

    // 立即处理跳闸信号
    if (gooseMsg.data[0].value == 1) {
        // 紧急断路器跳闸 (硬件直接执行)
        executeEmergencyTrip();
    }
}
```

---

## 五、调度自动化系统 (Scheduling Automation)

### 模块职责
- 调度计划编制与优化
- 实时数据处理与状态估计
- 安全约束检查
- 调度命令生成与执行

### 适用标准

| 标准 | 内容 | 实施方案 |
|------|------|---------|
| **Q/GDW 11541** | 系统软件测试 ⭐⭐⭐⭐ | 功能/性能/安全/可靠性测试 |
| **GB 38755** | 安全稳定导则 | 三级故障判定与控制 |
| **DL/T 2614** | 网络安全等级保护 | 访问控制、审计日志 |
| **DL/T 890** | CIM数据模型 | 拓扑结构与状态表示 |

### 关键实施要点 (参见POWER_DISPATCH_STANDARDS_FRAMEWORK.md 调度自动化系统章节)

---

## 六、AI决策引擎 (AI/ML Modules)

### 模块职责
- LLM推理与决策生成
- 风险评估与约束检查
- 可解释性与推理链生成
- 决策历史与反馈学习

### 适用标准

| 标准 | 内容 | 实施方案 |
|------|------|---------|
| **DL/T 2614** | 网络安全 | 模型输入输出验证, 审计 |
| **Q/GDW 1597** | 软件安全 | 不泄露系统信息, 错误处理 |
| **GB/T 22239** | 等保四级 | 日志审计, 访问控制 |
| **GB 38755** | 安全稳定 | 决策约束遵循安全标准 |

### 关键实施要点

**AI决策可解释性** (推理链与决策链)
```python
# AI决策的推理链生成 (支持调度员理解)
class SchedulingDecisionEngine:
    async def makeDecision(
        self,
        state: GridState,
        constraints: List[OperatingConstraint]
    ) -> SchedulingDecision:
        """
        生成调度决策并记录推理过程
        参考: GB 38755 安全稳定约束
        """

        decision_trace = []

        # 1. 当前状态分析
        analysis = {
            'frequency': state.frequency,
            'voltage_profile': state.voltage_profile,
            'congestion_risk': self.assess_congestion(state),
            'stability_margin': self.compute_stability_margin(state)
        }
        decision_trace.append({
            'step': 'state_analysis',
            'input': state,
            'output': analysis
        })

        # 2. 约束识别 (GB 38755三级故障标准)
        active_constraints = [
            c for c in constraints
            if self.is_constraint_violated(state, c)
        ]
        decision_trace.append({
            'step': 'constraint_identification',
            'identified_constraints': active_constraints,
            'safety_level': self.assess_safety_level(state)  # 一级/二级/三级
        })

        # 3. LLM大模型调用 (vLLM服务)
        llm_prompt = self.build_prompt(state, active_constraints)
        decision_trace.append({
            'step': 'llm_call',
            'prompt': llm_prompt,
            'timestamp': time.time()
        })

        llm_response = await self.call_vllm(llm_prompt)

        # 4. 候选方案生成
        candidate_schedules = self.extract_schedules(llm_response)

        decision_trace.append({
            'step': 'candidate_generation',
            'count': len(candidate_schedules),
            'candidates': candidate_schedules
        })

        # 5. 风险评估 (GB 38755安全检查)
        ranked_schedules = []
        for schedule in candidate_schedules:
            risk_score = await self.assess_risk(schedule, state)
            safety_check = self.verify_safety_constraint(
                schedule,
                state,
                fault_level='third'  # 三级故障检验
            )

            ranked_schedules.append({
                'schedule': schedule,
                'risk_score': risk_score,
                'safety_passed': safety_check,
                'reasoning': self.explain_risk(schedule, state)
            })

        decision_trace.append({
            'step': 'risk_assessment',
            'schedules': ranked_schedules
        })

        # 6. 最优方案选择
        best_schedule = min(
            [s for s in ranked_schedules if s['safety_passed']],
            key=lambda x: x['risk_score']
        )

        # 7. 决策生成
        decision = SchedulingDecision(
            schedule=best_schedule['schedule'],
            reasoning=best_schedule['reasoning'],
            confidence=self.compute_confidence(best_schedule),
            safety_level=self.assess_safety_level(state),
            requires_approval=best_schedule['risk_score'] > 0.7  # 高风险需人工审批
        )

        decision_trace.append({
            'step': 'decision_generation',
            'decision': decision,
            'approval_required': decision.requires_approval
        })

        # 8. 审计日志记录 (Q/GDW 1597)
        await self.auditLog.recordDecision({
            'decision_id': decision.id,
            'operator': state.current_operator,
            'trace': decision_trace,
            'timestamp': time.time(),
            'state_hash': hash(state)  # 用于追踪
        })

        # 9. 返回可解释的决策
        return {
            **decision.__dict__,
            'explanation': {
                'summary': self.summarize_reasoning(decision_trace),
                'chain_of_thought': decision_trace,  # 完整推理链
                'alternative_options': [s['schedule'] for s in ranked_schedules[:3]],
                'key_factors': self.extract_key_factors(decision_trace)
            }
        }
```

**AI决策的约束检查** (GB 38755)
```python
class SafetyConstraintValidator:
    def verify_schedule_safety(
        self,
        schedule: DispatchSchedule,
        grid_state: GridState
    ) -> SafetyCheckResult:
        """
        验证调度计划是否符合GB 38755安全稳定导则
        """

        violations = []

        # 1. 频率约束 (一级故障)
        # 故障后频率不应低于47.5Hz
        simulated = self.simulate_first_level_fault(grid_state, schedule)
        if simulated['min_frequency'] < 47.5:
            violations.append({
                'type': 'frequency_violation',
                'level': 'first_fault',
                'min_frequency': simulated['min_frequency'],
                'threshold': 47.5
            })

        # 2. 电压约束 (一级故障)
        # 故障后电压不应低于0.9 pu
        if simulated['min_voltage'] < 0.9:
            violations.append({
                'type': 'voltage_violation',
                'level': 'first_fault',
                'min_voltage': simulated['min_voltage'],
                'threshold': 0.9
            })

        # 3. 设备运行约束
        for device in schedule.adjusted_devices:
            # 检查发电机运行限制
            if device.type == 'Generator':
                if not (device.pmin <= device.p_new <= device.pmax):
                    violations.append({
                        'type': 'generator_limit',
                        'device': device.id,
                        'value': device.p_new,
                        'limit': (device.pmin, device.pmax)
                    })

            # 检查线路输电能力
            elif device.type == 'Line':
                if device.p_flow > device.rate_a:
                    violations.append({
                        'type': 'line_overload',
                        'device': device.id,
                        'loading': device.p_flow / device.rate_a,
                        'threshold': 1.0
                    })

        # 4. 二级故障检查 (计算密集, 可选快速版)
        if len(violations) == 0:
            # 检查关键双回线故障
            for line_pair in grid_state.critical_double_circuits:
                simulated_2nd = self.simulate_second_level_fault(
                    grid_state,
                    schedule,
                    line_pair
                )
                if simulated_2nd['controlable'] == False:
                    violations.append({
                        'type': 'second_level_uncontrollable',
                        'fault': line_pair,
                        'reason': simulated_2nd['reason']
                    })

        return SafetyCheckResult(
            passed=len(violations) == 0,
            violations=violations,
            safety_margin=self.compute_safety_margin(simulated)
        )
```

---

## 七、跨模块集成与标准对应

### 模块间通信标准

```
┌─────────────────────────────────────────────────────────┐
│                  事件总线 (Event Bus)                    │
│        (Kafka/RabbitMQ - 事件驱动架构)                  │
├─────────────────────────────────────────────────────────┤
│ 标准: IEC 61970-401 (消息格式)                          │
│      GB/T 35718 (实时性要求)                           │
│      DL/T 2614 (加密与认证)                            │
└─────────────────────────────────────────────────────────┘
         ↑                                         ↑
         │                                         │
    ┌────┴────────────────┬───────────────┬──────┴─────┐
    │                     │               │            │
    ▼                     ▼               ▼            ▼
  CIM模型         SCADA通信         AI决策        故障处置
  (DL/T 890)  (GB/T 35718)    (GB 38755约束)  (FCDS系统)
  导入导出      遥测/遥信      推理与可解释性   故障诊断
  拓扑管理      遥控执行       风险评估        决策生成
              GOOSE保护       人机审批        执行监控
```

### 标准兼容矩阵

| 模块 | 核心标准 | 相关标准 | 优先级 |
|------|---------|---------|--------|
| **前端** | GB/T 22239 | Q/GDW 1597, IEC 61968-8 | ⭐⭐⭐ |
| **API网关** | Q/GDW 1597 | GB/T 22239, DL/T 2614 | ⭐⭐⭐⭐ |
| **CIM数据模型** | DL/T 890-1 | IEC 61970-501, IEC TS 61970-555 | ⭐⭐⭐⭐⭐ |
| **SCADA通信** | GB/T 35718.2 | IEC 61850-8, DL/T 5157 | ⭐⭐⭐⭐⭐ |
| **调度自动化** | Q/GDW 11541 | GB 38755, GB/T 22239, DL/T 2614 | ⭐⭐⭐⭐ |
| **AI决策** | GB 38755 | Q/GDW 1597, DL/T 2614 | ⭐⭐⭐ |

---

## 八、开发检查清单

### 需求评审阶段
- [ ] 确认模块应该遵循的标准清单
- [ ] 标准理解会议 (与架构师、安全负责人)
- [ ] 明确标准在本模块的具体实施要点
- [ ] 制定对应的测试用例框架

### 详细设计阶段
- [ ] 设计文档中引用相关标准编号
- [ ] 列出标准中涉及本模块的所有要求
- [ ] 设计安全架构与加密方案
- [ ] 制定测试计划 (覆盖标准要求)

### 代码实现阶段
- [ ] Code Review时检查标准合规性
- [ ] 集成代码扫描工具 (静态分析)
- [ ] 记录标准偏差与justification
- [ ] 实施安全编码规范 (Q/GDW 1597)

### 测试验证阶段
- [ ] 功能测试覆盖标准要求
- [ ] 性能测试达到标准指标
- [ ] 安全测试验证防护措施
- [ ] 留存标准合规证明文件

### 上线后运维
- [ ] 定期审查标准版本更新
- [ ] 监控标准合规指标 (可用性、延迟等)
- [ ] 记录偏差及改进方案
- [ ] 参与行业标准讨论与反馈

---

**文档维护**: Grid AutoPilot项目组
**最后更新**: 2026-02-18
**版本**: 1.0
