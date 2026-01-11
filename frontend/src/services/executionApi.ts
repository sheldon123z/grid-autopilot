import type {
  ExecutionDetail,
  ExecutionEventBatch,
  ExecutionProgress,
  ExecutionSummary,
} from "../types/execution";

const API_BASE = "/api/v1/agent/executions";

interface ExecutionSummaryResponse {
  execution_id: string;
  session_id: string;
  user_id?: string;
  source?: string;
  source_ref?: string;
  title?: string;
  status: string;
  created_at: string;
  updated_at: string;
  completed_at?: string;
  progress?: {
    percentage: number;
    current_step?: number;
    total_steps?: number;
    step_title?: string;
  };
}

interface ExecutionDetailResponse {
  summary: ExecutionSummaryResponse;
  cards?: Array<Record<string, unknown>>;
  errors?: string[];
  final_response?: string;
}

interface ExecutionEventBatchResponse {
  events: Array<{
    cursor: number;
    event_type: string;
    timestamp: string;
    data: Record<string, unknown>;
  }>;
  next_cursor: number;
}

const mapProgress = (
  progress?: ExecutionSummaryResponse["progress"]
): ExecutionProgress | undefined => {
  if (!progress) return undefined;
  return {
    percentage: progress.percentage ?? 0,
    currentStep: progress.current_step,
    totalSteps: progress.total_steps,
    stepTitle: progress.step_title,
  };
};

const mapSummary = (data: ExecutionSummaryResponse): ExecutionSummary => ({
  executionId: data.execution_id,
  sessionId: data.session_id,
  userId: data.user_id,
  source: (data.source || "chat-agent") as ExecutionSummary["source"],
  sourceRef: data.source_ref,
  title: data.title,
  status: data.status,
  createdAt: data.created_at,
  updatedAt: data.updated_at,
  completedAt: data.completed_at,
  progress: mapProgress(data.progress),
});

export const executionApi = {
  listExecutions: async (): Promise<ExecutionSummary[]> => {
    const response = await fetch(API_BASE);
    if (!response.ok) {
      throw new Error("Failed to load executions");
    }
    const json = (await response.json()) as ExecutionSummaryResponse[];
    return json.map(mapSummary);
  },

  getExecutionDetail: async (executionId: string): Promise<ExecutionDetail | null> => {
    const response = await fetch(`${API_BASE}/${executionId}/detail`);
    if (!response.ok) {
      return null;
    }
    const json = (await response.json()) as ExecutionDetailResponse;
    return {
      summary: mapSummary(json.summary),
      cards: json.cards || [],
      errors: json.errors || [],
      finalResponse: json.final_response || undefined,
    };
  },

  getExecutionEvents: async (
    executionId: string,
    afterCursor = 0
  ): Promise<ExecutionEventBatch> => {
    const response = await fetch(
      `${API_BASE}/${executionId}/events?after_cursor=${afterCursor}`
    );
    if (!response.ok) {
      return { events: [], nextCursor: afterCursor };
    }
    const json = (await response.json()) as ExecutionEventBatchResponse;
    return {
      events: json.events.map((event) => ({
        cursor: event.cursor,
        eventType: event.event_type,
        timestamp: event.timestamp,
        data: event.data,
      })),
      nextCursor: json.next_cursor,
    };
  },

  startBackgroundExecution: async (payload: {
    message: string;
    sessionId?: string;
    userId?: string;
  }): Promise<ExecutionSummary> => {
    const response = await fetch(`${API_BASE}/async`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        message: payload.message,
        session_id: payload.sessionId,
        user_id: payload.userId,
      }),
    });
    if (!response.ok) {
      const error = await response.json().catch(() => ({ detail: "Failed" }));
      throw new Error(error.detail || "Failed to start execution");
    }
    const json = (await response.json()) as ExecutionSummaryResponse;
    return mapSummary(json);
  },
};
