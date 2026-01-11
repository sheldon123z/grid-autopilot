/**
 * ExecutionLogCard Component
 *
 * Displays real-time execution logs with progress tracking
 * and tool invocation details.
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
  pending: { icon: Clock, color: 'text-gray-400', bgColor: 'bg-gray-100 dark:bg-gray-700' },
  running: { icon: Loader2, color: 'text-blue-500', bgColor: 'bg-blue-100 dark:bg-blue-900/30' },
  success: { icon: CheckCircle, color: 'text-green-500', bgColor: 'bg-green-100 dark:bg-green-900/30' },
  failure: { icon: XCircle, color: 'text-red-500', bgColor: 'bg-red-100 dark:bg-red-900/30' },
  timeout: { icon: Clock, color: 'text-orange-500', bgColor: 'bg-orange-100 dark:bg-orange-900/30' },
  cancelled: { icon: XCircle, color: 'text-gray-500', bgColor: 'bg-gray-100 dark:bg-gray-700' },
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
          <div className="flex items-center gap-2 text-sm text-gray-600 dark:text-gray-400">
            <ChevronRight className="w-4 h-4" />
            <span>
              Step {content.step_id}: {content.step_title}
            </span>
          </div>
        )}

        {/* Summary Stats */}
        <div className="flex gap-4 text-sm">
          <div className="flex items-center gap-2">
            <Terminal className="w-4 h-4 text-gray-400" />
            <span className="text-gray-600 dark:text-gray-400">
              Total: {content.total_tools || logs.length}
            </span>
          </div>
          {content.successful !== undefined && (
            <div className="flex items-center gap-2">
              <CheckCircle className="w-4 h-4 text-green-500" />
              <span className="text-green-600 dark:text-green-400">
                {content.successful} successful
              </span>
            </div>
          )}
          {content.failed !== undefined && content.failed > 0 && (
            <div className="flex items-center gap-2">
              <XCircle className="w-4 h-4 text-red-500" />
              <span className="text-red-600 dark:text-red-400">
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
    </CardBase>
  );
};
