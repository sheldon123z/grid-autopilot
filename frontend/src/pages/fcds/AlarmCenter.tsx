// ============================================
// Grid AutoPilot - FCDS Alarm Center
// Electric Control Room v3.0 - Coral Red Theme
// ============================================

import { useState, useEffect, useMemo, useCallback, useRef } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  Bell,
  AlertTriangle,
  AlertCircle,
  Info,
  CheckCircle,
  Search,
  Filter,
  RefreshCw,
  Wifi,
  WifiOff,
  Volume2,
  VolumeX,
  ChevronDown,
  ChevronRight,
  Clock,
  Zap,
  Target,
  Eye,
  Check,
  X,
  MoreHorizontal,
  TrendingUp,
  TrendingDown,
  Activity,
  Shield,
} from "lucide-react";
import {
  useAlarmStore,
  selectFilteredAlarms,
  selectAlarmCountBySeverity,
  selectUnacknowledgedCount,
  useAppStore,
} from "../../stores";
import type { Alarm, AlarmSeverity, CEPMatch } from "../../types";
import { AnimatedGrid } from "../../components/effects";
import { PageHeader } from "../../components/ui/PageHeader";
import { StatCard, StatGrid } from "../../components/ui/StatCard";
import { useMobile } from "../../hooks/useMobile";

// ============================================
// FCDS Theme Colors (Coral Red: #ff6b8a)
// ============================================

const FCDS_COLORS = {
  primary: "#ff6b8a",
  primaryRgb: "255, 107, 138",
  secondary: "#ff8fa8",
  dark: "#cc5570",
  glow: "rgba(255, 107, 138, 0.4)",
};

// ============================================
// Severity Configuration
// ============================================

const severityConfig: Record<
  AlarmSeverity,
  {
    label: string;
    labelZh: string;
    icon: React.ElementType;
    color: string;
    bgColor: string;
    borderColor: string;
    glowColor: string;
  }
> = {
  critical: {
    label: "Critical",
    labelZh: "严重",
    icon: AlertTriangle,
    color: "text-red-400",
    bgColor: "bg-red-500/15",
    borderColor: "border-red-500/50",
    glowColor: "shadow-[0_0_20px_rgba(239,68,68,0.3)]",
  },
  major: {
    label: "Major",
    labelZh: "重要",
    icon: AlertCircle,
    color: "text-orange-400",
    bgColor: "bg-orange-500/15",
    borderColor: "border-orange-500/40",
    glowColor: "shadow-[0_0_15px_rgba(249,115,22,0.25)]",
  },
  minor: {
    label: "Minor",
    labelZh: "次要",
    icon: AlertCircle,
    color: "text-yellow-400",
    bgColor: "bg-yellow-500/15",
    borderColor: "border-yellow-500/30",
    glowColor: "",
  },
  warning: {
    label: "Warning",
    labelZh: "警告",
    icon: Info,
    color: "text-cyan-400",
    bgColor: "bg-cyan-500/15",
    borderColor: "border-cyan-500/30",
    glowColor: "",
  },
  info: {
    label: "Info",
    labelZh: "提示",
    icon: Info,
    color: "text-grid-muted",
    bgColor: "bg-grid-panel/50",
    borderColor: "border-grid-border",
    glowColor: "",
  },
};

// ============================================
// Animation Variants
// ============================================

const containerVariants = {
  hidden: { opacity: 0 },
  visible: {
    opacity: 1,
    transition: {
      staggerChildren: 0.05,
      delayChildren: 0.1,
    },
  },
};

const itemVariants = {
  hidden: { opacity: 0, x: -30, scale: 0.95 },
  visible: {
    opacity: 1,
    x: 0,
    scale: 1,
    transition: {
      type: "spring",
      stiffness: 300,
      damping: 25,
    },
  },
  exit: {
    opacity: 0,
    x: 30,
    scale: 0.95,
    transition: { duration: 0.2 },
  },
};

const cardVariants = {
  hidden: { opacity: 0, y: 20 },
  visible: (i: number) => ({
    opacity: 1,
    y: 0,
    transition: {
      delay: i * 0.1,
      type: "spring",
      stiffness: 200,
      damping: 20,
    },
  }),
  hover: {
    scale: 1.02,
    y: -4,
    transition: { type: "spring", stiffness: 400, damping: 20 },
  },
};

const pulseVariants = {
  pulse: {
    boxShadow: [
      "0 0 0 0 rgba(239, 68, 68, 0)",
      "0 0 0 10px rgba(239, 68, 68, 0.3)",
      "0 0 0 20px rgba(239, 68, 68, 0)",
    ],
    transition: {
      duration: 1.5,
      repeat: Infinity,
      ease: "easeInOut",
    },
  },
};

// ============================================
// Animated Number Component
// ============================================

function AnimatedNumber({ value, duration = 1000 }: { value: number; duration?: number }) {
  const [displayValue, setDisplayValue] = useState(0);
  const previousValue = useRef(0);

  useEffect(() => {
    const startValue = previousValue.current;
    const endValue = value;
    const startTime = Date.now();

    const animate = () => {
      const now = Date.now();
      const progress = Math.min((now - startTime) / duration, 1);
      const easeOutQuart = 1 - Math.pow(1 - progress, 4);
      const currentValue = Math.round(startValue + (endValue - startValue) * easeOutQuart);

      setDisplayValue(currentValue);

      if (progress < 1) {
        requestAnimationFrame(animate);
      } else {
        previousValue.current = endValue;
      }
    };

    requestAnimationFrame(animate);
  }, [value, duration]);

  return <span>{displayValue}</span>;
}

// ============================================
// Alarm Row Component
// ============================================

interface AlarmRowProps {
  alarm: Alarm;
  selected: boolean;
  onSelect: (id: string) => void;
  onAcknowledge: (id: string) => void;
  index: number;
}

function AlarmRow({ alarm, selected, onSelect, onAcknowledge, index }: AlarmRowProps) {
  const { language } = useAppStore();
  const config = severityConfig[alarm.severity];
  const Icon = config.icon;
  const [isAcknowledging, setIsAcknowledging] = useState(false);

  const timeAgo = useMemo(() => {
    const diff = Date.now() - new Date(alarm.timestamp).getTime();
    if (diff < 60000) return language === "zh" ? "刚刚" : "Just now";
    if (diff < 3600000) return `${Math.floor(diff / 60000)}m`;
    if (diff < 86400000) return `${Math.floor(diff / 3600000)}h`;
    return `${Math.floor(diff / 86400000)}d`;
  }, [alarm.timestamp, language]);

  const handleAcknowledge = async () => {
    setIsAcknowledging(true);
    await onAcknowledge(alarm.id);
    setTimeout(() => setIsAcknowledging(false), 500);
  };

  const isCriticalUnacked = alarm.severity === "critical" && !alarm.acknowledged;

  return (
    <motion.tr
      layout
      variants={itemVariants}
      initial="hidden"
      animate="visible"
      exit="exit"
      custom={index}
      className={`
        group border-b border-grid-border/50 last:border-b-0
        transition-all duration-300
        ${isCriticalUnacked ? "bg-red-500/5" : ""}
        ${selected ? "bg-pink-500/10" : "hover:bg-grid-panel/40"}
      `}
    >
      {/* Flashing indicator for critical */}
      {isCriticalUnacked && (
        <td className="w-1 p-0">
          <motion.div
            className="w-1 h-full bg-red-500"
            animate={{
              opacity: [1, 0.3, 1],
            }}
            transition={{
              duration: 1,
              repeat: Infinity,
              ease: "easeInOut",
            }}
          />
        </td>
      )}

      {/* Checkbox */}
      <td className={`px-4 py-3.5 ${isCriticalUnacked ? "" : "pl-5"}`}>
        <motion.div whileHover={{ scale: 1.1 }} whileTap={{ scale: 0.9 }}>
          <input
            type="checkbox"
            checked={selected}
            onChange={() => onSelect(alarm.id)}
            className="w-4 h-4 rounded border-grid-border text-pink-500 focus:ring-pink-500/50 bg-grid-panel cursor-pointer"
          />
        </motion.div>
      </td>

      {/* Severity */}
      <td className="px-4 py-3.5">
        <motion.div
          className={`
            inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg
            ${config.bgColor} ${config.borderColor} border
            ${isCriticalUnacked ? config.glowColor : ""}
          `}
          animate={isCriticalUnacked ? { scale: [1, 1.02, 1] } : {}}
          transition={{ duration: 1.5, repeat: Infinity }}
        >
          <Icon className={`w-3.5 h-3.5 ${config.color}`} />
          <span className={`text-xs font-semibold ${config.color}`}>
            {language === "zh" ? config.labelZh : config.label}
          </span>
        </motion.div>
      </td>

      {/* Device */}
      <td className="px-4 py-3.5">
        <div className="flex items-center gap-3">
          <div className="p-2 rounded-lg bg-grid-panel/60 border border-grid-border/50">
            <Zap className="w-4 h-4 text-pink-400" />
          </div>
          <div>
            <p className="text-sm font-medium text-grid-text">{alarm.deviceName}</p>
            <p className="text-2xs text-grid-dim font-mono">{alarm.deviceId}</p>
          </div>
        </div>
      </td>

      {/* Description */}
      <td className="px-4 py-3.5">
        <p className="text-sm text-grid-text max-w-md truncate">{alarm.description}</p>
        <div className="flex items-center gap-2 mt-1">
          <span className="text-2xs text-grid-muted px-1.5 py-0.5 rounded bg-grid-panel/60">
            {alarm.alarmType}
          </span>
        </div>
      </td>

      {/* Time */}
      <td className="px-4 py-3.5">
        <div className="flex items-center gap-1.5 text-grid-muted">
          <Clock className="w-3.5 h-3.5" />
          <span className="text-xs font-medium">{timeAgo}</span>
        </div>
        <p className="text-2xs text-grid-dim mt-0.5 font-mono">
          {new Date(alarm.timestamp).toLocaleTimeString()}
        </p>
      </td>

      {/* Status */}
      <td className="px-4 py-3.5">
        <AnimatePresence mode="wait">
          {alarm.acknowledged ? (
            <motion.div
              key="acked"
              initial={{ scale: 0, opacity: 0 }}
              animate={{ scale: 1, opacity: 1 }}
              exit={{ scale: 0, opacity: 0 }}
              className="flex items-center gap-1.5 text-green-400"
            >
              <CheckCircle className="w-4 h-4" />
              <span className="text-xs font-medium">{language === "zh" ? "已确认" : "ACK"}</span>
            </motion.div>
          ) : (
            <motion.div
              key="pending"
              initial={{ scale: 0, opacity: 0 }}
              animate={{ scale: 1, opacity: 1 }}
              exit={{ scale: 0, opacity: 0 }}
              className="flex items-center gap-1.5 text-yellow-400"
            >
              <motion.div
                animate={{ rotate: [0, 15, -15, 0] }}
                transition={{ duration: 0.5, repeat: Infinity, repeatDelay: 2 }}
              >
                <Bell className="w-4 h-4" />
              </motion.div>
              <span className="text-xs font-medium">{language === "zh" ? "待确认" : "Pending"}</span>
            </motion.div>
          )}
        </AnimatePresence>
      </td>

      {/* Actions */}
      <td className="px-4 py-3.5">
        <div className="flex items-center gap-1 opacity-0 group-hover:opacity-100 transition-all duration-200">
          {!alarm.acknowledged && (
            <motion.button
              onClick={handleAcknowledge}
              disabled={isAcknowledging}
              whileHover={{ scale: 1.1 }}
              whileTap={{ scale: 0.9 }}
              className={`
                p-2 rounded-lg transition-all duration-200
                ${isAcknowledging
                  ? "bg-green-500/20 text-green-400"
                  : "text-grid-muted hover:text-green-400 hover:bg-green-500/15"
                }
              `}
              title={language === "zh" ? "确认告警" : "Acknowledge"}
            >
              {isAcknowledging ? (
                <motion.div
                  animate={{ rotate: 360 }}
                  transition={{ duration: 0.5 }}
                >
                  <Check className="w-4 h-4" />
                </motion.div>
              ) : (
                <Check className="w-4 h-4" />
              )}
            </motion.button>
          )}
          <motion.button
            whileHover={{ scale: 1.1 }}
            whileTap={{ scale: 0.9 }}
            className="p-2 rounded-lg text-grid-muted hover:text-pink-400 hover:bg-pink-500/15 transition-all duration-200"
            title={language === "zh" ? "查看详情" : "View Details"}
          >
            <Eye className="w-4 h-4" />
          </motion.button>
        </div>
      </td>
    </motion.tr>
  );
}

// ============================================
// CEP Pattern Match Card
// ============================================

interface CEPMatchCardProps {
  match: CEPMatch;
  index: number;
}

function CEPMatchCard({ match, index }: CEPMatchCardProps) {
  const { language } = useAppStore();

  return (
    <motion.div
      variants={cardVariants}
      initial="hidden"
      animate="visible"
      whileHover="hover"
      custom={index}
      className="panel p-4 border-l-2 border-pink-500 bg-gradient-to-r from-pink-500/5 to-transparent hover:from-pink-500/10 transition-all duration-300"
    >
      <div className="flex items-start justify-between mb-3">
        <div className="flex items-center gap-2">
          <motion.div
            animate={{ rotate: [0, 360] }}
            transition={{ duration: 8, repeat: Infinity, ease: "linear" }}
            className="p-1.5 rounded-lg bg-pink-500/15"
          >
            <Target className="w-4 h-4 text-pink-400" />
          </motion.div>
          <span className="text-sm font-semibold text-grid-text">{match.patternName}</span>
        </div>
        <span className="text-2xs text-grid-dim font-mono">
          {new Date(match.timestamp).toLocaleTimeString()}
        </span>
      </div>

      <div className="flex items-center gap-2 mb-3">
        <Activity className="w-3.5 h-3.5 text-pink-400/60" />
        <span className="text-xs text-grid-muted">
          {language === "zh" ? "匹配告警数：" : "Matched: "}
          <span className="text-pink-400 font-semibold">{match.matchedAlarms.length}</span>
        </span>
      </div>

      <div className="flex flex-wrap gap-1.5">
        {match.matchedAlarms.slice(0, 3).map((alarmId, i) => (
          <motion.span
            key={i}
            initial={{ opacity: 0, scale: 0.8 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ delay: i * 0.1 }}
            className="px-2 py-1 text-2xs font-mono bg-grid-panel/80 rounded-md text-grid-muted border border-grid-border/50 hover:border-pink-500/40 transition-colors"
          >
            {alarmId.slice(0, 8)}
          </motion.span>
        ))}
        {match.matchedAlarms.length > 3 && (
          <span className="px-2 py-1 text-2xs bg-pink-500/15 rounded-md text-pink-400 font-semibold">
            +{match.matchedAlarms.length - 3}
          </span>
        )}
      </div>
    </motion.div>
  );
}

// ============================================
// Statistics Card Component
// ============================================

interface StatButtonProps {
  severity: AlarmSeverity;
  count: number;
  isActive: boolean;
  onClick: () => void;
  index: number;
}

function StatButton({ severity, count, isActive, onClick, index }: StatButtonProps) {
  const { language } = useAppStore();
  const config = severityConfig[severity];
  const Icon = config.icon;
  const isCriticalWithAlarms = severity === "critical" && count > 0;

  return (
    <motion.button
      variants={cardVariants}
      initial="hidden"
      animate="visible"
      whileHover="hover"
      custom={index}
      onClick={onClick}
      className={`
        panel p-4 text-left transition-all duration-300 relative overflow-hidden
        ${isActive ? "border-pink-500/60 ring-1 ring-pink-500/30" : "border-grid-border/50"}
        ${isCriticalWithAlarms ? "animate-pulse-slow" : ""}
      `}
    >
      {/* Glow effect for active/critical */}
      {(isActive || isCriticalWithAlarms) && (
        <motion.div
          className={`absolute inset-0 ${isCriticalWithAlarms ? "bg-red-500/5" : "bg-pink-500/5"}`}
          animate={{ opacity: [0.5, 1, 0.5] }}
          transition={{ duration: 2, repeat: Infinity }}
        />
      )}

      <div className="relative z-10">
        <div className="flex items-center justify-between mb-3">
          <motion.div
            className={`p-2 rounded-lg ${config.bgColor} ${config.borderColor} border`}
            animate={isCriticalWithAlarms ? { scale: [1, 1.1, 1] } : {}}
            transition={{ duration: 1.5, repeat: Infinity }}
          >
            <Icon className={`w-4 h-4 ${config.color}`} />
          </motion.div>
          {isActive && (
            <motion.div
              initial={{ scale: 0 }}
              animate={{ scale: 1 }}
              className="p-1 rounded-full bg-pink-500/20"
            >
              <Check className="w-3.5 h-3.5 text-pink-400" />
            </motion.div>
          )}
        </div>

        <div className={`text-3xl font-display font-bold ${config.color} mb-1`}>
          <AnimatedNumber value={count} />
        </div>

        <p className="text-xs text-grid-muted font-medium">
          {language === "zh" ? config.labelZh : config.label}
        </p>

        {/* Trend indicator */}
        {count > 0 && (severity === "critical" || severity === "major") && (
          <div className="flex items-center gap-1 mt-2 text-red-400/80">
            <TrendingUp className="w-3 h-3" />
            <span className="text-2xs">{language === "zh" ? "需关注" : "Attention"}</span>
          </div>
        )}
      </div>
    </motion.button>
  );
}

// ============================================
// Alarm Center Page
// ============================================

export function AlarmCenter() {
  const { language } = useAppStore();

  // Alarm store
  const {
    fetchAlarms,
    fetchActiveAlarms,
    acknowledgeAlarm,
    acknowledgeMultiple,
    setSeverityFilter,
    setSearchQuery,
    severityFilter,
    searchQuery,
    wsConnected,
    isAlarmStorm,
    stormAlarmCount,
    cepMatches,
  } = useAlarmStore();

  const alarms = useAlarmStore(selectFilteredAlarms);
  const alarmCounts = useAlarmStore(selectAlarmCountBySeverity);
  const unacknowledgedCount = useAlarmStore(selectUnacknowledgedCount);

  // Local state
  const [selectedAlarms, setSelectedAlarms] = useState<Set<string>>(new Set());
  const [soundEnabled, setSoundEnabled] = useState(true);
  const [autoRefresh, setAutoRefresh] = useState(true);

  // Fetch initial data
  useEffect(() => {
    fetchActiveAlarms();
  }, []);

  // Auto refresh
  useEffect(() => {
    if (!autoRefresh) return;
    const interval = setInterval(fetchActiveAlarms, 5000);
    return () => clearInterval(interval);
  }, [autoRefresh]);

  // Selection handlers
  const handleSelectAlarm = useCallback((id: string) => {
    setSelectedAlarms((prev) => {
      const next = new Set(prev);
      if (next.has(id)) {
        next.delete(id);
      } else {
        next.add(id);
      }
      return next;
    });
  }, []);

  const handleSelectAll = useCallback(() => {
    if (selectedAlarms.size === alarms.length) {
      setSelectedAlarms(new Set());
    } else {
      setSelectedAlarms(new Set(alarms.map((a) => a.id)));
    }
  }, [alarms, selectedAlarms.size]);

  const handleAcknowledgeSelected = useCallback(async () => {
    if (selectedAlarms.size === 0) return;
    await acknowledgeMultiple(Array.from(selectedAlarms));
    setSelectedAlarms(new Set());
  }, [selectedAlarms, acknowledgeMultiple]);

  // Severity filter toggle
  const toggleSeverityFilter = useCallback(
    (severity: AlarmSeverity) => {
      setSeverityFilter(
        severityFilter.includes(severity)
          ? severityFilter.filter((s) => s !== severity)
          : [...severityFilter, severity]
      );
    },
    [severityFilter, setSeverityFilter]
  );

  const totalAlarms = Object.values(alarmCounts).reduce((a, b) => a + b, 0);

  return (
    <div className="relative min-h-screen">
      {/* Animated Background */}
      <AnimatedGrid
        className="opacity-30"
        color={`rgba(${FCDS_COLORS.primaryRgb}, VAR)`}
        opacity={0.03}
      />

      {/* Content */}
      <motion.div
        variants={containerVariants}
        initial="hidden"
        animate="visible"
        className="relative z-10 space-y-6"
      >
        {/* Page Header */}
        <PageHeader
          icon={<Bell className="w-6 h-6" />}
          title={language === "zh" ? "告警中心" : "Alarm Center"}
          subtitle={
            language === "zh"
              ? "实时告警监控、CEP模式匹配、告警聚合分析"
              : "Real-time alarms, CEP pattern matching, alarm aggregation"
          }
          platform="fcds"
          badge={
            unacknowledgedCount > 0
              ? {
                  text: `${unacknowledgedCount} ${language === "zh" ? "待处理" : "pending"}`,
                  variant: "danger",
                }
              : undefined
          }
          actions={
            <div className="flex items-center gap-3">
              {/* Connection Status */}
              <motion.div
                initial={{ opacity: 0, x: 20 }}
                animate={{ opacity: 1, x: 0 }}
                className={`
                  flex items-center gap-2 px-3 py-1.5 rounded-lg border
                  ${wsConnected
                    ? "bg-green-500/10 border-green-500/30 text-green-400"
                    : "bg-red-500/10 border-red-500/30 text-red-400"
                  }
                `}
              >
                {wsConnected ? (
                  <motion.div
                    animate={{ scale: [1, 1.2, 1] }}
                    transition={{ duration: 2, repeat: Infinity }}
                  >
                    <Wifi className="w-4 h-4" />
                  </motion.div>
                ) : (
                  <WifiOff className="w-4 h-4" />
                )}
                <span className="text-sm font-medium">
                  {wsConnected
                    ? language === "zh"
                      ? "实时连接"
                      : "Live"
                    : language === "zh"
                    ? "已断开"
                    : "Offline"}
                </span>
              </motion.div>

              <motion.button
                whileHover={{ scale: 1.05 }}
                whileTap={{ scale: 0.95 }}
                onClick={() => setSoundEnabled(!soundEnabled)}
                className={`
                  p-2 rounded-lg transition-all duration-200
                  ${soundEnabled
                    ? "bg-pink-500/15 text-pink-400 border border-pink-500/30"
                    : "bg-grid-panel text-grid-muted border border-grid-border"
                  }
                `}
                title={soundEnabled ? "Mute alerts" : "Enable alert sounds"}
              >
                {soundEnabled ? <Volume2 className="w-4 h-4" /> : <VolumeX className="w-4 h-4" />}
              </motion.button>
            </div>
          }
        />

        {/* Alarm Storm Warning */}
        <AnimatePresence>
          {isAlarmStorm && (
            <motion.div
              initial={{ height: 0, opacity: 0, y: -20 }}
              animate={{ height: "auto", opacity: 1, y: 0 }}
              exit={{ height: 0, opacity: 0, y: -20 }}
              transition={{ type: "spring", stiffness: 200, damping: 25 }}
              className="overflow-hidden"
            >
              <motion.div
                variants={pulseVariants}
                animate="pulse"
                className="panel p-4 border-2 border-red-500/50 bg-gradient-to-r from-red-500/15 to-orange-500/10 rounded-xl"
              >
                <div className="flex items-center gap-4">
                  <motion.div
                    animate={{ rotate: [0, 10, -10, 0] }}
                    transition={{ duration: 0.5, repeat: Infinity }}
                    className="relative p-3 rounded-xl bg-red-500/20 border border-red-500/40"
                  >
                    <AlertTriangle className="w-6 h-6 text-red-400" />
                    <span className="absolute -top-1 -right-1 flex h-3 w-3">
                      <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-red-500 opacity-75" />
                      <span className="relative inline-flex rounded-full h-3 w-3 bg-red-500" />
                    </span>
                  </motion.div>
                  <div>
                    <h3 className="text-sm font-bold text-red-400 tracking-wide">
                      {language === "zh" ? "告警风暴检测" : "ALARM STORM DETECTED"}
                    </h3>
                    <p className="text-xs text-grid-muted mt-0.5">
                      <span className="text-red-400 font-semibold">{stormAlarmCount}</span>{" "}
                      {language === "zh" ? "条告警在过去一分钟内产生" : "alarms in the last minute"}
                    </p>
                  </div>
                  <div className="ml-auto flex items-center gap-2">
                    <motion.button
                      whileHover={{ scale: 1.05 }}
                      whileTap={{ scale: 0.95 }}
                      className="btn-secondary btn-sm text-red-400 border-red-500/40 hover:bg-red-500/20"
                    >
                      <Shield className="w-4 h-4 mr-1" />
                      {language === "zh" ? "抑制模式" : "Suppress"}
                    </motion.button>
                  </div>
                </div>
              </motion.div>
            </motion.div>
          )}
        </AnimatePresence>

        {/* Statistics Cards */}
        <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
          {(["critical", "major", "minor", "warning", "info"] as AlarmSeverity[]).map(
            (severity, index) => (
              <StatButton
                key={severity}
                severity={severity}
                count={alarmCounts[severity]}
                isActive={severityFilter.includes(severity)}
                onClick={() => toggleSeverityFilter(severity)}
                index={index}
              />
            )
          )}
        </div>

        {/* Main Content Grid */}
        <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
          {/* Alarm Table */}
          <div className="lg:col-span-3">
            <motion.div
              variants={itemVariants}
              className="panel overflow-hidden border-pink-500/20"
            >
              {/* Table Header */}
              <div className="flex items-center justify-between p-4 border-b border-grid-border/50 bg-gradient-to-r from-pink-500/5 to-transparent">
                <div className="flex items-center gap-4">
                  <div className="relative">
                    <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-grid-muted" />
                    <motion.input
                      whileFocus={{ scale: 1.02 }}
                      type="text"
                      value={searchQuery}
                      onChange={(e) => setSearchQuery(e.target.value)}
                      className="input-field pl-10 w-64 bg-grid-panel/60 border-grid-border/50 focus:border-pink-500/50 focus:ring-pink-500/20"
                      placeholder={language === "zh" ? "搜索告警..." : "Search alarms..."}
                    />
                  </div>

                  <AnimatePresence>
                    {selectedAlarms.size > 0 && (
                      <motion.div
                        initial={{ opacity: 0, x: -10 }}
                        animate={{ opacity: 1, x: 0 }}
                        exit={{ opacity: 0, x: -10 }}
                        className="flex items-center gap-3"
                      >
                        <span className="text-sm text-grid-muted">
                          <span className="text-pink-400 font-semibold">{selectedAlarms.size}</span>{" "}
                          {language === "zh" ? "已选择" : "selected"}
                        </span>
                        <motion.button
                          whileHover={{ scale: 1.05 }}
                          whileTap={{ scale: 0.95 }}
                          onClick={handleAcknowledgeSelected}
                          className="btn-secondary text-sm bg-green-500/10 border-green-500/30 text-green-400 hover:bg-green-500/20"
                        >
                          <Check className="w-4 h-4 mr-1" />
                          {language === "zh" ? "批量确认" : "Acknowledge"}
                        </motion.button>
                      </motion.div>
                    )}
                  </AnimatePresence>
                </div>

                <div className="flex items-center gap-3">
                  <span className="text-sm text-grid-muted">
                    <span className="text-yellow-400 font-semibold">{unacknowledgedCount}</span>{" "}
                    {language === "zh" ? "待处理" : "pending"}
                  </span>
                  <motion.button
                    whileHover={{ scale: 1.05 }}
                    whileTap={{ scale: 0.95 }}
                    onClick={fetchActiveAlarms}
                    className="btn-secondary p-2"
                  >
                    <RefreshCw
                      className={`w-4 h-4 ${autoRefresh ? "animate-spin-slow" : ""}`}
                    />
                  </motion.button>
                </div>
              </div>

              {/* Table */}
              <div className="overflow-x-auto">
                <table className="w-full">
                  <thead>
                    <tr className="bg-grid-panel/40">
                      <th className="w-1"></th>
                      <th className="px-4 py-3 text-left">
                        <input
                          type="checkbox"
                          checked={selectedAlarms.size === alarms.length && alarms.length > 0}
                          onChange={handleSelectAll}
                          className="w-4 h-4 rounded border-grid-border text-pink-500 focus:ring-pink-500/50 bg-grid-panel cursor-pointer"
                        />
                      </th>
                      <th className="px-4 py-3 text-left text-xs font-semibold text-grid-muted uppercase tracking-wider">
                        {language === "zh" ? "级别" : "Severity"}
                      </th>
                      <th className="px-4 py-3 text-left text-xs font-semibold text-grid-muted uppercase tracking-wider">
                        {language === "zh" ? "设备" : "Device"}
                      </th>
                      <th className="px-4 py-3 text-left text-xs font-semibold text-grid-muted uppercase tracking-wider">
                        {language === "zh" ? "描述" : "Description"}
                      </th>
                      <th className="px-4 py-3 text-left text-xs font-semibold text-grid-muted uppercase tracking-wider">
                        {language === "zh" ? "时间" : "Time"}
                      </th>
                      <th className="px-4 py-3 text-left text-xs font-semibold text-grid-muted uppercase tracking-wider">
                        {language === "zh" ? "状态" : "Status"}
                      </th>
                      <th className="px-4 py-3 text-left text-xs font-semibold text-grid-muted uppercase tracking-wider">
                        {language === "zh" ? "操作" : "Actions"}
                      </th>
                    </tr>
                  </thead>
                  <AnimatePresence mode="popLayout">
                    <motion.tbody variants={containerVariants} initial="hidden" animate="visible">
                      {alarms.length === 0 ? (
                        <motion.tr variants={itemVariants}>
                          <td colSpan={8} className="px-4 py-16 text-center">
                            <motion.div
                              initial={{ scale: 0.8, opacity: 0 }}
                              animate={{ scale: 1, opacity: 1 }}
                              transition={{ delay: 0.2 }}
                            >
                              <Bell className="w-16 h-16 text-grid-muted mx-auto mb-4 opacity-30" />
                              <p className="text-grid-muted text-lg">
                                {language === "zh" ? "暂无告警" : "No alarms"}
                              </p>
                              <p className="text-grid-dim text-sm mt-1">
                                {language === "zh"
                                  ? "系统运行正常"
                                  : "System operating normally"}
                              </p>
                            </motion.div>
                          </td>
                        </motion.tr>
                      ) : (
                        alarms.slice(0, 50).map((alarm, index) => (
                          <AlarmRow
                            key={alarm.id}
                            alarm={alarm}
                            selected={selectedAlarms.has(alarm.id)}
                            onSelect={handleSelectAlarm}
                            onAcknowledge={acknowledgeAlarm}
                            index={index}
                          />
                        ))
                      )}
                    </motion.tbody>
                  </AnimatePresence>
                </table>
              </div>

              {/* Table Footer */}
              {alarms.length > 0 && (
                <div className="p-4 border-t border-grid-border/50 bg-grid-panel/30 flex items-center justify-between">
                  <span className="text-sm text-grid-muted">
                    {language === "zh"
                      ? `显示 ${Math.min(50, alarms.length)} / ${alarms.length} 条告警`
                      : `Showing ${Math.min(50, alarms.length)} of ${alarms.length} alarms`}
                  </span>
                  <div className="flex items-center gap-2">
                    <span className="text-xs text-grid-dim">
                      {language === "zh" ? "总计" : "Total"}: {totalAlarms}
                    </span>
                  </div>
                </div>
              )}
            </motion.div>
          </div>

          {/* CEP Pattern Matches Sidebar */}
          <div className="lg:col-span-1">
            <motion.div variants={itemVariants} className="panel p-4 border-pink-500/20">
              <div className="flex items-center justify-between mb-4">
                <h3 className="font-semibold text-grid-text flex items-center gap-2">
                  <motion.div
                    animate={{ rotate: 360 }}
                    transition={{ duration: 10, repeat: Infinity, ease: "linear" }}
                  >
                    <Target className="w-4 h-4 text-pink-400" />
                  </motion.div>
                  {language === "zh" ? "CEP模式匹配" : "CEP Matches"}
                </h3>
                <span className="text-xs text-grid-muted px-2 py-1 rounded-full bg-pink-500/10 text-pink-400">
                  {cepMatches.length}
                </span>
              </div>

              <div className="space-y-3 max-h-[600px] overflow-y-auto pr-1 custom-scrollbar">
                <AnimatePresence mode="popLayout">
                  {cepMatches.length === 0 ? (
                    <motion.div
                      initial={{ opacity: 0 }}
                      animate={{ opacity: 1 }}
                      exit={{ opacity: 0 }}
                      className="text-center py-12"
                    >
                      <motion.div
                        animate={{ scale: [1, 1.1, 1], opacity: [0.3, 0.5, 0.3] }}
                        transition={{ duration: 3, repeat: Infinity }}
                      >
                        <Target className="w-12 h-12 text-grid-muted mx-auto mb-3 opacity-30" />
                      </motion.div>
                      <p className="text-sm text-grid-muted">
                        {language === "zh" ? "暂无模式匹配" : "No pattern matches"}
                      </p>
                      <p className="text-xs text-grid-dim mt-1">
                        {language === "zh" ? "CEP引擎监控中" : "CEP engine monitoring"}
                      </p>
                    </motion.div>
                  ) : (
                    cepMatches.map((match, index) => (
                      <CEPMatchCard key={match.id} match={match} index={index} />
                    ))
                  )}
                </AnimatePresence>
              </div>
            </motion.div>
          </div>
        </div>
      </motion.div>

      {/* Custom Scrollbar Styles */}
      <style>{`
        .custom-scrollbar::-webkit-scrollbar {
          width: 4px;
        }
        .custom-scrollbar::-webkit-scrollbar-track {
          background: rgba(255, 107, 138, 0.05);
          border-radius: 2px;
        }
        .custom-scrollbar::-webkit-scrollbar-thumb {
          background: rgba(255, 107, 138, 0.2);
          border-radius: 2px;
        }
        .custom-scrollbar::-webkit-scrollbar-thumb:hover {
          background: rgba(255, 107, 138, 0.4);
        }
        .animate-spin-slow {
          animation: spin 3s linear infinite;
        }
        @keyframes spin {
          from { transform: rotate(0deg); }
          to { transform: rotate(360deg); }
        }
      `}</style>
    </div>
  );
}

export default AlarmCenter;
