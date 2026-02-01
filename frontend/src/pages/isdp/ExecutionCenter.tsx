// ══════════════════════════════════════════════════════════════════════════════
// ExecutionCenter - Sci-Fi Execution Monitoring Hub
// ══════════════════════════════════════════════════════════════════════════════
// Redesigned with Electric Control Room v3.0 (ISDP Platform - Purple #a78bfa)
// Features:
// - Animated grid background with ISDP purple gradient
// - Panel-elevated status cards with real-time metrics
// - Terminal-style log viewer with auto-scroll
// - Pulsing highlight for running tasks
// - Progress rings with gradient animations
// ══════════════════════════════════════════════════════════════════════════════

import { useEffect, useMemo, useState, useRef } from "react";
import { useSearchParams } from "react-router-dom";
import { motion, AnimatePresence } from "framer-motion";
import {
  Activity,
  CheckCircle2,
  Clock,
  AlertTriangle,
  PauseCircle,
  XCircle,
  Terminal,
  Cpu,
  Zap,
  RefreshCw,
  ChevronRight,
  Filter,
  Play,
  Timer,
} from "lucide-react";
import { useExecutionStore } from "../../stores/executionStore";
import type { ExecutionDetail, ExecutionSummary } from "../../types/execution";
import { AnimatedGrid, DataStream } from "../../components/effects";
import { PageHeader } from "../../components/ui/PageHeader";
import { StatCard, StatGrid } from "../../components/ui/StatCard";
import {
  ConnectionStatus,
  DegradedModeBanner,
  useNotificationContextSafe,
} from "../../components/notifications";
import { useMobile } from "../../hooks/useMobile";

// ══════════════════════════════════════════════════════════════════════════════
// Status Configuration
// ══════════════════════════════════════════════════════════════════════════════

const statusStyles: Record<
  string,
  { label: string; text: string; bg: string; glow: string; icon: JSX.Element }
> = {
  running: {
    label: "Running",
    text: "text-isdp-primary",
    bg: "bg-purple-500/15",
    glow: "shadow-[0_0_12px_rgba(167,139,250,0.4)]",
    icon: <Activity className="w-3.5 h-3.5" />,
  },
  executing: {
    label: "Executing",
    text: "text-isdp-primary",
    bg: "bg-purple-500/15",
    glow: "shadow-[0_0_12px_rgba(167,139,250,0.4)]",
    icon: <Activity className="w-3.5 h-3.5" />,
  },
  planning: {
    label: "Planning",
    text: "text-grid-warning",
    bg: "bg-grid-warning/15",
    glow: "shadow-[0_0_12px_rgba(255,200,0,0.3)]",
    icon: <Clock className="w-3.5 h-3.5" />,
  },
  paused: {
    label: "Paused",
    text: "text-grid-muted",
    bg: "bg-grid-muted/20",
    glow: "",
    icon: <PauseCircle className="w-3.5 h-3.5" />,
  },
  completed: {
    label: "Completed",
    text: "text-grid-success",
    bg: "bg-grid-success/15",
    glow: "shadow-[0_0_12px_rgba(0,255,145,0.3)]",
    icon: <CheckCircle2 className="w-3.5 h-3.5" />,
  },
  failed: {
    label: "Failed",
    text: "text-grid-danger",
    bg: "bg-grid-danger/15",
    glow: "shadow-[0_0_12px_rgba(255,55,90,0.4)]",
    icon: <XCircle className="w-3.5 h-3.5" />,
  },
  cancelled: {
    label: "Cancelled",
    text: "text-grid-muted",
    bg: "bg-grid-muted/20",
    glow: "",
    icon: <XCircle className="w-3.5 h-3.5" />,
  },
  confirming: {
    label: "Confirming",
    text: "text-grid-warning",
    bg: "bg-grid-warning/15",
    glow: "shadow-[0_0_12px_rgba(255,200,0,0.3)]",
    icon: <AlertTriangle className="w-3.5 h-3.5" />,
  },
};

const sourceLabels: Record<string, string> = {
  "chat-agent": "Chat Agent",
  autopilot: "Autopilot",
};

const filters = [
  { id: "all", label: "All", icon: Filter },
  { id: "running", label: "Running", icon: Play },
  { id: "completed", label: "Completed", icon: CheckCircle2 },
  { id: "failed", label: "Failed", icon: XCircle },
];

const formatTimestamp = (value?: string) =>
  value ? new Date(value).toLocaleString() : "-";

// ══════════════════════════════════════════════════════════════════════════════
// Progress Ring Component
// ══════════════════════════════════════════════════════════════════════════════

function ProgressRing({
  progress,
  size = 48,
  strokeWidth = 4,
  className = "",
}: {
  progress: number;
  size?: number;
  strokeWidth?: number;
  className?: string;
}) {
  const radius = (size - strokeWidth) / 2;
  const circumference = radius * 2 * Math.PI;
  const offset = circumference - (progress / 100) * circumference;

  return (
    <div className={`relative ${className}`} style={{ width: size, height: size }}>
      <svg className="transform -rotate-90" width={size} height={size}>
        {/* Background circle */}
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          stroke="rgba(167, 139, 250, 0.15)"
          strokeWidth={strokeWidth}
          fill="none"
        />
        {/* Progress circle with gradient */}
        <defs>
          <linearGradient id="progressGradient" x1="0%" y1="0%" x2="100%" y2="0%">
            <stop offset="0%" stopColor="#a78bfa" />
            <stop offset="100%" stopColor="#c4b5fd" />
          </linearGradient>
        </defs>
        <motion.circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          stroke="url(#progressGradient)"
          strokeWidth={strokeWidth}
          fill="none"
          strokeLinecap="round"
          strokeDasharray={circumference}
          initial={{ strokeDashoffset: circumference }}
          animate={{ strokeDashoffset: offset }}
          transition={{ duration: 0.5, ease: "easeOut" }}
          style={{
            filter: "drop-shadow(0 0 6px rgba(167, 139, 250, 0.5))",
          }}
        />
      </svg>
      <div className="absolute inset-0 flex items-center justify-center">
        <span className="text-xs font-mono font-bold text-isdp-primary">
          {progress.toFixed(0)}%
        </span>
      </div>
    </div>
  );
}

// ══════════════════════════════════════════════════════════════════════════════
// Main Component
// ══════════════════════════════════════════════════════════════════════════════

export function ExecutionCenter() {
  const [searchParams] = useSearchParams();
  const [activeFilter, setActiveFilter] = useState("all");
  const executions = useExecutionStore((state) => state.executions);
  const details = useExecutionStore((state) => state.details);
  const selectedKey = useExecutionStore((state) => state.selectedExecutionKey);
  const isLoading = useExecutionStore((state) => state.isLoading);
  const error = useExecutionStore((state) => state.error);
  const loadExecutions = useExecutionStore((state) => state.loadExecutions);
  const loadExecutionDetail = useExecutionStore((state) => state.loadExecutionDetail);
  const selectExecution = useExecutionStore((state) => state.selectExecution);
  const startPolling = useExecutionStore((state) => state.startPolling);
  const stopPolling = useExecutionStore((state) => state.stopPolling);

  // WebSocket context for real-time updates
  const notificationContext = useNotificationContextSafe();
  const isWebSocketConnected = notificationContext?.isConnected ?? false;

  useEffect(() => {
    loadExecutions();
    // Only start polling if WebSocket is not connected
    if (!isWebSocketConnected) {
      startPolling();
    }
    return () => stopPolling();
  }, [loadExecutions, startPolling, stopPolling, isWebSocketConnected]);

  // Handle URL param for execution selection (from toast click)
  useEffect(() => {
    const executionId = searchParams.get("execution");
    if (executionId && executions.length > 0) {
      const execution = executions.find((e) => e.executionId === executionId);
      if (execution) {
        selectExecution(execution);
      }
    }
  }, [searchParams, executions, selectExecution]);

  const filteredExecutions = useMemo(() => {
    if (activeFilter === "all") return executions;
    return executions.filter((execution) => execution.status === activeFilter);
  }, [activeFilter, executions]);

  const selectedExecution = useMemo(() => {
    if (!selectedKey) return null;
    return executions.find(
      (execution) => `${execution.source}:${execution.executionId}` === selectedKey
    );
  }, [executions, selectedKey]);

  const selectedDetail = selectedExecution
    ? details[`${selectedExecution.source}:${selectedExecution.executionId}`]
    : null;

  useEffect(() => {
    if (selectedExecution) {
      loadExecutionDetail(selectedExecution);
    }
  }, [selectedExecution, loadExecutionDetail]);

  // Summary statistics
  const summary = useMemo(() => ({
    total: executions.length,
    running: executions.filter((e) => e.status === "running" || e.status === "executing").length,
    completed: executions.filter((e) => e.status === "completed").length,
    failed: executions.filter((e) => e.status === "failed").length,
  }), [executions]);

  return (
    <div className="relative min-h-screen">
      {/* Background Effects */}
      <div className="fixed inset-0 pointer-events-none overflow-hidden">
        <AnimatedGrid
          opacity={0.02}
          color="rgba(167, 139, 250, VAR)"
          animate={true}
        />
        <DataStream count={6} className="opacity-30" />
        {/* ISDP Purple gradient overlay */}
        <div
          className="absolute inset-0"
          style={{
            background: `
              radial-gradient(ellipse 80% 50% at 50% -10%, rgba(167, 139, 250, 0.08), transparent),
              radial-gradient(ellipse 60% 40% at 80% 100%, rgba(139, 92, 246, 0.05), transparent)
            `,
          }}
        />
      </div>

      {/* Degraded Mode Banner */}
      <DegradedModeBanner />

      {/* Main Content */}
      <div className="relative z-10 p-6 space-y-6 animate-fade-in">
        {/* Header */}
        <PageHeader
          icon={<Cpu className="w-6 h-6" />}
          title="Execution Center"
          subtitle="Track background executions across chat agent and autopilot tasks"
          platform="isdp"
          badge={{
            text: `${summary.running} Active`,
            variant: summary.running > 0 ? "accent" : "info",
          }}
          actions={
            <div className="flex items-center gap-3">
              <ConnectionStatus showLabel className="hidden sm:flex" />
              <ConnectionStatus compact className="sm:hidden" />
              <motion.button
                whileHover={{ scale: 1.05 }}
                whileTap={{ scale: 0.95 }}
                onClick={() => loadExecutions()}
                className="btn-secondary btn-sm flex items-center gap-2"
              >
                <RefreshCw className={`w-4 h-4 ${isLoading ? "animate-spin" : ""}`} />
                <span>Refresh</span>
              </motion.button>
            </div>
          }
        />

        {/* Summary Stats */}
        <StatGrid columns={4}>
          <StatCard
            icon={<Activity className="w-5 h-5" />}
            label="Total Executions"
            value={summary.total}
            variant="default"
          />
          <StatCard
            icon={<Zap className="w-5 h-5" />}
            label="Running"
            value={summary.running}
            variant="accent"
          />
          <StatCard
            icon={<CheckCircle2 className="w-5 h-5" />}
            label="Completed"
            value={summary.completed}
            variant="success"
          />
          <StatCard
            icon={<XCircle className="w-5 h-5" />}
            label="Failed"
            value={summary.failed}
            variant="danger"
          />
        </StatGrid>

        {/* Filter Bar */}
        <div className="panel rounded-xl p-4 animate-slide-up animation-delay-100">
          <div className="flex items-center gap-2">
            {filters.map((filter) => {
              const Icon = filter.icon;
              return (
                <motion.button
                  key={filter.id}
                  whileHover={{ scale: 1.02 }}
                  whileTap={{ scale: 0.98 }}
                  onClick={() => setActiveFilter(filter.id)}
                  className={`
                    flex items-center gap-2 px-4 py-2 rounded-lg text-xs font-mono
                    transition-all duration-200
                    ${activeFilter === filter.id
                      ? "bg-purple-500/20 text-purple-400 border border-purple-500/30 shadow-[0_0_12px_rgba(167,139,250,0.2)]"
                      : "bg-grid-panel/60 text-grid-muted hover:text-grid-text border border-transparent hover:border-grid-border/50"
                    }
                  `}
                >
                  <Icon className="w-3.5 h-3.5" />
                  {filter.label}
                </motion.button>
              );
            })}
            <div className="flex-1" />
            <span className="text-xs text-grid-dim font-mono">
              {filteredExecutions.length} items
            </span>
          </div>
        </div>

        {/* Error Display */}
        <AnimatePresence>
          {error && (
            <motion.div
              initial={{ opacity: 0, y: -10 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -10 }}
              className="p-4 rounded-xl bg-grid-danger/10 border border-grid-danger/30 text-grid-danger text-sm flex items-center gap-3"
            >
              <AlertTriangle className="w-5 h-5 flex-shrink-0" />
              <span>{error}</span>
            </motion.div>
          )}
        </AnimatePresence>

        {/* Main Grid */}
        <div className="grid grid-cols-1 xl:grid-cols-[400px_1fr] gap-6">
          {/* Execution List */}
          <div className="panel-elevated rounded-xl overflow-hidden animate-slide-up animation-delay-150">
            <div className="p-4 border-b border-grid-border/30 bg-gradient-to-r from-purple-500/5 to-transparent">
              <div className="flex items-center gap-3">
                <div className="w-2 h-2 rounded-full bg-isdp-primary animate-pulse" />
                <h2 className="font-display text-lg font-bold text-grid-text">
                  Executions
                </h2>
              </div>
              <p className="text-2xs text-grid-muted mt-1 font-mono">
                Real-time task monitoring
              </p>
            </div>
            <div className="max-h-[640px] overflow-y-auto scrollbar-thin">
              {isLoading && executions.length === 0 ? (
                <div className="flex flex-col items-center justify-center py-16">
                  <div className="power-loading mb-4" />
                  <p className="text-sm text-grid-muted">Loading executions...</p>
                </div>
              ) : filteredExecutions.length === 0 ? (
                <div className="flex flex-col items-center justify-center py-16 text-grid-muted">
                  <Activity className="w-12 h-12 mb-3 opacity-30" />
                  <p className="text-sm">No executions found</p>
                </div>
              ) : (
                <AnimatePresence mode="popLayout">
                  {filteredExecutions.map((execution, index) => (
                    <ExecutionCard
                      key={`${execution.source}:${execution.executionId}`}
                      execution={execution}
                      isSelected={selectedKey === `${execution.source}:${execution.executionId}`}
                      onClick={() => selectExecution(execution)}
                      index={index}
                    />
                  ))}
                </AnimatePresence>
              )}
            </div>
          </div>

          {/* Detail Panel */}
          <div className="panel-elevated rounded-xl overflow-hidden animate-slide-up animation-delay-200">
            <AnimatePresence mode="wait">
              {!selectedExecution ? (
                <motion.div
                  key="empty"
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  exit={{ opacity: 0 }}
                  className="flex flex-col items-center justify-center h-full min-h-[500px] text-grid-muted"
                >
                  <div className="relative">
                    <Cpu className="w-16 h-16 opacity-20" />
                    <motion.div
                      className="absolute inset-0"
                      animate={{ rotate: 360 }}
                      transition={{ duration: 20, repeat: Infinity, ease: "linear" }}
                    >
                      <div className="w-full h-full border-2 border-dashed border-purple-500/20 rounded-full" />
                    </motion.div>
                  </div>
                  <p className="mt-4 text-sm">Select an execution to view details</p>
                </motion.div>
              ) : (
                <ExecutionDetailView
                  key={selectedKey}
                  summary={selectedExecution}
                  detail={selectedDetail}
                />
              )}
            </AnimatePresence>
          </div>
        </div>
      </div>
    </div>
  );
}

// ══════════════════════════════════════════════════════════════════════════════
// Execution Card Component
// ══════════════════════════════════════════════════════════════════════════════

interface ExecutionCardProps {
  execution: ExecutionSummary;
  isSelected: boolean;
  onClick: () => void;
  index: number;
}

function ExecutionCard({ execution, isSelected, onClick, index }: ExecutionCardProps) {
  const statusStyle = statusStyles[execution.status] || statusStyles.running;
  const isRunning = execution.status === "running" || execution.status === "executing";

  return (
    <motion.button
      initial={{ opacity: 0, x: -20 }}
      animate={{ opacity: 1, x: 0 }}
      exit={{ opacity: 0, x: 20 }}
      transition={{ delay: index * 0.05 }}
      onClick={onClick}
      className={`
        w-full text-left p-4 border-b border-grid-border/30
        transition-all duration-200 relative group
        ${isSelected
          ? "bg-purple-500/10 border-l-2 border-l-purple-500"
          : "hover:bg-grid-panel/60 border-l-2 border-l-transparent"
        }
      `}
    >
      {/* Running indicator pulse */}
      {isRunning && (
        <motion.div
          className="absolute left-0 top-0 bottom-0 w-1 bg-purple-500"
          animate={{ opacity: [0.5, 1, 0.5] }}
          transition={{ duration: 1.5, repeat: Infinity }}
        />
      )}

      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0 flex-1">
          <p className="text-sm font-semibold text-grid-text truncate group-hover:text-white transition-colors">
            {execution.title || "Execution"}
          </p>
          <p className="text-2xs text-grid-muted font-mono mt-0.5">
            {sourceLabels[execution.source]} / {execution.executionId.slice(0, 8)}
          </p>
        </div>
        <span
          className={`
            inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full
            text-2xs font-semibold font-mono
            ${statusStyle.bg} ${statusStyle.text} ${statusStyle.glow}
            transition-all duration-200
          `}
        >
          {isRunning ? (
            <motion.span
              animate={{ rotate: 360 }}
              transition={{ duration: 2, repeat: Infinity, ease: "linear" }}
            >
              {statusStyle.icon}
            </motion.span>
          ) : (
            statusStyle.icon
          )}
          {statusStyle.label}
        </span>
      </div>

      {/* Progress bar for running tasks */}
      {execution.progress && (
        <div className="mt-3">
          <div className="flex items-center justify-between text-2xs mb-1.5">
            <span className="text-grid-muted truncate max-w-[180px]">
              {execution.progress.stepTitle || "Progress"}
            </span>
            <span className="text-purple-400 font-mono font-semibold">
              {execution.progress.percentage.toFixed(0)}%
            </span>
          </div>
          <div className="h-1.5 rounded-full bg-grid-border/30 overflow-hidden">
            <motion.div
              className="h-full rounded-full bg-gradient-to-r from-purple-600 to-purple-400"
              initial={{ width: 0 }}
              animate={{ width: `${execution.progress.percentage}%` }}
              transition={{ duration: 0.5, ease: "easeOut" }}
              style={{
                boxShadow: "0 0 8px rgba(167, 139, 250, 0.5)",
              }}
            />
          </div>
        </div>
      )}

      <div className="flex items-center justify-between mt-2">
        <p className="text-2xs text-grid-dim font-mono">
          {formatTimestamp(execution.updatedAt)}
        </p>
        <ChevronRight
          className={`w-4 h-4 text-grid-dim transition-transform ${
            isSelected ? "translate-x-1 text-purple-400" : "group-hover:translate-x-1"
          }`}
        />
      </div>
    </motion.button>
  );
}

// ══════════════════════════════════════════════════════════════════════════════
// Execution Detail View
// ══════════════════════════════════════════════════════════════════════════════

interface ExecutionDetailViewProps {
  summary: ExecutionSummary;
  detail: ExecutionDetail | null;
}

function ExecutionDetailView({ summary, detail }: ExecutionDetailViewProps) {
  const statusStyle = statusStyles[summary.status] || statusStyles.running;
  const progress = detail?.summary.progress || summary.progress;
  const logContainerRef = useRef<HTMLDivElement>(null);
  const isRunning = summary.status === "running" || summary.status === "executing";

  // Auto-scroll logs
  useEffect(() => {
    if (logContainerRef.current) {
      logContainerRef.current.scrollTop = logContainerRef.current.scrollHeight;
    }
  }, [detail?.events]);

  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, y: -10 }}
      className="p-6 space-y-6"
    >
      {/* Header */}
      <div className="flex items-start justify-between gap-4">
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-3 mb-2">
            {isRunning && (
              <motion.div
                className="w-3 h-3 rounded-full bg-purple-500"
                animate={{ scale: [1, 1.2, 1], opacity: [1, 0.7, 1] }}
                transition={{ duration: 1.5, repeat: Infinity }}
                style={{ boxShadow: "0 0 12px rgba(167, 139, 250, 0.6)" }}
              />
            )}
            <h2 className="text-xl font-display font-bold text-white truncate">
              {summary.title || "Execution Detail"}
            </h2>
          </div>
          <p className="text-xs text-grid-muted font-mono">
            {sourceLabels[summary.source]} / {summary.executionId}
          </p>
        </div>
        <motion.span
          initial={{ scale: 0.8 }}
          animate={{ scale: 1 }}
          className={`
            inline-flex items-center gap-2 px-4 py-2 rounded-xl
            text-sm font-semibold
            ${statusStyle.bg} ${statusStyle.text} ${statusStyle.glow}
            border border-current/20
          `}
        >
          {statusStyle.icon}
          {statusStyle.label}
        </motion.span>
      </div>

      {/* Progress Section */}
      {progress && (
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.1 }}
          className="panel-elevated rounded-xl p-5 border-l-2 border-l-purple-500"
        >
          <div className="flex items-center gap-5">
            <ProgressRing progress={progress.percentage} size={64} strokeWidth={5} />
            <div className="flex-1">
              <div className="flex items-center justify-between mb-2">
                <span className="text-sm font-medium text-grid-text">
                  {progress.stepTitle || "Executing..."}
                </span>
              </div>
              <div className="h-2 rounded-full bg-grid-border/30 overflow-hidden">
                <motion.div
                  className="h-full rounded-full bg-gradient-to-r from-purple-600 via-purple-500 to-purple-400"
                  initial={{ width: 0 }}
                  animate={{ width: `${progress.percentage}%` }}
                  transition={{ duration: 0.5, ease: "easeOut" }}
                  style={{
                    boxShadow: "0 0 12px rgba(167, 139, 250, 0.5)",
                  }}
                />
              </div>
              <div className="flex items-center justify-between mt-2 text-2xs text-grid-dim font-mono">
                <span>Step {progress.currentStep ?? "-"} / {progress.totalSteps ?? "-"}</span>
                <span>{progress.percentage.toFixed(1)}% complete</span>
              </div>
            </div>
          </div>
        </motion.div>
      )}

      {/* Time Stats Grid */}
      <motion.div
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.15 }}
        className="grid grid-cols-1 md:grid-cols-3 gap-4"
      >
        <TimeStatCard
          icon={<Clock className="w-4 h-4" />}
          label="Created"
          value={formatTimestamp(summary.createdAt)}
        />
        <TimeStatCard
          icon={<RefreshCw className="w-4 h-4" />}
          label="Updated"
          value={formatTimestamp(summary.updatedAt)}
        />
        <TimeStatCard
          icon={<CheckCircle2 className="w-4 h-4" />}
          label="Completed"
          value={formatTimestamp(summary.completedAt)}
        />
      </motion.div>

      {/* Timeline */}
      {detail?.timeline && detail.timeline.length > 0 && (
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.2 }}
        >
          <h3 className="text-sm font-display font-bold text-grid-text mb-3 flex items-center gap-2">
            <Activity className="w-4 h-4 text-purple-400" />
            Timeline
          </h3>
          <div className="space-y-2">
            {detail.timeline.map((entry, index) => (
              <TimelineEntry key={`${entry.step}-${index}`} entry={entry} index={index} />
            ))}
          </div>
        </motion.div>
      )}

      {/* Event Log - Terminal Style */}
      {detail?.events && detail.events.length > 0 && (!detail.timeline || detail.timeline.length === 0) && (
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.2 }}
        >
          <h3 className="text-sm font-display font-bold text-grid-text mb-3 flex items-center gap-2">
            <Terminal className="w-4 h-4 text-purple-400" />
            Event Stream
          </h3>
          <div
            ref={logContainerRef}
            className="bg-[#0a0e18] rounded-xl border border-grid-border/50 overflow-hidden"
          >
            <div className="flex items-center gap-2 px-4 py-2 bg-grid-panel/50 border-b border-grid-border/30">
              <div className="flex gap-1.5">
                <div className="w-3 h-3 rounded-full bg-red-500/60" />
                <div className="w-3 h-3 rounded-full bg-yellow-500/60" />
                <div className="w-3 h-3 rounded-full bg-green-500/60" />
              </div>
              <span className="text-2xs text-grid-dim font-mono ml-2">
                event_stream.log
              </span>
            </div>
            <div className="p-4 max-h-[240px] overflow-y-auto font-mono text-xs space-y-1.5 scrollbar-thin">
              {detail.events.slice(-15).map((event, index) => (
                <motion.div
                  key={event.cursor}
                  initial={{ opacity: 0, x: -10 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: index * 0.03 }}
                  className="flex items-start gap-3"
                >
                  <span className="text-grid-dim shrink-0">
                    [{new Date(event.timestamp).toLocaleTimeString()}]
                  </span>
                  <span className="text-purple-400 shrink-0">{event.eventType}</span>
                  <span className="text-grid-muted truncate">
                    {JSON.stringify(event.data)}
                  </span>
                </motion.div>
              ))}
            </div>
          </div>
        </motion.div>
      )}

      {/* Alerts */}
      {detail?.alerts && detail.alerts.length > 0 && (
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.25 }}
        >
          <h3 className="text-sm font-display font-bold text-grid-text mb-3 flex items-center gap-2">
            <AlertTriangle className="w-4 h-4 text-yellow-400" />
            Alerts
          </h3>
          <div className="space-y-2">
            {detail.alerts.map((alert, index) => (
              <motion.div
                key={`${alert.message}-${index}`}
                initial={{ opacity: 0, x: -10 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: index * 0.05 }}
                className="p-3 rounded-xl bg-yellow-500/5 border border-yellow-500/20"
              >
                <p className="text-sm text-grid-text">{alert.message}</p>
                <p className="text-2xs text-grid-dim mt-1 font-mono">
                  {alert.severity}
                  {alert.timestamp && ` / ${formatTimestamp(alert.timestamp)}`}
                </p>
              </motion.div>
            ))}
          </div>
        </motion.div>
      )}

      {/* Output Cards */}
      {detail?.cards && detail.cards.length > 0 && (
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.3 }}
        >
          <h3 className="text-sm font-display font-bold text-grid-text mb-3 flex items-center gap-2">
            <Zap className="w-4 h-4 text-purple-400" />
            Output Cards
          </h3>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {detail.cards.map((card, index) => (
              <motion.div
                key={index}
                initial={{ opacity: 0, scale: 0.95 }}
                animate={{ opacity: 1, scale: 1 }}
                transition={{ delay: index * 0.05 }}
                className="p-4 rounded-xl bg-grid-panel/60 border border-grid-border/40 hover:border-purple-500/30 transition-colors"
              >
                <p className="text-sm font-medium text-grid-text">
                  {String(card.title || card.card_type || "Card")}
                </p>
                <p className="text-2xs text-grid-dim mt-1 font-mono">
                  {String(card.card_type || "")}
                </p>
              </motion.div>
            ))}
          </div>
        </motion.div>
      )}

      {/* Errors - Terminal Style with Red Highlighting */}
      {detail?.errors && detail.errors.length > 0 && (
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.35 }}
        >
          <h3 className="text-sm font-display font-bold text-grid-danger mb-3 flex items-center gap-2">
            <XCircle className="w-4 h-4" />
            Errors
          </h3>
          <div className="bg-[#1a0a0a] rounded-xl border border-red-500/30 overflow-hidden">
            <div className="flex items-center gap-2 px-4 py-2 bg-red-500/10 border-b border-red-500/20">
              <AlertTriangle className="w-4 h-4 text-red-400" />
              <span className="text-2xs text-red-400 font-mono">
                {detail.errors.length} error(s) detected
              </span>
            </div>
            <div className="p-4 space-y-2 font-mono text-xs">
              {detail.errors.map((err, index) => (
                <motion.div
                  key={index}
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  transition={{ delay: index * 0.05 }}
                  className="flex items-start gap-2 text-red-400"
                >
                  <span className="text-red-500/60">[{index + 1}]</span>
                  <span>{err}</span>
                </motion.div>
              ))}
            </div>
          </div>
        </motion.div>
      )}
    </motion.div>
  );
}

// ══════════════════════════════════════════════════════════════════════════════
// Helper Components
// ══════════════════════════════════════════════════════════════════════════════

function TimeStatCard({
  icon,
  label,
  value,
}: {
  icon: React.ReactNode;
  label: string;
  value: string;
}) {
  return (
    <div className="panel rounded-xl p-4 border border-grid-border/40 bg-grid-panel/40">
      <div className="flex items-center gap-2 mb-2">
        <span className="text-purple-400">{icon}</span>
        <span className="text-2xs font-mono text-grid-muted uppercase tracking-wider">
          {label}
        </span>
      </div>
      <p className="text-sm font-mono text-grid-text">{value}</p>
    </div>
  );
}

function TimelineEntry({
  entry,
  index,
}: {
  entry: { step: string; status: string; startedAt?: string; completedAt?: string };
  index: number;
}) {
  const isCompleted = entry.status === "completed";
  const isFailed = entry.status === "failed";
  const isRunning = entry.status === "running";

  return (
    <motion.div
      initial={{ opacity: 0, x: -10 }}
      animate={{ opacity: 1, x: 0 }}
      transition={{ delay: index * 0.05 }}
      className={`
        p-4 rounded-xl border transition-all duration-200
        ${isCompleted
          ? "bg-green-500/5 border-green-500/20"
          : isFailed
            ? "bg-red-500/5 border-red-500/20"
            : isRunning
              ? "bg-purple-500/10 border-purple-500/30"
              : "bg-grid-panel/40 border-grid-border/30"
        }
      `}
    >
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          {isCompleted ? (
            <CheckCircle2 className="w-4 h-4 text-green-400" />
          ) : isFailed ? (
            <XCircle className="w-4 h-4 text-red-400" />
          ) : isRunning ? (
            <motion.div
              animate={{ rotate: 360 }}
              transition={{ duration: 2, repeat: Infinity, ease: "linear" }}
            >
              <Activity className="w-4 h-4 text-purple-400" />
            </motion.div>
          ) : (
            <Clock className="w-4 h-4 text-grid-muted" />
          )}
          <span className="text-sm font-medium text-grid-text">{entry.step}</span>
        </div>
        <span
          className={`
            text-2xs font-mono px-2 py-0.5 rounded
            ${isCompleted
              ? "text-green-400 bg-green-500/10"
              : isFailed
                ? "text-red-400 bg-red-500/10"
                : isRunning
                  ? "text-purple-400 bg-purple-500/10"
                  : "text-grid-muted bg-grid-panel/40"
            }
          `}
        >
          {entry.status}
        </span>
      </div>
      {(entry.startedAt || entry.completedAt) && (
        <p className="text-2xs text-grid-dim mt-2 font-mono">
          {entry.startedAt && `Start: ${formatTimestamp(entry.startedAt)}`}
          {entry.completedAt && ` / End: ${formatTimestamp(entry.completedAt)}`}
        </p>
      )}
    </motion.div>
  );
}
