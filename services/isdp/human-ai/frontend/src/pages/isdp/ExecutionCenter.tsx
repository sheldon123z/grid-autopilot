import { useEffect, useMemo, useState } from "react";
import {
  Activity,
  CheckCircle2,
  Clock,
  AlertTriangle,
  PauseCircle,
  XCircle,
} from "lucide-react";
import { useExecutionStore } from "../../stores/executionStore";
import type { ExecutionDetail, ExecutionSummary } from "../../types/execution";

const statusStyles: Record<
  string,
  { label: string; text: string; bg: string; icon: JSX.Element }
> = {
  running: {
    label: "Running",
    text: "text-grid-accent",
    bg: "bg-grid-accent/15",
    icon: <Activity className="w-3.5 h-3.5" />,
  },
  executing: {
    label: "Executing",
    text: "text-grid-accent",
    bg: "bg-grid-accent/15",
    icon: <Activity className="w-3.5 h-3.5" />,
  },
  planning: {
    label: "Planning",
    text: "text-grid-warning",
    bg: "bg-grid-warning/15",
    icon: <Clock className="w-3.5 h-3.5" />,
  },
  paused: {
    label: "Paused",
    text: "text-grid-muted",
    bg: "bg-grid-muted/20",
    icon: <PauseCircle className="w-3.5 h-3.5" />,
  },
  completed: {
    label: "Completed",
    text: "text-grid-success",
    bg: "bg-grid-success/15",
    icon: <CheckCircle2 className="w-3.5 h-3.5" />,
  },
  failed: {
    label: "Failed",
    text: "text-grid-danger",
    bg: "bg-grid-danger/15",
    icon: <XCircle className="w-3.5 h-3.5" />,
  },
  cancelled: {
    label: "Cancelled",
    text: "text-grid-muted",
    bg: "bg-grid-muted/20",
    icon: <XCircle className="w-3.5 h-3.5" />,
  },
  confirming: {
    label: "Confirming",
    text: "text-grid-warning",
    bg: "bg-grid-warning/15",
    icon: <AlertTriangle className="w-3.5 h-3.5" />,
  },
};

const sourceLabels: Record<string, string> = {
  "chat-agent": "Chat Agent",
  autopilot: "Autopilot",
};

const filters = [
  { id: "all", label: "All" },
  { id: "running", label: "Running" },
  { id: "completed", label: "Completed" },
  { id: "failed", label: "Failed" },
];

const formatTimestamp = (value?: string) =>
  value ? new Date(value).toLocaleString() : "-";

export function ExecutionCenter() {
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

  useEffect(() => {
    loadExecutions();
    startPolling();
    return () => stopPolling();
  }, [loadExecutions, startPolling, stopPolling]);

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

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="font-display text-2xl font-bold text-white">Execution Center</h1>
          <p className="text-sm text-grid-muted">
            Track background executions across chat agent and autopilot tasks.
          </p>
        </div>
        <div className="flex items-center gap-2">
          {filters.map((filter) => (
            <button
              key={filter.id}
              onClick={() => setActiveFilter(filter.id)}
              className={`px-3 py-1.5 rounded-lg text-xs font-mono transition-colors ${
                activeFilter === filter.id
                  ? "bg-grid-accent/20 text-grid-accent"
                  : "bg-grid-panel text-grid-muted hover:text-grid-text"
              }`}
            >
              {filter.label}
            </button>
          ))}
        </div>
      </div>

      {error && (
        <div className="p-4 rounded-lg bg-grid-danger/10 border border-grid-danger/30 text-grid-danger text-sm">
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 xl:grid-cols-[360px_1fr] gap-6">
        <div className="bg-grid-surface border border-grid-border rounded-xl overflow-hidden">
          <div className="p-4 border-b border-grid-border">
            <h2 className="font-display text-lg font-semibold text-white">Executions</h2>
            <p className="text-xs text-grid-muted">
              {filteredExecutions.length} items
            </p>
          </div>
          <div className="max-h-[640px] overflow-y-auto">
            {isLoading && executions.length === 0 ? (
              <div className="p-6 text-center text-grid-muted">Loading executions...</div>
            ) : filteredExecutions.length === 0 ? (
              <div className="p-6 text-center text-grid-muted">No executions found.</div>
            ) : (
              filteredExecutions.map((execution) => {
                const key = `${execution.source}:${execution.executionId}`;
                const statusStyle =
                  statusStyles[execution.status] || statusStyles.running;
                return (
                  <button
                    key={key}
                    onClick={() => selectExecution(execution)}
                    className={`w-full text-left p-4 border-b border-grid-border transition-colors hover:bg-grid-panel ${
                      selectedKey === key ? "bg-grid-panel" : ""
                    }`}
                  >
                    <div className="flex items-start justify-between gap-3">
                      <div className="min-w-0">
                        <p className="text-sm font-semibold text-grid-text truncate">
                          {execution.title || "Execution"}
                        </p>
                        <p className="text-2xs text-grid-muted">
                          {sourceLabels[execution.source]} • {execution.executionId.slice(0, 8)}
                        </p>
                      </div>
                      <span
                        className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-2xs font-medium ${statusStyle.bg} ${statusStyle.text}`}
                      >
                        {statusStyle.icon}
                        {statusStyle.label}
                      </span>
                    </div>
                    {execution.progress && (
                      <div className="mt-3">
                        <div className="flex items-center justify-between text-2xs text-grid-muted">
                          <span>{execution.progress.stepTitle || "Progress"}</span>
                          <span>{execution.progress.percentage.toFixed(0)}%</span>
                        </div>
                        <div className="mt-1 h-1.5 rounded-full bg-grid-border">
                          <div
                            className="h-1.5 rounded-full bg-grid-accent"
                            style={{ width: `${execution.progress.percentage}%` }}
                          />
                        </div>
                      </div>
                    )}
                    <p className="mt-2 text-2xs text-grid-dim">
                      Updated {formatTimestamp(execution.updatedAt)}
                    </p>
                  </button>
                );
              })
            )}
          </div>
        </div>

        <div className="bg-grid-surface border border-grid-border rounded-xl p-6">
          {!selectedExecution ? (
            <div className="flex flex-col items-center justify-center h-full text-grid-muted">
              <Activity className="w-12 h-12 mb-3 opacity-50" />
              <p>Select an execution to view details.</p>
            </div>
          ) : (
            <ExecutionDetailView
              summary={selectedExecution}
              detail={selectedDetail}
            />
          )}
        </div>
      </div>
    </div>
  );
}

interface ExecutionDetailViewProps {
  summary: ExecutionSummary;
  detail: ExecutionDetail | null;
}

function ExecutionDetailView({ summary, detail }: ExecutionDetailViewProps) {
  const statusStyle = statusStyles[summary.status] || statusStyles.running;
  const progress = detail?.summary.progress || summary.progress;

  return (
    <div className="space-y-6">
      <div className="flex items-start justify-between gap-4">
        <div>
          <h2 className="text-xl font-display font-semibold text-white">
            {summary.title || "Execution Detail"}
          </h2>
          <p className="text-xs text-grid-muted">
            {sourceLabels[summary.source]} • {summary.executionId}
          </p>
        </div>
        <span
          className={`inline-flex items-center gap-2 px-3 py-1.5 rounded-full text-xs font-semibold ${statusStyle.bg} ${statusStyle.text}`}
        >
          {statusStyle.icon}
          {statusStyle.label}
        </span>
      </div>

      {progress && (
        <div className="p-4 rounded-lg border border-grid-border bg-grid-panel/60">
          <div className="flex items-center justify-between text-xs text-grid-muted">
            <span>{progress.stepTitle || "Progress"}</span>
            <span>{progress.percentage.toFixed(0)}%</span>
          </div>
          <div className="mt-2 h-2 rounded-full bg-grid-border">
            <div
              className="h-2 rounded-full bg-grid-accent"
              style={{ width: `${progress.percentage}%` }}
            />
          </div>
          <div className="mt-2 text-2xs text-grid-dim">
            Step {progress.currentStep ?? "-"} / {progress.totalSteps ?? "-"}
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="p-4 rounded-lg border border-grid-border bg-grid-panel/60">
          <p className="text-2xs text-grid-muted">Created</p>
          <p className="text-sm text-grid-text">{formatTimestamp(summary.createdAt)}</p>
        </div>
        <div className="p-4 rounded-lg border border-grid-border bg-grid-panel/60">
          <p className="text-2xs text-grid-muted">Updated</p>
          <p className="text-sm text-grid-text">{formatTimestamp(summary.updatedAt)}</p>
        </div>
        <div className="p-4 rounded-lg border border-grid-border bg-grid-panel/60">
          <p className="text-2xs text-grid-muted">Completed</p>
          <p className="text-sm text-grid-text">{formatTimestamp(summary.completedAt)}</p>
        </div>
      </div>

      {detail?.timeline && detail.timeline.length > 0 && (
        <div>
          <h3 className="text-sm font-semibold text-grid-text mb-3">Timeline</h3>
          <div className="space-y-2">
            {detail.timeline.map((entry, index) => (
              <div
                key={`${entry.step}-${index}`}
                className="p-3 rounded-lg border border-grid-border bg-grid-panel/60"
              >
                <div className="flex items-center justify-between">
                  <p className="text-sm text-grid-text">{entry.step}</p>
                  <span className="text-2xs text-grid-muted">{entry.status}</span>
                </div>
                <p className="text-2xs text-grid-dim mt-1">
                  {entry.startedAt ? `Start: ${formatTimestamp(entry.startedAt)}` : ""}
                  {entry.completedAt ? ` • End: ${formatTimestamp(entry.completedAt)}` : ""}
                </p>
              </div>
            ))}
          </div>
        </div>
      )}

      {detail?.events && detail.events.length > 0 && (!detail.timeline || detail.timeline.length === 0) && (
        <div>
          <h3 className="text-sm font-semibold text-grid-text mb-3">Event Stream</h3>
          <div className="space-y-2">
            {detail.events.slice(-10).map((event) => (
              <div
                key={event.cursor}
                className="p-3 rounded-lg border border-grid-border bg-grid-panel/60"
              >
                <div className="flex items-center justify-between">
                  <p className="text-sm text-grid-text">{event.eventType}</p>
                  <span className="text-2xs text-grid-muted">
                    {formatTimestamp(event.timestamp)}
                  </span>
                </div>
                <p className="text-2xs text-grid-dim mt-1">
                  {JSON.stringify(event.data)}
                </p>
              </div>
            ))}
          </div>
        </div>
      )}

      {detail?.alerts && detail.alerts.length > 0 && (
        <div>
          <h3 className="text-sm font-semibold text-grid-text mb-3">Alerts</h3>
          <div className="space-y-2">
            {detail.alerts.map((alert, index) => (
              <div
                key={`${alert.message}-${index}`}
                className="p-3 rounded-lg border border-grid-border bg-grid-panel/60"
              >
                <p className="text-sm text-grid-text">{alert.message}</p>
                <p className="text-2xs text-grid-dim mt-1">
                  {alert.severity} {alert.timestamp ? `• ${formatTimestamp(alert.timestamp)}` : ""}
                </p>
              </div>
            ))}
          </div>
        </div>
      )}

      {detail?.cards && detail.cards.length > 0 && (
        <div>
          <h3 className="text-sm font-semibold text-grid-text mb-3">Output Cards</h3>
          <div className="space-y-2">
            {detail.cards.map((card, index) => (
              <div
                key={index}
                className="p-3 rounded-lg border border-grid-border bg-grid-panel/60"
              >
                <p className="text-sm text-grid-text">
                  {String((card as any).title || (card as any).card_type || "Card")}
                </p>
                <p className="text-2xs text-grid-dim mt-1">
                  {String((card as any).card_type || "")}
                </p>
              </div>
            ))}
          </div>
        </div>
      )}

      {detail?.errors && detail.errors.length > 0 && (
        <div className="p-4 rounded-lg border border-grid-danger/40 bg-grid-danger/10 text-grid-danger">
          <h3 className="text-sm font-semibold">Errors</h3>
          <ul className="mt-2 text-xs space-y-1">
            {detail.errors.map((error, index) => (
              <li key={index}>{error}</li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
