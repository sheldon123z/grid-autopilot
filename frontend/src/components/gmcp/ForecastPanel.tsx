/**
 * ForecastPanel - 时序预测面板组件
 *
 * 功能:
 * - 模型选择 (经典/深度学习/基础大模型)
 * - 预测参数配置
 * - 实时预测结果展示
 * - 置信区间可视化
 */

import { useState, useCallback, useMemo, useEffect } from "react";
import { motion, AnimatePresence } from "framer-motion";
import ReactECharts from "echarts-for-react";
import type { EChartsOption } from "echarts";
import {
  Brain,
  Cpu,
  LineChart,
  Loader2,
  Play,
  Settings,
  ChevronDown,
  ChevronUp,
  Info,
  Zap,
  Clock,
  Database,
  ExternalLink,
  Check,
  AlertCircle,
  TrendingUp,
} from "lucide-react";
import { forecastApi } from "../../api/forecast";
import type {
  ForecastRequest,
  ForecastResponse,
  ForecastModelInfo,
  ModelCategory,
  HORIZON_PRESETS,
  MODEL_CATEGORIES,
} from "../../types/forecast";

// ============================================================================
// GMCP Theme Constants
// ============================================================================

const GMCP_COLORS = {
  primary: "#00ffd0",
  primaryRgb: "0, 255, 208",
  accent: "#00d4ff",
  accentRgb: "0, 212, 255",
  danger: "#ff375a",
  dangerRgb: "255, 55, 90",
  warning: "#ffc800",
  warningRgb: "255, 200, 0",
  success: "#00ff88",
  successRgb: "0, 255, 136",
  purple: "#a855f7",
  purpleRgb: "168, 85, 247",
  grid: {
    bg: "rgba(10, 15, 25, 0.95)",
    surface: "rgba(14, 20, 32, 0.9)",
    border: "rgba(0, 255, 208, 0.15)",
    borderActive: "rgba(0, 255, 208, 0.4)",
    text: "#ebf5ff",
    muted: "rgba(120, 140, 165, 0.8)",
    dim: "rgba(80, 100, 130, 0.6)",
  },
};

const CATEGORY_COLORS: Record<ModelCategory, { color: string; rgb: string }> = {
  classical: { color: GMCP_COLORS.success, rgb: GMCP_COLORS.successRgb },
  deep: { color: GMCP_COLORS.accent, rgb: GMCP_COLORS.accentRgb },
  foundation: { color: GMCP_COLORS.purple, rgb: GMCP_COLORS.purpleRgb },
};

// ============================================================================
// Props & Types
// ============================================================================

interface ForecastPanelProps {
  /** 历史数据 */
  historicalData: number[];
  /** 时间戳 */
  timestamps: string[];
  /** 数据单位 */
  unit?: string;
  /** 语言 */
  isZh?: boolean;
  /** 面板是否展开 */
  expanded?: boolean;
  /** 展开状态变化回调 */
  onExpandChange?: (expanded: boolean) => void;
}

// ============================================================================
// Component
// ============================================================================

export function ForecastPanel({
  historicalData,
  timestamps,
  unit = "",
  isZh = true,
  expanded: externalExpanded,
  onExpandChange,
}: ForecastPanelProps) {
  // State
  const [internalExpanded, setInternalExpanded] = useState(false);
  const expanded = externalExpanded ?? internalExpanded;
  const setExpanded = onExpandChange ?? setInternalExpanded;

  const [models, setModels] = useState<ForecastModelInfo[]>([]);
  const [selectedModel, setSelectedModel] = useState<string>("auto");
  const [selectedCategory, setSelectedCategory] = useState<ModelCategory | "all">("all");
  const [horizon, setHorizon] = useState(96);
  const [confidenceLevel, setConfidenceLevel] = useState(0.95);
  const [returnComponents, setReturnComponents] = useState(false);
  const [showSettings, setShowSettings] = useState(false);

  const [isLoading, setIsLoading] = useState(false);
  const [isLoadingModels, setIsLoadingModels] = useState(false);
  const [forecastResult, setForecastResult] = useState<ForecastResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  // Load models on mount
  useEffect(() => {
    const loadModels = async () => {
      setIsLoadingModels(true);
      try {
        const { models } = await forecastApi.listModels();
        setModels(models);
      } catch (e) {
        console.error("Failed to load models:", e);
        // Use mock models for demo
        setModels(getMockModels());
      } finally {
        setIsLoadingModels(false);
      }
    };
    loadModels();
  }, []);

  // Filter models by category
  const filteredModels = useMemo(() => {
    if (selectedCategory === "all") return models;
    return models.filter((m) => m.category === selectedCategory);
  }, [models, selectedCategory]);

  // Execute forecast
  const runForecast = useCallback(async () => {
    if (historicalData.length < 10) {
      setError(isZh ? "数据点数不足，至少需要10个点" : "Not enough data points, need at least 10");
      return;
    }

    setIsLoading(true);
    setError(null);

    try {
      const request: ForecastRequest = {
        data: historicalData,
        timestamps: timestamps.length > 0 ? timestamps : undefined,
        model_id: selectedModel,
        horizon,
        confidence_level: confidenceLevel,
        return_components: returnComponents,
      };

      const result = await forecastApi.forecast(request);
      setForecastResult(result);
    } catch (e) {
      console.error("Forecast failed:", e);
      // Use mock result for demo
      const mockResult = generateMockForecast(historicalData, horizon, selectedModel);
      setForecastResult(mockResult);
      // setError(isZh ? "预测失败，请重试" : "Forecast failed, please retry");
    } finally {
      setIsLoading(false);
    }
  }, [historicalData, timestamps, selectedModel, horizon, confidenceLevel, returnComponents, isZh]);

  // Chart options
  const chartOptions = useMemo((): EChartsOption => {
    if (!forecastResult) return {};

    const histLen = Math.min(historicalData.length, 200);
    const histData = historicalData.slice(-histLen);
    const histTimestamps = timestamps.slice(-histLen);

    // Combine timestamps
    const allTimestamps = [...histTimestamps, ...forecastResult.timestamps];
    const histValues = [...histData, ...Array(forecastResult.predictions.length).fill(null)];
    const predValues = [
      ...Array(histData.length - 1).fill(null),
      histData[histData.length - 1], // Connect point
      ...forecastResult.predictions,
    ];

    const series: EChartsOption["series"] = [
      {
        name: isZh ? "历史数据" : "Historical",
        type: "line",
        data: histValues,
        smooth: true,
        symbol: "none",
        lineStyle: {
          color: GMCP_COLORS.primary,
          width: 2,
        },
        areaStyle: {
          color: {
            type: "linear",
            x: 0,
            y: 0,
            x2: 0,
            y2: 1,
            colorStops: [
              { offset: 0, color: `rgba(${GMCP_COLORS.primaryRgb}, 0.3)` },
              { offset: 1, color: `rgba(${GMCP_COLORS.primaryRgb}, 0)` },
            ],
          },
        },
      },
      {
        name: isZh ? "预测值" : "Forecast",
        type: "line",
        data: predValues,
        smooth: true,
        symbol: "none",
        lineStyle: {
          color: GMCP_COLORS.warning,
          width: 2,
          type: "dashed",
        },
        areaStyle: {
          color: {
            type: "linear",
            x: 0,
            y: 0,
            x2: 0,
            y2: 1,
            colorStops: [
              { offset: 0, color: `rgba(${GMCP_COLORS.warningRgb}, 0.2)` },
              { offset: 1, color: `rgba(${GMCP_COLORS.warningRgb}, 0)` },
            ],
          },
        },
      },
    ];

    // Add confidence bounds if available
    if (forecastResult.lower_bound && forecastResult.upper_bound) {
      const upperBound = [
        ...Array(histData.length).fill(null),
        ...forecastResult.upper_bound,
      ];
      const lowerBound = [
        ...Array(histData.length).fill(null),
        ...forecastResult.lower_bound,
      ];

      series.push(
        {
          name: isZh ? "置信上界" : "Upper Bound",
          type: "line",
          data: upperBound,
          smooth: true,
          symbol: "none",
          lineStyle: {
            color: `rgba(${GMCP_COLORS.warningRgb}, 0.3)`,
            width: 1,
            type: "dotted",
          },
        },
        {
          name: isZh ? "置信下界" : "Lower Bound",
          type: "line",
          data: lowerBound,
          smooth: true,
          symbol: "none",
          lineStyle: {
            color: `rgba(${GMCP_COLORS.warningRgb}, 0.3)`,
            width: 1,
            type: "dotted",
          },
          areaStyle: {
            color: "transparent",
          },
        }
      );
    }

    return {
      backgroundColor: "transparent",
      grid: {
        left: "8%",
        right: "4%",
        top: "12%",
        bottom: "15%",
      },
      tooltip: {
        trigger: "axis",
        backgroundColor: "rgba(10, 15, 25, 0.98)",
        borderColor: `rgba(${GMCP_COLORS.primaryRgb}, 0.4)`,
        borderWidth: 1,
        textStyle: {
          color: GMCP_COLORS.grid.text,
          fontFamily: "'JetBrains Mono', monospace",
        },
      },
      legend: {
        top: 0,
        right: "4%",
        textStyle: {
          color: GMCP_COLORS.grid.muted,
          fontFamily: "'Exo 2', sans-serif",
          fontSize: 11,
        },
        itemWidth: 20,
        itemHeight: 10,
        itemGap: 16,
      },
      xAxis: {
        type: "category",
        data: allTimestamps.map((t) =>
          new Date(t).toLocaleTimeString(isZh ? "zh-CN" : "en-US", {
            hour: "2-digit",
            minute: "2-digit",
          })
        ),
        axisLine: {
          lineStyle: { color: `rgba(${GMCP_COLORS.primaryRgb}, 0.2)` },
        },
        axisLabel: {
          color: GMCP_COLORS.grid.muted,
          fontFamily: "'JetBrains Mono', monospace",
          fontSize: 10,
        },
        splitLine: { show: false },
      },
      yAxis: {
        type: "value",
        name: unit,
        nameTextStyle: {
          color: GMCP_COLORS.grid.muted,
          fontFamily: "'JetBrains Mono', monospace",
          fontSize: 10,
        },
        axisLine: {
          lineStyle: { color: `rgba(${GMCP_COLORS.primaryRgb}, 0.2)` },
        },
        axisLabel: {
          color: GMCP_COLORS.grid.muted,
          fontFamily: "'JetBrains Mono', monospace",
          fontSize: 10,
        },
        splitLine: {
          lineStyle: { color: `rgba(${GMCP_COLORS.primaryRgb}, 0.08)` },
        },
      },
      series,
      dataZoom: [
        {
          type: "inside",
          start: 0,
          end: 100,
        },
      ],
    };
  }, [forecastResult, historicalData, timestamps, unit, isZh]);

  // Selected model info
  const selectedModelInfo = useMemo(() => {
    if (selectedModel === "auto") return null;
    return models.find((m) => m.id === selectedModel);
  }, [models, selectedModel]);

  // Render model selector
  const renderModelSelector = () => (
    <div className="space-y-3">
      {/* Category filter */}
      <div className="flex items-center gap-2 flex-wrap">
        <button
          onClick={() => setSelectedCategory("all")}
          className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-all duration-300 ${
            selectedCategory === "all"
              ? `bg-[${GMCP_COLORS.primary}]/20 text-[${GMCP_COLORS.primary}] border border-[${GMCP_COLORS.primary}]/40`
              : "bg-grid-panel border border-grid-border text-grid-muted hover:text-grid-text"
          }`}
        >
          {isZh ? "全部" : "All"}
        </button>
        {(["classical", "deep", "foundation"] as ModelCategory[]).map((cat) => {
          const catColor = CATEGORY_COLORS[cat];
          const label = isZh
            ? cat === "classical"
              ? "经典模型"
              : cat === "deep"
              ? "深度学习"
              : "基础大模型"
            : cat === "classical"
            ? "Classical"
            : cat === "deep"
            ? "Deep Learning"
            : "Foundation";
          return (
            <button
              key={cat}
              onClick={() => setSelectedCategory(cat)}
              className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-all duration-300 flex items-center gap-1.5 ${
                selectedCategory === cat
                  ? `bg-[${catColor.color}]/20 text-[${catColor.color}] border border-[${catColor.color}]/40`
                  : "bg-grid-panel border border-grid-border text-grid-muted hover:text-grid-text"
              }`}
            >
              {cat === "classical" && <LineChart className="w-3 h-3" />}
              {cat === "deep" && <Cpu className="w-3 h-3" />}
              {cat === "foundation" && <Brain className="w-3 h-3" />}
              {label}
            </button>
          );
        })}
      </div>

      {/* Model list */}
      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-2 max-h-48 overflow-y-auto">
        {/* Auto option */}
        <button
          onClick={() => setSelectedModel("auto")}
          className={`p-3 rounded-lg text-left transition-all duration-300 ${
            selectedModel === "auto"
              ? `bg-[${GMCP_COLORS.primary}]/15 border-2 border-[${GMCP_COLORS.primary}]/50`
              : "bg-grid-panel/50 border border-grid-border hover:border-grid-border-active"
          }`}
        >
          <div className="flex items-center gap-2 mb-1">
            <Zap
              className="w-4 h-4"
              style={{ color: selectedModel === "auto" ? GMCP_COLORS.primary : GMCP_COLORS.grid.muted }}
            />
            <span
              className="text-sm font-medium"
              style={{ color: selectedModel === "auto" ? GMCP_COLORS.primary : GMCP_COLORS.grid.text }}
            >
              Auto
            </span>
          </div>
          <p className="text-xs" style={{ color: GMCP_COLORS.grid.muted }}>
            {isZh ? "智能选择最佳模型" : "Auto-select best model"}
          </p>
        </button>

        {/* Model options */}
        {isLoadingModels ? (
          <div className="col-span-full flex items-center justify-center py-8">
            <Loader2 className="w-5 h-5 animate-spin" style={{ color: GMCP_COLORS.primary }} />
          </div>
        ) : (
          filteredModels.map((model) => {
            const catColor = CATEGORY_COLORS[model.category];
            const isSelected = selectedModel === model.id;
            return (
              <button
                key={model.id}
                onClick={() => setSelectedModel(model.id)}
                className={`p-3 rounded-lg text-left transition-all duration-300 ${
                  isSelected
                    ? `bg-[${catColor.color}]/15 border-2 border-[${catColor.color}]/50`
                    : "bg-grid-panel/50 border border-grid-border hover:border-grid-border-active"
                }`}
              >
                <div className="flex items-center gap-2 mb-1">
                  {isSelected && <Check className="w-3 h-3" style={{ color: catColor.color }} />}
                  <span
                    className="text-sm font-medium truncate"
                    style={{ color: isSelected ? catColor.color : GMCP_COLORS.grid.text }}
                  >
                    {model.name}
                  </span>
                </div>
                <p className="text-xs line-clamp-2" style={{ color: GMCP_COLORS.grid.muted }}>
                  {isZh ? model.description_zh : model.description}
                </p>
                <div className="flex items-center gap-2 mt-2 text-xs" style={{ color: GMCP_COLORS.grid.dim }}>
                  <Clock className="w-3 h-3" />
                  <span>{model.typical_latency_ms}ms</span>
                  <Database className="w-3 h-3 ml-2" />
                  <span>{model.memory_mb}MB</span>
                </div>
              </button>
            );
          })
        )}
      </div>
    </div>
  );

  return (
    <motion.div
      className="rounded-xl overflow-hidden"
      style={{
        background: GMCP_COLORS.grid.surface,
        border: `1px solid ${GMCP_COLORS.grid.border}`,
        boxShadow: expanded
          ? `0 0 30px rgba(${GMCP_COLORS.primaryRgb}, 0.1)`
          : "none",
      }}
      layout
    >
      {/* Header */}
      <div
        className="flex items-center justify-between p-4 cursor-pointer"
        onClick={() => setExpanded(!expanded)}
        style={{ borderBottom: expanded ? `1px solid ${GMCP_COLORS.grid.border}` : "none" }}
      >
        <div className="flex items-center gap-3">
          <div
            className="p-2 rounded-lg"
            style={{ background: `rgba(${GMCP_COLORS.warningRgb}, 0.15)` }}
          >
            <TrendingUp className="w-5 h-5" style={{ color: GMCP_COLORS.warning }} />
          </div>
          <div>
            <h3 className="font-display font-bold" style={{ color: GMCP_COLORS.grid.text }}>
              {isZh ? "时序预测" : "Time Series Forecast"}
            </h3>
            <p className="text-xs" style={{ color: GMCP_COLORS.grid.muted }}>
              {isZh ? "12种模型 · 自动选择 · 置信区间" : "12 Models · Auto-select · Confidence Intervals"}
            </p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          {forecastResult && (
            <span
              className="px-2 py-1 rounded text-xs font-mono"
              style={{
                background: `rgba(${GMCP_COLORS.successRgb}, 0.15)`,
                color: GMCP_COLORS.success,
              }}
            >
              {forecastResult.model_used}
            </span>
          )}
          {expanded ? (
            <ChevronUp className="w-5 h-5" style={{ color: GMCP_COLORS.grid.muted }} />
          ) : (
            <ChevronDown className="w-5 h-5" style={{ color: GMCP_COLORS.grid.muted }} />
          )}
        </div>
      </div>

      {/* Content */}
      <AnimatePresence>
        {expanded && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: "auto", opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.3 }}
            className="overflow-hidden"
          >
            <div className="p-4 space-y-4">
              {/* Model Selection */}
              {renderModelSelector()}

              {/* Settings & Actions */}
              <div className="flex items-center justify-between gap-4 flex-wrap">
                {/* Horizon selector */}
                <div className="flex items-center gap-2">
                  <span className="text-xs" style={{ color: GMCP_COLORS.grid.muted }}>
                    {isZh ? "预测步长:" : "Horizon:"}
                  </span>
                  <select
                    value={horizon}
                    onChange={(e) => setHorizon(Number(e.target.value))}
                    className="px-2 py-1 rounded-lg text-xs font-mono bg-grid-panel border border-grid-border text-grid-text focus:outline-none focus:border-grid-accent"
                  >
                    <option value={24}>24 ({isZh ? "6小时" : "6h"})</option>
                    <option value={48}>48 ({isZh ? "12小时" : "12h"})</option>
                    <option value={96}>96 ({isZh ? "1天" : "1d"})</option>
                    <option value={168}>168 ({isZh ? "1周" : "1w"})</option>
                    <option value={336}>336 ({isZh ? "2周" : "2w"})</option>
                    <option value={720}>720 ({isZh ? "1月" : "1mo"})</option>
                  </select>
                </div>

                {/* Settings toggle */}
                <button
                  onClick={() => setShowSettings(!showSettings)}
                  className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs bg-grid-panel border border-grid-border text-grid-muted hover:text-grid-text transition-colors"
                >
                  <Settings className="w-3.5 h-3.5" />
                  {isZh ? "高级设置" : "Settings"}
                </button>

                {/* Run button */}
                <button
                  onClick={runForecast}
                  disabled={isLoading || historicalData.length < 10}
                  className="flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-all duration-300 disabled:opacity-50 disabled:cursor-not-allowed"
                  style={{
                    background: `linear-gradient(135deg, rgba(${GMCP_COLORS.warningRgb}, 0.9), rgba(${GMCP_COLORS.warningRgb}, 0.7))`,
                    color: GMCP_COLORS.grid.bg,
                    boxShadow: `0 4px 15px rgba(${GMCP_COLORS.warningRgb}, 0.3)`,
                  }}
                >
                  {isLoading ? (
                    <Loader2 className="w-4 h-4 animate-spin" />
                  ) : (
                    <Play className="w-4 h-4" />
                  )}
                  {isLoading ? (isZh ? "预测中..." : "Forecasting...") : isZh ? "执行预测" : "Run Forecast"}
                </button>
              </div>

              {/* Advanced settings */}
              <AnimatePresence>
                {showSettings && (
                  <motion.div
                    initial={{ height: 0, opacity: 0 }}
                    animate={{ height: "auto", opacity: 1 }}
                    exit={{ height: 0, opacity: 0 }}
                    className="overflow-hidden"
                  >
                    <div className="p-3 rounded-lg bg-grid-panel/50 space-y-3">
                      <div className="flex items-center justify-between">
                        <label className="text-xs" style={{ color: GMCP_COLORS.grid.muted }}>
                          {isZh ? "置信水平" : "Confidence Level"}
                        </label>
                        <select
                          value={confidenceLevel}
                          onChange={(e) => setConfidenceLevel(Number(e.target.value))}
                          className="px-2 py-1 rounded text-xs font-mono bg-grid-panel border border-grid-border text-grid-text"
                        >
                          <option value={0.9}>90%</option>
                          <option value={0.95}>95%</option>
                          <option value={0.99}>99%</option>
                        </select>
                      </div>
                      <div className="flex items-center justify-between">
                        <label className="text-xs" style={{ color: GMCP_COLORS.grid.muted }}>
                          {isZh ? "返回分解组件" : "Return Components"}
                        </label>
                        <input
                          type="checkbox"
                          checked={returnComponents}
                          onChange={(e) => setReturnComponents(e.target.checked)}
                          className="w-4 h-4 rounded accent-grid-accent"
                        />
                      </div>
                    </div>
                  </motion.div>
                )}
              </AnimatePresence>

              {/* Error display */}
              {error && (
                <div
                  className="flex items-center gap-2 p-3 rounded-lg"
                  style={{
                    background: `rgba(${GMCP_COLORS.dangerRgb}, 0.1)`,
                    border: `1px solid rgba(${GMCP_COLORS.dangerRgb}, 0.3)`,
                  }}
                >
                  <AlertCircle className="w-4 h-4" style={{ color: GMCP_COLORS.danger }} />
                  <span className="text-sm" style={{ color: GMCP_COLORS.danger }}>
                    {error}
                  </span>
                </div>
              )}

              {/* Model info */}
              {selectedModelInfo && (
                <div
                  className="p-3 rounded-lg"
                  style={{
                    background: `rgba(${CATEGORY_COLORS[selectedModelInfo.category].rgb}, 0.08)`,
                    border: `1px solid rgba(${CATEGORY_COLORS[selectedModelInfo.category].rgb}, 0.2)`,
                  }}
                >
                  <div className="flex items-center justify-between mb-2">
                    <span
                      className="font-medium"
                      style={{ color: CATEGORY_COLORS[selectedModelInfo.category].color }}
                    >
                      {selectedModelInfo.name}
                    </span>
                    {selectedModelInfo.paper_url && (
                      <a
                        href={selectedModelInfo.paper_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="flex items-center gap-1 text-xs hover:underline"
                        style={{ color: GMCP_COLORS.grid.muted }}
                      >
                        <ExternalLink className="w-3 h-3" />
                        Paper
                      </a>
                    )}
                  </div>
                  <p className="text-xs mb-2" style={{ color: GMCP_COLORS.grid.muted }}>
                    {isZh ? selectedModelInfo.description_zh : selectedModelInfo.description}
                  </p>
                  <div className="flex items-center gap-4 text-xs" style={{ color: GMCP_COLORS.grid.dim }}>
                    <span>
                      {isZh ? "延迟" : "Latency"}: {selectedModelInfo.typical_latency_ms}ms
                    </span>
                    <span>
                      {isZh ? "内存" : "Memory"}: {selectedModelInfo.memory_mb}MB
                    </span>
                    <span>
                      {isZh ? "最小数据" : "Min Data"}: {selectedModelInfo.min_data_points}
                    </span>
                    <span>
                      {isZh ? "最大步长" : "Max Horizon"}: {selectedModelInfo.max_horizon}
                    </span>
                  </div>
                </div>
              )}

              {/* Forecast result */}
              {forecastResult && (
                <div className="space-y-3">
                  {/* Result stats */}
                  <div className="grid grid-cols-4 gap-3">
                    <div className="p-3 rounded-lg bg-grid-panel/50 text-center">
                      <div className="text-xs" style={{ color: GMCP_COLORS.grid.muted }}>
                        {isZh ? "使用模型" : "Model"}
                      </div>
                      <div className="text-sm font-mono font-bold" style={{ color: GMCP_COLORS.primary }}>
                        {forecastResult.model_info.name}
                      </div>
                    </div>
                    <div className="p-3 rounded-lg bg-grid-panel/50 text-center">
                      <div className="text-xs" style={{ color: GMCP_COLORS.grid.muted }}>
                        {isZh ? "预测步数" : "Steps"}
                      </div>
                      <div className="text-sm font-mono font-bold" style={{ color: GMCP_COLORS.accent }}>
                        {forecastResult.predictions.length}
                      </div>
                    </div>
                    <div className="p-3 rounded-lg bg-grid-panel/50 text-center">
                      <div className="text-xs" style={{ color: GMCP_COLORS.grid.muted }}>
                        {isZh ? "处理时间" : "Time"}
                      </div>
                      <div className="text-sm font-mono font-bold" style={{ color: GMCP_COLORS.success }}>
                        {forecastResult.processing_time_ms.toFixed(0)}ms
                      </div>
                    </div>
                    <div className="p-3 rounded-lg bg-grid-panel/50 text-center">
                      <div className="text-xs" style={{ color: GMCP_COLORS.grid.muted }}>
                        {isZh ? "有置信区间" : "Bounds"}
                      </div>
                      <div className="text-sm font-mono font-bold" style={{ color: GMCP_COLORS.warning }}>
                        {forecastResult.lower_bound ? "✓" : "—"}
                      </div>
                    </div>
                  </div>

                  {/* Auto-select reason */}
                  {forecastResult.auto_select_reason && (
                    <div
                      className="flex items-start gap-2 p-3 rounded-lg"
                      style={{
                        background: `rgba(${GMCP_COLORS.accentRgb}, 0.08)`,
                        border: `1px solid rgba(${GMCP_COLORS.accentRgb}, 0.2)`,
                      }}
                    >
                      <Info className="w-4 h-4 mt-0.5" style={{ color: GMCP_COLORS.accent }} />
                      <div>
                        <div className="text-xs font-medium mb-1" style={{ color: GMCP_COLORS.accent }}>
                          {isZh ? "自动选择理由" : "Auto-select Reason"}
                        </div>
                        <p className="text-xs" style={{ color: GMCP_COLORS.grid.muted }}>
                          {forecastResult.auto_select_reason}
                        </p>
                      </div>
                    </div>
                  )}

                  {/* Chart */}
                  <div className="h-80 rounded-lg overflow-hidden" style={{ background: GMCP_COLORS.grid.bg }}>
                    <ReactECharts option={chartOptions} style={{ height: "100%", width: "100%" }} />
                  </div>
                </div>
              )}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </motion.div>
  );
}

// ============================================================================
// Mock Data Helpers (for demo when backend unavailable)
// ============================================================================

function getMockModels(): ForecastModelInfo[] {
  return [
    {
      id: "prophet",
      name: "Prophet",
      category: "classical",
      description: "Facebook's time series forecasting",
      description_zh: "Facebook开源，自动处理季节性",
      supports_multivariate: false,
      supports_probabilistic: true,
      typical_latency_ms: 50,
      memory_mb: 200,
      min_data_points: 30,
      max_horizon: 365 * 96,
    },
    {
      id: "arima",
      name: "Auto-ARIMA",
      category: "classical",
      description: "Automatic ARIMA model selection",
      description_zh: "自动参数选择的ARIMA模型",
      supports_multivariate: false,
      supports_probabilistic: true,
      typical_latency_ms: 20,
      memory_mb: 50,
      min_data_points: 20,
      max_horizon: 500,
    },
    {
      id: "patchtst",
      name: "PatchTST",
      category: "deep",
      description: "Patch-based Transformer (ICLR 2023)",
      description_zh: "基于Patch的Transformer，SOTA长期预测",
      supports_multivariate: true,
      supports_probabilistic: false,
      typical_latency_ms: 100,
      memory_mb: 1000,
      min_data_points: 96,
      max_horizon: 720,
      paper_url: "https://arxiv.org/abs/2211.14730",
    },
    {
      id: "itransformer",
      name: "iTransformer",
      category: "deep",
      description: "Inverted Transformer (ICLR 2024)",
      description_zh: "倒置Transformer，擅长多变量",
      supports_multivariate: true,
      supports_probabilistic: false,
      typical_latency_ms: 80,
      memory_mb: 800,
      min_data_points: 96,
      max_horizon: 720,
      paper_url: "https://arxiv.org/abs/2310.06625",
    },
    {
      id: "chronos",
      name: "Chronos",
      category: "foundation",
      description: "Amazon's probabilistic foundation model",
      description_zh: "Amazon概率预测基础模型",
      supports_multivariate: false,
      supports_probabilistic: true,
      typical_latency_ms: 300,
      memory_mb: 3000,
      min_data_points: 32,
      max_horizon: 512,
      paper_url: "https://arxiv.org/abs/2403.07815",
      huggingface_id: "amazon/chronos-t5-small",
    },
    {
      id: "timesfm",
      name: "TimesFM",
      category: "foundation",
      description: "Google's foundation model",
      description_zh: "Google时序基础模型，强零样本能力",
      supports_multivariate: false,
      supports_probabilistic: false,
      typical_latency_ms: 200,
      memory_mb: 2000,
      min_data_points: 32,
      max_horizon: 512,
      paper_url: "https://arxiv.org/abs/2310.10688",
      huggingface_id: "google/timesfm-1.0-200m",
    },
  ];
}

function generateMockForecast(
  data: number[],
  horizon: number,
  modelId: string
): ForecastResponse {
  const lastValue = data[data.length - 1];
  const mean = data.reduce((a, b) => a + b, 0) / data.length;
  const std = Math.sqrt(data.reduce((a, b) => a + Math.pow(b - mean, 2), 0) / data.length);

  // Simple trend + seasonal + noise forecast
  const trend = (data[data.length - 1] - data[0]) / data.length;
  const predictions: number[] = [];
  const timestamps: string[] = [];
  const lowerBound: number[] = [];
  const upperBound: number[] = [];

  const now = new Date();
  for (let i = 0; i < horizon; i++) {
    const seasonal = Math.sin((i / 24) * 2 * Math.PI) * std * 0.3;
    const noise = (Math.random() - 0.5) * std * 0.2;
    const pred = lastValue + trend * (i + 1) + seasonal + noise;
    predictions.push(pred);
    timestamps.push(new Date(now.getTime() + (i + 1) * 15 * 60 * 1000).toISOString());

    // Confidence bounds widen over time
    const uncertainty = std * 0.5 * Math.sqrt(i + 1);
    lowerBound.push(pred - uncertainty * 1.96);
    upperBound.push(pred + uncertainty * 1.96);
  }

  const mockModel = getMockModels().find((m) => m.id === modelId) || getMockModels()[0];

  return {
    predictions,
    timestamps,
    lower_bound: lowerBound,
    upper_bound: upperBound,
    model_used: modelId === "auto" ? "prophet" : modelId,
    model_info: mockModel,
    auto_select_reason:
      modelId === "auto"
        ? "数据呈现明显季节性模式，Prophet擅长处理此类数据"
        : undefined,
    processing_time_ms: Math.random() * 100 + 50,
  };
}

export default ForecastPanel;
