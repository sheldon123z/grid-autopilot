// ══════════════════════════════════════════════════════════════════════════════
// TimeSeriesAnalyzer - Electric Signal Intelligence Dashboard (Redesigned)
// ══════════════════════════════════════════════════════════════════════════════
// Aesthetic: "Waveform Monitoring Station"
// - Oscilloscope-inspired visualization with electric signal aesthetics
// - Real-time data streaming with pulse animations
// - Glassmorphic panels with neon scan lines
// - Full-width chart with collapsible statistics drawer
// ══════════════════════════════════════════════════════════════════════════════

import { useState, useEffect, useRef, useCallback, useMemo } from "react";
import ReactECharts from "echarts-for-react";
import type { EChartsOption } from "echarts";
import {
  Download,
  Activity,
  AlertTriangle,
  BarChart3,
  ChevronDown,
  ChevronUp,
  Zap,
  RefreshCw,
  Play,
  Pause,
  TrendingUp,
  TrendingDown,
  Minus,
  Wifi,
  WifiOff,
} from "lucide-react";
import type { TimeSeriesData, TimeSeriesAnalysis, AnomalyResult } from "../../types";
import { useTranslation } from "../../hooks/useTranslation";
import { PageHeader } from "../../components/ui/PageHeader";
import { StatCard, StatGrid } from "../../components/ui/StatCard";
import { FilterChip, FilterChipGroup } from "../../components/ui/FilterBar";
import { Spinner } from "../../components/ui/LoadingState";
import { useTimeSeriesStream } from "../../api/websocket";

// ══════════════════════════════════════════════════════════════════════════════
// Mock Data Generator (for demonstration when backend unavailable)
// ══════════════════════════════════════════════════════════════════════════════

const generateMockData = (points: number = 500): TimeSeriesData => {
  const now = Date.now();
  const timestamps: string[] = [];
  const values: number[] = [];

  for (let i = 0; i < points; i++) {
    const time = new Date(now - (points - i) * 1000);
    timestamps.push(time.toISOString());

    // Generate realistic power grid data with some anomalies
    const baseValue = 220 + Math.sin(i * 0.05) * 10;
    const noise = Math.random() * 2 - 1;
    const anomaly = i % 97 === 0 ? Math.random() * 20 : 0;
    values.push(baseValue + noise + anomaly);
  }

  return {
    deviceId: "TRANSFORMER_001",
    measurementType: "voltage_kv",
    timestamps,
    values,
    unit: "kV",
  };
};

const generateMockAnalysis = (data: TimeSeriesData): TimeSeriesAnalysis => {
  const values = data.values;
  const mean = values.reduce((a, b) => a + b, 0) / values.length;
  const variance = values.reduce((a, b) => a + Math.pow(b - mean, 2), 0) / values.length;
  const std = Math.sqrt(variance);

  // Find anomalies (values beyond 2 standard deviations)
  const anomalies: AnomalyResult[] = [];
  values.forEach((value, idx) => {
    const deviation = Math.abs(value - mean) / std;
    if (deviation > 2) {
      anomalies.push({
        timestamp: data.timestamps[idx],
        value,
        score: deviation,
        type: value > mean ? "spike" : "dip",
        severity: deviation > 3 ? "critical" : deviation > 2.5 ? "major" : "minor",
      });
    }
  });

  return {
    features: {
      mean,
      std,
      min: Math.min(...values),
      max: Math.max(...values),
      skewness: 0.15,
      kurtosis: 2.8,
      percentiles: {
        "25": values[Math.floor(values.length * 0.25)],
        "50": values[Math.floor(values.length * 0.5)],
        "75": values[Math.floor(values.length * 0.75)],
        "95": values[Math.floor(values.length * 0.95)],
      },
    },
    anomalies,
    trend: {
      direction: "stable",
      slope: 0.02,
      confidence: 0.87,
    },
  };
};

// ══════════════════════════════════════════════════════════════════════════════
// Main Component
// ══════════════════════════════════════════════════════════════════════════════

export function TimeSeriesAnalyzer() {
  const { t, isZh } = useTranslation("timeSeries");
  const [timeSeriesData, setTimeSeriesData] = useState<TimeSeriesData | null>(null);
  const [analysis, setAnalysis] = useState<TimeSeriesAnalysis | null>(null);
  const [loading, setLoading] = useState(true);
  const [isLive, setIsLive] = useState(false);
  const [useWebSocket, setUseWebSocket] = useState(true);
  const [selectedRange, setSelectedRange] = useState("1h");
  const [showStats, setShowStats] = useState(true);
  const [activeTab, setActiveTab] = useState<"waveform" | "spectrum" | "correlation">("waveform");
  const [selectedDevice, setSelectedDevice] = useState("TRANSFORMER_001");
  const intervalRef = useRef<NodeJS.Timeout | null>(null);

  // WebSocket integration for real-time data
  const {
    isConnected: wsConnected,
    dataPoints: wsDataPoints,
    latestValue,
    connect: wsConnect,
    disconnect: wsDisconnect,
    subscribeDevice,
    clearData: clearWsData,
  } = useTimeSeriesStream(
    {
      deviceId: selectedDevice,
      measurementType: "voltage_kv",
      maxPoints: 500,
    },
    {
      autoConnect: useWebSocket && isLive,
      onConnect: () => console.log("[TimeSeries] WebSocket connected"),
      onDisconnect: () => console.log("[TimeSeries] WebSocket disconnected"),
    }
  );

  // Convert WebSocket data points to TimeSeriesData format
  const wsTimeSeriesData = useMemo((): TimeSeriesData | null => {
    if (wsDataPoints.length === 0) return null;
    return {
      deviceId: selectedDevice,
      measurementType: "voltage_kv",
      timestamps: wsDataPoints.map((p) => p.timestamp),
      values: wsDataPoints.map((p) => p.value),
      unit: wsDataPoints[0]?.unit || "kV",
    };
  }, [wsDataPoints, selectedDevice]);

  // Use WebSocket data when live and connected, otherwise use loaded data
  const displayData = useMemo(() => {
    if (isLive && useWebSocket && wsConnected && wsTimeSeriesData) {
      return wsTimeSeriesData;
    }
    return timeSeriesData;
  }, [isLive, useWebSocket, wsConnected, wsTimeSeriesData, timeSeriesData]);

  // Update analysis when display data changes
  useEffect(() => {
    if (displayData) {
      const newAnalysis = generateMockAnalysis(displayData);
      setAnalysis(newAnalysis);
    }
  }, [displayData]);

  // Load initial data
  useEffect(() => {
    loadData();
  }, [selectedRange]);

  // Live data streaming (fallback when WebSocket not available)
  useEffect(() => {
    if (isLive && (!useWebSocket || !wsConnected)) {
      intervalRef.current = setInterval(() => {
        loadData();
      }, 2000);
    } else if (intervalRef.current) {
      clearInterval(intervalRef.current);
      intervalRef.current = null;
    }

    return () => {
      if (intervalRef.current) clearInterval(intervalRef.current);
    };
  }, [isLive, useWebSocket, wsConnected]);

  // Handle live mode toggle
  useEffect(() => {
    if (isLive && useWebSocket) {
      wsConnect().then(() => {
        subscribeDevice(selectedDevice, "voltage_kv");
      }).catch(() => {
        console.log("[TimeSeries] WebSocket connection failed, using polling");
      });
    } else if (!isLive) {
      wsDisconnect();
    }
  }, [isLive, useWebSocket, selectedDevice, wsConnect, wsDisconnect, subscribeDevice]);

  const loadData = async () => {
    setLoading(true);
    try {
      // For now, use mock data (backend integration ready)
      const mockData = generateMockData(500);
      const mockAnalysis = generateMockAnalysis(mockData);

      setTimeSeriesData(mockData);
      setAnalysis(mockAnalysis);
    } catch (error) {
      console.error("Error loading time series data:", error);
      // Fallback to mock data
      const mockData = generateMockData(500);
      const mockAnalysis = generateMockAnalysis(mockData);
      setTimeSeriesData(mockData);
      setAnalysis(mockAnalysis);
    } finally {
      setLoading(false);
    }
  };

  // Handle device change
  const handleDeviceChange = useCallback((newDeviceId: string) => {
    setSelectedDevice(newDeviceId);
    clearWsData();
    if (isLive && wsConnected) {
      subscribeDevice(newDeviceId, "voltage_kv");
    }
  }, [isLive, wsConnected, subscribeDevice, clearWsData]);

  // ═══════════════════════════════════════════════════════════════════════════
  // Chart Configuration - Oscilloscope Style
  // ═══════════════════════════════════════════════════════════════════════════

  const getChartOption = (): EChartsOption => {
    if (!displayData || !analysis) return {};

    const anomalyPoints = analysis.anomalies.map((a) => ({
      coord: [a.timestamp, a.value],
      severity: a.severity,
      type: a.type,
    }));

    return {
      backgroundColor: "transparent",
      grid: {
        left: "2%",
        right: "2%",
        bottom: "15%",
        top: "3%",
        containLabel: true,
      },
      tooltip: {
        trigger: "axis",
        backgroundColor: "rgba(14, 20, 32, 0.98)",
        borderColor: "rgba(0, 240, 255, 0.3)",
        borderWidth: 1,
        textStyle: {
          color: "#ebf5ff",
          fontFamily: "Exo 2",
        },
        axisPointer: {
          type: "cross",
          lineStyle: {
            color: "rgba(0, 240, 255, 0.5)",
            width: 1,
            type: "dashed",
          },
          crossStyle: {
            color: "rgba(0, 240, 255, 0.3)",
          },
        },
      },
      xAxis: {
        type: "category",
        data: displayData.timestamps.map((t) => new Date(t).toLocaleTimeString()),
        axisLine: {
          lineStyle: {
            color: "rgba(48, 68, 100, 0.6)",
          },
        },
        axisLabel: {
          color: "rgba(120, 140, 165, 0.8)",
          fontFamily: "JetBrains Mono",
          fontSize: 10,
        },
        splitLine: {
          show: true,
          lineStyle: {
            color: "rgba(32, 45, 68, 0.3)",
            type: "dashed",
          },
        },
      },
      yAxis: {
        type: "value",
        name: displayData.unit,
        nameTextStyle: {
          color: "rgba(0, 240, 255, 0.8)",
          fontFamily: "Exo 2",
          fontSize: 12,
          fontWeight: 600,
        },
        axisLine: {
          lineStyle: {
            color: "rgba(48, 68, 100, 0.6)",
          },
        },
        axisLabel: {
          color: "rgba(120, 140, 165, 0.8)",
          fontFamily: "JetBrains Mono",
          fontSize: 10,
        },
        splitLine: {
          lineStyle: {
            color: "rgba(32, 45, 68, 0.3)",
            type: "dashed",
          },
        },
      },
      series: [
        {
          name: displayData.measurementType,
          type: "line",
          data: displayData.values,
          smooth: true,
          symbol: "none",
          lineStyle: {
            color: "rgba(0, 240, 255, 0.9)",
            width: 2,
            shadowColor: "rgba(0, 240, 255, 0.5)",
            shadowBlur: 8,
          },
          areaStyle: {
            color: {
              type: "linear",
              x: 0,
              y: 0,
              x2: 0,
              y2: 1,
              colorStops: [
                { offset: 0, color: "rgba(0, 240, 255, 0.25)" },
                { offset: 1, color: "rgba(0, 240, 255, 0.02)" },
              ],
            },
          },
        },
        {
          name: "Anomalies",
          type: "scatter",
          data: anomalyPoints.map((p) => [p.coord[0], p.coord[1]]),
          symbol: "circle",
          symbolSize: (_value: unknown, params: { dataIndex: number }) => {
            const point = anomalyPoints[params.dataIndex];
            return point?.severity === "critical" ? 14 : point?.severity === "major" ? 10 : 7;
          },
          itemStyle: {
            color: (params: { dataIndex: number }) => {
              const point = anomalyPoints[params.dataIndex];
              return point?.severity === "critical"
                ? "rgba(255, 55, 90, 0.9)"
                : point?.severity === "major"
                ? "rgba(255, 200, 0, 0.9)"
                : "rgba(255, 200, 0, 0.7)";
            },
            shadowBlur: 15,
            shadowColor: "rgba(255, 200, 0, 0.8)",
          },
          z: 10,
        },
      ],
      dataZoom: [
        {
          type: "inside",
          start: 0,
          end: 100,
        },
        {
          type: "slider",
          show: true,
          height: 30,
          backgroundColor: "rgba(14, 20, 32, 0.6)",
          borderColor: "rgba(32, 45, 68, 0.8)",
          fillerColor: "rgba(0, 240, 255, 0.15)",
          handleStyle: {
            color: "rgba(0, 240, 255, 0.6)",
            borderColor: "rgba(0, 240, 255, 0.8)",
          },
          dataBackground: {
            lineStyle: {
              color: "rgba(0, 240, 255, 0.3)",
            },
            areaStyle: {
              color: "rgba(0, 240, 255, 0.08)",
            },
          },
          selectedDataBackground: {
            lineStyle: {
              color: "rgba(0, 240, 255, 0.5)",
            },
            areaStyle: {
              color: "rgba(0, 240, 255, 0.15)",
            },
          },
          textStyle: {
            color: "rgba(120, 140, 165, 0.8)",
          },
        },
      ],
    };
  };

  // ═══════════════════════════════════════════════════════════════════════════
  // FFT Spectrum Chart
  // ═══════════════════════════════════════════════════════════════════════════

  const getSpectrumChartOption = (): EChartsOption => {
    // Generate mock FFT data
    const frequencies = Array.from({ length: 50 }, (_, i) => `${i * 2}Hz`);
    const amplitudes = Array.from({ length: 50 }, (_, i) =>
      Math.abs(Math.sin(i * 0.3) * 100 * Math.exp(-i * 0.05))
    );

    return {
      backgroundColor: "transparent",
      grid: {
        left: "3%",
        right: "4%",
        bottom: "3%",
        top: "3%",
        containLabel: true,
      },
      tooltip: {
        trigger: "axis",
        backgroundColor: "rgba(14, 20, 32, 0.98)",
        borderColor: "rgba(0, 240, 255, 0.3)",
        borderWidth: 1,
        textStyle: {
          color: "#ebf5ff",
          fontFamily: "Exo 2",
        },
      },
      xAxis: {
        type: "category",
        data: frequencies,
        axisLine: {
          lineStyle: {
            color: "rgba(48, 68, 100, 0.6)",
          },
        },
        axisLabel: {
          color: "rgba(120, 140, 165, 0.8)",
          fontFamily: "JetBrains Mono",
          fontSize: 9,
          interval: 4,
        },
      },
      yAxis: {
        type: "value",
        name: isZh ? "幅度" : "Amplitude",
        nameTextStyle: {
          color: "rgba(0, 240, 255, 0.8)",
          fontFamily: "Exo 2",
          fontSize: 11,
        },
        axisLine: {
          lineStyle: {
            color: "rgba(48, 68, 100, 0.6)",
          },
        },
        axisLabel: {
          color: "rgba(120, 140, 165, 0.8)",
          fontFamily: "JetBrains Mono",
          fontSize: 9,
        },
        splitLine: {
          lineStyle: {
            color: "rgba(32, 45, 68, 0.2)",
            type: "dashed",
          },
        },
      },
      series: [
        {
          type: "bar",
          data: amplitudes,
          itemStyle: {
            color: {
              type: "linear",
              x: 0,
              y: 0,
              x2: 0,
              y2: 1,
              colorStops: [
                { offset: 0, color: "rgba(0, 240, 255, 0.8)" },
                { offset: 1, color: "rgba(0, 160, 180, 0.4)" },
              ],
            },
            borderRadius: [4, 4, 0, 0],
            shadowColor: "rgba(0, 240, 255, 0.3)",
            shadowBlur: 8,
          },
          barWidth: "75%",
        },
      ],
    };
  };

  // ═══════════════════════════════════════════════════════════════════════════
  // Correlation Matrix Chart
  // ═══════════════════════════════════════════════════════════════════════════

  const getCorrelationMatrixOption = (): EChartsOption => {
    const variablesEn = ["Voltage", "Current", "Power", "Frequency", "Temperature", "Humidity"];
    const variablesZh = ["电压", "电流", "功率", "频率", "温度", "湿度"];
    const variables = isZh ? variablesZh : variablesEn;

    // Generate correlation matrix data (symmetric, diagonal = 1)
    const correlationData: number[][] = [];
    for (let i = 0; i < variables.length; i++) {
      for (let j = 0; j < variables.length; j++) {
        if (i === j) {
          correlationData.push([i, j, 1.0]);
        } else if (i < j) {
          // Generate random correlation between -1 and 1
          const corr = Math.round((Math.random() * 2 - 1) * 100) / 100;
          correlationData.push([i, j, corr]);
          correlationData.push([j, i, corr]); // Symmetric
        }
      }
    }

    return {
      grid: {
        left: "12%",
        right: "12%",
        top: "5%",
        bottom: "12%",
      },
      tooltip: {
        position: "top",
        backgroundColor: "rgba(14, 20, 32, 0.98)",
        borderColor: "rgba(0, 240, 255, 0.3)",
        borderWidth: 1,
        textStyle: {
          color: "#ebf5ff",
          fontFamily: "Exo 2",
        },
        formatter: (params) => {
          const data = (params as { data: number[] }).data;
          if (!Array.isArray(data)) return "";
          const [x, y, value] = data;
          return `${variables[x]} ↔ ${variables[y]}<br/>${isZh ? "相关性" : "Correlation"}: <b>${value.toFixed(2)}</b>`;
        },
      },
      xAxis: {
        type: "category",
        data: variables,
        axisLine: {
          lineStyle: {
            color: "rgba(48, 68, 100, 0.6)",
          },
        },
        axisLabel: {
          color: "rgba(120, 140, 165, 0.9)",
          fontFamily: "JetBrains Mono",
          fontSize: 10,
          rotate: 45,
        },
        splitArea: {
          show: true,
        },
      },
      yAxis: {
        type: "category",
        data: variables,
        axisLine: {
          lineStyle: {
            color: "rgba(48, 68, 100, 0.6)",
          },
        },
        axisLabel: {
          color: "rgba(120, 140, 165, 0.9)",
          fontFamily: "JetBrains Mono",
          fontSize: 10,
        },
        splitArea: {
          show: true,
        },
      },
      visualMap: {
        min: -1,
        max: 1,
        calculable: true,
        orient: "vertical",
        right: "2%",
        top: "center",
        inRange: {
          color: ["#4575b4", "#91bfdb", "#e0f3f8", "#fee090", "#fc8d59", "#d73027"],
        },
        textStyle: {
          color: "rgba(120, 140, 165, 0.9)",
          fontFamily: "JetBrains Mono",
          fontSize: 10,
        },
      },
      series: [
        {
          name: "Correlation",
          type: "heatmap",
          data: correlationData,
          label: {
            show: true,
            color: "#fff",
            fontFamily: "JetBrains Mono",
            fontSize: 10,
            formatter: "{@[2]}",
          },
          emphasis: {
            itemStyle: {
              shadowBlur: 10,
              shadowColor: "rgba(0, 240, 255, 0.5)",
            },
          },
        },
      ],
    };
  };

  // ═══════════════════════════════════════════════════════════════════════════
  // Export Features
  // ═══════════════════════════════════════════════════════════════════════════

  const handleExportFeatures = useCallback(() => {
    if (!analysis || !displayData) return;

    const exportData = {
      exportedAt: new Date().toISOString(),
      deviceId: displayData.deviceId,
      measurementType: displayData.measurementType,
      unit: displayData.unit,
      timeRange: selectedRange,
      dataPoints: displayData.values.length,
      connectionType: isLive && useWebSocket && wsConnected ? "websocket" : "polling",
      statistics: {
        mean: analysis.features.mean,
        standardDeviation: analysis.features.std,
        minimum: analysis.features.min,
        maximum: analysis.features.max,
        range: analysis.features.max - analysis.features.min,
        skewness: analysis.features.skewness,
        kurtosis: analysis.features.kurtosis,
        percentiles: analysis.features.percentiles,
      },
      trend: analysis.trend,
      anomalies: analysis.anomalies.map((a) => ({
        timestamp: a.timestamp,
        value: a.value,
        type: a.type,
        severity: a.severity,
        score: a.score,
      })),
      rawData: {
        timestamps: displayData.timestamps,
        values: displayData.values,
      },
    };

    const blob = new Blob([JSON.stringify(exportData, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `timeseries-features-${displayData.deviceId}-${new Date().toISOString().split("T")[0]}.json`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  }, [analysis, displayData, selectedRange, isLive, useWebSocket, wsConnected]);

  // Get trend icon
  const getTrendIcon = (direction: string) => {
    switch (direction) {
      case "up":
        return <TrendingUp className="w-4 h-4" />;
      case "down":
        return <TrendingDown className="w-4 h-4" />;
      default:
        return <Minus className="w-4 h-4" />;
    }
  };

  // ═══════════════════════════════════════════════════════════════════════════
  // Render
  // ═══════════════════════════════════════════════════════════════════════════

  return (
    <div className="min-h-screen p-6 space-y-6 animate-fade-in">
      {/* Animated scan line effect */}
      {isLive && <div className="scan-beam" />}

      {/* Page Header */}
      <PageHeader
        icon={<Zap className="w-6 h-6" />}
        title={t("title")}
        subtitle={t("subtitle")}
        platform="gmcp"
        badge={
          isLive
            ? {
                text: wsConnected && useWebSocket ? `${t("live")} (WS)` : t("live"),
                variant: "success" as const
              }
            : { text: t("paused"), variant: "info" as const }
        }
        actions={
          <div className="flex items-center gap-3">
            {/* Time range selector */}
            <FilterChipGroup>
              {["15m", "1h", "6h", "24h"].map((range) => (
                <FilterChip
                  key={range}
                  label={range}
                  active={selectedRange === range}
                  onClick={() => setSelectedRange(range)}
                  variant="accent"
                />
              ))}
            </FilterChipGroup>

            {/* WebSocket indicator */}
            {isLive && useWebSocket && (
              <div
                className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-mono ${
                  wsConnected
                    ? "bg-emerald-500/20 text-emerald-400 border border-emerald-500/30"
                    : "bg-amber-500/20 text-amber-400 border border-amber-500/30"
                }`}
                title={wsConnected ? "WebSocket Connected" : "WebSocket Disconnected (using polling)"}
              >
                {wsConnected ? <Wifi className="w-3.5 h-3.5" /> : <WifiOff className="w-3.5 h-3.5" />}
                <span>{wsConnected ? "WS" : "Poll"}</span>
              </div>
            )}

            {/* Live toggle */}
            <button
              onClick={() => setIsLive(!isLive)}
              className={`flex items-center gap-2 px-4 py-2 rounded-lg font-semibold text-sm transition-all duration-300 ${
                isLive
                  ? "bg-green-500/20 text-green-400 border border-green-500/40"
                  : "bg-grid-panel border border-grid-border text-grid-muted hover:text-grid-text"
              }`}
            >
              {isLive ? <Pause className="w-4 h-4" /> : <Play className="w-4 h-4" />}
              <span className="font-mono">{isLive ? t("live") : t("paused")}</span>
            </button>

            {/* WebSocket/Polling toggle */}
            <button
              onClick={() => setUseWebSocket(!useWebSocket)}
              className={`flex items-center gap-2 px-3 py-2 rounded-lg text-xs transition-all ${
                useWebSocket
                  ? "bg-cyan-500/20 text-cyan-400 border border-cyan-500/40"
                  : "bg-grid-panel border border-grid-border text-grid-muted hover:text-grid-text"
              }`}
              title={useWebSocket ? "Using WebSocket (click for polling)" : "Using Polling (click for WebSocket)"}
            >
              {useWebSocket ? <Wifi className="w-3.5 h-3.5" /> : <WifiOff className="w-3.5 h-3.5" />}
            </button>

            {/* Refresh button */}
            <button
              onClick={loadData}
              disabled={loading}
              className="p-2 rounded-lg bg-grid-panel border border-grid-border text-grid-muted hover:text-grid-text disabled:opacity-50 transition-colors"
            >
              <RefreshCw className={`w-4 h-4 ${loading ? "animate-spin" : ""}`} />
            </button>
          </div>
        }
      />

      {/* Main Chart Area - Full Width */}
      <div className="mt-6">
        {/* Tab Navigation */}
        <div className="flex items-center justify-between mb-4">
          <div className="flex gap-2">
            <button
              onClick={() => setActiveTab("waveform")}
              className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-all ${
                activeTab === "waveform"
                  ? "bg-cyan-500/20 text-cyan-400 border border-cyan-500/40"
                  : "bg-grid-panel border border-grid-border text-grid-muted hover:text-grid-text"
              }`}
            >
              <Activity className="w-4 h-4" />
              {t("waveformMonitor")}
            </button>
            <button
              onClick={() => setActiveTab("spectrum")}
              className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-all ${
                activeTab === "spectrum"
                  ? "bg-cyan-500/20 text-cyan-400 border border-cyan-500/40"
                  : "bg-grid-panel border border-grid-border text-grid-muted hover:text-grid-text"
              }`}
            >
              <BarChart3 className="w-4 h-4" />
              {t("fftSpectrum")}
            </button>
            <button
              onClick={() => setActiveTab("correlation")}
              className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-all ${
                activeTab === "correlation"
                  ? "bg-cyan-500/20 text-cyan-400 border border-cyan-500/40"
                  : "bg-grid-panel border border-grid-border text-grid-muted hover:text-grid-text"
              }`}
            >
              <Activity className="w-4 h-4 rotate-45" />
              {t("correlationMatrix")}
            </button>
          </div>

          <div className="flex items-center gap-4 text-xs font-mono text-grid-muted">
            <span>
              {displayData?.values.length || 0} {t("points")}
            </span>
            <span className="text-grid-border">•</span>
            <span>
              {selectedRange} {t("window")}
            </span>
            {displayData && (
              <>
                <span className="text-grid-border">•</span>
                <span className="badge-accent">{displayData.measurementType}</span>
              </>
            )}
            {latestValue && isLive && (
              <>
                <span className="text-grid-border">•</span>
                <span className="text-cyan-400">{latestValue.value.toFixed(2)} {latestValue.unit}</span>
              </>
            )}
          </div>
        </div>

        {/* Chart Panel */}
        <div className="panel-neural p-6 h-[420px]">
          {loading ? (
            <div className="flex items-center justify-center h-full">
              <Spinner size="lg" />
            </div>
          ) : activeTab === "waveform" ? (
            <ReactECharts
              option={getChartOption()}
              style={{ height: "100%", width: "100%" }}
              opts={{ renderer: "canvas" }}
              theme="dark"
            />
          ) : activeTab === "spectrum" ? (
            <ReactECharts
              option={getSpectrumChartOption()}
              style={{ height: "100%", width: "100%" }}
              opts={{ renderer: "canvas" }}
            />
          ) : (
            <ReactECharts
              option={getCorrelationMatrixOption()}
              style={{ height: "100%", width: "100%" }}
              opts={{ renderer: "canvas" }}
            />
          )}
        </div>
      </div>

      {/* Collapsible Statistics Drawer */}
      <div className="mt-6">
        <button
          onClick={() => setShowStats(!showStats)}
          className="flex items-center gap-2 px-4 py-2 w-full bg-grid-panel/50 border border-grid-border rounded-t-xl text-sm font-medium text-grid-text hover:bg-grid-panel transition-colors"
        >
          {showStats ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
          {t("statisticalFeatures")} & {t("anomalies")}
          {analysis && (
            <span className="ml-auto badge-danger">
              {analysis.anomalies.length} {t("detected")}
            </span>
          )}
        </button>

        {showStats && analysis && (
          <div className="border border-t-0 border-grid-border rounded-b-xl bg-grid-panel/30 p-6">
            <div className="grid grid-cols-12 gap-6">
              {/* Live Metrics */}
              <div className="col-span-12 lg:col-span-4">
                <div className="flex items-center gap-2 mb-4">
                  <Activity className="w-4 h-4 text-cyan-400" />
                  <h3 className="text-sm font-display font-bold text-grid-text">{t("liveMetrics")}</h3>
                </div>
                <StatGrid columns={2}>
                  <StatCard
                    icon={<Zap className="w-4 h-4" />}
                    label={t("current")}
                    value={displayData?.values[displayData.values.length - 1].toFixed(2) || "--"}
                    unit={displayData?.unit}
                    trend={{
                      value: 0,
                      direction: analysis.trend.direction as "up" | "down" | "neutral",
                    }}
                    variant="accent"
                    size="sm"
                  />
                  <StatCard
                    label={t("mean")}
                    value={analysis.features.mean.toFixed(2)}
                    unit={displayData?.unit}
                    size="sm"
                  />
                  <StatCard
                    label={t("peak")}
                    value={analysis.features.max.toFixed(2)}
                    unit={displayData?.unit}
                    trend={{ value: 0, direction: "up" }}
                    size="sm"
                  />
                  <StatCard
                    label={t("stdDev")}
                    value={analysis.features.std.toFixed(3)}
                    unit={displayData?.unit}
                    size="sm"
                  />
                </StatGrid>
              </div>

              {/* Statistical Features */}
              <div className="col-span-12 lg:col-span-4">
                <div className="flex items-center justify-between mb-4">
                  <div className="flex items-center gap-2">
                    <BarChart3 className="w-4 h-4 text-cyan-400" />
                    <h3 className="text-sm font-display font-bold text-grid-text">
                      {t("statisticalFeatures")}
                    </h3>
                  </div>
                  <button
                    onClick={handleExportFeatures}
                    disabled={!analysis}
                    className="flex items-center gap-1 px-3 py-1.5 rounded-lg bg-grid-surface border border-grid-border text-xs text-grid-muted hover:text-grid-text disabled:opacity-50 transition-colors"
                  >
                    <Download className="w-3 h-3" />
                    <span>{t("export")}</span>
                  </button>
                </div>
                <div className="grid grid-cols-3 gap-3">
                  <FeatureBox label={t("skewness")} value={analysis.features.skewness.toFixed(3)} />
                  <FeatureBox label={t("kurtosis")} value={analysis.features.kurtosis.toFixed(3)} />
                  <FeatureBox
                    label={t("range")}
                    value={(analysis.features.max - analysis.features.min).toFixed(2)}
                  />
                  <FeatureBox label="P25" value={analysis.features.percentiles["25"]?.toFixed(2)} />
                  <FeatureBox label="P50" value={analysis.features.percentiles["50"]?.toFixed(2)} />
                  <FeatureBox label="P95" value={analysis.features.percentiles["95"]?.toFixed(2)} />
                </div>
              </div>

              {/* Anomaly Alerts */}
              <div className="col-span-12 lg:col-span-4">
                <div className="flex items-center justify-between mb-4">
                  <div className="flex items-center gap-2">
                    <AlertTriangle className="w-4 h-4 text-red-400" />
                    <h3 className="text-sm font-display font-bold text-grid-text">{t("anomalies")}</h3>
                  </div>
                  <span className="badge-danger">
                    {analysis.anomalies.length} {t("detected")}
                  </span>
                </div>
                <div className="space-y-2 max-h-[180px] overflow-y-auto scrollbar-thin">
                  {analysis.anomalies.length === 0 ? (
                    <div className="text-center py-8 text-grid-muted text-sm">{t("noAnomalies")}</div>
                  ) : (
                    analysis.anomalies.slice(0, 5).map((anomaly, idx) => (
                      <div
                        key={idx}
                        className={`p-3 rounded-lg border ${
                          anomaly.severity === "critical"
                            ? "bg-red-500/10 border-red-500/30"
                            : anomaly.severity === "major"
                            ? "bg-yellow-500/10 border-yellow-500/30"
                            : "bg-blue-500/10 border-blue-500/30"
                        }`}
                      >
                        <div className="flex items-center justify-between mb-1">
                          <span className="text-xs font-mono font-bold uppercase tracking-wide text-grid-text flex items-center gap-1">
                            {getTrendIcon(anomaly.type === "spike" ? "up" : "down")}
                            {t(anomaly.type as "spike" | "dip")}
                          </span>
                          <span
                            className={`badge text-xs ${
                              anomaly.severity === "critical"
                                ? "badge-danger"
                                : anomaly.severity === "major"
                                ? "badge-warning"
                                : "badge-info"
                            }`}
                          >
                            {t(anomaly.severity as "critical" | "major" | "minor")}
                          </span>
                        </div>
                        <div className="text-xs text-grid-muted font-mono">
                          {new Date(anomaly.timestamp).toLocaleTimeString()}
                        </div>
                        <div className="text-sm font-bold text-grid-text mt-1">
                          {anomaly.value.toFixed(2)} {displayData?.unit}
                        </div>
                      </div>
                    ))
                  )}
                </div>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

// ══════════════════════════════════════════════════════════════════════════════
// Sub-components
// ══════════════════════════════════════════════════════════════════════════════

function FeatureBox({ label, value }: { label: string; value?: string }) {
  return (
    <div className="p-3 rounded-lg bg-grid-bg/40 border border-grid-border/30">
      <div className="text-2xs font-mono text-grid-dim uppercase tracking-widest mb-1">{label}</div>
      <div className="text-lg font-display font-bold text-cyan-400">{value || "--"}</div>
    </div>
  );
}
