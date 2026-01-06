/**
 * AgentMonitor Component
 *
 * Real-time monitoring of scheduling agent executions.
 * Connects to the backend agent API with polling for live updates.
 */

import { useEffect, useCallback } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  Brain,
  CheckCircle2,
  Loader2,
  MessageSquare,
  Play,
  Settings,
  Wrench,
  AlertCircle,
  RefreshCw,
  Pause,
} from "lucide-react";
import type { AgentType } from "../types";
import type { AgentExecutionState, AgentToolCall, AgentLogEntry } from "../types/agent";
import {
  useAgentStore,
  selectActiveAgentCount,
} from "../stores/agentStore";

// ============================================
// Agent Type Configuration
// ============================================

const agentTypeConfig: Record<
  AgentType,
  { label: string; color: string; icon: React.ReactNode }
> = {
  scheduling: {
    label: "Scheduling Agent",
    color: "grid-accent",
    icon: <Settings className="w-4 h-4" />,
  },
  diagnosis: {
    label: "Diagnosis Agent",
    color: "grid-warning",
    icon: <Wrench className="w-4 h-4" />,
  },
  decision: {
    label: "Decision Agent",
    color: "grid-success",
    icon: <Brain className="w-4 h-4" />,
  },
  execution: {
    label: "Execution Agent",
    color: "grid-danger",
    icon: <Play className="w-4 h-4" />,
  },
};

// ============================================
// Status Styles
// ============================================

const statusStyles = {
  idle: { bg: "bg-grid-muted/20", text: "text-grid-muted", label: "Idle" },
  thinking: { bg: "bg-grid-accent/20", text: "text-grid-accent", label: "Thinking" },
  executing: { bg: "bg-grid-warning/20", text: "text-grid-warning", label: "Executing" },
  waiting: { bg: "bg-purple-500/20", text: "text-purple-400", label: "Waiting" },
  completed: { bg: "bg-grid-success/20", text: "text-grid-success", label: "Completed" },
  error: { bg: "bg-grid-danger/20", text: "text-grid-danger", label: "Error" },
};

// ============================================
// Main Component
// ============================================

export function AgentMonitor() {
  // Store state
  const agents = useAgentStore((state) => state.agents);
  const isLoading = useAgentStore((state) => state.isLoading);
  const isPolling = useAgentStore((state) => state.isPolling);
  const error = useAgentStore((state) => state.error);
  const activeCount = useAgentStore(selectActiveAgentCount);

  // Store actions
  const loadAgents = useAgentStore((state) => state.loadAgents);
  const startPolling = useAgentStore((state) => state.startPolling);
  const stopPolling = useAgentStore((state) => state.stopPolling);
  const clearError = useAgentStore((state) => state.clearError);

  // Initialize on mount
  useEffect(() => {
    loadAgents();
    startPolling();

    return () => {
      stopPolling();
    };
  }, [loadAgents, startPolling, stopPolling]);

  // Manual refresh handler
  const handleRefresh = useCallback(() => {
    clearError();
    loadAgents();
  }, [clearError, loadAgents]);

  // Toggle polling handler
  const handleTogglePolling = useCallback(() => {
    if (isPolling) {
      stopPolling();
    } else {
      startPolling();
    }
  }, [isPolling, startPolling, stopPolling]);

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <h2 className="font-display text-lg font-bold text-white">
          Agent Real-time Monitor
        </h2>
        <div className="flex items-center gap-4">
          {/* Polling status indicator */}
          <button
            onClick={handleTogglePolling}
            className={`flex items-center gap-2 px-3 py-1.5 rounded-lg font-mono text-xs transition-colors ${
              isPolling
                ? "bg-grid-success/20 text-grid-success hover:bg-grid-success/30"
                : "bg-grid-muted/20 text-grid-muted hover:bg-grid-muted/30"
            }`}
            title={isPolling ? "Click to pause polling" : "Click to resume polling"}
          >
            {isPolling ? (
              <>
                <span className="h-2 w-2 rounded-full bg-grid-success animate-pulse" />
                Live
              </>
            ) : (
              <>
                <Pause className="w-3 h-3" />
                Paused
              </>
            )}
          </button>

          {/* Refresh button */}
          <button
            onClick={handleRefresh}
            disabled={isLoading}
            className="p-2 rounded-lg text-grid-muted hover:text-white hover:bg-grid-surface transition-colors disabled:opacity-50"
            title="Refresh agents"
          >
            <RefreshCw className={`w-4 h-4 ${isLoading ? "animate-spin" : ""}`} />
          </button>

          {/* Active count */}
          <div className="flex items-center gap-2 font-mono text-xs text-grid-muted">
            <span
              className={`h-2 w-2 rounded-full ${
                activeCount > 0 ? "bg-grid-success animate-pulse" : "bg-grid-muted"
              }`}
            />
            {activeCount} Agent{activeCount !== 1 ? "s" : ""} running
          </div>
        </div>
      </div>

      {/* Error display */}
      <AnimatePresence>
        {error && (
          <motion.div
            initial={{ opacity: 0, y: -10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -10 }}
            className="flex items-center gap-3 p-4 rounded-lg bg-grid-danger/10 border border-grid-danger/30"
          >
            <AlertCircle className="w-5 h-5 text-grid-danger flex-shrink-0" />
            <p className="font-body text-sm text-grid-danger flex-1">{error}</p>
            <button
              onClick={clearError}
              className="text-grid-danger hover:text-white transition-colors"
            >
              <span className="sr-only">Dismiss</span>
              &times;
            </button>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Loading state */}
      {isLoading && agents.length === 0 && (
        <div className="flex items-center justify-center py-12">
          <Loader2 className="w-8 h-8 text-grid-accent animate-spin" />
          <span className="ml-3 font-body text-grid-muted">Loading agents...</span>
        </div>
      )}

      {/* Empty state */}
      {!isLoading && agents.length === 0 && (
        <div className="flex flex-col items-center justify-center py-12 text-center">
          <Brain className="w-12 h-12 text-grid-muted/50 mb-4" />
          <h3 className="font-display text-lg font-semibold text-white mb-2">
            No Active Agents
          </h3>
          <p className="font-body text-sm text-grid-muted max-w-md">
            There are currently no agent sessions running. Start a scheduling task
            to see agent activity here.
          </p>
        </div>
      )}

      {/* Agent cards grid */}
      {agents.length > 0 && (
        <div className="grid grid-cols-1 lg:grid-cols-2 xl:grid-cols-3 gap-4">
          <AnimatePresence mode="popLayout">
            {agents.map((agent, index) => (
              <motion.div
                key={agent.sessionId}
                initial={{ opacity: 0, y: 20, scale: 0.95 }}
                animate={{ opacity: 1, y: 0, scale: 1 }}
                exit={{ opacity: 0, y: -20, scale: 0.95 }}
                transition={{ delay: index * 0.05 }}
                layout
              >
                <AgentCard agent={agent} />
              </motion.div>
            ))}
          </AnimatePresence>
        </div>
      )}
    </div>
  );
}

// ============================================
// Agent Card Component
// ============================================

interface AgentCardProps {
  agent: AgentExecutionState;
}

function AgentCard({ agent }: AgentCardProps) {
  const config = agentTypeConfig[agent.agentType];
  const status = statusStyles[agent.status];

  return (
    <div className="rounded-lg border border-grid-border bg-grid-surface overflow-hidden">
      {/* Header */}
      <div className="flex items-center justify-between p-4 border-b border-grid-border">
        <div className="flex items-center gap-3">
          <div className={`p-2 rounded-lg bg-${config.color}/20`}>
            <span className={`text-${config.color}`}>{config.icon}</span>
          </div>
          <div>
            <p className="font-display font-semibold text-white">{config.label}</p>
            <p className="font-mono text-xs text-grid-muted truncate max-w-[150px]">
              #{agent.sessionId.slice(0, 8)}
            </p>
          </div>
        </div>
        <span
          className={`inline-flex items-center gap-1.5 rounded px-2 py-1 font-mono text-xs ${status.bg} ${status.text}`}
        >
          {(agent.status === "thinking" || agent.status === "executing") && (
            <Loader2 className="w-3 h-3 animate-spin" />
          )}
          {agent.status === "completed" && <CheckCircle2 className="w-3 h-3" />}
          {agent.status === "error" && <AlertCircle className="w-3 h-3" />}
          {status.label}
        </span>
      </div>

      {/* Progress */}
      <div className="p-4 border-b border-grid-border">
        <div className="flex items-center justify-between mb-2">
          <p className="font-body text-sm text-white truncate pr-4">
            {agent.currentStep}
          </p>
          <span className="font-mono text-xs text-grid-accent flex-shrink-0">
            {agent.progress}%
          </span>
        </div>
        <div className="h-1.5 rounded-full bg-grid-panel overflow-hidden">
          <motion.div
            initial={{ width: 0 }}
            animate={{ width: `${agent.progress}%` }}
            transition={{ duration: 0.5, ease: "easeOut" }}
            className={`h-full rounded-full ${
              agent.status === "error"
                ? "bg-grid-danger"
                : "bg-gradient-to-r from-grid-accent to-grid-success"
            }`}
          />
        </div>
        {/* Iteration info */}
        <div className="flex items-center justify-between mt-2">
          <span className="font-mono text-[10px] text-grid-muted">
            Phase: {agent.phase}
          </span>
          <span className="font-mono text-[10px] text-grid-muted">
            Iteration: {agent.iteration}/{agent.maxIterations}
          </span>
        </div>
      </div>

      {/* Tool Calls */}
      <div className="p-4 space-y-2">
        <p className="font-mono text-xs text-grid-muted mb-2">Tool Calls</p>
        {agent.toolCalls.length === 0 ? (
          <p className="font-mono text-[10px] text-grid-muted/50 italic">
            No tool calls yet
          </p>
        ) : (
          agent.toolCalls.slice(-3).map((tool) => (
            <ToolCallItem key={tool.id} tool={tool} />
          ))
        )}
      </div>

      {/* Logs Preview */}
      <div className="p-4 pt-0">
        <div className="flex items-center gap-2 mb-2">
          <MessageSquare className="w-3 h-3 text-grid-muted" />
          <p className="font-mono text-xs text-grid-muted">Recent Logs</p>
        </div>
        <div className="rounded bg-grid-bg p-2 font-mono text-[10px] text-grid-muted max-h-20 overflow-y-auto">
          {agent.logs.length === 0 ? (
            <span className="text-grid-muted/50 italic">No logs yet</span>
          ) : (
            agent.logs.slice(-3).map((log, i) => (
              <LogEntry key={`${log.timestamp}-${i}`} log={log} />
            ))
          )}
        </div>
      </div>

      {/* Error display */}
      {agent.hasErrors && agent.errors.length > 0 && (
        <div className="p-4 pt-0">
          <div className="rounded bg-grid-danger/10 p-2 border border-grid-danger/30">
            <p className="font-mono text-[10px] text-grid-danger">
              {agent.errors[agent.errors.length - 1]}
            </p>
          </div>
        </div>
      )}
    </div>
  );
}

// ============================================
// Tool Call Item Component
// ============================================

interface ToolCallItemProps {
  tool: AgentToolCall;
}

function ToolCallItem({ tool }: ToolCallItemProps) {
  return (
    <div className="flex items-center justify-between py-1.5 px-2 rounded bg-grid-panel/50">
      <div className="flex items-center gap-2">
        <Wrench className="w-3 h-3 text-grid-muted" />
        <span className="font-mono text-xs text-white">{tool.name}</span>
      </div>
      <div className="flex items-center gap-2">
        {tool.duration && (
          <span className="font-mono text-[10px] text-grid-muted">
            {tool.duration}ms
          </span>
        )}
        <ToolStatus status={tool.status} />
      </div>
    </div>
  );
}

// ============================================
// Tool Status Component
// ============================================

interface ToolStatusProps {
  status: AgentToolCall["status"];
}

function ToolStatus({ status }: ToolStatusProps) {
  if (status === "running") {
    return <Loader2 className="w-3 h-3 text-grid-accent animate-spin" />;
  }
  if (status === "success") {
    return <CheckCircle2 className="w-3 h-3 text-grid-success" />;
  }
  if (status === "failed") {
    return <AlertCircle className="w-3 h-3 text-grid-danger" />;
  }
  return <span className="w-3 h-3 rounded-full bg-grid-muted/50" />;
}

// ============================================
// Log Entry Component
// ============================================

interface LogEntryProps {
  log: AgentLogEntry;
}

function LogEntry({ log }: LogEntryProps) {
  const levelColors = {
    debug: "text-grid-muted",
    info: "text-grid-muted",
    warning: "text-grid-warning",
    error: "text-grid-danger",
  };

  return (
    <div className="flex gap-2">
      <span className="text-grid-muted/50 flex-shrink-0">
        {new Date(log.timestamp).toLocaleTimeString()}
      </span>
      <span className={`flex-shrink-0 ${levelColors[log.level]}`}>
        [{log.level.toUpperCase()}]
      </span>
      <span className="text-white truncate">{log.message}</span>
    </div>
  );
}

export default AgentMonitor;
