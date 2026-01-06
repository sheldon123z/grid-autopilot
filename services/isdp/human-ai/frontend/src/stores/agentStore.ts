/**
 * Agent Store - Zustand state management for agent monitoring
 *
 * Manages:
 * - Active agent sessions list
 * - Polling interval for real-time updates
 * - Tool call history
 * - Agent logs streaming
 */

import { create } from "zustand";
import { subscribeWithSelector } from "zustand/middleware";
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
// Store Interface
// ============================================

interface AgentState {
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

  // Actions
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
}

// ============================================
// Initial State
// ============================================

const initialState = {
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
// Store Creation
// ============================================

export const useAgentStore = create<AgentState>()(
  subscribeWithSelector((set, get) => ({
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
  }))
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

export default useAgentStore;
