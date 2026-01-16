// ============================================
// Agent Execution Store - Execution Tracking
// ============================================

import { create } from "zustand";
import { eventBus, EventTopics } from "../../../core/events";

// ============================================
// Types
// ============================================

export interface AgentExecution {
  id: string;
  agentId: string;
  status: "pending" | "running" | "completed" | "failed" | "cancelled";
  startTime: number;
  endTime?: number;
  result?: any;
  error?: string;
  progress?: number;
  metadata?: Record<string, unknown>;
}

interface ExecutionStoreState {
  // State
  executions: Record<string, AgentExecution>;
  activeExecutions: string[];
  completedExecutions: string[];

  // Actions
  startExecution: (agentId: string, metadata?: Record<string, unknown>) => string;
  updateExecution: (executionId: string, update: Partial<AgentExecution>) => void;
  setProgress: (executionId: string, progress: number) => void;
  completeExecution: (executionId: string, result: any) => void;
  failExecution: (executionId: string, error: string | Error) => void;
  cancelExecution: (executionId: string) => void;
  getExecution: (executionId: string) => AgentExecution | null;
  getActiveExecutions: () => AgentExecution[];
  clearCompletedExecutions: () => void;
}

// ============================================
// Helper Functions
// ============================================

function generateExecutionId(): string {
  return `exec-${Date.now()}-${Math.random().toString(36).slice(2, 11)}`;
}

// ============================================
// Execution Store
// ============================================

export const useExecutionStore = create<ExecutionStoreState>()((set, get) => ({
  // Initial state
  executions: {},
  activeExecutions: [],
  completedExecutions: [],

  // ========================================
  // Execution Management
  // ========================================

  startExecution: (agentId: string, metadata?: Record<string, unknown>) => {
    const executionId = generateExecutionId();
    const execution: AgentExecution = {
      id: executionId,
      agentId,
      status: "running",
      startTime: Date.now(),
      progress: 0,
      metadata,
    };

    set((state) => ({
      executions: { ...state.executions, [executionId]: execution },
      activeExecutions: [...state.activeExecutions, executionId],
    }));

    // Publish event
    eventBus.publish(EventTopics.AGENT_EXECUTION_STARTED, { executionId, agentId });

    console.log(`[ExecutionStore] Started execution: ${executionId} for agent: ${agentId}`);

    return executionId;
  },

  updateExecution: (executionId: string, update: Partial<AgentExecution>) => {
    set((state) => ({
      executions: {
        ...state.executions,
        [executionId]: {
          ...state.executions[executionId],
          ...update,
        },
      },
    }));

    // Publish event
    eventBus.publish(EventTopics.AGENT_EXECUTION_UPDATED, { executionId, update });
  },

  setProgress: (executionId: string, progress: number) => {
    set((state) => ({
      executions: {
        ...state.executions,
        [executionId]: {
          ...state.executions[executionId],
          progress: Math.max(0, Math.min(100, progress)),
        },
      },
    }));
  },

  completeExecution: (executionId: string, result: any) => {
    set((state) => ({
      executions: {
        ...state.executions,
        [executionId]: {
          ...state.executions[executionId],
          status: "completed",
          endTime: Date.now(),
          progress: 100,
          result,
        },
      },
      activeExecutions: state.activeExecutions.filter((id) => id !== executionId),
      completedExecutions: [...state.completedExecutions, executionId],
    }));

    // Publish event
    eventBus.publish(EventTopics.AGENT_EXECUTION_COMPLETED, { executionId, result });

    console.log(`[ExecutionStore] Completed execution: ${executionId}`);
  },

  failExecution: (executionId: string, error: string | Error) => {
    const errorMessage = error instanceof Error ? error.message : error;

    set((state) => ({
      executions: {
        ...state.executions,
        [executionId]: {
          ...state.executions[executionId],
          status: "failed",
          endTime: Date.now(),
          error: errorMessage,
        },
      },
      activeExecutions: state.activeExecutions.filter((id) => id !== executionId),
    }));

    // Publish event
    eventBus.publish(EventTopics.AGENT_EXECUTION_FAILED, { executionId, error: new Error(errorMessage) });

    console.error(`[ExecutionStore] Failed execution: ${executionId}`, errorMessage);
  },

  cancelExecution: (executionId: string) => {
    set((state) => ({
      executions: {
        ...state.executions,
        [executionId]: {
          ...state.executions[executionId],
          status: "cancelled",
          endTime: Date.now(),
        },
      },
      activeExecutions: state.activeExecutions.filter((id) => id !== executionId),
    }));

    // Publish event
    eventBus.publish(EventTopics.AGENT_EXECUTION_CANCELLED, { executionId });

    console.log(`[ExecutionStore] Cancelled execution: ${executionId}`);
  },

  getExecution: (executionId: string) => {
    return get().executions[executionId] || null;
  },

  getActiveExecutions: () => {
    const { executions, activeExecutions } = get();
    return activeExecutions
      .map((id) => executions[id])
      .filter(Boolean);
  },

  clearCompletedExecutions: () => {
    const { executions, completedExecutions } = get();
    const newExecutions = { ...executions };

    completedExecutions.forEach((id) => {
      delete newExecutions[id];
    });

    set({
      executions: newExecutions,
      completedExecutions: [],
    });

    console.log(`[ExecutionStore] Cleared ${completedExecutions.length} completed executions`);
  },
}));
