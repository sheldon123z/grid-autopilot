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

import { useState, useEffect, useMemo, useCallback } from "react";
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
  Users,
  Target,
  TrendingUp,
  Link2,
} from "lucide-react";
import type { SchedulingTask, TaskStatus } from "../../types";
import { useLocale } from "../../hooks/useLocale";
import { PageHeader } from "../../components/ui/PageHeader";
import { FilterChip, FilterChipGroup } from "../../components/ui/FilterBar";
import { StatCard, StatGrid } from "../../components/ui/StatCard";
import { useAgentExecution } from "../../hooks/useAgentExecution";
import { AnimatedGrid } from "../../components/effects";

// Import extracted scheduling components
import {
  GanttChart,
  TaskCard,
  ConstraintBadge,
  TimeConstraintVisualizer,
  StepDependencyGraph,
  statusConfig,
  priorityLabels,
  riskColors,
  type ExtendedStep,
  type Assignee,
} from "./scheduling";

// ══════════════════════════════════════════════════════════════════════════════
// Mock Data
// ══════════════════════════════════════════════════════════════════════════════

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
  "TASK-003": [{ id: "u6", name: "周工", role: "保护专工" }],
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

// ══════════════════════════════════════════════════════════════════════════════
// Main Component
// ══════════════════════════════════════════════════════════════════════════════

const ITEMS_PER_PAGE = 5;

export function SchedulingPanel(): JSX.Element {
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

  const handleStatusFilterChange = useCallback((value: string) => {
    setStatusFilter(value);
    setCurrentPage(1);
  }, []);

  const handleSearchTermChange = useCallback((value: string) => {
    setSearchTerm(value);
    setCurrentPage(1);
  }, []);

  const handleExecuteTask = useCallback(
    async (task: SchedulingTask) => {
      const executionPrompt = `执行调度任务: ${task.name}
    任务ID: ${task.id}
    描述: ${task.description}
    受影响设备: ${task.affectedEquipment.join(", ")}
    预计时长: ${task.estimatedDuration}分钟`;

      await executeAgent(`session-${task.id}`, executionPrompt);

      setTasks((prev) => prev.map((t) => (t.id === task.id ? { ...t, status: "running" as TaskStatus } : t)));
    },
    [executeAgent]
  );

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

  const summary = useMemo(
    () => ({
      total: tasks.length,
      running: tasks.filter((t) => t.status === "running").length,
      pending: tasks.filter((t) => t.status === "pending").length,
      completed: tasks.filter((t) => t.status === "completed").length,
    }),
    [tasks]
  );

  const handleZoomIn = useCallback(() => {
    setZoomLevel((prev) => Math.min(prev + 0.25, 2));
  }, []);

  const handleZoomOut = useCallback(() => {
    setZoomLevel((prev) => Math.max(prev - 0.25, 0.5));
  }, []);

  const handleStepsChange = useCallback(
    (newSteps: ExtendedStep[]) => {
      if (!selectedTask) return;
      setTasks((prev) => prev.map((t) => (t.id === selectedTask.id ? { ...t, steps: newSteps } : t)));
    },
    [selectedTask]
  );

  return (
    <div className="min-h-screen relative overflow-hidden">
      {/* Animated Grid Background with ISDP Purple */}
      <AnimatedGrid opacity={0.015} color="rgba(167, 139, 250, VAR)" animate={true} className="z-0" />

      {/* ISDP Purple gradient overlay */}
      <div
        className="absolute inset-0 pointer-events-none z-0"
        style={{
          background: `
            radial-gradient(ellipse 80% 50% at 20% 0%, rgba(167, 139, 250, 0.08), transparent 50%),
            radial-gradient(ellipse 60% 40% at 80% 100%, rgba(139, 92, 246, 0.06), transparent 50%)
          `,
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
          <StatCard icon={<Target className="w-5 h-5" />} label="任务总数" value={summary.total} variant="default" />
          <StatCard
            icon={<TrendingUp className="w-5 h-5" />}
            label="执行中"
            value={summary.running}
            variant="accent"
          />
          <StatCard icon={<Clock className="w-5 h-5" />} label="待处理" value={summary.pending} variant="warning" />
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
                      style={{ boxShadow: "0 0 8px var(--isdp-color)" }}
                    />
                    <h3 className="text-base font-display font-bold text-grid-text">任务队列</h3>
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
                        style={currentPage === page ? { boxShadow: "0 4px 16px rgba(167, 139, 250, 0.3)" } : {}}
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
                <TaskDetailPanel
                  task={selectedTask}
                  assignees={mockAssignees[selectedTask.id] || []}
                  isExecuting={isExecuting}
                  isPaused={isPaused}
                  executionStatus={executionStatus}
                  executionProgress={executionProgress}
                  executionError={executionError}
                  onExecute={() => handleExecuteTask(selectedTask)}
                  onPause={pauseExecution}
                  onResume={resumeExecution}
                  onCancel={() => {
                    cancelExecution();
                    resetExecution();
                  }}
                />

                {/* Constraint validation */}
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
                            c.satisfied ? "bg-green-500/5 border-green-500/20" : "bg-red-500/5 border-red-500/20"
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
                    <StepDependencyGraph task={selectedTask} onStepsChange={handleStepsChange} />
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
                      根据当前电网负荷和维护窗口分析，建议将此任务安排在 2月1日 06:00-18:00
                      执行。该时段避开了用电高峰，且预留了充足的缓冲时间。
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
// Task Detail Panel Sub-component
// ══════════════════════════════════════════════════════════════════════════════

interface TaskDetailPanelProps {
  task: SchedulingTask;
  assignees: Assignee[];
  isExecuting: boolean;
  isPaused: boolean;
  executionStatus: string;
  executionProgress: { stepTitle: string; percentage: number; currentStep: number; totalSteps: number } | null;
  executionError: { message: string } | null;
  onExecute: () => void;
  onPause: () => void;
  onResume: () => void;
  onCancel: () => void;
}

function TaskDetailPanel({
  task,
  assignees,
  isExecuting,
  isPaused,
  executionStatus,
  executionProgress,
  executionError,
  onExecute,
  onPause,
  onResume,
  onCancel,
}: TaskDetailPanelProps): JSX.Element {
  return (
    <div className="panel p-5 border-l-2 border-l-[var(--isdp-color)]">
      <div className="flex items-center gap-2 mb-4">
        <Zap className="w-5 h-5 text-[var(--isdp-color)]" />
        <h3 className="text-sm font-display font-bold text-grid-text">任务详情</h3>
      </div>
      <div className="space-y-4">
        <div>
          <div className="text-xs font-mono text-grid-dim uppercase tracking-widest mb-1">{task.id}</div>
          <div className="text-base font-bold text-grid-text">{task.name}</div>
        </div>
        <p className="text-sm text-grid-muted leading-relaxed">{task.description}</p>

        {/* Assignee avatars */}
        {assignees.length > 0 && (
          <div className="p-3 rounded-lg bg-[var(--isdp-color)]/5 border border-[var(--isdp-color)]/20">
            <div className="flex items-center gap-2 mb-2">
              <Users className="w-4 h-4 text-[var(--isdp-color)]" />
              <span className="text-xs text-grid-muted">分配人员</span>
            </div>
            <div className="flex items-center gap-1">
              {assignees.map((assignee, idx) => (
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
                    style={{ marginLeft: idx > 0 ? "-8px" : "0" }}
                  >
                    {assignee.name.charAt(0)}
                  </div>
                </motion.div>
              ))}
              <span className="text-xs text-grid-muted ml-2">{assignees.length} 人</span>
            </div>
          </div>
        )}

        {/* Progress indicator with gradient */}
        {task.status === "running" && (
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
                style={{ boxShadow: "0 0 12px rgba(167, 139, 250, 0.5)" }}
              />
            </div>
          </div>
        )}

        <div className="grid grid-cols-2 gap-3">
          <div className="p-3 rounded-lg bg-grid-surface/40 border border-grid-border/30">
            <div className="text-xs font-mono text-grid-dim uppercase mb-1">状态</div>
            <span className={statusConfig[task.status]?.badge}>{statusConfig[task.status]?.label}</span>
          </div>
          <div className="p-3 rounded-lg bg-grid-surface/40 border border-grid-border/30">
            <div className="text-xs font-mono text-grid-dim uppercase mb-1">优先级</div>
            <span className="text-sm font-bold" style={{ color: priorityLabels[task.priority]?.color }}>
              {priorityLabels[task.priority]?.label}
            </span>
          </div>
          <div className="p-3 rounded-lg bg-grid-surface/40 border border-grid-border/30">
            <div className="text-xs font-mono text-grid-dim uppercase mb-1">风险等级</div>
            <span className="text-sm font-bold" style={{ color: riskColors[task.riskLevel] }}>
              {task.riskLevel}
            </span>
          </div>
          <div className="p-3 rounded-lg bg-grid-surface/40 border border-grid-border/30">
            <div className="text-xs font-mono text-grid-dim uppercase mb-1">AI置信度</div>
            <span className="text-sm font-bold text-[var(--isdp-color)]">
              {(task.aiConfidence * 100).toFixed(0)}%
            </span>
          </div>
        </div>
        <div className="divider" />
        <div className="text-xs text-grid-muted space-y-2">
          {task.scheduledAt && (
            <div className="flex items-center gap-2">
              <Calendar className="w-4 h-4" />
              <span className="font-mono">计划时间:</span> {new Date(task.scheduledAt).toLocaleString()}
            </div>
          )}
          <div className="flex items-center gap-2">
            <Clock className="w-4 h-4" />
            <span className="font-mono">预计时长:</span> {task.estimatedDuration} 分钟
          </div>
        </div>

        {/* Execution Status Display */}
        {isExecuting && task?.status === "running" && (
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
                  <span className="text-[var(--isdp-color)] font-semibold">{executionProgress.percentage}%</span>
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
          <motion.button whileHover={{ scale: 1.02 }} whileTap={{ scale: 0.98 }} className="btn-secondary btn-sm flex-1">
            编辑
          </motion.button>
          {isExecuting ? (
            <>
              {isPaused ? (
                <motion.button
                  whileHover={{ scale: 1.02 }}
                  whileTap={{ scale: 0.98 }}
                  onClick={onResume}
                  className="btn-primary btn-sm flex-1 flex items-center justify-center gap-2 bg-gradient-to-r from-[var(--isdp-color)] to-purple-600"
                >
                  <Play className="w-4 h-4" />
                  继续
                </motion.button>
              ) : (
                <motion.button
                  whileHover={{ scale: 1.02 }}
                  whileTap={{ scale: 0.98 }}
                  onClick={onPause}
                  className="btn-secondary btn-sm flex-1 flex items-center justify-center gap-2"
                >
                  <Pause className="w-4 h-4" />
                  暂停
                </motion.button>
              )}
              <motion.button
                whileHover={{ scale: 1.05 }}
                whileTap={{ scale: 0.95 }}
                onClick={onCancel}
                className="btn-secondary btn-sm px-3 text-red-400 border-red-400/30 hover:bg-red-500/10"
              >
                <Square className="w-4 h-4" />
              </motion.button>
            </>
          ) : (
            <motion.button
              whileHover={{ scale: 1.02 }}
              whileTap={{ scale: 0.98 }}
              onClick={onExecute}
              className="btn-primary btn-sm flex-1 flex items-center justify-center gap-2 bg-gradient-to-r from-[var(--isdp-color)] to-purple-600"
              disabled={task?.status === "completed"}
            >
              <Play className="w-4 h-4" />
              执行
            </motion.button>
          )}
        </div>
      </div>
    </div>
  );
}
