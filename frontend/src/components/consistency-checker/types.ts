/**
 * ConsistencyChecker Types and Constants
 * Shared types and styling constants for consistency checker components
 */

// GMCP Design System Colors
export const GMCP_PRIMARY = "#00ffd0";
export const GMCP_GLOW = "rgba(0, 255, 208, 0.6)";

// Type definitions
export type DiscrepancyType = "topology_mismatch" | "state_mismatch" | "missing_entity" | "orphan_relation";
export type SeverityLevel = "critical" | "major" | "minor" | "warning";
export type DiscrepancyStatus = "open" | "acknowledged" | "resolved" | "ignored";

export interface Discrepancy {
  id: string;
  type: DiscrepancyType;
  severity: SeverityLevel;
  description: string;
  affectedEntities: string[];
  suggestedFix?: string;
  detectedAt: string;
  status: DiscrepancyStatus;
  modelValue?: string;
  realValue?: string;
}

export interface CheckResult {
  id: string;
  timestamp: string;
  isConsistent: boolean;
  totalChecked: number;
  discrepancyCount: number;
  confidence: number;
  duration: number;
  categories: {
    topology: { checked: number; issues: number };
    state: { checked: number; issues: number };
    entities: { checked: number; issues: number };
    relations: { checked: number; issues: number };
  };
}

export interface CheckPhase {
  id: string;
  name: string;
  status: "pending" | "running" | "completed" | "error";
  progress: number;
}

export interface TopologyNode {
  id: string;
  label: string;
  x: number;
  y: number;
  type: "substation" | "bus" | "breaker" | "transformer" | "line";
  hasIssue?: boolean;
  severity?: SeverityLevel;
}

export interface TopologyEdge {
  source: string;
  target: string;
  hasIssue?: boolean;
}

// Animation variants
export const containerVariants = {
  hidden: { opacity: 0 },
  visible: {
    opacity: 1,
    transition: { staggerChildren: 0.08, delayChildren: 0.1 },
  },
};

export const itemVariants = {
  hidden: { opacity: 0, y: 20, scale: 0.95 },
  visible: {
    opacity: 1,
    y: 0,
    scale: 1,
    transition: { type: "spring", stiffness: 300, damping: 25 },
  },
};

export const cardVariants = {
  hidden: { opacity: 0, x: -20 },
  visible: {
    opacity: 1,
    x: 0,
    transition: { type: "spring", stiffness: 200, damping: 20 },
  },
  exit: {
    opacity: 0,
    x: 20,
    transition: { duration: 0.2 },
  },
};

export const pulseVariants = {
  initial: { scale: 1, opacity: 0.5 },
  animate: {
    scale: [1, 1.2, 1],
    opacity: [0.5, 1, 0.5],
    transition: { duration: 2, repeat: Infinity, ease: "easeInOut" },
  },
};

export const checkmarkVariants = {
  hidden: { pathLength: 0, opacity: 0 },
  visible: {
    pathLength: 1,
    opacity: 1,
    transition: { duration: 0.5, ease: "easeOut" },
  },
};

// Severity badge configuration
export const severityConfig = {
  critical: {
    label: "严重",
    bg: "bg-red-500/20",
    border: "border-red-500/50",
    text: "text-red-400",
    glow: "shadow-[0_0_10px_rgba(239,68,68,0.3)]",
    color: "#ef4444",
  },
  major: {
    label: "重要",
    bg: "bg-orange-500/20",
    border: "border-orange-500/50",
    text: "text-orange-400",
    glow: "shadow-[0_0_10px_rgba(249,115,22,0.3)]",
    color: "#f97316",
  },
  minor: {
    label: "一般",
    bg: "bg-yellow-500/20",
    border: "border-yellow-500/50",
    text: "text-yellow-400",
    glow: "shadow-[0_0_10px_rgba(234,179,8,0.3)]",
    color: "#eab308",
  },
  warning: {
    label: "提示",
    bg: "bg-blue-500/20",
    border: "border-blue-500/50",
    text: "text-blue-400",
    glow: "shadow-[0_0_10px_rgba(59,130,246,0.3)]",
    color: "#3b82f6",
  },
};

// Status badge configuration
export const statusConfig = {
  open: { label: "待处理", color: "text-red-400", dot: "bg-red-400" },
  acknowledged: { label: "已确认", color: "text-yellow-400", dot: "bg-yellow-400" },
  resolved: { label: "已解决", color: "text-green-400", dot: "bg-green-400" },
  ignored: { label: "已忽略", color: "text-gray-400", dot: "bg-gray-400" },
};

// Metric card color configuration
export const metricColorConfig = {
  accent: {
    text: "text-[#00ffd0]",
    bg: "bg-[#00ffd0]/10",
    border: "border-[#00ffd0]/30",
    glow: "shadow-[0_0_20px_rgba(0,255,208,0.15)]",
  },
  success: {
    text: "text-green-400",
    bg: "bg-green-400/10",
    border: "border-green-400/30",
    glow: "shadow-[0_0_20px_rgba(74,222,128,0.15)]",
  },
  warning: {
    text: "text-yellow-400",
    bg: "bg-yellow-400/10",
    border: "border-yellow-400/30",
    glow: "shadow-[0_0_20px_rgba(250,204,21,0.15)]",
  },
  danger: {
    text: "text-red-400",
    bg: "bg-red-400/10",
    border: "border-red-400/30",
    glow: "shadow-[0_0_20px_rgba(248,113,113,0.15)]",
  },
};
