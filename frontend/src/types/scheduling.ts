/**
 * TypeScript types for ISDP Scheduling Service API
 * These types match the backend models in services/isdp/scheduling/
 */

// ============================================
// Enums
// ============================================

export type TaskType =
  | "preparation"
  | "isolation"
  | "execution"
  | "verification"
  | "restoration"
  | "documentation";

export type TaskStatus =
  | "pending"
  | "scheduled"
  | "in_progress"
  | "completed"
  | "cancelled"
  | "failed";

export type PlanStatus =
  | "draft"
  | "ready"
  | "requires_review"
  | "approved"
  | "executing"
  | "completed"
  | "cancelled";

export type ApprovalStatus =
  | "pending"
  | "approved"
  | "rejected";

export type RiskLevel = "low" | "medium" | "high" | "critical";

export type PlanningPhase =
  | "initialized"
  | "analyzing"
  | "planning"
  | "optimizing"
  | "validating"
  | "completed"
  | "failed";

// ============================================
// Core Models
// ============================================

/**
 * Represents a single scheduling task
 */
export interface SchedulingTask {
  id: string;
  name: string;
  description: string;
  taskType: TaskType;
  status: TaskStatus;
  equipmentIds: string[];
  startTime: string | null;
  endTime: string | null;
  durationMinutes: number;
  resources: string[];
  personnel: string[];
  predecessors: string[];
  successors: string[];
  priority: number;
  isCritical: boolean;
  safetyRequirements: string[];
  notes: string;
  metadata: Record<string, unknown>;
}

/**
 * Represents a complete scheduling plan
 */
export interface SchedulingPlan {
  id: string;
  name: string;
  description: string;
  status: PlanStatus;
  tasks: SchedulingTask[];
  startTime: string | null;
  endTime: string | null;
  totalDurationHours: number;
  equipmentIds: string[];
  resources: string[];
  personnel: string[];
  riskLevel: RiskLevel;
  approvalStatus: ApprovalStatus;
  createdAt: string;
  updatedAt: string;
  createdBy: string;
  metadata: Record<string, unknown>;
}

/**
 * Summary of a plan for list views
 */
export interface PlanSummary {
  id: string;
  name: string;
  status: PlanStatus;
  taskCount: number;
  startTime: string | null;
  endTime: string | null;
  createdAt: string;
}

// ============================================
// Request Models
// ============================================

/**
 * Request to create a scheduling plan
 */
export interface ScheduleRequest {
  operationType: string;
  equipmentIds: string[];
  startTime?: string;
  endTime?: string;
  priority?: number;
  resources?: string[];
  personnel?: string[];
  useAgent?: boolean;
  constraints?: Record<string, unknown>;
}

/**
 * Request to validate a plan
 */
export interface ValidateRequest {
  planId?: string;
  plan?: SchedulingPlan;
  checkTypes?: string[];
}

// ============================================
// Response Models
// ============================================

/**
 * Response for schedule creation
 */
export interface ScheduleResponse {
  planId: string;
  status: string;
  message: string;
  plan: SchedulingPlan | null;
  agentSessionId: string | null;
}

/**
 * Response for plan validation
 */
export interface ValidateResponse {
  isValid: boolean;
  hasWarnings: boolean;
  totalChecks: number;
  passedChecks: number;
  results: ValidationResult[];
}

/**
 * Individual validation result
 */
export interface ValidationResult {
  constraintId: string;
  constraintType: string;
  isSatisfied: boolean;
  severity: "error" | "warning" | "info";
  message: string;
  details?: Record<string, unknown>;
}

/**
 * Response for plan listing
 */
export interface PlanListResponse {
  plans: PlanSummary[];
  total: number;
  page: number;
  pageSize: number;
}

/**
 * Response for health check
 */
export interface HealthResponse {
  status: string;
  service: string;
  version: string;
  timestamp: string;
  checks: Record<string, string>;
}

// ============================================
// Agent Session Models
// ============================================

/**
 * Agent session status
 */
export interface AgentSession {
  sessionId: string;
  requestId: string;
  phase: PlanningPhase;
  iteration: number;
  taskCount: number;
  hasErrors: boolean;
  errors: string[];
  isComplete: boolean;
  messages: AgentMessage[];
  createdAt: string;
  updatedAt: string;
}

/**
 * Agent message
 */
export interface AgentMessage {
  role: "system" | "user" | "assistant" | "tool";
  content: string;
  timestamp?: string;
}

// ============================================
// Filter & Pagination
// ============================================

/**
 * Filter options for plan listing
 */
export interface PlanFilter {
  status?: PlanStatus | "all";
  search?: string;
  startDate?: string;
  endDate?: string;
}

/**
 * Pagination state
 */
export interface PaginationState {
  page: number;
  pageSize: number;
  total: number;
}

// ============================================
// UI State Types
// ============================================

/**
 * Task display item for TaskQueue component
 * Maps backend SchedulingPlan to frontend display format
 */
export interface TaskQueueItem {
  id: string;
  name: string;
  description: string;
  status: "pending" | "running" | "completed" | "failed" | "awaiting_approval";
  priority: number;
  createdAt: string;
  scheduledAt?: string;
  estimatedDuration: number;
  affectedEquipment: string[];
  riskLevel: RiskLevel;
  aiConfidence: number;
  requiresApproval: boolean;
  planId: string;
}

/**
 * Mapping function to convert SchedulingPlan to TaskQueueItem
 */
export function planToTaskQueueItem(plan: SchedulingPlan): TaskQueueItem {
  // Map plan status to queue status
  const statusMap: Record<PlanStatus, TaskQueueItem["status"]> = {
    draft: "pending",
    ready: "awaiting_approval",
    requires_review: "awaiting_approval",
    approved: "pending",
    executing: "running",
    completed: "completed",
    cancelled: "failed",
  };

  // Calculate total duration from tasks
  const totalDuration = plan.tasks.reduce(
    (sum, task) => sum + task.durationMinutes,
    0
  );

  // Determine if approval is required based on risk level
  const requiresApproval =
    plan.riskLevel === "high" ||
    plan.riskLevel === "critical" ||
    plan.approvalStatus === "pending";

  // Calculate AI confidence from metadata or default
  const aiConfidence =
    typeof plan.metadata?.aiConfidence === "number"
      ? plan.metadata.aiConfidence
      : 0.95;

  return {
    id: plan.id,
    name: plan.name,
    description: plan.description,
    status: statusMap[plan.status] || "pending",
    priority: plan.tasks.length > 0 ? plan.tasks[0].priority : 5,
    createdAt: plan.createdAt,
    scheduledAt: plan.startTime || undefined,
    estimatedDuration: totalDuration,
    affectedEquipment: plan.equipmentIds,
    riskLevel: plan.riskLevel,
    aiConfidence,
    requiresApproval,
    planId: plan.id,
  };
}

/**
 * Converts backend snake_case response to frontend camelCase
 */
export function mapPlanFromApi(data: Record<string, unknown>): SchedulingPlan {
  return {
    id: data.id as string,
    name: data.name as string,
    description: (data.description as string) || "",
    status: data.status as PlanStatus,
    tasks: ((data.tasks as Record<string, unknown>[]) || []).map(mapTaskFromApi),
    startTime: (data.start_time as string) || null,
    endTime: (data.end_time as string) || null,
    totalDurationHours: (data.total_duration_hours as number) || 0,
    equipmentIds: (data.equipment_ids as string[]) || [],
    resources: (data.resources as string[]) || [],
    personnel: (data.personnel as string[]) || [],
    riskLevel: (data.risk_level as RiskLevel) || "low",
    approvalStatus: (data.approval_status as ApprovalStatus) || "pending",
    createdAt: data.created_at as string,
    updatedAt: data.updated_at as string,
    createdBy: (data.created_by as string) || "system",
    metadata: (data.metadata as Record<string, unknown>) || {},
  };
}

/**
 * Converts backend task to frontend format
 */
export function mapTaskFromApi(data: Record<string, unknown>): SchedulingTask {
  return {
    id: data.id as string,
    name: data.name as string,
    description: (data.description as string) || "",
    taskType: (data.task_type as TaskType) || "execution",
    status: (data.status as TaskStatus) || "pending",
    equipmentIds: (data.equipment_ids as string[]) || [],
    startTime: (data.start_time as string) || null,
    endTime: (data.end_time as string) || null,
    durationMinutes: (data.duration_minutes as number) || 60,
    resources: (data.resources as string[]) || [],
    personnel: (data.personnel as string[]) || [],
    predecessors: (data.predecessors as string[]) || [],
    successors: (data.successors as string[]) || [],
    priority: (data.priority as number) || 5,
    isCritical: (data.is_critical as boolean) || false,
    safetyRequirements: (data.safety_requirements as string[]) || [],
    notes: (data.notes as string) || "",
    metadata: (data.metadata as Record<string, unknown>) || {},
  };
}

/**
 * Converts plan summary from API response
 */
export function mapPlanSummaryFromApi(
  data: Record<string, unknown>
): PlanSummary {
  return {
    id: data.id as string,
    name: data.name as string,
    status: data.status as PlanStatus,
    taskCount: (data.task_count as number) || 0,
    startTime: (data.start_time as string) || null,
    endTime: (data.end_time as string) || null,
    createdAt: data.created_at as string,
  };
}

/**
 * Converts frontend request to backend format
 */
export function mapScheduleRequestToApi(
  request: ScheduleRequest
): Record<string, unknown> {
  return {
    operation_type: request.operationType,
    equipment_ids: request.equipmentIds,
    start_time: request.startTime,
    end_time: request.endTime,
    priority: request.priority,
    resources: request.resources,
    personnel: request.personnel,
    use_agent: request.useAgent,
    constraints: request.constraints,
  };
}

/**
 * Converts agent session from API response
 */
export function mapAgentSessionFromApi(
  data: Record<string, unknown>
): AgentSession {
  return {
    sessionId: data.session_id as string,
    requestId: data.request_id as string,
    phase: data.phase as PlanningPhase,
    iteration: (data.iteration as number) || 0,
    taskCount: (data.task_count as number) || 0,
    hasErrors: (data.has_errors as boolean) || false,
    errors: (data.errors as string[]) || [],
    isComplete: (data.is_complete as boolean) || false,
    messages: ((data.messages as Record<string, unknown>[]) || []).map(
      (msg) => ({
        role: msg.role as AgentMessage["role"],
        content: msg.content as string,
        timestamp: msg.timestamp as string | undefined,
      })
    ),
    createdAt: data.created_at as string,
    updatedAt: data.updated_at as string,
  };
}
