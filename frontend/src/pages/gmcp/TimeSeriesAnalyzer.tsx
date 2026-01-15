// ══════════════════════════════════════════════════════════════════════════════
// TimeSeriesAnalyzer - Electric Signal Intelligence Dashboard
// ══════════════════════════════════════════════════════════════════════════════
// Aesthetic: "Waveform Monitoring Station"
// - Oscilloscope-inspired visualization with electric signal aesthetics
// - Real-time data streaming with pulse animations
// - Glassmorphic panels with neon scan lines
// - Technical HUD overlays with holographic effects
// ══════════════════════════════════════════════════════════════════════════════

import { useState, useEffect, useRef, useCallback } from "react";
import ReactECharts from "echarts-for-react";
import type { EChartsOption } from "echarts";
import { Download } from "lucide-react";
import type { TimeSeriesData, TimeSeriesAnalysis, AnomalyResult } from "../../types";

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
  const [timeSeriesData, setTimeSeriesData] = useState<TimeSeriesData | null>(null);
  const [analysis, setAnalysis] = useState<TimeSeriesAnalysis | null>(null);
  const [loading, setLoading] = useState(true);
  const [isLive, setIsLive] = useState(false);
  const [selectedRange, setSelectedRange] = useState("1h");
  const intervalRef = useRef<NodeJS.Timeout | null>(null);

  // Load initial data
  useEffect(() => {
    loadData();
  }, [selectedRange]);

  // Live data streaming
  useEffect(() => {
    if (isLive) {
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
  }, [isLive]);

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

  // ═══════════════════════════════════════════════════════════════════════════
  // Chart Configuration - Oscilloscope Style
  // ═══════════════════════════════════════════════════════════════════════════

  const getChartOption = (): EChartsOption => {
    if (!timeSeriesData || !analysis) return {};

    const anomalyPoints = analysis.anomalies.map(a => ({
      coord: [a.timestamp, a.value],
      severity: a.severity,
      type: a.type,
    }));

    return {
      backgroundColor: "transparent",
      grid: {
        left: "3%",
        right: "4%",
        bottom: "3%",
        top: "5%",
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
        data: timeSeriesData.timestamps.map(t => new Date(t).toLocaleTimeString()),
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
        name: timeSeriesData.unit,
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
          name: timeSeriesData.measurementType,
          type: "line",
          data: timeSeriesData.values,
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
          data: anomalyPoints.map(p => [p.coord[0], p.coord[1]]),
          symbol: "circle",
          symbolSize: (_value: any, params: any) => {
            const point = anomalyPoints[params.dataIndex];
            return point.severity === "critical" ? 14 : point.severity === "major" ? 10 : 7;
          },
          itemStyle: {
            color: (params: any) => {
              const point = anomalyPoints[params.dataIndex];
              return point.severity === "critical"
                ? "rgba(255, 55, 90, 0.9)"
                : point.severity === "major"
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
    const amplitudes = Array.from(
      { length: 50 },
      (_, i) => Math.abs(Math.sin(i * 0.3) * 100 * Math.exp(-i * 0.05))
    );

    return {
      backgroundColor: "transparent",
      grid: {
        left: "3%",
        right: "4%",
        bottom: "3%",
        top: "8%",
        containLabel: true,
      },
      title: {
        text: "FFT Spectrum",
        left: "center",
        top: 0,
        textStyle: {
          color: "rgba(0, 240, 255, 0.9)",
          fontFamily: "Orbitron",
          fontSize: 14,
          fontWeight: 700,
        },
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
        name: "Amplitude",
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
    // Simulated multi-variable correlation matrix data
    // In production, this would come from backend API analyzing multiple signals
    const variables = ['Voltage', 'Current', 'Power', 'Frequency', 'Temperature', 'Humidity'];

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
        left: "15%",
        right: "15%",
        top: "10%",
        bottom: "15%",
      },
      tooltip: {
        position: 'top',
        backgroundColor: "rgba(14, 20, 32, 0.98)",
        borderColor: "rgba(0, 240, 255, 0.3)",
        borderWidth: 1,
        textStyle: {
          color: "#ebf5ff",
          fontFamily: "Exo 2",
        },
        formatter: (params) => {
          const data = (params as { data: number[] }).data;
          if (!Array.isArray(data)) return '';
          const [x, y, value] = data;
          return `${variables[x]} ↔ ${variables[y]}<br/>Correlation: <b>${value.toFixed(2)}</b>`;
        },
      },
      xAxis: {
        type: 'category',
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
        type: 'category',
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
        orient: 'vertical',
        right: '2%',
        top: 'center',
        inRange: {
          color: ['#4575b4', '#91bfdb', '#e0f3f8', '#fee090', '#fc8d59', '#d73027'],
        },
        textStyle: {
          color: 'rgba(120, 140, 165, 0.9)',
          fontFamily: "JetBrains Mono",
          fontSize: 10,
        },
      },
      series: [
        {
          name: 'Correlation',
          type: 'heatmap',
          data: correlationData,
          label: {
            show: true,
            color: '#fff',
            fontFamily: "JetBrains Mono",
            fontSize: 10,
            formatter: '{@[2]}',
          },
          emphasis: {
            itemStyle: {
              shadowBlur: 10,
              shadowColor: 'rgba(0, 240, 255, 0.5)',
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
    if (!analysis || !timeSeriesData) return;

    const exportData = {
      exportedAt: new Date().toISOString(),
      deviceId: timeSeriesData.deviceId,
      measurementType: timeSeriesData.measurementType,
      unit: timeSeriesData.unit,
      timeRange: selectedRange,
      dataPoints: timeSeriesData.values.length,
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
        timestamps: timeSeriesData.timestamps,
        values: timeSeriesData.values,
      },
    };

    const blob = new Blob([JSON.stringify(exportData, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `timeseries-features-${timeSeriesData.deviceId}-${new Date().toISOString().split("T")[0]}.json`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  }, [analysis, timeSeriesData, selectedRange]);

  // ═══════════════════════════════════════════════════════════════════════════
  // Render
  // ═══════════════════════════════════════════════════════════════════════════

  return (
    <div className="min-h-screen p-6 animate-fade-in">
      {/* Animated scan line effect */}
      {isLive && <div className="scan-beam" />}

      {/* Header with controls */}
      <div className="panel-elevated p-6 mb-6 animate-slide-up">
        <div className="flex items-center justify-between flex-wrap gap-4">
          {/* Title section */}
          <div>
            <div className="flex items-center gap-3 mb-2">
              <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-grid-accent/20 to-grid-accent/5 flex items-center justify-center border border-grid-accent/20">
                <span className="text-2xl">⚡</span>
              </div>
              <div>
                <h1 className="text-2xl font-display font-bold text-gradient-accent">
                  Signal Intelligence Monitor
                </h1>
                <p className="text-sm text-grid-muted font-mono">
                  Real-time waveform analysis & anomaly detection
                </p>
              </div>
            </div>
          </div>

          {/* Live indicator & controls */}
          <div className="flex items-center gap-4">
            {/* Time range selector */}
            <div className="flex items-center gap-2">
              {["15m", "1h", "6h", "24h"].map((range) => (
                <button
                  key={range}
                  onClick={() => setSelectedRange(range)}
                  className={`px-4 py-2 text-xs font-mono font-bold uppercase rounded-lg transition-all duration-200 ${
                    selectedRange === range
                      ? "bg-grid-accent text-grid-bg shadow-glow-sm shadow-grid-accent"
                      : "bg-grid-panel/50 text-grid-muted hover:bg-grid-panel hover:text-grid-text border border-grid-border"
                  }`}
                >
                  {range}
                </button>
              ))}
            </div>

            {/* Live toggle */}
            <button
              onClick={() => setIsLive(!isLive)}
              className={`flex items-center gap-2 px-4 py-2.5 rounded-xl font-semibold text-sm transition-all duration-300 ${
                isLive
                  ? "bg-grid-success/20 text-grid-success border border-grid-success/40 shadow-glow-sm shadow-grid-success"
                  : "bg-grid-panel border border-grid-border text-grid-muted hover:text-grid-text"
              }`}
            >
              <div
                className={`w-2.5 h-2.5 rounded-full ${
                  isLive ? "bg-grid-success animate-status-pulse" : "bg-grid-dim"
                }`}
              />
              <span className="font-mono">{isLive ? "LIVE" : "PAUSED"}</span>
            </button>

            {/* Refresh button */}
            <button
              onClick={loadData}
              disabled={loading}
              className="btn-secondary btn-icon disabled:opacity-50 disabled:cursor-not-allowed"
            >
              <span className={`text-lg ${loading ? "animate-spin" : ""}`}>↻</span>
            </button>
          </div>
        </div>
      </div>

      {/* Main content grid */}
      <div className="grid grid-cols-12 gap-6">
        {/* Main waveform chart - takes 2/3 width */}
        <div className="col-span-12 lg:col-span-8 animate-slide-up animation-delay-100">
          <div className="panel-neural p-6 h-[500px]">
            {/* Chart header */}
            <div className="flex items-center justify-between mb-4">
              <div className="flex items-center gap-3">
                <div className="w-2 h-2 rounded-full bg-grid-accent animate-glow" />
                <h3 className="text-sm font-display font-bold text-grid-text uppercase tracking-wide">
                  Waveform Monitor
                </h3>
                {timeSeriesData && (
                  <span className="badge-accent font-mono">{timeSeriesData.measurementType}</span>
                )}
              </div>
              <div className="flex items-center gap-2 text-xs font-mono text-grid-muted">
                <span>{timeSeriesData?.values.length || 0} points</span>
                <span className="text-grid-border">•</span>
                <span>{selectedRange} window</span>
              </div>
            </div>

            {/* Chart */}
            {loading ? (
              <div className="flex items-center justify-center h-[420px]">
                <div className="power-loading" />
              </div>
            ) : (
              <ReactECharts
                option={getChartOption()}
                style={{ height: "420px", width: "100%" }}
                opts={{ renderer: "canvas" }}
                theme="dark"
              />
            )}
          </div>
        </div>

        {/* Statistics panel - takes 1/3 width */}
        <div className="col-span-12 lg:col-span-4 space-y-6 animate-slide-up animation-delay-150">
          {/* Real-time metrics */}
          <div className="panel p-5">
            <div className="flex items-center gap-2 mb-4">
              <div className="w-1.5 h-1.5 rounded-full bg-grid-accent animate-glow" />
              <h3 className="text-xs font-mono font-bold text-grid-text uppercase tracking-wider">
                Live Metrics
              </h3>
            </div>
            <div className="grid grid-cols-2 gap-3">
              {analysis && (
                <>
                  <MetricCard
                    label="Current"
                    value={timeSeriesData?.values[timeSeriesData.values.length - 1].toFixed(2)}
                    unit={timeSeriesData?.unit}
                    trend="stable"
                  />
                  <MetricCard
                    label="Mean"
                    value={analysis.features.mean.toFixed(2)}
                    unit={timeSeriesData?.unit}
                  />
                  <MetricCard
                    label="Peak"
                    value={analysis.features.max.toFixed(2)}
                    unit={timeSeriesData?.unit}
                    trend="up"
                  />
                  <MetricCard
                    label="StdDev"
                    value={analysis.features.std.toFixed(3)}
                    unit={timeSeriesData?.unit}
                  />
                </>
              )}
            </div>
          </div>

          {/* Anomaly alerts */}
          <div className="panel p-5">
            <div className="flex items-center justify-between mb-4">
              <div className="flex items-center gap-2">
                <div className="w-1.5 h-1.5 rounded-full bg-grid-danger animate-warning-blink" />
                <h3 className="text-xs font-mono font-bold text-grid-text uppercase tracking-wider">
                  Anomalies
                </h3>
              </div>
              {analysis && (
                <span className="badge-danger">{analysis.anomalies.length} detected</span>
              )}
            </div>
            <div className="space-y-2 max-h-[220px] overflow-y-auto scrollbar-thin">
              {analysis?.anomalies.slice(0, 5).map((anomaly, idx) => (
                <div
                  key={idx}
                  className={`p-3 rounded-lg border ${
                    anomaly.severity === "critical"
                      ? "bg-grid-danger/10 border-grid-danger/30"
                      : anomaly.severity === "major"
                      ? "bg-grid-warning/10 border-grid-warning/30"
                      : "bg-grid-info/10 border-grid-info/30"
                  }`}
                >
                  <div className="flex items-center justify-between mb-1">
                    <span className="text-2xs font-mono font-bold uppercase tracking-wide text-grid-text">
                      {anomaly.type}
                    </span>
                    <span
                      className={`badge text-2xs ${
                        anomaly.severity === "critical"
                          ? "badge-danger"
                          : anomaly.severity === "major"
                          ? "badge-warning"
                          : "badge-info"
                      }`}
                    >
                      {anomaly.severity}
                    </span>
                  </div>
                  <div className="text-xs text-grid-muted font-mono">
                    {new Date(anomaly.timestamp).toLocaleTimeString()}
                  </div>
                  <div className="text-sm font-bold text-grid-text mt-1">
                    {anomaly.value.toFixed(2)} {timeSeriesData?.unit}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* FFT Spectrum */}
        <div className="col-span-12 lg:col-span-6 animate-slide-up animation-delay-200">
          <div className="panel p-6 h-[320px]">
            <ReactECharts
              option={getSpectrumChartOption()}
              style={{ height: "100%", width: "100%" }}
              opts={{ renderer: "canvas" }}
            />
          </div>
        </div>

        {/* Statistical features */}
        <div className="col-span-12 lg:col-span-6 animate-slide-up animation-delay-250">
          <div className="panel p-6">
            <div className="flex items-center justify-between mb-4">
              <div className="flex items-center gap-2">
                <span className="text-lg">📊</span>
                <h3 className="text-sm font-display font-bold text-grid-text">
                  Statistical Features
                </h3>
              </div>
              <button
                onClick={handleExportFeatures}
                disabled={!analysis}
                className="btn-sm btn-secondary flex items-center gap-1 disabled:opacity-50"
                title="Export features as JSON"
              >
                <Download className="w-3 h-3" />
                <span>Export</span>
              </button>
            </div>
            {analysis && (
              <div className="grid grid-cols-3 gap-4">
                <FeatureBox label="Skewness" value={analysis.features.skewness.toFixed(3)} />
                <FeatureBox label="Kurtosis" value={analysis.features.kurtosis.toFixed(3)} />
                <FeatureBox label="Range" value={(analysis.features.max - analysis.features.min).toFixed(2)} />
                <FeatureBox label="P25" value={analysis.features.percentiles["25"]?.toFixed(2)} />
                <FeatureBox label="P50" value={analysis.features.percentiles["50"]?.toFixed(2)} />
                <FeatureBox label="P95" value={analysis.features.percentiles["95"]?.toFixed(2)} />
              </div>
            )}
          </div>
        </div>

        {/* Correlation Matrix Heatmap */}
        <div className="col-span-12 animate-slide-up animation-delay-300">
          <div className="panel p-6 h-[360px]">
            <div className="flex items-center gap-2 mb-4">
              <span className="text-lg">🔥</span>
              <h3 className="text-sm font-display font-bold text-grid-text">
                Signal Correlation Matrix
              </h3>
              <span className="text-xs text-grid-muted ml-auto">
                Multi-variable correlation analysis
              </span>
            </div>
            <ReactECharts
              option={getCorrelationMatrixOption()}
              style={{ height: "280px", width: "100%" }}
              opts={{ renderer: "canvas" }}
            />
          </div>
        </div>
      </div>
    </div>
  );
}

// ══════════════════════════════════════════════════════════════════════════════
// Sub-components
// ══════════════════════════════════════════════════════════════════════════════

function MetricCard({
  label,
  value,
  unit,
  trend,
}: {
  label: string;
  value?: string;
  unit?: string;
  trend?: "up" | "down" | "stable";
}) {
  return (
    <div className="p-3 rounded-xl bg-grid-bg/50 border border-grid-border/40">
      <div className="text-2xs font-mono text-grid-dim uppercase tracking-widest mb-1">
        {label}
      </div>
      <div className="flex items-baseline gap-1">
        <div className="text-xl font-display font-black text-grid-text">{value || "--"}</div>
        {unit && <div className="text-xs font-mono text-grid-muted">{unit}</div>}
      </div>
      {trend && (
        <div className={`text-2xs font-mono mt-1 ${
          trend === "up" ? "text-grid-success" : trend === "down" ? "text-grid-danger" : "text-grid-muted"
        }`}>
          {trend === "up" ? "↗" : trend === "down" ? "↘" : "→"} {trend}
        </div>
      )}
    </div>
  );
}

function FeatureBox({ label, value }: { label: string; value?: string }) {
  return (
    <div className="p-3 rounded-lg bg-grid-bg/40 border border-grid-border/30">
      <div className="text-2xs font-mono text-grid-dim uppercase tracking-widest mb-1">
        {label}
      </div>
      <div className="text-lg font-display font-bold text-grid-accent">{value || "--"}</div>
    </div>
  );
}
