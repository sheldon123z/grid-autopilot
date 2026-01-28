// ============================================
// Grid AutoPilot - FCDS Situation Awareness
// Electric Control Room v3.0 - Coral Red Theme
// ============================================

import { useEffect, useMemo, useState, useCallback } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  Activity,
  AlertTriangle,
  Gauge,
  RefreshCw,
  Settings,
  ShieldAlert,
  Signal,
  Sparkles,
  ThermometerSun,
  TrendingUp,
  Wifi,
  WifiOff,
  X,
  Clock,
  Zap,
  Radio,
  Eye,
  MapPin,
  BarChart3,
  CircleDot,
} from "lucide-react";
import {
  getSituationLevelBg,
  getSituationLevelColor,
  getSituationLevelLabel,
  getTimeHorizonLabel,
} from "../../types/decision";
import type { TimeHorizon } from "../../types/decision";
import { useDecisionStore } from "../../stores";
import { useLocale } from "../../hooks/useLocale";
import { StatCard, StatGrid } from "../../components/ui/StatCard";
import { EChartsWrapper } from "../../components/ui/EChartsWrapper";
import { AnimatedGrid, ScanLine, PowerPulse } from "../../components/effects";
import { useMobile } from "../../hooks/useMobile";
import type { EChartsOption } from "echarts";

// ============================================
// Constants & Theme
// ============================================

const FCDS_CORAL = "#ff6b8a";
const FCDS_CORAL_RGB = "255, 107, 138";

const fallbackRisks: Record<string, number> = {
  "BUS-110-A": 0.2,
  "BUS-110-B": 0.35,
  "LINE-110-4": 0.5,
  "TRANS-T2": 0.72,
  "TRANS-T3": 0.4,
  "LINE-220-1": 0.6,
  "LINE-220-2": 0.3,
  "BUS-35-A": 0.45,
  "BUS-35-B": 0.55,
  "GEN-01": 0.25,
  "LOAD-07": 0.33,
  "LOAD-09": 0.41,
  "CB-35-02": 0.58,
  "CB-110-09": 0.29,
  "LINE-110-9": 0.63,
  "LINE-110-10": 0.21,
};

// Mock event stream for timeline
const mockEvents = [
  { id: "evt-1", time: "14:32:15", type: "warning", message: "TRANS-T2 温度上升至警戒值", zone: "A区" },
  { id: "evt-2", time: "14:31:42", type: "info", message: "LINE-110-4 负载平衡调整完成", zone: "B区" },
  { id: "evt-3", time: "14:30:58", type: "critical", message: "CB-35-02 断路器跳闸", zone: "C区" },
  { id: "evt-4", time: "14:29:33", type: "success", message: "GEN-01 发电机组同步成功", zone: "A区" },
  { id: "evt-5", time: "14:28:10", type: "warning", message: "BUS-35-B 电压波动检测", zone: "D区" },
];

// ============================================
// Animation Variants
// ============================================

const containerVariants = {
  hidden: { opacity: 0 },
  visible: {
    opacity: 1,
    transition: { staggerChildren: 0.05 },
  },
};

const itemVariants = {
  hidden: { opacity: 0, y: 20 },
  visible: { opacity: 1, y: 0 },
};

const pulseVariants = {
  initial: { scale: 1, opacity: 0.6 },
  animate: {
    scale: [1, 1.2, 1],
    opacity: [0.6, 1, 0.6],
    transition: { duration: 2, repeat: Infinity, ease: "easeInOut" },
  },
};

const glowVariants = {
  initial: { boxShadow: `0 0 20px rgba(${FCDS_CORAL_RGB}, 0.3)` },
  animate: {
    boxShadow: [
      `0 0 20px rgba(${FCDS_CORAL_RGB}, 0.3)`,
      `0 0 40px rgba(${FCDS_CORAL_RGB}, 0.5)`,
      `0 0 20px rgba(${FCDS_CORAL_RGB}, 0.3)`,
    ],
    transition: { duration: 2, repeat: Infinity, ease: "easeInOut" },
  },
};

// ============================================
// Helper Functions
// ============================================

function riskToColor(value: number) {
  if (value >= 0.8) return { bg: "bg-red-500", glow: "shadow-red-500/50", text: "text-red-400" };
  if (value >= 0.6) return { bg: "bg-orange-500", glow: "shadow-orange-500/50", text: "text-orange-400" };
  if (value >= 0.4) return { bg: "bg-yellow-500", glow: "shadow-yellow-500/50", text: "text-yellow-400" };
  if (value >= 0.2) return { bg: "bg-cyan-500", glow: "shadow-cyan-500/50", text: "text-cyan-400" };
  return { bg: "bg-green-500", glow: "shadow-green-500/50", text: "text-green-400" };
}

function getEventTypeConfig(type: string) {
  switch (type) {
    case "critical":
      return { icon: AlertTriangle, color: "text-red-400", bg: "bg-red-500/20", border: "border-red-500/40" };
    case "warning":
      return { icon: AlertTriangle, color: "text-orange-400", bg: "bg-orange-500/20", border: "border-orange-500/40" };
    case "success":
      return { icon: Zap, color: "text-green-400", bg: "bg-green-500/20", border: "border-green-500/40" };
    default:
      return { icon: Radio, color: "text-cyan-400", bg: "bg-cyan-500/20", border: "border-cyan-500/40" };
  }
}

// ============================================
// Risk Gauge Component
// ============================================

interface RiskGaugeProps {
  value: number;
  label: string;
  warningThreshold: number;
  criticalThreshold: number;
}

function RiskGauge({ value, label, warningThreshold, criticalThreshold }: RiskGaugeProps) {
  const percentage = value * 100;
  const isWarning = value >= warningThreshold;
  const isCritical = value >= criticalThreshold;

  const gaugeColor = isCritical ? FCDS_CORAL : isWarning ? "#f97316" : "#00f0ff";
  const glowColor = isCritical
    ? `rgba(${FCDS_CORAL_RGB}, 0.6)`
    : isWarning
    ? "rgba(249, 115, 22, 0.6)"
    : "rgba(0, 240, 255, 0.6)";

  return (
    <motion.div
      className="relative"
      variants={isCritical ? glowVariants : undefined}
      initial="initial"
      animate={isCritical ? "animate" : "initial"}
    >
      <div className="relative w-32 h-32 mx-auto">
        {/* Background ring */}
        <svg className="absolute inset-0 w-full h-full -rotate-90">
          <circle
            cx="64"
            cy="64"
            r="56"
            fill="none"
            stroke="rgba(255,255,255,0.1)"
            strokeWidth="8"
          />
          {/* Warning threshold line */}
          <circle
            cx="64"
            cy="64"
            r="56"
            fill="none"
            stroke="rgba(249, 115, 22, 0.3)"
            strokeWidth="2"
            strokeDasharray={`${warningThreshold * 352} ${352 - warningThreshold * 352}`}
            strokeLinecap="round"
          />
          {/* Critical threshold line */}
          <circle
            cx="64"
            cy="64"
            r="56"
            fill="none"
            stroke={`rgba(${FCDS_CORAL_RGB}, 0.3)`}
            strokeWidth="2"
            strokeDasharray={`${criticalThreshold * 352} ${352 - criticalThreshold * 352}`}
            strokeLinecap="round"
          />
          {/* Value arc */}
          <motion.circle
            cx="64"
            cy="64"
            r="56"
            fill="none"
            stroke={gaugeColor}
            strokeWidth="8"
            strokeLinecap="round"
            initial={{ strokeDasharray: "0 352" }}
            animate={{ strokeDasharray: `${value * 352} ${352 - value * 352}` }}
            transition={{ duration: 1, ease: "easeOut" }}
            style={{
              filter: `drop-shadow(0 0 8px ${glowColor})`,
            }}
          />
        </svg>

        {/* Center display */}
        <div className="absolute inset-0 flex flex-col items-center justify-center">
          <motion.span
            className="text-2xl font-display font-bold"
            style={{ color: gaugeColor }}
            animate={isCritical ? { opacity: [1, 0.5, 1] } : {}}
            transition={{ duration: 0.5, repeat: isCritical ? Infinity : 0 }}
          >
            {percentage.toFixed(0)}%
          </motion.span>
          <span className="text-xs text-grid-muted">{label}</span>
        </div>

        {/* Glow effect for critical */}
        {isCritical && (
          <motion.div
            className="absolute inset-0 rounded-full"
            animate={{
              boxShadow: [
                `0 0 20px rgba(${FCDS_CORAL_RGB}, 0.3)`,
                `0 0 40px rgba(${FCDS_CORAL_RGB}, 0.6)`,
                `0 0 20px rgba(${FCDS_CORAL_RGB}, 0.3)`,
              ],
            }}
            transition={{ duration: 1.5, repeat: Infinity }}
          />
        )}
      </div>
    </motion.div>
  );
}

// ============================================
// Risk Heatmap Cell Component
// ============================================

interface HeatmapCellProps {
  id: string;
  value: number;
  isHighRisk: boolean;
  onClick?: () => void;
}

function HeatmapCell({ id, value, isHighRisk, onClick }: HeatmapCellProps) {
  const colors = riskToColor(value);

  return (
    <motion.button
      onClick={onClick}
      className={`
        relative p-3 rounded-xl bg-grid-bg/60 border border-grid-border
        hover:border-[${FCDS_CORAL}]/60 transition-all group overflow-hidden
      `}
      whileHover={{ scale: 1.05, y: -2 }}
      whileTap={{ scale: 0.98 }}
    >
      {/* Background glow for high risk */}
      {isHighRisk && (
        <motion.div
          className="absolute inset-0 rounded-xl"
          animate={{
            background: [
              `radial-gradient(circle, rgba(${FCDS_CORAL_RGB}, 0.1) 0%, transparent 70%)`,
              `radial-gradient(circle, rgba(${FCDS_CORAL_RGB}, 0.2) 0%, transparent 70%)`,
              `radial-gradient(circle, rgba(${FCDS_CORAL_RGB}, 0.1) 0%, transparent 70%)`,
            ],
          }}
          transition={{ duration: 2, repeat: Infinity }}
        />
      )}

      {/* Risk indicator bar */}
      <div className="relative h-2 rounded-full bg-grid-panel/60 mb-2 overflow-hidden">
        <motion.div
          className={`absolute inset-y-0 left-0 rounded-full ${colors.bg}`}
          initial={{ width: 0 }}
          animate={{ width: `${value * 100}%` }}
          transition={{ duration: 0.8, ease: "easeOut" }}
          style={{
            boxShadow: isHighRisk ? `0 0 10px ${colors.glow.replace("shadow-", "").replace("/50", "")}` : "none",
          }}
        />
        {/* Animated shine effect */}
        <motion.div
          className="absolute inset-y-0 w-8 bg-gradient-to-r from-transparent via-white/30 to-transparent"
          animate={{ x: [-32, 200] }}
          transition={{ duration: 2, repeat: Infinity, repeatDelay: 3 }}
        />
      </div>

      {/* Device ID */}
      <div className="text-xs text-grid-text truncate font-medium group-hover:text-white transition-colors">
        {id}
      </div>

      {/* Risk percentage */}
      <div className={`text-sm font-mono font-bold ${colors.text}`}>
        {(value * 100).toFixed(0)}%
      </div>

      {/* Alert indicator for high risk */}
      {isHighRisk && (
        <motion.div
          className="absolute -top-1 -right-1 w-3 h-3 rounded-full bg-red-500"
          animate={{ scale: [1, 1.3, 1], opacity: [1, 0.7, 1] }}
          transition={{ duration: 1, repeat: Infinity }}
        >
          <span className="absolute inset-0 rounded-full bg-red-500 animate-ping" />
        </motion.div>
      )}
    </motion.button>
  );
}

// ============================================
// Event Timeline Item Component
// ============================================

interface TimelineEventProps {
  event: typeof mockEvents[0];
  index: number;
  isNew?: boolean;
}

function TimelineEvent({ event, index, isNew }: TimelineEventProps) {
  const config = getEventTypeConfig(event.type);
  const Icon = config.icon;

  return (
    <motion.div
      initial={{ opacity: 0, x: -20, height: 0 }}
      animate={{ opacity: 1, x: 0, height: "auto" }}
      exit={{ opacity: 0, x: 20, height: 0 }}
      transition={{ duration: 0.3, delay: index * 0.05 }}
      className="relative"
    >
      {/* Connector line */}
      {index > 0 && (
        <div className="absolute left-4 -top-3 w-px h-3 bg-gradient-to-b from-transparent to-grid-border" />
      )}

      <div
        className={`
          relative flex items-start gap-3 p-3 rounded-xl border
          ${config.bg} ${config.border} backdrop-blur-sm
          ${isNew ? "ring-2 ring-offset-2 ring-offset-grid-bg ring-" + config.border.replace("border-", "") : ""}
        `}
      >
        {/* Icon with glow */}
        <div className="relative">
          <div className={`p-2 rounded-lg ${config.bg}`}>
            <Icon className={`w-4 h-4 ${config.color}`} />
          </div>
          {event.type === "critical" && (
            <motion.div
              className="absolute inset-0 rounded-lg"
              animate={{
                boxShadow: [
                  "0 0 0 0 rgba(239, 68, 68, 0.4)",
                  "0 0 0 8px rgba(239, 68, 68, 0)",
                ],
              }}
              transition={{ duration: 1.5, repeat: Infinity }}
            />
          )}
        </div>

        {/* Content */}
        <div className="flex-1 min-w-0">
          <p className="text-sm text-grid-text line-clamp-2">{event.message}</p>
          <div className="flex items-center gap-2 mt-1">
            <span className="text-xs text-grid-muted font-mono">{event.time}</span>
            <span className="text-xs px-1.5 py-0.5 rounded bg-grid-panel/60 text-grid-dim">
              {event.zone}
            </span>
          </div>
        </div>

        {/* New indicator */}
        {isNew && (
          <motion.span
            className={`px-1.5 py-0.5 text-2xs font-bold rounded ${config.bg} ${config.color}`}
            animate={{ opacity: [1, 0.5, 1] }}
            transition={{ duration: 1, repeat: 3 }}
          >
            NEW
          </motion.span>
        )}
      </div>
    </motion.div>
  );
}

// ============================================
// Zone Status Card Component
// ============================================

interface ZoneStatusProps {
  zone: string;
  status: "normal" | "warning" | "critical";
  devices: number;
  alerts: number;
}

function ZoneStatus({ zone, status, devices, alerts }: ZoneStatusProps) {
  const statusConfig = {
    normal: { color: "text-green-400", bg: "bg-green-500/20", border: "border-green-500/30" },
    warning: { color: "text-orange-400", bg: "bg-orange-500/20", border: "border-orange-500/30" },
    critical: { color: "text-red-400", bg: "bg-red-500/20", border: "border-red-500/30" },
  };

  const config = statusConfig[status];

  return (
    <motion.div
      className={`relative p-4 rounded-xl border ${config.border} ${config.bg} overflow-hidden`}
      whileHover={{ scale: 1.02 }}
    >
      {/* Background pulse for critical */}
      {status === "critical" && (
        <motion.div
          className="absolute inset-0"
          animate={{
            background: [
              "radial-gradient(circle at center, rgba(239, 68, 68, 0.1) 0%, transparent 70%)",
              "radial-gradient(circle at center, rgba(239, 68, 68, 0.2) 0%, transparent 70%)",
              "radial-gradient(circle at center, rgba(239, 68, 68, 0.1) 0%, transparent 70%)",
            ],
          }}
          transition={{ duration: 2, repeat: Infinity }}
        />
      )}

      <div className="relative flex items-center justify-between mb-2">
        <div className="flex items-center gap-2">
          <MapPin className={`w-4 h-4 ${config.color}`} />
          <span className="font-medium text-grid-text">{zone}</span>
        </div>
        <motion.div
          className={`w-2 h-2 rounded-full ${config.bg.replace("/20", "")}`}
          animate={status !== "normal" ? { scale: [1, 1.3, 1] } : {}}
          transition={{ duration: 1, repeat: Infinity }}
        />
      </div>

      <div className="relative flex items-center justify-between text-xs">
        <span className="text-grid-muted">{devices} devices</span>
        {alerts > 0 && (
          <span className={`px-1.5 py-0.5 rounded ${config.bg} ${config.color} font-medium`}>
            {alerts} alerts
          </span>
        )}
      </div>
    </motion.div>
  );
}

// ============================================
// Main Component
// ============================================

export function SituationAwareness() {
  const { t } = useLocale();
  const {
    currentStatus,
    currentScore,
    predictions,
    isEvaluating,
    error,
    lastUpdated,
    useMockData,
    fetchStatus,
    evaluateSituation,
    checkApiStatus,
    setUseMockData,
  } = useDecisionStore();

  const [live, setLive] = useState(true);
  const [warningThreshold, setWarningThreshold] = useState(0.6);
  const [criticalThreshold, setCriticalThreshold] = useState(0.8);
  const [showSettings, setShowSettings] = useState(false);
  const [events, setEvents] = useState(mockEvents);

  // Initial data fetch
  useEffect(() => {
    setUseMockData(true);
    fetchStatus();
    evaluateSituation();
    checkApiStatus();
  }, [checkApiStatus, evaluateSituation, fetchStatus, setUseMockData]);

  // Auto-refresh
  useEffect(() => {
    if (!live) return;
    const interval = setInterval(() => {
      fetchStatus();
      evaluateSituation();
    }, 15000);
    return () => clearInterval(interval);
  }, [evaluateSituation, fetchStatus, live]);

  // Simulate new events
  useEffect(() => {
    if (!live) return;
    const interval = setInterval(() => {
      const newEvent = {
        id: `evt-${Date.now()}`,
        time: new Date().toLocaleTimeString("zh-CN", { hour12: false }),
        type: ["info", "warning", "success"][Math.floor(Math.random() * 3)],
        message: ["系统状态更新", "负载平衡检测", "设备状态同步"][Math.floor(Math.random() * 3)],
        zone: ["A区", "B区", "C区", "D区"][Math.floor(Math.random() * 4)],
      };
      setEvents((prev) => [newEvent, ...prev.slice(0, 9)]);
    }, 30000);
    return () => clearInterval(interval);
  }, [live]);

  const riskMap = currentScore?.node_risks ?? fallbackRisks;
  const highRiskNodes = currentScore?.high_risk_nodes ?? [];

  const heatmapCells = useMemo(() => {
    return Object.entries(riskMap)
      .slice(0, 16)
      .map(([id, value]) => ({ id, value, isHighRisk: highRiskNodes.includes(id) || value >= 0.6 }));
  }, [riskMap, highRiskNodes]);

  const statusLevel = currentStatus?.situation_level ?? currentScore?.situation_level ?? "normal";
  const overallScore = currentStatus?.overall_score ?? 0.75;

  // Zone statuses (derived from risk data)
  const zones: ZoneStatusProps[] = useMemo(() => [
    { zone: "A区 (110kV)", status: heatmapCells.some(c => c.id.includes("110") && c.value >= 0.8) ? "critical" : heatmapCells.some(c => c.id.includes("110") && c.value >= 0.6) ? "warning" : "normal", devices: 8, alerts: 2 },
    { zone: "B区 (220kV)", status: heatmapCells.some(c => c.id.includes("220") && c.value >= 0.8) ? "critical" : heatmapCells.some(c => c.id.includes("220") && c.value >= 0.6) ? "warning" : "normal", devices: 6, alerts: 1 },
    { zone: "C区 (35kV)", status: heatmapCells.some(c => c.id.includes("35") && c.value >= 0.8) ? "critical" : heatmapCells.some(c => c.id.includes("35") && c.value >= 0.6) ? "warning" : "normal", devices: 12, alerts: 3 },
    { zone: "D区 (10kV)", status: "normal", devices: 10, alerts: 0 },
  ], [heatmapCells]);

  // Chart option for risk prediction
  const predictionChartOption: EChartsOption = useMemo(() => {
    const horizons: TimeHorizon[] = ["immediate", "short_term", "long_term"];
    const data = horizons.map((h) => {
      const pred = predictions?.[h];
      return pred ? pred.predicted_risk * 100 : Math.random() * 30 + 20;
    });

    return {
      backgroundColor: "transparent",
      grid: { left: 60, right: 30, top: 50, bottom: 60 },
      xAxis: {
        type: "category",
        data: horizons.map((h) => getTimeHorizonLabel(h)),
        axisLine: { lineStyle: { color: "rgba(255,255,255,0.1)" } },
        axisLabel: { color: "rgba(255,255,255,0.6)", fontSize: 11 },
      },
      yAxis: {
        type: "value",
        name: t("situationAwareness.riskPercentage") || "Risk %",
        nameTextStyle: { color: "rgba(255,255,255,0.6)", fontSize: 11 },
        max: 100,
        axisLine: { show: false },
        splitLine: { lineStyle: { color: "rgba(255,255,255,0.05)" } },
        axisLabel: { color: "rgba(255,255,255,0.6)", fontSize: 11 },
      },
      series: [
        {
          name: t("situationAwareness.predictedRisk") || "Predicted Risk",
          type: "bar",
          data,
          barWidth: "40%",
          itemStyle: {
            color: {
              type: "linear",
              x: 0,
              y: 0,
              x2: 0,
              y2: 1,
              colorStops: [
                { offset: 0, color: FCDS_CORAL },
                { offset: 1, color: "rgba(255, 107, 138, 0.4)" },
              ],
            },
            borderRadius: [8, 8, 0, 0],
            shadowColor: `rgba(${FCDS_CORAL_RGB}, 0.5)`,
            shadowBlur: 10,
          },
          emphasis: {
            itemStyle: {
              shadowColor: `rgba(${FCDS_CORAL_RGB}, 0.8)`,
              shadowBlur: 20,
            },
          },
        },
        // Warning threshold line
        {
          name: "Warning",
          type: "line",
          data: [60, 60, 60],
          lineStyle: { color: "#f97316", type: "dashed", width: 1 },
          symbol: "none",
          silent: true,
        },
        // Critical threshold line
        {
          name: "Critical",
          type: "line",
          data: [80, 80, 80],
          lineStyle: { color: FCDS_CORAL, type: "dashed", width: 1 },
          symbol: "none",
          silent: true,
        },
      ],
      tooltip: {
        trigger: "axis",
        backgroundColor: "rgba(15, 23, 42, 0.95)",
        borderColor: `rgba(${FCDS_CORAL_RGB}, 0.3)`,
        textStyle: { color: "#fff", fontSize: 12 },
        formatter: (params: any) => {
          const item = params[0];
          return `<div style="font-weight:600">${item.axisValue}</div>
                  <div style="color:${FCDS_CORAL}">${item.seriesName}: ${item.value.toFixed(1)}%</div>`;
        },
      },
    };
  }, [predictions, t]);

  return (
    <motion.div
      variants={containerVariants}
      initial="hidden"
      animate="visible"
      className="relative min-h-screen"
    >
      {/* Background Effects */}
      <div className="fixed inset-0 pointer-events-none overflow-hidden">
        <AnimatedGrid
          opacity={0.015}
          color={`rgba(${FCDS_CORAL_RGB}, VAR)`}
          animate={true}
        />
        <ScanLine speed={12} color={`rgba(${FCDS_CORAL_RGB}, 0.2)`} />

        {/* Corner accent decorations */}
        <div
          className="absolute top-0 right-0 w-96 h-96"
          style={{
            background: `radial-gradient(circle at 100% 0%, rgba(${FCDS_CORAL_RGB}, 0.08) 0%, transparent 50%)`,
          }}
        />
        <div
          className="absolute bottom-0 left-0 w-96 h-96"
          style={{
            background: `radial-gradient(circle at 0% 100%, rgba(${FCDS_CORAL_RGB}, 0.05) 0%, transparent 50%)`,
          }}
        />
      </div>

      <div className="relative z-10 space-y-6 p-1">
        {/* Real-time Status Banner */}
        <motion.div
          variants={itemVariants}
          className={`panel-elevated p-5 rounded-2xl border-2 ${getSituationLevelBg(statusLevel)} border-[${FCDS_CORAL}]/30`}
          style={{
            background: `linear-gradient(135deg, rgba(${FCDS_CORAL_RGB}, 0.1) 0%, rgba(15, 23, 42, 0.95) 50%)`,
            borderColor: `rgba(${FCDS_CORAL_RGB}, 0.3)`,
          }}
        >
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-4">
              {/* Animated icon container */}
              <div className="relative">
                <motion.div
                  className="p-3 rounded-xl border"
                  style={{
                    backgroundColor: `rgba(${FCDS_CORAL_RGB}, 0.2)`,
                    borderColor: `rgba(${FCDS_CORAL_RGB}, 0.4)`,
                  }}
                  animate={{
                    boxShadow: [
                      `0 0 20px rgba(${FCDS_CORAL_RGB}, 0.3)`,
                      `0 0 40px rgba(${FCDS_CORAL_RGB}, 0.5)`,
                      `0 0 20px rgba(${FCDS_CORAL_RGB}, 0.3)`,
                    ],
                  }}
                  transition={{ duration: 3, repeat: Infinity }}
                >
                  <Activity className="w-6 h-6" style={{ color: FCDS_CORAL }} />
                </motion.div>
                {/* Pulse rings */}
                {live && (
                  <>
                    <motion.div
                      className="absolute inset-0 rounded-xl border"
                      style={{ borderColor: `rgba(${FCDS_CORAL_RGB}, 0.4)` }}
                      animate={{ scale: [1, 1.5], opacity: [0.5, 0] }}
                      transition={{ duration: 2, repeat: Infinity }}
                    />
                    <motion.div
                      className="absolute inset-0 rounded-xl border"
                      style={{ borderColor: `rgba(${FCDS_CORAL_RGB}, 0.4)` }}
                      animate={{ scale: [1, 1.5], opacity: [0.5, 0] }}
                      transition={{ duration: 2, repeat: Infinity, delay: 1 }}
                    />
                  </>
                )}
              </div>

              <div>
                <div className="flex items-center gap-3 mb-1">
                  <h2 className="text-xl font-display font-bold text-grid-text">
                    {t("situationAwareness.title")}
                  </h2>
                  <motion.span
                    className={`px-3 py-1 rounded-lg border font-semibold text-sm ${getSituationLevelBg(statusLevel)} ${getSituationLevelColor(statusLevel)}`}
                    animate={statusLevel !== "normal" ? { opacity: [1, 0.7, 1] } : {}}
                    transition={{ duration: 1, repeat: Infinity }}
                  >
                    {getSituationLevelLabel(statusLevel)}
                  </motion.span>
                  <div className="flex items-center gap-2 text-xs text-grid-muted">
                    {live ? (
                      <motion.div
                        className="flex items-center gap-1"
                        animate={{ opacity: [1, 0.5, 1] }}
                        transition={{ duration: 2, repeat: Infinity }}
                      >
                        <Wifi className="w-4 h-4 text-green-400" />
                        <span className="text-green-400">{t("situationAwareness.live")}</span>
                      </motion.div>
                    ) : (
                      <>
                        <WifiOff className="w-4 h-4" />
                        {t("situationAwareness.paused")}
                      </>
                    )}
                  </div>
                </div>
                <p className="text-sm text-grid-muted">{t("situationAwareness.subtitle")}</p>
              </div>
            </div>

            <div className="flex items-center gap-2">
              <button
                onClick={() => setShowSettings(true)}
                className="btn-secondary btn-sm flex items-center gap-2 hover:border-[#ff6b8a]/50"
              >
                <Settings className="w-4 h-4" />
                {t("situationAwareness.settings") || "Settings"}
              </button>
              <button
                onClick={() => setLive((prev) => !prev)}
                className={`btn-secondary btn-sm ${live ? "text-green-400" : ""}`}
              >
                {live ? t("situationAwareness.pauseUpdates") : t("situationAwareness.resumeUpdates")}
              </button>
              <motion.button
                onClick={() => evaluateSituation()}
                className="btn-secondary btn-sm"
                whileTap={{ scale: 0.95 }}
              >
                <RefreshCw className={`w-4 h-4 ${isEvaluating ? "animate-spin" : ""}`} />
              </motion.button>
            </div>
          </div>

          {lastUpdated && (
            <motion.div
              className="mt-3 flex items-center gap-2 text-xs text-grid-muted"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
            >
              <Clock className="w-3 h-3" />
              {t("situationAwareness.updated")} {new Date(lastUpdated).toLocaleTimeString()}
              {useMockData && (
                <span className="px-1.5 py-0.5 rounded bg-orange-500/20 text-orange-400 text-2xs">
                  MOCK
                </span>
              )}
            </motion.div>
          )}
        </motion.div>

        {/* Key Metrics with Glowing Gauges */}
        <motion.div variants={itemVariants}>
          <StatGrid columns={4}>
            <StatCard
              icon={<Signal className="w-5 h-5" />}
              label={t("situationAwareness.overallScore")}
              value={currentStatus ? `${(currentStatus.overall_score * 100).toFixed(0)}%` : "--"}
              variant="accent"
            />
            <StatCard
              icon={<AlertTriangle className="w-5 h-5" />}
              label={t("situationAwareness.activeAlarms")}
              value={currentStatus?.active_alarms ?? 0}
              variant="warning"
            />
            <StatCard
              icon={<ThermometerSun className="w-5 h-5" />}
              label={t("situationAwareness.highRiskNodes")}
              value={currentScore?.high_risk_nodes.length ?? heatmapCells.filter(c => c.isHighRisk).length}
              variant="danger"
            />
            <StatCard
              icon={<ShieldAlert className="w-5 h-5" />}
              label={t("situationAwareness.confidence")}
              value={currentStatus ? `${(currentStatus.confidence * 100).toFixed(0)}%` : "--"}
              variant="success"
            />
          </StatGrid>
        </motion.div>

        {/* Error display */}
        <AnimatePresence>
          {error && (
            <motion.div
              initial={{ opacity: 0, height: 0 }}
              animate={{ opacity: 1, height: "auto" }}
              exit={{ opacity: 0, height: 0 }}
              className="panel p-4 border border-orange-500/30 bg-orange-500/10"
            >
              <div className="flex items-center gap-2 text-orange-400 text-sm">
                <AlertTriangle className="w-4 h-4" />
                {error}
              </div>
            </motion.div>
          )}
        </AnimatePresence>

        {/* Main Content Grid */}
        <div className="grid grid-cols-1 xl:grid-cols-4 gap-6">
          {/* Left Column: Prediction & Heatmap */}
          <motion.div variants={itemVariants} className="xl:col-span-3 space-y-6">
            {/* ST-GNN Prediction Chart */}
            <div
              className="panel p-6 border-2 rounded-2xl"
              style={{ borderColor: `rgba(${FCDS_CORAL_RGB}, 0.2)` }}
            >
              <div className="flex items-center justify-between mb-4">
                <h3 className="text-lg font-display font-bold text-grid-text flex items-center gap-2">
                  <Sparkles className="w-5 h-5" style={{ color: FCDS_CORAL }} />
                  {t("situationAwareness.stGnnPrediction")}
                </h3>
                <div className="flex items-center gap-3">
                  <div className="flex items-center gap-2 text-xs text-grid-muted">
                    <div className="w-3 h-0.5 bg-orange-500 opacity-60" style={{ borderStyle: "dashed" }} />
                    <span>Warning</span>
                  </div>
                  <div className="flex items-center gap-2 text-xs text-grid-muted">
                    <div className="w-3 h-0.5 opacity-60" style={{ backgroundColor: FCDS_CORAL, borderStyle: "dashed" }} />
                    <span>Critical</span>
                  </div>
                  <TrendingUp className="w-5 h-5" style={{ color: FCDS_CORAL }} />
                </div>
              </div>
              <EChartsWrapper
                option={predictionChartOption}
                loading={isEvaluating}
                height={320}
                skeletonType="bar"
              />
            </div>

            {/* Time Horizon Cards with Gauges */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              {(["immediate", "short_term", "long_term"] as TimeHorizon[]).map((horizon, index) => {
                const prediction = predictions?.[horizon];
                const riskValue = prediction?.predicted_risk ?? (0.3 + index * 0.15);

                return (
                  <motion.div
                    key={horizon}
                    variants={itemVariants}
                    className="panel p-5 rounded-xl border-2 transition-all"
                    style={{
                      borderColor: prediction ? `rgba(${FCDS_CORAL_RGB}, 0.4)` : "rgba(255,255,255,0.1)",
                      background: prediction
                        ? `linear-gradient(135deg, rgba(${FCDS_CORAL_RGB}, 0.05) 0%, transparent 100%)`
                        : "transparent",
                    }}
                    whileHover={{ scale: 1.02, y: -2 }}
                  >
                    <div className="text-xs text-grid-muted uppercase tracking-wider mb-4 text-center">
                      {getTimeHorizonLabel(horizon)}
                    </div>

                    <RiskGauge
                      value={riskValue}
                      label={t("situationAwareness.risk") || "Risk"}
                      warningThreshold={warningThreshold}
                      criticalThreshold={criticalThreshold}
                    />

                    <div className="mt-4 text-center">
                      <div className="text-xs text-grid-muted">
                        {prediction
                          ? `${t("situationAwareness.trend")}: ${prediction.risk_trend}`
                          : t("situationAwareness.noData")}
                      </div>
                      {prediction?.warnings.length ? (
                        <motion.div
                          className="mt-2 text-xs px-2 py-1 rounded-lg line-clamp-1"
                          style={{
                            backgroundColor: `rgba(${FCDS_CORAL_RGB}, 0.15)`,
                            color: FCDS_CORAL,
                          }}
                          animate={{ opacity: [1, 0.7, 1] }}
                          transition={{ duration: 2, repeat: Infinity }}
                        >
                          {prediction.warnings[0]}
                        </motion.div>
                      ) : null}
                    </div>
                  </motion.div>
                );
              })}
            </div>

            {/* Risk Heatmap */}
            <motion.div variants={itemVariants} className="panel p-5">
              <div className="flex items-center justify-between mb-4">
                <h3 className="text-sm font-semibold text-grid-text flex items-center gap-2">
                  <ThermometerSun className="w-4 h-4" style={{ color: FCDS_CORAL }} />
                  {t("situationAwareness.riskHeatmap")}
                </h3>
                <div className="flex items-center gap-4">
                  {/* Legend */}
                  <div className="flex items-center gap-2 text-2xs text-grid-muted">
                    <div className="flex items-center gap-1">
                      <div className="w-3 h-3 rounded bg-green-500" />
                      <span>Low</span>
                    </div>
                    <div className="flex items-center gap-1">
                      <div className="w-3 h-3 rounded bg-yellow-500" />
                      <span>Med</span>
                    </div>
                    <div className="flex items-center gap-1">
                      <div className="w-3 h-3 rounded bg-orange-500" />
                      <span>High</span>
                    </div>
                    <div className="flex items-center gap-1">
                      <div className="w-3 h-3 rounded bg-red-500" />
                      <span>Critical</span>
                    </div>
                  </div>
                  <span className="text-xs text-grid-muted">{t("situationAwareness.topRiskNodes")}</span>
                </div>
              </div>

              <div className="grid grid-cols-4 gap-3">
                <AnimatePresence>
                  {heatmapCells.map((cell, index) => (
                    <motion.div
                      key={cell.id}
                      initial={{ opacity: 0, scale: 0.8 }}
                      animate={{ opacity: 1, scale: 1 }}
                      transition={{ delay: index * 0.03 }}
                    >
                      <HeatmapCell
                        id={cell.id}
                        value={cell.value}
                        isHighRisk={cell.isHighRisk}
                      />
                    </motion.div>
                  ))}
                </AnimatePresence>
              </div>
            </motion.div>
          </motion.div>

          {/* Right Sidebar */}
          <motion.div variants={itemVariants} className="space-y-6">
            {/* Zone Status Map */}
            <div className="panel p-5">
              <div className="flex items-center justify-between mb-4">
                <h3 className="text-sm font-semibold text-grid-text flex items-center gap-2">
                  <MapPin className="w-4 h-4" style={{ color: FCDS_CORAL }} />
                  {t("situationAwareness.zoneStatus") || "Zone Status"}
                </h3>
                <Eye className="w-4 h-4 text-grid-muted" />
              </div>

              <div className="space-y-3">
                {zones.map((zone, index) => (
                  <motion.div
                    key={zone.zone}
                    initial={{ opacity: 0, x: 20 }}
                    animate={{ opacity: 1, x: 0 }}
                    transition={{ delay: index * 0.1 }}
                  >
                    <ZoneStatus {...zone} />
                  </motion.div>
                ))}
              </div>
            </div>

            {/* Event Stream */}
            <div className="panel p-5">
              <div className="flex items-center justify-between mb-4">
                <h3 className="text-sm font-semibold text-grid-text flex items-center gap-2">
                  <Radio className="w-4 h-4" style={{ color: FCDS_CORAL }} />
                  {t("situationAwareness.eventStream") || "Event Stream"}
                </h3>
                <motion.div
                  className="flex items-center gap-1 text-2xs text-grid-muted"
                  animate={{ opacity: live ? [1, 0.5, 1] : 1 }}
                  transition={{ duration: 2, repeat: live ? Infinity : 0 }}
                >
                  <CircleDot className="w-3 h-3 text-green-400" />
                  Live
                </motion.div>
              </div>

              <div className="space-y-3 max-h-[400px] overflow-y-auto pr-1 custom-scrollbar">
                <AnimatePresence mode="popLayout">
                  {events.slice(0, 5).map((event, index) => (
                    <TimelineEvent
                      key={event.id}
                      event={event}
                      index={index}
                      isNew={index === 0 && Date.now() - new Date().setHours(parseInt(event.time.split(":")[0]), parseInt(event.time.split(":")[1]), parseInt(event.time.split(":")[2])) < 60000}
                    />
                  ))}
                </AnimatePresence>
              </div>
            </div>

            {/* Health Summary */}
            <div className="panel p-5">
              <div className="flex items-center justify-between mb-4">
                <h3 className="text-sm font-semibold text-grid-text">
                  {t("situationAwareness.healthSummary")}
                </h3>
                <Signal className="w-4 h-4" style={{ color: FCDS_CORAL }} />
              </div>

              <div className="space-y-3">
                <div className="flex items-center justify-between p-3 rounded-lg bg-grid-bg/40">
                  <span className="text-sm text-grid-text">
                    {t("situationAwareness.highRiskNodes")}
                  </span>
                  <span
                    className="text-lg font-display font-bold"
                    style={{ color: FCDS_CORAL }}
                  >
                    {currentScore?.high_risk_nodes.length ?? heatmapCells.filter(c => c.isHighRisk).length}
                  </span>
                </div>
                <div className="flex items-center justify-between p-3 rounded-lg bg-grid-bg/40">
                  <span className="text-sm text-grid-text">
                    {t("situationAwareness.recommendations")}
                  </span>
                  <span className="text-lg font-display font-bold text-green-400">
                    {currentScore?.recommendations.length ?? 3}
                  </span>
                </div>
              </div>

              {(currentScore?.recommendations.length ?? 0) > 0 && (
                <div className="mt-4 space-y-2">
                  <div className="text-xs text-grid-muted uppercase tracking-wider mb-2">
                    {t("situationAwareness.recommendations")}
                  </div>
                  {(currentScore?.recommendations ?? []).slice(0, 3).map((rec, i) => (
                    <motion.div
                      key={i}
                      initial={{ opacity: 0, x: 10 }}
                      animate={{ opacity: 1, x: 0 }}
                      transition={{ delay: i * 0.1 }}
                      className="p-2 rounded-lg bg-green-500/10 border border-green-500/20 text-xs text-grid-text"
                    >
                      {rec}
                    </motion.div>
                  ))}
                </div>
              )}
            </div>

            {/* Service Status */}
            <motion.div
              className="panel p-4"
              animate={error ? { borderColor: ["rgba(249, 115, 22, 0.3)", "rgba(249, 115, 22, 0.6)", "rgba(249, 115, 22, 0.3)"] } : {}}
              transition={{ duration: 2, repeat: error ? Infinity : 0 }}
            >
              <div className="flex items-center gap-2 text-sm">
                {error ? (
                  <>
                    <AlertTriangle className="w-4 h-4 text-orange-400" />
                    <span className="text-orange-400">{error}</span>
                  </>
                ) : (
                  <>
                    <motion.div
                      animate={{ scale: [1, 1.2, 1] }}
                      transition={{ duration: 2, repeat: Infinity }}
                    >
                      <Gauge className="w-4 h-4 text-green-400" />
                    </motion.div>
                    <span className="text-grid-text">{t("situationAwareness.serviceHealthy")}</span>
                  </>
                )}
              </div>
            </motion.div>
          </motion.div>
        </div>
      </div>

      {/* Settings Slide-out Panel */}
      <AnimatePresence>
        {showSettings && (
          <>
            {/* Backdrop */}
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              className="fixed inset-0 bg-black/70 backdrop-blur-sm z-50"
              onClick={() => setShowSettings(false)}
            />

            {/* Panel */}
            <motion.div
              initial={{ x: "100%" }}
              animate={{ x: 0 }}
              exit={{ x: "100%" }}
              transition={{ type: "spring", damping: 25, stiffness: 200 }}
              className="fixed right-0 top-0 bottom-0 w-full sm:w-96 z-50"
              onClick={(e) => e.stopPropagation()}
            >
              <div
                className="h-full overflow-y-auto p-6"
                style={{
                  background: "linear-gradient(135deg, rgba(15, 23, 42, 0.98) 0%, rgba(30, 41, 59, 0.98) 100%)",
                  borderLeft: `1px solid rgba(${FCDS_CORAL_RGB}, 0.2)`,
                }}
              >
                <div className="flex items-center justify-between mb-6">
                  <h3 className="text-lg font-display font-bold text-grid-text flex items-center gap-2">
                    <Settings className="w-5 h-5" style={{ color: FCDS_CORAL }} />
                    {t("situationAwareness.alertSettings") || "Alert Settings"}
                  </h3>
                  <button
                    onClick={() => setShowSettings(false)}
                    className="p-2 rounded-lg hover:bg-grid-panel transition-colors"
                  >
                    <X className="w-5 h-5 text-grid-muted" />
                  </button>
                </div>

                <div className="space-y-6">
                  {/* Warning Threshold */}
                  <div>
                    <div className="flex items-center justify-between text-sm text-grid-text mb-3">
                      <span>{t("situationAwareness.warningThreshold")}</span>
                      <span className="font-mono text-orange-400">
                        {(warningThreshold * 100).toFixed(0)}%
                      </span>
                    </div>
                    <input
                      type="range"
                      min={0.3}
                      max={0.9}
                      step={0.05}
                      value={warningThreshold}
                      onChange={(event) => setWarningThreshold(Number(event.target.value))}
                      className="w-full accent-orange-500"
                    />
                    <p className="text-xs text-grid-muted mt-2">
                      {t("situationAwareness.warningThresholdDesc") || "Alert when risk exceeds this level"}
                    </p>
                  </div>

                  {/* Critical Threshold */}
                  <div>
                    <div className="flex items-center justify-between text-sm text-grid-text mb-3">
                      <span>{t("situationAwareness.criticalThreshold")}</span>
                      <span className="font-mono" style={{ color: FCDS_CORAL }}>
                        {(criticalThreshold * 100).toFixed(0)}%
                      </span>
                    </div>
                    <input
                      type="range"
                      min={0.5}
                      max={0.95}
                      step={0.05}
                      value={criticalThreshold}
                      onChange={(event) => setCriticalThreshold(Number(event.target.value))}
                      className="w-full"
                      style={{ accentColor: FCDS_CORAL }}
                    />
                    <p className="text-xs text-grid-muted mt-2">
                      {t("situationAwareness.criticalThresholdDesc") || "Critical alert when risk exceeds this level"}
                    </p>
                  </div>

                  {/* Threshold Visualization */}
                  <div className="p-4 rounded-xl bg-grid-bg/40 border border-grid-border">
                    <div className="text-xs text-grid-muted mb-3">Threshold Preview</div>
                    <div className="relative h-4 rounded-full bg-gradient-to-r from-green-500 via-yellow-500 via-orange-500 to-red-500 overflow-hidden">
                      {/* Warning marker */}
                      <motion.div
                        className="absolute top-0 bottom-0 w-0.5 bg-white"
                        style={{ left: `${warningThreshold * 100}%` }}
                        animate={{ opacity: [1, 0.5, 1] }}
                        transition={{ duration: 1, repeat: Infinity }}
                      />
                      {/* Critical marker */}
                      <motion.div
                        className="absolute top-0 bottom-0 w-0.5 bg-white"
                        style={{ left: `${criticalThreshold * 100}%` }}
                        animate={{ opacity: [1, 0.5, 1] }}
                        transition={{ duration: 1, repeat: Infinity, delay: 0.5 }}
                      />
                    </div>
                    <div className="flex justify-between mt-2 text-2xs text-grid-muted">
                      <span>0%</span>
                      <span>50%</span>
                      <span>100%</span>
                    </div>
                  </div>

                  <div className="pt-4 border-t border-grid-border">
                    <div className="text-xs text-grid-muted mb-3">
                      {t("situationAwareness.alertThresholdsNote")}
                    </div>
                    <motion.button
                      onClick={() => setShowSettings(false)}
                      className="w-full py-3 rounded-xl font-medium text-white"
                      style={{
                        background: `linear-gradient(135deg, ${FCDS_CORAL} 0%, rgba(${FCDS_CORAL_RGB}, 0.8) 100%)`,
                      }}
                      whileHover={{ scale: 1.02 }}
                      whileTap={{ scale: 0.98 }}
                    >
                      {t("common.apply") || "Apply Settings"}
                    </motion.button>
                  </div>
                </div>
              </div>
            </motion.div>
          </>
        )}
      </AnimatePresence>
    </motion.div>
  );
}

export default SituationAwareness;
