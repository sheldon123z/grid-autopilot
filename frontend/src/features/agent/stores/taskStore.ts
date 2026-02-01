// ============================================
// Agent Task Store - Task Management
// ============================================

import { create } from "zustand";
import { eventBus, EventTopics } from "../../../core/events";

// ============================================
// Types
// ============================================

export interface AgentTask {
  id: string;
  executionId: string;
  name: string;
  description?: string;
  status: "pending" | "in_progress" | "completed" | "failed";
  order: number;
  dependencies: string[];
  result?: any;
  error?: string;
  startTime?: number;
  endTime?: number;
}

interface TaskStoreState {
  // State
  tasks: Record<string, AgentTask>;
  executionTasks: Record<string, string[]>; // executionId -> taskIds

  // Actions
  createTask: (
    executionId: string,
    task: Omit<AgentTask, "id" | "status" | "executionId">
  ) => string;
  updateTask: (taskId: string, update: Partial<AgentTask>) => void;
  startTask: (taskId: string) => void;
  completeTask: (taskId: string, result?: any) => void;
  failTask: (taskId: string, error: string | Error) => void;
  getTask: (taskId: string) => AgentTask | null;
  getExecutionTasks: (executionId: string) => AgentTask[];
  clearExecutionTasks: (executionId: string) => void;
}

// ============================================
// Helper Functions
// ============================================

function generateTaskId(): string {
  return `task-${Date.now()}-${Math.random().toString(36).slice(2, 11)}`;
}

// ============================================
// Task Store
// ============================================

export const useTaskStore = create<TaskStoreState>()((set, get) => ({
  // Initial state
  tasks: {},
  executionTasks: {},

  // ========================================
  // Task Management
  // ========================================

  createTask: (
    executionId: string,
    task: Omit<AgentTask, "id" | "status" | "executionId">
  ) => {
    const taskId = generateTaskId();
    const newTask: AgentTask = {
      ...task,
      id: taskId,
      executionId,
      status: "pending",
    };

    set((state) => ({
      tasks: { ...state.tasks, [taskId]: newTask },
      executionTasks: {
        ...state.executionTasks,
        [executionId]: [...(state.executionTasks[executionId] || []), taskId],
      },
    }));

    // Publish event
    eventBus.publish(EventTopics.AGENT_TASK_CREATED, { taskId, executionId, task: newTask });

    console.log(`[TaskStore] Created task: ${taskId} for execution: ${executionId}`);

    return taskId;
  },

  updateTask: (taskId: string, update: Partial<AgentTask>) => {
    set((state) => ({
      tasks: {
        ...state.tasks,
        [taskId]: {
          ...state.tasks[taskId],
          ...update,
        },
      },
    }));

    // Publish event
    eventBus.publish(EventTopics.AGENT_TASK_UPDATED, { taskId, update });
  },

  startTask: (taskId: string) => {
    set((state) => ({
      tasks: {
        ...state.tasks,
        [taskId]: {
          ...state.tasks[taskId],
          status: "in_progress",
          startTime: Date.now(),
        },
      },
    }));

    console.log(`[TaskStore] Started task: ${taskId}`);
  },

  completeTask: (taskId: string, result?: any) => {
    set((state) => ({
      tasks: {
        ...state.tasks,
        [taskId]: {
          ...state.tasks[taskId],
          status: "completed",
          endTime: Date.now(),
          result,
        },
      },
    }));

    // Publish event
    eventBus.publish(EventTopics.AGENT_TASK_COMPLETED, { taskId, result });

    console.log(`[TaskStore] Completed task: ${taskId}`);
  },

  failTask: (taskId: string, error: string | Error) => {
    const errorMessage = error instanceof Error ? error.message : error;

    set((state) => ({
      tasks: {
        ...state.tasks,
        [taskId]: {
          ...state.tasks[taskId],
          status: "failed",
          endTime: Date.now(),
          error: errorMessage,
        },
      },
    }));

    console.error(`[TaskStore] Failed task: ${taskId}`, errorMessage);
  },

  getTask: (taskId: string) => {
    return get().tasks[taskId] || null;
  },

  getExecutionTasks: (executionId: string) => {
    const { tasks, executionTasks } = get();
    const taskIds = executionTasks[executionId] || [];
    return taskIds
      .map((id) => tasks[id])
      .filter(Boolean)
      .sort((a, b) => a.order - b.order);
  },

  clearExecutionTasks: (executionId: string) => {
    const { tasks, executionTasks } = get();
    const taskIds = executionTasks[executionId] || [];
    const newTasks = { ...tasks };

    taskIds.forEach((id) => {
      delete newTasks[id];
    });

    const newExecutionTasks = { ...executionTasks };
    delete newExecutionTasks[executionId];

    set({
      tasks: newTasks,
      executionTasks: newExecutionTasks,
    });

    console.log(`[TaskStore] Cleared ${taskIds.length} tasks for execution: ${executionId}`);
  },
}));
