/**
 * ExecutionLogCardPlugin
 *
 * Displays real-time execution logs with progress tracking
 * and tool invocation details.
 */

import { useState } from 'react';
import {
  CheckCircle,
  XCircle,
  Clock,
  Loader2,
  Terminal,
  ChevronRight,
  ChevronDown,
  ChevronUp,
} from 'lucide-react';
import { CardCategory, type ReactCardPlugin, type CardPluginProps } from '../types';

/**
 * Execution status types
 */
type ExecutionStatus = 'pending' | 'running' | 'success' | 'failure' | 'timeout' | 'cancelled';

/**
 * Data structure for ExecutionLogCard
 */
export interface ExecutionLogData {
  logs?: Array<{
    trace_id: string;
    tool_name: string;
    status: ExecutionStatus;
    duration_ms?: number;
    started_at?: string;
    error?: string;
    output_summary?: string;
  }>;
  step_id?: number;
  step_title?: string;
  total_tools?: number;
  successful?: number;
  failed?: number;
  title?: string;
  expandable?: boolean;
  expanded?: boolean;
}

/**
 * Status configuration mapping
 */
const statusConfig: Record<ExecutionStatus, { icon: typeof Clock; color: string; bgColor: string }> = {
  pending: { icon: Clock, color: 'text-gray-400', bgColor: 'bg-gray-100 dark:bg-gray-700' },
  running: { icon: Loader2, color: 'text-blue-500', bgColor: 'bg-blue-100 dark:bg-blue-900/30' },
  success: { icon: CheckCircle, color: 'text-green-500', bgColor: 'bg-green-100 dark:bg-green-900/30' },
  failure: { icon: XCircle, color: 'text-red-500', bgColor: 'bg-red-100 dark:bg-red-900/30' },
  timeout: { icon: Clock, color: 'text-orange-500', bgColor: 'bg-orange-100 dark:bg-orange-900/30' },
  cancelled: { icon: XCircle, color: 'text-gray-500', bgColor: 'bg-gray-100 dark:bg-gray-700' },
};

/**
 * Determine card variant based on status
 */
function getCardVariant(failed?: number, isRunning?: boolean): string {
  if (failed && failed > 0) {
    return 'border-red-200 dark:border-red-800 bg-red-50 dark:bg-red-900/20';
  }
  if (isRunning) {
    return 'border-blue-200 dark:border-blue-800 bg-blue-50 dark:bg-blue-900/20';
  }
  return 'border-gray-200 dark:border-gray-700';
}

/**
 * ExecutionLogCard Component
 */
export function ExecutionLogCardComponent({
  cardId,
  data,
  actions = [],
  onAction,
}: CardPluginProps<ExecutionLogData>) {
  const logs = data.logs || [];
  const isRunning = logs.some(l => l.status === 'running');
  const expandable = data.expandable !== false;
  const [isExpanded, setIsExpanded] = useState(data.expanded !== false);

  const handleToggle = () => {
    if (expandable) {
      setIsExpanded(!isExpanded);
    }
  };

  const handleAction = (actionId: string) => {
    if (onAction) {
      onAction(actionId, cardId);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (expandable && (e.key === 'Enter' || e.key === ' ')) {
      e.preventDefault();
      handleToggle();
    }
  };

  const titleId = `${cardId}-title`;
  const contentId = `${cardId}-content`;
  const variant = getCardVariant(data.failed, isRunning);

  return (
    <article
      id={cardId}
      className={`
        rounded-lg border shadow-sm overflow-hidden
        ${variant}
      `}
      aria-labelledby={titleId}
    >
      {/* Header */}
      <header
        className={`
          flex items-center justify-between px-4 py-3
          ${expandable ? 'cursor-pointer hover:bg-gray-50 dark:hover:bg-gray-800' : ''}
          bg-white dark:bg-gray-900
        `}
        onClick={handleToggle}
        onKeyDown={handleKeyDown}
        role={expandable ? 'button' : undefined}
        tabIndex={expandable ? 0 : undefined}
        aria-expanded={expandable ? isExpanded : undefined}
        aria-controls={expandable ? contentId : undefined}
      >
        <h3 id={titleId} className="font-medium text-gray-900 dark:text-gray-100">
          {data.title || 'Execution Log'}
        </h3>
        {expandable && (
          <button
            className="p-1 rounded hover:bg-gray-100 dark:hover:bg-gray-700 focus:outline-none focus:ring-2 focus:ring-blue-500/50"
            aria-label={isExpanded ? 'Collapse card' : 'Expand card'}
            onClick={(e) => {
              e.stopPropagation();
              handleToggle();
            }}
            tabIndex={-1}
            type="button"
          >
            {isExpanded ? (
              <ChevronUp className="w-4 h-4 text-gray-500" aria-hidden="true" />
            ) : (
              <ChevronDown className="w-4 h-4 text-gray-500" aria-hidden="true" />
            )}
          </button>
        )}
      </header>

      {/* Content */}
      {(!expandable || isExpanded) && (
        <div
          id={contentId}
          className="px-4 py-3 border-t border-gray-100 dark:border-gray-800"
          role="region"
          aria-labelledby={titleId}
        >
          <div className="space-y-4">
            {/* Step Info */}
            {data.step_title && (
              <div className="flex items-center gap-2 text-sm text-gray-600 dark:text-gray-400">
                <ChevronRight className="w-4 h-4" />
                <span>
                  Step {data.step_id}: {data.step_title}
                </span>
              </div>
            )}

            {/* Summary Stats */}
            <div className="flex gap-4 text-sm">
              <div className="flex items-center gap-2">
                <Terminal className="w-4 h-4 text-gray-400" />
                <span className="text-gray-600 dark:text-gray-400">
                  Total: {data.total_tools || logs.length}
                </span>
              </div>
              {data.successful !== undefined && (
                <div className="flex items-center gap-2">
                  <CheckCircle className="w-4 h-4 text-green-500" />
                  <span className="text-green-600 dark:text-green-400">
                    {data.successful} successful
                  </span>
                </div>
              )}
              {data.failed !== undefined && data.failed > 0 && (
                <div className="flex items-center gap-2">
                  <XCircle className="w-4 h-4 text-red-500" />
                  <span className="text-red-600 dark:text-red-400">
                    {data.failed} failed
                  </span>
                </div>
              )}
            </div>

            {/* Log Entries */}
            <div className="space-y-2 font-mono text-xs">
              {logs.map((log, index) => {
                const config = statusConfig[log.status] || statusConfig.pending;
                const StatusIcon = config.icon;

                return (
                  <div
                    key={log.trace_id || index}
                    className={`p-2 rounded ${config.bgColor}`}
                  >
                    <div className="flex items-center gap-2">
                      <StatusIcon
                        className={`w-4 h-4 ${config.color} ${log.status === 'running' ? 'animate-spin' : ''}`}
                      />
                      <span className="font-semibold text-gray-700 dark:text-gray-300">
                        {log.tool_name}
                      </span>
                      {log.duration_ms !== undefined && log.status !== 'running' && (
                        <span className="text-gray-500 dark:text-gray-400">
                          ({log.duration_ms.toFixed(0)}ms)
                        </span>
                      )}
                      {log.started_at && (
                        <span className="text-gray-400 dark:text-gray-500 ml-auto">
                          {new Date(log.started_at).toLocaleTimeString()}
                        </span>
                      )}
                    </div>

                    {log.error && (
                      <div className="mt-1 pl-6 text-red-600 dark:text-red-400">
                        Error: {log.error}
                      </div>
                    )}

                    {log.output_summary && log.status === 'success' && (
                      <div className="mt-1 pl-6 text-gray-500 dark:text-gray-400 truncate">
                        {log.output_summary}
                      </div>
                    )}
                  </div>
                );
              })}
            </div>

            {/* Running Indicator */}
            {isRunning && (
              <div className="flex items-center gap-2 text-sm text-blue-600 dark:text-blue-400">
                <Loader2 className="w-4 h-4 animate-spin" />
                <span>Execution in progress...</span>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Action Bar */}
      {actions.length > 0 && (!expandable || isExpanded) && (
        <footer
          className="px-4 py-3 border-t border-gray-100 dark:border-gray-800 bg-gray-50 dark:bg-gray-800/50 flex gap-2 flex-wrap"
          role="toolbar"
          aria-label="Card actions"
        >
          {actions.map((action) => (
            <button
              key={action.id}
              onClick={(e) => {
                e.stopPropagation();
                handleAction(action.id);
              }}
              className={`
                px-3 py-1.5 rounded-md text-sm font-medium transition-colors
                focus:outline-none focus:ring-2 focus:ring-offset-1
                ${action.style === 'primary'
                  ? 'bg-blue-600 text-white hover:bg-blue-700 focus:ring-blue-500'
                  : action.style === 'danger'
                  ? 'bg-red-600 text-white hover:bg-red-700 focus:ring-red-500'
                  : 'bg-white dark:bg-gray-700 text-gray-700 dark:text-gray-200 border border-gray-300 dark:border-gray-600 hover:bg-gray-50 dark:hover:bg-gray-600 focus:ring-gray-400'
                }
              `}
              aria-label={action.label}
              type="button"
            >
              {action.label}
            </button>
          ))}
        </footer>
      )}
    </article>
  );
}

/**
 * Plugin definition
 */
export const executionLogCardPlugin: ReactCardPlugin = {
  id: 'execution_log',
  version: '1.0.0',
  name: 'Execution Log Card',
  description: 'Displays real-time execution logs with progress tracking and tool invocation details',
  category: CardCategory.SYSTEM,
  mode: 'react',
  component: ExecutionLogCardComponent as React.ComponentType<CardPluginProps>,
};

export default executionLogCardPlugin;
