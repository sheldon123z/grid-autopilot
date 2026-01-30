/**
 * MetricCard Component for Consistency Checker
 * Displays a metric with icon, value, and optional trend indicator
 */

import type { ElementType } from "react";
import { memo } from "react";
import { motion } from "framer-motion";
import { TrendingUp } from "lucide-react";
import { itemVariants, metricColorConfig } from "./types";

type MetricColor = "accent" | "success" | "warning" | "danger";

interface MetricCardProps {
  icon: ElementType;
  label: string;
  value: string | number;
  subValue?: string;
  color?: MetricColor;
  trend?: { value: number; positive: boolean };
}

export const MetricCard = memo(function MetricCard({
  icon: Icon,
  label,
  value,
  subValue,
  color = "accent",
  trend,
}: MetricCardProps): JSX.Element {
  const c = metricColorConfig[color];

  return (
    <motion.div
      variants={itemVariants}
      whileHover={{ scale: 1.02, y: -2 }}
      className={`relative p-4 rounded-xl bg-grid-surface/50 border ${c.border} ${c.glow} backdrop-blur-sm overflow-hidden`}
    >
      <div className={`absolute inset-0 ${c.bg} opacity-50`} />

      <div className="relative z-10">
        <div className="flex items-center justify-between mb-3">
          <div className={`p-2 rounded-lg ${c.bg} border ${c.border}`}>
            <Icon className={`w-5 h-5 ${c.text}`} />
          </div>
          {trend && (
            <div className={`flex items-center gap-1 text-xs font-mono ${trend.positive ? "text-green-400" : "text-red-400"}`}>
              <TrendingUp className={`w-3 h-3 ${!trend.positive ? "rotate-180" : ""}`} />
              {trend.value}%
            </div>
          )}
        </div>
        <div className={`text-2xl font-display font-bold ${c.text}`}>{value}</div>
        <div className="text-xs text-grid-muted font-medium mt-1">{label}</div>
        {subValue && <div className="text-xs text-grid-dim mt-0.5">{subValue}</div>}
      </div>
    </motion.div>
  );
});
