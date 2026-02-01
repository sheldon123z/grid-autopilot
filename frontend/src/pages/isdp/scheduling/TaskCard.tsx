/**
 * TaskCard - Task list item with progress bar, assignee avatars, and status badges
 */

import { motion } from "framer-motion";
import { Calendar } from "lucide-react";
import type { SchedulingTask } from "../../../types";
import { statusConfig, priorityLabels, type Assignee } from "./types";

interface TaskCardProps {
  task: SchedulingTask;
  selected: boolean;
  onClick: () => void;
  assignees: Assignee[];
}

export function TaskCard({ task, selected, onClick, assignees }: TaskCardProps): JSX.Element {
  const status = statusConfig[task.status];
  const priority = priorityLabels[task.priority] || { color: "#788ca5", label: "Unknown" };

  // Mock progress for running tasks
  const progress = task.status === "running" ? 45 : task.status === "completed" ? 100 : 0;

  return (
    <motion.div
      onClick={onClick}
      whileHover={{ scale: 1.01 }}
      whileTap={{ scale: 0.99 }}
      className={`p-4 rounded-xl border cursor-pointer transition-all duration-200 relative overflow-hidden ${
        selected
          ? "bg-[var(--isdp-color)]/10 border-[var(--isdp-color)]/40 shadow-lg"
          : "bg-grid-surface/40 border-grid-border/30 hover:border-[var(--isdp-color)]/30"
      }`}
      style={selected ? { boxShadow: "0 0 20px rgba(167, 139, 250, 0.1)" } : {}}
    >
      {/* Progress bar at bottom */}
      {progress > 0 && (
        <div className="absolute bottom-0 left-0 right-0 h-1 bg-grid-border/20">
          <motion.div
            initial={{ width: 0 }}
            animate={{ width: `${progress}%` }}
            transition={{ duration: 0.5 }}
            className={`h-full bg-gradient-to-r ${status?.gradient || "from-slate-500 to-slate-600"}`}
            style={{ boxShadow: `0 0 8px ${status?.color}50` }}
          />
        </div>
      )}

      <div className="flex items-start justify-between mb-3">
        <div className="flex-1">
          <div className="text-xs font-mono text-grid-dim mb-1">{task.id}</div>
          <div className="font-semibold text-grid-text text-sm">{task.name}</div>
        </div>
        <motion.div
          animate={task.status === "running" ? { scale: [1, 1.2, 1] } : {}}
          transition={{ duration: 1.5, repeat: Infinity }}
          className="w-2 h-2 rounded-full shrink-0"
          style={{ backgroundColor: priority?.color, boxShadow: `0 0 8px ${priority?.color}` }}
        />
      </div>

      {/* Assignee avatars */}
      {assignees.length > 0 && (
        <div className="flex items-center gap-1 mb-3">
          <div className="flex -space-x-2">
            {assignees.slice(0, 3).map((assignee) => (
              <div
                key={assignee.id}
                className="w-6 h-6 rounded-full bg-gradient-to-br from-[var(--isdp-color)]/80 to-purple-600/80 flex items-center justify-center text-white text-2xs font-bold border-2 border-grid-bg"
                title={`${assignee.name} - ${assignee.role}`}
              >
                {assignee.name.charAt(0)}
              </div>
            ))}
          </div>
          {assignees.length > 3 && <span className="text-2xs text-grid-dim ml-1">+{assignees.length - 3}</span>}
        </div>
      )}

      <div className="flex items-center justify-between gap-3">
        <span className={status?.badge}>{status?.label}</span>
        <span className="text-xs text-grid-muted font-mono flex items-center gap-1">
          <Calendar className="w-3 h-3" />
          {task.scheduledAt ? new Date(task.scheduledAt).toLocaleDateString() : "未计划"}
        </span>
      </div>

      {/* Constraint badges inline */}
      {task.constraints && task.constraints.length > 0 && (
        <div className="flex flex-wrap gap-1 mt-3 pt-3 border-t border-grid-border/20">
          {task.constraints.map((c) => (
            <span
              key={c.id}
              className={`text-xs px-2 py-0.5 rounded-full ${
                c.satisfied
                  ? "bg-green-500/10 text-green-400 border border-green-500/20"
                  : "bg-red-500/10 text-red-400 border border-red-500/20"
              }`}
            >
              {c.satisfied ? "✓" : "✗"} {c.description}
            </span>
          ))}
        </div>
      )}
    </motion.div>
  );
}

// Constraint badge sub-component
interface ConstraintBadgeProps {
  label: string;
  status: "pass" | "fail" | "warning";
}

export function ConstraintBadge({ label, status }: ConstraintBadgeProps): JSX.Element {
  const icon = status === "pass" ? "✓" : status === "warning" ? "⚠" : "✗";
  const colorClass =
    status === "pass"
      ? "bg-green-500/5 border-green-500/20 text-green-400"
      : status === "warning"
        ? "bg-yellow-500/5 border-yellow-500/20 text-yellow-400"
        : "bg-red-500/5 border-red-500/20 text-red-400";

  return (
    <motion.div
      initial={{ opacity: 0, x: -10 }}
      animate={{ opacity: 1, x: 0 }}
      className={`flex items-center justify-between p-3 rounded-lg border ${colorClass}`}
    >
      <span className="text-sm text-grid-text">{label}</span>
      <span className="font-bold text-base">{icon}</span>
    </motion.div>
  );
}
