/**
 * Scheduling Panel Types and Constants
 * Shared type definitions and configuration for scheduling components
 */

import type { TaskStatus, RiskLevel } from "../../../types";

// Extended step interface with dependencies
export interface ExtendedStep {
  id: string;
  order: number;
  action: string;
  target: string;
  status: "pending" | "running" | "completed" | "failed";
  dependsOn?: string[];
  duration?: number;
}

// Assignee data interface
export interface Assignee {
  id: string;
  name: string;
  avatar?: string;
  role: string;
}

// Status configuration type
export interface StatusConfigItem {
  color: string;
  label: string;
  badge: string;
  gradient: string;
}

// Status configuration mapping
export const statusConfig: Record<TaskStatus, StatusConfigItem> = {
  pending: {
    color: "#788ca5",
    label: "待处理",
    badge: "badge-muted",
    gradient: "from-slate-500/80 to-slate-600/80",
  },
  running: {
    color: "#a78bfa",
    label: "执行中",
    badge: "badge-isdp",
    gradient: "from-purple-500/90 to-violet-600/90",
  },
  completed: {
    color: "#00ff91",
    label: "已完成",
    badge: "badge-success",
    gradient: "from-emerald-500/80 to-green-600/80",
  },
  failed: {
    color: "#ff375a",
    label: "失败",
    badge: "badge-danger",
    gradient: "from-red-500/80 to-rose-600/80",
  },
  awaiting_approval: {
    color: "#ffc800",
    label: "待审批",
    badge: "badge-warning",
    gradient: "from-amber-500/80 to-yellow-600/80",
  },
  cancelled: {
    color: "#788ca5",
    label: "已取消",
    badge: "badge-muted",
    gradient: "from-slate-500/60 to-slate-600/60",
  },
};

// Priority labels configuration
export const priorityLabels: Record<number, { color: string; label: string }> = {
  0: { color: "#ff375a", label: "紧急" },
  1: { color: "#ffc800", label: "高" },
  2: { color: "#648cff", label: "中" },
  3: { color: "#788ca5", label: "低" },
};

// Risk level colors
export const riskColors: Record<RiskLevel, string> = {
  critical: "#ff375a",
  high: "#ffc800",
  medium: "#648cff",
  low: "#788ca5",
};
