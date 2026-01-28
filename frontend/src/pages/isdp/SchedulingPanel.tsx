// ══════════════════════════════════════════════════════════════════════════════
// SchedulingPanel - Intelligent Task Orchestration Center
// ══════════════════════════════════════════════════════════════════════════════
// Sci-Fi Design System v3.0 - ISDP Platform
// Features:
// - Animated grid background with ISDP purple gradient
// - Enhanced Gantt chart with gradient bars and dependency lines
// - Timeline with zoom controls and weekend highlighting
// - Task cards with avatar lists and gradient progress
// ══════════════════════════════════════════════════════════════════════════════

import { useState, useEffect, useMemo, useCallback, useRef } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  ChevronLeft,
  ChevronRight,
  Calendar,
  Play,
  Pause,
  Square,
  CheckCircle2,
  AlertTriangle,
  Clock,
  Zap,
  BarChart3,
  Bot,
  Loader2,
  GripVertical,
  ArrowRight,
  Link2,
  Unlink,
  ZoomIn,
  ZoomOut,
  Users,
  Target,
  TrendingUp,
} from "lucide-react";
import type { SchedulingTask, TaskStatus, RiskLevel } from "../../types";
import { useLocale } from "../../hooks/useLocale";
import { PageHeader } from "../../components/ui/PageHeader";
import { FilterChip, FilterChipGroup } from "../../components/ui/FilterBar";
import { StatCard, StatGrid } from "../../components/ui/StatCard";
import { useAgentExecution } from "../../hooks/useAgentExecution";
import { AnimatedGrid } from "../../components/effects";
import { useMobile } from "../../hooks/useMobile";

// ══════════════════════════════════════════════════════════════════════════════
// Mock Data
// ══════════════════════════════════════════════════════════════════════════════

// Extended step interface with dependencies
interface ExtendedStep {
  id: string;
  order: number;
  action: string;
  target: string;
  status: "pending" | "running" | "completed" | "failed";
  dependsOn?: string[]; // IDs of steps that must complete before this one
  duration?: number; // Minutes
}

// Mock assignee data
interface Assignee {
  id: string;
  name: string;
  avatar?: string;
  role: string;
}

const mockAssignees: Record<string, Assignee[]> = {
  "TASK-001": [
    { id: "u1", name: "张工", role: "主管" },
    { id: "u2", name: "李工", role: "技术员" },
    { id: "u3", name: "王工", role: "安全员" },
  ],
  "TASK-002": [
    { id: "u4", name: "赵工", role: "调度员" },
    { id: "u5", name: "孙工", role: "运维" },
  ],
  "TASK-003": [
    { id: "u6", name: "周工", role: "保护专工" },
  ],
  "TASK-004": [
    { id: "u7", name: "吴工", role: "测试员" },
    { id: "u8", name: "郑工", role: "验收员" },
  ],
};

const mockTasks: SchedulingTask[] = [
  {
    id: "TASK-001",
    name: "主变压器检修计划",
    description: "东风变电站1号主变压器年度检修",
    status: "pending",
    priority: 1,
    createdAt: "2024-01-20T08:00:00Z",
    scheduledAt: "2024-02-01T06:00:00Z",
    estimatedDuration: 720,
    affectedEquipment: ["T1", "CB1", "BUS1"],
    riskLevel: "high",
    aiConfidence: 0.92,
    requiresApproval: true,
    constraints: [
      { id: "c1", type: "safety", description: "需停电作业", satisfied: true },
      { id: "c2", type: "resource", description: "需专业检修人员", satisfied: true },
    ],
    steps: [
      { id: "s1", order: 1, action: "断开", target: "CB1", status: "pending", dependsOn: [], duration: 15 },
      { id: "s2", order: 2, action: "验电", target: "T1", status: "pending", dependsOn: ["s1"], duration: 10 },
      { id: "s3", order: 3, action: "挂接地线", target: "T1", status: "pending", dependsOn: ["s2"], duration: 20 },
      { id: "s4", order: 4, action: "检修作业", target: "T1", status: "pending", dependsOn: ["s3"], duration: 480 },
      { id: "s5", order: 5, action: "拆接地线", target: "T1", status: "pending", dependsOn: ["s4"], duration: 15 },
      { id: "s6", order: 6, action: "合闸送电", target: "CB1", status: "pending", dependsOn: ["s5"], duration: 10 },
    ] as ExtendedStep[],
  },
  {
    id: "TASK-002",
    name: "线路负荷转供",
    description: "110kV甲线负荷转至乙线运行",
    status: "running",
    priority: 0,
    createdAt: "2024-01-19T14:00:00Z",
    scheduledAt: "2024-01-22T10:00:00Z",
    estimatedDuration: 120,
    affectedEquipment: ["L1", "L2", "CB3"],
    riskLevel: "critical",
    aiConfidence: 0.88,
    requiresApproval: true,
    constraints: [],
    steps: [],
  },
  {
    id: "TASK-003",
    name: "保护定值整定",
    description: "更新220kV母线保护定值",
    status: "completed",
    priority: 2,
    createdAt: "2024-01-18T09:00:00Z",
    scheduledAt: "2024-01-19T08:00:00Z",
    estimatedDuration: 120,
    affectedEquipment: ["PR1"],
    riskLevel: "medium",
    aiConfidence: 0.95,
    requiresApproval: false,
    constraints: [],
    steps: [],
  },
  {
    id: "TASK-004",
    name: "备用电源切换测试",
    description: "验证备用电源自动切换功能",
    status: "awaiting_approval",
    priority: 3,
    createdAt: "2024-01-17T11:00:00Z",
    scheduledAt: "2024-01-25T14:00:00Z",
    estimatedDuration: 120,
    affectedEquipment: ["ATS1"],
    riskLevel: "low",
    aiConfidence: 0.97,
    requiresApproval: true,
    constraints: [],
    steps: [],
  },
];

const statusConfig: Record<TaskStatus, { color: string; label: string; badge: string; gradient: string }> = {
  pending: {
    color: "#788ca5",
    label: "待处理",
    badge: "badge-muted",
    gradient: "from-slate-500/80 to-slate-600/80"
  },
  running: {
    color: "#a78bfa",
    label: "执行中",
    badge: "badge-isdp",
    gradient: "from-purple-500/90 to-violet-600/90"
  },
  completed: {
    color: "#00ff91",
    label: "已完成",
    badge: "badge-success",
    gradient: "from-emerald-500/80 to-green-600/80"
  },
  failed: {
    color: "#ff375a",
    label: "失败",
    badge: "badge-danger",
    gradient: "from-red-500/80 to-rose-600/80"
  },
  awaiting_approval: {
    color: "#ffc800",
    label: "待审批",
    badge: "badge-warning",
    gradient: "from-amber-500/80 to-yellow-600/80"
  },
  cancelled: {
    color: "#788ca5",
    label: "已取消",
    badge: "badge-muted",
    gradient: "from-slate-500/60 to-slate-600/60"
  },
};

const priorityLabels: Record<number, { color: string; label: string }> = {
  0: { color: "#ff375a", label: "紧急" },
  1: { color: "#ffc800", label: "高" },
  2: { color: "#648cff", label: "中" },
  3: { color: "#788ca5", label: "低" },
};

const riskColors: Record<RiskLevel, string> = {
  critical: "#ff375a",
  high: "#ffc800",
  medium: "#648cff",
  low: "#788ca5",
};

// ══════════════════════════════════════════════════════════════════════════════
// Enhanced Gantt Chart Component
// ══════════════════════════════════════════════════════════════════════════════

interface GanttChartProps {
  tasks: SchedulingTask[];
  zoomLevel: number;
  onZoomIn: () => void;
  onZoomOut: () => void;
}

function GanttChart({ tasks, zoomLevel, onZoomIn, onZoomOut }: GanttChartProps) {
  const now = new Date();
  const daysRange = Math.round(21 / zoomLevel);
  const startDate = new Date(now.getTime() - (daysRange / 3) * 24 * 60 * 60 * 1000);
  const endDate = new Date(now.getTime() + (daysRange * 2 / 3) * 24 * 60 * 60 * 1000);
  const totalDays = Math.ceil((endDate.getTime() - startDate.getTime()) / (24 * 60 * 60 * 1000));

  const dates: Date[] = [];
  for (let i = 0; i < totalDays; i++) {
    dates.push(new Date(startDate.getTime() + i * 24 * 60 * 60 * 1000));
  }

  const isWeekend = (date: Date) => {
    const day = date.getDay();
    return day === 0 || day === 6;
  };

  const getTaskBarStyle = (task: SchedulingTask) => {
    if (!task.scheduledAt) return null;

    const taskStart = new Date(task.scheduledAt);
    const taskEnd = new Date(taskStart.getTime() + task.estimatedDuration * 60 * 1000);

    const startOffset = Math.max(0, (taskStart.getTime() - startDate.getTime()) / (24 * 60 * 60 * 1000));
    const duration = (taskEnd.getTime() - taskStart.getTime()) / (24 * 60 * 60 * 1000);

    const left = (startOffset / totalDays) * 100;
    const width = Math.min((duration / totalDays) * 100, 100 - left);

    return { left: `${left}%`, width: `${Math.max(width, 2)}%` };
  };

  const getBarGradient = (status: TaskStatus) => {
    return statusConfig[status]?.gradient || "from-slate-500/80 to-slate-600/80";
  };

  // Calculate dependency lines
  const getDependencyLines = () => {
    const lines: { fromTask: string; toTask: string; fromEnd: number; toStart: number }[] = [];

    // For demo, create some mock dependencies between tasks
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
  };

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
          <svg className="absolute inset-0 w-full h-full pointer-events-none" style={{ left: '13rem' }}>
            <defs>
              <marker
                id="arrowhead"
                markerWidth="6"
                markerHeight="6"
                refX="6"
                refY="3"
                orient="auto"
              >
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
                      boxShadow: `0 0 8px ${statusConfig[task.status]?.color}50`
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
                      background: 'linear-gradient(180deg, #ff375a 0%, #ff375a 100%)',
                      boxShadow: '0 0 8px rgba(255, 55, 90, 0.6), 0 0 16px rgba(255, 55, 90, 0.3)'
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
                        transformOrigin: 'left center',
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
          <div className="w-4 h-0.5 bg-red-400 rounded" style={{ boxShadow: '0 0 6px rgba(255, 55, 90, 0.6)' }} />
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

// ══════════════════════════════════════════════════════════════════════════════
// Main Component
// ══════════════════════════════════════════════════════════════════════════════

const ITEMS_PER_PAGE = 5;

export function SchedulingPanel() {
  const { t: _t } = useLocale();

  const [tasks, setTasks] = useState<SchedulingTask[]>([]);
  const [loading, setLoading] = useState(true);
  const [selectedTask, setSelectedTask] = useState<SchedulingTask | null>(null);
  const [statusFilter, setStatusFilter] = useState<string>("all");
  const [searchTerm, setSearchTerm] = useState("");
  const [showGantt, setShowGantt] = useState(false);
  const [currentPage, setCurrentPage] = useState(1);
  const [zoomLevel, setZoomLevel] = useState(1);

  // Agent execution hook for task automation
  const {
    status: executionStatus,
    progress: executionProgress,
    isExecuting,
    isPaused,
    error: executionError,
    execute: executeAgent,
    pause: pauseExecution,
    resume: resumeExecution,
    cancel: cancelExecution,
    reset: resetExecution,
  } = useAgentExecution();

  // Load tasks on mount
  useEffect(() => {
    let isMounted = true;
    const fetchTasks = async () => {
      await new Promise((r) => setTimeout(r, 500));
      if (isMounted) {
        setTasks(mockTasks);
        setLoading(false);
      }
    };
    fetchTasks();
    return () => {
      isMounted = false;
    };
  }, []);

  // Reset page when filters change - handle during filter setter
  const handleStatusFilterChange = useCallback((value: string) => {
    setStatusFilter(value);
    setCurrentPage(1);
  }, []);

  const handleSearchTermChange = useCallback((value: string) => {
    setSearchTerm(value);
    setCurrentPage(1);
  }, []);

  // Handle task execution via agent
  const handleExecuteTask = useCallback(async (task: SchedulingTask) => {
    const executionPrompt = `执行调度任务: ${task.name}
    任务ID: ${task.id}
    描述: ${task.description}
    受影响设备: ${task.affectedEquipment.join(", ")}
    预计时长: ${task.estimatedDuration}分钟`;

    await executeAgent(`session-${task.id}`, executionPrompt);

    setTasks(prev => prev.map(t =>
      t.id === task.id ? { ...t, status: "running" as TaskStatus } : t
    ));
  }, [executeAgent]);

  const filteredTasks = tasks.filter((task) => {
    const matchesStatus = statusFilter === "all" || task.status === statusFilter;
    const matchesSearch =
      task.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
      task.id.toLowerCase().includes(searchTerm.toLowerCase());
    return matchesStatus && matchesSearch;
  });

  const totalPages = Math.ceil(filteredTasks.length / ITEMS_PER_PAGE);
  const paginatedTasks = useMemo(() => {
    const start = (currentPage - 1) * ITEMS_PER_PAGE;
    return filteredTasks.slice(start, start + ITEMS_PER_PAGE);
  }, [filteredTasks, currentPage]);

  // Summary stats
  const summary = useMemo(() => ({
    total: tasks.length,
    running: tasks.filter(t => t.status === "running").length,
    pending: tasks.filter(t => t.status === "pending").length,
    completed: tasks.filter(t => t.status === "completed").length,
  }), [tasks]);

  const handleZoomIn = useCallback(() => {
    setZoomLevel(prev => Math.min(prev + 0.25, 2));
  }, []);

  const handleZoomOut = useCallback(() => {
    setZoomLevel(prev => Math.max(prev - 0.25, 0.5));
  }, []);

  return (
    <div className="min-h-screen relative overflow-hidden">
      {/* Animated Grid Background with ISDP Purple */}
      <AnimatedGrid
        opacity={0.015}
        color="rgba(167, 139, 250, VAR)"
        animate={true}
        className="z-0"
      />

      {/* ISDP Purple gradient overlay */}
      <div
        className="absolute inset-0 pointer-events-none z-0"
        style={{
          background: `
            radial-gradient(ellipse 80% 50% at 20% 0%, rgba(167, 139, 250, 0.08), transparent 50%),
            radial-gradient(ellipse 60% 40% at 80% 100%, rgba(139, 92, 246, 0.06), transparent 50%)
          `
        }}
      />

      <div className="relative z-10 p-6 space-y-6 animate-fade-in">
        {/* Header */}
        <PageHeader
          icon={<Calendar className="w-6 h-6" />}
          title="计划编排"
          subtitle="智能任务调度与编排中心"
          platform="isdp"
          actions={
            <div className="flex items-center gap-3">
              <FilterChipGroup>
                <FilterChip
                  icon={<BarChart3 className="w-4 h-4" />}
                  label="甘特视图"
                  active={showGantt}
                  onClick={() => setShowGantt(!showGantt)}
                  variant="accent"
                />
              </FilterChipGroup>
              <motion.button
                whileHover={{ scale: 1.02 }}
                whileTap={{ scale: 0.98 }}
                className="btn-primary flex items-center gap-2 bg-gradient-to-r from-[var(--isdp-color)] to-purple-600 border-purple-400/40"
              >
                <span>➕</span>
                <span>新建任务</span>
              </motion.button>
            </div>
          }
        />

        {/* Summary Stats */}
        <StatGrid columns={4}>
          <StatCard
            icon={<Target className="w-5 h-5" />}
            label="任务总数"
            value={summary.total}
            variant="default"
          />
          <StatCard
            icon={<TrendingUp className="w-5 h-5" />}
            label="执行中"
            value={summary.running}
            variant="accent"
          />
          <StatCard
            icon={<Clock className="w-5 h-5" />}
            label="待处理"
            value={summary.pending}
            variant="warning"
          />
          <StatCard
            icon={<CheckCircle2 className="w-5 h-5" />}
            label="已完成"
            value={summary.completed}
            variant="success"
          />
        </StatGrid>

        {/* Filters */}
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.1 }}
          className="panel rounded-xl p-4 border-[var(--isdp-color)]/10"
        >
          <div className="flex items-center gap-4">
            <div className="relative flex-1">
              <input
                type="text"
                value={searchTerm}
                onChange={(e) => handleSearchTermChange(e.target.value)}
                placeholder="搜索任务名称或编号..."
                className="input w-full pl-11 border-[var(--isdp-color)]/20 focus:border-[var(--isdp-color)]/50"
              />
              <span className="absolute left-4 top-1/2 -translate-y-1/2 text-[var(--isdp-color)]">🔍</span>
            </div>
            <select
              value={statusFilter}
              onChange={(e) => handleStatusFilterChange(e.target.value)}
              className="input w-48 border-[var(--isdp-color)]/20 focus:border-[var(--isdp-color)]/50"
            >
              <option value="all">全部状态</option>
              <option value="pending">待处理</option>
              <option value="running">执行中</option>
              <option value="completed">已完成</option>
              <option value="awaiting_approval">待审批</option>
            </select>
          </div>
        </motion.div>

        {/* Full-width Gantt Chart View */}
        <AnimatePresence>
          {showGantt && (
            <motion.div
              initial={{ opacity: 0, height: 0 }}
              animate={{ opacity: 1, height: "auto" }}
              exit={{ opacity: 0, height: 0 }}
              transition={{ duration: 0.3 }}
            >
              <GanttChart
                tasks={filteredTasks}
                zoomLevel={zoomLevel}
                onZoomIn={handleZoomIn}
                onZoomOut={handleZoomOut}
              />
            </motion.div>
          )}
        </AnimatePresence>

        {/* Main content - Master-detail layout */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Task list - Master */}
          <div className={`${selectedTask ? "lg:col-span-2" : "lg:col-span-3"} transition-all`}>
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.15 }}
              className="panel border-[var(--isdp-color)]/10"
            >
              <div className="p-5 border-b border-grid-border/30">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-3">
                    <motion.div
                      animate={{ scale: [1, 1.2, 1] }}
                      transition={{ duration: 2, repeat: Infinity }}
                      className="w-2 h-2 rounded-full bg-[var(--isdp-color)]"
                      style={{ boxShadow: '0 0 8px var(--isdp-color)' }}
                    />
                    <h3 className="text-base font-display font-bold text-grid-text">
                      任务队列
                    </h3>
                  </div>
                  <span className="px-3 py-1 rounded-full bg-[var(--isdp-color)]/10 border border-[var(--isdp-color)]/20 text-[var(--isdp-color)] text-sm font-semibold">
                    {filteredTasks.length}
                  </span>
                </div>
              </div>

              <div className="p-5 space-y-3 max-h-[640px] overflow-y-auto scrollbar-thin">
                {loading ? (
                  <div className="flex items-center justify-center py-16">
                    <div className="power-loading" />
                  </div>
                ) : filteredTasks.length === 0 ? (
                  <div className="text-center py-16 text-grid-dim">
                    <div className="text-4xl mb-3">📭</div>
                    <div className="text-sm">暂无任务</div>
                  </div>
                ) : (
                  <AnimatePresence mode="popLayout">
                    {paginatedTasks.map((task, idx) => (
                      <motion.div
                        key={task.id}
                        initial={{ opacity: 0, y: 20 }}
                        animate={{ opacity: 1, y: 0 }}
                        exit={{ opacity: 0, y: -20 }}
                        transition={{ duration: 0.2, delay: idx * 0.05 }}
                      >
                        <TaskCard
                          task={task}
                          selected={selectedTask?.id === task.id}
                          onClick={() => setSelectedTask(selectedTask?.id === task.id ? null : task)}
                          assignees={mockAssignees[task.id] || []}
                        />
                      </motion.div>
                    ))}
                  </AnimatePresence>
                )}
              </div>

              {/* Pagination */}
              {totalPages > 1 && (
                <div className="p-4 border-t border-grid-border/30 flex items-center justify-between">
                  <div className="text-xs text-grid-muted font-mono">
                    第 {currentPage} / {totalPages} 页 (共 {filteredTasks.length} 项)
                  </div>
                  <div className="flex items-center gap-1">
                    <motion.button
                      whileHover={{ scale: 1.1 }}
                      whileTap={{ scale: 0.9 }}
                      onClick={() => setCurrentPage((p) => Math.max(1, p - 1))}
                      disabled={currentPage === 1}
                      className="p-2 rounded-lg hover:bg-grid-panel/50 disabled:opacity-30 disabled:cursor-not-allowed transition-colors"
                    >
                      <ChevronLeft className="w-4 h-4 text-grid-muted" />
                    </motion.button>
                    {Array.from({ length: totalPages }, (_, i) => i + 1).map((page) => (
                      <motion.button
                        key={page}
                        whileHover={{ scale: 1.05 }}
                        whileTap={{ scale: 0.95 }}
                        onClick={() => setCurrentPage(page)}
                        className={`w-9 h-9 rounded-lg text-sm font-mono transition-all ${
                          currentPage === page
                            ? "bg-gradient-to-r from-[var(--isdp-color)] to-purple-600 text-white shadow-lg"
                            : "hover:bg-grid-panel/50 text-grid-muted"
                        }`}
                        style={currentPage === page ? { boxShadow: '0 4px 16px rgba(167, 139, 250, 0.3)' } : {}}
                      >
                        {page}
                      </motion.button>
                    ))}
                    <motion.button
                      whileHover={{ scale: 1.1 }}
                      whileTap={{ scale: 0.9 }}
                      onClick={() => setCurrentPage((p) => Math.min(totalPages, p + 1))}
                      disabled={currentPage === totalPages}
                      className="p-2 rounded-lg hover:bg-grid-panel/50 disabled:opacity-30 disabled:cursor-not-allowed transition-colors"
                    >
                      <ChevronRight className="w-4 h-4 text-grid-muted" />
                    </motion.button>
                  </div>
                </div>
              )}
            </motion.div>
          </div>

          {/* Detail panel - Expandable */}
          <AnimatePresence>
            {selectedTask && (
              <motion.div
                initial={{ opacity: 0, x: 50 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0, x: 50 }}
                transition={{ duration: 0.3 }}
                className="lg:col-span-1 space-y-4"
              >
                {/* Task details */}
                <div className="panel p-5 border-l-2 border-l-[var(--isdp-color)]">
                  <div className="flex items-center gap-2 mb-4">
                    <Zap className="w-5 h-5 text-[var(--isdp-color)]" />
                    <h3 className="text-sm font-display font-bold text-grid-text">
                      任务详情
                    </h3>
                  </div>
                  <div className="space-y-4">
                    <div>
                      <div className="text-xs font-mono text-grid-dim uppercase tracking-widest mb-1">
                        {selectedTask.id}
                      </div>
                      <div className="text-base font-bold text-grid-text">{selectedTask.name}</div>
                    </div>
                    <p className="text-sm text-grid-muted leading-relaxed">{selectedTask.description}</p>

                    {/* Assignee avatars */}
                    {mockAssignees[selectedTask.id] && mockAssignees[selectedTask.id].length > 0 && (
                      <div className="p-3 rounded-lg bg-[var(--isdp-color)]/5 border border-[var(--isdp-color)]/20">
                        <div className="flex items-center gap-2 mb-2">
                          <Users className="w-4 h-4 text-[var(--isdp-color)]" />
                          <span className="text-xs text-grid-muted">分配人员</span>
                        </div>
                        <div className="flex items-center gap-1">
                          {mockAssignees[selectedTask.id].map((assignee, idx) => (
                            <motion.div
                              key={assignee.id}
                              initial={{ scale: 0 }}
                              animate={{ scale: 1 }}
                              transition={{ delay: idx * 0.1 }}
                              className="relative group"
                              title={`${assignee.name} - ${assignee.role}`}
                            >
                              <div
                                className="w-8 h-8 rounded-full bg-gradient-to-br from-[var(--isdp-color)] to-purple-600 flex items-center justify-center text-white text-xs font-bold border-2 border-grid-bg"
                                style={{ marginLeft: idx > 0 ? '-8px' : '0' }}
                              >
                                {assignee.name.charAt(0)}
                              </div>
                            </motion.div>
                          ))}
                          <span className="text-xs text-grid-muted ml-2">
                            {mockAssignees[selectedTask.id].length} 人
                          </span>
                        </div>
                      </div>
                    )}

                    {/* Progress indicator with gradient */}
                    {selectedTask.status === "running" && (
                      <div className="p-3 rounded-lg bg-[var(--isdp-color)]/5 border border-[var(--isdp-color)]/20">
                        <div className="flex items-center justify-between mb-2 text-xs">
                          <span className="text-grid-muted">执行进度</span>
                          <span className="text-[var(--isdp-color)] font-semibold">45%</span>
                        </div>
                        <div className="h-2 bg-grid-border/30 rounded-full overflow-hidden">
                          <motion.div
                            initial={{ width: 0 }}
                            animate={{ width: "45%" }}
                            transition={{ duration: 1, ease: "easeOut" }}
                            className="h-full rounded-full bg-gradient-to-r from-[var(--isdp-color)] to-purple-400"
                            style={{ boxShadow: '0 0 12px rgba(167, 139, 250, 0.5)' }}
                          />
                        </div>
                      </div>
                    )}

                    <div className="grid grid-cols-2 gap-3">
                      <div className="p-3 rounded-lg bg-grid-surface/40 border border-grid-border/30">
                        <div className="text-xs font-mono text-grid-dim uppercase mb-1">状态</div>
                        <span className={statusConfig[selectedTask.status]?.badge}>
                          {statusConfig[selectedTask.status]?.label}
                        </span>
                      </div>
                      <div className="p-3 rounded-lg bg-grid-surface/40 border border-grid-border/30">
                        <div className="text-xs font-mono text-grid-dim uppercase mb-1">优先级</div>
                        <span
                          className="text-sm font-bold"
                          style={{ color: priorityLabels[selectedTask.priority]?.color }}
                        >
                          {priorityLabels[selectedTask.priority]?.label}
                        </span>
                      </div>
                      <div className="p-3 rounded-lg bg-grid-surface/40 border border-grid-border/30">
                        <div className="text-xs font-mono text-grid-dim uppercase mb-1">风险等级</div>
                        <span
                          className="text-sm font-bold"
                          style={{ color: riskColors[selectedTask.riskLevel] }}
                        >
                          {selectedTask.riskLevel}
                        </span>
                      </div>
                      <div className="p-3 rounded-lg bg-grid-surface/40 border border-grid-border/30">
                        <div className="text-xs font-mono text-grid-dim uppercase mb-1">AI置信度</div>
                        <span className="text-sm font-bold text-[var(--isdp-color)]">
                          {(selectedTask.aiConfidence * 100).toFixed(0)}%
                        </span>
                      </div>
                    </div>
                    <div className="divider" />
                    <div className="text-xs text-grid-muted space-y-2">
                      {selectedTask.scheduledAt && (
                        <div className="flex items-center gap-2">
                          <Calendar className="w-4 h-4" />
                          <span className="font-mono">计划时间:</span>{" "}
                          {new Date(selectedTask.scheduledAt).toLocaleString()}
                        </div>
                      )}
                      <div className="flex items-center gap-2">
                        <Clock className="w-4 h-4" />
                        <span className="font-mono">预计时长:</span> {selectedTask.estimatedDuration} 分钟
                      </div>
                    </div>

                    {/* Execution Status Display */}
                    {isExecuting && selectedTask?.status === "running" && (
                      <div className="p-3 rounded-lg bg-[var(--isdp-color)]/10 border border-[var(--isdp-color)]/30 mb-4">
                        <div className="flex items-center gap-2 mb-2">
                          <Loader2 className="w-4 h-4 text-[var(--isdp-color)] animate-spin" />
                          <span className="text-sm font-medium text-[var(--isdp-color)]">
                            {executionStatus === "planning" ? "规划中..." : "执行中..."}
                          </span>
                        </div>
                        {executionProgress && (
                          <div className="space-y-1">
                            <div className="flex justify-between text-xs">
                              <span className="text-grid-muted">{executionProgress.stepTitle}</span>
                              <span className="text-[var(--isdp-color)] font-semibold">
                                {executionProgress.percentage}%
                              </span>
                            </div>
                            <div className="h-1.5 bg-grid-border/30 rounded-full overflow-hidden">
                              <motion.div
                                className="h-full rounded-full bg-gradient-to-r from-[var(--isdp-color)] to-purple-400"
                                style={{ width: `${executionProgress.percentage}%` }}
                                initial={{ width: 0 }}
                                animate={{ width: `${executionProgress.percentage}%` }}
                              />
                            </div>
                            <div className="text-2xs text-grid-dim text-center">
                              步骤 {executionProgress.currentStep} / {executionProgress.totalSteps}
                            </div>
                          </div>
                        )}
                      </div>
                    )}

                    {/* Execution Error Display */}
                    {executionError && (
                      <div className="p-3 rounded-lg bg-red-500/10 border border-red-500/30 mb-4">
                        <div className="flex items-center gap-2">
                          <AlertTriangle className="w-4 h-4 text-red-400" />
                          <span className="text-sm text-red-400">{executionError.message}</span>
                        </div>
                      </div>
                    )}

                    {/* Control Buttons */}
                    <div className="flex gap-2 pt-2">
                      <motion.button
                        whileHover={{ scale: 1.02 }}
                        whileTap={{ scale: 0.98 }}
                        className="btn-secondary btn-sm flex-1"
                      >
                        编辑
                      </motion.button>
                      {isExecuting ? (
                        <>
                          {isPaused ? (
                            <motion.button
                              whileHover={{ scale: 1.02 }}
                              whileTap={{ scale: 0.98 }}
                              onClick={resumeExecution}
                              className="btn-primary btn-sm flex-1 flex items-center justify-center gap-2 bg-gradient-to-r from-[var(--isdp-color)] to-purple-600"
                            >
                              <Play className="w-4 h-4" />
                              继续
                            </motion.button>
                          ) : (
                            <motion.button
                              whileHover={{ scale: 1.02 }}
                              whileTap={{ scale: 0.98 }}
                              onClick={pauseExecution}
                              className="btn-secondary btn-sm flex-1 flex items-center justify-center gap-2"
                            >
                              <Pause className="w-4 h-4" />
                              暂停
                            </motion.button>
                          )}
                          <motion.button
                            whileHover={{ scale: 1.05 }}
                            whileTap={{ scale: 0.95 }}
                            onClick={() => {
                              cancelExecution();
                              resetExecution();
                            }}
                            className="btn-secondary btn-sm px-3 text-red-400 border-red-400/30 hover:bg-red-500/10"
                          >
                            <Square className="w-4 h-4" />
                          </motion.button>
                        </>
                      ) : (
                        <motion.button
                          whileHover={{ scale: 1.02 }}
                          whileTap={{ scale: 0.98 }}
                          onClick={() => selectedTask && handleExecuteTask(selectedTask)}
                          className="btn-primary btn-sm flex-1 flex items-center justify-center gap-2 bg-gradient-to-r from-[var(--isdp-color)] to-purple-600"
                          disabled={selectedTask?.status === "completed"}
                        >
                          <Play className="w-4 h-4" />
                          执行
                        </motion.button>
                      )}
                    </div>
                  </div>
                </div>

                {/* Constraint validation - inline badges */}
                <div className="panel p-5">
                  <div className="flex items-center gap-2 mb-4">
                    <CheckCircle2 className="w-5 h-5 text-green-400" />
                    <h3 className="text-sm font-display font-bold text-grid-text">约束校验</h3>
                  </div>
                  <div className="space-y-2">
                    {selectedTask?.constraints && selectedTask.constraints.length > 0 ? (
                      selectedTask.constraints.map((c) => (
                        <motion.div
                          key={c.id}
                          initial={{ opacity: 0, x: -10 }}
                          animate={{ opacity: 1, x: 0 }}
                          className={`flex items-center gap-2 p-3 rounded-lg border ${
                            c.satisfied
                              ? "bg-green-500/5 border-green-500/20"
                              : "bg-red-500/5 border-red-500/20"
                          }`}
                        >
                          <span className={c.satisfied ? "text-green-400" : "text-red-400"}>
                            {c.satisfied ? "✓" : "✗"}
                          </span>
                          <span className="text-sm text-grid-text flex-1">{c.description}</span>
                        </motion.div>
                      ))
                    ) : (
                      <>
                        <ConstraintBadge label="安全规则" status="pass" />
                        <ConstraintBadge label="资源可用" status="pass" />
                        <ConstraintBadge label="时间窗口" status="pass" />
                      </>
                    )}
                  </div>
                </div>

                {/* Time Constraint Visualization */}
                <div className="panel p-5">
                  <div className="flex items-center gap-2 mb-4">
                    <Clock className="w-5 h-5 text-[var(--isdp-color)]" />
                    <h3 className="text-sm font-display font-bold text-grid-text">时间约束窗口</h3>
                  </div>
                  <TimeConstraintVisualizer task={selectedTask} />
                </div>

                {/* Step Dependency Graph */}
                {selectedTask.steps && selectedTask.steps.length > 0 && (
                  <div className="panel p-5">
                    <div className="flex items-center gap-2 mb-4">
                      <Link2 className="w-5 h-5 text-blue-400" />
                      <h3 className="text-sm font-display font-bold text-grid-text">步骤依赖图</h3>
                    </div>
                    <StepDependencyGraph
                      task={selectedTask}
                      onStepsChange={(newSteps) => {
                        setTasks((prev) =>
                          prev.map((t) =>
                            t.id === selectedTask.id
                              ? { ...t, steps: newSteps }
                              : t
                          )
                        );
                      }}
                    />
                  </div>
                )}

                {/* AI Assistant */}
                <div className="panel p-5 bg-gradient-to-br from-purple-500/5 to-blue-500/5 border border-purple-500/20">
                  <div className="flex items-center gap-2 mb-3">
                    <Bot className="w-5 h-5 text-purple-400" />
                    <h3 className="text-sm font-display font-bold text-grid-text">AI 助手</h3>
                  </div>
                  <div className="bg-grid-bg/60 rounded-lg p-4 mb-3 border border-grid-border/30">
                    <div className="text-sm text-grid-muted leading-relaxed">
                      根据当前电网负荷和维护窗口分析，建议将此任务安排在 2月1日 06:00-18:00 执行。该时段避开了用电高峰，且预留了充足的缓冲时间。
                    </div>
                  </div>
                  <div className="flex gap-2">
                    <motion.button
                      whileHover={{ scale: 1.02 }}
                      whileTap={{ scale: 0.98 }}
                      className="btn-secondary btn-sm flex-1"
                    >
                      咨询建议
                    </motion.button>
                    <motion.button
                      whileHover={{ scale: 1.02 }}
                      whileTap={{ scale: 0.98 }}
                      className="btn-primary btn-sm flex-1 bg-purple-500/20 border-purple-500/30 hover:bg-purple-500/30 text-purple-300"
                    >
                      应用方案
                    </motion.button>
                  </div>
                </div>
              </motion.div>
            )}
          </AnimatePresence>
        </div>
      </div>
    </div>
  );
}

// ══════════════════════════════════════════════════════════════════════════════
// Sub-components
// ══════════════════════════════════════════════════════════════════════════════

interface TaskCardProps {
  task: SchedulingTask;
  selected: boolean;
  onClick: () => void;
  assignees: Assignee[];
}

function TaskCard({ task, selected, onClick, assignees }: TaskCardProps) {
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
      style={selected ? { boxShadow: '0 0 20px rgba(167, 139, 250, 0.1)' } : {}}
    >
      {/* Progress bar at bottom */}
      {progress > 0 && (
        <div className="absolute bottom-0 left-0 right-0 h-1 bg-grid-border/20">
          <motion.div
            initial={{ width: 0 }}
            animate={{ width: `${progress}%` }}
            transition={{ duration: 0.5 }}
            className={`h-full bg-gradient-to-r ${status?.gradient || 'from-slate-500 to-slate-600'}`}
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
          {assignees.length > 3 && (
            <span className="text-2xs text-grid-dim ml-1">+{assignees.length - 3}</span>
          )}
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

function ConstraintBadge({
  label,
  status,
}: {
  label: string;
  status: "pass" | "fail" | "warning";
}) {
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

// ══════════════════════════════════════════════════════════════════════════════
// Time Constraint Visualizer Component
// ══════════════════════════════════════════════════════════════════════════════

function TimeConstraintVisualizer({ task }: { task: SchedulingTask }) {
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
            transformOrigin: 'left center',
            boxShadow: '0 2px 10px rgba(167, 139, 250, 0.4)'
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
            {new Date(scheduledTime.getTime() + task.estimatedDuration * 60 * 1000).toLocaleTimeString(
              "zh-CN",
              { hour: "2-digit", minute: "2-digit" }
            )}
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

// ══════════════════════════════════════════════════════════════════════════════
// Step Dependency Graph Component with Drag-Drop Sorting
// ══════════════════════════════════════════════════════════════════════════════

interface StepDependencyGraphProps {
  task: SchedulingTask;
  onStepsChange?: (steps: ExtendedStep[]) => void;
}

function StepDependencyGraph({ task, onStepsChange }: StepDependencyGraphProps) {
  // Use a key-based reset pattern: store task.id to detect when to reset
  const [taskId, setTaskId] = useState(task.id);
  const [steps, setSteps] = useState<ExtendedStep[]>(
    task.steps && task.steps.length > 0 ? (task.steps as ExtendedStep[]) : []
  );
  const [draggedStep, setDraggedStep] = useState<string | null>(null);
  const [dragOverStep, setDragOverStep] = useState<string | null>(null);
  const [editingDependency, setEditingDependency] = useState<string | null>(null);
  const containerRef = useRef<HTMLDivElement>(null);

  // Reset steps when task changes - using derived state pattern
  if (task.id !== taskId) {
    setTaskId(task.id);
    setSteps(task.steps && task.steps.length > 0 ? (task.steps as ExtendedStep[]) : []);
  }

  const getStepStatusColor = (status: string) => {
    switch (status) {
      case "completed":
        return "bg-green-500/20 border-green-500/40 text-green-400";
      case "running":
        return "bg-[var(--isdp-color)]/20 border-[var(--isdp-color)]/40 text-[var(--isdp-color)]";
      case "failed":
        return "bg-red-500/20 border-red-500/40 text-red-400";
      default:
        return "bg-grid-surface/40 border-grid-border/40 text-grid-muted";
    }
  };

  const handleDragStart = (e: React.DragEvent, stepId: string) => {
    setDraggedStep(stepId);
    e.dataTransfer.effectAllowed = "move";
    e.dataTransfer.setData("text/plain", stepId);
  };

  const handleDragOver = (e: React.DragEvent, stepId: string) => {
    e.preventDefault();
    if (stepId !== draggedStep) {
      setDragOverStep(stepId);
    }
  };

  const handleDragLeave = () => {
    setDragOverStep(null);
  };

  const handleDrop = (e: React.DragEvent, targetStepId: string) => {
    e.preventDefault();
    if (!draggedStep || draggedStep === targetStepId) {
      setDraggedStep(null);
      setDragOverStep(null);
      return;
    }

    const newSteps = [...steps];
    const draggedIndex = newSteps.findIndex((s) => s.id === draggedStep);
    const targetIndex = newSteps.findIndex((s) => s.id === targetStepId);

    if (draggedIndex === -1 || targetIndex === -1) return;

    const [removed] = newSteps.splice(draggedIndex, 1);
    newSteps.splice(targetIndex, 0, removed);

    const reorderedSteps = newSteps.map((step, idx) => ({
      ...step,
      order: idx + 1,
    }));

    setSteps(reorderedSteps);
    onStepsChange?.(reorderedSteps);
    setDraggedStep(null);
    setDragOverStep(null);
  };

  const handleDragEnd = () => {
    setDraggedStep(null);
    setDragOverStep(null);
  };

  const toggleDependency = (stepId: string, dependencyId: string) => {
    const newSteps = steps.map((step) => {
      if (step.id === stepId) {
        const deps = step.dependsOn || [];
        const hasDep = deps.includes(dependencyId);
        return {
          ...step,
          dependsOn: hasDep
            ? deps.filter((d) => d !== dependencyId)
            : [...deps, dependencyId],
        };
      }
      return step;
    });
    setSteps(newSteps);
    onStepsChange?.(newSteps);
    setEditingDependency(null);
  };

  // Calculate dependency paths using useMemo (no ref access during render)
  const dependencyPaths = useMemo(() => {
    const paths: { from: string; to: string; path: string }[] = [];

    steps.forEach((step) => {
      if (step.dependsOn && step.dependsOn.length > 0) {
        step.dependsOn.forEach((depId) => {
          const fromIndex = steps.findIndex((s) => s.id === depId);
          const toIndex = steps.findIndex((s) => s.id === step.id);

          if (fromIndex !== -1 && toIndex !== -1) {
            const startY = fromIndex * 56 + 28;
            const endY = toIndex * 56 + 28;
            const startX = 24;
            const endX = 24;
            const midX = -10;

            paths.push({
              from: depId,
              to: step.id,
              path: `M ${startX} ${startY} C ${midX} ${startY}, ${midX} ${endY}, ${endX} ${endY}`,
            });
          }
        });
      }
    });

    return paths;
  }, [steps]);

  if (!steps || steps.length === 0) {
    return (
      <div className="text-center py-8 text-grid-dim text-sm">
        <div className="text-2xl mb-2">📋</div>
        无步骤数据
      </div>
    );
  }

  return (
    <div className="space-y-3">
      {/* Header with actions */}
      <div className="flex items-center justify-between mb-2">
        <div className="flex items-center gap-2 text-xs text-grid-muted">
          <GripVertical className="w-3 h-3" />
          <span className="font-mono">拖拽调整顺序</span>
        </div>
        <div className="flex items-center gap-1 text-xs text-grid-dim font-mono">
          <span>{steps.length} 步骤</span>
        </div>
      </div>

      {/* Steps list with dependency visualization */}
      <div ref={containerRef} className="relative">
        {/* Dependency arrows SVG overlay */}
        <svg
          className="absolute left-0 top-0 w-8 h-full pointer-events-none overflow-visible"
          style={{ zIndex: 0 }}
        >
          {dependencyPaths.map((dep, idx) => (
            <g key={idx}>
              <motion.path
                d={dep.path}
                fill="none"
                stroke="rgba(167, 139, 250, 0.4)"
                strokeWidth="2"
                strokeDasharray="4 2"
                initial={{ pathLength: 0 }}
                animate={{ pathLength: 1 }}
                transition={{ duration: 0.5 }}
              />
              <motion.circle
                cx="24"
                cy={steps.findIndex((s) => s.id === dep.to) * 56 + 28}
                r="3"
                fill="rgba(167, 139, 250, 0.6)"
                initial={{ scale: 0 }}
                animate={{ scale: 1 }}
                transition={{ delay: 0.3 }}
              />
            </g>
          ))}
        </svg>

        {/* Steps list */}
        <div className="space-y-2 pl-8">
          {steps.map((step, idx) => (
            <motion.div
              key={step.id}
              initial={{ opacity: 0, x: -20 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ delay: idx * 0.05 }}
              draggable
              onDragStart={(e) => handleDragStart(e as unknown as React.DragEvent, step.id)}
              onDragOver={(e) => handleDragOver(e as unknown as React.DragEvent, step.id)}
              onDragLeave={handleDragLeave}
              onDrop={(e) => handleDrop(e as unknown as React.DragEvent, step.id)}
              onDragEnd={handleDragEnd}
              className={`group flex items-center gap-3 p-3 rounded-lg border transition-all cursor-move ${
                getStepStatusColor(step.status)
              } ${
                draggedStep === step.id
                  ? "opacity-50 scale-95"
                  : ""
              } ${
                dragOverStep === step.id
                  ? "ring-2 ring-[var(--isdp-color)] ring-offset-1 ring-offset-grid-bg"
                  : ""
              }`}
            >
              {/* Drag handle */}
              <div className="flex-shrink-0 text-grid-dim group-hover:text-grid-muted transition-colors">
                <GripVertical className="w-4 h-4" />
              </div>

              {/* Order number */}
              <div className="flex-shrink-0 w-6 h-6 rounded-full bg-grid-surface/60 border border-grid-border/40 flex items-center justify-center text-xs font-mono font-bold">
                {step.order}
              </div>

              {/* Step info */}
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2">
                  <span className="text-sm font-medium text-grid-text truncate">
                    {step.action}
                  </span>
                  <span className="text-xs px-1.5 py-0.5 rounded bg-grid-surface/60 text-grid-dim font-mono">
                    {step.target}
                  </span>
                </div>
                {step.duration && (
                  <div className="text-2xs text-grid-dim mt-0.5 font-mono">
                    预计 {step.duration} 分钟
                  </div>
                )}
              </div>

              {/* Dependency indicator */}
              <div className="flex-shrink-0 flex items-center gap-1">
                {step.dependsOn && step.dependsOn.length > 0 && (
                  <span className="text-2xs px-1.5 py-0.5 rounded-full bg-[var(--isdp-color)]/10 text-[var(--isdp-color)] border border-[var(--isdp-color)]/20">
                    {step.dependsOn.length} 前置
                  </span>
                )}

                {/* Edit dependency button */}
                <motion.button
                  whileHover={{ scale: 1.1 }}
                  whileTap={{ scale: 0.9 }}
                  onClick={() =>
                    setEditingDependency(
                      editingDependency === step.id ? null : step.id
                    )
                  }
                  className={`p-1 rounded transition-colors ${
                    editingDependency === step.id
                      ? "bg-[var(--isdp-color)]/20 text-[var(--isdp-color)]"
                      : "text-grid-dim hover:text-grid-muted hover:bg-grid-surface/60"
                  }`}
                  title="编辑依赖"
                >
                  <Link2 className="w-3 h-3" />
                </motion.button>
              </div>

              {/* Status indicator */}
              <div className="flex-shrink-0">
                {step.status === "completed" && (
                  <CheckCircle2 className="w-4 h-4 text-green-400" />
                )}
                {step.status === "running" && (
                  <Loader2 className="w-4 h-4 text-[var(--isdp-color)] animate-spin" />
                )}
                {step.status === "failed" && (
                  <AlertTriangle className="w-4 h-4 text-red-400" />
                )}
              </div>
            </motion.div>
          ))}
        </div>

        {/* Dependency editor dropdown */}
        <AnimatePresence>
          {editingDependency && (
            <motion.div
              initial={{ opacity: 0, y: -10 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -10 }}
              className="mt-2 p-3 rounded-lg bg-grid-panel border border-grid-border/40"
            >
              <div className="text-xs text-grid-muted mb-2 flex items-center gap-2">
                <Link2 className="w-3 h-3" />
                选择前置步骤依赖
              </div>
              <div className="space-y-1">
                {steps
                  .filter((s) => s.id !== editingDependency && s.order < (steps.find((st) => st.id === editingDependency)?.order || 999))
                  .map((depStep) => {
                    const currentStep = steps.find((s) => s.id === editingDependency);
                    const hasDep = currentStep?.dependsOn?.includes(depStep.id);
                    return (
                      <motion.button
                        key={depStep.id}
                        whileHover={{ scale: 1.01 }}
                        whileTap={{ scale: 0.99 }}
                        onClick={() => toggleDependency(editingDependency, depStep.id)}
                        className={`w-full flex items-center justify-between p-2 rounded text-xs transition-colors ${
                          hasDep
                            ? "bg-[var(--isdp-color)]/10 border border-[var(--isdp-color)]/30 text-[var(--isdp-color)]"
                            : "bg-grid-surface/40 border border-grid-border/30 text-grid-muted hover:border-grid-border/60"
                        }`}
                      >
                        <span className="flex items-center gap-2">
                          <span className="font-mono">{depStep.order}.</span>
                          <span>{depStep.action}</span>
                          <span className="text-grid-dim">({depStep.target})</span>
                        </span>
                        {hasDep ? (
                          <Unlink className="w-3 h-3" />
                        ) : (
                          <ArrowRight className="w-3 h-3" />
                        )}
                      </motion.button>
                    );
                  })}
              </div>
              {steps.filter((s) => s.id !== editingDependency && s.order < (steps.find((st) => st.id === editingDependency)?.order || 999)).length === 0 && (
                <div className="text-xs text-grid-dim text-center py-2">
                  首个步骤无可选前置依赖
                </div>
              )}
            </motion.div>
          )}
        </AnimatePresence>
      </div>

      {/* Timeline preview */}
      <div className="pt-3 border-t border-grid-border/30">
        <div className="text-xs text-grid-muted mb-2 font-mono">步骤时间线预览</div>
        <div className="flex items-center gap-1 overflow-x-auto pb-1">
          {steps.map((step, idx) => (
            <div key={step.id} className="flex items-center">
              <motion.div
                initial={{ scale: 0 }}
                animate={{ scale: 1 }}
                transition={{ delay: idx * 0.05 }}
                className={`flex-shrink-0 h-6 rounded flex items-center justify-center text-2xs font-medium px-2 ${
                  getStepStatusColor(step.status)
                }`}
                style={{
                  minWidth: step.duration
                    ? `${Math.max(step.duration / 10, 24)}px`
                    : "24px",
                }}
                title={`${step.action} (${step.duration || "?"}min)`}
              >
                {step.order}
              </motion.div>
              {idx < steps.length - 1 && (
                <ArrowRight className="w-3 h-3 text-grid-dim mx-0.5 flex-shrink-0" />
              )}
            </div>
          ))}
        </div>
        <div className="text-2xs text-grid-dim mt-1 font-mono">
          总预计时长: {steps.reduce((acc, s) => acc + (s.duration || 0), 0)} 分钟
        </div>
      </div>
    </div>
  );
}
