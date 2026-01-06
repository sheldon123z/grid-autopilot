/**
 * API client for ISDP Scheduling Service
 *
 * Provides methods to interact with the scheduling backend service
 * for plan management, validation, and agent session tracking.
 */

import type {
  ScheduleRequest,
  ScheduleResponse,
  SchedulingPlan,
  PlanListResponse,
  ValidateRequest,
  ValidateResponse,
  AgentSession,
  PlanFilter,
} from "../types/scheduling";

import {
  mapPlanFromApi as mapPlan,
  mapPlanSummaryFromApi as mapSummary,
  mapScheduleRequestToApi as mapRequest,
  mapAgentSessionFromApi as mapSession,
} from "../types/scheduling";

const API_BASE = "/api/v1/scheduling";

/**
 * Custom error class for API errors
 */
export class SchedulingApiError extends Error {
  constructor(
    message: string,
    public statusCode: number,
    public details?: unknown
  ) {
    super(message);
    this.name = "SchedulingApiError";
  }
}

/**
 * Helper function to handle API responses
 */
async function handleResponse<T>(
  response: Response,
  mapper?: (data: Record<string, unknown>) => T
): Promise<T> {
  if (!response.ok) {
    let errorDetail: string;
    try {
      const errorData = await response.json();
      errorDetail = errorData.detail || errorData.message || response.statusText;
    } catch {
      errorDetail = response.statusText;
    }
    throw new SchedulingApiError(errorDetail, response.status);
  }

  const data = await response.json();
  return mapper ? mapper(data) : (data as T);
}

/**
 * Scheduling API client
 */
export const schedulingApi = {
  /**
   * Create a new scheduling plan
   *
   * @param request - Schedule creation request
   * @returns Schedule response with plan ID and status
   */
  createSchedule: async (request: ScheduleRequest): Promise<ScheduleResponse> => {
    const response = await fetch(`${API_BASE}/schedule`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(mapRequest(request)),
    });

    const data = await handleResponse<Record<string, unknown>>(response);

    return {
      planId: data.plan_id as string,
      status: data.status as string,
      message: data.message as string,
      plan: data.plan ? mapPlan(data.plan as Record<string, unknown>) : null,
      agentSessionId: (data.agent_session_id as string) || null,
    };
  },

  /**
   * List scheduling plans with pagination and optional filtering
   *
   * @param filter - Optional filter parameters
   * @param page - Page number (1-based)
   * @param pageSize - Number of items per page
   * @returns Paginated list of plan summaries
   */
  listPlans: async (
    filter?: PlanFilter,
    page = 1,
    pageSize = 20
  ): Promise<PlanListResponse> => {
    const params = new URLSearchParams();
    params.append("page", page.toString());
    params.append("page_size", pageSize.toString());

    if (filter?.status && filter.status !== "all") {
      params.append("status", filter.status);
    }

    const response = await fetch(`${API_BASE}/plans?${params.toString()}`);
    const data = await handleResponse<Record<string, unknown>>(response);

    return {
      plans: ((data.plans as Record<string, unknown>[]) || []).map(mapSummary),
      total: data.total as number,
      page: data.page as number,
      pageSize: data.page_size as number,
    };
  },

  /**
   * Get plan details by ID
   *
   * @param planId - Plan identifier
   * @returns Full scheduling plan details
   */
  getPlan: async (planId: string): Promise<SchedulingPlan> => {
    const response = await fetch(`${API_BASE}/plans/${encodeURIComponent(planId)}`);
    return handleResponse(response, mapPlan);
  },

  /**
   * Delete a scheduling plan
   *
   * @param planId - Plan identifier to delete
   */
  deletePlan: async (planId: string): Promise<void> => {
    const response = await fetch(`${API_BASE}/plans/${encodeURIComponent(planId)}`, {
      method: "DELETE",
    });

    if (!response.ok) {
      const errorData = await response.json().catch(() => ({}));
      throw new SchedulingApiError(
        errorData.detail || "Failed to delete plan",
        response.status
      );
    }
  },

  /**
   * Validate a scheduling plan
   *
   * @param request - Validation request with plan ID or inline plan
   * @returns Validation results
   */
  validatePlan: async (request: ValidateRequest): Promise<ValidateResponse> => {
    const body: Record<string, unknown> = {};

    if (request.planId) {
      body.plan_id = request.planId;
    }
    if (request.plan) {
      // Convert plan back to API format
      body.plan = {
        id: request.plan.id,
        name: request.plan.name,
        description: request.plan.description,
        status: request.plan.status,
        tasks: request.plan.tasks.map((task) => ({
          id: task.id,
          name: task.name,
          description: task.description,
          task_type: task.taskType,
          status: task.status,
          equipment_ids: task.equipmentIds,
          start_time: task.startTime,
          end_time: task.endTime,
          duration_minutes: task.durationMinutes,
          resources: task.resources,
          personnel: task.personnel,
          predecessors: task.predecessors,
          successors: task.successors,
          priority: task.priority,
          is_critical: task.isCritical,
          safety_requirements: task.safetyRequirements,
          notes: task.notes,
          metadata: task.metadata,
        })),
        start_time: request.plan.startTime,
        end_time: request.plan.endTime,
        total_duration_hours: request.plan.totalDurationHours,
        equipment_ids: request.plan.equipmentIds,
        resources: request.plan.resources,
        personnel: request.plan.personnel,
        risk_level: request.plan.riskLevel,
        approval_status: request.plan.approvalStatus,
        created_at: request.plan.createdAt,
        updated_at: request.plan.updatedAt,
        created_by: request.plan.createdBy,
        metadata: request.plan.metadata,
      };
    }
    if (request.checkTypes) {
      body.check_types = request.checkTypes;
    }

    const response = await fetch(`${API_BASE}/validate`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });

    const data = await handleResponse<Record<string, unknown>>(response);

    return {
      isValid: data.is_valid as boolean,
      hasWarnings: (data.has_warnings as boolean) || false,
      totalChecks: data.total_checks as number,
      passedChecks: data.passed_checks as number,
      results: ((data.results as Record<string, unknown>[]) || []).map((r) => ({
        constraintId: (r.constraint_id as string) || "",
        constraintType: (r.constraint_type as string) || "",
        isSatisfied: r.is_satisfied as boolean,
        severity: (r.severity as "error" | "warning" | "info") || "info",
        message: (r.message as string) || "",
        details: r.details as Record<string, unknown> | undefined,
      })),
    };
  },

  /**
   * Get agent session status
   *
   * @param sessionId - Agent session identifier
   * @returns Agent session details
   */
  getAgentSession: async (sessionId: string): Promise<AgentSession> => {
    const response = await fetch(
      `${API_BASE}/agent/sessions/${encodeURIComponent(sessionId)}`
    );
    return handleResponse(response, mapSession);
  },

  /**
   * Get supported operation types
   *
   * @returns List of supported operation types
   */
  getOperations: async (): Promise<string[]> => {
    const response = await fetch(`${API_BASE}/operations`);
    const data = await handleResponse<Record<string, unknown>>(response);
    return (data.operations as string[]) || [];
  },

  /**
   * Get available constraints
   *
   * @returns List of constraint definitions
   */
  getConstraints: async (): Promise<Record<string, unknown>[]> => {
    const response = await fetch(`${API_BASE}/constraints`);
    const data = await handleResponse<Record<string, unknown>>(response);
    return (data.constraints as Record<string, unknown>[]) || [];
  },

  /**
   * Check service health
   *
   * @returns Health status
   */
  healthCheck: async (): Promise<{ status: string; service: string }> => {
    const response = await fetch(`${API_BASE.replace("/v1/scheduling", "")}/health`);
    return handleResponse(response);
  },

  /**
   * Approve a plan (update status to approved)
   * This is a convenience method that updates the plan status
   *
   * @param planId - Plan identifier to approve
   * @returns Updated plan
   */
  approvePlan: async (planId: string): Promise<SchedulingPlan> => {
    // Note: Backend should implement PATCH /v1/plans/{id}/approve
    // For now, we simulate by fetching the plan
    // In production, this would be a proper API endpoint
    const response = await fetch(`${API_BASE}/plans/${encodeURIComponent(planId)}/approve`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
    });

    // If the approve endpoint doesn't exist, fall back to getting the plan
    if (response.status === 404) {
      console.warn("Plan approve endpoint not implemented, returning current plan");
      return schedulingApi.getPlan(planId);
    }

    return handleResponse(response, mapPlan);
  },

  /**
   * Reject a plan (update status to rejected/cancelled)
   *
   * @param planId - Plan identifier to reject
   * @param reason - Optional rejection reason
   * @returns Updated plan
   */
  rejectPlan: async (planId: string, reason?: string): Promise<SchedulingPlan> => {
    // Note: Backend should implement PATCH /v1/plans/{id}/reject
    const response = await fetch(`${API_BASE}/plans/${encodeURIComponent(planId)}/reject`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ reason }),
    });

    // If the reject endpoint doesn't exist, fall back to deleting
    if (response.status === 404) {
      console.warn("Plan reject endpoint not implemented, returning current plan");
      return schedulingApi.getPlan(planId);
    }

    return handleResponse(response, mapPlan);
  },

  /**
   * Poll agent session until completion
   *
   * @param sessionId - Agent session identifier
   * @param onUpdate - Callback for status updates
   * @param intervalMs - Polling interval in milliseconds
   * @param maxAttempts - Maximum polling attempts
   * @returns Final agent session state
   */
  pollAgentSession: async (
    sessionId: string,
    onUpdate?: (session: AgentSession) => void,
    intervalMs = 2000,
    maxAttempts = 60
  ): Promise<AgentSession> => {
    let attempts = 0;

    while (attempts < maxAttempts) {
      const session = await schedulingApi.getAgentSession(sessionId);

      if (onUpdate) {
        onUpdate(session);
      }

      if (session.isComplete || session.hasErrors) {
        return session;
      }

      await new Promise((resolve) => setTimeout(resolve, intervalMs));
      attempts++;
    }

    throw new SchedulingApiError(
      "Agent session polling timed out",
      408 // Request Timeout
    );
  },
};

export default schedulingApi;
