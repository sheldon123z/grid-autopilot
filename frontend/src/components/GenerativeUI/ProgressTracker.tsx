/**
 * ProgressTracker - Multi-agent execution progress visualization
 *
 * Shows:
 * - Current phase indicator
 * - Sub-agent status
 * - Overall progress bar
 * - Time elapsed
 */

import React from 'react';
import type { SupervisorPhase, AgentExecInfo } from '@/stores/agentStore';

// ============================================
// Types
// ============================================

export interface ProgressTrackerProps {
  /** Current supervisor phase */
  phase: SupervisorPhase;
  /** Sub-agent execution statuses */
  agentExecutions: Record<string, AgentExecInfo>;
  /** Start time of the execution */
  startTime?: string;
  /** Overall progress (0-100) */
  progress?: number;
  /** Whether the execution is active */
  isActive?: boolean;
}

// ============================================
// Constants
// ============================================

const PHASE_CONFIG: Record<SupervisorPhase, {
  label: string;
  icon: string;
  color: string;
  order: number;
}> = {
  idle: { label: 'Idle', icon: '⏸️', color: 'text-gray-500', order: 0 },
  analyzing: { label: 'Analyzing', icon: '🔍', color: 'text-blue-500', order: 1 },
  dispatching: { label: 'Dispatching', icon: '📤', color: 'text-purple-500', order: 2 },
  executing: { label: 'Executing', icon: '⚡', color: 'text-yellow-500', order: 3 },
  waiting_human: { label: 'Awaiting Human', icon: '👤', color: 'text-orange-500', order: 4 },
  aggregating: { label: 'Aggregating', icon: '📊', color: 'text-indigo-500', order: 5 },
  completed: { label: 'Completed', icon: '✅', color: 'text-green-500', order: 6 },
  failed: { label: 'Failed', icon: '❌', color: 'text-red-500', order: -1 },
  cancelled: { label: 'Cancelled', icon: '⛔', color: 'text-gray-500', order: -1 },
};

const AGENT_STATUS_STYLES: Record<AgentExecInfo['status'], {
  bg: string;
  text: string;
  icon: string;
}> = {
  pending: { bg: 'bg-gray-100', text: 'text-gray-600', icon: '⏳' },
  running: { bg: 'bg-blue-100', text: 'text-blue-700', icon: '🔄' },
  completed: { bg: 'bg-green-100', text: 'text-green-700', icon: '✓' },
  failed: { bg: 'bg-red-100', text: 'text-red-700', icon: '✕' },
};

// ============================================
// Helper Functions
// ============================================

function formatDuration(startTime: string): string {
  const start = new Date(startTime).getTime();
  const now = Date.now();
  const seconds = Math.floor((now - start) / 1000);

  if (seconds < 60) return `${seconds}s`;
  const minutes = Math.floor(seconds / 60);
  const remainingSeconds = seconds % 60;
  if (minutes < 60) return `${minutes}m ${remainingSeconds}s`;
  const hours = Math.floor(minutes / 60);
  const remainingMinutes = minutes % 60;
  return `${hours}h ${remainingMinutes}m`;
}

// ============================================
// Sub Components
// ============================================

interface PhaseIndicatorProps {
  phase: SupervisorPhase;
}

function PhaseIndicator({ phase }: PhaseIndicatorProps) {
  const config = PHASE_CONFIG[phase];
  const phases: SupervisorPhase[] = ['analyzing', 'dispatching', 'executing', 'aggregating', 'completed'];

  return (
    <div className="space-y-2">
      <div className="flex items-center gap-2">
        <span className="text-xl">{config.icon}</span>
        <span className={`font-semibold ${config.color}`}>{config.label}</span>
      </div>

      {/* Phase Progress Bar */}
      <div className="flex items-center gap-1">
        {phases.map((p, index) => {
          const pConfig = PHASE_CONFIG[p];
          const isCurrent = p === phase;
          const isPast = config.order > pConfig.order && config.order >= 0;
          const isFailed = phase === 'failed' || phase === 'cancelled';

          return (
            <React.Fragment key={p}>
              <div
                className={`
                  w-6 h-6 rounded-full flex items-center justify-center text-xs transition-all
                  ${isCurrent
                    ? 'bg-blue-500 text-white ring-2 ring-blue-200'
                    : isPast
                      ? 'bg-green-500 text-white'
                      : isFailed && p === phase
                        ? 'bg-red-500 text-white'
                        : 'bg-gray-200 text-gray-500'
                  }
                `}
                title={pConfig.label}
              >
                {isPast ? '✓' : index + 1}
              </div>
              {index < phases.length - 1 && (
                <div
                  className={`flex-1 h-1 rounded ${
                    isPast ? 'bg-green-500' : 'bg-gray-200'
                  }`}
                />
              )}
            </React.Fragment>
          );
        })}
      </div>
    </div>
  );
}

interface AgentStatusCardProps {
  name: string;
  info: AgentExecInfo;
}

function AgentStatusCard({ name, info }: AgentStatusCardProps) {
  const style = AGENT_STATUS_STYLES[info.status];

  return (
    <div className={`p-2 rounded ${style.bg} flex items-center gap-2`}>
      <span className="text-sm">{style.icon}</span>
      <div className="flex-1 min-w-0">
        <div className={`text-sm font-medium ${style.text} truncate`}>
          {name}
        </div>
        {info.status === 'running' && (
          <div className="h-1 bg-blue-200 rounded-full overflow-hidden mt-1">
            <div className="h-full bg-blue-500 w-1/2 animate-pulse" />
          </div>
        )}
        {info.error && (
          <div className="text-xs text-red-600 truncate" title={info.error}>
            {info.error}
          </div>
        )}
      </div>
      {info.completedAt && info.startedAt && (
        <span className="text-xs text-gray-500">
          {formatDuration(info.startedAt)}
        </span>
      )}
    </div>
  );
}

// ============================================
// Main Component
// ============================================

export function ProgressTracker({
  phase,
  agentExecutions,
  startTime,
  progress,
  isActive = true,
}: ProgressTrackerProps) {
  const agents = Object.entries(agentExecutions);
  const completedCount = agents.filter(([, info]) => info.status === 'completed').length;
  const runningCount = agents.filter(([, info]) => info.status === 'running').length;
  const failedCount = agents.filter(([, info]) => info.status === 'failed').length;

  const calculatedProgress = agents.length > 0
    ? Math.round((completedCount / agents.length) * 100)
    : progress || 0;

  return (
    <div className="bg-white border border-gray-200 rounded-lg shadow-sm overflow-hidden">
      {/* Header */}
      <div className="px-4 py-3 bg-gray-50 border-b border-gray-200">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <span className="text-lg">📈</span>
            <h3 className="font-semibold text-gray-900">Execution Progress</h3>
          </div>
          {startTime && isActive && (
            <span className="text-sm text-gray-500">
              Elapsed: {formatDuration(startTime)}
            </span>
          )}
        </div>
      </div>

      <div className="p-4 space-y-4">
        {/* Phase Indicator */}
        <PhaseIndicator phase={phase} />

        {/* Overall Progress */}
        <div className="space-y-1">
          <div className="flex justify-between text-sm">
            <span className="text-gray-600">Overall Progress</span>
            <span className="font-medium text-gray-900">{calculatedProgress}%</span>
          </div>
          <div className="h-2 bg-gray-200 rounded-full overflow-hidden">
            <div
              className={`h-full transition-all duration-500 ${
                phase === 'failed' ? 'bg-red-500' : 'bg-blue-500'
              }`}
              style={{ width: `${calculatedProgress}%` }}
            />
          </div>
        </div>

        {/* Agent Status Summary */}
        {agents.length > 0 && (
          <div className="flex gap-4 text-sm">
            <span className="text-gray-500">
              <span className="font-medium text-green-600">{completedCount}</span> completed
            </span>
            {runningCount > 0 && (
              <span className="text-gray-500">
                <span className="font-medium text-blue-600">{runningCount}</span> running
              </span>
            )}
            {failedCount > 0 && (
              <span className="text-gray-500">
                <span className="font-medium text-red-600">{failedCount}</span> failed
              </span>
            )}
          </div>
        )}

        {/* Agent Cards */}
        {agents.length > 0 && (
          <div className="space-y-2">
            <div className="text-sm font-medium text-gray-700">Sub-Agents</div>
            <div className="grid gap-2">
              {agents.map(([name, info]) => (
                <AgentStatusCard key={name} name={name} info={info} />
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

export default ProgressTracker;
