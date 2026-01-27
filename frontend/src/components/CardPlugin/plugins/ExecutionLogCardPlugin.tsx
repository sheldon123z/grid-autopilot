/**
 * ExecutionLogCardPlugin
 *
 * Displays real-time execution logs with progress tracking
 * and tool invocation details.
 *
 * Design System: Electric Control Room v3.0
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
const statusConfig: Record<ExecutionStatus, { icon: typeof Clock; color: string; bgColor: string; glow?: string }> = {
  pending: { icon: Clock, color: 'text-grid-muted', bgColor: 'bg-grid-surface/50' },
  running: { icon: Loader2, color: 'text-grid-accent', bgColor: 'bg-grid-accent/10', glow: 'shadow-[0_0_10px_rgba(0,240,255,0.2)]' },
  success: { icon: CheckCircle, color: 'text-grid-success', bgColor: 'bg-grid-success/10' },
  failure: { icon: XCircle, color: 'text-grid-danger', bgColor: 'bg-grid-danger/10' },
  timeout: { icon: Clock, color: 'text-grid-warning', bgColor: 'bg-grid-warning/10' },
  cancelled: { icon: XCircle, color: 'text-grid-dim', bgColor: 'bg-grid-surface/50' },
};

/**
 * Determine card variant based on status
 */
function getCardVariant(failed?: number, isRunning?: boolean): string {
  if (failed && failed > 0) {
    return 'border-grid-danger/40 bg-grid-danger/5 shadow-[0_0_20px_rgba(255,55,90,0.1)]';
  }
  if (isRunning) {
    return 'border-grid-accent/40 bg-grid-accent/5 shadow-[0_0_20px_rgba(0,240,255,0.1)]';
  }
  return 'border-grid-border/50';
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
        rounded-lg border shadow-lg overflow-hidden
        bg-grid-panel/80 backdrop-blur-sm
        ${variant}
      `}
      aria-labelledby={titleId}
    >
      {/* Header */}
      <header
        className={`
          flex items-center justify-between px-4 py-3
          ${expandable ? 'cursor-pointer hover:bg-grid-surface/30' : ''}
          bg-grid-panel/60 border-b border-grid-border/20
        `}
        onClick={handleToggle}
        onKeyDown={handleKeyDown}
        role={expandable ? 'button' : undefined}
        tabIndex={expandable ? 0 : undefined}
        aria-expanded={expandable ? isExpanded : undefined}
        aria-controls={expandable ? contentId : undefined}
      >
        <h3 id={titleId} className="font-medium text-grid-text font-display">
          {data.title || 'Execution Log'}
        </h3>
        {expandable && (
          <button
            className="p-1 rounded hover:bg-grid-surface/50 focus:outline-none focus:ring-2 focus:ring-grid-accent/50"
            aria-label={isExpanded ? 'Collapse card' : 'Expand card'}
            onClick={(e) => {
              e.stopPropagation();
              handleToggle();
            }}
            tabIndex={-1}
            type="button"
          >
            {isExpanded ? (
              <ChevronUp className="w-4 h-4 text-grid-muted" aria-hidden="true" />
            ) : (
              <ChevronDown className="w-4 h-4 text-grid-muted" aria-hidden="true" />
            )}
          </button>
        )}
      </header>

      {/* Content */}
      {(!expandable || isExpanded) && (
        <div
          id={contentId}
          className="px-4 py-3"
          role="region"
          aria-labelledby={titleId}
        >
          <div className="space-y-4">
            {/* Step Info */}
            {data.step_title && (
              <div className="flex items-center gap-2 text-sm text-grid-muted font-mono">
                <ChevronRight className="w-4 h-4" />
                <span>
                  Step {data.step_id}: {data.step_title}
                </span>
              </div>
            )}

            {/* Summary Stats */}
            <div className="flex gap-4 text-sm">
              <div className="flex items-center gap-2">
                <Terminal className="w-4 h-4 text-grid-muted" />
                <span className="text-grid-muted font-mono">
                  Total: {data.total_tools || logs.length}
                </span>
              </div>
              {data.successful !== undefined && (
                <div className="flex items-center gap-2">
                  <CheckCircle className="w-4 h-4 text-grid-success" />
                  <span className="text-grid-success font-mono">
                    {data.successful} successful
                  </span>
                </div>
              )}
              {data.failed !== undefined && data.failed > 0 && (
                <div className="flex items-center gap-2">
                  <XCircle className="w-4 h-4 text-grid-danger" />
                  <span className="text-grid-danger font-mono">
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
                    className={`p-2 rounded border border-grid-border/20 ${config.bgColor} ${config.glow || ''}`}
                  >
                    <div className="flex items-center gap-2">
                      <StatusIcon
                        className={`w-4 h-4 ${config.color} ${log.status === 'running' ? 'animate-spin' : ''}`}
                      />
                      <span className="font-semibold text-grid-text">
                        {log.tool_name}
                      </span>
                      {log.duration_ms !== undefined && log.status !== 'running' && (
                        <span className="text-grid-muted">
                          ({log.duration_ms.toFixed(0)}ms)
                        </span>
                      )}
                      {log.started_at && (
                        <span className="text-grid-dim ml-auto">
                          {new Date(log.started_at).toLocaleTimeString()}
                        </span>
                      )}
                    </div>

                    {log.error && (
                      <div className="mt-1 pl-6 text-grid-danger">
                        Error: {log.error}
                      </div>
                    )}

                    {log.output_summary && log.status === 'success' && (
                      <div className="mt-1 pl-6 text-grid-muted truncate">
                        {log.output_summary}
                      </div>
                    )}
                  </div>
                );
              })}
            </div>

            {/* Running Indicator */}
            {isRunning && (
              <div className="flex items-center gap-2 text-sm text-grid-accent">
                <Loader2 className="w-4 h-4 animate-spin" />
                <span className="font-mono">Execution in progress...</span>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Action Bar */}
      {actions.length > 0 && (!expandable || isExpanded) && (
        <footer
          className="px-4 py-3 border-t border-grid-border/20 bg-grid-surface/30 flex gap-2 flex-wrap"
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
                px-3 py-1.5 rounded-md text-sm font-medium transition-colors cursor-pointer
                focus:outline-none focus:ring-2 focus:ring-offset-1 focus:ring-offset-grid-bg
                ${action.style === 'primary'
                  ? 'bg-grid-accent text-grid-bg hover:bg-grid-accent-bright focus:ring-grid-accent shadow-[0_0_10px_rgba(0,240,255,0.3)]'
                  : action.style === 'danger'
                  ? 'bg-grid-danger text-white hover:bg-grid-danger/80 focus:ring-grid-danger shadow-[0_0_10px_rgba(255,55,90,0.3)]'
                  : 'bg-grid-surface text-grid-text border border-grid-border/30 hover:bg-grid-elevated focus:ring-grid-accent'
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
