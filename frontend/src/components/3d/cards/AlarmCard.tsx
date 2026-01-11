// ============================================
// Alarm Card - Equipment alerts and warnings
// ============================================

import type { EquipmentState, Alarm } from "../../../types/digitalTwin";

// ============================================
// Severity Configuration
// ============================================

const SEVERITY_CONFIG = {
  critical: {
    label: "严重",
    bgColor: "bg-grid-danger/20",
    textColor: "text-grid-danger",
    borderColor: "border-grid-danger",
    icon: "🔴",
  },
  major: {
    label: "重要",
    bgColor: "bg-orange-500/20",
    textColor: "text-orange-400",
    borderColor: "border-orange-500",
    icon: "🟠",
  },
  minor: {
    label: "一般",
    bgColor: "bg-grid-warning/20",
    textColor: "text-grid-warning",
    borderColor: "border-grid-warning",
    icon: "🟡",
  },
  warning: {
    label: "警告",
    bgColor: "bg-blue-500/20",
    textColor: "text-blue-400",
    borderColor: "border-blue-500",
    icon: "🔵",
  },
} as const;

// ============================================
// Alarm Item Component
// ============================================

interface AlarmItemProps {
  alarm: Alarm;
}

function AlarmItem({ alarm }: AlarmItemProps) {
  const config = SEVERITY_CONFIG[alarm.severity] || SEVERITY_CONFIG.warning;
  const time = new Date(alarm.timestamp).toLocaleTimeString("zh-CN", {
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });

  return (
    <div className={`alarm-item ${config.bgColor} ${config.borderColor}`}>
      <div className="flex items-start gap-2">
        <span className="text-sm">{config.icon}</span>
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 mb-1">
            <span className={`alarm-severity-badge ${config.bgColor} ${config.textColor}`}>
              {config.label}
            </span>
            <span className="text-grid-muted text-xs">{time}</span>
          </div>
          <p className="text-grid-text text-sm truncate">{alarm.message}</p>
        </div>
      </div>
    </div>
  );
}

// ============================================
// Alarm Summary Component
// ============================================

interface AlarmSummaryProps {
  alarms: Alarm[];
}

function AlarmSummary({ alarms }: AlarmSummaryProps) {
  const counts = {
    critical: alarms.filter(a => a.severity === "critical").length,
    major: alarms.filter(a => a.severity === "major").length,
    minor: alarms.filter(a => a.severity === "minor").length,
    warning: alarms.filter(a => a.severity === "warning").length,
  };

  return (
    <div className="alarm-summary">
      {Object.entries(counts).map(([severity, count]) => {
        const config = SEVERITY_CONFIG[severity as keyof typeof SEVERITY_CONFIG];
        return count > 0 ? (
          <div
            key={severity}
            className={`alarm-count-badge ${config.bgColor} ${config.textColor}`}
          >
            <span>{config.icon}</span>
            <span className="font-mono">{count}</span>
          </div>
        ) : null;
      })}
    </div>
  );
}

// ============================================
// Main Alarm Card Component
// ============================================

interface AlarmCardProps {
  equipment: EquipmentState;
}

export function AlarmCard({ equipment }: AlarmCardProps) {
  const { alarms = [] } = equipment;

  // Sort alarms by severity (critical first) then by time
  const sortedAlarms = [...alarms].sort((a, b) => {
    const severityOrder = { critical: 0, major: 1, minor: 2, warning: 3 };
    const severityDiff = severityOrder[a.severity] - severityOrder[b.severity];
    if (severityDiff !== 0) return severityDiff;
    return new Date(b.timestamp).getTime() - new Date(a.timestamp).getTime();
  });

  const hasAlarms = sortedAlarms.length > 0;
  const hasCritical = sortedAlarms.some(a => a.severity === "critical");

  return (
    <div className={`equipment-card equipment-card-full ${hasCritical ? "alarm-card-critical" : ""}`}>
      <div className="flex items-center justify-between mb-3">
        <h4 className="card-title">
          <span className="card-title-icon">🔔</span>
          告警信息
        </h4>
        {hasAlarms && <AlarmSummary alarms={sortedAlarms} />}
      </div>

      {/* Alarm List */}
      {hasAlarms ? (
        <div className="space-y-2 max-h-32 overflow-y-auto scrollbar-thin">
          {sortedAlarms.slice(0, 5).map((alarm, idx) => (
            <AlarmItem key={idx} alarm={alarm} />
          ))}
          {sortedAlarms.length > 5 && (
            <div className="text-grid-muted text-xs text-center py-2">
              +{sortedAlarms.length - 5} 更多告警
            </div>
          )}
        </div>
      ) : (
        <div className="alarm-empty">
          <span className="text-2xl mb-2">✓</span>
          <span className="text-grid-success text-sm">设备运行正常，无告警</span>
        </div>
      )}
    </div>
  );
}

export default AlarmCard;
