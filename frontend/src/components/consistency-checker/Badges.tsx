/**
 * Badge Components for Consistency Checker
 * SeverityBadge, TypeBadge, StatusBadge
 */

import { memo } from "react";
import { motion } from "framer-motion";
import { Network, Activity, Database, GitCompare } from "lucide-react";
import type { SeverityLevel, DiscrepancyType, DiscrepancyStatus } from "./types";
import { severityConfig, statusConfig } from "./types";

// Type Badge configuration
const typeConfig = {
  topology_mismatch: { label: "拓扑不一致", icon: Network, color: "text-purple-400" },
  state_mismatch: { label: "状态不一致", icon: Activity, color: "text-cyan-400" },
  missing_entity: { label: "缺失实体", icon: Database, color: "text-amber-400" },
  orphan_relation: { label: "孤立关系", icon: GitCompare, color: "text-emerald-400" },
};

interface SeverityBadgeProps {
  severity: SeverityLevel;
}

export const SeverityBadge = memo(function SeverityBadge({ severity }: SeverityBadgeProps): JSX.Element {
  const c = severityConfig[severity];

  return (
    <motion.span
      initial={{ scale: 0.8, opacity: 0 }}
      animate={{ scale: 1, opacity: 1 }}
      className={`px-2.5 py-0.5 text-xs font-mono font-bold rounded border ${c.bg} ${c.border} ${c.text} ${c.glow}`}
    >
      {c.label}
    </motion.span>
  );
});

interface TypeBadgeProps {
  type: DiscrepancyType;
}

export const TypeBadge = memo(function TypeBadge({ type }: TypeBadgeProps): JSX.Element {
  const c = typeConfig[type];
  const Icon = c.icon;

  return (
    <span className={`inline-flex items-center gap-1.5 px-2 py-0.5 text-xs rounded bg-grid-surface/80 border border-grid-border/50 ${c.color}`}>
      <Icon className="w-3 h-3" />
      {c.label}
    </span>
  );
});

interface StatusBadgeProps {
  status: DiscrepancyStatus;
}

export const StatusBadge = memo(function StatusBadge({ status }: StatusBadgeProps): JSX.Element {
  const c = statusConfig[status];

  return (
    <span className={`inline-flex items-center gap-1.5 text-xs font-medium ${c.color}`}>
      <motion.span
        className={`w-1.5 h-1.5 rounded-full ${c.dot}`}
        animate={status === "open" ? { opacity: [1, 0.3, 1] } : {}}
        transition={{ duration: 1.5, repeat: Infinity }}
      />
      {c.label}
    </span>
  );
});
