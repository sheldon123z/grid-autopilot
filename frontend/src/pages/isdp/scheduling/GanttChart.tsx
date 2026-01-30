/**
 * GanttChart - Enhanced Gantt chart with zoom controls and dependency lines
 */

import { motion } from "framer-motion";
import { BarChart3, ZoomIn, ZoomOut } from "lucide-react";
import type { SchedulingTask, TaskStatus } from "../../../types";
import { statusConfig } from "./types";

interface GanttChartProps {
  tasks: SchedulingTask[];
  zoomLevel: number;
  onZoomIn: () => void;
  onZoomOut: () => void;
}

export function GanttChart({ tasks, zoomLevel, onZoomIn, onZoomOut }: GanttChartProps): JSX.Element {
  const now = new Date();
  const daysRange = Math.round(21 / zoomLevel);
  const startDate = new Date(now.getTime() - (daysRange / 3) * 24 * 60 * 60 * 1000);
  const endDate = new Date(now.getTime() + ((daysRange * 2) / 3) * 24 * 60 * 60 * 1000);
  const totalDays = Math.ceil((endDate.getTime() - startDate.getTime()) / (24 * 60 * 60 * 1000));

  const dates: Date[] = [];
  for (let i = 0; i < totalDays; i++) {
    dates.push(new Date(startDate.getTime() + i * 24 * 60 * 60 * 1000));
  }

  function isWeekend(date: Date): boolean {
    const day = date.getDay();
    return day === 0 || day === 6;
  }

  function getTaskBarStyle(task: SchedulingTask): { left: string; width: string } | null {
    if (!task.scheduledAt) return null;

    const taskStart = new Date(task.scheduledAt);
    const taskEnd = new Date(taskStart.getTime() + task.estimatedDuration * 60 * 1000);

    const startOffset = Math.max(0, (taskStart.getTime() - startDate.getTime()) / (24 * 60 * 60 * 1000));
    const duration = (taskEnd.getTime() - taskStart.getTime()) / (24 * 60 * 60 * 1000);

    const left = (startOffset / totalDays) * 100;
    const width = Math.min((duration / totalDays) * 100, 100 - left);

    return { left: `${left}%`, width: `${Math.max(width, 2)}%` };
  }

  function getBarGradient(status: TaskStatus): string {
    return statusConfig[status]?.gradient || "from-slate-500/80 to-slate-600/80";
  }

  function getDependencyLines(): { fromTask: string; toTask: string; fromEnd: number; toStart: number }[] {
    const lines: { fromTask: string; toTask: string; fromEnd: number; toStart: number }[] = [];

    if (tasks.length >= 2) {
      const task1 = tasks[0];
      const task2 = tasks[1];
      if (task1.scheduledAt && task2.scheduledAt) {
        const task1End = new Date(task1.scheduledAt).getTime() + task1.estimatedDuration * 60 * 1000;
        const task2Start = new Date(task2.scheduledAt).getTime();

        const fromEnd = ((task1End - startDate.getTime()) / (endDate.getTime() - startDate.getTime())) * 100;
        const toStart = ((task2Start - startDate.getTime()) / (endDate.getTime() - startDate.getTime())) * 100;

        if (fromEnd > 0 && toStart > 0 && fromEnd < 100 && toStart < 100) {
          lines.push({ fromTask: task1.id, toTask: task2.id, fromEnd, toStart });
        }
      }
    }

    return lines;
  }

  const todayPosition = ((now.getTime() - startDate.getTime()) / (endDate.getTime() - startDate.getTime())) * 100;

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.4 }}
      className="w-full overflow-hidden rounded-2xl border border-[var(--isdp-color)]/20 bg-gradient-to-br from-grid-surface/60 to-grid-panel/40 backdrop-blur-lg"
    >
      {/* Header with Zoom Controls */}
      <div className="flex items-center justify-between px-5 py-4 border-b border-grid-border/30">
        <div className="flex items-center gap-3">
          <div className="p-2 rounded-lg bg-[var(--isdp-color)]/10 border border-[var(--isdp-color)]/20">
            <BarChart3 className="w-5 h-5 text-[var(--isdp-color)]" />
          </div>
          <div>
            <h3 className="text-sm font-display font-bold text-grid-text">甘特图视图</h3>
            <p className="text-2xs text-grid-muted font-mono">
              {startDate.toLocaleDateString()} - {endDate.toLocaleDateString()}
            </p>
          </div>
        </div>

        {/* Zoom Controls */}
        <div className="flex items-center gap-2">
          <motion.button
            whileHover={{ scale: 1.05 }}
            whileTap={{ scale: 0.95 }}
            onClick={onZoomOut}
            disabled={zoomLevel <= 0.5}
            className="p-2 rounded-lg bg-grid-panel/60 border border-grid-border/40 text-grid-muted hover:text-grid-text hover:border-[var(--isdp-color)]/40 disabled:opacity-40 disabled:cursor-not-allowed transition-all"
          >
            <ZoomOut className="w-4 h-4" />
          </motion.button>
          <span className="px-3 py-1 rounded-full bg-[var(--isdp-color)]/10 border border-[var(--isdp-color)]/20 text-[var(--isdp-color)] text-xs font-mono font-semibold">
            {Math.round(zoomLevel * 100)}%
          </span>
          <motion.button
            whileHover={{ scale: 1.05 }}
            whileTap={{ scale: 0.95 }}
            onClick={onZoomIn}
            disabled={zoomLevel >= 2}
            className="p-2 rounded-lg bg-grid-panel/60 border border-grid-border/40 text-grid-muted hover:text-grid-text hover:border-[var(--isdp-color)]/40 disabled:opacity-40 disabled:cursor-not-allowed transition-all"
          >
            <ZoomIn className="w-4 h-4" />
          </motion.button>
        </div>
      </div>

      <div className="p-4 overflow-x-auto scrollbar-thin">
        {/* Timeline Header with dates */}
        <div className="flex border-b border-grid-border/30 mb-3">
          <div className="w-52 shrink-0 px-3 py-2 text-xs font-semibold text-grid-muted uppercase tracking-wider">
            任务
          </div>
          <div className="flex-1 flex relative">
            {dates.map((date, i) => {
              const isToday = date.toDateString() === now.toDateString();
              const weekend = isWeekend(date);
              return (
                <div
                  key={i}
                  className={`flex-1 min-w-[32px] px-1 py-2 text-center text-xs font-mono transition-colors relative ${
                    isToday
                      ? "text-red-400 font-bold"
                      : weekend
                        ? "text-[var(--isdp-color)]/60 bg-[var(--isdp-color)]/5"
                        : "text-grid-dim"
                  }`}
                >
                  <span className={isToday ? "relative" : ""}>
                    {date.getDate()}
                    {isToday && (
                      <span className="absolute -bottom-1 left-1/2 -translate-x-1/2 w-1 h-1 rounded-full bg-red-400" />
                    )}
                  </span>
                </div>
              );
            })}
          </div>
        </div>

        {/* Task rows with dependency visualization */}
        <div className="space-y-2 relative">
          {/* SVG overlay for dependency lines */}
          <svg className="absolute inset-0 w-full h-full pointer-events-none" style={{ left: "13rem" }}>
            <defs>
              <marker id="arrowhead" markerWidth="6" markerHeight="6" refX="6" refY="3" orient="auto">
                <path d="M0,0 L0,6 L6,3 z" fill="rgba(167, 139, 250, 0.6)" />
              </marker>
            </defs>
            {getDependencyLines().map((line, idx) => (
              <motion.path
                key={idx}
                d={`M ${line.fromEnd}% 20 Q ${(line.fromEnd + line.toStart) / 2}% 50, ${line.toStart}% 60`}
                fill="none"
                stroke="rgba(167, 139, 250, 0.4)"
                strokeWidth="2"
                strokeDasharray="6 4"
                markerEnd="url(#arrowhead)"
                initial={{ pathLength: 0, opacity: 0 }}
                animate={{ pathLength: 1, opacity: 1 }}
                transition={{ duration: 1, delay: idx * 0.2 }}
              />
            ))}
          </svg>

          {tasks.map((task, taskIdx) => {
            const barStyle = getTaskBarStyle(task);
            return (
              <motion.div
                key={task.id}
                initial={{ opacity: 0, x: -20 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ duration: 0.3, delay: taskIdx * 0.05 }}
                className="flex items-center h-12 group"
              >
                <div className="w-52 shrink-0 px-3 text-sm text-grid-text truncate font-medium flex items-center gap-2">
                  <span
                    className="w-2 h-2 rounded-full shrink-0"
                    style={{
                      backgroundColor: statusConfig[task.status]?.color,
                      boxShadow: `0 0 8px ${statusConfig[task.status]?.color}50`,
                    }}
                  />
                  <span className="truncate">{task.name}</span>
                </div>
                <div className="flex-1 relative h-8 rounded-lg overflow-hidden bg-grid-panel/30 border border-grid-border/20">
                  {/* Weekend background highlights */}
                  {dates.map((date, i) => {
                    if (isWeekend(date)) {
                      return (
                        <div
                          key={i}
                          className="absolute top-0 bottom-0 bg-[var(--isdp-color)]/5"
                          style={{
                            left: `${(i / totalDays) * 100}%`,
                            width: `${(1 / totalDays) * 100}%`,
                          }}
                        />
                      );
                    }
                    return null;
                  })}

                  {/* Today marker - Red line */}
                  <div
                    className="absolute top-0 bottom-0 w-0.5 z-20"
                    style={{
                      left: `${todayPosition}%`,
                      background: "linear-gradient(180deg, #ff375a 0%, #ff375a 100%)",
                      boxShadow: "0 0 8px rgba(255, 55, 90, 0.6), 0 0 16px rgba(255, 55, 90, 0.3)",
                    }}
                  />

                  {/* Task bar with gradient */}
                  {barStyle && (
                    <motion.div
                      initial={{ scaleX: 0, opacity: 0 }}
                      animate={{ scaleX: 1, opacity: 1 }}
                      transition={{ duration: 0.5, delay: taskIdx * 0.1 }}
                      className={`absolute top-1 bottom-1 rounded-md bg-gradient-to-r ${getBarGradient(task.status)} cursor-pointer group-hover:brightness-110 transition-all shadow-lg`}
                      style={{
                        ...barStyle,
                        transformOrigin: "left center",
                        boxShadow: `0 2px 12px ${statusConfig[task.status]?.color}40`,
                      }}
                      title={`${task.name} - ${task.estimatedDuration}min`}
                    >
                      {/* Gradient overlay for shine effect */}
                      <div className="absolute inset-0 rounded-md bg-gradient-to-b from-white/20 to-transparent" />
                      <span className="absolute inset-0 flex items-center justify-center text-xs text-white font-semibold truncate px-2 drop-shadow">
                        {task.estimatedDuration}min
                      </span>
                    </motion.div>
                  )}
                </div>
              </motion.div>
            );
          })}
        </div>
      </div>

      {/* Legend */}
      <div className="px-5 py-3 border-t border-grid-border/30 flex flex-wrap items-center gap-4">
        <div className="flex items-center gap-2 text-xs text-grid-muted">
          <div className="w-4 h-0.5 bg-red-400 rounded" style={{ boxShadow: "0 0 6px rgba(255, 55, 90, 0.6)" }} />
          <span className="font-mono">今日</span>
        </div>
        <div className="flex items-center gap-2 text-xs text-grid-muted">
          <div className="w-4 h-0.5 border-t-2 border-dashed border-[var(--isdp-color)]/40" />
          <span className="font-mono">依赖关系</span>
        </div>
        <div className="flex items-center gap-2 text-xs text-grid-muted">
          <div className="w-4 h-4 rounded bg-[var(--isdp-color)]/10" />
          <span className="font-mono">周末</span>
        </div>
      </div>
    </motion.div>
  );
}
