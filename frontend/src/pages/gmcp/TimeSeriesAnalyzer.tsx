// ============================================================================
// TimeSeriesAnalyzer - Electric Control Room v3.0 (GMCP Platform)
// ============================================================================
// Aesthetic: "Waveform Monitoring Station" with Sci-Fi Oscilloscope Design
// - GMCP cyan-green color theme (#00ffd0)
// - Animated grid background with energy particles
// - Glassmorphic panels with neon accents
// - Pulsing anomaly indicators with severity-based animations
// - Real-time data streaming with WebSocket support
// ============================================================================

import { useState, useEffect, useRef, useCallback, useMemo } from "react";
import { motion, AnimatePresence } from "framer-motion";
import ReactECharts from "echarts-for-react";
// Using loose typing for ECharts to support dynamic chart configurations
// eslint-disable-next-line @typescript-eslint/no-explicit-any
type EChartsOption = Record<string, any>;
import {
  Download,
  Activity,
  AlertTriangle,
  BarChart3,
  ChevronDown,
  Zap,
  RefreshCw,
  Play,
  Pause,
  TrendingUp,
  TrendingDown,
  Wifi,
  WifiOff,
  Calendar,
  Clock,
  Target,
  Waves,
  X,
} from "lucide-react";
// Note: Minus icon removed as getTrendIcon function was removed
import type { TimeSeriesData, TimeSeriesAnalysis, AnomalyResult } from "../../types";
import { useTranslation } from "../../hooks/useTranslation";
import { useMobile } from "../../hooks/useMobile";
import { PageHeader } from "../../components/ui/PageHeader";
import { StatCard, StatGrid } from "../../components/ui/StatCard";
import { FilterChip, FilterChipGroup } from "../../components/ui/FilterBar";
import { Spinner } from "../../components/ui/LoadingState";
import { useTimeSeriesStream } from "../../api/websocket";
import { AnimatedGrid, EnergyParticles, ScanLine } from "../../components/effects";
import { ForecastPanel } from "../../components/gmcp";

// ============================================================================
// GMCP Theme Constants
// ============================================================================

const GMCP_COLORS = {
  primary: "#00ffd0", // GMCP cyan-green
  primaryRgb: "0, 255, 208",
  accent: "#00d4ff", // Secondary cyan
  accentRgb: "0, 212, 255",
  danger: "#ff375a",
  dangerRgb: "255, 55, 90",
  warning: "#ffc800",
  warningRgb: "255, 200, 0",
  success: "#00ff88",
  successRgb: "0, 255, 136",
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

// ============================================================================
// Mock Data Generator (for demonstration when backend unavailable)
// ============================================================================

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

// ============================================================================
// Time Range Presets
// ============================================================================

const TIME_RANGES = [
  { id: "15m", label: "15m", duration: 15 * 60 * 1000 },
  { id: "1h", label: "1h", duration: 60 * 60 * 1000 },
  { id: "6h", label: "6h", duration: 6 * 60 * 60 * 1000 },
  { id: "24h", label: "24h", duration: 24 * 60 * 60 * 1000 },
  { id: "7d", label: "7d", duration: 7 * 24 * 60 * 60 * 1000 },
];

// ============================================================================
// Main Component
// ============================================================================

export function TimeSeriesAnalyzer() {
  const { t, isZh } = useTranslation("timeSeries");
  const { isMobile, isTablet } = useMobile();
  const [timeSeriesData, setTimeSeriesData] = useState<TimeSeriesData | null>(null);
  const [analysis, setAnalysis] = useState<TimeSeriesAnalysis | null>(null);
  const [loading, setLoading] = useState(true);
  const [isLive, setIsLive] = useState(false);
  const [useWebSocket, setUseWebSocket] = useState(true);
  const [selectedRange, setSelectedRange] = useState("1h");
  const [showStats, setShowStats] = useState(true);
  const [activeTab, setActiveTab] = useState<"waveform" | "spectrum" | "correlation">("waveform");
  const [selectedDevice, setSelectedDevice] = useState("TRANSFORMER_001");
  const [selectedAnomaly, setSelectedAnomaly] = useState<AnomalyResult | null>(null);
  const [showDatePicker, setShowDatePicker] = useState(false);
  const [customDateRange, setCustomDateRange] = useState<{ start: Date; end: Date } | null>(null);
  const intervalRef = useRef<NodeJS.Timeout | null>(null);
  const chartRef = useRef<ReactECharts | null>(null);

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
      wsConnect()
        .then(() => {
          subscribeDevice(selectedDevice, "voltage_kv");
        })
        .catch(() => {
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

  // Handle device change (reserved for future device selector implementation)
  const _handleDeviceChange = useCallback(
    (newDeviceId: string) => {
      setSelectedDevice(newDeviceId);
      clearWsData();
      if (isLive && wsConnected) {
        subscribeDevice(newDeviceId, "voltage_kv");
      }
    },
    [isLive, wsConnected, subscribeDevice, clearWsData]
  );

  // ============================================================================
  // Chart Configuration - GMCP Oscilloscope Style
  // ============================================================================

  const getChartOption = (): EChartsOption => {
    if (!displayData || !analysis) return {};

    const anomalyPoints = analysis.anomalies.map((a) => ({
      coord: [a.timestamp, a.value],
      severity: a.severity,
      type: a.type,
      timestamp: a.timestamp,
      value: a.value,
    }));

    // Create anomaly zones for highlighting
    const markAreas = analysis.anomalies.map((a) => {
      const idx = displayData.timestamps.indexOf(a.timestamp);
      const startIdx = Math.max(0, idx - 5);
      const endIdx = Math.min(displayData.timestamps.length - 1, idx + 5);
      return [
        {
          xAxis: displayData.timestamps[startIdx],
          itemStyle: {
            color:
              a.severity === "critical"
                ? "rgba(255, 55, 90, 0.08)"
                : a.severity === "major"
                ? "rgba(255, 200, 0, 0.06)"
                : "rgba(0, 255, 208, 0.04)",
          },
        },
        {
          xAxis: displayData.timestamps[endIdx],
        },
      ];
    });

    return {
      backgroundColor: "transparent",
      grid: {
        left: "3%",
        right: "3%",
        bottom: "18%",
        top: "5%",
        containLabel: true,
      },
      tooltip: {
        trigger: "axis",
        backgroundColor: "rgba(10, 15, 25, 0.98)",
        borderColor: `rgba(${GMCP_COLORS.primaryRgb}, 0.4)`,
        borderWidth: 1,
        padding: [12, 16],
        textStyle: {
          color: GMCP_COLORS.grid.text,
          fontFamily: "'JetBrains Mono', monospace",
          fontSize: 12,
        },
        axisPointer: {
          type: "cross",
          lineStyle: {
            color: `rgba(${GMCP_COLORS.primaryRgb}, 0.5)`,
            width: 1,
            type: "dashed",
          },
          crossStyle: {
            color: `rgba(${GMCP_COLORS.primaryRgb}, 0.3)`,
          },
          label: {
            backgroundColor: `rgba(${GMCP_COLORS.primaryRgb}, 0.9)`,
            color: "#0a0f19",
            fontFamily: "'JetBrains Mono', monospace",
            fontSize: 10,
          },
        },
        formatter: (params: unknown) => {
          const p = params as Array<{ axisValue: string; value: number; seriesName: string }>;
          if (!p || !p[0]) return "";
          const time = new Date(p[0].axisValue).toLocaleString();
          const value = p[0].value?.toFixed(2) || "--";
          const anomaly = anomalyPoints.find((a) => a.coord[0] === p[0].axisValue);
          let html = `
            <div style="font-family: 'Exo 2', sans-serif; font-weight: 600; margin-bottom: 8px; color: ${GMCP_COLORS.primary};">
              ${time}
            </div>
            <div style="display: flex; align-items: center; gap: 8px;">
              <span style="display: inline-block; width: 8px; height: 8px; border-radius: 50%; background: ${GMCP_COLORS.primary}; box-shadow: 0 0 8px ${GMCP_COLORS.primary};"></span>
              <span>${displayData?.measurementType}</span>
              <span style="font-weight: 700; color: ${GMCP_COLORS.grid.text}; margin-left: auto;">${value} ${displayData?.unit}</span>
            </div>
          `;
          if (anomaly) {
            const severityColor =
              anomaly.severity === "critical"
                ? GMCP_COLORS.danger
                : anomaly.severity === "major"
                ? GMCP_COLORS.warning
                : GMCP_COLORS.accent;
            html += `
              <div style="margin-top: 10px; padding-top: 10px; border-top: 1px solid rgba(${GMCP_COLORS.primaryRgb}, 0.2);">
                <div style="display: flex; align-items: center; gap: 6px; color: ${severityColor};">
                  <span style="font-size: 14px;">${anomaly.type === "spike" ? "^" : "v"}</span>
                  <span style="text-transform: uppercase; font-weight: 700; font-size: 11px;">${isZh ? "异常" : "ANOMALY"}: ${anomaly.severity}</span>
                </div>
              </div>
            `;
          }
          return html;
        },
      },
      xAxis: {
        type: "category",
        data: displayData.timestamps.map((t) => t),
        axisLine: {
          lineStyle: {
            color: `rgba(${GMCP_COLORS.primaryRgb}, 0.2)`,
          },
        },
        axisLabel: {
          color: GMCP_COLORS.grid.muted,
          fontFamily: "'JetBrains Mono', monospace",
          fontSize: 10,
          formatter: (value: string) => new Date(value).toLocaleTimeString(),
        },
        splitLine: {
          show: true,
          lineStyle: {
            color: `rgba(${GMCP_COLORS.primaryRgb}, 0.06)`,
            type: "dashed",
          },
        },
      },
      yAxis: {
        type: "value",
        name: displayData.unit,
        nameTextStyle: {
          color: GMCP_COLORS.primary,
          fontFamily: "'Exo 2', sans-serif",
          fontSize: 12,
          fontWeight: 600,
          padding: [0, 0, 0, -40],
        },
        axisLine: {
          show: true,
          lineStyle: {
            color: `rgba(${GMCP_COLORS.primaryRgb}, 0.2)`,
          },
        },
        axisLabel: {
          color: GMCP_COLORS.grid.muted,
          fontFamily: "'JetBrains Mono', monospace",
          fontSize: 10,
        },
        splitLine: {
          lineStyle: {
            color: `rgba(${GMCP_COLORS.primaryRgb}, 0.06)`,
            type: "dashed",
          },
        },
      },
      series: [
        {
          name: displayData.measurementType,
          type: "line",
          data: displayData.values,
          smooth: 0.3,
          symbol: "none",
          lineStyle: {
            color: GMCP_COLORS.primary,
            width: 2,
            shadowColor: `rgba(${GMCP_COLORS.primaryRgb}, 0.6)`,
            shadowBlur: 10,
          },
          areaStyle: {
            color: {
              type: "linear",
              x: 0,
              y: 0,
              x2: 0,
              y2: 1,
              colorStops: [
                { offset: 0, color: `rgba(${GMCP_COLORS.primaryRgb}, 0.25)` },
                { offset: 0.5, color: `rgba(${GMCP_COLORS.primaryRgb}, 0.08)` },
                { offset: 1, color: `rgba(${GMCP_COLORS.primaryRgb}, 0.01)` },
              ],
            },
          },
          markArea: {
            silent: true,
            data: markAreas,
          },
        },
        {
          name: isZh ? "异常点" : "Anomalies",
          type: "scatter",
          data: anomalyPoints.map((p) => [p.coord[0], p.coord[1]]),
          symbol: "circle",
          symbolSize: (_value: unknown, params: { dataIndex: number }) => {
            const point = anomalyPoints[params.dataIndex];
            return point?.severity === "critical" ? 16 : point?.severity === "major" ? 12 : 8;
          },
          itemStyle: {
            color: (params: { dataIndex: number }) => {
              const point = anomalyPoints[params.dataIndex];
              return point?.severity === "critical"
                ? GMCP_COLORS.danger
                : point?.severity === "major"
                ? GMCP_COLORS.warning
                : GMCP_COLORS.accent;
            },
            shadowBlur: 20,
            shadowColor: (params: { dataIndex: number }) => {
              const point = anomalyPoints[params.dataIndex];
              return point?.severity === "critical"
                ? `rgba(${GMCP_COLORS.dangerRgb}, 0.8)`
                : point?.severity === "major"
                ? `rgba(${GMCP_COLORS.warningRgb}, 0.8)`
                : `rgba(${GMCP_COLORS.accentRgb}, 0.6)`;
            },
          },
          z: 10,
        },
      ],
      dataZoom: [
        {
          type: "inside",
          start: 0,
          end: 100,
          zoomOnMouseWheel: true,
          moveOnMouseMove: true,
        },
        {
          type: "slider",
          show: true,
          height: 36,
          bottom: 10,
          backgroundColor: "rgba(10, 15, 25, 0.8)",
          borderColor: `rgba(${GMCP_COLORS.primaryRgb}, 0.2)`,
          fillerColor: `rgba(${GMCP_COLORS.primaryRgb}, 0.12)`,
          handleIcon:
            "path://M10.7,11.9H9.3c-4.9,0.3-8.8,4.4-8.8,9.4c0,5,3.9,9.1,8.8,9.4h1.3c4.9-0.3,8.8-4.4,8.8-9.4C19.5,16.3,15.6,12.2,10.7,11.9z M13.3,24.4H6.7V23h6.6V24.4z M13.3,19.6H6.7v-1.4h6.6V19.6z",
          handleSize: "80%",
          handleStyle: {
            color: GMCP_COLORS.primary,
            borderColor: `rgba(${GMCP_COLORS.primaryRgb}, 0.8)`,
            shadowBlur: 4,
            shadowColor: `rgba(${GMCP_COLORS.primaryRgb}, 0.5)`,
          },
          dataBackground: {
            lineStyle: {
              color: `rgba(${GMCP_COLORS.primaryRgb}, 0.3)`,
              width: 1,
            },
            areaStyle: {
              color: `rgba(${GMCP_COLORS.primaryRgb}, 0.08)`,
            },
          },
          selectedDataBackground: {
            lineStyle: {
              color: GMCP_COLORS.primary,
              width: 1,
            },
            areaStyle: {
              color: `rgba(${GMCP_COLORS.primaryRgb}, 0.2)`,
            },
          },
          textStyle: {
            color: GMCP_COLORS.grid.muted,
            fontFamily: "'JetBrains Mono', monospace",
            fontSize: 10,
          },
          brushSelect: true,
          brushStyle: {
            color: `rgba(${GMCP_COLORS.primaryRgb}, 0.15)`,
          },
        },
      ],
    };
  };

  // ============================================================================
  // FFT Spectrum Chart
  // ============================================================================

  const getSpectrumChartOption = (): EChartsOption => {
    // Generate mock FFT data
    const frequencies = Array.from({ length: 50 }, (_, i) => `${i * 2}Hz`);
    const amplitudes = Array.from({ length: 50 }, (_, i) =>
      Math.abs(Math.sin(i * 0.3) * 100 * Math.exp(-i * 0.05))
    );

    return {
      backgroundColor: "transparent",
      grid: {
        left: "4%",
        right: "4%",
        bottom: "8%",
        top: "8%",
        containLabel: true,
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
      xAxis: {
        type: "category",
        data: frequencies,
        axisLine: {
          lineStyle: {
            color: `rgba(${GMCP_COLORS.primaryRgb}, 0.2)`,
          },
        },
        axisLabel: {
          color: GMCP_COLORS.grid.muted,
          fontFamily: "'JetBrains Mono', monospace",
          fontSize: 9,
          interval: 4,
        },
      },
      yAxis: {
        type: "value",
        name: isZh ? "幅度" : "Amplitude",
        nameTextStyle: {
          color: GMCP_COLORS.primary,
          fontFamily: "'Exo 2', sans-serif",
          fontSize: 11,
          fontWeight: 600,
        },
        axisLine: {
          show: true,
          lineStyle: {
            color: `rgba(${GMCP_COLORS.primaryRgb}, 0.2)`,
          },
        },
        axisLabel: {
          color: GMCP_COLORS.grid.muted,
          fontFamily: "'JetBrains Mono', monospace",
          fontSize: 9,
        },
        splitLine: {
          lineStyle: {
            color: `rgba(${GMCP_COLORS.primaryRgb}, 0.06)`,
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
                { offset: 0, color: GMCP_COLORS.primary },
                { offset: 0.5, color: `rgba(${GMCP_COLORS.primaryRgb}, 0.6)` },
                { offset: 1, color: `rgba(${GMCP_COLORS.primaryRgb}, 0.2)` },
              ],
            },
            borderRadius: [4, 4, 0, 0],
            shadowColor: `rgba(${GMCP_COLORS.primaryRgb}, 0.4)`,
            shadowBlur: 8,
          },
          barWidth: "75%",
          emphasis: {
            itemStyle: {
              shadowBlur: 20,
              shadowColor: `rgba(${GMCP_COLORS.primaryRgb}, 0.8)`,
            },
          },
        },
      ],
    };
  };

  // ============================================================================
  // Correlation Matrix Chart
  // ============================================================================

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
        left: "14%",
        right: "14%",
        top: "8%",
        bottom: "14%",
      },
      tooltip: {
        position: "top",
        backgroundColor: "rgba(10, 15, 25, 0.98)",
        borderColor: `rgba(${GMCP_COLORS.primaryRgb}, 0.4)`,
        borderWidth: 1,
        textStyle: {
          color: GMCP_COLORS.grid.text,
          fontFamily: "'JetBrains Mono', monospace",
        },
        formatter: (params: { data: number[] }) => {
          const data = params.data;
          if (!Array.isArray(data)) return "";
          const [x, y, value] = data;
          const corrColor =
            value > 0.5
              ? GMCP_COLORS.success
              : value < -0.5
              ? GMCP_COLORS.danger
              : GMCP_COLORS.grid.text;
          return `
            <div style="font-family: 'Exo 2', sans-serif;">
              <div style="margin-bottom: 6px;">${variables[x]} <span style="color: ${GMCP_COLORS.primary};">↔</span> ${variables[y]}</div>
              <div style="font-weight: 700; color: ${corrColor};">${isZh ? "相关性" : "Correlation"}: ${value.toFixed(2)}</div>
            </div>
          `;
        },
      },
      xAxis: {
        type: "category",
        data: variables,
        axisLine: {
          lineStyle: {
            color: `rgba(${GMCP_COLORS.primaryRgb}, 0.2)`,
          },
        },
        axisLabel: {
          color: GMCP_COLORS.grid.muted,
          fontFamily: "'JetBrains Mono', monospace",
          fontSize: 10,
          rotate: 45,
        },
        splitArea: {
          show: false,
        },
      },
      yAxis: {
        type: "category",
        data: variables,
        axisLine: {
          lineStyle: {
            color: `rgba(${GMCP_COLORS.primaryRgb}, 0.2)`,
          },
        },
        axisLabel: {
          color: GMCP_COLORS.grid.muted,
          fontFamily: "'JetBrains Mono', monospace",
          fontSize: 10,
        },
        splitArea: {
          show: false,
        },
      },
      visualMap: {
        min: -1,
        max: 1,
        calculable: true,
        orient: "vertical",
        right: "2%",
        top: "center",
        itemHeight: 120,
        inRange: {
          color: [GMCP_COLORS.danger, "#2a2a4e", GMCP_COLORS.success],
        },
        textStyle: {
          color: GMCP_COLORS.grid.muted,
          fontFamily: "'JetBrains Mono', monospace",
          fontSize: 10,
        },
        borderColor: `rgba(${GMCP_COLORS.primaryRgb}, 0.2)`,
      },
      series: [
        {
          name: "Correlation",
          type: "heatmap",
          data: correlationData,
          label: {
            show: true,
            color: GMCP_COLORS.grid.text,
            fontFamily: "'JetBrains Mono', monospace",
            fontSize: 10,
            fontWeight: 600,
            formatter: (params: { data: number[] }) => {
              const val = params.data[2];
              return val === 1 ? "1.0" : val.toFixed(2);
            },
          },
          itemStyle: {
            borderColor: "rgba(10, 15, 25, 0.8)",
            borderWidth: 2,
          },
          emphasis: {
            itemStyle: {
              shadowBlur: 15,
              shadowColor: `rgba(${GMCP_COLORS.primaryRgb}, 0.6)`,
            },
          },
        },
      ],
    };
  };

  // ============================================================================
  // Export Features
  // ============================================================================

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

  // Get severity style
  const getSeverityStyle = (severity: string) => {
    switch (severity) {
      case "critical":
        return {
          bg: `rgba(${GMCP_COLORS.dangerRgb}, 0.15)`,
          border: `rgba(${GMCP_COLORS.dangerRgb}, 0.4)`,
          text: GMCP_COLORS.danger,
          glow: `0 0 20px rgba(${GMCP_COLORS.dangerRgb}, 0.4)`,
        };
      case "major":
        return {
          bg: `rgba(${GMCP_COLORS.warningRgb}, 0.12)`,
          border: `rgba(${GMCP_COLORS.warningRgb}, 0.35)`,
          text: GMCP_COLORS.warning,
          glow: `0 0 15px rgba(${GMCP_COLORS.warningRgb}, 0.3)`,
        };
      default:
        return {
          bg: `rgba(${GMCP_COLORS.accentRgb}, 0.1)`,
          border: `rgba(${GMCP_COLORS.accentRgb}, 0.3)`,
          text: GMCP_COLORS.accent,
          glow: `0 0 10px rgba(${GMCP_COLORS.accentRgb}, 0.2)`,
        };
    }
  };

  // ============================================================================
  // Render
  // ============================================================================

  // Responsive chart height
  const chartHeight = isMobile ? 280 : isTablet ? 360 : 450;

  return (
    <div className="relative min-h-screen overflow-hidden">
      {/* Background Effects - Simplified on mobile */}
      {!isMobile && (
        <>
          <AnimatedGrid opacity={0.02} color={`rgba(${GMCP_COLORS.primaryRgb}, VAR)`} animate={!isTablet} />
          {isLive && <EnergyParticles count={isTablet ? 6 : 12} className="opacity-40" />}
          {isLive && <ScanLine speed={6} color={`rgba(${GMCP_COLORS.primaryRgb}, 0.2)`} />}
        </>
      )}

      {/* Main Content */}
      <div className={`relative z-10 animate-fade-in ${isMobile ? 'p-3 space-y-4' : 'p-6 space-y-6'}`}>
        {/* Page Header */}
        <PageHeader
          icon={<Waves className="w-6 h-6" />}
          title={t("title")}
          subtitle={t("subtitle")}
          platform="gmcp"
          badge={
            isLive
              ? {
                  text: wsConnected && useWebSocket ? `${t("live")} (WS)` : t("live"),
                  variant: "success" as const,
                }
              : { text: t("paused"), variant: "info" as const }
          }
          actions={
            <div className="flex items-center gap-3">
              {/* Time range selector with custom date picker */}
              <div className="relative">
                <FilterChipGroup>
                  {TIME_RANGES.map((range) => (
                    <FilterChip
                      key={range.id}
                      label={range.label}
                      active={selectedRange === range.id && !customDateRange}
                      onClick={() => {
                        setSelectedRange(range.id);
                        setCustomDateRange(null);
                      }}
                      variant="accent"
                    />
                  ))}
                  <button
                    onClick={() => setShowDatePicker(!showDatePicker)}
                    className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium transition-all duration-300 ${
                      customDateRange
                        ? `bg-[${GMCP_COLORS.primary}]/20 text-[${GMCP_COLORS.primary}] border border-[${GMCP_COLORS.primary}]/40`
                        : "bg-grid-panel border border-grid-border text-grid-muted hover:text-grid-text hover:border-grid-border-active"
                    }`}
                  >
                    <Calendar className="w-3.5 h-3.5" />
                    <span>{isZh ? "自定义" : "Custom"}</span>
                  </button>
                </FilterChipGroup>

                {/* Custom Date Picker Dropdown */}
                <AnimatePresence>
                  {showDatePicker && (
                    <motion.div
                      initial={{ opacity: 0, y: -10, scale: 0.95 }}
                      animate={{ opacity: 1, y: 0, scale: 1 }}
                      exit={{ opacity: 0, y: -10, scale: 0.95 }}
                      transition={{ duration: 0.2 }}
                      className="absolute top-full right-0 mt-2 p-4 rounded-xl bg-grid-surface/95 backdrop-blur-xl border border-grid-border shadow-2xl z-50"
                      style={{
                        boxShadow: `0 20px 60px rgba(0, 0, 0, 0.5), 0 0 40px rgba(${GMCP_COLORS.primaryRgb}, 0.1)`,
                      }}
                    >
                      <div className="flex items-center justify-between mb-4">
                        <h4 className="text-sm font-display font-bold text-grid-text">
                          {isZh ? "选择时间范围" : "Select Time Range"}
                        </h4>
                        <button
                          onClick={() => setShowDatePicker(false)}
                          className="p-1 rounded hover:bg-grid-panel text-grid-muted hover:text-grid-text transition-colors"
                        >
                          <X className="w-4 h-4" />
                        </button>
                      </div>
                      <div className={`grid ${isMobile ? 'grid-cols-1 gap-3' : 'grid-cols-2 gap-4'} min-w-[280px]`}>
                        <div>
                          <label className="block text-xs text-grid-muted mb-2">
                            {isZh ? "开始时间" : "Start Time"}
                          </label>
                          <input
                            type="datetime-local"
                            className="w-full px-3 py-2 rounded-lg bg-grid-panel border border-grid-border text-grid-text text-sm font-mono focus:outline-none focus:border-grid-accent transition-colors"
                            onChange={(e) =>
                              setCustomDateRange((prev) => ({
                                start: new Date(e.target.value),
                                end: prev?.end || new Date(),
                              }))
                            }
                          />
                        </div>
                        <div>
                          <label className="block text-xs text-grid-muted mb-2">
                            {isZh ? "结束时间" : "End Time"}
                          </label>
                          <input
                            type="datetime-local"
                            className="w-full px-3 py-2 rounded-lg bg-grid-panel border border-grid-border text-grid-text text-sm font-mono focus:outline-none focus:border-grid-accent transition-colors"
                            onChange={(e) =>
                              setCustomDateRange((prev) => ({
                                start: prev?.start || new Date(),
                                end: new Date(e.target.value),
                              }))
                            }
                          />
                        </div>
                      </div>
                      <div className="flex justify-end mt-4 gap-2">
                        <button
                          onClick={() => {
                            setCustomDateRange(null);
                            setShowDatePicker(false);
                          }}
                          className="px-3 py-1.5 rounded-lg text-xs text-grid-muted hover:text-grid-text transition-colors"
                        >
                          {isZh ? "清除" : "Clear"}
                        </button>
                        <button
                          onClick={() => setShowDatePicker(false)}
                          className="px-4 py-1.5 rounded-lg text-xs font-medium bg-grid-accent text-grid-bg hover:bg-grid-accent/90 transition-colors"
                        >
                          {isZh ? "应用" : "Apply"}
                        </button>
                      </div>
                    </motion.div>
                  )}
                </AnimatePresence>
              </div>

              {/* WebSocket indicator */}
              {isLive && useWebSocket && (
                <motion.div
                  initial={{ opacity: 0, scale: 0.8 }}
                  animate={{ opacity: 1, scale: 1 }}
                  className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-mono ${
                    wsConnected
                      ? "bg-emerald-500/15 text-emerald-400 border border-emerald-500/30"
                      : "bg-amber-500/15 text-amber-400 border border-amber-500/30"
                  }`}
                  title={wsConnected ? "WebSocket Connected" : "WebSocket Disconnected (using polling)"}
                >
                  {wsConnected ? <Wifi className="w-3.5 h-3.5" /> : <WifiOff className="w-3.5 h-3.5" />}
                  <span>{wsConnected ? "WS" : "Poll"}</span>
                  {wsConnected && (
                    <motion.span
                      className="w-1.5 h-1.5 rounded-full bg-emerald-400"
                      animate={{ opacity: [1, 0.3, 1] }}
                      transition={{ duration: 1.5, repeat: Infinity }}
                    />
                  )}
                </motion.div>
              )}

              {/* Live toggle */}
              <motion.button
                whileHover={{ scale: 1.02 }}
                whileTap={{ scale: 0.98 }}
                onClick={() => setIsLive(!isLive)}
                className={`flex items-center gap-2 px-4 py-2 rounded-lg font-semibold text-sm transition-all duration-300 ${
                  isLive
                    ? `bg-[rgba(${GMCP_COLORS.successRgb},0.15)] text-[${GMCP_COLORS.success}] border border-[rgba(${GMCP_COLORS.successRgb},0.4)]`
                    : "bg-grid-panel border border-grid-border text-grid-muted hover:text-grid-text hover:border-grid-border-active"
                }`}
                style={
                  isLive
                    ? {
                        backgroundColor: `rgba(${GMCP_COLORS.successRgb}, 0.15)`,
                        color: GMCP_COLORS.success,
                        borderColor: `rgba(${GMCP_COLORS.successRgb}, 0.4)`,
                        boxShadow: `0 0 20px rgba(${GMCP_COLORS.successRgb}, 0.2)`,
                      }
                    : {}
                }
              >
                {isLive ? <Pause className="w-4 h-4" /> : <Play className="w-4 h-4" />}
                <span className="font-mono">{isLive ? t("live") : t("paused")}</span>
              </motion.button>

              {/* WebSocket/Polling toggle */}
              <button
                onClick={() => setUseWebSocket(!useWebSocket)}
                className={`flex items-center gap-2 px-3 py-2 rounded-lg text-xs transition-all ${
                  useWebSocket
                    ? "bg-cyan-500/15 text-cyan-400 border border-cyan-500/35"
                    : "bg-grid-panel border border-grid-border text-grid-muted hover:text-grid-text"
                }`}
                title={useWebSocket ? "Using WebSocket (click for polling)" : "Using Polling (click for WebSocket)"}
              >
                {useWebSocket ? <Wifi className="w-3.5 h-3.5" /> : <WifiOff className="w-3.5 h-3.5" />}
              </button>

              {/* Refresh button */}
              <motion.button
                whileHover={{ scale: 1.05 }}
                whileTap={{ scale: 0.95 }}
                onClick={loadData}
                disabled={loading}
                className="p-2.5 rounded-lg bg-grid-panel border border-grid-border text-grid-muted hover:text-grid-text hover:border-grid-border-active disabled:opacity-50 transition-all"
              >
                <RefreshCw className={`w-4 h-4 ${loading ? "animate-spin" : ""}`} />
              </motion.button>
            </div>
          }
        />

        {/* Main Chart Area */}
        <div className="mt-6">
          {/* Tab Navigation */}
          <div className={`flex ${isMobile ? 'flex-col gap-3' : 'items-center justify-between'} mb-4`}>
            <div className={`flex gap-2 ${isMobile ? 'overflow-x-auto pb-2 -mx-3 px-3 scrollbar-hide' : ''}`}>
              {[
                { id: "waveform", icon: Activity, label: isMobile ? (isZh ? "波形" : "Wave") : t("waveformMonitor") },
                { id: "spectrum", icon: BarChart3, label: isMobile ? "FFT" : t("fftSpectrum") },
                { id: "correlation", icon: Target, label: isMobile ? (isZh ? "相关" : "Corr") : t("correlationMatrix") },
              ].map((tab) => (
                <motion.button
                  key={tab.id}
                  whileTap={{ scale: 0.98 }}
                  onClick={() => setActiveTab(tab.id as typeof activeTab)}
                  className={`flex items-center gap-1.5 ${isMobile ? 'px-3 py-2 text-xs' : 'px-4 py-2.5 text-sm'} rounded-lg font-medium transition-all duration-300 flex-shrink-0 ${
                    activeTab === tab.id
                      ? "text-grid-text"
                      : "bg-grid-panel/50 border border-grid-border text-grid-muted hover:text-grid-text hover:border-grid-border-active"
                  }`}
                  style={
                    activeTab === tab.id
                      ? {
                          backgroundColor: `rgba(${GMCP_COLORS.primaryRgb}, 0.15)`,
                          color: GMCP_COLORS.primary,
                          borderWidth: 1,
                          borderStyle: "solid",
                          borderColor: `rgba(${GMCP_COLORS.primaryRgb}, 0.4)`,
                          boxShadow: `0 0 15px rgba(${GMCP_COLORS.primaryRgb}, 0.15), inset 0 1px 0 rgba(${GMCP_COLORS.primaryRgb}, 0.1)`,
                        }
                      : {}
                  }
                >
                  <tab.icon className={isMobile ? "w-3.5 h-3.5" : "w-4 h-4"} />
                  {tab.label}
                </motion.button>
              ))}
            </div>

            <div className={`flex items-center ${isMobile ? 'gap-2 text-3xs flex-wrap' : 'gap-4 text-xs'} font-mono text-grid-muted`}>
              <span className="flex items-center gap-1.5">
                <span
                  className="w-2 h-2 rounded-full"
                  style={{ backgroundColor: GMCP_COLORS.primary }}
                />
                {displayData?.values.length || 0} {t("points")}
              </span>
              <span style={{ color: `rgba(${GMCP_COLORS.primaryRgb}, 0.3)` }}>|</span>
              <span className="flex items-center gap-1.5">
                <Clock className="w-3.5 h-3.5" />
                {selectedRange} {t("window")}
              </span>
              {displayData && (
                <>
                  <span style={{ color: `rgba(${GMCP_COLORS.primaryRgb}, 0.3)` }}>|</span>
                  <span
                    className="px-2 py-0.5 rounded text-xs"
                    style={{
                      backgroundColor: `rgba(${GMCP_COLORS.primaryRgb}, 0.15)`,
                      color: GMCP_COLORS.primary,
                    }}
                  >
                    {displayData.measurementType}
                  </span>
                </>
              )}
              {latestValue && isLive && (
                <>
                  <span style={{ color: `rgba(${GMCP_COLORS.primaryRgb}, 0.3)` }}>|</span>
                  <motion.span
                    className="font-bold"
                    style={{ color: GMCP_COLORS.primary }}
                    animate={{ opacity: [1, 0.6, 1] }}
                    transition={{ duration: 1, repeat: Infinity }}
                  >
                    {latestValue.value.toFixed(2)} {latestValue.unit}
                  </motion.span>
                </>
              )}
            </div>
          </div>

          {/* Chart Panel */}
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.4 }}
            className="relative rounded-xl overflow-hidden"
            style={{
              height: chartHeight,
              backgroundColor: GMCP_COLORS.grid.surface,
              border: `1px solid rgba(${GMCP_COLORS.primaryRgb}, 0.15)`,
              boxShadow: `0 10px 40px rgba(0, 0, 0, 0.4), inset 0 1px 0 rgba(${GMCP_COLORS.primaryRgb}, 0.05)`,
            }}
          >
            {/* Chart header glow line */}
            <div
              className="absolute top-0 left-0 right-0 h-px"
              style={{
                background: `linear-gradient(90deg, transparent, rgba(${GMCP_COLORS.primaryRgb}, 0.5), transparent)`,
              }}
            />

            <div className="p-6 h-full">
              {loading ? (
                <div className="flex items-center justify-center h-full">
                  <div className="text-center">
                    <Spinner size="lg" />
                    <p className="mt-4 text-sm text-grid-muted font-mono">
                      {isZh ? "加载数据中..." : "Loading data..."}
                    </p>
                  </div>
                </div>
              ) : activeTab === "waveform" ? (
                <ReactECharts
                  ref={chartRef}
                  option={getChartOption()}
                  style={{ height: "100%", width: "100%" }}
                  opts={{ renderer: "canvas" }}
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
          </motion.div>
        </div>

        {/* Time Series Forecast Panel */}
        {displayData && displayData.values.length >= 10 && (
          <div className="mt-6">
            <ForecastPanel
              historicalData={displayData.values}
              timestamps={displayData.timestamps}
              unit={displayData.unit}
              isZh={isZh}
            />
          </div>
        )}

        {/* Collapsible Statistics Drawer */}
        <div className="mt-6">
          <motion.button
            whileHover={{ backgroundColor: `rgba(${GMCP_COLORS.primaryRgb}, 0.08)` }}
            onClick={() => setShowStats(!showStats)}
            className="flex items-center gap-3 px-5 py-3 w-full rounded-t-xl text-sm font-medium transition-all duration-300"
            style={{
              backgroundColor: `rgba(${GMCP_COLORS.primaryRgb}, 0.05)`,
              borderWidth: 1,
              borderStyle: "solid",
              borderColor: `rgba(${GMCP_COLORS.primaryRgb}, 0.15)`,
              borderBottom: showStats ? "none" : undefined,
              color: GMCP_COLORS.grid.text,
            }}
          >
            <motion.div animate={{ rotate: showStats ? 180 : 0 }} transition={{ duration: 0.3 }}>
              <ChevronDown className="w-4 h-4" style={{ color: GMCP_COLORS.primary }} />
            </motion.div>
            <span className="font-display font-semibold">
              {t("statisticalFeatures")} & {t("anomalies")}
            </span>
            {analysis && (
              <motion.span
                initial={{ scale: 0.8 }}
                animate={{ scale: 1 }}
                className="ml-auto px-3 py-1 rounded-full text-xs font-bold"
                style={{
                  backgroundColor:
                    analysis.anomalies.length > 0
                      ? `rgba(${GMCP_COLORS.dangerRgb}, 0.2)`
                      : `rgba(${GMCP_COLORS.successRgb}, 0.2)`,
                  color: analysis.anomalies.length > 0 ? GMCP_COLORS.danger : GMCP_COLORS.success,
                  boxShadow:
                    analysis.anomalies.length > 0
                      ? `0 0 15px rgba(${GMCP_COLORS.dangerRgb}, 0.3)`
                      : `0 0 15px rgba(${GMCP_COLORS.successRgb}, 0.3)`,
                }}
              >
                {analysis.anomalies.length} {t("detected")}
              </motion.span>
            )}
          </motion.button>

          <AnimatePresence>
            {showStats && analysis && (
              <motion.div
                initial={{ height: 0, opacity: 0 }}
                animate={{ height: "auto", opacity: 1 }}
                exit={{ height: 0, opacity: 0 }}
                transition={{ duration: 0.3, ease: "easeInOut" }}
                className="overflow-hidden rounded-b-xl"
                style={{
                  backgroundColor: `rgba(${GMCP_COLORS.primaryRgb}, 0.03)`,
                  borderWidth: 1,
                  borderTopWidth: 0,
                  borderStyle: "solid",
                  borderColor: `rgba(${GMCP_COLORS.primaryRgb}, 0.15)`,
                }}
              >
                <div className={isMobile ? "p-4" : "p-6"}>
                  <div className={`grid ${isMobile ? 'grid-cols-1 gap-4' : 'grid-cols-12 gap-6'}`}>
                    {/* Live Metrics */}
                    <div className={isMobile ? '' : 'col-span-12 lg:col-span-4'}>
                      <div className="flex items-center gap-2 mb-4">
                        <Activity className="w-4 h-4" style={{ color: GMCP_COLORS.primary }} />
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
                        <StatCard label={t("mean")} value={analysis.features.mean.toFixed(2)} unit={displayData?.unit} size="sm" />
                        <StatCard
                          label={t("peak")}
                          value={analysis.features.max.toFixed(2)}
                          unit={displayData?.unit}
                          trend={{ value: 0, direction: "up" }}
                          size="sm"
                        />
                        <StatCard label={t("stdDev")} value={analysis.features.std.toFixed(3)} unit={displayData?.unit} size="sm" />
                      </StatGrid>
                    </div>

                    {/* Statistical Features */}
                    <div className={isMobile ? '' : 'col-span-12 lg:col-span-4'}>
                      <div className="flex items-center justify-between mb-4">
                        <div className="flex items-center gap-2">
                          <BarChart3 className="w-4 h-4" style={{ color: GMCP_COLORS.primary }} />
                          <h3 className="text-sm font-display font-bold text-grid-text">{t("statisticalFeatures")}</h3>
                        </div>
                        <motion.button
                          whileHover={{ scale: 1.02 }}
                          whileTap={{ scale: 0.98 }}
                          onClick={handleExportFeatures}
                          disabled={!analysis}
                          className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs transition-all disabled:opacity-50"
                          style={{
                            backgroundColor: `rgba(${GMCP_COLORS.primaryRgb}, 0.1)`,
                            color: GMCP_COLORS.primary,
                            border: `1px solid rgba(${GMCP_COLORS.primaryRgb}, 0.2)`,
                          }}
                        >
                          <Download className="w-3.5 h-3.5" />
                          <span>{t("export")}</span>
                        </motion.button>
                      </div>
                      <div className={`grid ${isMobile ? 'grid-cols-2' : 'grid-cols-3'} gap-3`}>
                        <FeatureBox label={t("skewness")} value={analysis.features.skewness.toFixed(3)} />
                        <FeatureBox label={t("kurtosis")} value={analysis.features.kurtosis.toFixed(3)} />
                        <FeatureBox label={t("range")} value={(analysis.features.max - analysis.features.min).toFixed(2)} />
                        <FeatureBox label="P25" value={analysis.features.percentiles["25"]?.toFixed(2)} />
                        <FeatureBox label="P50" value={analysis.features.percentiles["50"]?.toFixed(2)} />
                        <FeatureBox label="P95" value={analysis.features.percentiles["95"]?.toFixed(2)} />
                      </div>
                    </div>

                    {/* Anomaly Alerts */}
                    <div className={isMobile ? '' : 'col-span-12 lg:col-span-4'}>
                      <div className="flex items-center justify-between mb-4">
                        <div className="flex items-center gap-2">
                          <AlertTriangle className="w-4 h-4" style={{ color: GMCP_COLORS.danger }} />
                          <h3 className="text-sm font-display font-bold text-grid-text">{t("anomalies")}</h3>
                        </div>
                        <span
                          className="px-2.5 py-1 rounded-full text-xs font-bold"
                          style={{
                            backgroundColor: `rgba(${GMCP_COLORS.dangerRgb}, 0.15)`,
                            color: GMCP_COLORS.danger,
                          }}
                        >
                          {analysis.anomalies.length} {t("detected")}
                        </span>
                      </div>
                      <div className="space-y-2 max-h-[200px] overflow-y-auto scrollbar-thin pr-2">
                        {analysis.anomalies.length === 0 ? (
                          <div
                            className="text-center py-8 text-sm rounded-lg"
                            style={{
                              backgroundColor: `rgba(${GMCP_COLORS.successRgb}, 0.08)`,
                              color: GMCP_COLORS.success,
                            }}
                          >
                            {t("noAnomalies")}
                          </div>
                        ) : (
                          analysis.anomalies.slice(0, 6).map((anomaly, idx) => {
                            const style = getSeverityStyle(anomaly.severity);
                            return (
                              <motion.div
                                key={idx}
                                initial={{ opacity: 0, x: -10 }}
                                animate={{ opacity: 1, x: 0 }}
                                transition={{ delay: idx * 0.05 }}
                                onClick={() => setSelectedAnomaly(anomaly)}
                                className="relative p-3 rounded-lg cursor-pointer transition-all duration-300 hover:scale-[1.02]"
                                style={{
                                  backgroundColor: style.bg,
                                  border: `1px solid ${style.border}`,
                                }}
                                whileHover={{
                                  boxShadow: style.glow,
                                }}
                              >
                                {/* Pulse animation for critical anomalies */}
                                {anomaly.severity === "critical" && (
                                  <motion.div
                                    className="absolute inset-0 rounded-lg"
                                    style={{ border: `1px solid ${GMCP_COLORS.danger}` }}
                                    animate={{ opacity: [0.8, 0.2, 0.8] }}
                                    transition={{ duration: 1.5, repeat: Infinity }}
                                  />
                                )}

                                <div className="flex items-center justify-between mb-1.5">
                                  <span
                                    className="text-xs font-mono font-bold uppercase tracking-wide flex items-center gap-1.5"
                                    style={{ color: style.text }}
                                  >
                                    {anomaly.type === "spike" ? (
                                      <TrendingUp className="w-3.5 h-3.5" />
                                    ) : (
                                      <TrendingDown className="w-3.5 h-3.5" />
                                    )}
                                    {t(anomaly.type as "spike" | "dip")}
                                  </span>
                                  <span
                                    className="px-2 py-0.5 rounded text-xs font-bold uppercase"
                                    style={{
                                      backgroundColor: style.text,
                                      color: GMCP_COLORS.grid.bg,
                                    }}
                                  >
                                    {t(anomaly.severity as "critical" | "major" | "minor")}
                                  </span>
                                </div>
                                <div className="flex items-center justify-between">
                                  <span className="text-xs text-grid-muted font-mono">
                                    {new Date(anomaly.timestamp).toLocaleTimeString()}
                                  </span>
                                  <span className="text-sm font-bold text-grid-text">
                                    {anomaly.value.toFixed(2)} {displayData?.unit}
                                  </span>
                                </div>
                              </motion.div>
                            );
                          })
                        )}
                      </div>
                    </div>
                  </div>
                </div>
              </motion.div>
            )}
          </AnimatePresence>
        </div>

        {/* Anomaly Detail Modal */}
        <AnimatePresence>
          {selectedAnomaly && (
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              className="fixed inset-0 z-50 flex items-center justify-center p-4"
              onClick={() => setSelectedAnomaly(null)}
            >
              {/* Backdrop */}
              <div className="absolute inset-0 bg-black/60 backdrop-blur-sm" />

              {/* Modal */}
              <motion.div
                initial={{ scale: 0.9, y: 20 }}
                animate={{ scale: 1, y: 0 }}
                exit={{ scale: 0.9, y: 20 }}
                onClick={(e) => e.stopPropagation()}
                className="relative w-full max-w-md rounded-2xl overflow-hidden"
                style={{
                  backgroundColor: GMCP_COLORS.grid.surface,
                  border: `1px solid rgba(${GMCP_COLORS.primaryRgb}, 0.3)`,
                  boxShadow: `0 25px 80px rgba(0, 0, 0, 0.6), 0 0 60px rgba(${GMCP_COLORS.primaryRgb}, 0.15)`,
                }}
              >
                {/* Header glow */}
                <div
                  className="absolute top-0 left-0 right-0 h-px"
                  style={{
                    background: `linear-gradient(90deg, transparent, rgba(${GMCP_COLORS.dangerRgb}, 0.6), transparent)`,
                  }}
                />

                {/* Content */}
                <div className="p-6">
                  <div className="flex items-start justify-between mb-6">
                    <div className="flex items-center gap-3">
                      <div
                        className="p-2.5 rounded-xl"
                        style={{
                          backgroundColor: `rgba(${GMCP_COLORS.dangerRgb}, 0.15)`,
                        }}
                      >
                        <AlertTriangle className="w-6 h-6" style={{ color: GMCP_COLORS.danger }} />
                      </div>
                      <div>
                        <h3 className="font-display font-bold text-lg text-grid-text">
                          {isZh ? "异常详情" : "Anomaly Details"}
                        </h3>
                        <p className="text-sm text-grid-muted font-mono">
                          {new Date(selectedAnomaly.timestamp).toLocaleString()}
                        </p>
                      </div>
                    </div>
                    <button
                      onClick={() => setSelectedAnomaly(null)}
                      className="p-2 rounded-lg hover:bg-grid-panel text-grid-muted hover:text-grid-text transition-colors"
                    >
                      <X className="w-5 h-5" />
                    </button>
                  </div>

                  <div className="space-y-4">
                    <div className="grid grid-cols-2 gap-4">
                      <AnomalyDetailItem
                        label={isZh ? "类型" : "Type"}
                        value={selectedAnomaly.type === "spike" ? (isZh ? "尖峰" : "Spike") : isZh ? "凹陷" : "Dip"}
                        icon={selectedAnomaly.type === "spike" ? TrendingUp : TrendingDown}
                      />
                      <AnomalyDetailItem
                        label={isZh ? "严重程度" : "Severity"}
                        value={selectedAnomaly.severity.toUpperCase()}
                        severity={selectedAnomaly.severity}
                      />
                      <AnomalyDetailItem
                        label={isZh ? "测量值" : "Value"}
                        value={`${selectedAnomaly.value.toFixed(2)} ${displayData?.unit || "kV"}`}
                      />
                      <AnomalyDetailItem
                        label={isZh ? "异常分数" : "Score"}
                        value={selectedAnomaly.score.toFixed(2)}
                      />
                    </div>

                    <div
                      className="p-4 rounded-xl"
                      style={{
                        backgroundColor: `rgba(${GMCP_COLORS.primaryRgb}, 0.05)`,
                        border: `1px solid rgba(${GMCP_COLORS.primaryRgb}, 0.1)`,
                      }}
                    >
                      <h4 className="text-xs font-bold text-grid-muted uppercase tracking-wider mb-2">
                        {isZh ? "推荐操作" : "Recommended Actions"}
                      </h4>
                      <ul className="space-y-2 text-sm text-grid-text">
                        <li className="flex items-center gap-2">
                          <span className="w-1.5 h-1.5 rounded-full" style={{ backgroundColor: GMCP_COLORS.primary }} />
                          {isZh ? "检查设备状态和连接" : "Check equipment status and connections"}
                        </li>
                        <li className="flex items-center gap-2">
                          <span className="w-1.5 h-1.5 rounded-full" style={{ backgroundColor: GMCP_COLORS.primary }} />
                          {isZh ? "审查历史数据趋势" : "Review historical data trends"}
                        </li>
                        <li className="flex items-center gap-2">
                          <span className="w-1.5 h-1.5 rounded-full" style={{ backgroundColor: GMCP_COLORS.primary }} />
                          {isZh ? "如持续异常请通知维护团队" : "Notify maintenance team if persistent"}
                        </li>
                      </ul>
                    </div>
                  </div>

                  <div className="flex justify-end gap-3 mt-6">
                    <button
                      onClick={() => setSelectedAnomaly(null)}
                      className="px-4 py-2 rounded-lg text-sm text-grid-muted hover:text-grid-text hover:bg-grid-panel transition-colors"
                    >
                      {isZh ? "关闭" : "Close"}
                    </button>
                    <motion.button
                      whileHover={{ scale: 1.02 }}
                      whileTap={{ scale: 0.98 }}
                      className="px-4 py-2 rounded-lg text-sm font-medium transition-colors"
                      style={{
                        backgroundColor: GMCP_COLORS.primary,
                        color: GMCP_COLORS.grid.bg,
                      }}
                    >
                      {isZh ? "创建工单" : "Create Ticket"}
                    </motion.button>
                  </div>
                </div>
              </motion.div>
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </div>
  );
}

// ============================================================================
// Sub-components
// ============================================================================

function FeatureBox({ label, value }: { label: string; value?: string }) {
  return (
    <motion.div
      whileHover={{ scale: 1.02 }}
      className="p-3 rounded-lg transition-all duration-300"
      style={{
        backgroundColor: `rgba(${GMCP_COLORS.primaryRgb}, 0.05)`,
        border: `1px solid rgba(${GMCP_COLORS.primaryRgb}, 0.1)`,
      }}
    >
      <div className="text-2xs font-mono text-grid-dim uppercase tracking-widest mb-1">{label}</div>
      <div className="text-lg font-display font-bold" style={{ color: GMCP_COLORS.primary }}>
        {value || "--"}
      </div>
    </motion.div>
  );
}

function AnomalyDetailItem({
  label,
  value,
  icon: Icon,
  severity,
}: {
  label: string;
  value: string;
  icon?: React.ComponentType<{ className?: string; style?: React.CSSProperties }>;
  severity?: string;
}) {
  const severityColor = severity
    ? severity === "critical"
      ? GMCP_COLORS.danger
      : severity === "major"
      ? GMCP_COLORS.warning
      : GMCP_COLORS.accent
    : GMCP_COLORS.grid.text;

  return (
    <div
      className="p-3 rounded-lg"
      style={{
        backgroundColor: `rgba(${GMCP_COLORS.primaryRgb}, 0.05)`,
        border: `1px solid rgba(${GMCP_COLORS.primaryRgb}, 0.1)`,
      }}
    >
      <div className="text-xs text-grid-muted mb-1">{label}</div>
      <div className="flex items-center gap-2">
        {Icon && <Icon className="w-4 h-4" style={{ color: severityColor }} />}
        <span className="font-bold font-mono" style={{ color: severity ? severityColor : GMCP_COLORS.grid.text }}>
          {value}
        </span>
      </div>
    </div>
  );
}
