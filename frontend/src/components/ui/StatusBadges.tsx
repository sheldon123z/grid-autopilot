/**
 * StatusBadges - Shared status and severity badge components
 * Used across ISDP and GMCP pages for consistent styling
 */

import { memo } from "react";
import { motion } from "framer-motion";
import {
  CheckCircle,
  XCircle,
  AlertTriangle,
  Clock,
  Edit3,
  Trash2,
  FileCheck,
  FileWarning,
  Activity,
  Network,
  Database,
  GitCompare,
} from "lucide-react";
import type { LucideIcon } from "lucide-react";

// ============================================
// Types
// ============================================

export type RiskLevel = "critical" | "high" | "medium" | "low";
export type SeverityLevel = "critical" | "major" | "minor" | "warning";
export type ValidationStatus = "valid" | "invalid" | "warning" | "unchecked";
export type TicketStatus = "draft" | "pending" | "approved" | "rejected" | "completed" | "cancelled";
export type DiscrepancyStatus = "open" | "acknowledged" | "resolved" | "ignored";
export type DiscrepancyType = "topology_mismatch" | "state_mismatch" | "missing_entity" | "orphan_relation";

// ============================================
// Configuration Maps
// ============================================

const riskLevelConfig: Record<RiskLevel, {
  bg: string;
  border: string;
  text: string;
  glow: string;
  label: string;
  labelEn: string;
}> = {
  critical: {
    bg: "bg-red-500/20",
    border: "border-red-500/50",
    text: "text-red-400",
    glow: "shadow-red-500/30",
    label: "严重",
    labelEn: "Critical",
  },
  high: {
    bg: "bg-orange-500/20",
    border: "border-orange-500/50",
    text: "text-orange-400",
    glow: "shadow-orange-500/30",
    label: "高",
    labelEn: "High",
  },
  medium: {
    bg: "bg-yellow-500/20",
    border: "border-yellow-500/50",
    text: "text-yellow-400",
    glow: "shadow-yellow-500/30",
    label: "中",
    labelEn: "Medium",
  },
  low: {
    bg: "bg-green-500/20",
    border: "border-green-500/50",
    text: "text-green-400",
    glow: "shadow-green-500/30",
    label: "低",
    labelEn: "Low",
  },
};

const severityConfig: Record<SeverityLevel, {
  label: string;
  bg: string;
  border: string;
  text: string;
  glow: string;
}> = {
  critical: {
    label: "严重",
    bg: "bg-red-500/20",
    border: "border-red-500/50",
    text: "text-red-400",
    glow: "shadow-[0_0_10px_rgba(239,68,68,0.3)]",
  },
  major: {
    label: "重要",
    bg: "bg-orange-500/20",
    border: "border-orange-500/50",
    text: "text-orange-400",
    glow: "shadow-[0_0_10px_rgba(249,115,22,0.3)]",
  },
  minor: {
    label: "一般",
    bg: "bg-yellow-500/20",
    border: "border-yellow-500/50",
    text: "text-yellow-400",
    glow: "shadow-[0_0_10px_rgba(234,179,8,0.3)]",
  },
  warning: {
    label: "提示",
    bg: "bg-blue-500/20",
    border: "border-blue-500/50",
    text: "text-blue-400",
    glow: "shadow-[0_0_10px_rgba(59,130,246,0.3)]",
  },
};

const ticketStatusConfig: Record<TicketStatus, {
  label: string;
  icon: LucideIcon;
  borderColor: string;
  bgColor: string;
  textColor: string;
  glowColor: string;
}> = {
  draft: {
    label: "草稿",
    icon: Edit3,
    borderColor: "border-gray-500/60",
    bgColor: "bg-gray-500/10",
    textColor: "text-gray-400",
    glowColor: "rgba(107, 114, 128, 0.4)",
  },
  pending: {
    label: "待审批",
    icon: Clock,
    borderColor: "border-yellow-500/60",
    bgColor: "bg-yellow-500/10",
    textColor: "text-yellow-400",
    glowColor: "rgba(234, 179, 8, 0.4)",
  },
  approved: {
    label: "已批准",
    icon: CheckCircle,
    borderColor: "border-green-500/60",
    bgColor: "bg-green-500/10",
    textColor: "text-green-400",
    glowColor: "rgba(34, 197, 94, 0.4)",
  },
  rejected: {
    label: "已驳回",
    icon: XCircle,
    borderColor: "border-red-500/60",
    bgColor: "bg-red-500/10",
    textColor: "text-red-400",
    glowColor: "rgba(239, 68, 68, 0.4)",
  },
  completed: {
    label: "已完成",
    icon: FileCheck,
    borderColor: "border-blue-500/60",
    bgColor: "bg-blue-500/10",
    textColor: "text-blue-400",
    glowColor: "rgba(59, 130, 246, 0.4)",
  },
  cancelled: {
    label: "已取消",
    icon: Trash2,
    borderColor: "border-gray-600/60",
    bgColor: "bg-gray-600/10",
    textColor: "text-gray-500",
    glowColor: "rgba(75, 85, 99, 0.3)",
  },
};

const validationStatusConfig: Record<ValidationStatus, {
  label: string;
  icon: LucideIcon;
  color: string;
}> = {
  valid: { label: "校验通过", icon: CheckCircle, color: "text-green-400" },
  invalid: { label: "校验失败", icon: XCircle, color: "text-red-400" },
  warning: { label: "存在警告", icon: AlertTriangle, color: "text-yellow-400" },
  unchecked: { label: "未校验", icon: FileWarning, color: "text-gray-400" },
};

const discrepancyStatusConfig: Record<DiscrepancyStatus, {
  label: string;
  color: string;
  dot: string;
}> = {
  open: { label: "待处理", color: "text-red-400", dot: "bg-red-400" },
  acknowledged: { label: "已确认", color: "text-yellow-400", dot: "bg-yellow-400" },
  resolved: { label: "已解决", color: "text-green-400", dot: "bg-green-400" },
  ignored: { label: "已忽略", color: "text-gray-400", dot: "bg-gray-400" },
};

const discrepancyTypeConfig: Record<DiscrepancyType, {
  label: string;
  icon: LucideIcon;
  color: string;
}> = {
  topology_mismatch: { label: "拓扑不一致", icon: Network, color: "text-purple-400" },
  state_mismatch: { label: "状态不一致", icon: Activity, color: "text-cyan-400" },
  missing_entity: { label: "缺失实体", icon: Database, color: "text-amber-400" },
  orphan_relation: { label: "孤立关系", icon: GitCompare, color: "text-emerald-400" },
};

// ============================================
// Components
// ============================================

interface RiskLevelBadgeProps {
  level: RiskLevel;
  size?: "default" | "large";
  showAnimation?: boolean;
}

export const RiskLevelBadge = memo(function RiskLevelBadge({
  level,
  size = "default",
  showAnimation = true,
}: RiskLevelBadgeProps) {
  const config = riskLevelConfig[level];
  const sizeClasses = size === "large" ? "px-3 py-1 text-sm" : "px-2 py-0.5 text-xs";

  return (
    <motion.span
      initial={showAnimation ? { scale: 0.8, opacity: 0 } : undefined}
      animate={showAnimation ? { scale: 1, opacity: 1 } : undefined}
      className={`${sizeClasses} font-mono font-bold uppercase rounded border shadow-lg ${config.bg} ${config.border} ${config.text} ${config.glow}`}
    >
      {config.label}
    </motion.span>
  );
});

interface SeverityBadgeProps {
  severity: SeverityLevel;
}

export const SeverityBadge = memo(function SeverityBadge({ severity }: SeverityBadgeProps) {
  const config = severityConfig[severity];

  return (
    <motion.span
      initial={{ scale: 0.8, opacity: 0 }}
      animate={{ scale: 1, opacity: 1 }}
      className={`px-2.5 py-0.5 text-xs font-mono font-bold rounded border ${config.bg} ${config.border} ${config.text} ${config.glow}`}
    >
      {config.label}
    </motion.span>
  );
});

interface TicketStatusBadgeProps {
  status: TicketStatus;
  animated?: boolean;
}

export const TicketStatusBadge = memo(function TicketStatusBadge({
  status,
  animated = false,
}: TicketStatusBadgeProps) {
  const config = ticketStatusConfig[status];
  const Icon = config.icon;

  return (
    <motion.span
      className={`inline-flex items-center gap-1 px-2 py-0.5 text-xs font-medium rounded border ${config.borderColor} ${config.bgColor} ${config.textColor}`}
      animate={
        animated
          ? {
              boxShadow: [
                `0 0 0px ${config.glowColor}`,
                `0 0 12px ${config.glowColor}`,
                `0 0 0px ${config.glowColor}`,
              ],
            }
          : undefined
      }
      transition={animated ? { duration: 2, repeat: Infinity } : undefined}
    >
      <Icon className="w-3 h-3" />
      {config.label}
    </motion.span>
  );
});

interface ValidationStatusBadgeProps {
  status: ValidationStatus;
}

export const ValidationStatusBadge = memo(function ValidationStatusBadge({
  status,
}: ValidationStatusBadgeProps) {
  const config = validationStatusConfig[status];
  const Icon = config.icon;

  return (
    <span className={`inline-flex items-center gap-1 text-xs ${config.color}`}>
      <Icon className="w-3.5 h-3.5" />
      {config.label}
    </span>
  );
});

interface DiscrepancyStatusBadgeProps {
  status: DiscrepancyStatus;
}

export const DiscrepancyStatusBadge = memo(function DiscrepancyStatusBadge({
  status,
}: DiscrepancyStatusBadgeProps) {
  const config = discrepancyStatusConfig[status];

  return (
    <span className={`inline-flex items-center gap-1.5 text-xs font-medium ${config.color}`}>
      <motion.span
        className={`w-1.5 h-1.5 rounded-full ${config.dot}`}
        animate={status === "open" ? { opacity: [1, 0.3, 1] } : {}}
        transition={{ duration: 1.5, repeat: Infinity }}
      />
      {config.label}
    </span>
  );
});

interface DiscrepancyTypeBadgeProps {
  type: DiscrepancyType;
}

export const DiscrepancyTypeBadge = memo(function DiscrepancyTypeBadge({
  type,
}: DiscrepancyTypeBadgeProps) {
  const config = discrepancyTypeConfig[type];
  const Icon = config.icon;

  return (
    <span
      className={`inline-flex items-center gap-1.5 px-2 py-0.5 text-xs rounded bg-grid-surface/80 border border-grid-border/50 ${config.color}`}
    >
      <Icon className="w-3 h-3" />
      {config.label}
    </span>
  );
});

// ============================================
// Utility Functions
// ============================================

export function getRiskColor(level: RiskLevel, opacity: number = 1): string {
  const colors: Record<RiskLevel, string> = {
    critical: `rgba(255, 55, 86, ${opacity})`,
    high: `rgba(255, 140, 0, ${opacity})`,
    medium: `rgba(255, 200, 0, ${opacity})`,
    low: `rgba(0, 255, 145, ${opacity})`,
  };
  return colors[level];
}

export function getRiskLevelLabel(level: RiskLevel, language: "zh" | "en" = "zh"): string {
  const config = riskLevelConfig[level];
  return language === "zh" ? config.label : config.labelEn;
}

export { riskLevelConfig, severityConfig, ticketStatusConfig, validationStatusConfig };
