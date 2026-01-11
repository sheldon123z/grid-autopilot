import type {
  ExecutionAdapter,
  ExecutionAlert,
  ExecutionDetail,
  ExecutionProgress,
  ExecutionSummary,
  ExecutionTimelineEntry,
} from "../types/execution";
import { executionApi } from "./executionApi";

const AUTOPILOT_BASE = "/api/v1/autopilot";

const mapAutopilotProgress = (data: any): ExecutionProgress | undefined => {
  const progress = data?.progress || {};
  const totalSteps = progress.total_steps ?? data?.task_graph?.nodes ?? undefined;
  const completedSteps =
    progress.completed_steps ?? progress.current_step?.order ?? data?.completed_steps;
  const percentageFromSteps =
    totalSteps && completedSteps ? (completedSteps / totalSteps) * 100 : undefined;

  const percentage =
    progress.percentage ?? data?.completion_percentage ?? percentageFromSteps ?? 0;

  return {
    percentage,
    currentStep: progress.current_step?.order ?? completedSteps,
    totalSteps,
    stepTitle: progress.current_step?.name ?? progress.current_step?.title,
  };
};

const mapAutopilotTimeline = (data: any): ExecutionTimelineEntry[] => {
  const timeline = data?.timeline || [];
  return timeline.map((entry: any) => ({
    step: entry.step || entry.name || "",
    status: entry.status || "",
    startedAt: entry.started_at,
    completedAt: entry.completed_at,
  }));
};

const mapAutopilotAlerts = (data: any): ExecutionAlert[] => {
  const alerts = data?.alerts || [];
  return alerts.map((alert: any) => ({
    message: alert.message || alert.description || "",
    severity: alert.severity || "warning",
    timestamp: alert.timestamp,
  }));
};

const unwrapResponse = async (response: Response) => {
  const json = await response.json().catch(() => null);
  if (!response.ok) {
    const detail = json?.detail || json?.message || "Request failed";
    throw new Error(detail);
  }
  return json?.data ?? json;
};

const mapAutopilotSummary = (task: any): ExecutionSummary => {
  const progress = mapAutopilotProgress(task);
  return {
    executionId: task.task_id ?? task.id ?? "unknown",
    sessionId: task.session_id ?? task.task_id ?? task.id ?? "unknown",
    source: "autopilot",
    sourceRef: task.task_id ?? task.id,
    title: task.title || task.task_type || `Autopilot ${task.task_id ?? "task"}`,
    status: task.status || "unknown",
    createdAt: task.created_at || task.started_at || new Date().toISOString(),
    updatedAt: task.updated_at || task.started_at || new Date().toISOString(),
    completedAt: task.completed_at,
    progress,
  };
};

const listAutopilotExecutions = async (): Promise<ExecutionSummary[]> => {
  const response = await fetch(`${AUTOPILOT_BASE}/tasks`);
  if (!response.ok) {
    return [];
  }
  const data = await unwrapResponse(response);
  const tasks = data?.tasks || data?.items || data || [];
  if (!Array.isArray(tasks)) {
    return [];
  }
  return tasks.map(mapAutopilotSummary);
};

const getAutopilotDetail = async (executionId: string): Promise<ExecutionDetail | null> => {
  const response = await fetch(`${AUTOPILOT_BASE}/tasks/${executionId}`);
  if (!response.ok) {
    return null;
  }
  const data = await unwrapResponse(response);
  const summary = mapAutopilotSummary({ ...data, task_id: executionId });
  return {
    summary,
    timeline: mapAutopilotTimeline(data),
    alerts: mapAutopilotAlerts(data),
  };
};

export const chatExecutionAdapter: ExecutionAdapter = {
  source: "chat-agent",
  listExecutions: () => executionApi.listExecutions(),
  getExecutionDetail: async (executionId: string) => {
    const detail = await executionApi.getExecutionDetail(executionId);
    if (!detail) return null;
    const eventsBatch = await executionApi.getExecutionEvents(executionId, 0);
    return {
      ...detail,
      events: eventsBatch.events,
    };
  },
  getExecutionEvents: (executionId: string, afterCursor = 0) =>
    executionApi.getExecutionEvents(executionId, afterCursor),
};

export const autopilotExecutionAdapter: ExecutionAdapter = {
  source: "autopilot",
  listExecutions: listAutopilotExecutions,
  getExecutionDetail: getAutopilotDetail,
};

export const executionAdapters: ExecutionAdapter[] = [
  chatExecutionAdapter,
  autopilotExecutionAdapter,
];

export const getAdapterForSource = (source: ExecutionSummary["source"]) =>
  executionAdapters.find((adapter) => adapter.source === source) || null;
