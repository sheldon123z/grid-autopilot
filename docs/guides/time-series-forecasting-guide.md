# 时序预测服务完整指南

> **服务位置**: `services/gmcp/time_series`
> **端口**: 8002
> **API 前缀**: `/gmcp/time-series/api/v1`

---

## 一、服务完备性评估

### ✅ 已完成

| 组件 | 状态 | 说明 |
|------|------|------|
| 模型注册表 | ✅ | 单例 + 懒加载工厂，12个模型 |
| API 端点 | ✅ | forecast, models, autoselect, benchmark |
| 自动选择引擎 | ✅ | 基于数据特征的推荐系统 |
| 配置系统 | ✅ | Pydantic Settings 分层配置 |
| 预处理模块 | ✅ | 缺失值填充、异常检测、时间对齐 |
| 深度学习基类 | ✅ | BaseDeepForecaster with fallback |
| 健康检查 | ✅ | Kubernetes liveness/readiness probes |
| 认证集成 | ✅ | JWT 认证 |

### ⚠️ 待完善

| 组件 | 状态 | 需要做的 |
|------|------|---------|
| 模型权重存放 | ⚠️ | 需创建目录结构 + 下载脚本 |
| 本地缓存管理 | ⚠️ | 需配置 HuggingFace 缓存路径 |
| 文档说明 | ⚠️ | 本文档填补此缺口 |
| GPU 加速 | ⚠️ | 需配置 CUDA 环境 |

---

## 二、模型架构

### 2.1 模型分类（12个）

```
forecasting/
├── classical/          # 经典统计模型（3个）
│   ├── arima_forecaster.py      # Auto-ARIMA (pmdarima)
│   ├── ets_forecaster.py        # 指数平滑 (statsmodels)
│   └── prophet_forecaster.py    # Facebook Prophet
├── deep/               # 深度学习模型（7个）
│   ├── dlinear_forecaster.py    # DLinear (AAAI 2023)
│   ├── patchtst_forecaster.py   # PatchTST (ICLR 2023)
│   ├── itransformer_forecaster.py # iTransformer (ICLR 2024)
│   ├── timemixer_forecaster.py  # TimeMixer (ICLR 2024)
│   ├── informer_forecaster.py   # Informer (AAAI 2021 Best)
│   ├── autoformer_forecaster.py # Autoformer (NeurIPS 2021)
│   └── timesnet_forecaster.py   # TimesNet (ICLR 2023)
└── foundation/         # 基础大模型（2个）
    ├── timesfm_forecaster.py    # Google TimesFM
    └── chronos_forecaster.py    # Amazon Chronos
```

### 2.2 模型特性对比

| 模型 | 类别 | 多变量 | 概率预测 | 延迟(ms) | 内存(MB) | 最少数据 | 最大horizon |
|------|------|--------|----------|----------|----------|----------|-------------|
| ARIMA | Classical | ❌ | ❌ | 50 | 100 | 30 | 365 |
| Prophet | Classical | ❌ | ✅ | 100 | 200 | 10 | 365 |
| ETS | Classical | ❌ | ✅ | 30 | 50 | 20 | 365 |
| DLinear | Deep | ✅ | ❌ | 50 | 500 | 96 | 720 |
| PatchTST | Deep | ✅ | ❌ | 100 | 1000 | 96 | 720 |
| iTransformer | Deep | ✅ | ❌ | 100 | 1000 | 96 | 720 |
| TimeMixer | Deep | ✅ | ❌ | 80 | 800 | 96 | 720 |
| Informer | Deep | ✅ | ❌ | 150 | 1500 | 96 | 720 |
| Autoformer | Deep | ✅ | ❌ | 150 | 1500 | 96 | 720 |
| TimesNet | Deep | ✅ | ❌ | 120 | 1200 | 96 | 720 |
| TimesFM | Foundation | ❌ | ❌ | 200 | 2000 | 32 | 512 |
| Chronos | Foundation | ❌ | ✅ | 300 | 3000 | 32 | 512 |

---

## 三、模型加载与切换机制

### 3.1 懒加载架构

```python
# forecasting/registry.py

class ModelRegistry:
    """单例模型注册表，采用懒加载策略"""

    _model_factories: dict[str, Callable]     # 工厂函数（不立即实例化）
    _model_info: dict[str, ModelInfo]         # 模型元信息
    _model_instances: dict[str, BaseForecaster]  # 缓存的实例

    def get_model(self, model_id: str) -> BaseForecaster:
        """获取模型实例（首次调用时实例化）"""
        if model_id not in self._model_instances:
            factory = self._model_factories.get(model_id)
            if factory:
                self._model_instances[model_id] = factory()  # 懒加载
        return self._model_instances.get(model_id)
```

### 3.2 模型切换流程

```python
# API 调用示例
POST /gmcp/time-series/api/v1/forecast
{
    "data": [1.0, 2.0, 3.0, ...],       # 历史数据
    "model_id": "patchtst",             # 指定模型，或 "auto" 自动选择
    "horizon": 96,                       # 预测步长
    "freq": "15min"                      # 数据频率
}

# 响应
{
    "predictions": [...],
    "model_used": "patchtst",           # 实际使用的模型
    "model_info": {                      # 模型详细信息
        "id": "patchtst",
        "name": "PatchTST",
        "category": "deep",
        ...
    }
}
```

### 3.3 自动模型选择

当 `model_id="auto"` 时，系统会：

1. **分析数据特征**：
   - 数据长度、频率
   - 趋势强度、方向
   - 季节性周期
   - 数据质量（缺失、异常）

2. **推荐最佳模型**：
   - 短序列 + 简单模式 → ARIMA/ETS
   - 长序列 + 复杂模式 → PatchTST/iTransformer
   - 需要不确定性 → Chronos/Prophet
   - 零样本场景 → TimesFM/Chronos

```python
# 自动选择 API
POST /gmcp/time-series/api/v1/autoselect
{
    "data": [...],
    "horizon": 96,
    "latency_budget_ms": 500,           # 延迟预算
    "prefer_probabilistic": true        # 偏好概率预测
}
```

---

## 四、模型权重存放规范

### 4.1 目录结构

```
data/models/
├── classical/                    # 经典模型（无需权重）
│   └── README.md
├── deep/                         # 深度学习模型权重
│   ├── dlinear/
│   │   └── electricity_96_96.pt  # 预训练权重
│   ├── patchtst/
│   │   └── etth1_96_96.pt
│   ├── itransformer/
│   │   └── weather_96_96.pt
│   ├── timemixer/
│   │   └── traffic_96_96.pt
│   ├── informer/
│   │   └── electricity_96_96.pt
│   ├── autoformer/
│   │   └── etth1_96_96.pt
│   └── timesnet/
│       └── weather_96_96.pt
├── foundation/                   # 基础模型（HuggingFace 自动下载）
│   ├── timesfm/
│   │   └── .cache/              # HF 缓存
│   └── chronos/
│       └── .cache/
└── README.md                     # 权重说明文档
```

### 4.2 命名规范

```
{model_name}_{dataset}_{seq_len}_{pred_len}.pt

示例:
- patchtst_electricity_96_96.pt   # PatchTST, 电力数据集, 输入96步, 预测96步
- informer_etth1_336_96.pt        # Informer, ETTh1数据集, 输入336步, 预测96步
```

### 4.3 配置模型路径

**环境变量方式**：
```bash
export GMCP_TS_MODEL_PATH=/data/models
export HF_HOME=/data/models/foundation/.cache  # HuggingFace 缓存
```

**配置文件方式** (`config.yaml`):
```yaml
service:
  model_path: /data/models

# 或在代码中
forecaster = PatchTSTForecaster(
    weights_path="/data/models/deep/patchtst/electricity_96_96.pt"
)
```

---

## 五、模型权重下载脚本

### 5.1 创建下载脚本

```python
#!/usr/bin/env python3
"""
模型权重下载脚本
位置: scripts/download_forecast_models.py
"""

import os
from pathlib import Path

# 配置
MODEL_DIR = Path(os.getenv("GMCP_TS_MODEL_PATH", "data/models"))

# HuggingFace 模型
HF_MODELS = {
    "timesfm": "google/timesfm-1.0-200m",
    "chronos": "amazon/chronos-t5-small",
}

# 预训练权重 URL（需要替换为实际地址）
PRETRAINED_WEIGHTS = {
    "patchtst": "https://example.com/weights/patchtst_electricity_96_96.pt",
    "informer": "https://example.com/weights/informer_electricity_96_96.pt",
    # ... 其他模型
}

def download_hf_models():
    """下载 HuggingFace 模型"""
    from huggingface_hub import snapshot_download

    for name, model_id in HF_MODELS.items():
        cache_dir = MODEL_DIR / "foundation" / name / ".cache"
        cache_dir.mkdir(parents=True, exist_ok=True)
        print(f"Downloading {model_id}...")
        snapshot_download(model_id, cache_dir=str(cache_dir))

def download_pretrained_weights():
    """下载预训练权重"""
    import requests

    for name, url in PRETRAINED_WEIGHTS.items():
        target_dir = MODEL_DIR / "deep" / name
        target_dir.mkdir(parents=True, exist_ok=True)
        target_file = target_dir / Path(url).name

        if not target_file.exists():
            print(f"Downloading {name} weights...")
            response = requests.get(url, stream=True)
            with open(target_file, "wb") as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)

if __name__ == "__main__":
    download_hf_models()
    download_pretrained_weights()
    print("All models downloaded!")
```

### 5.2 使用方式

```bash
# 安装依赖
pip install huggingface_hub requests

# 运行下载
python scripts/download_forecast_models.py

# 或使用 make 命令
make download-forecast-models
```

---

## 六、深度学习模型权重加载

### 6.1 加载机制

```python
# forecasting/deep/base_deep_forecaster.py

class BaseDeepForecaster(BaseForecaster):
    def _load_pretrained_weights(self):
        """加载预训练权重"""
        weights_path = self.config.get("weights_path")

        if weights_path and Path(weights_path).exists():
            state_dict = torch.load(weights_path, map_location=self.device)
            self._model.load_state_dict(state_dict)
            logger.info(f"Loaded weights from {weights_path}")
        else:
            logger.info("No pretrained weights, using random initialization")
```

### 6.2 Fallback 机制

所有深度学习模型都实现了 `_fallback_predict` 方法，当：
- PyTorch 未安装
- 模型加载失败
- 权重文件不存在

时自动回退到简单的统计方法：

```python
def _fallback_predict(self, data, horizon, request):
    """回退到简单预测方法"""
    # 使用指数平滑 + 趋势外推
    predictions = self._simple_exponential_smoothing(data, horizon)
    return ForecastOutput(predictions=predictions, ...)
```

---

## 七、添加新模型指南

### 7.1 创建模型文件

```python
# forecasting/deep/new_model_forecaster.py

from forecasting.deep.base_deep_forecaster import BaseDeepForecaster
from forecasting.base import ForecastOutput, ForecastRequest, ModelCategory, ModelInfo

class NewModelForecaster(BaseDeepForecaster):
    """新模型预测器"""

    @property
    def model_info(self) -> ModelInfo:
        return ModelInfo(
            id="new_model",
            name="New Model",
            category=ModelCategory.DEEP,
            description="Description in English",
            description_zh="中文描述",
            supports_multivariate=True,
            supports_probabilistic=False,
            typical_latency_ms=100,
            memory_mb=1000,
            min_data_points=96,
            max_horizon=720,
            paper_url="https://arxiv.org/abs/xxxx.xxxxx",
        )

    def _build_model(self):
        """构建模型架构"""
        # 实现模型构建逻辑
        pass

    def _predict_with_model(self, data, horizon, request):
        """使用模型预测"""
        # 实现预测逻辑
        pass

    def _fallback_predict(self, data, horizon, request):
        """回退预测方法"""
        # 实现简单回退
        pass
```

### 7.2 注册模型

```python
# forecasting/registry.py

def _import_new_model_forecaster():
    from forecasting.deep.new_model_forecaster import NewModelForecaster
    return NewModelForecaster()

# 在 _register_all_models() 中添加
registry.register(
    "new_model",
    lambda: _import_new_model_forecaster(),
    NewModelForecaster().model_info
)
```

---

## 八、API 端点详解

### 8.1 执行预测

```http
POST /gmcp/time-series/api/v1/forecast
Authorization: Bearer <token>
Content-Type: application/json

{
    "data": [1.0, 2.0, 3.0, ...],      # 必填：历史数据数组
    "timestamps": ["2024-01-01T00:00:00Z", ...],  # 可选：时间戳
    "model_id": "auto",                 # 可选：模型ID，默认"auto"
    "horizon": 96,                      # 可选：预测步长，默认96
    "freq": "15min",                    # 可选：数据频率，默认"15min"
    "confidence_level": 0.95,           # 可选：置信水平，默认0.95
    "return_components": false          # 可选：返回分解组件
}
```

### 8.2 列出模型

```http
GET /gmcp/time-series/api/v1/models?category=deep&supports_probabilistic=true
Authorization: Bearer <token>
```

### 8.3 自动选择

```http
POST /gmcp/time-series/api/v1/autoselect
Authorization: Bearer <token>
Content-Type: application/json

{
    "data": [...],
    "horizon": 96,
    "latency_budget_ms": 500,
    "prefer_probabilistic": true
}
```

### 8.4 基准测试

```http
POST /gmcp/time-series/api/v1/models/patchtst/benchmark
Authorization: Bearer <token>
Content-Type: application/json

{
    "test_data": [...],
    "test_timestamps": [...],
    "horizons": [24, 48, 96, 192],
    "metrics": ["mae", "mse", "mape"]
}
```

---

## 九、部署配置

### 9.1 环境变量

```bash
# 基础配置
GMCP_TS_SERVICE_NAME=gmcp-time-series
GMCP_TS_PORT=8002
GMCP_TS_DEBUG=false

# 模型配置
GMCP_TS_MODEL_PATH=/data/models
HF_HOME=/data/models/foundation/.cache

# 推理配置
INFERENCE_DEVICE=cuda            # cuda 或 cpu
INFERENCE_PRECISION=fp16         # fp32, fp16, bf16
INFERENCE_BATCH_SIZE=256

# 认证
JWT_SECRET_KEY=your-secret-key

# 可选：外部服务
KAFKA_BOOTSTRAP_SERVERS=localhost:9092
REDIS_HOST=localhost
REDIS_PORT=6379
```

### 9.2 Docker 部署

```bash
# 构建镜像
docker build -f services/gmcp/time_series/Dockerfile \
  -t grid-autopilot/gmcp-time-series:latest .

# 运行容器
docker run -d \
  -p 8002:8002 \
  -v /path/to/models:/data/models \
  -e GMCP_TS_MODEL_PATH=/data/models \
  -e JWT_SECRET_KEY=your-secret \
  grid-autopilot/gmcp-time-series:latest
```

### 9.3 Kubernetes 部署

```yaml
# infrastructure/k8s/gmcp-time-series.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: gmcp-time-series
spec:
  replicas: 2
  template:
    spec:
      containers:
      - name: time-series
        image: grid-autopilot/gmcp-time-series:latest
        ports:
        - containerPort: 8002
        env:
        - name: GMCP_TS_MODEL_PATH
          value: /data/models
        volumeMounts:
        - name: models
          mountPath: /data/models
        resources:
          limits:
            nvidia.com/gpu: 1      # GPU 支持
            memory: 8Gi
          requests:
            memory: 4Gi
      volumes:
      - name: models
        persistentVolumeClaim:
          claimName: forecast-models-pvc
```

---

## 十、故障排查

### 10.1 常见问题

| 问题 | 原因 | 解决方案 |
|------|------|---------|
| `Model not found` | 模型未注册 | 检查 registry.py 中是否注册 |
| `Weights not found` | 权重文件缺失 | 运行下载脚本或设置正确路径 |
| `CUDA out of memory` | GPU 内存不足 | 减小 batch_size 或使用 fp16 |
| `Timeout` | 预测太慢 | 使用更轻量模型或减小 horizon |
| `Import error` | 依赖未安装 | `pip install -r requirements.txt` |

### 10.2 日志查看

```bash
# 服务日志
docker logs gmcp-time-series

# Kubernetes 日志
kubectl logs -f deployment/gmcp-time-series -n grid-autopilot
```

---

## 十一、性能优化

### 11.1 模型优化

```python
# 使用 TorchScript 编译
model = torch.jit.script(model)

# 使用 torch.compile (PyTorch 2.0+)
model = torch.compile(model, mode="reduce-overhead")
```

### 11.2 推理优化

```bash
# 启用 FP16 推理
INFERENCE_PRECISION=fp16

# 启用 torch.compile
INFERENCE_USE_TORCH_COMPILE=true
```

### 11.3 批处理

```python
# 批量预测
POST /gmcp/time-series/api/v1/forecast/batch
{
    "requests": [
        {"data": [...], "horizon": 96},
        {"data": [...], "horizon": 48},
        ...
    ]
}
```

---

*文档版本: 1.0.0*
*最后更新: 2026-01-27*
