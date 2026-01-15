// ══════════════════════════════════════════════════════════════════════════════
// SchedulingPanel - Intelligent Task Orchestration Center
// ══════════════════════════════════════════════════════════════════════════════
// Aesthetic: "Mission Control Dashboard"
// - Task list with priority-based sorting
// - Constraint validation visualization
// - Agent conversation interface
// - Gantt-style timeline view
// ══════════════════════════════════════════════════════════════════════════════

import { useState, useEffect, useMemo } from "react";
import { ChevronLeft, ChevronRight } from "lucide-react";
import type { SchedulingTask, TaskStatus, RiskLevel } from "../../types";

// ══════════════════════════════════════════════════════════════════════════════
// Mock Data
// ══════════════════════════════════════════════════════════════════════════════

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
      { id: "s1", order: 1, action: "断开", target: "CB1", status: "pending" },
      { id: "s2", order: 2, action: "验电", target: "T1", status: "pending" },
    ],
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
  // Calculate date range for the chart
  const now = new Date();
  const startDate = new Date(now.getTime() - 7 * 24 * 60 * 60 * 1000); // 7 days ago
  const endDate = new Date(now.getTime() + 14 * 24 * 60 * 60 * 1000); // 14 days ahead
  const totalDays = Math.ceil((endDate.getTime() - startDate.getTime()) / (24 * 60 * 60 * 1000));

  // Generate date headers
  const dates: Date[] = [];
  for (let i = 0; i < totalDays; i++) {
    dates.push(new Date(startDate.getTime() + i * 24 * 60 * 60 * 1000));
  }

  // Calculate bar position for a task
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
      case "running": return "bg-grid-accent";
      case "completed": return "bg-grid-success";
      case "failed": return "bg-grid-danger";
      case "awaiting_approval": return "bg-grid-warning";
      default: return "bg-grid-muted";
    }
  };

  return (
    <div className="w-full overflow-x-auto">
      {/* Header with dates */}
      <div className="flex border-b border-grid-border/30 mb-2">
        <div className="w-40 shrink-0 px-2 py-1 text-xs font-mono text-grid-dim">Task</div>
        <div className="flex-1 flex">
          {dates.map((date, i) => {
            const isToday = date.toDateString() === now.toDateString();
            return (
              <div
                key={i}
                className={`flex-1 min-w-[24px] px-1 py-1 text-center text-2xs font-mono ${
                  isToday ? "text-grid-accent bg-grid-accent/10" : "text-grid-dim"
                }`}
              >
                {date.getDate()}
              </div>
            );
          })}
        </div>
      </div>

      {/* Task rows */}
      <div className="space-y-1">
        {tasks.map((task) => {
          const barStyle = getTaskBarStyle(task);
          return (
            <div key={task.id} className="flex items-center h-8">
              <div className="w-40 shrink-0 px-2 text-xs text-grid-text truncate">
                {task.name}
              </div>
              <div className="flex-1 relative h-6 bg-grid-bg/20 rounded">
                {/* Today marker */}
                <div
                  className="absolute top-0 bottom-0 w-px bg-grid-accent/50"
                  style={{ left: `${((now.getTime() - startDate.getTime()) / (endDate.getTime() - startDate.getTime())) * 100}%` }}
                />
                {/* Task bar */}
                {barStyle && (
                  <div
                    className={`absolute top-1 bottom-1 rounded ${getBarColor(task.status)} opacity-80 hover:opacity-100 transition-opacity cursor-pointer`}
                    style={barStyle}
                    title={`${task.name} - ${task.estimatedDuration} min`}
                  >
                    <span className="absolute inset-0 flex items-center justify-center text-2xs text-white font-medium truncate px-1">
                      {task.estimatedDuration}m
                    </span>
                  </div>
                )}
              </div>
            </div>
          );
        })}
      </div>

      {/* Legend */}
      <div className="flex items-center gap-4 mt-4 text-2xs text-grid-muted">
        <div className="flex items-center gap-1">
          <div className="w-3 h-3 rounded bg-grid-muted" />
          <span>Pending</span>
        </div>
        <div className="flex items-center gap-1">
          <div className="w-3 h-3 rounded bg-grid-accent" />
          <span>Running</span>
        </div>
        <div className="flex items-center gap-1">
          <div className="w-3 h-3 rounded bg-grid-success" />
          <span>Completed</span>
        </div>
        <div className="flex items-center gap-1">
          <div className="w-3 h-3 rounded bg-grid-warning" />
          <span>Awaiting</span>
        </div>
      </div>
    </div>
  );
}

// ══════════════════════════════════════════════════════════════════════════════
// Main Component
// ══════════════════════════════════════════════════════════════════════════════

const ITEMS_PER_PAGE = 5;

export function SchedulingPanel() {
  const [tasks, setTasks] = useState<SchedulingTask[]>([]);
  const [loading, setLoading] = useState(true);
  const [selectedTask, setSelectedTask] = useState<SchedulingTask | null>(null);
  const [statusFilter, setStatusFilter] = useState<string>("all");
  const [searchTerm, setSearchTerm] = useState("");
  const [showGantt, setShowGantt] = useState(false);
  const [currentPage, setCurrentPage] = useState(1);

  useEffect(() => {
    loadTasks();
  }, []);

  // Reset page when filters change
  useEffect(() => {
    setCurrentPage(1);
  }, [statusFilter, searchTerm]);

  const loadTasks = async () => {
    setLoading(true);
    await new Promise((r) => setTimeout(r, 500));
    setTasks(mockTasks);
    setLoading(false);
  };

  const filteredTasks = tasks.filter((task) => {
    const matchesStatus = statusFilter === "all" || task.status === statusFilter;
    const matchesSearch =
      task.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
      task.id.toLowerCase().includes(searchTerm.toLowerCase());
    return matchesStatus && matchesSearch;
  });

  // Pagination logic
  const totalPages = Math.ceil(filteredTasks.length / ITEMS_PER_PAGE);
  const paginatedTasks = useMemo(() => {
    const start = (currentPage - 1) * ITEMS_PER_PAGE;
    return filteredTasks.slice(start, start + ITEMS_PER_PAGE);
  }, [filteredTasks, currentPage]);

  // ═══════════════════════════════════════════════════════════════════════════
  // Render
  // ═══════════════════════════════════════════════════════════════════════════

  return (
    <div className="min-h-screen p-6 animate-fade-in">
      {/* Header */}
      <div className="panel-elevated p-6 mb-6 animate-slide-up">
        <div className="flex items-center justify-between flex-wrap gap-4">
          <div className="flex items-center gap-3">
            <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-grid-isdp/20 to-grid-isdp/5 flex items-center justify-center border border-grid-isdp/20">
              <span className="text-2xl">📅</span>
            </div>
            <div>
              <h1 className="text-2xl font-display font-bold text-gradient-accent">
                Scheduling Command Center
              </h1>
              <p className="text-sm text-grid-muted font-mono">
                Intelligent task orchestration with AI agent assistance
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={() => setShowGantt(!showGantt)}
              className={`px-3 py-2 rounded-lg border transition-all ${
                showGantt
                  ? "bg-grid-accent/20 border-grid-accent/40 text-grid-accent"
                  : "bg-grid-bg/40 border-grid-border/30 text-grid-muted hover:text-grid-text"
              }`}
            >
              <span>📊</span>
              <span className="ml-2 text-sm">Gantt</span>
            </button>
            <button className="btn-primary">
              <span>➕</span>
              <span>New Task</span>
            </button>
          </div>
        </div>

        {/* Filters */}
        <div className="flex items-center gap-4 mt-6">
          <div className="relative flex-1">
            <input
              type="text"
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              placeholder="Search tasks..."
              className="input w-full pl-11"
            />
            <span className="absolute left-4 top-1/2 -translate-y-1/2 text-grid-accent">🔍</span>
          </div>
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="input w-48"
          >
            <option value="all">All Status</option>
            <option value="pending">Pending</option>
            <option value="running">Running</option>
            <option value="completed">Completed</option>
            <option value="awaiting_approval">Awaiting Approval</option>
          </select>
        </div>
      </div>

      {/* Gantt Chart View */}
      {showGantt && (
        <div className="panel p-5 mb-6 animate-slide-up">
          <div className="flex items-center gap-2 mb-4">
            <span className="text-lg">📊</span>
            <h3 className="text-sm font-display font-bold text-grid-text">Timeline View</h3>
          </div>
          <GanttChart tasks={filteredTasks} />
        </div>
      )}

      {/* Main content */}
      <div className="grid grid-cols-12 gap-6">
        {/* Task list */}
        <div className="col-span-12 lg:col-span-7">
          <div className="panel animate-slide-up animation-delay-100">
            <div className="p-4 border-b border-grid-border/30">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <div className="w-2 h-2 rounded-full bg-grid-accent animate-glow" />
                  <h3 className="text-sm font-display font-bold text-grid-text uppercase tracking-wide">
                    Task Queue
                  </h3>
                </div>
                <span className="badge-accent">{filteredTasks.length} tasks</span>
              </div>
            </div>

            <div className="p-4 space-y-3 max-h-[520px] overflow-y-auto scrollbar-thin">
              {loading ? (
                <div className="flex items-center justify-center py-12">
                  <div className="power-loading" />
                </div>
              ) : filteredTasks.length === 0 ? (
                <div className="text-center py-12 text-grid-dim">
                  <div className="text-3xl mb-2">📭</div>
                  <div>No tasks found</div>
                </div>
              ) : (
                paginatedTasks.map((task) => (
                  <TaskCard
                    key={task.id}
                    task={task}
                    selected={selectedTask?.id === task.id}
                    onClick={() => setSelectedTask(task)}
                  />
                ))
              )}
            </div>

            {/* Pagination */}
            {totalPages > 1 && (
              <div className="p-4 border-t border-grid-border/30 flex items-center justify-between">
                <div className="text-xs text-grid-muted font-mono">
                  Page {currentPage} of {totalPages} ({filteredTasks.length} total)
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
                      className={`w-8 h-8 rounded-lg text-xs font-mono transition-colors ${
                        currentPage === page
                          ? "bg-grid-accent text-grid-bg"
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

        {/* Detail panel */}
        <div className="col-span-12 lg:col-span-5 space-y-6">
          {/* Task details */}
          <div className="panel p-5 animate-slide-up animation-delay-150">
            <div className="flex items-center gap-2 mb-4">
              <span className="text-lg">📋</span>
              <h3 className="text-sm font-display font-bold text-grid-text">
                {selectedTask ? "Task Details" : "Select a Task"}
              </h3>
            </div>
            {selectedTask ? (
              <div className="space-y-4">
                <div>
                  <div className="text-2xs font-mono text-grid-dim uppercase tracking-widest mb-1">
                    {selectedTask.id}
                  </div>
                  <div className="text-lg font-bold text-grid-text">{selectedTask.name}</div>
                </div>
                <p className="text-sm text-grid-muted">{selectedTask.description}</p>
                <div className="grid grid-cols-2 gap-3">
                  <div className="p-3 rounded-lg bg-grid-bg/40 border border-grid-border/20">
                    <div className="text-2xs font-mono text-grid-dim uppercase mb-1">Status</div>
                    <span className={statusConfig[selectedTask.status]?.badge}>
                      {statusConfig[selectedTask.status]?.label}
                    </span>
                  </div>
                  <div className="p-3 rounded-lg bg-grid-bg/40 border border-grid-border/20">
                    <div className="text-2xs font-mono text-grid-dim uppercase mb-1">Priority</div>
                    <span
                      className="text-sm font-bold"
                      style={{ color: priorityLabels[selectedTask.priority]?.color }}
                    >
                      {priorityLabels[selectedTask.priority]?.label}
                    </span>
                  </div>
                  <div className="p-3 rounded-lg bg-grid-bg/40 border border-grid-border/20">
                    <div className="text-2xs font-mono text-grid-dim uppercase mb-1">Risk Level</div>
                    <span
                      className="text-sm font-bold"
                      style={{ color: riskColors[selectedTask.riskLevel] }}
                    >
                      {selectedTask.riskLevel}
                    </span>
                  </div>
                  <div className="p-3 rounded-lg bg-grid-bg/40 border border-grid-border/20">
                    <div className="text-2xs font-mono text-grid-dim uppercase mb-1">AI Confidence</div>
                    <span className="text-sm font-bold text-grid-accent">
                      {(selectedTask.aiConfidence * 100).toFixed(0)}%
                    </span>
                  </div>
                </div>
                <div className="divider" />
                <div className="text-xs text-grid-muted space-y-1">
                  {selectedTask.scheduledAt && (
                    <div>
                      <span className="font-mono">Scheduled:</span>{" "}
                      {new Date(selectedTask.scheduledAt).toLocaleString()}
                    </div>
                  )}
                  <div>
                    <span className="font-mono">Duration:</span> {selectedTask.estimatedDuration} min
                  </div>
                </div>
                <div className="flex gap-2 mt-4">
                  <button className="btn-secondary btn-sm flex-1">Edit</button>
                  <button className="btn-primary btn-sm flex-1">Execute</button>
                </div>
              </div>
            ) : (
              <div className="text-center py-12 text-grid-dim">
                <div className="text-3xl mb-2">👈</div>
                <div className="text-sm">Select a task to view details</div>
              </div>
            )}
          </div>

          {/* Constraint validation */}
          <div className="panel p-5 animate-slide-up animation-delay-200">
            <div className="flex items-center gap-2 mb-4">
              <span className="text-lg">✅</span>
              <h3 className="text-sm font-display font-bold text-grid-text">Constraint Check</h3>
            </div>
            <div className="space-y-2">
              {selectedTask?.constraints && selectedTask.constraints.length > 0 ? (
                selectedTask.constraints.map((c) => (
                  <ConstraintItem
                    key={c.id}
                    label={c.description}
                    status={c.satisfied ? "pass" : "fail"}
                  />
                ))
              ) : (
                <>
                  <ConstraintItem label="Safety Rules" status="pass" />
                  <ConstraintItem label="Resource Availability" status="pass" />
                  <ConstraintItem label="Time Window" status="pass" />
                </>
              )}
            </div>
          </div>

          {/* AI Assistant */}
          <div className="panel p-5 animate-slide-up animation-delay-250">
            <div className="flex items-center gap-2 mb-4">
              <span className="text-lg">🤖</span>
              <h3 className="text-sm font-display font-bold text-grid-text">AI Assistant</h3>
            </div>
            <div className="bg-grid-bg/40 rounded-lg p-4 mb-4">
              <div className="text-sm text-grid-muted">
                Based on current grid load and maintenance windows, I recommend scheduling this task
                for Feb 1st 06:00-18:00. This avoids peak demand periods and allows sufficient buffer
                time.
              </div>
            </div>
            <div className="flex gap-2">
              <button className="btn-secondary btn-sm flex-1">Ask Agent</button>
              <button className="btn-primary btn-sm flex-1">Apply Suggestion</button>
            </div>
          </div>
        </div>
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
      className={`p-4 rounded-xl border cursor-pointer transition-all duration-200 ${
        selected
          ? "bg-grid-accent/10 border-grid-accent/40"
          : "bg-grid-bg/40 border-grid-border/30 hover:border-grid-accent/20"
      }`}
    >
      <div className="flex items-start justify-between mb-2">
        <div>
          <div className="text-2xs font-mono text-grid-dim">{task.id}</div>
          <div className="font-semibold text-grid-text">{task.name}</div>
        </div>
        <div
          className="w-2 h-2 rounded-full"
          style={{ backgroundColor: priority?.color, boxShadow: `0 0 8px ${priority?.color}` }}
        />
      </div>
      <div className="flex items-center justify-between">
        <span className={status?.badge}>{status?.label}</span>
        <span className="text-xs text-grid-muted font-mono">
          {task.scheduledAt ? new Date(task.scheduledAt).toLocaleDateString() : "Not scheduled"}
        </span>
      </div>
    </div>
  );
}

function ConstraintItem({
  label,
  status,
  message,
}: {
  label: string;
  status: "pass" | "fail" | "warning";
  message?: string;
}) {
  const icon = status === "pass" ? "✓" : status === "warning" ? "⚠" : "✗";
  const color =
    status === "pass" ? "text-grid-success" : status === "warning" ? "text-grid-warning" : "text-grid-danger";

  return (
    <div className="flex items-center justify-between p-2 rounded-lg bg-grid-bg/30">
      <span className="text-sm text-grid-text">{label}</span>
      <div className="flex items-center gap-2">
        {message && <span className="text-xs text-grid-muted">{message}</span>}
        <span className={`${color} font-bold`}>{icon}</span>
      </div>
    </div>
  );
}
