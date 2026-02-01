/**
 * Zustand store for scheduling state management
 *
 * Manages scheduling plans, selected plan, filters, pagination,
 * and provides CRUD actions for interacting with the scheduling API.
 */

import { create } from "zustand";
import { createJSONStorage, persist } from "zustand/middleware";
import { schedulingApi, SchedulingApiError } from "../services/schedulingApi";
import type {
  SchedulingPlan,
  PlanSummary,
  TaskQueueItem,
  PlanFilter,
  PaginationState,
  ScheduleRequest,
  ValidateResponse,
  AgentSession,
  PlanStatus,
} from "../types/scheduling";
import { planToTaskQueueItem } from "../types/scheduling";

// ============================================
// State Interface
// ============================================

interface SchedulingState {
  // Data
  plans: PlanSummary[];
  planDetails: Record<string, SchedulingPlan>;
  taskQueueItems: TaskQueueItem[];
  selectedPlanId: string | null;
  selectedPlan: SchedulingPlan | null;

  // Agent sessions
  agentSessions: Record<string, AgentSession>;
  activeAgentSessionId: string | null;

  // Validation
  validationResults: Record<string, ValidateResponse>;

  // UI State
  filter: PlanFilter;
  pagination: PaginationState;
  isLoading: boolean;
  isCreating: boolean;
  isValidating: boolean;
  error: string | null;

  // Actions - Data Fetching
  loadPlans: () => Promise<void>;
  loadPlanDetails: (planId: string) => Promise<SchedulingPlan>;
  refreshPlans: () => Promise<void>;

  // Actions - CRUD
  createPlan: (request: ScheduleRequest) => Promise<string>;
  deletePlan: (planId: string) => Promise<void>;
  approvePlan: (planId: string) => Promise<void>;
  rejectPlan: (planId: string, reason?: string) => Promise<void>;

  // Actions - Validation
  validatePlan: (planId: string) => Promise<ValidateResponse>;

  // Actions - Agent Sessions
  pollAgentSession: (sessionId: string) => Promise<void>;
  clearAgentSession: (sessionId: string) => void;

  // Actions - Selection
  selectPlan: (planId: string | null) => void;
  getSelectedTaskQueueItem: () => TaskQueueItem | null;

  // Actions - Filters & Pagination
  setFilter: (filter: Partial<PlanFilter>) => void;
  resetFilter: () => void;
  setPage: (page: number) => void;
  setPageSize: (pageSize: number) => void;

  // Actions - Error Handling
  clearError: () => void;
}

// ============================================
// Default Values
// ============================================

const DEFAULT_FILTER: PlanFilter = {
  status: "all",
  search: "",
};

const DEFAULT_PAGINATION: PaginationState = {
  page: 1,
  pageSize: 20,
  total: 0,
};

// ============================================
// Store Implementation
// ============================================

export const useSchedulingStore = create<SchedulingState>()(
  persist(
    (set, get) => ({
      // Initial State
      plans: [],
      planDetails: {},
      taskQueueItems: [],
      selectedPlanId: null,
      selectedPlan: null,
      agentSessions: {},
      activeAgentSessionId: null,
      validationResults: {},
      filter: DEFAULT_FILTER,
      pagination: DEFAULT_PAGINATION,
      isLoading: false,
      isCreating: false,
      isValidating: false,
      error: null,

      // ============================================
      // Data Fetching Actions
      // ============================================

      loadPlans: async () => {
        const state = get();
        if (state.isLoading) return;

        set({ isLoading: true, error: null });

        try {
          const response = await schedulingApi.listPlans(
            state.filter,
            state.pagination.page,
            state.pagination.pageSize
          );

          // Convert plan summaries to task queue items
          // For full details, we'd need to fetch each plan, but for performance,
          // we'll create simplified items from summaries
          const taskQueueItems: TaskQueueItem[] = response.plans.map((summary) => ({
            id: summary.id,
            name: summary.name,
            description: "", // Not available in summary
            status: mapPlanStatusToQueueStatus(summary.status),
            priority: 5, // Default, would need full plan for actual priority
            createdAt: summary.createdAt,
            scheduledAt: summary.startTime || undefined,
            estimatedDuration: 0, // Not available in summary
            affectedEquipment: [], // Not available in summary
            riskLevel: "medium", // Default, would need full plan
            aiConfidence: 0.95, // Default
            requiresApproval: summary.status === "requires_review" || summary.status === "ready",
            planId: summary.id,
          }));

          set({
            plans: response.plans,
            taskQueueItems,
            pagination: {
              ...state.pagination,
              total: response.total,
            },
            isLoading: false,
          });
        } catch (error) {
          const errorMessage =
            error instanceof SchedulingApiError
              ? error.message
              : "Failed to load plans";
          set({ error: errorMessage, isLoading: false });
        }
      },

      loadPlanDetails: async (planId: string) => {
        const state = get();

        // Return cached if available
        if (state.planDetails[planId]) {
          const cachedPlan = state.planDetails[planId];
          set({ selectedPlan: cachedPlan, selectedPlanId: planId });
          return cachedPlan;
        }

        set({ isLoading: true, error: null });

        try {
          const plan = await schedulingApi.getPlan(planId);

          // Update task queue item with full details
          const taskQueueItem = planToTaskQueueItem(plan);

          set((current) => ({
            planDetails: { ...current.planDetails, [planId]: plan },
            taskQueueItems: current.taskQueueItems.map((item) =>
              item.id === planId ? taskQueueItem : item
            ),
            selectedPlan: plan,
            selectedPlanId: planId,
            isLoading: false,
          }));

          return plan;
        } catch (error) {
          const errorMessage =
            error instanceof SchedulingApiError
              ? error.message
              : "Failed to load plan details";
          set({ error: errorMessage, isLoading: false });
          throw error;
        }
      },

      refreshPlans: async () => {
        // Clear cached details and reload
        set({ planDetails: {}, selectedPlan: null });
        await get().loadPlans();
      },

      // ============================================
      // CRUD Actions
      // ============================================

      createPlan: async (request: ScheduleRequest) => {
        set({ isCreating: true, error: null });

        try {
          const response = await schedulingApi.createSchedule(request);

          if (response.agentSessionId) {
            // Store agent session and start polling
            set((current) => ({
              activeAgentSessionId: response.agentSessionId,
              agentSessions: {
                ...current.agentSessions,
                [response.agentSessionId!]: {
                  sessionId: response.agentSessionId!,
                  requestId: response.planId,
                  phase: "initialized",
                  iteration: 0,
                  taskCount: 0,
                  hasErrors: false,
                  errors: [],
                  isComplete: false,
                  messages: [],
                  createdAt: new Date().toISOString(),
                  updatedAt: new Date().toISOString(),
                },
              },
            }));

            // Start polling in background
            get().pollAgentSession(response.agentSessionId);
          }

          // Refresh plans list
          await get().loadPlans();

          set({ isCreating: false });
          return response.planId;
        } catch (error) {
          const errorMessage =
            error instanceof SchedulingApiError
              ? error.message
              : "Failed to create plan";
          set({ error: errorMessage, isCreating: false });
          throw error;
        }
      },

      deletePlan: async (planId: string) => {
        set({ isLoading: true, error: null });

        try {
          await schedulingApi.deletePlan(planId);

          // Remove from local state
          set((current) => {
            const newPlanDetails = { ...current.planDetails };
            delete newPlanDetails[planId];

            return {
              plans: current.plans.filter((p) => p.id !== planId),
              taskQueueItems: current.taskQueueItems.filter((t) => t.id !== planId),
              planDetails: newPlanDetails,
              selectedPlanId:
                current.selectedPlanId === planId ? null : current.selectedPlanId,
              selectedPlan:
                current.selectedPlan?.id === planId ? null : current.selectedPlan,
              isLoading: false,
            };
          });
        } catch (error) {
          const errorMessage =
            error instanceof SchedulingApiError
              ? error.message
              : "Failed to delete plan";
          set({ error: errorMessage, isLoading: false });
          throw error;
        }
      },

      approvePlan: async (planId: string) => {
        set({ isLoading: true, error: null });

        try {
          const updatedPlan = await schedulingApi.approvePlan(planId);

          // Update local state
          set((current) => {
            const taskQueueItem = planToTaskQueueItem(updatedPlan);

            return {
              planDetails: { ...current.planDetails, [planId]: updatedPlan },
              taskQueueItems: current.taskQueueItems.map((item) =>
                item.id === planId ? taskQueueItem : item
              ),
              plans: current.plans.map((p) =>
                p.id === planId ? { ...p, status: updatedPlan.status } : p
              ),
              selectedPlan:
                current.selectedPlanId === planId ? updatedPlan : current.selectedPlan,
              isLoading: false,
            };
          });
        } catch (error) {
          const errorMessage =
            error instanceof SchedulingApiError
              ? error.message
              : "Failed to approve plan";
          set({ error: errorMessage, isLoading: false });
          throw error;
        }
      },

      rejectPlan: async (planId: string, reason?: string) => {
        set({ isLoading: true, error: null });

        try {
          const updatedPlan = await schedulingApi.rejectPlan(planId, reason);

          // Update local state
          set((current) => {
            const taskQueueItem = planToTaskQueueItem(updatedPlan);

            return {
              planDetails: { ...current.planDetails, [planId]: updatedPlan },
              taskQueueItems: current.taskQueueItems.map((item) =>
                item.id === planId ? taskQueueItem : item
              ),
              plans: current.plans.map((p) =>
                p.id === planId ? { ...p, status: updatedPlan.status } : p
              ),
              selectedPlan:
                current.selectedPlanId === planId ? updatedPlan : current.selectedPlan,
              isLoading: false,
            };
          });
        } catch (error) {
          const errorMessage =
            error instanceof SchedulingApiError
              ? error.message
              : "Failed to reject plan";
          set({ error: errorMessage, isLoading: false });
          throw error;
        }
      },

      // ============================================
      // Validation Actions
      // ============================================

      validatePlan: async (planId: string) => {
        set({ isValidating: true, error: null });

        try {
          const result = await schedulingApi.validatePlan({ planId });

          set((current) => ({
            validationResults: { ...current.validationResults, [planId]: result },
            isValidating: false,
          }));

          return result;
        } catch (error) {
          const errorMessage =
            error instanceof SchedulingApiError
              ? error.message
              : "Failed to validate plan";
          set({ error: errorMessage, isValidating: false });
          throw error;
        }
      },

      // ============================================
      // Agent Session Actions
      // ============================================

      pollAgentSession: async (sessionId: string) => {
        try {
          await schedulingApi.pollAgentSession(
            sessionId,
            (session) => {
              set((current) => ({
                agentSessions: { ...current.agentSessions, [sessionId]: session },
              }));
            },
            2000,
            60
          );

          // Session completed, refresh plans
          await get().loadPlans();
          set({ activeAgentSessionId: null });
        } catch (error) {
          const errorMessage =
            error instanceof SchedulingApiError
              ? error.message
              : "Agent session polling failed";
          set({ error: errorMessage, activeAgentSessionId: null });
        }
      },

      clearAgentSession: (sessionId: string) => {
        set((current) => {
          const newSessions = { ...current.agentSessions };
          delete newSessions[sessionId];
          return {
            agentSessions: newSessions,
            activeAgentSessionId:
              current.activeAgentSessionId === sessionId
                ? null
                : current.activeAgentSessionId,
          };
        });
      },

      // ============================================
      // Selection Actions
      // ============================================

      selectPlan: (planId: string | null) => {
        if (!planId) {
          set({ selectedPlanId: null, selectedPlan: null });
          return;
        }

        const state = get();
        const cachedPlan = state.planDetails[planId];

        if (cachedPlan) {
          set({ selectedPlanId: planId, selectedPlan: cachedPlan });
        } else {
          set({ selectedPlanId: planId });
          // Load details in background
          get().loadPlanDetails(planId);
        }
      },

      getSelectedTaskQueueItem: () => {
        const state = get();
        if (!state.selectedPlanId) return null;
        return (
          state.taskQueueItems.find((item) => item.id === state.selectedPlanId) ||
          null
        );
      },

      // ============================================
      // Filter & Pagination Actions
      // ============================================

      setFilter: (filter: Partial<PlanFilter>) => {
        set((current) => ({
          filter: { ...current.filter, ...filter },
          pagination: { ...current.pagination, page: 1 }, // Reset to first page
        }));
        // Reload with new filter
        get().loadPlans();
      },

      resetFilter: () => {
        set({ filter: DEFAULT_FILTER, pagination: { ...DEFAULT_PAGINATION } });
        get().loadPlans();
      },

      setPage: (page: number) => {
        set((current) => ({
          pagination: { ...current.pagination, page },
        }));
        get().loadPlans();
      },

      setPageSize: (pageSize: number) => {
        set((current) => ({
          pagination: { ...current.pagination, pageSize, page: 1 },
        }));
        get().loadPlans();
      },

      // ============================================
      // Error Handling
      // ============================================

      clearError: () => set({ error: null }),
    }),
    {
      name: "grid-scheduling-storage",
      storage: createJSONStorage(() => localStorage),
      partialize: (state) => ({
        filter: state.filter,
        pagination: {
          page: 1, // Always start at page 1 on reload
          pageSize: state.pagination.pageSize,
          total: 0,
        },
      }),
    }
  )
);

// ============================================
// Helper Functions
// ============================================

/**
 * Maps backend PlanStatus to TaskQueueItem status
 */
function mapPlanStatusToQueueStatus(
  status: PlanStatus
): TaskQueueItem["status"] {
  const statusMap: Record<PlanStatus, TaskQueueItem["status"]> = {
    draft: "pending",
    ready: "awaiting_approval",
    requires_review: "awaiting_approval",
    approved: "pending",
    executing: "running",
    completed: "completed",
    cancelled: "failed",
  };
  return statusMap[status] || "pending";
}

// ============================================
// Selector Hooks
// ============================================

/**
 * Get task queue items filtered by status
 */
export const useFilteredTasks = (status?: TaskQueueItem["status"]) => {
  return useSchedulingStore((state) => {
    if (!status || status === ("all" as TaskQueueItem["status"])) {
      return state.taskQueueItems;
    }
    return state.taskQueueItems.filter((item) => item.status === status);
  });
};

/**
 * Get tasks awaiting approval
 */
export const useAwaitingApprovalTasks = () => {
  return useSchedulingStore((state) =>
    state.taskQueueItems.filter((item) => item.status === "awaiting_approval")
  );
};

/**
 * Get running tasks
 */
export const useRunningTasks = () => {
  return useSchedulingStore((state) =>
    state.taskQueueItems.filter((item) => item.status === "running")
  );
};

/**
 * Get task count by status
 */
export const useTaskCountByStatus = () => {
  return useSchedulingStore((state) => {
    const counts: Record<TaskQueueItem["status"], number> = {
      pending: 0,
      running: 0,
      completed: 0,
      failed: 0,
      awaiting_approval: 0,
    };

    state.taskQueueItems.forEach((item) => {
      counts[item.status]++;
    });

    return counts;
  });
};

export default useSchedulingStore;
