import { motion, AnimatePresence } from "framer-motion";
import {
  AlertCircle,
  Check,
  ChevronRight,
  Clock,
  Loader2,
  RefreshCw,
  Shield,
  X,
} from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import type { RiskLevel } from "../types";
import type { TaskQueueItem, SchedulingPlan } from "../types/scheduling";
import {
  useSchedulingStore,
  useFilteredTasks,
  useTaskCountByStatus,
} from "../stores/schedulingStore";

type FilterStatus = "all" | TaskQueueItem["status"];

export function TaskQueue() {
  const [activeFilter, setActiveFilter] = useState<FilterStatus>("all");

  // Store state and actions
  const {
    selectedPlanId,
    selectedPlan,
    isLoading,
    error,
    loadPlans,
    loadPlanDetails,
    selectPlan,
    approvePlan,
    rejectPlan,
    clearError,
  } = useSchedulingStore();

  // Get filtered tasks
  const allTasks = useFilteredTasks();
  const taskCounts = useTaskCountByStatus();

  // Filter tasks based on active filter
  const filteredTasks =
    activeFilter === "all"
      ? allTasks
      : allTasks.filter((task) => task.status === activeFilter);

  // Load plans on mount
  useEffect(() => {
    loadPlans();
  }, [loadPlans]);

  // Handle task selection
  const handleTaskClick = useCallback(
    async (taskId: string) => {
      selectPlan(taskId);
      try {
        await loadPlanDetails(taskId);
      } catch (err) {
        // Error is handled by store
      }
    },
    [selectPlan, loadPlanDetails]
  );

  // Handle refresh
  const handleRefresh = useCallback(() => {
    loadPlans();
  }, [loadPlans]);

  // Handle filter change
  const handleFilterChange = useCallback((filter: FilterStatus) => {
    setActiveFilter(filter);
  }, []);

  return (
    <div className="grid grid-cols-3 gap-6">
      {/* Task List */}
      <div className="col-span-2 space-y-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <h2 className="font-display text-lg font-bold text-white">
              调度任务队列
            </h2>
            <button
              onClick={handleRefresh}
              disabled={isLoading}
              className="p-1.5 rounded text-grid-muted hover:text-white hover:bg-grid-panel transition-colors disabled:opacity-50"
              title="刷新"
            >
              <RefreshCw
                className={`w-4 h-4 ${isLoading ? "animate-spin" : ""}`}
              />
            </button>
          </div>
          <div className="flex gap-2">
            <FilterButton
              active={activeFilter === "all"}
              onClick={() => handleFilterChange("all")}
              count={allTasks.length}
            >
              全部
            </FilterButton>
            <FilterButton
              active={activeFilter === "awaiting_approval"}
              onClick={() => handleFilterChange("awaiting_approval")}
              count={taskCounts.awaiting_approval}
            >
              待审批
            </FilterButton>
            <FilterButton
              active={activeFilter === "running"}
              onClick={() => handleFilterChange("running")}
              count={taskCounts.running}
            >
              执行中
            </FilterButton>
            <FilterButton
              active={activeFilter === "completed"}
              onClick={() => handleFilterChange("completed")}
              count={taskCounts.completed}
            >
              已完成
            </FilterButton>
          </div>
        </div>

        {/* Error Alert */}
        <AnimatePresence>
          {error && (
            <motion.div
              initial={{ opacity: 0, height: 0 }}
              animate={{ opacity: 1, height: "auto" }}
              exit={{ opacity: 0, height: 0 }}
              className="flex items-center gap-3 rounded-lg border border-grid-danger/50 bg-grid-danger/10 p-3"
            >
              <AlertCircle className="w-5 h-5 text-grid-danger flex-shrink-0" />
              <p className="flex-1 font-body text-sm text-grid-danger">{error}</p>
              <button
                onClick={clearError}
                className="p-1 text-grid-danger hover:text-white transition-colors"
              >
                <X className="w-4 h-4" />
              </button>
            </motion.div>
          )}
        </AnimatePresence>

        {/* Loading State */}
        {isLoading && allTasks.length === 0 && (
          <div className="flex items-center justify-center py-12">
            <Loader2 className="w-8 h-8 text-grid-accent animate-spin" />
          </div>
        )}

        {/* Empty State */}
        {!isLoading && filteredTasks.length === 0 && (
          <div className="flex flex-col items-center justify-center py-12 text-center">
            <div className="w-16 h-16 rounded-full bg-grid-panel flex items-center justify-center mb-4">
              <Clock className="w-8 h-8 text-grid-muted" />
            </div>
            <p className="font-body text-grid-muted">
              {activeFilter === "all"
                ? "暂无调度任务"
                : `暂无${getFilterLabel(activeFilter)}任务`}
            </p>
          </div>
        )}

        {/* Task List */}
        <div className="space-y-3">
          <AnimatePresence mode="popLayout">
            {filteredTasks.map((task, index) => (
              <motion.div
                key={task.id}
                initial={{ opacity: 0, x: -20 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0, x: 20 }}
                transition={{ delay: index * 0.05 }}
                layout
              >
                <TaskCard
                  task={task}
                  isSelected={selectedPlanId === task.id}
                  onClick={() => handleTaskClick(task.id)}
                />
              </motion.div>
            ))}
          </AnimatePresence>
        </div>
      </div>

      {/* Task Detail Panel */}
      <div className="space-y-4">
        <AnimatePresence mode="wait">
          {selectedPlanId ? (
            <TaskDetailPanel
              key={selectedPlanId}
              task={
                filteredTasks.find((t) => t.id === selectedPlanId) ||
                allTasks.find((t) => t.id === selectedPlanId)
              }
              plan={selectedPlan}
              onClose={() => selectPlan(null)}
              onApprove={() => approvePlan(selectedPlanId)}
              onReject={() => rejectPlan(selectedPlanId)}
              isLoading={isLoading}
            />
          ) : (
            <motion.div
              key="empty"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              className="flex h-96 items-center justify-center rounded-lg border border-dashed border-grid-border bg-grid-surface/50"
            >
              <p className="font-body text-sm text-grid-muted">选择任务查看详情</p>
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </div>
  );
}

function FilterButton({
  children,
  active = false,
  onClick,
  count,
}: {
  children: React.ReactNode;
  active?: boolean;
  onClick?: () => void;
  count?: number;
}) {
  return (
    <button
      onClick={onClick}
      className={`px-3 py-1.5 rounded font-body text-xs transition-all flex items-center gap-1.5 ${
        active
          ? "bg-grid-accent/20 text-grid-accent border border-grid-accent/50"
          : "bg-grid-panel text-grid-muted hover:text-white border border-grid-border"
      }`}
    >
      {children}
      {typeof count === "number" && count > 0 && (
        <span
          className={`px-1.5 py-0.5 rounded-full text-[10px] ${
            active ? "bg-grid-accent/30" : "bg-grid-border"
          }`}
        >
          {count}
        </span>
      )}
    </button>
  );
}

function TaskCard({
  task,
  isSelected,
  onClick,
}: {
  task: TaskQueueItem;
  isSelected: boolean;
  onClick: () => void;
}) {
  const statusStyles = {
    pending: "bg-grid-muted/20 text-grid-muted",
    running: "bg-grid-accent/20 text-grid-accent",
    completed: "bg-grid-success/20 text-grid-success",
    failed: "bg-grid-danger/20 text-grid-danger",
    awaiting_approval: "bg-grid-warning/20 text-grid-warning",
  };

  const statusLabels = {
    pending: "待执行",
    running: "执行中",
    completed: "已完成",
    failed: "失败",
    awaiting_approval: "待审批",
  };

  return (
    <div
      onClick={onClick}
      className={`group cursor-pointer rounded-lg border p-4 transition-all ${
        isSelected
          ? "border-grid-accent bg-grid-accent/10"
          : "border-grid-border bg-grid-surface hover:border-grid-accent/50"
      }`}
    >
      <div className="flex items-start justify-between">
        <div className="flex-1">
          <div className="flex items-center gap-3">
            <span
              className={`inline-flex items-center gap-1 rounded px-2 py-0.5 font-mono text-xs ${statusStyles[task.status]}`}
            >
              {task.status === "running" && (
                <span className="h-1.5 w-1.5 rounded-full bg-current animate-pulse" />
              )}
              {statusLabels[task.status]}
            </span>
            <RiskBadge level={task.riskLevel} />
            <span className="font-mono text-xs text-grid-muted">
              #{task.id.slice(0, 8)}
            </span>
          </div>
          <h3 className="mt-2 font-display font-semibold text-white">
            {task.name}
          </h3>
          {task.description && (
            <p className="mt-1 font-body text-sm text-grid-muted line-clamp-2">
              {task.description}
            </p>
          )}
        </div>
        <ChevronRight
          className={`w-5 h-5 transition-all ${
            isSelected
              ? "text-grid-accent translate-x-1"
              : "text-grid-muted group-hover:translate-x-1"
          }`}
        />
      </div>

      <div className="mt-4 flex items-center gap-4">
        {task.estimatedDuration > 0 && (
          <div className="flex items-center gap-1.5">
            <Clock className="w-3.5 h-3.5 text-grid-muted" />
            <span className="font-mono text-xs text-grid-muted">
              {task.estimatedDuration}分钟
            </span>
          </div>
        )}
        <div className="flex items-center gap-1.5">
          <Shield className="w-3.5 h-3.5 text-grid-muted" />
          <span className="font-mono text-xs text-grid-muted">
            AI置信度: {(task.aiConfidence * 100).toFixed(0)}%
          </span>
        </div>
        <div className="flex-1" />
        {task.affectedEquipment.length > 0 && (
          <div className="flex -space-x-1">
            {task.affectedEquipment.slice(0, 3).map((eq, i) => (
              <div
                key={i}
                className="h-6 w-6 rounded-full bg-grid-panel border border-grid-border flex items-center justify-center"
                title={eq}
              >
                <span className="font-mono text-[10px] text-grid-muted">
                  {eq[0]}
                </span>
              </div>
            ))}
            {task.affectedEquipment.length > 3 && (
              <div className="h-6 w-6 rounded-full bg-grid-panel border border-grid-border flex items-center justify-center">
                <span className="font-mono text-[10px] text-grid-muted">
                  +{task.affectedEquipment.length - 3}
                </span>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}

function RiskBadge({ level }: { level: RiskLevel }) {
  const styles = {
    low: "bg-grid-success/20 text-grid-success",
    medium: "bg-grid-warning/20 text-grid-warning",
    high: "bg-grid-danger/20 text-grid-danger",
    critical: "bg-red-900/50 text-red-400 animate-pulse",
  };

  const labels = {
    low: "低风险",
    medium: "中风险",
    high: "高风险",
    critical: "紧急",
  };

  return (
    <span
      className={`inline-flex rounded px-2 py-0.5 font-mono text-xs ${styles[level]}`}
    >
      {labels[level]}
    </span>
  );
}

function TaskDetailPanel({
  task,
  plan,
  onClose,
  onApprove,
  onReject,
  isLoading,
}: {
  task?: TaskQueueItem;
  plan: SchedulingPlan | null;
  onClose: () => void;
  onApprove: () => void;
  onReject: () => void;
  isLoading: boolean;
}) {
  const [isApproving, setIsApproving] = useState(false);
  const [isRejecting, setIsRejecting] = useState(false);

  if (!task) {
    return null;
  }

  const handleApprove = async () => {
    setIsApproving(true);
    try {
      await onApprove();
    } finally {
      setIsApproving(false);
    }
  };

  const handleReject = async () => {
    setIsRejecting(true);
    try {
      await onReject();
    } finally {
      setIsRejecting(false);
    }
  };

  // Use plan details if available, otherwise use task info
  const equipment = plan?.equipmentIds || task.affectedEquipment;
  const duration = plan
    ? plan.tasks.reduce((sum, t) => sum + t.durationMinutes, 0)
    : task.estimatedDuration;

  return (
    <motion.div
      initial={{ opacity: 0, scale: 0.95 }}
      animate={{ opacity: 1, scale: 1 }}
      exit={{ opacity: 0, scale: 0.95 }}
      className="rounded-lg border border-grid-border bg-grid-surface p-4"
    >
      <div className="flex items-center justify-between border-b border-grid-border pb-3">
        <h3 className="font-display font-bold text-white">任务详情</h3>
        <button
          onClick={onClose}
          className="text-grid-muted hover:text-white transition-colors"
        >
          <X className="w-4 h-4" />
        </button>
      </div>

      {isLoading && !plan ? (
        <div className="flex items-center justify-center py-12">
          <Loader2 className="w-6 h-6 text-grid-accent animate-spin" />
        </div>
      ) : (
        <div className="mt-4 space-y-4">
          <div>
            <p className="font-mono text-xs text-grid-muted">任务名称</p>
            <p className="font-body text-white">{task.name}</p>
          </div>

          {(plan?.description || task.description) && (
            <div>
              <p className="font-mono text-xs text-grid-muted">详细描述</p>
              <p className="font-body text-sm text-grid-muted">
                {plan?.description || task.description}
              </p>
            </div>
          )}

          {equipment.length > 0 && (
            <div>
              <p className="font-mono text-xs text-grid-muted">影响设备</p>
              <div className="mt-2 flex flex-wrap gap-2">
                {equipment.map((eq) => (
                  <span
                    key={eq}
                    className="rounded bg-grid-panel px-2 py-1 font-mono text-xs text-white border border-grid-border"
                  >
                    {eq}
                  </span>
                ))}
              </div>
            </div>
          )}

          {/* Plan Tasks */}
          {plan && plan.tasks.length > 0 && (
            <div>
              <p className="font-mono text-xs text-grid-muted mb-2">
                任务步骤 ({plan.tasks.length})
              </p>
              <div className="space-y-2 max-h-32 overflow-y-auto">
                {plan.tasks.map((t, idx) => (
                  <div
                    key={t.id}
                    className="flex items-center gap-2 text-xs font-mono"
                  >
                    <span className="w-5 h-5 rounded-full bg-grid-panel flex items-center justify-center text-grid-muted">
                      {idx + 1}
                    </span>
                    <span className="text-white flex-1 truncate">{t.name}</span>
                    <span className="text-grid-muted">{t.durationMinutes}分</span>
                  </div>
                ))}
              </div>
            </div>
          )}

          <div className="grid grid-cols-2 gap-4">
            <div>
              <p className="font-mono text-xs text-grid-muted">预计耗时</p>
              <p className="font-display text-lg text-white">{duration}分钟</p>
            </div>
            <div>
              <p className="font-mono text-xs text-grid-muted">AI置信度</p>
              <p className="font-display text-lg text-grid-accent">
                {(task.aiConfidence * 100).toFixed(0)}%
              </p>
            </div>
          </div>

          {/* Timestamps */}
          {plan && (
            <div className="grid grid-cols-2 gap-4 text-xs">
              <div>
                <p className="font-mono text-grid-muted">创建时间</p>
                <p className="text-white">
                  {new Date(plan.createdAt).toLocaleString("zh-CN")}
                </p>
              </div>
              {plan.startTime && (
                <div>
                  <p className="font-mono text-grid-muted">计划开始</p>
                  <p className="text-white">
                    {new Date(plan.startTime).toLocaleString("zh-CN")}
                  </p>
                </div>
              )}
            </div>
          )}

          {task.requiresApproval && task.status === "awaiting_approval" && (
            <div className="flex gap-3 pt-4 border-t border-grid-border">
              <button
                onClick={handleApprove}
                disabled={isApproving || isRejecting}
                className="flex-1 flex items-center justify-center gap-2 rounded-lg bg-grid-success/20 py-2.5 font-body text-sm text-grid-success hover:bg-grid-success/30 transition-colors border border-grid-success/50 disabled:opacity-50 disabled:cursor-not-allowed"
              >
                {isApproving ? (
                  <Loader2 className="w-4 h-4 animate-spin" />
                ) : (
                  <Check className="w-4 h-4" />
                )}
                批准执行
              </button>
              <button
                onClick={handleReject}
                disabled={isApproving || isRejecting}
                className="flex-1 flex items-center justify-center gap-2 rounded-lg bg-grid-danger/20 py-2.5 font-body text-sm text-grid-danger hover:bg-grid-danger/30 transition-colors border border-grid-danger/50 disabled:opacity-50 disabled:cursor-not-allowed"
              >
                {isRejecting ? (
                  <Loader2 className="w-4 h-4 animate-spin" />
                ) : (
                  <X className="w-4 h-4" />
                )}
                驳回
              </button>
            </div>
          )}
        </div>
      )}
    </motion.div>
  );
}

/**
 * Get human-readable filter label
 */
function getFilterLabel(status: TaskQueueItem["status"]): string {
  const labels: Record<TaskQueueItem["status"], string> = {
    pending: "待执行",
    running: "执行中",
    completed: "已完成",
    failed: "失败",
    awaiting_approval: "待审批",
  };
  return labels[status];
}
