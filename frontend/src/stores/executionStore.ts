import { create } from "zustand";
import type {
  ExecutionDetail,
  ExecutionNotification,
  ExecutionSummary,
} from "../types/execution";
import { executionAdapters, getAdapterForSource } from "../services/executionAdapters";

const POLL_INTERVAL_MS = 8000;

const getExecutionKey = (summary: ExecutionSummary) =>
  `${summary.source}:${summary.executionId}`;

const buildNotificationMessage = (summary: ExecutionSummary) => {
  switch (summary.status) {
    case "completed":
      return "Execution completed successfully.";
    case "failed":
      return "Execution failed. Review the details for next steps.";
    case "confirming":
    case "waiting_confirmation":
      return "Execution requires confirmation.";
    case "cancelled":
      return "Execution was cancelled.";
    default:
      return `Status update: ${summary.status}`;
  }
};

export const initialExecutionState = {
  executions: [] as ExecutionSummary[],
  details: {} as Record<string, ExecutionDetail>,
  selectedExecutionKey: null as string | null,
  notifications: [] as ExecutionNotification[],
  lastStatuses: {} as Record<string, string>,
  isLoading: false,
  error: null as string | null,
  pollingId: null as number | null,
  hasLoadedOnce: false,
};

interface ExecutionStoreState {
  executions: ExecutionSummary[];
  details: Record<string, ExecutionDetail>;
  selectedExecutionKey: string | null;
  notifications: ExecutionNotification[];
  lastStatuses: Record<string, string>;
  isLoading: boolean;
  error: string | null;
  pollingId: number | null;
  hasLoadedOnce: boolean;

  loadExecutions: () => Promise<void>;
  loadExecutionDetail: (summary: ExecutionSummary) => Promise<void>;
  selectExecution: (summary: ExecutionSummary | null) => void;
  markNotificationRead: (notificationId: string) => void;
  startPolling: () => void;
  stopPolling: () => void;
  reset: () => void;
}

export const useExecutionStore = create<ExecutionStoreState>((set, get) => ({
  ...initialExecutionState,

  loadExecutions: async () => {
    set({ isLoading: true, error: null });
    try {
      const results = await Promise.all(
        executionAdapters.map((adapter) =>
          adapter.listExecutions().catch(() => [])
        )
      );
      const executions = results.flat();
      executions.sort(
        (a, b) => new Date(b.updatedAt).getTime() - new Date(a.updatedAt).getTime()
      );

      set((state) => {
        const nextStatuses: Record<string, string> = { ...state.lastStatuses };
        const notifications = [...state.notifications];

        executions.forEach((summary) => {
          const key = getExecutionKey(summary);
          const previousStatus = nextStatuses[key];
          const statusChanged =
            state.hasLoadedOnce && previousStatus && previousStatus !== summary.status;

          if (statusChanged) {
            if (
              ["completed", "failed", "confirming", "waiting_confirmation", "cancelled"].includes(
                summary.status
              )
            ) {
              const notificationId = `${key}-${summary.status}-${summary.updatedAt}`;
              notifications.unshift({
                id: notificationId,
                executionId: summary.executionId,
                source: summary.source,
                title: summary.title || "Execution Update",
                message: buildNotificationMessage(summary),
                status: summary.status,
                createdAt: new Date().toISOString(),
                read: false,
              });
            }
          }

          nextStatuses[key] = summary.status;
        });

        return {
          executions,
          lastStatuses: nextStatuses,
          notifications: notifications.slice(0, 50),
          isLoading: false,
          hasLoadedOnce: true,
        };
      });
    } catch (error) {
      set({
        isLoading: false,
        error: error instanceof Error ? error.message : "Failed to load executions",
      });
    }
  },

  loadExecutionDetail: async (summary) => {
    const adapter = getAdapterForSource(summary.source);
    if (!adapter) return;

    const detail = await adapter.getExecutionDetail(summary.executionId);
    if (!detail) return;

    const key = getExecutionKey(summary);
    set((state) => ({
      details: { ...state.details, [key]: detail },
    }));
  },

  selectExecution: (summary) => {
    if (!summary) {
      set({ selectedExecutionKey: null });
      return;
    }
    const key = getExecutionKey(summary);
    set({ selectedExecutionKey: key });
  },

  markNotificationRead: (notificationId) => {
    set((state) => ({
      notifications: state.notifications.map((notification) =>
        notification.id === notificationId
          ? { ...notification, read: true }
          : notification
      ),
    }));
  },

  startPolling: () => {
    const { pollingId } = get();
    if (pollingId) return;
    const id = window.setInterval(() => {
      get().loadExecutions();
    }, POLL_INTERVAL_MS);
    set({ pollingId: id });
  },

  stopPolling: () => {
    const { pollingId } = get();
    if (!pollingId) return;
    window.clearInterval(pollingId);
    set({ pollingId: null });
  },

  reset: () => {
    set({ ...initialExecutionState });
  },
}));
