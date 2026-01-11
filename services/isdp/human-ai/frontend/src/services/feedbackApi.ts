import type { ChatMessage } from "../types/chat";

const FEEDBACK_BASE = "/api/v1/feedback";

export interface RatingPayload {
  sessionId: string;
  taskId: string;
  agentId: string;
  stars: number;
  tags?: string[];
  comment?: string;
  userId?: string;
  context?: Record<string, unknown>;
}

export interface CorrectionPayload {
  sessionId: string;
  taskId: string;
  agentId: string;
  originalSuggestion: string;
  userCorrection: string;
  fieldPath?: string;
  userId?: string;
  context?: Record<string, unknown>;
}

export interface RejectionPayload {
  sessionId: string;
  taskId: string;
  agentId: string;
  reason?: string;
  alternativeAction?: string;
  userId?: string;
  context?: Record<string, unknown>;
}

export interface FeedbackSummary {
  total: number;
  ratingsAvg: number;
  correctionRate: number;
  rejectionRate: number;
}

export interface FeedbackRecord {
  feedback_id: string;
  feedback_type: string;
  session_id: string;
  task_id: string;
  agent_id: string;
  rating?: { stars: number; tags: string[]; comment?: string };
  correction?: { original_suggestion: string; user_correction: string };
  rejection?: { reason?: string; alternative_action?: string };
  timestamp: string;
}

const mapSummary = (payload: any): FeedbackSummary => ({
  total: payload.total ?? 0,
  ratingsAvg: payload.ratings_avg ?? 0,
  correctionRate: payload.correction_rate ?? 0,
  rejectionRate: payload.rejection_rate ?? 0,
});

export const feedbackApi = {
  submitRating: async (payload: RatingPayload): Promise<void> => {
    const res = await fetch(`${FEEDBACK_BASE}/rating`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        session_id: payload.sessionId,
        task_id: payload.taskId,
        agent_id: payload.agentId,
        stars: payload.stars,
        tags: payload.tags ?? [],
        comment: payload.comment,
        user_id: payload.userId,
        context: payload.context ?? {},
      }),
    });
    if (!res.ok) throw new Error("Failed to submit rating");
  },

  submitCorrection: async (payload: CorrectionPayload): Promise<void> => {
    const res = await fetch(`${FEEDBACK_BASE}/correction`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        session_id: payload.sessionId,
        task_id: payload.taskId,
        agent_id: payload.agentId,
        original_suggestion: payload.originalSuggestion,
        user_correction: payload.userCorrection,
        field_path: payload.fieldPath,
        user_id: payload.userId,
        context: payload.context ?? {},
      }),
    });
    if (!res.ok) throw new Error("Failed to submit correction");
  },

  submitRejection: async (payload: RejectionPayload): Promise<void> => {
    const res = await fetch(`${FEEDBACK_BASE}/rejection`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        session_id: payload.sessionId,
        task_id: payload.taskId,
        agent_id: payload.agentId,
        reason: payload.reason,
        alternative_action: payload.alternativeAction,
        user_id: payload.userId,
        context: payload.context ?? {},
      }),
    });
    if (!res.ok) throw new Error("Failed to submit rejection");
  },

  getSummary: async (): Promise<FeedbackSummary> => {
    const res = await fetch(`${FEEDBACK_BASE}/summary`);
    if (!res.ok) throw new Error("Failed to load feedback summary");
    const data = await res.json();
    return mapSummary(data);
  },

  getRecent: async (limit = 20): Promise<FeedbackRecord[]> => {
    const res = await fetch(`${FEEDBACK_BASE}/recent?limit=${limit}`);
    if (!res.ok) throw new Error("Failed to load feedback");
    const data = await res.json();
    return data.items ?? [];
  },
};

export const getFeedbackTaskId = (message: ChatMessage): string => message.id;
