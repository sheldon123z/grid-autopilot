/**
 * 时序预测相关类型定义
 *
 * @module types/forecast
 */

/**
 * 模型类别
 */
export type ModelCategory = "classical" | "deep" | "foundation";

/**
 * 模型信息
 */
export interface ForecastModelInfo {
  /** 模型ID */
  id: string;
  /** 模型名称 */
  name: string;
  /** 模型类别 */
  category: ModelCategory;
  /** 英文描述 */
  description: string;
  /** 中文描述 */
  description_zh: string;
  /** 是否支持多变量 */
  supports_multivariate: boolean;
  /** 是否支持概率预测 */
  supports_probabilistic: boolean;
  /** 典型延迟 (ms) */
  typical_latency_ms: number;
  /** 内存占用 (MB) */
  memory_mb: number;
  /** 最小数据点数 */
  min_data_points: number;
  /** 最大预测步长 */
  max_horizon: number;
  /** 论文链接 */
  paper_url?: string;
  /** HuggingFace 模型ID */
  huggingface_id?: string;
}

/**
 * 预测请求
 */
export interface ForecastRequest {
  /** 历史数据 */
  data: number[];
  /** 时间戳 (ISO 8601) */
  timestamps?: string[];
  /** 模型ID，'auto'表示自动选择 */
  model_id?: string;
  /** 预测步长 */
  horizon?: number;
  /** 数据频率 */
  freq?: string;
  /** 置信水平 */
  confidence_level?: number;
  /** 是否返回分解组件 */
  return_components?: boolean;
}

/**
 * 预测质量指标
 */
export interface ForecastMetrics {
  /** 平均绝对百分比误差 */
  mape?: number;
  /** 均方根误差 */
  rmse?: number;
  /** 平均绝对误差 */
  mae?: number;
  /** 对称MAPE */
  smape?: number;
}

/**
 * 预测响应
 */
export interface ForecastResponse {
  /** 点预测值 */
  predictions: number[];
  /** 预测时间戳 */
  timestamps: string[];
  /** 置信下界 */
  lower_bound?: number[];
  /** 置信上界 */
  upper_bound?: number[];
  /** 分解组件 */
  components?: {
    trend?: number[];
    seasonal?: number[];
    yearly?: number[];
    weekly?: number[];
    daily?: number[];
  };
  /** 实际使用的模型 */
  model_used: string;
  /** 模型信息 */
  model_info: ForecastModelInfo;
  /** 自动选择理由 */
  auto_select_reason?: string;
  /** 处理时间 (ms) */
  processing_time_ms: number;
}

/**
 * 自动选择请求
 */
export interface AutoSelectRequest {
  /** 历史数据 */
  data: number[];
  /** 时间戳 */
  timestamps?: string[];
  /** 预测步长 */
  horizon?: number;
  /** 延迟预算 (ms) */
  latency_budget_ms?: number;
  /** 是否偏好概率预测 */
  prefer_probabilistic?: boolean;
}

/**
 * 数据特征
 */
export interface DataCharacteristics {
  /** 数据长度 */
  length: number;
  /** 频率 */
  frequency: string;
  /** 变量数量 */
  num_variables: number;
  /** 是否有趋势 */
  has_trend: boolean;
  /** 趋势方向 */
  trend_direction: "up" | "down" | "stable";
  /** 是否有季节性 */
  has_seasonality: boolean;
  /** 季节性周期 */
  seasonality_period?: number;
  /** 平稳性 */
  stationarity: "stationary" | "trend-stationary" | "non-stationary";
  /** 复杂度 */
  complexity: "simple" | "moderate" | "complex";
  /** 波动性 */
  volatility: number;
  /** 是否有异常值 */
  has_outliers: boolean;
}

/**
 * 自动选择响应
 */
export interface AutoSelectResponse {
  /** 推荐模型 */
  recommended_model: string;
  /** 推荐分数 */
  score: number;
  /** 推荐理由 (英文) */
  reason: string;
  /** 推荐理由 (中文) */
  reason_zh: string;
  /** 备选模型 */
  alternatives: string[];
  /** 数据特征 */
  data_characteristics: DataCharacteristics;
}

/**
 * 基准测试请求
 */
export interface BenchmarkRequest {
  /** 历史数据 */
  data: number[];
  /** 时间戳 */
  timestamps?: string[];
  /** 测试集比例 */
  test_ratio?: number;
  /** 预测步长 */
  horizon?: number;
}

/**
 * 基准测试响应
 */
export interface BenchmarkResponse {
  /** 模型ID */
  model_id: string;
  /** 评估指标 */
  metrics: ForecastMetrics;
  /** 训练时间 (ms) */
  training_time_ms: number;
  /** 推理时间 (ms) */
  inference_time_ms: number;
  /** 内存使用 (MB) */
  memory_used_mb: number;
}

/**
 * 预测时长预设
 */
export interface HorizonPreset {
  /** 显示标签 */
  label: string;
  /** 中文标签 */
  label_zh: string;
  /** 步数 */
  value: number;
  /** 频率 */
  freq: string;
}

/**
 * 预设预测时长
 */
export const HORIZON_PRESETS: HorizonPreset[] = [
  { label: "1 Hour", label_zh: "1小时", value: 4, freq: "15min" },
  { label: "6 Hours", label_zh: "6小时", value: 24, freq: "15min" },
  { label: "24 Hours", label_zh: "24小时", value: 96, freq: "15min" },
  { label: "7 Days", label_zh: "7天", value: 168, freq: "1h" },
  { label: "30 Days", label_zh: "30天", value: 720, freq: "1h" },
];

/**
 * 模型类别信息
 */
export const MODEL_CATEGORIES: Record<
  ModelCategory,
  { label: string; label_zh: string; color: string }
> = {
  classical: {
    label: "Classical",
    label_zh: "经典模型",
    color: "emerald",
  },
  deep: {
    label: "Deep Learning",
    label_zh: "深度学习",
    color: "blue",
  },
  foundation: {
    label: "Foundation Models",
    label_zh: "基础大模型",
    color: "purple",
  },
};
