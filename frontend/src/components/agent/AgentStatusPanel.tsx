/**
 * AgentStatusPanel - Compact status display for agent execution
 *
 * Shows:
 * - Current phase indicator
 * - Connection status
 * - Progress summary
 * - Quick actions
 */

import React from 'react';
import { useAgentStore, selectPhase, selectIsProcessing } from '@/stores/agentStore';
import type { SupervisorPhase } from '@/stores/agentStore';

// ============================================
// Types
// ============================================

export interface AgentStatusPanelProps {
  /** Callback when cancel is clicked */
  onCancel?: () => void;
  /** Show detailed info */
  detailed?: boolean;
  /** Custom class name */
  className?: string;
}

// ============================================
// Constants
// ============================================

const PHASE_CONFIG: Record<SupervisorPhase, {
  label: string;
  icon: string;
  color: string;
  bgColor: string;
}> = {
  idle: { label: 'Ready', icon: '⏸️', color: 'text-gray-600', bgColor: 'bg-gray-100' },
  analyzing: { label: 'Analyzing...', icon: '🔍', color: 'text-blue-600', bgColor: 'bg-blue-50' },
  dispatching: { label: 'Dispatching...', icon: '📤', color: 'text-purple-600', bgColor: 'bg-purple-50' },
  executing: { label: 'Executing...', icon: '⚡', color: 'text-yellow-600', bgColor: 'bg-yellow-50' },
  waiting_human: { label: 'Awaiting Input', icon: '👤', color: 'text-orange-600', bgColor: 'bg-orange-50' },
  aggregating: { label: 'Aggregating...', icon: '📊', color: 'text-indigo-600', bgColor: 'bg-indigo-50' },
  completed: { label: 'Completed', icon: '✅', color: 'text-green-600', bgColor: 'bg-green-50' },
  failed: { label: 'Failed', icon: '❌', color: 'text-red-600', bgColor: 'bg-red-50' },
  cancelled: { label: 'Cancelled', icon: '⛔', color: 'text-gray-600', bgColor: 'bg-gray-100' },
};

// ============================================
// Main Component
// ============================================

export function AgentStatusPanel({
  onCancel,
  detailed = false,
  className = '',
}: AgentStatusPanelProps) {
  const phase = useAgentStore(selectPhase);
  const isProcessing = useAgentStore(selectIsProcessing);
  const todoProgress = useAgentStore((state) => state.todoProgress);
  const agentExecutions = useAgentStore((state) => state.agentExecutions);

  const config = PHASE_CONFIG[phase];
  const runningAgents = Object.values(agentExecutions).filter(
    (e) => e.status === 'running'
  );

  // Don't show if idle
  if (phase === 'idle') {
    return null;
  }

  return (
    <div className={`${config.bgColor} border rounded-lg p-3 ${className}`}>
      <div className="flex items-center justify-between">
        {/* Status */}
        <div className="flex items-center gap-2">
          <span className="text-xl">{config.icon}</span>
          <div>
            <div className={`font-medium ${config.color}`}>
              {config.label}
            </div>
            {detailed && runningAgents.length > 0 && (
              <div className="text-xs text-gray-500">
                {runningAgents.map((a) => a.agentName).join(', ')}
              </div>
            )}
          </div>
        </div>

        {/* Progress / Actions */}
        <div className="flex items-center gap-3">
          {/* Todo Progress */}
          {todoProgress && todoProgress.total > 0 && (
            <div className="text-sm text-gray-600">
              <span className="font-medium">{todoProgress.completed}</span>
              <span className="text-gray-400">/{todoProgress.total}</span>
            </div>
          )}

          {/* Processing Indicator */}
          {isProcessing && (
            <div className="w-4 h-4 border-2 border-current border-t-transparent rounded-full animate-spin" />
          )}

          {/* Cancel Button */}
          {isProcessing && onCancel && (
            <button
              onClick={onCancel}
              className="px-2 py-1 text-xs text-gray-500 hover:text-red-600 hover:bg-red-50 rounded transition-colors"
              title="Cancel execution"
            >
              Cancel
            </button>
          )}
        </div>
      </div>

      {/* Progress Bar (if todo progress available) */}
      {detailed && todoProgress && todoProgress.total > 0 && (
        <div className="mt-2">
          <div className="h-1 bg-gray-200 rounded-full overflow-hidden">
            <div
              className="h-full bg-blue-500 transition-all duration-300"
              style={{
                width: `${(todoProgress.completed / todoProgress.total) * 100}%`,
              }}
            />
          </div>
        </div>
      )}
    </div>
  );
}

export default AgentStatusPanel;
