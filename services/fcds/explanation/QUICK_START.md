# FCDS Explanation Service - 快速开始指南

## 快速启动

### 1. 安装依赖
```bash
cd services/fcds/explanation
pip install -r requirements.txt
```

### 2. 启动服务
```bash
python -m services.fcds.explanation.main
```

服务将在 `http://localhost:8113` 启动。

### 3. 查看API文档
打开浏览器访问：
```
http://localhost:8113/docs
```

## 基本使用示例

### 示例1：生成决策摘要

```bash
curl -X POST http://localhost:8113/v1/explain \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{
    "decision_id": "DEC_001",
    "explanation_type": "summary",
    "decision_data": {
      "decision_id": "DEC_001",
      "decision_type": "isolation",
      "confidence_score": 0.85,
      "risk_score": 0.35,
      "steps": [
        {
          "step_number": 1,
          "description": "Open breaker CB_01",
          "actions": [{"type": "open_breaker", "device_id": "CB_01"}],
          "confidence": 0.9
        }
      ],
      "expected_load_restored": 50.0,
      "estimated_total_duration": 120.0
    },
    "detail_level": "normal"
  }'
```

**响应示例：**
```json
{
  "decision_id": "DEC_001",
  "explanation_type": "summary",
  "summary": {
    "decision_id": "DEC_001",
    "decision_type": "isolation",
    "objective": "Isolate faulted equipment to prevent cascading failures",
    "rationale": "Based on fault analysis, a isolation strategy with 1 steps was selected with 85% confidence.",
    "key_factors": [
      "High confidence in decision accuracy",
      "Low risk of adverse impact",
      "Simple execution with few steps"
    ],
    "confidence": 0.85,
    "risk_level": "medium",
    "expected_impact": "Expected to restore 50.0 MW of load within 120 seconds. Moderate system impact expected."
  },
  "natural_language_explanation": "Decision Summary for DEC_001\n\nType: isolation\nObjective: Isolate faulted equipment...",
  "timestamp": "2026-01-25T17:51:00Z"
}
```

### 示例2：获取推理链

```bash
curl -X POST http://localhost:8113/v1/explain/reasoning-chain \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{
    "decision_id": "DEC_001",
    "decision_data": {
      "decision_id": "DEC_001",
      "decision_type": "isolation",
      "confidence_score": 0.85,
      "steps": [
        {
          "step_number": 1,
          "description": "Open breaker CB_01",
          "actions": [{"type": "open_breaker"}],
          "confidence": 0.9
        }
      ]
    },
    "include_visualization": true
  }'
```

**响应包含：**
- `reasoning_chain` - 推理步骤列表
- `chain_graph` - 可视化图结构（nodes和edges）
- `summary` - 推理链摘要

### 示例3：风险分析

```bash
curl -X POST http://localhost:8113/v1/explain/risks \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{
    "decision_id": "DEC_001",
    "decision_data": {
      "decision_id": "DEC_001",
      "decision_type": "isolation",
      "confidence_score": 0.55,
      "risk_score": 0.7,
      "steps": [{"step_number": 1}],
      "validation_summary": {"total_violations": 2}
    },
    "risk_threshold": 0.5
  }'
```

**响应示例：**
```json
{
  "decision_id": "DEC_001",
  "overall_risk_score": 0.7,
  "risk_level": "high",
  "risk_factors": [
    {
      "factor_id": "risk_001",
      "name": "Low Confidence",
      "description": "Decision confidence is 0.55",
      "severity": "medium",
      "probability": 0.45,
      "impact": "Uncertain outcome, may require human intervention",
      "mitigation": "Require manual review before execution"
    },
    {
      "factor_id": "risk_002",
      "name": "High Risk Score",
      "description": "Overall risk score is 0.70",
      "severity": "high",
      "probability": 0.7,
      "impact": "Potential for adverse system impact",
      "mitigation": "Implement safety checks and prepare contingency plans"
    },
    {
      "factor_id": "risk_003",
      "name": "Validation Violations",
      "description": "Decision has 2 validation violations",
      "severity": "medium",
      "probability": 0.8,
      "impact": "Safety constraints may be violated during execution",
      "mitigation": "Resolve violations before execution"
    }
  ],
  "mitigation_summary": "Key mitigation measures:\n1. Require manual review before execution\n2. Implement safety checks...",
  "recommendations": [
    "Overall risk (0.70) exceeds threshold (0.50)",
    "Consider manual review before execution",
    "Address high severity risk: High Risk Score"
  ]
}
```

### 示例4：方案对比

```bash
curl -X POST http://localhost:8113/v1/explain/compare \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{
    "decision_id": "DEC_001",
    "primary_decision": {
      "decision_id": "DEC_001",
      "decision_type": "restoration",
      "confidence_score": 0.75,
      "risk_score": 0.5,
      "steps": [{"step_number": 1}],
      "expected_load_restored": 100.0,
      "estimated_total_duration": 150.0,
      "expected_cost": 2000.0
    },
    "alternative_decisions": [],
    "comparison_criteria": ["confidence", "risk", "duration", "cost"]
  }'
```

**响应包含：**
- `primary_option` - 主要方案
- `alternatives` - 备选方案列表（保守方案、激进方案）
- `comparison_matrix` - 对比矩阵
- `ranking` - 方案排名
- `recommendation` - 推荐建议

## Python客户端示例

```python
import httpx

class ExplanationClient:
    def __init__(self, base_url="http://localhost:8113", token=None):
        self.base_url = base_url
        self.headers = {
            "Content-Type": "application/json",
        }
        if token:
            self.headers["Authorization"] = f"Bearer {token}"

    def explain(self, decision_id, explanation_type, decision_data, **kwargs):
        """生成解释"""
        payload = {
            "decision_id": decision_id,
            "explanation_type": explanation_type,
            "decision_data": decision_data,
            **kwargs
        }

        response = httpx.post(
            f"{self.base_url}/v1/explain",
            json=payload,
            headers=self.headers,
            timeout=30.0
        )
        response.raise_for_status()
        return response.json()

    def get_reasoning_chain(self, decision_id, decision_data, include_visualization=True):
        """获取推理链"""
        payload = {
            "decision_id": decision_id,
            "decision_data": decision_data,
            "include_visualization": include_visualization
        }

        response = httpx.post(
            f"{self.base_url}/v1/explain/reasoning-chain",
            json=payload,
            headers=self.headers,
            timeout=30.0
        )
        response.raise_for_status()
        return response.json()

    def analyze_risks(self, decision_id, decision_data, risk_threshold=0.5):
        """分析风险"""
        payload = {
            "decision_id": decision_id,
            "decision_data": decision_data,
            "risk_threshold": risk_threshold
        }

        response = httpx.post(
            f"{self.base_url}/v1/explain/risks",
            json=payload,
            headers=self.headers,
            timeout=30.0
        )
        response.raise_for_status()
        return response.json()

    def compare_alternatives(self, decision_id, primary_decision, alternative_decisions=None, criteria=None):
        """对比方案"""
        payload = {
            "decision_id": decision_id,
            "primary_decision": primary_decision,
            "alternative_decisions": alternative_decisions or [],
            "comparison_criteria": criteria or ["confidence", "risk", "duration", "cost"]
        }

        response = httpx.post(
            f"{self.base_url}/v1/explain/compare",
            json=payload,
            headers=self.headers,
            timeout=30.0
        )
        response.raise_for_status()
        return response.json()

# 使用示例
client = ExplanationClient(token="your_jwt_token")

# 生成摘要
summary = client.explain(
    decision_id="DEC_001",
    explanation_type="summary",
    decision_data={
        "decision_type": "isolation",
        "confidence_score": 0.85,
        "risk_score": 0.35,
        "steps": [...]
    }
)

print(summary["natural_language_explanation"])

# 获取推理链
chain = client.get_reasoning_chain(
    decision_id="DEC_001",
    decision_data={...}
)

# 渲染推理链图
render_graph(chain["chain_graph"]["nodes"], chain["chain_graph"]["edges"])

# 分析风险
risks = client.analyze_risks(
    decision_id="DEC_001",
    decision_data={...},
    risk_threshold=0.6
)

for risk in risks["risk_factors"]:
    print(f"Risk: {risk['name']} ({risk['severity']})")
    print(f"  Mitigation: {risk['mitigation']}")
```

## 环境变量配置

```bash
# 服务配置
export EXPLANATION_SERVICE_HOST=0.0.0.0
export EXPLANATION_SERVICE_PORT=8113
export EXPLANATION_SERVICE_LOG_LEVEL=INFO

# 解释配置
export EXPLANATION_MAX_REASONING_STEPS=20
export EXPLANATION_MAX_RISK_FACTORS=10
export EXPLANATION_MAX_ALTERNATIVES=5

# JWT认证
export JWT_SECRET_KEY=your-secret-key-here
```

## Docker部署

```bash
# 构建镜像
docker build -t fcds-explanation:latest -f Dockerfile ../../..

# 运行容器
docker run -d \
  --name fcds-explanation \
  -p 8113:8113 \
  -e EXPLANATION_SERVICE_LOG_LEVEL=INFO \
  -e JWT_SECRET_KEY=your-secret-key \
  fcds-explanation:latest

# 查看日志
docker logs -f fcds-explanation

# 停止容器
docker stop fcds-explanation
```

或使用 docker-compose:

```bash
docker-compose up -d
docker-compose logs -f
docker-compose down
```

## 健康检查

```bash
# 详细健康检查
curl http://localhost:8113/health

# Liveness探针
curl http://localhost:8113/health/live

# Readiness探针
curl http://localhost:8113/health/ready
```

## 常见问题

### 1. 服务无法启动
- 检查端口8113是否被占用
- 检查依赖是否正确安装
- 查看日志了解详细错误信息

### 2. 认证失败
- 确保提供了有效的JWT token
- 检查JWT_SECRET_KEY配置是否正确
- Token格式：`Authorization: Bearer YOUR_TOKEN`

### 3. 推理链为空
- 检查decision_data是否包含steps字段
- 确保决策数据格式正确

### 4. 风险因素过少
- 降低risk_threshold以获取更多风险因素
- 检查decision_data是否包含完整的评分信息

## 下一步

- 查看 [README.md](./README.md) 了解功能特性
- 查看 [IMPLEMENTATION_SUMMARY.md](./IMPLEMENTATION_SUMMARY.md) 了解技术细节
- 访问 `/docs` 查看完整API文档
- 运行测试：`pytest test_explanation.py -v`

## 支持

如有问题，请联系项目负责人或提交Issue。
