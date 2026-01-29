/**
 * Agent Store - Zustand state management for agent monitoring and interaction
 *
 * Manages:
 * - Active agent sessions list (polling-based monitoring)
 * - Real-time WebSocket state (streaming interaction)
 * - Human intervention requests
 * - Agent phase tracking
 * - Tool call history
 * - Agent logs streaming
 */

import { create } from "zustand";
import { subscribeWithSelector, persist, createJSONStorage } from "zustand/middleware";
import { agentApi, AgentPollingManager } from "../services/agentApi";
import type {
  AgentSession,
  AgentExecutionState,
  AgentLogEntry,
  AgentToolCall,
} from "../types/agent";
import { mapSessionToExecution } from "../types/agent";
import type { AgentType } from "../types";

// ============================================
// Types for WebSocket/Streaming State
// ============================================

/**
 * Message from agent (for real-time chat)
 */
export interface AgentMessage {
  id: string;
  role: 'user' | 'assistant' | 'system' | 'tool';
  content: string;
  agent?: string;
  timestamp: string;
  metadata?: Record<string, unknown>;
}

/**
 * Human intervention request
 */
export interface InterventionRequest {
  id: string;
  reason: string;
  options: string[];
  context?: Record<string, unknown>;
  timeout?: number;
  createdAt: string;
}

/**
 * Supervisor phase for multi-agent orchestration
 */
export type SupervisorPhase =
  | 'idle'
  | 'analyzing'
  | 'dispatching'
  | 'executing'
  | 'waiting_human'
  | 'aggregating'
  | 'completed'
  | 'failed'
  | 'cancelled';

/**
 * Individual agent execution info
 */
export interface AgentExecInfo {
  agentName: string;
  status: 'pending' | 'running' | 'completed' | 'failed';
  startedAt?: string;
  completedAt?: string;
  result?: unknown;
  error?: string;
}

// ============================================
// Store Interface
// ============================================

interface AgentState {
  // ============================================
  // Monitoring State (Polling-based)
  // ============================================

  // Agent sessions
  agents: AgentExecutionState[];
  agentsBySessionId: Record<string, AgentExecutionState>;

  // Loading states
  isLoading: boolean;
  isPolling: boolean;
  error: string | null;

  // Polling configuration
  pollingInterval: number;
  pollingManager: AgentPollingManager | null;

  // Selected agent for detail view
  selectedAgentId: string | null;

  // Tool calls history (across all agents)
  recentToolCalls: AgentToolCall[];
  maxToolCallsHistory: number;

  // Logs (can be filtered by agent)
  logs: AgentLogEntry[];
  maxLogsHistory: number;

  // ============================================
  // Interaction State (WebSocket/Streaming)
  // ============================================

  // Current session ID for real-time interaction
  activeSessionId: string | null;

  // Supervisor orchestration phase
  phase: SupervisorPhase;

  // Messages in current conversation
  messages: AgentMessage[];

  // Active sub-agent executions
  agentExecutions: Record<string, AgentExecInfo>;

  // Human intervention state
  intervention: InterventionRequest | null;

  // TodoList progress (from supervisor)
  todoProgress: {
    completed: number;
    total: number;
    items: Array<{
      id: string;
      subject: string;
      status: 'pending' | 'in_progress' | 'completed' | 'blocked';
    }>;
  } | null;

  // ============================================
  // Monitoring Actions
  // ============================================
  loadAgents: () => Promise<void>;
  loadAgent: (sessionId: string) => Promise<void>;
  startPolling: () => void;
  stopPolling: () => void;
  setPollingInterval: (interval: number) => void;
  selectAgent: (sessionId: string | null) => void;
  clearError: () => void;
  addLog: (log: AgentLogEntry) => void;
  addToolCall: (toolCall: AgentToolCall) => void;
  reset: () => void;

  // ============================================
  // Interaction Actions (for WebSocket hooks)
  // ============================================

  /** Set the active session ID */
  setActiveSession: (sessionId: string | null) => void;

  /** Update supervisor phase */
  setAgentPhase: (phase: SupervisorPhase | string) => void;

  /** Add a message to the conversation */
  addAgentMessage: (message: Omit<AgentMessage, 'id' | 'timestamp'>) => void;

  /** Set human intervention request */
  setIntervention: (intervention: Omit<InterventionRequest, 'createdAt'> | null) => void;

  /** Clear intervention (after resolution) */
  clearIntervention: () => void;

  /** Update agent execution info */
  updateAgentExecution: (agentName: string, info: Partial<AgentExecInfo>) => void;

  /** Update todo progress */
  setTodoProgress: (progress: AgentState['todoProgress']) => void;

  /** Clear messages and start fresh conversation */
  clearMessages: () => void;

  /** Reset interaction state (keep monitoring state) */
  resetInteraction: () => void;
}

// ============================================
// Initial State
// ============================================

const initialMonitoringState = {
  agents: [],
  agentsBySessionId: {},
  isLoading: false,
  isPolling: false,
  error: null,
  pollingInterval: 2000,
  pollingManager: null,
  selectedAgentId: null,
  recentToolCalls: [],
  maxToolCallsHistory: 100,
  logs: [],
  maxLogsHistory: 500,
};

const initialInteractionState = {
  activeSessionId: null,
  phase: 'idle' as SupervisorPhase,
  messages: [],
  agentExecutions: {},
  intervention: null,
  todoProgress: null,
};

const initialState = {
  ...initialMonitoringState,
  ...initialInteractionState,
};

/**
 * Generate unique ID for messages
 */
function generateMessageId(): string {
  return `msg_${Date.now()}_${Math.random().toString(36).substring(2, 9)}`;
}

// ============================================
// Helper Functions
// ============================================

/**
 * Infer agent type from session data
 */
function inferAgentType(session: AgentSession): AgentType {
  // Check request_id patterns or metadata for agent type
  const requestId = session.request_id.toLowerCase();

  if (requestId.includes("diag") || requestId.includes("fault")) {
    return "diagnosis";
  }
  if (requestId.includes("decision") || requestId.includes("decide")) {
    return "decision";
  }
  if (requestId.includes("exec") || requestId.includes("run")) {
    return "execution";
  }

  // Default to scheduling
  return "scheduling";
}

/**
 * Extract new tool calls from session update
 */
function extractNewToolCalls(
  oldExecution: AgentExecutionState | undefined,
  newExecution: AgentExecutionState
): AgentToolCall[] {
  if (!oldExecution) {
    return newExecution.toolCalls;
  }

  const oldIds = new Set(oldExecution.toolCalls.map((tc) => tc.id));
  return newExecution.toolCalls.filter((tc) => !oldIds.has(tc.id));
}

/**
 * Extract new logs from session update
 */
function extractNewLogs(
  oldExecution: AgentExecutionState | undefined,
  newExecution: AgentExecutionState
): AgentLogEntry[] {
  if (!oldExecution) {
    return newExecution.logs;
  }

  const oldCount = oldExecution.logs.length;
  return newExecution.logs.slice(oldCount);
}

// ============================================
// Persisted State Keys (for sessionStorage)
// ============================================

/**
 * Keys to persist in sessionStorage for session recovery
 * This allows users to refresh the page without losing their agent conversation
 */
const PERSISTED_KEYS = [
  'activeSessionId',
  'phase',
  'messages',
  'intervention',
  'todoProgress',
  'agentExecutions',
] as const;

type PersistedState = Pick<AgentState, typeof PERSISTED_KEYS[number]>;

// ============================================
// Store Creation with sessionStorage persistence
// ============================================

export const useAgentStore = create<AgentState>()(
  subscribeWithSelector(
    persist(
      (set, get) => ({
        ...initialState,

    /**
     * Load all active agent sessions
     */
    loadAgents: async () => {
      set({ isLoading: true, error: null });

      try {
        const sessions = await agentApi.getActiveSessions();
        const agents = sessions.map((session) =>
          mapSessionToExecution(session, inferAgentType(session))
        );

        const agentsBySessionId: Record<string, AgentExecutionState> = {};
        agents.forEach((agent) => {
          agentsBySessionId[agent.sessionId] = agent;
        });

        set({
          agents,
          agentsBySessionId,
          isLoading: false,
        });
      } catch (error) {
        set({
          error: (error as Error).message,
          isLoading: false,
        });
      }
    },

    /**
     * Load a single agent session by ID
     */
    loadAgent: async (sessionId: string) => {
      try {
        const session = await agentApi.getSession(sessionId);
        const agentType = inferAgentType(session);
        const execution = mapSessionToExecution(session, agentType);

        set((state) => {
          const oldExecution = state.agentsBySessionId[sessionId];

          // Extract new tool calls and logs
          const newToolCalls = extractNewToolCalls(oldExecution, execution);
          const newLogs = extractNewLogs(oldExecution, execution);

          // Update agents list
          const existingIndex = state.agents.findIndex(
            (a) => a.sessionId === sessionId
          );
          const updatedAgents =
            existingIndex >= 0
              ? state.agents.map((a, i) =>
                  i === existingIndex ? execution : a
                )
              : [...state.agents, execution];

          // Append new items to history, keeping within limits
          const updatedToolCalls = [
            ...state.recentToolCalls,
            ...newToolCalls,
          ].slice(-state.maxToolCallsHistory);

          const updatedLogs = [...state.logs, ...newLogs].slice(
            -state.maxLogsHistory
          );

          return {
            agents: updatedAgents,
            agentsBySessionId: {
              ...state.agentsBySessionId,
              [sessionId]: execution,
            },
            recentToolCalls: updatedToolCalls,
            logs: updatedLogs,
          };
        });
      } catch (error) {
        // Only set error if it's significant (not just 404)
        if (!(error as Error).message.includes("not found")) {
          set({ error: (error as Error).message });
        }
      }
    },

    /**
     * Start polling for agent updates
     */
    startPolling: () => {
      const state = get();
      if (state.isPolling) return;

      const pollingManager = new AgentPollingManager({
        interval: state.pollingInterval,
        onUpdate: (sessions) => {
          const agents = sessions.map((session) =>
            mapSessionToExecution(session, inferAgentType(session))
          );

          const agentsBySessionId: Record<string, AgentExecutionState> = {};
          agents.forEach((agent) => {
            agentsBySessionId[agent.sessionId] = agent;
          });

          // Extract new tool calls and logs from all updates
          const currentState = get();
          const allNewToolCalls: AgentToolCall[] = [];
          const allNewLogs: AgentLogEntry[] = [];

          agents.forEach((agent) => {
            const oldAgent = currentState.agentsBySessionId[agent.sessionId];
            allNewToolCalls.push(...extractNewToolCalls(oldAgent, agent));
            allNewLogs.push(...extractNewLogs(oldAgent, agent));
          });

          set((s) => ({
            agents,
            agentsBySessionId,
            recentToolCalls: [...s.recentToolCalls, ...allNewToolCalls].slice(
              -s.maxToolCallsHistory
            ),
            logs: [...s.logs, ...allNewLogs].slice(-s.maxLogsHistory),
          }));
        },
        onError: (error) => {
          console.error("Agent polling error:", error);
          // Don't set error state for transient polling errors
        },
      });

      pollingManager.startGlobalPolling();

      set({
        pollingManager,
        isPolling: true,
      });
    },

    /**
     * Stop polling for agent updates
     */
    stopPolling: () => {
      const state = get();
      if (state.pollingManager) {
        state.pollingManager.stopAll();
      }

      set({
        pollingManager: null,
        isPolling: false,
      });
    },

    /**
     * Update polling interval (requires restart to take effect)
     */
    setPollingInterval: (interval: number) => {
      const state = get();
      const wasPolling = state.isPolling;

      if (wasPolling) {
        state.stopPolling();
      }

      set({ pollingInterval: interval });

      if (wasPolling) {
        // Need to call startPolling after state update
        setTimeout(() => get().startPolling(), 0);
      }
    },

    /**
     * Select an agent for detail view
     */
    selectAgent: (sessionId: string | null) => {
      set({ selectedAgentId: sessionId });
    },

    /**
     * Clear error state
     */
    clearError: () => {
      set({ error: null });
    },

    /**
     * Add a log entry
     */
    addLog: (log: AgentLogEntry) => {
      set((state) => ({
        logs: [...state.logs, log].slice(-state.maxLogsHistory),
      }));
    },

    /**
     * Add a tool call
     */
    addToolCall: (toolCall: AgentToolCall) => {
      set((state) => ({
        recentToolCalls: [...state.recentToolCalls, toolCall].slice(
          -state.maxToolCallsHistory
        ),
      }));
    },

    /**
     * Reset store to initial state
     */
    reset: () => {
      const state = get();
      if (state.pollingManager) {
        state.pollingManager.stopAll();
      }
      set(initialState);
    },

    // ============================================
    // Interaction Actions
    // ============================================

    /**
     * Set active session ID for real-time interaction
     */
    setActiveSession: (sessionId: string | null) => {
      set({ activeSessionId: sessionId });
    },

    /**
     * Update supervisor phase
     */
    setAgentPhase: (phase: SupervisorPhase | string) => {
      // Validate phase is a valid SupervisorPhase
      const validPhases: SupervisorPhase[] = [
        'idle', 'analyzing', 'dispatching', 'executing',
        'waiting_human', 'aggregating', 'completed', 'failed', 'cancelled'
      ];

      const normalizedPhase = validPhases.includes(phase as SupervisorPhase)
        ? (phase as SupervisorPhase)
        : 'executing'; // Default fallback for unknown phases

      set({ phase: normalizedPhase });
    },

    /**
     * Add a message to the conversation
     */
    addAgentMessage: (message: Omit<AgentMessage, 'id' | 'timestamp'>) => {
      const newMessage: AgentMessage = {
        ...message,
        id: generateMessageId(),
        timestamp: new Date().toISOString(),
      };

      set((state) => ({
        messages: [...state.messages, newMessage],
      }));
    },

    /**
     * Set human intervention request
     */
    setIntervention: (intervention: Omit<InterventionRequest, 'createdAt'> | null) => {
      if (intervention === null) {
        set({ intervention: null });
        return;
      }

      const fullIntervention: InterventionRequest = {
        ...intervention,
        createdAt: new Date().toISOString(),
      };

      set({
        intervention: fullIntervention,
        phase: 'waiting_human',
      });
    },

    /**
     * Clear intervention after resolution
     */
    clearIntervention: () => {
      set((state) => ({
        intervention: null,
        // Return to executing phase if we were waiting
        phase: state.phase === 'waiting_human' ? 'executing' : state.phase,
      }));
    },

    /**
     * Update agent execution info
     */
    updateAgentExecution: (agentName: string, info: Partial<AgentExecInfo>) => {
      set((state) => ({
        agentExecutions: {
          ...state.agentExecutions,
          [agentName]: {
            ...state.agentExecutions[agentName],
            agentName,
            ...info,
          } as AgentExecInfo,
        },
      }));
    },

    /**
     * Update todo progress
     */
    setTodoProgress: (progress: AgentState['todoProgress']) => {
      set({ todoProgress: progress });
    },

    /**
     * Clear messages and start fresh conversation
     */
    clearMessages: () => {
      set({ messages: [] });
    },

    /**
     * Reset interaction state (keep monitoring state)
     */
    resetInteraction: () => {
      set(initialInteractionState);
    },
      }),
      {
        name: 'agent-interaction-storage',
        storage: createJSONStorage(() => sessionStorage),
        /**
         * Only persist critical interaction state to sessionStorage.
         * This enables session recovery after page refresh while keeping
         * monitoring state (agents list, polling) fresh from the server.
         */
        partialize: (state): PersistedState => ({
          activeSessionId: state.activeSessionId,
          phase: state.phase,
          messages: state.messages,
          intervention: state.intervention,
          todoProgress: state.todoProgress,
          agentExecutions: state.agentExecutions,
        }),
        /**
         * Merge persisted state with initial state on hydration.
         * Monitoring state (agents, isLoading, etc.) is not persisted
         * and will be freshly loaded from the server.
         */
        merge: (persistedState, currentState) => ({
          ...currentState,
          ...(persistedState as PersistedState),
        }),
        /**
         * Version for migration support in future updates.
         * Increment this when the state shape changes.
         */
        version: 1,
        /**
         * Skip hydration if the stored state is older than 1 hour.
         * This prevents stale state from being restored after extended
         * periods away from the application.
         */
        onRehydrateStorage: () => (state) => {
          if (state) {
            // Check if we should clear stale state
            const lastMessageTime = state.messages[state.messages.length - 1]?.timestamp;
            if (lastMessageTime) {
              const messageAge = Date.now() - new Date(lastMessageTime).getTime();
              const ONE_HOUR = 60 * 60 * 1000;
              if (messageAge > ONE_HOUR) {
                // State is stale, reset interaction state
                state.resetInteraction();
              }
            }
          }
        },
      }
    )
  )
);

// ============================================
// Selectors
// ============================================

/**
 * Select agents by type
 */
export const selectAgentsByType = (type: AgentType) => (state: AgentState) =>
  state.agents.filter((agent) => agent.agentType === type);

/**
 * Select running agents (not completed or failed)
 */
export const selectRunningAgents = (state: AgentState) =>
  state.agents.filter(
    (agent) => agent.status !== "completed" && agent.status !== "error"
  );

/**
 * Select completed agents
 */
export const selectCompletedAgents = (state: AgentState) =>
  state.agents.filter((agent) => agent.status === "completed");

/**
 * Select agents with errors
 */
export const selectErrorAgents = (state: AgentState) =>
  state.agents.filter((agent) => agent.hasErrors || agent.status === "error");

/**
 * Select currently selected agent
 */
export const selectSelectedAgent = (state: AgentState) =>
  state.selectedAgentId
    ? state.agentsBySessionId[state.selectedAgentId]
    : undefined;

/**
 * Select logs for a specific agent
 */
export const selectAgentLogs =
  (sessionId: string | null) => (state: AgentState) => {
    if (!sessionId) return state.logs;
    const agent = state.agentsBySessionId[sessionId];
    return agent ? agent.logs : [];
  };

/**
 * Select tool calls for a specific agent
 */
export const selectAgentToolCalls =
  (sessionId: string | null) => (state: AgentState) => {
    if (!sessionId) return state.recentToolCalls;
    const agent = state.agentsBySessionId[sessionId];
    return agent ? agent.toolCalls : [];
  };

/**
 * Get agent count by status
 */
export const selectAgentCountByStatus = (state: AgentState) => {
  const counts = {
    idle: 0,
    thinking: 0,
    executing: 0,
    waiting: 0,
    completed: 0,
    error: 0,
  };

  state.agents.forEach((agent) => {
    counts[agent.status]++;
  });

  return counts;
};

/**
 * Get total active agents count
 */
export const selectActiveAgentCount = (state: AgentState) =>
  state.agents.filter(
    (a) => a.status !== "completed" && a.status !== "error" && a.status !== "idle"
  ).length;

// ============================================
// Interaction Selectors
// ============================================

/**
 * Select current supervisor phase
 */
export const selectPhase = (state: AgentState) => state.phase;

/**
 * Select whether agent is actively processing
 */
export const selectIsProcessing = (state: AgentState) =>
  ['analyzing', 'dispatching', 'executing', 'aggregating'].includes(state.phase);

/**
 * Select whether waiting for human intervention
 */
export const selectIsWaitingHuman = (state: AgentState) =>
  state.phase === 'waiting_human';

/**
 * Select current intervention request
 */
export const selectIntervention = (state: AgentState) => state.intervention;

/**
 * Select all messages in current conversation
 */
export const selectMessages = (state: AgentState) => state.messages;

/**
 * Select messages by role
 */
export const selectMessagesByRole = (role: AgentMessage['role']) => (state: AgentState) =>
  state.messages.filter((m) => m.role === role);

/**
 * Select the last assistant message
 */
export const selectLastAssistantMessage = (state: AgentState) =>
  [...state.messages].reverse().find((m) => m.role === 'assistant');

/**
 * Select agent executions
 */
export const selectAgentExecutions = (state: AgentState) => state.agentExecutions;

/**
 * Select running sub-agents
 */
export const selectRunningSubAgents = (state: AgentState) =>
  Object.values(state.agentExecutions).filter((e) => e.status === 'running');

/**
 * Select todo progress
 */
export const selectTodoProgress = (state: AgentState) => state.todoProgress;

/**
 * Select todo completion percentage
 */
export const selectTodoPercentage = (state: AgentState) => {
  if (!state.todoProgress || state.todoProgress.total === 0) return 0;
  return Math.round((state.todoProgress.completed / state.todoProgress.total) * 100);
};

// ============================================
// Hooks for React
// ============================================

/**
 * Hook to get agent by session ID
 */
export const useAgent = (sessionId: string) =>
  useAgentStore((state) => state.agentsBySessionId[sessionId]);

/**
 * Hook to start/stop polling on mount/unmount
 */
export const useAgentPolling = () => {
  const startPolling = useAgentStore((state) => state.startPolling);
  const stopPolling = useAgentStore((state) => state.stopPolling);
  const loadAgents = useAgentStore((state) => state.loadAgents);

  return {
    startPolling,
    stopPolling,
    loadAgents,
    init: async () => {
      await loadAgents();
      startPolling();
    },
    cleanup: () => {
      stopPolling();
    },
  };
};

/**
 * Hook for agent interaction state
 */
export const useAgentInteraction = () => {
  const phase = useAgentStore((state) => state.phase);
  const messages = useAgentStore((state) => state.messages);
  const intervention = useAgentStore((state) => state.intervention);
  const todoProgress = useAgentStore((state) => state.todoProgress);
  const agentExecutions = useAgentStore((state) => state.agentExecutions);
  const addAgentMessage = useAgentStore((state) => state.addAgentMessage);
  const setAgentPhase = useAgentStore((state) => state.setAgentPhase);
  const setIntervention = useAgentStore((state) => state.setIntervention);
  const clearIntervention = useAgentStore((state) => state.clearIntervention);
  const resetInteraction = useAgentStore((state) => state.resetInteraction);

  return {
    phase,
    messages,
    intervention,
    todoProgress,
    agentExecutions,
    addAgentMessage,
    setAgentPhase,
    setIntervention,
    clearIntervention,
    resetInteraction,
    isProcessing: ['analyzing', 'dispatching', 'executing', 'aggregating'].includes(phase),
    isWaitingHuman: phase === 'waiting_human',
    isCompleted: phase === 'completed',
    isFailed: phase === 'failed',
  };
};

export default useAgentStore;
