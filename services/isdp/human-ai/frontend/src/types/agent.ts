/**
 * Agent Types - TypeScript definitions matching backend models
 *
 * These types correspond to the scheduling agent backend models:
 * - PlanState from agent/state_graph.py
 * - Agent session response from main.py /v1/agent/sessions/{id}
 */

import type { AgentType } from "./index";

// ============================================
// Planning Phase (matches PlanningPhase enum)
// ============================================

export type PlanningPhase =
  | "initialization"
  | "information_gathering"
  | "constraint_checking"
  | "risk_assessment"
  | "plan_generation"
  | "optimization"
  | "validation"
  | "approval"
  | "completed"
  | "failed";

// ============================================
// Action Types (matches ActionType enum)
// ============================================

export type ActionType =
  // Information gathering
  | "query_topology"
  | "query_equipment"
  | "query_resources"
  | "query_history"
  // Validation
  | "check_constraints"
  | "validate_sequence"
  | "check_conflicts"
  // Risk assessment
  | "estimate_risk"
  | "analyze_impact"
  // Planning
  | "generate_tasks"
  | "optimize_schedule"
  | "allocate_resources"
  // Communication
  | "request_approval"
  | "notify_stakeholders"
  // Terminal
  | "complete"
  | "abort"
  | "escalate";

// ============================================
// Task Info (matches TaskInfo model)
// ============================================

export interface AgentTaskInfo {
  id: string;
  name: string;
  equipment_ids: string[];
  start_time: string | null;
  end_time: string | null;
  resources: string[];
  predecessors: string[];
  status: string;
}

// ============================================
// Agent Message (matches agent message format)
// ============================================

export interface AgentMessage {
  role: "system" | "user" | "assistant" | "tool";
  content: string;
  metadata?: Record<string, unknown>;
  timestamp: string;
}

// ============================================
// Tool Call - Represents a tool invocation
// ============================================

export interface AgentToolCall {
  id: string;
  name: string;
  arguments: Record<string, unknown>;
  result?: unknown;
  status: "pending" | "running" | "success" | "failed";
  duration?: number;
  startedAt?: string;
  completedAt?: string;
  error?: string;
}

// ============================================
// Agent Log Entry
// ============================================

export interface AgentLogEntry {
  timestamp: string;
  level: "debug" | "info" | "warning" | "error";
  message: string;
  metadata?: Record<string, unknown>;
}

// ============================================
// Agent Session - Backend response format
// ============================================

export interface AgentSession {
  session_id: string;
  request_id: string;
  phase: PlanningPhase;
  iteration: number;
  task_count: number;
  has_errors: boolean;
  errors: string[];
  is_complete: boolean;
  messages: AgentMessage[];
  created_at: string;
  updated_at: string;
}

// ============================================
// Agent Execution - UI state representation
// ============================================

export interface AgentExecutionState {
  id: string;
  sessionId: string;
  agentType: AgentType;
  phase: PlanningPhase;
  status: AgentExecutionStatus;
  currentStep: string;
  progress: number;
  iteration: number;
  maxIterations: number;
  taskCount: number;
  hasErrors: boolean;
  errors: string[];
  messages: AgentMessage[];
  toolCalls: AgentToolCall[];
  logs: AgentLogEntry[];
  startedAt: string;
  updatedAt: string;
  completedAt?: string;
}

export type AgentExecutionStatus =
  | "idle"
  | "thinking"
  | "executing"
  | "waiting"
  | "completed"
  | "error";

// ============================================
// Agent List Response
// ============================================

export interface AgentListResponse {
  sessions: AgentSession[];
  total: number;
  page: number;
  pageSize: number;
}

// ============================================
// Helper Functions
// ============================================

/**
 * Map planning phase to execution status for UI display
 */
export function phaseToStatus(phase: PlanningPhase): AgentExecutionStatus {
  switch (phase) {
    case "initialization":
    case "information_gathering":
      return "thinking";
    case "constraint_checking":
    case "risk_assessment":
    case "plan_generation":
    case "optimization":
    case "validation":
      return "executing";
    case "approval":
      return "waiting";
    case "completed":
      return "completed";
    case "failed":
      return "error";
    default:
      return "idle";
  }
}

/**
 * Map planning phase to progress percentage
 */
export function phaseToProgress(phase: PlanningPhase): number {
  const phaseProgress: Record<PlanningPhase, number> = {
    initialization: 5,
    information_gathering: 15,
    constraint_checking: 30,
    risk_assessment: 45,
    plan_generation: 60,
    optimization: 75,
    validation: 90,
    approval: 95,
    completed: 100,
    failed: 0,
  };
  return phaseProgress[phase] ?? 0;
}

/**
 * Map planning phase to human-readable step description
 */
export function phaseToStepDescription(phase: PlanningPhase): string {
  const descriptions: Record<PlanningPhase, string> = {
    initialization: "Initializing planning session...",
    information_gathering: "Gathering topology and equipment information...",
    constraint_checking: "Checking scheduling constraints...",
    risk_assessment: "Assessing operational risks...",
    plan_generation: "Generating scheduling tasks...",
    optimization: "Optimizing schedule...",
    validation: "Validating plan sequence...",
    approval: "Waiting for approval...",
    completed: "Planning completed",
    failed: "Planning failed",
  };
  return descriptions[phase] ?? "Unknown phase";
}

/**
 * Convert backend AgentSession to frontend AgentExecutionState
 */
export function mapSessionToExecution(
  session: AgentSession,
  agentType: AgentType = "scheduling"
): AgentExecutionState {
  const status = phaseToStatus(session.phase);
  const progress = phaseToProgress(session.phase);
  const currentStep = phaseToStepDescription(session.phase);

  // Extract tool calls from messages
  const toolCalls: AgentToolCall[] = session.messages
    .filter((msg) => msg.role === "tool")
    .map((msg, index) => ({
      id: `tc-${session.session_id}-${index}`,
      name: (msg.metadata?.tool as string) || "unknown_tool",
      arguments: (msg.metadata?.arguments as Record<string, unknown>) || {},
      status: "success" as const,
      duration: (msg.metadata?.duration as number) || undefined,
      startedAt: msg.timestamp,
      completedAt: msg.timestamp,
    }));

  // Convert messages to logs
  const logs: AgentLogEntry[] = session.messages.map((msg) => ({
    timestamp: msg.timestamp,
    level: msg.role === "tool" ? "debug" : "info",
    message: msg.content,
    metadata: msg.metadata,
  }));

  // Add errors as error logs
  session.errors.forEach((error, index) => {
    logs.push({
      timestamp: session.updated_at,
      level: "error",
      message: error,
      metadata: { error_index: index },
    });
  });

  return {
    id: session.request_id,
    sessionId: session.session_id,
    agentType,
    phase: session.phase,
    status,
    currentStep,
    progress,
    iteration: session.iteration,
    maxIterations: 10, // Default from backend config
    taskCount: session.task_count,
    hasErrors: session.has_errors,
    errors: session.errors,
    messages: session.messages,
    toolCalls,
    logs,
    startedAt: session.created_at,
    updatedAt: session.updated_at,
    completedAt: session.is_complete ? session.updated_at : undefined,
  };
}
