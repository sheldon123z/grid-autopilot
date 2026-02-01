export type ExecutionSource = "chat-agent" | "autopilot";

export type ExecutionStatus =
  | "idle"
  | "routing"
  | "planning"
  | "executing"
  | "observing"
  | "confirming"
  | "formatting"
  | "delivering"
  | "paused"
  | "running"
  | "completed"
  | "failed"
  | "cancelled"
  | "waiting_confirmation";

export interface ExecutionProgress {
  percentage: number;
  currentStep?: number;
  totalSteps?: number;
  stepTitle?: string;
}

export interface ExecutionSummary {
  executionId: string;
  sessionId: string;
  userId?: string;
  source: ExecutionSource;
  sourceRef?: string;
  title?: string;
  status: ExecutionStatus | string;
  createdAt: string;
  updatedAt: string;
  completedAt?: string;
  progress?: ExecutionProgress;
}

export interface ExecutionEvent {
  cursor: number;
  eventType: string;
  timestamp: string;
  data: Record<string, unknown>;
}

export interface ExecutionTimelineEntry {
  step: string;
  status: string;
  startedAt?: string;
  completedAt?: string;
}

export interface ExecutionAlert {
  message: string;
  severity: "info" | "warning" | "critical";
  timestamp?: string;
}

export interface ExecutionDetail {
  summary: ExecutionSummary;
  cards?: Array<Record<string, unknown>>;
  errors?: string[];
  finalResponse?: string;
  events?: ExecutionEvent[];
  timeline?: ExecutionTimelineEntry[];
  alerts?: ExecutionAlert[];
}

export interface ExecutionEventBatch {
  events: ExecutionEvent[];
  nextCursor: number;
}

export interface ExecutionAdapter {
  source: ExecutionSource;
  listExecutions: () => Promise<ExecutionSummary[]>;
  getExecutionDetail: (executionId: string) => Promise<ExecutionDetail | null>;
  getExecutionEvents?: (
    executionId: string,
    afterCursor?: number
  ) => Promise<ExecutionEventBatch>;
}

export interface ExecutionNotification {
  id: string;
  executionId: string;
  source: ExecutionSource;
  title: string;
  message: string;
  status: ExecutionStatus | string;
  createdAt: string;
  read: boolean;
}
