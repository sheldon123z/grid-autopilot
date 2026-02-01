// ============================================
// Agent Feedback Store - RLHF Feedback
// ============================================

import { create } from "zustand";
import { persist, createJSONStorage } from "zustand/middleware";
import { httpClient } from "../../../core/http";
import { eventBus, EventTopics } from "../../../core/events";

// ============================================
// Types
// ============================================

export interface Feedback {
  id: string;
  executionId: string;
  type: "rating" | "correction" | "rejection";
  value: number | string;
  timestamp: number;
  comment?: string;
  metadata?: Record<string, unknown>;
}

interface FeedbackStoreState {
  // State
  feedbacks: Feedback[];
  pendingSync: string[]; // feedback IDs pending sync to backend

  // Actions
  submitRating: (executionId: string, rating: number, comment?: string) => void;
  submitCorrection: (executionId: string, correction: string, comment?: string) => void;
  submitRejection: (executionId: string, reason: string, comment?: string) => void;
  getFeedbacks: (executionId: string) => Feedback[];
  getExecutionRating: (executionId: string) => number | null;
  syncFeedback: (feedbackId: string) => Promise<void>;
  syncAllPending: () => Promise<void>;
}

// ============================================
// Helper Functions
// ============================================

function generateFeedbackId(): string {
  return `fb-${Date.now()}-${Math.random().toString(36).slice(2, 11)}`;
}

// ============================================
// Feedback Store
// ============================================

export const useFeedbackStore = create<FeedbackStoreState>()(
  persist(
    (set, get) => ({
      // Initial state
      feedbacks: [],
      pendingSync: [],

      // ========================================
      // Feedback Submission
      // ========================================

      submitRating: (executionId: string, rating: number, comment?: string) => {
        const feedback: Feedback = {
          id: generateFeedbackId(),
          executionId,
          type: "rating",
          value: Math.max(1, Math.min(5, rating)),
          timestamp: Date.now(),
          comment,
        };

        set((state) => ({
          feedbacks: [...state.feedbacks, feedback],
          pendingSync: [...state.pendingSync, feedback.id],
        }));

        // Publish event
        eventBus.publish(EventTopics.AGENT_FEEDBACK_SUBMITTED, {
          executionId,
          feedback,
        });

        // Async sync to backend
        get().syncFeedback(feedback.id);

        console.log(`[FeedbackStore] Submitted rating: ${rating} for execution: ${executionId}`);
      },

      submitCorrection: (executionId: string, correction: string, comment?: string) => {
        const feedback: Feedback = {
          id: generateFeedbackId(),
          executionId,
          type: "correction",
          value: correction,
          timestamp: Date.now(),
          comment,
        };

        set((state) => ({
          feedbacks: [...state.feedbacks, feedback],
          pendingSync: [...state.pendingSync, feedback.id],
        }));

        // Publish event
        eventBus.publish(EventTopics.AGENT_FEEDBACK_SUBMITTED, {
          executionId,
          feedback,
        });

        // Async sync to backend
        get().syncFeedback(feedback.id);

        console.log(`[FeedbackStore] Submitted correction for execution: ${executionId}`);
      },

      submitRejection: (executionId: string, reason: string, comment?: string) => {
        const feedback: Feedback = {
          id: generateFeedbackId(),
          executionId,
          type: "rejection",
          value: reason,
          timestamp: Date.now(),
          comment,
        };

        set((state) => ({
          feedbacks: [...state.feedbacks, feedback],
          pendingSync: [...state.pendingSync, feedback.id],
        }));

        // Publish event
        eventBus.publish(EventTopics.AGENT_FEEDBACK_SUBMITTED, {
          executionId,
          feedback,
        });

        // Async sync to backend
        get().syncFeedback(feedback.id);

        console.log(`[FeedbackStore] Submitted rejection for execution: ${executionId}`);
      },

      // ========================================
      // Feedback Queries
      // ========================================

      getFeedbacks: (executionId: string) => {
        return get().feedbacks.filter((f) => f.executionId === executionId);
      },

      getExecutionRating: (executionId: string) => {
        const { feedbacks } = get();
        const rating = feedbacks.find(
          (f) => f.executionId === executionId && f.type === "rating"
        );
        return rating ? (rating.value as number) : null;
      },

      // ========================================
      // Backend Sync
      // ========================================

      syncFeedback: async (feedbackId: string) => {
        const { feedbacks, pendingSync } = get();
        const feedback = feedbacks.find((f) => f.id === feedbackId);

        if (!feedback) {
          console.warn(`[FeedbackStore] Feedback not found: ${feedbackId}`);
          return;
        }

        try {
          await httpClient.post("/isdp/feedback", {
            execution_id: feedback.executionId,
            type: feedback.type,
            value: feedback.value,
            comment: feedback.comment,
            timestamp: feedback.timestamp,
          });

          // Remove from pending sync
          set({
            pendingSync: pendingSync.filter((id) => id !== feedbackId),
          });

          console.log(`[FeedbackStore] Synced feedback: ${feedbackId}`);
        } catch (error) {
          console.error(`[FeedbackStore] Failed to sync feedback: ${feedbackId}`, error);
          // Keep in pending sync for retry
        }
      },

      syncAllPending: async () => {
        const { pendingSync } = get();

        console.log(`[FeedbackStore] Syncing ${pendingSync.length} pending feedbacks`);

        await Promise.allSettled(
          pendingSync.map((id) => get().syncFeedback(id))
        );
      },
    }),
    {
      name: "grid-autopilot-agent-feedback",
      storage: createJSONStorage(() => localStorage),
    }
  )
);

// ========================================
// Auto-sync on page visibility
// ========================================

// Store handler reference for cleanup (HMR, tests)
let visibilityHandler: (() => void) | null = null;

function setupVisibilitySync(): void {
  if (typeof document === "undefined" || visibilityHandler) return;

  visibilityHandler = () => {
    if (!document.hidden) {
      const store = useFeedbackStore.getState();
      if (store.pendingSync.length > 0) {
        store.syncAllPending();
      }
    }
  };
  document.addEventListener("visibilitychange", visibilityHandler);
}

/**
 * Cleanup function for tests and HMR
 * Removes the visibility change listener
 */
export function cleanupFeedbackStore(): void {
  if (visibilityHandler) {
    document.removeEventListener("visibilitychange", visibilityHandler);
    visibilityHandler = null;
  }
}

// Initialize on module load
setupVisibilitySync();
