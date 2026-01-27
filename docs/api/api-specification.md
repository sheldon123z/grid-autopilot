# API 设计规范

## 1. API 设计原则

### 1.1 RESTful 规范
- 使用标准HTTP方法 (GET, POST, PUT, DELETE, PATCH)
- 资源命名使用名词复数形式
- 使用HTTP状态码表示结果
- 支持分页、过滤、排序

### 1.2 版本控制
- API路径包含版本号: `/api/v1/...`
- 版本通过URL路径区分

### 1.3 认证授权
- 使用JWT Bearer Token
- 请求头: `Authorization: Bearer <token>`

### 1.4 统一响应格式

```json
{
  "code": 0,
  "message": "success",
  "data": { ... },
  "timestamp": "2025-01-01T00:00:00Z",
  "request_id": "uuid"
}
```

---

## 2. GMCP API

### 2.1 拓扑服务 API

#### 获取电网拓扑
```yaml
GET /api/v1/topology
```

**请求参数**:
| 参数 | 类型 | 必填 | 说明 |
|-----|------|-----|------|
| region | string | 否 | 区域筛选 |
| voltage_level | string | 否 | 电压等级 |
| format | string | 否 | 返回格式 (json/graphml) |

**响应示例**:
```json
{
  "code": 0,
  "data": {
    "nodes": [
      {
        "id": "node_001",
        "type": "substation",
        "name": "110kV某变电站",
        "voltage_level": "110kV",
        "region": "区域A",
        "status": "normal",
        "properties": {}
      }
    ],
    "edges": [
      {
        "id": "edge_001",
        "source": "node_001",
        "target": "node_002",
        "type": "transmission_line",
        "status": "closed"
      }
    ],
    "metadata": {
      "total_nodes": 100,
      "total_edges": 150,
      "last_updated": "2025-01-01T00:00:00Z"
    }
  }
}
```

---

#### 获取节点详情
```yaml
GET /api/v1/topology/nodes/{node_id}
```

**响应示例**:
```json
{
  "code": 0,
  "data": {
    "id": "node_001",
    "type": "substation",
    "name": "110kV某变电站",
    "voltage_level": "110kV",
    "region": "区域A",
    "status": "normal",
    "properties": {
      "capacity": 100,
      "manufacturer": "XXX",
      "install_date": "2020-01-01"
    },
    "connected_nodes": ["node_002", "node_003"],
    "measurements": {
      "voltage": 110.5,
      "current": 250.0,
      "power": 27.5
    }
  }
}
```

---

#### 拓扑变更请求
```yaml
POST /api/v1/topology/changes
```

**请求体**:
```json
{
  "changes": [
    {
      "type": "add_node",
      "node": {
        "id": "node_new",
        "type": "switch",
        "name": "新开关"
      }
    },
    {
      "type": "add_edge",
      "edge": {
        "source": "node_001",
        "target": "node_new"
      }
    }
  ],
  "reason": "设备新增",
  "operator": "user_001"
}
```

**响应**:
```json
{
  "code": 0,
  "data": {
    "change_id": "change_001",
    "status": "pending_review",
    "created_at": "2025-01-01T00:00:00Z"
  }
}
```

---

#### 链路预测
```yaml
POST /api/v1/topology/predict-link
```

**请求体**:
```json
{
  "node_a": "node_001",
  "node_b": "node_002"
}
```

**响应**:
```json
{
  "code": 0,
  "data": {
    "probability": 0.85,
    "confidence": 0.92,
    "explanation": "基于拓扑特征分析，两节点存在连接的可能性较高"
  }
}
```

---

### 2.2 图实校验 API

#### 执行一致性校验
```yaml
POST /api/v1/consistency/check
```

**请求体**:
```json
{
  "scope": {
    "region": "区域A",
    "voltage_level": "110kV"
  },
  "check_types": ["topology", "measurement", "ledger"],
  "options": {
    "detailed_report": true
  }
}
```

**响应**:
```json
{
  "code": 0,
  "data": {
    "check_id": "check_001",
    "status": "completed",
    "summary": {
      "total_checks": 100,
      "passed": 95,
      "failed": 5
    },
    "issues": [
      {
        "type": "topology_mismatch",
        "severity": "warning",
        "location": "node_001",
        "description": "拓扑连接与图纸不一致",
        "suggestion": "建议核实图纸或现场设备状态"
      }
    ]
  }
}
```

---

## 3. ISDP API

### 3.1 调度大模型 API

#### 意图理解
```yaml
POST /api/v1/dispatch/understand
```

**请求体**:
```json
{
  "input": "安排明天对110kV某线路进行检修，确保重要负荷不间断供电",
  "context": {
    "current_mode": "正常运行",
    "date": "2025-01-02"
  }
}
```

**响应**:
```json
{
  "code": 0,
  "data": {
    "intent": {
      "type": "maintenance_scheduling",
      "entities": {
        "target_line": "110kV某线路",
        "date": "2025-01-02",
        "constraint": "重要负荷不间断供电"
      },
      "confidence": 0.95
    }
  }
}
```

---

#### 生成调度计划
```yaml
POST /api/v1/dispatch/plan
```

**请求体**:
```json
{
  "intent": {
    "type": "maintenance_scheduling",
    "entities": {
      "target_line": "110kV某线路",
      "date": "2025-01-02"
    }
  },
  "constraints": [
    {
      "type": "load_continuity",
      "priority": "high",
      "targets": ["重要负荷A", "重要负荷B"]
    }
  ],
  "options": {
    "max_solutions": 3
  }
}
```

**响应**:
```json
{
  "code": 0,
  "data": {
    "plans": [
      {
        "id": "plan_001",
        "name": "方案一：转供后检修",
        "steps": [
          {
            "order": 1,
            "action": "闭合110kV某线路联络开关",
            "target": "switch_001",
            "precondition": "联络线路正常"
          },
          {
            "order": 2,
            "action": "断开110kV某线路进线开关",
            "target": "switch_002"
          }
        ],
        "evaluation": {
          "load_impact": "无",
          "risk_level": "低",
          "operation_count": 5
        }
      }
    ],
    "recommendation": "plan_001"
  }
}
```

---

#### 生成操作票
```yaml
POST /api/v1/dispatch/ticket
```

**请求体**:
```json
{
  "plan_id": "plan_001",
  "template": "standard_operation_ticket",
  "operator_info": {
    "operator": "张三",
    "supervisor": "李四"
  }
}
```

**响应**:
```json
{
  "code": 0,
  "data": {
    "ticket_id": "ticket_001",
    "ticket_number": "2025-0001",
    "content": {
      "title": "110kV某线路检修操作票",
      "date": "2025-01-02",
      "operator": "张三",
      "supervisor": "李四",
      "steps": [
        {
          "order": 1,
          "operation": "核对110kV某线路运行正常",
          "confirmation": ""
        },
        {
          "order": 2,
          "operation": "在110kV某开关控制回路断路器控制把手上悬挂"禁止合闸，有人工作"标识牌",
          "confirmation": ""
        }
      ]
    },
    "validation": {
      "passed": true,
      "checks": [
        {"name": "拓扑校验", "status": "passed"},
        {"name": "顺序校验", "status": "passed"},
        {"name": "安全校验", "status": "passed"}
      ]
    }
  }
}
```

---

### 3.2 自主巡航 API

#### 提交任务
```yaml
POST /api/v1/autopilot/tasks
```

**请求体**:
```json
{
  "ticket_id": "ticket_001",
  "execution_mode": "supervised",
  "auth_level": 2,
  "schedule": {
    "start_time": "2025-01-02T08:00:00Z"
  }
}
```

**响应**:
```json
{
  "code": 0,
  "data": {
    "task_id": "task_001",
    "status": "scheduled",
    "task_graph": {
      "nodes": 10,
      "edges": 12
    }
  }
}
```

---

#### 获取任务状态
```yaml
GET /api/v1/autopilot/tasks/{task_id}
```

**响应**:
```json
{
  "code": 0,
  "data": {
    "task_id": "task_001",
    "status": "running",
    "progress": {
      "total_steps": 10,
      "completed_steps": 5,
      "current_step": {
        "order": 6,
        "name": "断开开关",
        "status": "in_progress"
      }
    },
    "timeline": [
      {
        "step": 1,
        "status": "completed",
        "started_at": "2025-01-02T08:00:00Z",
        "completed_at": "2025-01-02T08:02:00Z"
      }
    ],
    "alerts": []
  }
}
```

---

#### 人工干预
```yaml
POST /api/v1/autopilot/tasks/{task_id}/intervention
```

**请求体**:
```json
{
  "action": "pause",
  "reason": "现场确认情况",
  "operator": "user_001"
}
```

**响应**:
```json
{
  "code": 0,
  "data": {
    "status": "paused",
    "intervention_id": "int_001"
  }
}
```

---

## 4. FCDS API

### 4.1 告警融合 API

#### 获取告警列表
```yaml
GET /api/v1/alarms
```

**请求参数**:
| 参数 | 类型 | 必填 | 说明 |
|-----|------|-----|------|
| status | string | 否 | 状态筛选 (active/acknowledged/resolved) |
| severity | string | 否 | 严重级别 (critical/major/minor) |
| start_time | datetime | 否 | 开始时间 |
| end_time | datetime | 否 | 结束时间 |
| page | int | 否 | 页码 |
| page_size | int | 否 | 每页数量 |

**响应**:
```json
{
  "code": 0,
  "data": {
    "total": 50,
    "items": [
      {
        "id": "alarm_001",
        "type": "protection_action",
        "severity": "critical",
        "source": "110kV某线路保护",
        "description": "距离保护I段动作",
        "timestamp": "2025-01-01T10:00:00Z",
        "status": "active",
        "correlation_id": "event_001"
      }
    ]
  }
}
```

---

### 4.2 故障诊断 API

#### 故障定位诊断
```yaml
POST /api/v1/diagnosis/locate
```

**请求体**:
```json
{
  "event_id": "event_001",
  "alarms": ["alarm_001", "alarm_002", "alarm_003"],
  "time_window": {
    "start": "2025-01-01T09:59:00Z",
    "end": "2025-01-01T10:01:00Z"
  }
}
```

**响应**:
```json
{
  "code": 0,
  "data": {
    "diagnosis_id": "diag_001",
    "fault_location": {
      "segment": "110kV某线路",
      "probability": 0.95,
      "position": {
        "start": "杆塔A",
        "end": "杆塔B",
        "distance": "5.2km"
      }
    },
    "fault_type": {
      "type": "single_phase_ground",
      "probability": 0.88
    },
    "impact_assessment": {
      "affected_loads": ["负荷A", "负荷B"],
      "total_lost_power": 15.5,
      "affected_users": 1200
    },
    "reasoning_chain": [
      {
        "step": 1,
        "evidence": "保护动作信息",
        "inference": "故障发生在保护区内"
      },
      {
        "step": 2,
        "evidence": "故障录波分析",
        "inference": "单相接地故障"
      }
    ]
  }
}
```

---

### 4.3 处置决策 API

#### 生成处置方案
```yaml
POST /api/v1/decision/solutions
```

**请求体**:
```json
{
  "diagnosis_id": "diag_001",
  "objectives": ["minimize_outage", "fast_recovery"],
  "constraints": {
    "max_operations": 10,
    "forbidden_actions": []
  }
}
```

**响应**:
```json
{
  "code": 0,
  "data": {
    "solutions": [
      {
        "id": "sol_001",
        "name": "方案一：快速隔离与转供",
        "objective_scores": {
          "outage_minimization": 0.85,
          "recovery_speed": 0.92
        },
        "steps": [
          {
            "order": 1,
            "action": "断开故障区段两侧开关",
            "targets": ["switch_a", "switch_b"],
            "expected_result": "故障隔离"
          },
          {
            "order": 2,
            "action": "闭合联络开关",
            "targets": ["switch_c"],
            "expected_result": "负荷转供"
          }
        ],
        "metrics": {
          "load_recovery": 0.95,
          "recovery_time_minutes": 5,
          "operation_count": 4
        },
        "safety_check": {
          "power_flow": "passed",
          "n1_security": "passed",
          "voltage_quality": "passed"
        }
      }
    ],
    "recommendation": {
      "solution_id": "sol_001",
      "reason": "该方案恢复速度最快，负荷恢复率最高，且通过所有安全校核"
    }
  }
}
```

---

#### 方案确认执行
```yaml
POST /api/v1/decision/solutions/{solution_id}/execute
```

**请求体**:
```json
{
  "confirmed_by": "dispatcher_001",
  "execution_mode": "step_by_step",
  "priority": "high"
}
```

**响应**:
```json
{
  "code": 0,
  "data": {
    "execution_id": "exec_001",
    "status": "started",
    "current_step": 1,
    "estimated_completion": "2025-01-01T10:15:00Z"
  }
}
```

---

## 5. 公共 API

### 5.1 认证授权

#### 用户登录
```yaml
POST /api/v1/auth/login
```

**请求体**:
```json
{
  "username": "dispatcher001",
  "password": "******"
}
```

**响应**:
```json
{
  "code": 0,
  "data": {
    "access_token": "eyJhbGciOiJIUzI1NiIs...",
    "refresh_token": "eyJhbGciOiJIUzI1NiIs...",
    "expires_in": 3600,
    "user": {
      "id": "user_001",
      "username": "dispatcher001",
      "roles": ["dispatcher", "operator"]
    }
  }
}
```

---

### 5.2 系统状态

#### 健康检查
```yaml
GET /api/v1/health
```

**响应**:
```json
{
  "status": "healthy",
  "version": "1.0.0",
  "services": {
    "gmcp": "healthy",
    "isdp": "healthy",
    "fcds": "healthy"
  },
  "timestamp": "2025-01-01T00:00:00Z"
}
```

---

## 6. 错误码定义

| 错误码 | HTTP状态码 | 说明 |
|-------|-----------|------|
| 0 | 200 | 成功 |
| 1001 | 400 | 请求参数错误 |
| 1002 | 401 | 未认证 |
| 1003 | 403 | 权限不足 |
| 1004 | 404 | 资源不存在 |
| 2001 | 500 | 服务内部错误 |
| 2002 | 503 | 服务不可用 |
| 3001 | 422 | 业务校验失败 |
| 3002 | 409 | 资源冲突 |

---

## 7. WebSocket API

### 7.1 实时告警推送
```
ws://api.example.com/ws/v1/alarms
```

**消息格式**:
```json
{
  "type": "alarm",
  "data": {
    "id": "alarm_001",
    "severity": "critical",
    "message": "110kV某线路保护动作"
  },
  "timestamp": "2025-01-01T10:00:00Z"
}
```

### 7.2 任务执行进度
```
ws://api.example.com/ws/v1/tasks/{task_id}/progress
```

**消息格式**:
```json
{
  "type": "progress",
  "data": {
    "current_step": 5,
    "total_steps": 10,
    "status": "running",
    "message": "正在执行第5步操作"
  },
  "timestamp": "2025-01-01T10:05:00Z"
}
```
