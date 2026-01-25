# FCDS Explanation Service

方案解释服务 - 为AI决策生成人类可读的解释。

## 功能特性

1. **决策摘要生成** - 生成决策的简明摘要
2. **推理链可视化** - 展示决策过程的步骤和逻辑
3. **风险因素分析** - 分析决策涉及的风险
4. **方案对比分析** - 比较不同方案的优劣

## API端点

### 生成解释
```http
POST /v1/explain
```

生成指定类型的解释（summary, reasoning_chain, risk_analysis, comparison）。

### 获取推理链
```http
POST /v1/explain/reasoning-chain
```

构建并返回决策的完整推理链，包括可视化数据。

### 风险分析
```http
POST /v1/explain/risks
```

分析决策涉及的风险因素，提供风险评估和缓解建议。

### 方案对比
```http
POST /v1/explain/compare
```

比较主要决策方案与备选方案。

## 快速开始

### 安装依赖
```bash
pip install -r requirements.txt
```

### 运行服务
```bash
python -m services.fcds.explanation.main
```

服务将在 `http://localhost:8113` 启动。

### API文档
启动后访问 `http://localhost:8113/docs` 查看交互式API文档。

## 配置

通过环境变量配置服务：

```bash
# 服务配置
export EXPLANATION_SERVICE_HOST=0.0.0.0
export EXPLANATION_SERVICE_PORT=8113

# LLM配置（可选）
export EXPLANATION_LLM_ENDPOINT=http://llm-service:8000
export EXPLANATION_USE_LLM_GENERATION=false

# 解释配置
export EXPLANATION_MAX_REASONING_STEPS=20
export EXPLANATION_MAX_RISK_FACTORS=10
```

## 示例请求

### 生成决策摘要
```bash
curl -X POST http://localhost:8113/v1/explain \
  -H "Content-Type: application/json" \
  -d '{
    "decision_id": "DEC_001",
    "explanation_type": "summary",
    "decision_data": {
      "decision_type": "isolation",
      "confidence_score": 0.85,
      "risk_score": 0.3,
      "steps": [...]
    }
  }'
```

### 获取推理链
```bash
curl -X POST http://localhost:8113/v1/explain/reasoning-chain \
  -H "Content-Type: application/json" \
  -d '{
    "decision_id": "DEC_001",
    "decision_data": {...},
    "include_visualization": true
  }'
```

## 架构说明

- `config.py` - 服务配置
- `models.py` - 数据模型定义
- `explainer.py` - 核心解释器逻辑
- `reasoning_chain.py` - 推理链构建器
- `main.py` - FastAPI应用入口

## 技术栈

- Python 3.11+
- FastAPI
- Pydantic v2
- 支持模板和LLM两种生成模式
