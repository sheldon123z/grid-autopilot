// ══════════════════════════════════════════════════════════════════════════════
// SchedulingPanel - Intelligent Task Orchestration Center
// ══════════════════════════════════════════════════════════════════════════════
// Redesigned with:
// - Master-detail layout with expandable detail
// - Full-width Gantt chart option
// - Better task cards with progress indicators
// - Constraint validation as inline badges
// - Shared UI components: PageHeader, StatCard, FilterBar
// ══════════════════════════════════════════════════════════════════════════════

import { useState, useEffect, useMemo, useCallback, useRef } from "react";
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
} from "lucide-react";
import type { SchedulingTask, TaskStatus, RiskLevel } from "../../types";
import { useLocale } from "../../hooks/useLocale";
import { PageHeader } from "../../components/ui/PageHeader";
import { FilterChip, FilterChipGroup } from "../../components/ui/FilterBar";
import { StatCard, StatGrid } from "../../components/ui/StatCard";
import { useAgentExecution } from "../../hooks/useAgentExecution";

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

const statusConfig: Record<TaskStatus, { color: string; label: string; badge: string }> = {
  pending: { color: "#788ca5", label: "待处理", badge: "badge-muted" },
  running: { color: "#00f0ff", label: "执行中", badge: "badge-accent" },
  completed: { color: "#00ff91", label: "已完成", badge: "badge-success" },
  failed: { color: "#ff375a", label: "失败", badge: "badge-danger" },
  awaiting_approval: { color: "#ffc800", label: "待审批", badge: "badge-warning" },
  cancelled: { color: "#788ca5", label: "已取消", badge: "badge-muted" },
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
// Gantt Chart Component
// ══════════════════════════════════════════════════════════════════════════════

function GanttChart({ tasks }: { tasks: SchedulingTask[] }) {
  const now = new Date();
  const startDate = new Date(now.getTime() - 7 * 24 * 60 * 60 * 1000);
  const endDate = new Date(now.getTime() + 14 * 24 * 60 * 60 * 1000);
  const totalDays = Math.ceil((endDate.getTime() - startDate.getTime()) / (24 * 60 * 60 * 1000));

  const dates: Date[] = [];
  for (let i = 0; i < totalDays; i++) {
    dates.push(new Date(startDate.getTime() + i * 24 * 60 * 60 * 1000));
  }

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

  const getBarColor = (status: TaskStatus) => {
    switch (status) {
      case "running": return "bg-isdp-primary";
      case "completed": return "bg-grid-success";
      case "failed": return "bg-grid-danger";
      case "awaiting_approval": return "bg-grid-warning";
      default: return "bg-grid-muted";
    }
  };

  return (
    <div className="w-full overflow-x-auto bg-grid-surface/30 rounded-xl p-4 border border-grid-border/40">
      {/* Header with dates */}
      <div className="flex border-b border-grid-border/30 mb-3">
        <div className="w-48 shrink-0 px-3 py-2 text-xs font-semibold text-grid-muted uppercase tracking-wider">任务</div>
        <div className="flex-1 flex">
          {dates.map((date, i) => {
            const isToday = date.toDateString() === now.toDateString();
            return (
              <div
                key={i}
                className={`flex-1 min-w-[28px] px-1 py-2 text-center text-xs font-mono transition-colors ${
                  isToday ? "text-isdp-primary bg-isdp-primary/5 font-bold" : "text-grid-dim"
                }`}
              >
                {date.getDate()}
              </div>
            );
          })}
        </div>
      </div>

      {/* Task rows */}
      <div className="space-y-2">
        {tasks.map((task) => {
          const barStyle = getTaskBarStyle(task);
          return (
            <div key={task.id} className="flex items-center h-10">
              <div className="w-48 shrink-0 px-3 text-sm text-grid-text truncate font-medium">
                {task.name}
              </div>
              <div className="flex-1 relative h-7 bg-grid-panel/40 rounded-lg border border-grid-border/30">
                {/* Today marker */}
                <div
                  className="absolute top-0 bottom-0 w-px bg-isdp-primary/50 z-10"
                  style={{ left: `${((now.getTime() - startDate.getTime()) / (endDate.getTime() - startDate.getTime())) * 100}%` }}
                />
                {/* Task bar */}
                {barStyle && (
                  <div
                    className={`absolute top-1 bottom-1 rounded-md ${getBarColor(task.status)} opacity-90 hover:opacity-100 transition-all cursor-pointer shadow-sm`}
                    style={barStyle}
                    title={`${task.name} - ${task.estimatedDuration}min`}
                  >
                    <span className="absolute inset-0 flex items-center justify-center text-xs text-white font-semibold truncate px-2">
                      {task.estimatedDuration}min
                    </span>
                  </div>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </div>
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

  useEffect(() => {
    loadTasks();
  }, []);

  useEffect(() => {
    setCurrentPage(1);
  }, [statusFilter, searchTerm]);

  const loadTasks = async () => {
    setLoading(true);
    await new Promise((r) => setTimeout(r, 500));
    setTasks(mockTasks);
    setLoading(false);
  };

  // Handle task execution via agent
  const handleExecuteTask = useCallback(async (task: SchedulingTask) => {
    // Generate execution prompt from task
    const executionPrompt = `执行调度任务: ${task.name}
    任务ID: ${task.id}
    描述: ${task.description}
    受影响设备: ${task.affectedEquipment.join(", ")}
    预计时长: ${task.estimatedDuration}分钟`;

    // Start execution with a mock session ID
    await executeAgent(`session-${task.id}`, executionPrompt);

    // Update task status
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

  return (
    <div className="min-h-screen p-6 space-y-6 animate-fade-in">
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
            <button className="btn-primary flex items-center gap-2">
              <span>➕</span>
              <span>新建任务</span>
            </button>
          </div>
        }
      />

      {/* Summary Stats */}
      <StatGrid columns={4}>
        <StatCard
          icon={<Calendar className="w-5 h-5" />}
          label="任务总数"
          value={summary.total}
          variant="default"
        />
        <StatCard
          icon={<Play className="w-5 h-5" />}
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
      <div className="panel rounded-xl p-4 animate-slide-up animation-delay-100">
        <div className="flex items-center gap-4">
          <div className="relative flex-1">
            <input
              type="text"
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              placeholder="搜索任务名称或编号..."
              className="input w-full pl-11"
            />
            <span className="absolute left-4 top-1/2 -translate-y-1/2 text-isdp-primary">🔍</span>
          </div>
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="input w-48"
          >
            <option value="all">全部状态</option>
            <option value="pending">待处理</option>
            <option value="running">执行中</option>
            <option value="completed">已完成</option>
            <option value="awaiting_approval">待审批</option>
          </select>
        </div>
      </div>

      {/* Full-width Gantt Chart View */}
      {showGantt && (
        <div className="animate-slide-up animation-delay-150">
          <GanttChart tasks={filteredTasks} />
        </div>
      )}

      {/* Main content - Master-detail layout */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Task list - Master */}
        <div className={`${selectedTask ? "lg:col-span-2" : "lg:col-span-3"} transition-all`}>
          <div className="panel animate-slide-up animation-delay-100">
            <div className="p-5 border-b border-grid-border/30">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <div className="w-2 h-2 rounded-full bg-isdp-primary animate-pulse" />
                  <h3 className="text-base font-display font-bold text-grid-text">
                    任务队列
                  </h3>
                </div>
                <span className="px-3 py-1 rounded-full bg-isdp-primary/10 border border-isdp-primary/20 text-isdp-primary text-sm font-semibold">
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
                paginatedTasks.map((task) => (
                  <TaskCard
                    key={task.id}
                    task={task}
                    selected={selectedTask?.id === task.id}
                    onClick={() => setSelectedTask(selectedTask?.id === task.id ? null : task)}
                  />
                ))
              )}
            </div>

            {/* Pagination */}
            {totalPages > 1 && (
              <div className="p-4 border-t border-grid-border/30 flex items-center justify-between">
                <div className="text-xs text-grid-muted font-mono">
                  第 {currentPage} / {totalPages} 页 (共 {filteredTasks.length} 项)
                </div>
                <div className="flex items-center gap-1">
                  <button
                    onClick={() => setCurrentPage((p) => Math.max(1, p - 1))}
                    disabled={currentPage === 1}
                    className="p-2 rounded-lg hover:bg-grid-panel/50 disabled:opacity-30 disabled:cursor-not-allowed transition-colors"
                  >
                    <ChevronLeft className="w-4 h-4 text-grid-muted" />
                  </button>
                  {Array.from({ length: totalPages }, (_, i) => i + 1).map((page) => (
                    <button
                      key={page}
                      onClick={() => setCurrentPage(page)}
                      className={`w-9 h-9 rounded-lg text-sm font-mono transition-all ${
                        currentPage === page
                          ? "bg-isdp-primary text-white shadow-lg shadow-isdp-primary/30"
                          : "hover:bg-grid-panel/50 text-grid-muted"
                      }`}
                    >
                      {page}
                    </button>
                  ))}
                  <button
                    onClick={() => setCurrentPage((p) => Math.min(totalPages, p + 1))}
                    disabled={currentPage === totalPages}
                    className="p-2 rounded-lg hover:bg-grid-panel/50 disabled:opacity-30 disabled:cursor-not-allowed transition-colors"
                  >
                    <ChevronRight className="w-4 h-4 text-grid-muted" />
                  </button>
                </div>
              </div>
            )}
          </div>
        </div>

        {/* Detail panel - Expandable */}
        {selectedTask && (
          <div className="lg:col-span-1 space-y-4 animate-slide-left">
            {/* Task details */}
            <div className="panel p-5 border-l-2 border-l-isdp-primary">
              <div className="flex items-center gap-2 mb-4">
                <Zap className="w-5 h-5 text-isdp-primary" />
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

                {/* Progress indicator */}
                {selectedTask.status === "running" && (
                  <div className="p-3 rounded-lg bg-isdp-primary/5 border border-isdp-primary/20">
                    <div className="flex items-center justify-between mb-2 text-xs">
                      <span className="text-grid-muted">执行进度</span>
                      <span className="text-isdp-primary font-semibold">45%</span>
                    </div>
                    <div className="h-2 bg-grid-border/30 rounded-full overflow-hidden">
                      <div className="h-full bg-isdp-primary rounded-full animate-pulse" style={{ width: "45%" }} />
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
                    <span className="text-sm font-bold text-isdp-primary">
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
                  <div className="p-3 rounded-lg bg-isdp-primary/10 border border-isdp-primary/30 mb-4">
                    <div className="flex items-center gap-2 mb-2">
                      <Loader2 className="w-4 h-4 text-isdp-primary animate-spin" />
                      <span className="text-sm font-medium text-isdp-primary">
                        {executionStatus === "planning" ? "规划中..." : "执行中..."}
                      </span>
                    </div>
                    {executionProgress && (
                      <div className="space-y-1">
                        <div className="flex justify-between text-xs">
                          <span className="text-grid-muted">{executionProgress.stepTitle}</span>
                          <span className="text-isdp-primary font-semibold">
                            {executionProgress.percentage}%
                          </span>
                        </div>
                        <div className="h-1.5 bg-grid-border/30 rounded-full overflow-hidden">
                          <div
                            className="h-full bg-isdp-primary rounded-full transition-all duration-300"
                            style={{ width: `${executionProgress.percentage}%` }}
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
                  <button className="btn-secondary btn-sm flex-1">编辑</button>
                  {isExecuting ? (
                    <>
                      {isPaused ? (
                        <button
                          onClick={resumeExecution}
                          className="btn-primary btn-sm flex-1 flex items-center justify-center gap-2"
                        >
                          <Play className="w-4 h-4" />
                          继续
                        </button>
                      ) : (
                        <button
                          onClick={pauseExecution}
                          className="btn-secondary btn-sm flex-1 flex items-center justify-center gap-2"
                        >
                          <Pause className="w-4 h-4" />
                          暂停
                        </button>
                      )}
                      <button
                        onClick={() => {
                          cancelExecution();
                          resetExecution();
                        }}
                        className="btn-secondary btn-sm px-3 text-red-400 border-red-400/30 hover:bg-red-500/10"
                      >
                        <Square className="w-4 h-4" />
                      </button>
                    </>
                  ) : (
                    <button
                      onClick={() => selectedTask && handleExecuteTask(selectedTask)}
                      className="btn-primary btn-sm flex-1 flex items-center justify-center gap-2"
                      disabled={selectedTask?.status === "completed"}
                    >
                      <Play className="w-4 h-4" />
                      执行
                    </button>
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
                    <div
                      key={c.id}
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
                    </div>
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
                <Clock className="w-5 h-5 text-isdp-primary" />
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
                    // Update task steps in state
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
                <button className="btn-secondary btn-sm flex-1">咨询建议</button>
                <button className="btn-primary btn-sm flex-1 bg-purple-500/20 border-purple-500/30 hover:bg-purple-500/30 text-purple-300">
                  应用方案
                </button>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

// ══════════════════════════════════════════════════════════════════════════════
// Sub-components
// ══════════════════════════════════════════════════════════════════════════════

function TaskCard({
  task,
  selected,
  onClick,
}: {
  task: SchedulingTask;
  selected: boolean;
  onClick: () => void;
}) {
  const status = statusConfig[task.status];
  const priority = priorityLabels[task.priority] || { color: "#788ca5", label: "Unknown" };

  return (
    <div
      onClick={onClick}
      className={`p-4 rounded-xl border cursor-pointer transition-all duration-200 hover:shadow-lg ${
        selected
          ? "bg-isdp-primary/10 border-isdp-primary/40 shadow-lg shadow-isdp-primary/10"
          : "bg-grid-surface/40 border-grid-border/30 hover:border-isdp-primary/30"
      }`}
    >
      <div className="flex items-start justify-between mb-3">
        <div className="flex-1">
          <div className="text-xs font-mono text-grid-dim mb-1">{task.id}</div>
          <div className="font-semibold text-grid-text text-sm">{task.name}</div>
        </div>
        <div
          className="w-2 h-2 rounded-full shrink-0"
          style={{ backgroundColor: priority?.color, boxShadow: `0 0 8px ${priority?.color}` }}
        />
      </div>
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
    </div>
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
    <div className={`flex items-center justify-between p-3 rounded-lg border ${colorClass}`}>
      <span className="text-sm text-grid-text">{label}</span>
      <span className="font-bold text-base">{icon}</span>
    </div>
  );
}

// ══════════════════════════════════════════════════════════════════════════════
// Time Constraint Visualizer Component
// ══════════════════════════════════════════════════════════════════════════════

function TimeConstraintVisualizer({ task }: { task: SchedulingTask }) {
  // Generate mock time windows based on task data
  // In production, these would come from the backend
  const now = new Date();
  const scheduledTime = task.scheduledAt ? new Date(task.scheduledAt) : now;

  // Define the 24-hour window
  const hours = Array.from({ length: 24 }, (_, i) => i);

  // Mock allowed time windows (green = allowed, red = blocked)
  const timeWindows = useMemo(() => {
    // Simulated maintenance windows and peak hours
    return hours.map((hour) => {
      // Peak hours (9-12, 18-21) - higher load, not recommended
      if ((hour >= 9 && hour < 12) || (hour >= 18 && hour < 21)) {
        return { hour, status: "warning" as const, label: "高负荷" };
      }
      // Night maintenance window (22-06) - recommended
      if (hour >= 22 || hour < 6) {
        return { hour, status: "optimal" as const, label: "推荐时段" };
      }
      // Normal hours
      return { hour, status: "normal" as const, label: "可执行" };
    });
  }, [hours]);

  // Calculate task position on timeline
  const taskStartHour = scheduledTime.getHours();
  const taskDurationHours = Math.ceil(task.estimatedDuration / 60);

  return (
    <div className="space-y-4">
      {/* Timeline Header */}
      <div className="flex items-center justify-between text-xs text-grid-muted">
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
        <div
          className="absolute top-0 bottom-0 w-0.5 bg-isdp-primary z-10"
          style={{ left: `${(now.getHours() / 24) * 100}%` }}
          title="当前时间"
        />

        {/* Scheduled task bar */}
        <div
          className="absolute top-1 bottom-1 rounded bg-isdp-primary/80 border border-isdp-primary flex items-center justify-center cursor-pointer hover:bg-isdp-primary transition-colors z-20"
          style={{
            left: `${(taskStartHour / 24) * 100}%`,
            width: `${Math.max((taskDurationHours / 24) * 100, 4)}%`,
          }}
          title={`${task.name}: ${taskStartHour}:00 - ${(taskStartHour + taskDurationHours) % 24}:00`}
        >
          <span className="text-2xs text-white font-semibold truncate px-1">
            {task.estimatedDuration}min
          </span>
        </div>
      </div>

      {/* Legend */}
      <div className="flex flex-wrap gap-3 text-xs">
        <div className="flex items-center gap-1.5">
          <div className="w-3 h-3 rounded bg-green-500/40 border border-green-500/60" />
          <span className="text-grid-muted">推荐时段</span>
        </div>
        <div className="flex items-center gap-1.5">
          <div className="w-3 h-3 rounded bg-yellow-500/30 border border-yellow-500/50" />
          <span className="text-grid-muted">高负荷</span>
        </div>
        <div className="flex items-center gap-1.5">
          <div className="w-3 h-3 rounded bg-isdp-primary border border-isdp-primary" />
          <span className="text-grid-muted">计划任务</span>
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
  const [steps, setSteps] = useState<ExtendedStep[]>([]);
  const [draggedStep, setDraggedStep] = useState<string | null>(null);
  const [dragOverStep, setDragOverStep] = useState<string | null>(null);
  const [editingDependency, setEditingDependency] = useState<string | null>(null);
  const containerRef = useRef<HTMLDivElement>(null);

  // Initialize steps from task
  useEffect(() => {
    if (task.steps && task.steps.length > 0) {
      setSteps(task.steps as ExtendedStep[]);
    }
  }, [task.steps]);

  // Get step status color
  const getStepStatusColor = (status: string) => {
    switch (status) {
      case "completed":
        return "bg-green-500/20 border-green-500/40 text-green-400";
      case "running":
        return "bg-isdp-primary/20 border-isdp-primary/40 text-isdp-primary";
      case "failed":
        return "bg-red-500/20 border-red-500/40 text-red-400";
      default:
        return "bg-grid-surface/40 border-grid-border/40 text-grid-muted";
    }
  };

  // Handle drag start
  const handleDragStart = (e: React.DragEvent, stepId: string) => {
    setDraggedStep(stepId);
    e.dataTransfer.effectAllowed = "move";
    e.dataTransfer.setData("text/plain", stepId);
  };

  // Handle drag over
  const handleDragOver = (e: React.DragEvent, stepId: string) => {
    e.preventDefault();
    if (stepId !== draggedStep) {
      setDragOverStep(stepId);
    }
  };

  // Handle drag leave
  const handleDragLeave = () => {
    setDragOverStep(null);
  };

  // Handle drop - reorder steps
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

    // Remove dragged item and insert at target position
    const [removed] = newSteps.splice(draggedIndex, 1);
    newSteps.splice(targetIndex, 0, removed);

    // Update order numbers
    const reorderedSteps = newSteps.map((step, idx) => ({
      ...step,
      order: idx + 1,
    }));

    setSteps(reorderedSteps);
    onStepsChange?.(reorderedSteps);
    setDraggedStep(null);
    setDragOverStep(null);
  };

  // Handle drag end
  const handleDragEnd = () => {
    setDraggedStep(null);
    setDragOverStep(null);
  };

  // Toggle dependency between steps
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

  // Calculate SVG path for dependency arrows
  const getDependencyPaths = () => {
    if (!containerRef.current) return [];

    const paths: { from: string; to: string; path: string }[] = [];

    steps.forEach((step) => {
      if (step.dependsOn && step.dependsOn.length > 0) {
        step.dependsOn.forEach((depId) => {
          const fromIndex = steps.findIndex((s) => s.id === depId);
          const toIndex = steps.findIndex((s) => s.id === step.id);

          if (fromIndex !== -1 && toIndex !== -1) {
            // Calculate path based on indices
            const startY = fromIndex * 56 + 28; // center of row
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
  };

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
          <span>拖拽调整顺序</span>
        </div>
        <div className="flex items-center gap-1 text-xs text-grid-dim">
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
          {getDependencyPaths().map((dep, idx) => (
            <g key={idx}>
              <path
                d={dep.path}
                fill="none"
                stroke="rgba(100, 140, 255, 0.4)"
                strokeWidth="2"
                strokeDasharray="4 2"
              />
              {/* Arrowhead */}
              <circle
                cx="24"
                cy={steps.findIndex((s) => s.id === dep.to) * 56 + 28}
                r="3"
                fill="rgba(100, 140, 255, 0.6)"
              />
            </g>
          ))}
        </svg>

        {/* Steps list */}
        <div className="space-y-2 pl-8">
          {steps.map((step) => (
            <div
              key={step.id}
              draggable
              onDragStart={(e) => handleDragStart(e, step.id)}
              onDragOver={(e) => handleDragOver(e, step.id)}
              onDragLeave={handleDragLeave}
              onDrop={(e) => handleDrop(e, step.id)}
              onDragEnd={handleDragEnd}
              className={`group flex items-center gap-3 p-3 rounded-lg border transition-all cursor-move ${
                getStepStatusColor(step.status)
              } ${
                draggedStep === step.id
                  ? "opacity-50 scale-95"
                  : ""
              } ${
                dragOverStep === step.id
                  ? "ring-2 ring-isdp-primary ring-offset-1 ring-offset-grid-bg"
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
                  <div className="text-2xs text-grid-dim mt-0.5">
                    预计 {step.duration} 分钟
                  </div>
                )}
              </div>

              {/* Dependency indicator */}
              <div className="flex-shrink-0 flex items-center gap-1">
                {step.dependsOn && step.dependsOn.length > 0 && (
                  <span className="text-2xs px-1.5 py-0.5 rounded-full bg-blue-500/10 text-blue-400 border border-blue-500/20">
                    {step.dependsOn.length} 前置
                  </span>
                )}

                {/* Edit dependency button */}
                <button
                  onClick={() =>
                    setEditingDependency(
                      editingDependency === step.id ? null : step.id
                    )
                  }
                  className={`p-1 rounded transition-colors ${
                    editingDependency === step.id
                      ? "bg-isdp-primary/20 text-isdp-primary"
                      : "text-grid-dim hover:text-grid-muted hover:bg-grid-surface/60"
                  }`}
                  title="编辑依赖"
                >
                  <Link2 className="w-3 h-3" />
                </button>
              </div>

              {/* Status indicator */}
              <div className="flex-shrink-0">
                {step.status === "completed" && (
                  <CheckCircle2 className="w-4 h-4 text-green-400" />
                )}
                {step.status === "running" && (
                  <Loader2 className="w-4 h-4 text-isdp-primary animate-spin" />
                )}
                {step.status === "failed" && (
                  <AlertTriangle className="w-4 h-4 text-red-400" />
                )}
              </div>
            </div>
          ))}
        </div>

        {/* Dependency editor dropdown */}
        {editingDependency && (
          <div className="mt-2 p-3 rounded-lg bg-grid-panel border border-grid-border/40">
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
                    <button
                      key={depStep.id}
                      onClick={() => toggleDependency(editingDependency, depStep.id)}
                      className={`w-full flex items-center justify-between p-2 rounded text-xs transition-colors ${
                        hasDep
                          ? "bg-blue-500/10 border border-blue-500/30 text-blue-400"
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
                    </button>
                  );
                })}
            </div>
            {steps.filter((s) => s.id !== editingDependency && s.order < (steps.find((st) => st.id === editingDependency)?.order || 999)).length === 0 && (
              <div className="text-xs text-grid-dim text-center py-2">
                首个步骤无可选前置依赖
              </div>
            )}
          </div>
        )}
      </div>

      {/* Timeline preview */}
      <div className="pt-3 border-t border-grid-border/30">
        <div className="text-xs text-grid-muted mb-2">步骤时间线预览</div>
        <div className="flex items-center gap-1 overflow-x-auto pb-1">
          {steps.map((step, idx) => (
            <div key={step.id} className="flex items-center">
              <div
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
              </div>
              {idx < steps.length - 1 && (
                <ArrowRight className="w-3 h-3 text-grid-dim mx-0.5 flex-shrink-0" />
              )}
            </div>
          ))}
        </div>
        <div className="text-2xs text-grid-dim mt-1">
          总预计时长: {steps.reduce((acc, s) => acc + (s.duration || 0), 0)} 分钟
        </div>
      </div>
    </div>
  );
}
