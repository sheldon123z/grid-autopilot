# 多模型时序预测功能规划方案

## 📋 项目概述

为 Grid AutoPilot 时序分析页面添加多种时序预测模型支持，整合 [Time-Series-Library](https://github.com/thuml/Time-Series-Library) 和 HuggingFace 生态系统中的先进模型。

**目标**：为电网调度场景提供多种预测算法选择，支持负荷预测、电压预测、故障趋势预测等关键业务场景。

---

## 🏗️ 系统架构

### 整体架构图

```
┌─────────────────────────────────────────────────────────────────────────┐
│                          Frontend (React)                                │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │                  TimeSeriesAnalyzer.tsx                          │   │
│  │  ┌──────────────┐ ┌──────────────┐ ┌──────────────┐ ┌────────┐ │   │
│  │  │   Waveform   │ │  FFT Spectrum │ │ Correlation  │ │Forecast│ │   │
│  │  │   (现有)     │ │   (现有)      │ │   (现有)     │ │ (新增) │ │   │
│  │  └──────────────┘ └──────────────┘ └──────────────┘ └────────┘ │   │
│  │                                                                   │   │
│  │  ┌─────────────────────────────────────────────────────────────┐│   │
│  │  │           Model Selector & Configuration Panel (新增)       ││   │
│  │  │  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌───────┐││   │
│  │  │  │ PatchTST│ │Informer │ │TimesFM  │ │ Prophet │ │ iTransf│││   │
│  │  │  └─────────┘ └─────────┘ └─────────┘ └─────────┘ └───────┘││   │
│  │  └─────────────────────────────────────────────────────────────┘│   │
│  └─────────────────────────────────────────────────────────────────┘   │
└────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                    Backend: time-series Service (8002)                   │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │                   Forecasting Engine (新增模块)                   │   │
│  │                                                                   │   │
│  │  ┌─────────────────────────────────────────────────────────┐    │   │
│  │  │                    Model Registry                        │    │   │
│  │  │  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐       │    │   │
│  │  │  │Classical│ │  Deep   │ │Foundation│ │ Custom  │       │    │   │
│  │  │  │ Models  │ │ Models  │ │  Models  │ │ Models  │       │    │   │
│  │  │  └─────────┘ └─────────┘ └─────────┘ └─────────┘       │    │   │
│  │  └─────────────────────────────────────────────────────────┘    │   │
│  │                                                                   │   │
│  │  ┌─────────────────────┐  ┌─────────────────────────────────┐  │   │
│  │  │   Model Inference   │  │    Ensemble & AutoML Engine     │  │   │
│  │  │   ┌─────────────┐   │  │  ┌──────────┐ ┌──────────────┐ │  │   │
│  │  │   │ GPU Accel.  │   │  │  │Voting    │ │Auto Selection│ │  │   │
│  │  │   │ (Optional)  │   │  │  │Ensemble  │ │   Engine     │ │  │   │
│  │  │   └─────────────┘   │  │  └──────────┘ └──────────────┘ │  │   │
│  │  └─────────────────────┘  └─────────────────────────────────┘  │   │
│  └─────────────────────────────────────────────────────────────────┘   │
└────────────────────────────────────────────────────────────────────────┘
                                    │
                     ┌──────────────┼──────────────┐
                     ▼              ▼              ▼
         ┌─────────────────┐ ┌──────────┐ ┌────────────────┐
         │Time-Series-Lib  │ │HuggingFace│ │  Local Cache   │
         │   (30+ models)  │ │Inference  │ │  (Redis/File)  │
         └─────────────────┘ └──────────┘ └────────────────┘
```

---

## 📊 模型分类与选型

### 第一层：经典统计模型 (Classical Models)

| 模型 | 特点 | 适用场景 | 推理速度 | 依赖 |
|------|------|---------|---------|------|
| **ARIMA/SARIMA** | 自回归移动平均，处理季节性 | 周期性负荷预测 | 极快 (<10ms) | pmdarima |
| **Prophet** | Facebook开源，自动处理节假日 | 长期趋势预测 | 快 (<50ms) | prophet |
| **Exponential Smoothing** | 简单高效，适合短期预测 | 实时短期预测 | 极快 (<5ms) | statsmodels |
| **Holt-Winters** | 三参数平滑，处理趋势+季节 | 电力需求预测 | 极快 (<5ms) | statsmodels |

### 第二层：深度学习模型 (Deep Learning Models from TSLib)

| 模型 | 架构 | 特点 | 适用场景 | 论文 |
|------|------|------|---------|------|
| **PatchTST** | Transformer + Patching | SOTA效果，Channel-Independent | 多变量长期预测 | ICLR 2023 |
| **iTransformer** | Inverted Transformer | 变量间依赖建模 | 多变量预测 | ICLR 2024 |
| **TimeMixer** | MLP-Mixer | 高效多尺度分解 | 长序列预测 | ICLR 2024 |
| **DLinear** | Linear | 简单高效baseline | 快速预测基准 | AAAI 2023 |
| **TimesNet** | CNN + FFT | 多周期建模 | 周期性信号 | ICLR 2023 |
| **Informer** | Sparse Attention | 长序列高效 | 超长预测(720+) | AAAI 2021 Best |
| **Autoformer** | Auto-Correlation | 自动周期分解 | 季节性预测 | NeurIPS 2021 |
| **FEDformer** | Frequency Enhanced | 频域增强 | 高频信号预测 | ICML 2022 |

### 第三层：基础模型 (Foundation Models)

| 模型 | 来源 | 特点 | 零样本能力 | 访问方式 |
|------|------|------|----------|---------|
| **TimesFM** | Google | 大规模预训练 | ✅ 强 | HuggingFace |
| **Chronos** | Amazon | 概率预测 | ✅ 强 | HuggingFace |
| **Moirai** | Salesforce | 通用时序基础模型 | ✅ 强 | HuggingFace |
| **Timer** | 清华 | 生成式预训练 | ✅ 中 | HuggingFace |
| **Sundial** | 清华 | 万亿时间点预训练 | ✅ 强 | ICML 2025 |

---

## 🛠️ 实现规划

### Phase 1: 后端预测引擎 (Backend Forecasting Engine)

#### 1.1 新增 API 端点

```python
# services/gmcp/time-series/routers/forecast.py

@router.post("/api/v1/forecast", response_model=ForecastResponse)
async def forecast_time_series(request: ForecastRequest) -> ForecastResponse:
    """
    时序预测 API

    支持多种模型和预测配置
    """
    pass

@router.get("/api/v1/models")
async def list_available_models() -> ModelListResponse:
    """列出所有可用的预测模型"""
    pass

@router.post("/api/v1/models/{model_id}/benchmark")
async def benchmark_model(model_id: str, request: BenchmarkRequest) -> BenchmarkResponse:
    """对特定模型进行基准测试"""
    pass

@router.post("/api/v1/autoselect")
async def auto_select_model(request: AutoSelectRequest) -> AutoSelectResponse:
    """根据数据特征自动选择最佳模型"""
    pass
```

#### 1.2 数据模型定义

```python
# services/gmcp/time-series/schemas/forecast.py

class ForecastRequest(BaseModel):
    """预测请求"""
    data: list[float]                      # 历史数据
    timestamps: list[str] | None = None    # 时间戳
    model_id: str = "auto"                 # 模型ID或"auto"自动选择
    horizon: int = 96                      # 预测步长（默认96步=24小时@15min）
    freq: str = "15min"                    # 数据频率
    confidence_level: float = 0.95         # 置信区间
    return_components: bool = False        # 是否返回分解组件

class ForecastResponse(BaseModel):
    """预测响应"""
    predictions: list[float]               # 点预测值
    timestamps: list[str]                  # 预测时间戳
    lower_bound: list[float] | None        # 置信下界
    upper_bound: list[float] | None        # 置信上界
    model_used: str                        # 实际使用的模型
    model_info: ModelInfo                  # 模型元信息
    metrics: ForecastMetrics | None        # 预测质量指标
    processing_time_ms: float

class ModelInfo(BaseModel):
    """模型信息"""
    id: str
    name: str
    category: Literal["classical", "deep", "foundation"]
    description: str
    supports_multivariate: bool
    supports_probabilistic: bool
    typical_latency_ms: float
    memory_mb: float

class ForecastMetrics(BaseModel):
    """预测质量指标"""
    mape: float | None = None    # 平均绝对百分比误差
    rmse: float | None = None    # 均方根误差
    mae: float | None = None     # 平均绝对误差
    smape: float | None = None   # 对称MAPE
```

#### 1.3 模型注册表架构

```python
# services/gmcp/time-series/forecasting/registry.py

class ModelRegistry:
    """模型注册表 - 管理所有可用的预测模型"""

    def __init__(self):
        self._models: dict[str, BaseForecaster] = {}
        self._model_info: dict[str, ModelInfo] = {}

    def register(self, model_id: str, model: BaseForecaster, info: ModelInfo):
        """注册模型"""
        self._models[model_id] = model
        self._model_info[model_id] = info

    def get_model(self, model_id: str) -> BaseForecaster:
        """获取模型实例"""
        return self._models.get(model_id)

    def list_models(self, category: str | None = None) -> list[ModelInfo]:
        """列出所有模型"""
        models = list(self._model_info.values())
        if category:
            models = [m for m in models if m.category == category]
        return models

# 初始化时注册所有模型
def setup_model_registry() -> ModelRegistry:
    registry = ModelRegistry()

    # Classical Models
    registry.register("arima", ARIMAForecaster(), ModelInfo(...))
    registry.register("prophet", ProphetForecaster(), ModelInfo(...))
    registry.register("ets", ETSForecaster(), ModelInfo(...))

    # Deep Learning Models (Time-Series-Library)
    registry.register("patchtst", PatchTSTForecaster(), ModelInfo(...))
    registry.register("itransformer", iTransformerForecaster(), ModelInfo(...))
    registry.register("timemixer", TimeMixerForecaster(), ModelInfo(...))
    registry.register("dlinear", DLinearForecaster(), ModelInfo(...))
    registry.register("informer", InformerForecaster(), ModelInfo(...))
    registry.register("autoformer", AutoformerForecaster(), ModelInfo(...))

    # Foundation Models (HuggingFace)
    registry.register("timesfm", TimesFMForecaster(), ModelInfo(...))
    registry.register("chronos", ChronosForecaster(), ModelInfo(...))

    return registry
```

#### 1.4 Time-Series-Library 集成

```python
# services/gmcp/time-series/forecasting/tslib_adapter.py

"""
Time-Series-Library 适配器
参考: https://github.com/thuml/Time-Series-Library
"""

import sys
from pathlib import Path

# 添加 TSLib 路径
TSLIB_PATH = Path(__file__).parent / "vendor" / "Time-Series-Library"
sys.path.insert(0, str(TSLIB_PATH))

from models import (
    PatchTST, iTransformer, TimeMixer, DLinear,
    TimesNet, Informer, Autoformer, FEDformer
)

class TSLibAdapter:
    """Time-Series-Library 适配器"""

    MODEL_MAP = {
        "patchtst": PatchTST,
        "itransformer": iTransformer,
        "timemixer": TimeMixer,
        "dlinear": DLinear,
        "timesnet": TimesNet,
        "informer": Informer,
        "autoformer": Autoformer,
        "fedformer": FEDformer,
    }

    def __init__(self, model_name: str, config: dict):
        self.model_class = self.MODEL_MAP[model_name]
        self.config = self._build_config(config)
        self.model = self.model_class(self.config)

    def _build_config(self, user_config: dict) -> argparse.Namespace:
        """构建 TSLib 兼容的配置"""
        default_config = {
            "seq_len": 96,
            "pred_len": 96,
            "enc_in": 1,
            "dec_in": 1,
            "c_out": 1,
            "d_model": 512,
            "n_heads": 8,
            "e_layers": 2,
            "d_layers": 1,
            "d_ff": 2048,
            "dropout": 0.05,
        }
        merged = {**default_config, **user_config}
        return argparse.Namespace(**merged)

    def forecast(self, x: torch.Tensor) -> torch.Tensor:
        """执行预测"""
        self.model.eval()
        with torch.no_grad():
            return self.model(x)
```

#### 1.5 HuggingFace 模型集成

```python
# services/gmcp/time-series/forecasting/huggingface_adapter.py

"""
HuggingFace 时序模型适配器
"""

from transformers import (
    TimeSeriesTransformerForPrediction,
    InformerForPrediction,
    AutoformerForPrediction,
    PatchTSTForPrediction,
)

class HuggingFaceTimeSeriesAdapter:
    """HuggingFace Transformers 时序模型适配器"""

    MODEL_MAP = {
        "hf-transformer": "huggingface/time-series-transformer-tourism-monthly",
        "hf-informer": "huggingface/informer-tourism-monthly",
        "hf-autoformer": "huggingface/autoformer-tourism-monthly",
        "hf-patchtst": "ibm/patchtst-etth1-forecast",
    }

    def __init__(self, model_id: str, device: str = "cuda"):
        self.device = device
        self.model_path = self.MODEL_MAP.get(model_id, model_id)
        self._load_model()

    def _load_model(self):
        """加载预训练模型"""
        self.model = PatchTSTForPrediction.from_pretrained(self.model_path)
        self.model.to(self.device)
        self.model.eval()

    def forecast(self, past_values: np.ndarray, horizon: int) -> ForecastOutput:
        """执行预测"""
        inputs = self._prepare_inputs(past_values)
        with torch.no_grad():
            outputs = self.model.generate(
                past_values=inputs["past_values"],
                past_time_features=inputs["past_time_features"],
                future_time_features=inputs["future_time_features"],
            )
        return self._postprocess(outputs)


class TimesFMAdapter:
    """Google TimesFM 模型适配器"""

    def __init__(self):
        # TimesFM 需要特殊安装
        try:
            from timesfm import TimesFmPrediction
            self.model = TimesFmPrediction.from_pretrained("google/timesfm-1.0-200m")
        except ImportError:
            raise ImportError("TimesFM not installed. Run: pip install timesfm")

    def forecast(self, context: np.ndarray, horizon: int) -> np.ndarray:
        """执行零样本预测"""
        return self.model.forecast(context, horizon)


class ChronosAdapter:
    """Amazon Chronos 模型适配器"""

    MODELS = {
        "chronos-tiny": "amazon/chronos-t5-tiny",
        "chronos-mini": "amazon/chronos-t5-mini",
        "chronos-small": "amazon/chronos-t5-small",
        "chronos-base": "amazon/chronos-t5-base",
        "chronos-large": "amazon/chronos-t5-large",
    }

    def __init__(self, model_size: str = "small"):
        from chronos import ChronosPipeline
        model_path = self.MODELS.get(f"chronos-{model_size}")
        self.pipeline = ChronosPipeline.from_pretrained(
            model_path,
            device_map="auto",
            torch_dtype=torch.float16,
        )

    def forecast(
        self,
        context: np.ndarray,
        horizon: int,
        num_samples: int = 20,
    ) -> ForecastOutput:
        """
        执行概率预测

        返回多个样本用于计算置信区间
        """
        predictions = self.pipeline.predict(
            context=torch.tensor(context),
            prediction_length=horizon,
            num_samples=num_samples,
        )
        return ForecastOutput(
            mean=predictions.mean(axis=0),
            lower=np.percentile(predictions, 2.5, axis=0),
            upper=np.percentile(predictions, 97.5, axis=0),
            samples=predictions,
        )
```

### Phase 2: 前端预测功能 (Frontend Forecasting UI)

#### 2.1 新增 Forecast Tab

```tsx
// frontend/src/pages/gmcp/TimeSeriesAnalyzer.tsx (扩展)

// 新增状态
const [activeTab, setActiveTab] = useState<"waveform" | "spectrum" | "correlation" | "forecast">("waveform");
const [selectedModel, setSelectedModel] = useState<string>("auto");
const [forecastHorizon, setForecastHorizon] = useState<number>(96);
const [forecastData, setForecastData] = useState<ForecastResponse | null>(null);
const [availableModels, setAvailableModels] = useState<ModelInfo[]>([]);
const [isForecasting, setIsForecasting] = useState(false);

// 新增 Tab 按钮
<button
  onClick={() => setActiveTab("forecast")}
  className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-all ${
    activeTab === "forecast"
      ? "bg-purple-500/20 text-purple-400 border border-purple-500/40"
      : "bg-grid-panel border border-grid-border text-grid-muted hover:text-grid-text"
  }`}
>
  <TrendingUp className="w-4 h-4" />
  {isZh ? "智能预测" : "Forecast"}
</button>
```

#### 2.2 模型选择器组件

```tsx
// frontend/src/components/forecasting/ModelSelector.tsx

interface ModelSelectorProps {
  models: ModelInfo[];
  selectedModel: string;
  onModelChange: (modelId: string) => void;
  disabled?: boolean;
}

export function ModelSelector({ models, selectedModel, onModelChange, disabled }: ModelSelectorProps) {
  const { isZh } = useTranslation();

  // 按类别分组
  const groupedModels = useMemo(() => {
    const groups: Record<string, ModelInfo[]> = {
      classical: [],
      deep: [],
      foundation: [],
    };
    models.forEach(m => groups[m.category].push(m));
    return groups;
  }, [models]);

  return (
    <div className="space-y-4">
      {/* Auto Select Option */}
      <button
        onClick={() => onModelChange("auto")}
        className={`w-full p-4 rounded-xl border transition-all ${
          selectedModel === "auto"
            ? "bg-gradient-to-r from-purple-500/20 to-cyan-500/20 border-purple-500/50"
            : "bg-grid-panel border-grid-border hover:border-purple-500/30"
        }`}
      >
        <div className="flex items-center gap-3">
          <Sparkles className="w-5 h-5 text-purple-400" />
          <div className="text-left">
            <div className="font-semibold text-grid-text">
              {isZh ? "智能自动选择" : "Auto Select"}
            </div>
            <div className="text-xs text-grid-muted">
              {isZh ? "根据数据特征自动选择最佳模型" : "Automatically choose the best model"}
            </div>
          </div>
        </div>
      </button>

      {/* Model Categories */}
      {Object.entries(groupedModels).map(([category, categoryModels]) => (
        <div key={category}>
          <div className="text-xs font-mono uppercase text-grid-dim mb-2">
            {category === "classical" && (isZh ? "经典模型" : "Classical")}
            {category === "deep" && (isZh ? "深度学习" : "Deep Learning")}
            {category === "foundation" && (isZh ? "基础大模型" : "Foundation Models")}
          </div>
          <div className="grid grid-cols-2 gap-2">
            {categoryModels.map(model => (
              <ModelCard
                key={model.id}
                model={model}
                selected={selectedModel === model.id}
                onClick={() => onModelChange(model.id)}
              />
            ))}
          </div>
        </div>
      ))}
    </div>
  );
}

function ModelCard({ model, selected, onClick }: { model: ModelInfo; selected: boolean; onClick: () => void }) {
  return (
    <button
      onClick={onClick}
      className={`p-3 rounded-lg border text-left transition-all ${
        selected
          ? "bg-cyan-500/20 border-cyan-500/50"
          : "bg-grid-bg/50 border-grid-border hover:border-cyan-500/30"
      }`}
    >
      <div className="font-medium text-sm text-grid-text">{model.name}</div>
      <div className="text-xs text-grid-muted mt-1">{model.description}</div>
      <div className="flex items-center gap-2 mt-2 text-2xs text-grid-dim">
        <span>~{model.typical_latency_ms}ms</span>
        {model.supports_probabilistic && <span className="badge-info">概率</span>}
      </div>
    </button>
  );
}
```

#### 2.3 预测图表组件

```tsx
// frontend/src/components/forecasting/ForecastChart.tsx

interface ForecastChartProps {
  historicalData: TimeSeriesData;
  forecastData: ForecastResponse;
  showConfidenceInterval?: boolean;
}

export function ForecastChart({ historicalData, forecastData, showConfidenceInterval = true }: ForecastChartProps) {
  const chartOption: EChartsOption = useMemo(() => {
    const historicalTimestamps = historicalData.timestamps.map(t => new Date(t).toLocaleTimeString());
    const forecastTimestamps = forecastData.timestamps.map(t => new Date(t).toLocaleTimeString());

    return {
      backgroundColor: "transparent",
      legend: {
        data: [
          { name: "历史数据", icon: "circle" },
          { name: "预测值", icon: "circle" },
          showConfidenceInterval && { name: "置信区间", icon: "rect" },
        ].filter(Boolean),
        textStyle: { color: "#788ca5" },
        top: 10,
      },
      xAxis: {
        type: "category",
        data: [...historicalTimestamps, ...forecastTimestamps],
        axisLine: { lineStyle: { color: "rgba(48, 68, 100, 0.6)" } },
      },
      yAxis: {
        type: "value",
        name: historicalData.unit,
        axisLine: { lineStyle: { color: "rgba(48, 68, 100, 0.6)" } },
      },
      series: [
        // 历史数据
        {
          name: "历史数据",
          type: "line",
          data: [
            ...historicalData.values,
            ...Array(forecastData.predictions.length).fill(null),
          ],
          lineStyle: { color: "rgba(0, 240, 255, 0.9)", width: 2 },
          symbol: "none",
        },
        // 预测值
        {
          name: "预测值",
          type: "line",
          data: [
            ...Array(historicalData.values.length).fill(null),
            ...forecastData.predictions,
          ],
          lineStyle: {
            color: "rgba(168, 85, 247, 0.9)",
            width: 2,
            type: "dashed",
          },
          symbol: "none",
        },
        // 置信区间
        showConfidenceInterval && forecastData.lower_bound && {
          name: "置信区间",
          type: "line",
          data: [
            ...Array(historicalData.values.length).fill(null),
            ...forecastData.lower_bound,
          ],
          lineStyle: { opacity: 0 },
          stack: "confidence",
          symbol: "none",
        },
        showConfidenceInterval && forecastData.upper_bound && {
          type: "line",
          data: [
            ...Array(historicalData.values.length).fill(null),
            ...forecastData.upper_bound.map((v, i) => v - forecastData.lower_bound![i]),
          ],
          lineStyle: { opacity: 0 },
          areaStyle: { color: "rgba(168, 85, 247, 0.15)" },
          stack: "confidence",
          symbol: "none",
        },
      ].filter(Boolean),
      // 分界线标注
      markLine: {
        data: [
          {
            xAxis: historicalTimestamps.length - 1,
            label: { formatter: "预测起点" },
            lineStyle: { color: "rgba(255, 200, 0, 0.6)", type: "dashed" },
          },
        ],
      },
    };
  }, [historicalData, forecastData, showConfidenceInterval]);

  return (
    <ReactECharts
      option={chartOption}
      style={{ height: "100%", width: "100%" }}
      opts={{ renderer: "canvas" }}
    />
  );
}
```

#### 2.4 预测配置面板

```tsx
// frontend/src/components/forecasting/ForecastConfigPanel.tsx

interface ForecastConfigPanelProps {
  horizon: number;
  onHorizonChange: (h: number) => void;
  frequency: string;
  onFrequencyChange: (f: string) => void;
  confidence: number;
  onConfidenceChange: (c: number) => void;
}

export function ForecastConfigPanel(props: ForecastConfigPanelProps) {
  const { isZh } = useTranslation();

  const horizonPresets = [
    { label: "1小时", value: 4, freq: "15min" },
    { label: "6小时", value: 24, freq: "15min" },
    { label: "24小时", value: 96, freq: "15min" },
    { label: "7天", value: 168, freq: "1h" },
    { label: "30天", value: 720, freq: "1h" },
  ];

  return (
    <div className="panel-neural p-4 space-y-4">
      <h3 className="text-sm font-display font-bold text-grid-text">
        {isZh ? "预测配置" : "Forecast Configuration"}
      </h3>

      {/* 预测时长快捷选择 */}
      <div>
        <label className="text-xs text-grid-muted mb-2 block">
          {isZh ? "预测时长" : "Forecast Horizon"}
        </label>
        <div className="flex flex-wrap gap-2">
          {horizonPresets.map(preset => (
            <button
              key={preset.value}
              onClick={() => {
                props.onHorizonChange(preset.value);
                props.onFrequencyChange(preset.freq);
              }}
              className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-all ${
                props.horizon === preset.value
                  ? "bg-purple-500/20 text-purple-400 border border-purple-500/40"
                  : "bg-grid-bg border border-grid-border text-grid-muted hover:text-grid-text"
              }`}
            >
              {preset.label}
            </button>
          ))}
        </div>
      </div>

      {/* 自定义步数 */}
      <div>
        <label className="text-xs text-grid-muted mb-2 block">
          {isZh ? "预测步数" : "Steps"}: {props.horizon}
        </label>
        <input
          type="range"
          min={1}
          max={720}
          value={props.horizon}
          onChange={e => props.onHorizonChange(parseInt(e.target.value))}
          className="w-full accent-purple-500"
        />
      </div>

      {/* 置信水平 */}
      <div>
        <label className="text-xs text-grid-muted mb-2 block">
          {isZh ? "置信水平" : "Confidence Level"}: {(props.confidence * 100).toFixed(0)}%
        </label>
        <select
          value={props.confidence}
          onChange={e => props.onConfidenceChange(parseFloat(e.target.value))}
          className="w-full bg-grid-bg border border-grid-border rounded-lg px-3 py-2 text-sm text-grid-text"
        >
          <option value={0.90}>90%</option>
          <option value={0.95}>95%</option>
          <option value={0.99}>99%</option>
        </select>
      </div>
    </div>
  );
}
```

### Phase 3: 自动模型选择 (AutoML)

#### 3.1 数据特征分析

```python
# services/gmcp/time-series/forecasting/auto_select.py

from dataclasses import dataclass
from typing import Literal

@dataclass
class TimeSeriesCharacteristics:
    """时序数据特征分析结果"""
    length: int                            # 数据长度
    frequency: str                         # 频率 (15min, 1h, 1d)
    has_trend: bool                        # 是否有趋势
    has_seasonality: bool                  # 是否有季节性
    seasonality_period: int | None         # 季节周期
    has_missing: bool                      # 是否有缺失值
    missing_ratio: float                   # 缺失比例
    has_outliers: bool                     # 是否有异常值
    outlier_ratio: float                   # 异常比例
    stationarity: Literal["stationary", "trend-stationary", "non-stationary"]
    complexity: Literal["simple", "moderate", "complex"]
    multivariate: bool                     # 是否多变量
    num_variables: int                     # 变量数量


class TimeSeriesAnalyzer:
    """时序数据特征分析器"""

    def analyze(self, data: np.ndarray, timestamps: list[str] | None = None) -> TimeSeriesCharacteristics:
        """分析时序数据特征"""
        return TimeSeriesCharacteristics(
            length=len(data),
            frequency=self._detect_frequency(timestamps),
            has_trend=self._check_trend(data),
            has_seasonality=self._check_seasonality(data),
            seasonality_period=self._detect_seasonality_period(data),
            has_missing=self._check_missing(data),
            missing_ratio=self._calc_missing_ratio(data),
            has_outliers=self._check_outliers(data),
            outlier_ratio=self._calc_outlier_ratio(data),
            stationarity=self._check_stationarity(data),
            complexity=self._assess_complexity(data),
            multivariate=data.ndim > 1,
            num_variables=data.shape[1] if data.ndim > 1 else 1,
        )

    def _check_trend(self, data: np.ndarray) -> bool:
        """使用 Mann-Kendall 检验检测趋势"""
        from scipy.stats import kendalltau
        x = np.arange(len(data))
        tau, p_value = kendalltau(x, data)
        return p_value < 0.05

    def _check_seasonality(self, data: np.ndarray) -> bool:
        """使用 ACF 检测季节性"""
        from statsmodels.tsa.stattools import acf
        acf_values = acf(data, nlags=min(len(data) // 2, 200))
        # 检查是否存在显著的周期性峰值
        peaks = self._find_acf_peaks(acf_values)
        return len(peaks) > 0

    def _check_stationarity(self, data: np.ndarray) -> str:
        """ADF 平稳性检验"""
        from statsmodels.tsa.stattools import adfuller
        result = adfuller(data)
        p_value = result[1]

        if p_value < 0.05:
            return "stationary"

        # 检查去趋势后是否平稳
        detrended = data - np.polyval(np.polyfit(np.arange(len(data)), data, 1), np.arange(len(data)))
        result_detrended = adfuller(detrended)
        if result_detrended[1] < 0.05:
            return "trend-stationary"

        return "non-stationary"


class AutoModelSelector:
    """自动模型选择器"""

    def __init__(self, registry: ModelRegistry):
        self.registry = registry
        self.analyzer = TimeSeriesAnalyzer()

    def select(
        self,
        data: np.ndarray,
        timestamps: list[str] | None,
        horizon: int,
        latency_budget_ms: float = 100,
    ) -> tuple[str, str]:
        """
        自动选择最佳模型

        Returns:
            (model_id, reason)
        """
        chars = self.analyzer.analyze(data, timestamps)

        # 决策规则
        if chars.length < 100:
            return ("ets", "数据量较小，使用指数平滑")

        if horizon > 200 and chars.complexity == "complex":
            return ("informer", "长期复杂预测，使用 Informer")

        if chars.has_seasonality and chars.seasonality_period:
            if chars.seasonality_period <= 24:
                return ("timesnet", "短周期季节性，使用 TimesNet")
            else:
                return ("autoformer", "长周期季节性，使用 Autoformer")

        if chars.multivariate and chars.num_variables > 1:
            return ("itransformer", "多变量预测，使用 iTransformer")

        if latency_budget_ms < 20:
            return ("dlinear", "低延迟要求，使用 DLinear")

        if chars.length >= 1000 and chars.complexity != "simple":
            return ("patchtst", "大规模复杂数据，使用 PatchTST")

        # 默认使用 Prophet（稳健性好）
        return ("prophet", "通用场景，使用 Prophet")
```

### Phase 4: 电网场景优化

#### 4.1 电网专用模型配置

```python
# services/gmcp/time-series/forecasting/grid_optimized.py

"""
电网场景优化配置

针对电力系统时序预测的特殊需求进行优化：
- 15分钟采样间隔（96点/天）
- 日周期 + 周周期 + 年周期
- 节假日效应
- 温度相关性
"""

class GridForecastConfig:
    """电网预测配置"""

    # 电网数据典型周期
    DAILY_PERIOD = 96        # 15min * 96 = 24h
    WEEKLY_PERIOD = 672      # 96 * 7
    ANNUAL_PERIOD = 35040    # 96 * 365

    # 预设预测场景
    SCENARIOS = {
        "load_forecast_short": {
            "name": "短期负荷预测",
            "horizon": 96,              # 24小时
            "recommended_models": ["patchtst", "prophet", "timemixer"],
            "features": ["temperature", "humidity", "is_holiday"],
        },
        "load_forecast_medium": {
            "name": "中期负荷预测",
            "horizon": 672,             # 7天
            "recommended_models": ["informer", "autoformer", "chronos"],
            "features": ["temperature", "humidity", "is_holiday", "day_of_week"],
        },
        "voltage_prediction": {
            "name": "电压预测",
            "horizon": 48,              # 12小时
            "recommended_models": ["timesnet", "patchtst", "dlinear"],
            "features": ["load", "reactive_power"],
        },
        "fault_trend": {
            "name": "故障趋势预测",
            "horizon": 96,
            "recommended_models": ["informer", "timemixer"],
            "features": ["historical_faults", "weather", "equipment_age"],
        },
    }


class GridAwareProphet:
    """电网感知的 Prophet 模型"""

    def __init__(self, country: str = "CN"):
        from prophet import Prophet

        self.model = Prophet(
            yearly_seasonality=True,
            weekly_seasonality=True,
            daily_seasonality=True,
            seasonality_mode="multiplicative",  # 电力负荷通常是乘法季节性
        )

        # 添加中国节假日
        if country == "CN":
            self._add_chinese_holidays()

        # 添加温度作为回归变量
        self.model.add_regressor("temperature", mode="multiplicative")

    def _add_chinese_holidays(self):
        """添加中国法定节假日"""
        from chinese_calendar import get_holidays

        holidays = []
        for year in range(2020, 2030):
            for date in get_holidays(year):
                holidays.append({
                    "holiday": "chinese_holiday",
                    "ds": date,
                    "lower_window": -1,
                    "upper_window": 1,
                })

        self.model.holidays = pd.DataFrame(holidays)
```

---

## 📁 文件结构

```
services/gmcp/time-series/
├── main.py                          # 服务入口（现有）
├── config.py                        # 配置管理（现有）
├── routers/
│   ├── __init__.py
│   ├── analysis.py                  # 现有分析路由
│   └── forecast.py                  # 新增预测路由
├── forecasting/                     # 新增预测模块
│   ├── __init__.py
│   ├── registry.py                  # 模型注册表
│   ├── base.py                      # 基类定义
│   ├── auto_select.py               # 自动模型选择
│   ├── grid_optimized.py            # 电网场景优化
│   ├── classical/                   # 经典模型
│   │   ├── arima.py
│   │   ├── prophet.py
│   │   └── ets.py
│   ├── deep/                        # 深度学习模型
│   │   ├── tslib_adapter.py         # Time-Series-Library 适配器
│   │   ├── patchtst.py
│   │   ├── itransformer.py
│   │   ├── timemixer.py
│   │   ├── informer.py
│   │   └── autoformer.py
│   └── foundation/                  # 基础大模型
│       ├── huggingface_adapter.py
│       ├── timesfm.py
│       └── chronos.py
├── schemas/
│   ├── __init__.py
│   ├── analysis.py                  # 现有分析Schema
│   └── forecast.py                  # 新增预测Schema
└── vendor/                          # 第三方库
    └── Time-Series-Library/         # TSLib (git submodule)

frontend/src/
├── pages/gmcp/
│   └── TimeSeriesAnalyzer.tsx       # 扩展现有页面
├── components/forecasting/          # 新增预测组件
│   ├── ModelSelector.tsx
│   ├── ForecastChart.tsx
│   ├── ForecastConfigPanel.tsx
│   ├── ModelComparisonTable.tsx
│   └── ForecastMetrics.tsx
├── api/
│   └── forecast.ts                  # 预测API客户端
└── types/
    └── forecast.ts                  # 预测类型定义
```

---

## 📅 实施计划

### Sprint 1 (Week 1-2): 基础架构

- [ ] 后端预测模块骨架搭建
- [ ] 模型注册表实现
- [ ] 经典模型集成 (ARIMA, Prophet, ETS)
- [ ] 基础预测 API 端点
- [ ] 前端 Forecast Tab 框架

### Sprint 2 (Week 3-4): 深度学习模型

- [ ] Time-Series-Library 集成
- [ ] PatchTST, iTransformer 实现
- [ ] TimeMixer, DLinear 实现
- [ ] 模型选择器 UI
- [ ] 预测图表组件

### Sprint 3 (Week 5-6): 基础模型 & AutoML

- [ ] HuggingFace 模型集成
- [ ] TimesFM, Chronos 适配
- [ ] 自动模型选择引擎
- [ ] 数据特征分析器
- [ ] 预测配置面板

### Sprint 4 (Week 7-8): 优化 & 测试

- [ ] 电网场景优化
- [ ] 性能优化 (GPU加速, 缓存)
- [ ] 单元测试 & 集成测试
- [ ] 端到端测试
- [ ] 文档完善

---

## 🔗 参考资源

- [Time-Series-Library GitHub](https://github.com/thuml/Time-Series-Library)
- [HuggingFace Time Series Transformers](https://huggingface.co/blog/time-series-transformers)
- [PatchTST Paper](https://huggingface.co/blog/patchtst)
- [TimesFM Documentation](https://huggingface.co/blog/Nutanix/introducing-timesfm-for-time-series-forcasting)
- [Chronos Documentation](https://github.com/amazon-science/chronos-forecasting)
- [Timer & Sundial](https://github.com/thuml/Large-Time-Series-Model)

---

## ✅ 成功标准

| 指标 | 目标 |
|------|------|
| 模型数量 | ≥ 15 种可用模型 |
| 预测延迟 (P99) | < 500ms (单变量, 96步) |
| 预测精度 (MAPE) | < 5% (负荷预测) |
| 自动选择准确率 | > 80% (相比人工选择) |
| API 覆盖率 | 100% 单元测试 |
| 前端体验 | 流畅的模型切换，实时预测反馈 |
