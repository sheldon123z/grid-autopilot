/**
 * ExecutionLogCard Component
 *
 * Displays real-time execution logs with progress tracking
 * and tool invocation details.
 *
 * Design System: Electric Control Room v3.0
 */

import React from 'react';
import {
  CheckCircle,
  XCircle,
  Clock,
  Loader2,
  Terminal,
  ChevronRight,
} from 'lucide-react';
import { CardBase } from './CardBase';
import type { CardData } from './index';

export interface ExecutionLogCardProps {
  data: CardData;
  onAction?: (actionId: string, payload?: Record<string, unknown>) => void;
}

type ExecutionStatus = 'pending' | 'running' | 'success' | 'failure' | 'timeout' | 'cancelled';

const statusConfig: Record<ExecutionStatus, { icon: React.FC<{ className?: string }>; color: string; bgColor: string }> = {
  pending: { icon: Clock, color: 'text-grid-muted', bgColor: 'bg-grid-surface/50' },
  running: { icon: Loader2, color: 'text-grid-accent', bgColor: 'bg-grid-accent/10' },
  success: { icon: CheckCircle, color: 'text-grid-success', bgColor: 'bg-grid-success/10' },
  failure: { icon: XCircle, color: 'text-grid-danger', bgColor: 'bg-grid-danger/10' },
  timeout: { icon: Clock, color: 'text-grid-warning', bgColor: 'bg-grid-warning/10' },
  cancelled: { icon: XCircle, color: 'text-grid-dim', bgColor: 'bg-grid-surface/50' },
};

export const ExecutionLogCard: React.FC<ExecutionLogCardProps> = ({ data, onAction }) => {
  const content = data.content as {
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
  };

  const logs = content.logs || [];
  const isRunning = logs.some(l => l.status === 'running');

  return (
    <CardBase
      cardId={data.card_id}
      title={data.title}
      expandable={data.expandable}
      defaultExpanded={data.expanded}
      actions={data.actions}
      onAction={onAction}
      variant={content.failed && content.failed > 0 ? 'error' : isRunning ? 'info' : 'default'}
    >
      <div className="space-y-4">
        {/* Step Info */}
        {content.step_title && (
          <div className="flex items-center gap-2 text-sm text-grid-muted">
            <ChevronRight className="w-4 h-4" />
            <span className="font-mono">
              Step {content.step_id}: {content.step_title}
            </span>
          </div>
        )}

        {/* Summary Stats */}
        <div className="flex gap-4 text-sm">
          <div className="flex items-center gap-2">
            <Terminal className="w-4 h-4 text-grid-muted" />
            <span className="text-grid-muted font-mono">
              Total: {content.total_tools || logs.length}
            </span>
          </div>
          {content.successful !== undefined && (
            <div className="flex items-center gap-2">
              <CheckCircle className="w-4 h-4 text-grid-success" />
              <span className="text-grid-success font-mono">
                {content.successful} successful
              </span>
            </div>
          )}
          {content.failed !== undefined && content.failed > 0 && (
            <div className="flex items-center gap-2">
              <XCircle className="w-4 h-4 text-grid-danger" />
              <span className="text-grid-danger font-mono">
                {content.failed} failed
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
                className={`p-2 rounded border border-grid-border/20 ${config.bgColor}`}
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
    </CardBase>
  );
};
