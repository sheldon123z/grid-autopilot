/**
 * useQuickActions Hook
 *
 * React hook for managing quick actions.
 * Fetches quick actions from backend and handles action execution.
 */

import { useState, useCallback, useEffect, useMemo } from 'react';

// ============================================
// Types
// ============================================

export type QuickActionCategory =
  | 'query'
  | 'diagnosis'
  | 'operation'
  | 'report'
  | 'monitoring';

export interface ParamSchema {
  type: string;
  properties?: Record<string, {
    type: string;
    description?: string;
    enum?: string[];
  }>;
  required?: string[];
}

export interface QuickAction {
  id: string;
  label: string;
  description: string;
  category: QuickActionCategory;
  icon: string;
  requiresParams: boolean;
  paramsSchema: ParamSchema | null;
  tags: string[];
}

export interface QuickActionsByCategory {
  query: QuickAction[];
  diagnosis: QuickAction[];
  operation: QuickAction[];
  report: QuickAction[];
  monitoring: QuickAction[];
}

export interface UseQuickActionsState {
  actions: QuickAction[];
  actionsByCategory: QuickActionsByCategory;
  isLoading: boolean;
  error: string | null;
}

export interface UseQuickActionsActions {
  fetchActions: () => Promise<void>;
  getAction: (actionId: string) => QuickAction | undefined;
  getActionsByCategory: (category: QuickActionCategory) => QuickAction[];
  getActionsByTags: (tags: string[]) => QuickAction[];
  generateMessage: (actionId: string, params?: Record<string, string>) => string | null;
  executeAction: (
    actionId: string,
    params: Record<string, string>,
    onExecute: (message: string) => void
  ) => void;
}

export interface UseQuickActionsReturn extends UseQuickActionsState, UseQuickActionsActions {}

// ============================================
// API
// ============================================

const API_BASE = '/api/v1/agent';

async function fetchQuickActionsFromApi(): Promise<QuickAction[]> {
  const response = await fetch(`${API_BASE}/quick-actions`);

  if (!response.ok) {
    throw new Error('Failed to fetch quick actions');
  }

  const data = await response.json();
  return data.actions || data;
}

// ============================================
// Default Actions (fallback when API unavailable)
// ============================================

const DEFAULT_ACTIONS: QuickAction[] = [
  // Query Actions
  {
    id: 'query_realtime_data',
    label: '查询实时数据',
    description: '查询设备的实时量测数据',
    category: 'query',
    icon: 'activity',
    requiresParams: true,
    paramsSchema: {
      type: 'object',
      properties: {
        device_id: { type: 'string', description: '设备ID' },
      },
      required: ['device_id'],
    },
    tags: ['realtime', 'data', 'query'],
  },
  {
    id: 'view_active_alarms',
    label: '查看活跃告警',
    description: '获取当前所有活跃告警',
    category: 'query',
    icon: 'alert-triangle',
    requiresParams: false,
    paramsSchema: null,
    tags: ['alarm', 'active', 'monitoring'],
  },
  {
    id: 'view_grid_situation',
    label: '查看电网态势',
    description: '获取当前电网运行态势概览',
    category: 'query',
    icon: 'monitor',
    requiresParams: false,
    paramsSchema: null,
    tags: ['situation', 'overview', 'monitoring'],
  },
  {
    id: 'query_maintenance_plans',
    label: '查询检修计划',
    description: '查询今日或本周的检修计划',
    category: 'query',
    icon: 'calendar',
    requiresParams: true,
    paramsSchema: {
      type: 'object',
      properties: {
        time_range: { type: 'string', enum: ['今日', '本周', '本月'], description: '时间范围' },
      },
      required: ['time_range'],
    },
    tags: ['maintenance', 'plan', 'schedule'],
  },
  // Diagnosis Actions
  {
    id: 'diagnose_alarm',
    label: '诊断告警',
    description: '对告警进行故障诊断分析',
    category: 'diagnosis',
    icon: 'search',
    requiresParams: true,
    paramsSchema: {
      type: 'object',
      properties: {
        alarm_id: { type: 'string', description: '告警ID' },
      },
      required: ['alarm_id'],
    },
    tags: ['diagnosis', 'alarm', 'fault'],
  },
  {
    id: 'assess_risk',
    label: '评估风险',
    description: '评估当前电网运行风险',
    category: 'diagnosis',
    icon: 'shield',
    requiresParams: false,
    paramsSchema: null,
    tags: ['risk', 'assessment', 'security'],
  },
  // Operation Actions
  {
    id: 'generate_operation_ticket',
    label: '生成操作票',
    description: '生成倒闸操作票',
    category: 'operation',
    icon: 'file-text',
    requiresParams: true,
    paramsSchema: {
      type: 'object',
      properties: {
        operation_type: { type: 'string', enum: ['停电', '送电', '倒闸', '转供'], description: '操作类型' },
        target_devices: { type: 'string', description: '目标设备' },
      },
      required: ['operation_type', 'target_devices'],
    },
    tags: ['ticket', 'operation', 'switching'],
  },
  {
    id: 'start_autopilot',
    label: '启动自主巡航',
    description: '启动自主巡航任务',
    category: 'operation',
    icon: 'navigation',
    requiresParams: true,
    paramsSchema: {
      type: 'object',
      properties: {
        patrol_type: { type: 'string', enum: ['例行', '重点', '紧急'], description: '巡航类型' },
      },
      required: ['patrol_type'],
    },
    tags: ['autopilot', 'patrol', 'execution'],
  },
  // Report Actions
  {
    id: 'generate_patrol_report',
    label: '生成巡航报告',
    description: '生成自主巡航报告',
    category: 'report',
    icon: 'file-text',
    requiresParams: true,
    paramsSchema: {
      type: 'object',
      properties: {
        patrol_id: { type: 'string', description: '巡航任务ID' },
      },
      required: ['patrol_id'],
    },
    tags: ['report', 'patrol', 'autopilot'],
  },
  // Monitoring Actions
  {
    id: 'check_device_status',
    label: '检查设备状态',
    description: '检查设备的当前运行状态',
    category: 'monitoring',
    icon: 'cpu',
    requiresParams: true,
    paramsSchema: {
      type: 'object',
      properties: {
        device_id: { type: 'string', description: '设备ID' },
      },
      required: ['device_id'],
    },
    tags: ['status', 'device', 'monitoring'],
  },
];

// Message templates for generating user messages
const MESSAGE_TEMPLATES: Record<string, string> = {
  query_realtime_data: '请查询{device_id}的实时数据',
  query_topology: '请显示{region}区域的电网拓扑结构',
  view_grid_situation: '请显示当前电网运行态势',
  view_active_alarms: '请显示当前所有活跃告警',
  query_maintenance_plans: '请显示{time_range}的检修计划',
  diagnose_alarm: '请诊断告警{alarm_id}的故障原因',
  analyze_anomaly: '请分析{device_id}设备的数据异常',
  trace_root_cause: '请追踪故障{fault_id}的根本原因',
  assess_risk: '请评估当前电网运行风险',
  generate_operation_ticket: '请为{target_devices}生成{operation_type}操作票',
  generate_work_ticket: '请为{work_location}的{work_content}生成工作票',
  generate_disposal_plan: '请为故障{fault_id}生成处置方案',
  start_autopilot: '请启动{patrol_type}自主巡航任务',
  generate_patrol_report: '请生成巡航任务{patrol_id}的报告',
  generate_incident_report: '请生成事故{incident_id}的分析报告',
  explain_diagnosis: '请解释诊断{diagnosis_id}的结论',
  monitor_execution: '请显示执行{execution_id}的进度',
  check_device_status: '请检查{device_id}设备的运行状态',
};

// ============================================
// Hook Implementation
// ============================================

export function useQuickActions(): UseQuickActionsReturn {
  const [actions, setActions] = useState<QuickAction[]>(DEFAULT_ACTIONS);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Compute actions by category
  const actionsByCategory = useMemo<QuickActionsByCategory>(() => {
    const result: QuickActionsByCategory = {
      query: [],
      diagnosis: [],
      operation: [],
      report: [],
      monitoring: [],
    };

    for (const action of actions) {
      if (action.category in result) {
        result[action.category].push(action);
      }
    }

    return result;
  }, [actions]);

  // Fetch actions from API
  const fetchActions = useCallback(async (): Promise<void> => {
    setIsLoading(true);
    setError(null);

    try {
      const fetchedActions = await fetchQuickActionsFromApi();
      setActions(fetchedActions);
    } catch (e) {
      const errorMessage = e instanceof Error ? e.message : 'Failed to fetch quick actions';
      setError(errorMessage);
      // Keep default actions on error
      console.warn('Using default quick actions due to API error:', errorMessage);
    } finally {
      setIsLoading(false);
    }
  }, []);

  // Fetch on mount
  useEffect(() => {
    fetchActions();
  }, [fetchActions]);

  // Get action by ID
  const getAction = useCallback(
    (actionId: string): QuickAction | undefined => {
      return actions.find((a) => a.id === actionId);
    },
    [actions]
  );

  // Get actions by category
  const getActionsByCategory = useCallback(
    (category: QuickActionCategory): QuickAction[] => {
      return actionsByCategory[category] || [];
    },
    [actionsByCategory]
  );

  // Get actions by tags
  const getActionsByTags = useCallback(
    (tags: string[]): QuickAction[] => {
      const tagSet = new Set(tags);
      return actions.filter((a) => a.tags.some((t) => tagSet.has(t)));
    },
    [actions]
  );

  // Generate message from action and params
  const generateMessage = useCallback(
    (actionId: string, params?: Record<string, string>): string | null => {
      const action = getAction(actionId);
      if (!action) return null;

      const template = MESSAGE_TEMPLATES[actionId];
      if (!template) return action.label;

      let message = template;
      if (params) {
        for (const [key, value] of Object.entries(params)) {
          const placeholder = `{${key}}`;
          message = message.replace(placeholder, value);
        }
      }

      return message;
    },
    [getAction]
  );

  // Execute action
  const executeAction = useCallback(
    (
      actionId: string,
      params: Record<string, string>,
      onExecute: (message: string) => void
    ): void => {
      const message = generateMessage(actionId, params);
      if (message) {
        onExecute(message);
      }
    },
    [generateMessage]
  );

  return {
    // State
    actions,
    actionsByCategory,
    isLoading,
    error,
    // Actions
    fetchActions,
    getAction,
    getActionsByCategory,
    getActionsByTags,
    generateMessage,
    executeAction,
  };
}

export default useQuickActions;
