/**
 * TimeConstraintVisualizer - Timeline visualization for task scheduling constraints
 */

import { useMemo } from "react";
import { motion } from "framer-motion";
import type { SchedulingTask } from "../../../types";

interface TimeConstraintVisualizerProps {
  task: SchedulingTask;
}

export function TimeConstraintVisualizer({ task }: TimeConstraintVisualizerProps): JSX.Element {
  const now = new Date();
  const scheduledTime = task.scheduledAt ? new Date(task.scheduledAt) : now;
  const hours = Array.from({ length: 24 }, (_, i) => i);

  const timeWindows = useMemo(() => {
    return hours.map((hour) => {
      if ((hour >= 9 && hour < 12) || (hour >= 18 && hour < 21)) {
        return { hour, status: "warning" as const, label: "高负荷" };
      }
      if (hour >= 22 || hour < 6) {
        return { hour, status: "optimal" as const, label: "推荐时段" };
      }
      return { hour, status: "normal" as const, label: "可执行" };
    });
  }, [hours]);

  const taskStartHour = scheduledTime.getHours();
  const taskDurationHours = Math.ceil(task.estimatedDuration / 60);

  return (
    <div className="space-y-4">
      {/* Timeline Header */}
      <div className="flex items-center justify-between text-xs text-grid-muted font-mono">
        <span>00:00</span>
        <span>06:00</span>
        <span>12:00</span>
        <span>18:00</span>
        <span>24:00</span>
      </div>

      {/* Timeline Visualization */}
      <div className="relative h-8 bg-grid-surface/40 rounded-lg overflow-hidden border border-grid-border/30">
        {/* Time windows background */}
        {timeWindows.map((tw, idx) => (
          <div
            key={idx}
            className={`absolute top-0 bottom-0 transition-colors ${
              tw.status === "optimal"
                ? "bg-green-500/20"
                : tw.status === "warning"
                  ? "bg-yellow-500/10"
                  : "bg-grid-surface/20"
            }`}
            style={{
              left: `${(tw.hour / 24) * 100}%`,
              width: `${(1 / 24) * 100}%`,
            }}
            title={`${tw.hour}:00 - ${tw.label}`}
          />
        ))}

        {/* Current time indicator */}
        <motion.div
          className="absolute top-0 bottom-0 w-0.5 bg-[var(--isdp-color)] z-10"
          style={{ left: `${(now.getHours() / 24) * 100}%` }}
          title="当前时间"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
        />

        {/* Scheduled task bar */}
        <motion.div
          initial={{ scaleX: 0 }}
          animate={{ scaleX: 1 }}
          transition={{ duration: 0.5 }}
          className="absolute top-1 bottom-1 rounded bg-gradient-to-r from-[var(--isdp-color)]/80 to-purple-500/80 border border-[var(--isdp-color)] flex items-center justify-center cursor-pointer hover:brightness-110 transition-all z-20"
          style={{
            left: `${(taskStartHour / 24) * 100}%`,
            width: `${Math.max((taskDurationHours / 24) * 100, 4)}%`,
            transformOrigin: "left center",
            boxShadow: "0 2px 10px rgba(167, 139, 250, 0.4)",
          }}
          title={`${task.name}: ${taskStartHour}:00 - ${(taskStartHour + taskDurationHours) % 24}:00`}
        >
          <span className="text-2xs text-white font-semibold truncate px-1 drop-shadow">
            {task.estimatedDuration}min
          </span>
        </motion.div>
      </div>

      {/* Legend */}
      <div className="flex flex-wrap gap-3 text-xs">
        <div className="flex items-center gap-1.5">
          <div className="w-3 h-3 rounded bg-green-500/40 border border-green-500/60" />
          <span className="text-grid-muted font-mono">推荐时段</span>
        </div>
        <div className="flex items-center gap-1.5">
          <div className="w-3 h-3 rounded bg-yellow-500/30 border border-yellow-500/50" />
          <span className="text-grid-muted font-mono">高负荷</span>
        </div>
        <div className="flex items-center gap-1.5">
          <div className="w-3 h-3 rounded bg-gradient-to-r from-[var(--isdp-color)] to-purple-500 border border-[var(--isdp-color)]" />
          <span className="text-grid-muted font-mono">计划任务</span>
        </div>
      </div>

      {/* Time constraint details */}
      <div className="space-y-2 pt-2 border-t border-grid-border/30">
        <div className="flex justify-between text-xs">
          <span className="text-grid-muted">计划开始</span>
          <span className="font-mono text-grid-text">
            {scheduledTime.toLocaleTimeString("zh-CN", { hour: "2-digit", minute: "2-digit" })}
          </span>
        </div>
        <div className="flex justify-between text-xs">
          <span className="text-grid-muted">预计结束</span>
          <span className="font-mono text-grid-text">
            {new Date(scheduledTime.getTime() + task.estimatedDuration * 60 * 1000).toLocaleTimeString("zh-CN", {
              hour: "2-digit",
              minute: "2-digit",
            })}
          </span>
        </div>
        <div className="flex justify-between text-xs">
          <span className="text-grid-muted">时间窗口</span>
          <span
            className={`font-semibold ${
              timeWindows[taskStartHour].status === "optimal"
                ? "text-green-400"
                : timeWindows[taskStartHour].status === "warning"
                  ? "text-yellow-400"
                  : "text-grid-text"
            }`}
          >
            {timeWindows[taskStartHour].label}
          </span>
        </div>
      </div>
    </div>
  );
}
