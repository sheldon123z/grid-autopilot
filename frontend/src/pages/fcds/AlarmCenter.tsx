// ============================================
// Grid AutoPilot - FCDS Alarm Center
// ============================================

import { useState, useEffect, useMemo, useCallback } from "react";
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
} from "lucide-react";
import {
  useAlarmStore,
  selectFilteredAlarms,
  selectAlarmCountBySeverity,
  selectUnacknowledgedCount,
  useAppStore,
} from "../../stores";
import type { Alarm, AlarmSeverity, CEPMatch } from "../../types";

// ============================================
// Constants
// ============================================

const severityConfig: Record<
  AlarmSeverity,
  { label: string; labelZh: string; icon: React.ElementType; color: string; bgColor: string }
> = {
  critical: {
    label: "Critical",
    labelZh: "严重",
    icon: AlertTriangle,
    color: "text-grid-danger",
    bgColor: "bg-grid-danger/10",
  },
  major: {
    label: "Major",
    labelZh: "重要",
    icon: AlertCircle,
    color: "text-orange-400",
    bgColor: "bg-orange-400/10",
  },
  minor: {
    label: "Minor",
    labelZh: "次要",
    icon: AlertCircle,
    color: "text-grid-warning",
    bgColor: "bg-grid-warning/10",
  },
  warning: {
    label: "Warning",
    labelZh: "警告",
    icon: Info,
    color: "text-grid-info",
    bgColor: "bg-grid-info/10",
  },
  info: {
    label: "Info",
    labelZh: "提示",
    icon: Info,
    color: "text-grid-muted",
    bgColor: "bg-grid-panel",
  },
};

// ============================================
// Animation Variants
// ============================================

const containerVariants = {
  hidden: { opacity: 0 },
  visible: {
    opacity: 1,
    transition: { staggerChildren: 0.03 },
  },
};

const itemVariants = {
  hidden: { opacity: 0, x: -20 },
  visible: { opacity: 1, x: 0 },
};

// ============================================
// Alarm Row Component
// ============================================

interface AlarmRowProps {
  alarm: Alarm;
  selected: boolean;
  onSelect: (id: string) => void;
  onAcknowledge: (id: string) => void;
}

function AlarmRow({ alarm, selected, onSelect, onAcknowledge }: AlarmRowProps) {
  const { language } = useAppStore();
  const config = severityConfig[alarm.severity];
  const Icon = config.icon;

  const timeAgo = useMemo(() => {
    const diff = Date.now() - new Date(alarm.timestamp).getTime();
    if (diff < 60000) return language === "zh" ? "刚刚" : "Just now";
    if (diff < 3600000) return `${Math.floor(diff / 60000)}m`;
    if (diff < 86400000) return `${Math.floor(diff / 3600000)}h`;
    return `${Math.floor(diff / 86400000)}d`;
  }, [alarm.timestamp, language]);

  return (
    <motion.tr
      variants={itemVariants}
      className={`
        group border-b border-grid-border last:border-b-0
        hover:bg-grid-panel/50 transition-colors
        ${alarm.severity === "critical" && !alarm.acknowledged ? "bg-grid-danger/5" : ""}
        ${selected ? "bg-grid-accent/5" : ""}
      `}
    >
      {/* Checkbox */}
      <td className="px-4 py-3">
        <input
          type="checkbox"
          checked={selected}
          onChange={() => onSelect(alarm.id)}
          className="w-4 h-4 rounded border-grid-border text-grid-accent focus:ring-grid-accent/50 bg-grid-panel"
        />
      </td>

      {/* Severity */}
      <td className="px-4 py-3">
        <div className={`inline-flex items-center gap-1.5 px-2 py-1 rounded-full ${config.bgColor}`}>
          <Icon className={`w-3.5 h-3.5 ${config.color}`} />
          <span className={`text-xs font-medium ${config.color}`}>
            {language === "zh" ? config.labelZh : config.label}
          </span>
        </div>
      </td>

      {/* Device */}
      <td className="px-4 py-3">
        <div className="flex items-center gap-2">
          <Zap className="w-4 h-4 text-grid-muted" />
          <div>
            <p className="text-sm font-medium text-grid-text">{alarm.deviceName}</p>
            <p className="text-2xs text-grid-dim font-mono">{alarm.deviceId}</p>
          </div>
        </div>
      </td>

      {/* Description */}
      <td className="px-4 py-3">
        <p className="text-sm text-grid-text max-w-md truncate">{alarm.description}</p>
        <p className="text-2xs text-grid-muted mt-0.5">{alarm.alarmType}</p>
      </td>

      {/* Time */}
      <td className="px-4 py-3">
        <div className="flex items-center gap-1.5 text-grid-muted">
          <Clock className="w-3.5 h-3.5" />
          <span className="text-xs">{timeAgo}</span>
        </div>
        <p className="text-2xs text-grid-dim mt-0.5">
          {new Date(alarm.timestamp).toLocaleTimeString()}
        </p>
      </td>

      {/* Status */}
      <td className="px-4 py-3">
        {alarm.acknowledged ? (
          <div className="flex items-center gap-1.5 text-grid-success">
            <CheckCircle className="w-4 h-4" />
            <span className="text-xs">{language === "zh" ? "已确认" : "ACK"}</span>
          </div>
        ) : (
          <div className="flex items-center gap-1.5 text-grid-warning">
            <Bell className="w-4 h-4 animate-pulse" />
            <span className="text-xs">{language === "zh" ? "待确认" : "Pending"}</span>
          </div>
        )}
      </td>

      {/* Actions */}
      <td className="px-4 py-3">
        <div className="flex items-center gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
          {!alarm.acknowledged && (
            <button
              onClick={() => onAcknowledge(alarm.id)}
              className="p-1.5 rounded-lg text-grid-muted hover:text-grid-success hover:bg-grid-success/10 transition-colors"
              title={language === "zh" ? "确认告警" : "Acknowledge"}
            >
              <Check className="w-4 h-4" />
            </button>
          )}
          <button
            className="p-1.5 rounded-lg text-grid-muted hover:text-grid-accent hover:bg-grid-accent/10 transition-colors"
            title={language === "zh" ? "查看详情" : "View Details"}
          >
            <Eye className="w-4 h-4" />
          </button>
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
}

function CEPMatchCard({ match }: CEPMatchCardProps) {
  const { language } = useAppStore();

  return (
    <motion.div
      initial={{ opacity: 0, scale: 0.95 }}
      animate={{ opacity: 1, scale: 1 }}
      className="panel p-4 border-l-2 border-grid-isdp"
    >
      <div className="flex items-start justify-between mb-2">
        <div className="flex items-center gap-2">
          <Target className="w-4 h-4 text-grid-isdp" />
          <span className="text-sm font-medium text-grid-text">{match.patternName}</span>
        </div>
        <span className="text-2xs text-grid-dim">
          {new Date(match.timestamp).toLocaleTimeString()}
        </span>
      </div>
      <p className="text-xs text-grid-muted mb-2">
        {language === "zh" ? "匹配告警数：" : "Matched alarms: "}
        {match.matchedAlarms.length}
      </p>
      <div className="flex flex-wrap gap-1">
        {match.matchedAlarms.slice(0, 3).map((alarmId, i) => (
          <span key={i} className="px-1.5 py-0.5 text-2xs font-mono bg-grid-panel rounded text-grid-muted">
            {alarmId.slice(0, 8)}
          </span>
        ))}
        {match.matchedAlarms.length > 3 && (
          <span className="px-1.5 py-0.5 text-2xs bg-grid-panel rounded text-grid-muted">
            +{match.matchedAlarms.length - 3}
          </span>
        )}
      </div>
    </motion.div>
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

  return (
    <motion.div
      variants={containerVariants}
      initial="hidden"
      animate="visible"
      className="space-y-6"
    >
      {/* Page Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-display font-bold text-grid-text">
            {language === "zh" ? "告警中心" : "Alarm Center"}
          </h1>
          <p className="text-sm text-grid-muted mt-1">
            {language === "zh"
              ? "实时告警监控、CEP模式匹配、告警聚合"
              : "Real-time alarms, CEP pattern matching, alarm aggregation"}
          </p>
        </div>

        {/* Connection Status */}
        <div className="flex items-center gap-3">
          <div
            className={`
              flex items-center gap-2 px-3 py-1.5 rounded-lg border
              ${wsConnected ? "bg-grid-success/10 border-grid-success/30 text-grid-success" : "bg-grid-danger/10 border-grid-danger/30 text-grid-danger"}
            `}
          >
            {wsConnected ? <Wifi className="w-4 h-4" /> : <WifiOff className="w-4 h-4" />}
            <span className="text-sm font-medium">
              {wsConnected
                ? language === "zh" ? "实时连接" : "Connected"
                : language === "zh" ? "已断开" : "Disconnected"}
            </span>
          </div>

          <button
            onClick={() => setSoundEnabled(!soundEnabled)}
            className={`
              p-2 rounded-lg transition-colors
              ${soundEnabled ? "bg-grid-accent/10 text-grid-accent" : "bg-grid-panel text-grid-muted"}
            `}
            title={soundEnabled ? "Mute alerts" : "Enable alert sounds"}
          >
            {soundEnabled ? <Volume2 className="w-4 h-4" /> : <VolumeX className="w-4 h-4" />}
          </button>
        </div>
      </div>

      {/* Alarm Storm Warning */}
      <AnimatePresence>
        {isAlarmStorm && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: "auto", opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            className="overflow-hidden"
          >
            <div className="panel p-4 border-grid-danger/50 bg-grid-danger/10">
              <div className="flex items-center gap-3">
                <div className="relative">
                  <AlertTriangle className="w-6 h-6 text-grid-danger" />
                  <span className="absolute -top-1 -right-1 flex h-3 w-3">
                    <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-grid-danger opacity-75" />
                    <span className="relative inline-flex rounded-full h-3 w-3 bg-grid-danger" />
                  </span>
                </div>
                <div>
                  <h3 className="text-sm font-bold text-grid-danger">
                    {language === "zh" ? "告警风暴检测" : "ALARM STORM DETECTED"}
                  </h3>
                  <p className="text-xs text-grid-muted">
                    {stormAlarmCount} {language === "zh" ? "条告警在过去一分钟内产生" : "alarms in the last minute"}
                  </p>
                </div>
              </div>
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Statistics */}
      <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
        {(["critical", "major", "minor", "warning", "info"] as AlarmSeverity[]).map((severity) => {
          const config = severityConfig[severity];
          const Icon = config.icon;
          const count = alarmCounts[severity];
          const isActive = severityFilter.includes(severity);

          return (
            <motion.button
              key={severity}
              variants={itemVariants}
              onClick={() => toggleSeverityFilter(severity)}
              className={`
                panel p-4 text-left transition-all
                ${isActive ? "border-grid-accent" : ""}
                ${count > 0 && severity === "critical" ? "animate-pulse-slow" : ""}
              `}
            >
              <div className="flex items-center justify-between mb-2">
                <div className={`p-1.5 rounded-lg ${config.bgColor}`}>
                  <Icon className={`w-4 h-4 ${config.color}`} />
                </div>
                {isActive && <Check className="w-4 h-4 text-grid-accent" />}
              </div>
              <span className={`text-2xl font-display font-bold ${config.color}`}>{count}</span>
              <p className="text-xs text-grid-muted mt-1">
                {language === "zh" ? config.labelZh : config.label}
              </p>
            </motion.button>
          );
        })}
      </div>

      {/* Main Content Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
        {/* Alarm Table */}
        <div className="lg:col-span-3">
          <div className="panel">
            {/* Table Header */}
            <div className="flex items-center justify-between p-4 border-b border-grid-border">
              <div className="flex items-center gap-4">
                <div className="relative">
                  <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-grid-muted" />
                  <input
                    type="text"
                    value={searchQuery}
                    onChange={(e) => setSearchQuery(e.target.value)}
                    className="input-field pl-10 w-64"
                    placeholder={language === "zh" ? "搜索告警..." : "Search alarms..."}
                  />
                </div>

                {selectedAlarms.size > 0 && (
                  <div className="flex items-center gap-2">
                    <span className="text-sm text-grid-muted">
                      {selectedAlarms.size} {language === "zh" ? "已选择" : "selected"}
                    </span>
                    <button onClick={handleAcknowledgeSelected} className="btn-secondary text-sm">
                      <Check className="w-4 h-4" />
                      {language === "zh" ? "批量确认" : "Acknowledge"}
                    </button>
                  </div>
                )}
              </div>

              <div className="flex items-center gap-2">
                <span className="text-sm text-grid-muted">
                  {unacknowledgedCount} {language === "zh" ? "条待处理" : "pending"}
                </span>
                <button
                  onClick={fetchActiveAlarms}
                  className="btn-secondary"
                >
                  <RefreshCw className={`w-4 h-4 ${autoRefresh ? "animate-spin" : ""}`} />
                </button>
              </div>
            </div>

            {/* Table */}
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead>
                  <tr className="bg-grid-panel">
                    <th className="px-4 py-3 text-left">
                      <input
                        type="checkbox"
                        checked={selectedAlarms.size === alarms.length && alarms.length > 0}
                        onChange={handleSelectAll}
                        className="w-4 h-4 rounded border-grid-border text-grid-accent focus:ring-grid-accent/50 bg-grid-panel"
                      />
                    </th>
                    <th className="px-4 py-3 text-left text-xs font-medium text-grid-muted uppercase tracking-wider">
                      {language === "zh" ? "级别" : "Severity"}
                    </th>
                    <th className="px-4 py-3 text-left text-xs font-medium text-grid-muted uppercase tracking-wider">
                      {language === "zh" ? "设备" : "Device"}
                    </th>
                    <th className="px-4 py-3 text-left text-xs font-medium text-grid-muted uppercase tracking-wider">
                      {language === "zh" ? "描述" : "Description"}
                    </th>
                    <th className="px-4 py-3 text-left text-xs font-medium text-grid-muted uppercase tracking-wider">
                      {language === "zh" ? "时间" : "Time"}
                    </th>
                    <th className="px-4 py-3 text-left text-xs font-medium text-grid-muted uppercase tracking-wider">
                      {language === "zh" ? "状态" : "Status"}
                    </th>
                    <th className="px-4 py-3 text-left text-xs font-medium text-grid-muted uppercase tracking-wider">
                      {language === "zh" ? "操作" : "Actions"}
                    </th>
                  </tr>
                </thead>
                <motion.tbody variants={containerVariants}>
                  {alarms.length === 0 ? (
                    <tr>
                      <td colSpan={7} className="px-4 py-12 text-center">
                        <Bell className="w-12 h-12 text-grid-muted mx-auto mb-4 opacity-50" />
                        <p className="text-grid-muted">
                          {language === "zh" ? "没有告警" : "No alarms"}
                        </p>
                      </td>
                    </tr>
                  ) : (
                    alarms.slice(0, 50).map((alarm) => (
                      <AlarmRow
                        key={alarm.id}
                        alarm={alarm}
                        selected={selectedAlarms.has(alarm.id)}
                        onSelect={handleSelectAlarm}
                        onAcknowledge={acknowledgeAlarm}
                      />
                    ))
                  )}
                </motion.tbody>
              </table>
            </div>
          </div>
        </div>

        {/* CEP Pattern Matches */}
        <div className="lg:col-span-1">
          <div className="panel p-4">
            <div className="flex items-center justify-between mb-4">
              <h3 className="font-medium text-grid-text">
                {language === "zh" ? "CEP模式匹配" : "CEP Matches"}
              </h3>
              <Target className="w-4 h-4 text-grid-isdp" />
            </div>

            <div className="space-y-3 max-h-[600px] overflow-y-auto">
              {cepMatches.length === 0 ? (
                <div className="text-center py-8">
                  <Target className="w-8 h-8 text-grid-muted mx-auto mb-2 opacity-50" />
                  <p className="text-xs text-grid-muted">
                    {language === "zh" ? "暂无模式匹配" : "No pattern matches"}
                  </p>
                </div>
              ) : (
                cepMatches.map((match) => <CEPMatchCard key={match.id} match={match} />)
              )}
            </div>
          </div>
        </div>
      </div>
    </motion.div>
  );
}

export default AlarmCenter;
