/**
 * CardActionHandler
 *
 * Handles card action execution and maps actions to API calls.
 * Provides toast notifications and confirmation modals for high-risk actions.
 */

import type { CardData, CardAction } from './index';

// ============================================
// Types
// ============================================

export type ActionType =
  | 'confirm'
  | 'reject'
  | 'modify'
  | 'execute'
  | 'navigate'
  | 'copy'
  | 'download'
  | 'expand'
  | 'collapse';

export interface ActionResult {
  success: boolean;
  message: string;
  data?: unknown;
}

export interface ActionContext {
  cardId: string;
  cardType: string;
  cardData: CardData;
  action: CardAction;
}

export type ToastType = 'success' | 'error' | 'warning' | 'info';

export interface ToastConfig {
  type: ToastType;
  title: string;
  message: string;
  duration?: number;
}

export interface ConfirmationConfig {
  title: string;
  message: string;
  confirmLabel?: string;
  cancelLabel?: string;
  isDangerous?: boolean;
}

export interface ActionHandlerOptions {
  showToast?: (config: ToastConfig) => void;
  showConfirmation?: (config: ConfirmationConfig) => Promise<boolean>;
  onNavigate?: (path: string) => void;
  onCopy?: (text: string) => Promise<boolean>;
  onDownload?: (filename: string, content: string | Blob) => void;
}

// ============================================
// API
// ============================================

const API_BASE = '/api/v1/agent/card-actions';

async function executeCardAction(
  cardType: string,
  actionId: string,
  cardData: Record<string, unknown>
): Promise<ActionResult> {
  const response = await fetch(`${API_BASE}/execute`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      card_type: cardType,
      action_id: actionId,
      card_data: cardData,
    }),
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({ message: 'Action failed' }));
    return {
      success: false,
      message: error.message || 'Action failed',
    };
  }

  return response.json();
}

// ============================================
// High-risk action definitions
// ============================================

const HIGH_RISK_ACTIONS: Record<string, string[]> = {
  DiagnosisCard: ['execute_plan'],
  TicketDraftCard: ['submit_ticket', 'execute_operations'],
  PlanCard: ['execute_plan', 'apply_changes'],
  ExecutionLogCard: ['rollback_execution'],
  RiskAssessmentCard: ['override_risk', 'proceed_anyway'],
};

const DANGEROUS_ACTIONS: Record<string, string[]> = {
  TicketDraftCard: ['emergency_execute'],
  ExecutionLogCard: ['force_rollback'],
};

// ============================================
// Action Handlers
// ============================================

type ActionHandler = (
  context: ActionContext,
  options: ActionHandlerOptions
) => Promise<ActionResult>;

const actionHandlers: Record<ActionType, ActionHandler> = {
  confirm: async (context, options) => {
    const { cardType, action, cardData } = context;
    const actionId = action.action_id;

    // Check if high-risk action requires confirmation
    const isHighRisk = HIGH_RISK_ACTIONS[cardType]?.includes(actionId);
    const isDangerous = DANGEROUS_ACTIONS[cardType]?.includes(actionId);

    if ((isHighRisk || isDangerous) && options.showConfirmation) {
      const confirmed = await options.showConfirmation({
        title: isDangerous ? '危险操作确认' : '操作确认',
        message: `确定要执行 "${action.label}" 操作吗？${isDangerous ? '此操作可能会产生不可逆的影响。' : ''}`,
        confirmLabel: action.label,
        cancelLabel: '取消',
        isDangerous,
      });

      if (!confirmed) {
        return { success: false, message: '操作已取消' };
      }
    }

    // Execute the action via API
    const result = await executeCardAction(cardType, actionId, cardData.content);

    // Show toast notification
    if (options.showToast) {
      options.showToast({
        type: result.success ? 'success' : 'error',
        title: result.success ? '操作成功' : '操作失败',
        message: result.message,
      });
    }

    return result;
  },

  reject: async (context, options) => {
    const { cardType, action, cardData } = context;

    const result = await executeCardAction(cardType, action.action_id, cardData.content);

    if (options.showToast) {
      options.showToast({
        type: result.success ? 'info' : 'error',
        title: result.success ? '已拒绝' : '操作失败',
        message: result.message,
      });
    }

    return result;
  },

  modify: async (context, options) => {
    const { cardType, action, cardData } = context;

    const result = await executeCardAction(cardType, action.action_id, cardData.content);

    if (options.showToast) {
      options.showToast({
        type: result.success ? 'info' : 'error',
        title: result.success ? '修改请求已提交' : '操作失败',
        message: result.message,
      });
    }

    return result;
  },

  execute: async (context, options) => {
    const { cardType, action, cardData } = context;
    const actionId = action.action_id;

    // Always confirm execution actions
    if (options.showConfirmation) {
      const isDangerous = DANGEROUS_ACTIONS[cardType]?.includes(actionId);
      const confirmed = await options.showConfirmation({
        title: '执行确认',
        message: `确定要执行 "${action.label}" 吗？`,
        confirmLabel: '执行',
        cancelLabel: '取消',
        isDangerous,
      });

      if (!confirmed) {
        return { success: false, message: '执行已取消' };
      }
    }

    const result = await executeCardAction(cardType, actionId, cardData.content);

    if (options.showToast) {
      options.showToast({
        type: result.success ? 'success' : 'error',
        title: result.success ? '执行成功' : '执行失败',
        message: result.message,
      });
    }

    return result;
  },

  navigate: async (context, options) => {
    const { action } = context;
    const path = action.payload?.path as string | undefined;

    if (!path) {
      return { success: false, message: '导航路径无效' };
    }

    if (options.onNavigate) {
      options.onNavigate(path);
      return { success: true, message: '正在跳转...' };
    }

    // Fallback to window.location
    window.location.href = path;
    return { success: true, message: '正在跳转...' };
  },

  copy: async (context, options) => {
    const { action, cardData } = context;
    const contentKey = action.payload?.contentKey as string | undefined;
    const content = contentKey
      ? String(cardData.content[contentKey] ?? '')
      : JSON.stringify(cardData.content, null, 2);

    let success = false;

    if (options.onCopy) {
      success = await options.onCopy(content);
    } else {
      try {
        await navigator.clipboard.writeText(content);
        success = true;
      } catch {
        success = false;
      }
    }

    if (options.showToast) {
      options.showToast({
        type: success ? 'success' : 'error',
        title: success ? '已复制' : '复制失败',
        message: success ? '内容已复制到剪贴板' : '无法复制到剪贴板',
        duration: 2000,
      });
    }

    return {
      success,
      message: success ? '内容已复制' : '复制失败',
    };
  },

  download: async (context, options) => {
    const { action, cardData } = context;
    const filename = (action.payload?.filename as string) || `${cardData.card_type}_${cardData.card_id}.json`;
    const contentKey = action.payload?.contentKey as string | undefined;
    const content = contentKey
      ? String(cardData.content[contentKey] ?? '')
      : JSON.stringify(cardData.content, null, 2);

    if (options.onDownload) {
      options.onDownload(filename, content);
    } else {
      // Default download implementation
      const blob = new Blob([content], { type: 'application/json' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
    }

    if (options.showToast) {
      options.showToast({
        type: 'success',
        title: '下载开始',
        message: `正在下载 ${filename}`,
        duration: 2000,
      });
    }

    return { success: true, message: '下载已开始' };
  },

  expand: async (context) => {
    // Expand is typically handled by the card component itself
    return { success: true, message: '已展开', data: { expanded: true } };
  },

  collapse: async (context) => {
    // Collapse is typically handled by the card component itself
    return { success: true, message: '已折叠', data: { expanded: false } };
  },
};

// ============================================
// CardActionHandler Class
// ============================================

export class CardActionHandler {
  private options: ActionHandlerOptions;

  constructor(options: ActionHandlerOptions = {}) {
    this.options = options;
  }

  /**
   * Handle a card action
   */
  async handleAction(
    cardData: CardData,
    actionId: string,
    payload?: Record<string, unknown>
  ): Promise<ActionResult> {
    // Find the action in card data
    const action = cardData.actions.find((a) => a.action_id === actionId);

    if (!action) {
      return {
        success: false,
        message: `Action not found: ${actionId}`,
      };
    }

    // Create context
    const context: ActionContext = {
      cardId: cardData.card_id,
      cardType: cardData.card_type,
      cardData,
      action: {
        ...action,
        payload: { ...action.payload, ...payload },
      },
    };

    // Get action type
    const actionType = action.action_type as ActionType;
    const handler = actionHandlers[actionType];

    if (!handler) {
      // Default to confirm handler for unknown action types
      return actionHandlers.confirm(context, this.options);
    }

    return handler(context, this.options);
  }

  /**
   * Create action callback for card components
   */
  createActionCallback(
    cardData: CardData
  ): (actionId: string, payload?: Record<string, unknown>) => void {
    return (actionId: string, payload?: Record<string, unknown>) => {
      this.handleAction(cardData, actionId, payload).catch((error) => {
        console.error('Action handler error:', error);
        if (this.options.showToast) {
          this.options.showToast({
            type: 'error',
            title: '操作失败',
            message: error instanceof Error ? error.message : '未知错误',
          });
        }
      });
    };
  }

  /**
   * Update handler options
   */
  setOptions(options: Partial<ActionHandlerOptions>): void {
    this.options = { ...this.options, ...options };
  }
}

// ============================================
// Factory Function
// ============================================

let defaultHandler: CardActionHandler | null = null;

/**
 * Get default card action handler instance
 */
export function getCardActionHandler(options?: ActionHandlerOptions): CardActionHandler {
  if (!defaultHandler) {
    defaultHandler = new CardActionHandler(options);
  } else if (options) {
    defaultHandler.setOptions(options);
  }
  return defaultHandler;
}

/**
 * Create a new card action handler
 */
export function createCardActionHandler(options?: ActionHandlerOptions): CardActionHandler {
  return new CardActionHandler(options);
}

// ============================================
// React Hook Helper
// ============================================

export function useCardActionHandler(options?: ActionHandlerOptions): {
  handler: CardActionHandler;
  handleAction: (
    cardData: CardData,
    actionId: string,
    payload?: Record<string, unknown>
  ) => Promise<ActionResult>;
  createCallback: (
    cardData: CardData
  ) => (actionId: string, payload?: Record<string, unknown>) => void;
} {
  const handler = getCardActionHandler(options);

  return {
    handler,
    handleAction: handler.handleAction.bind(handler),
    createCallback: handler.createActionCallback.bind(handler),
  };
}

export default CardActionHandler;
