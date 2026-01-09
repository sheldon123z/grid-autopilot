/**
 * PlanCard Component
 *
 * Displays an execution plan with steps, status indicators,
 * and action buttons for plan interaction.
 */

import React from 'react';
import {
  CheckCircle,
  Circle,
  PlayCircle,
  SkipForward,
  XCircle,
  Clock,
  AlertCircle,
} from 'lucide-react';
import { CardBase } from './CardBase';
import type { CardData } from './index';

export interface PlanCardProps {
  data: CardData;
  onAction?: (actionId: string, payload?: Record<string, unknown>) => void;
}

type StepStatus = 'pending' | 'in_progress' | 'completed' | 'skipped' | 'failed' | 'waiting_confirmation';

const statusConfig: Record<StepStatus, { icon: React.FC<{ className?: string }>; color: string }> = {
  pending: { icon: Circle, color: 'text-gray-400' },
  in_progress: { icon: PlayCircle, color: 'text-blue-500 animate-pulse' },
  completed: { icon: CheckCircle, color: 'text-green-500' },
  skipped: { icon: SkipForward, color: 'text-gray-400' },
  failed: { icon: XCircle, color: 'text-red-500' },
  waiting_confirmation: { icon: AlertCircle, color: 'text-yellow-500' },
};

const phaseColors: Record<string, string> = {
  data_fetch: 'bg-blue-100 dark:bg-blue-900/30 text-blue-700 dark:text-blue-300',
  diagnosis: 'bg-purple-100 dark:bg-purple-900/30 text-purple-700 dark:text-purple-300',
  hypothesis: 'bg-indigo-100 dark:bg-indigo-900/30 text-indigo-700 dark:text-indigo-300',
  validation: 'bg-cyan-100 dark:bg-cyan-900/30 text-cyan-700 dark:text-cyan-300',
  disposal: 'bg-orange-100 dark:bg-orange-900/30 text-orange-700 dark:text-orange-300',
  review: 'bg-green-100 dark:bg-green-900/30 text-green-700 dark:text-green-300',
};

export const PlanCard: React.FC<PlanCardProps> = ({ data, onAction }) => {
  const content = data.content as {
    plan_id?: string;
    task_id?: string;
    steps?: Array<{
      step_id: number;
      phase: string;
      title: string;
      description?: string;
      status: StepStatus;
      can_skip?: boolean;
      requires_confirmation?: boolean;
      estimated_duration?: string;
    }>;
    total_duration?: string;
    reasoning?: string;
  };

  const steps = content.steps || [];
  const completedSteps = steps.filter(s => s.status === 'completed').length;
  const progress = steps.length > 0 ? (completedSteps / steps.length) * 100 : 0;

  const handleStepAction = (stepId: number, action: string) => {
    if (onAction) {
      onAction(`step_${action}`, { step_id: stepId });
    }
  };

  return (
    <CardBase
      cardId={data.card_id}
      title={data.title}
      expandable={data.expandable}
      defaultExpanded={data.expanded}
      actions={data.actions}
      onAction={onAction}
    >
      <div className="space-y-4">
        {/* Progress Bar */}
        <div className="space-y-2">
          <div className="flex justify-between text-sm">
            <span className="text-gray-500 dark:text-gray-400">Progress</span>
            <span className="text-gray-700 dark:text-gray-300">
              {completedSteps} / {steps.length} steps
            </span>
          </div>
          <div className="w-full bg-gray-200 dark:bg-gray-700 rounded-full h-2">
            <div
              className="bg-blue-600 h-2 rounded-full transition-all duration-300"
              style={{ width: `${progress}%` }}
            />
          </div>
        </div>

        {/* Reasoning */}
        {content.reasoning && (
          <div className="p-3 bg-gray-50 dark:bg-gray-800 rounded-lg">
            <p className="text-sm text-gray-600 dark:text-gray-400 italic">
              {content.reasoning}
            </p>
          </div>
        )}

        {/* Steps List */}
        <div className="space-y-2">
          {steps.map((step, index) => {
            const StatusIcon = statusConfig[step.status]?.icon || Circle;
            const statusColor = statusConfig[step.status]?.color || 'text-gray-400';

            return (
              <div
                key={step.step_id}
                className={`
                  p-3 rounded-lg border
                  ${step.status === 'in_progress'
                    ? 'border-blue-300 dark:border-blue-700 bg-blue-50 dark:bg-blue-900/20'
                    : step.status === 'waiting_confirmation'
                      ? 'border-yellow-300 dark:border-yellow-700 bg-yellow-50 dark:bg-yellow-900/20'
                      : 'border-gray-200 dark:border-gray-700 bg-white dark:bg-gray-800'
                  }
                `}
              >
                <div className="flex items-start gap-3">
                  {/* Status Icon */}
                  <StatusIcon className={`w-5 h-5 mt-0.5 ${statusColor}`} />

                  {/* Step Content */}
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2 flex-wrap">
                      <span className="font-medium text-gray-900 dark:text-gray-100">
                        {step.step_id}. {step.title}
                      </span>
                      <span className={`px-2 py-0.5 rounded text-xs font-medium ${phaseColors[step.phase] || 'bg-gray-100 text-gray-700'}`}>
                        {step.phase.replace(/_/g, ' ')}
                      </span>
                    </div>

                    {step.description && (
                      <p className="mt-1 text-sm text-gray-500 dark:text-gray-400">
                        {step.description}
                      </p>
                    )}

                    <div className="flex items-center gap-3 mt-2 text-xs text-gray-500">
                      {step.estimated_duration && (
                        <span className="flex items-center gap-1">
                          <Clock className="w-3 h-3" />
                          {step.estimated_duration}
                        </span>
                      )}
                      {step.can_skip && (
                        <span className="text-gray-400">Can skip</span>
                      )}
                      {step.requires_confirmation && (
                        <span className="text-yellow-600 dark:text-yellow-400">
                          Requires confirmation
                        </span>
                      )}
                    </div>
                  </div>

                  {/* Step Actions */}
                  {step.status === 'waiting_confirmation' && (
                    <div className="flex gap-2">
                      <button
                        onClick={() => handleStepAction(step.step_id, 'confirm')}
                        className="px-2 py-1 text-xs bg-green-600 text-white rounded hover:bg-green-700"
                      >
                        Confirm
                      </button>
                      {step.can_skip && (
                        <button
                          onClick={() => handleStepAction(step.step_id, 'skip')}
                          className="px-2 py-1 text-xs bg-gray-200 dark:bg-gray-600 text-gray-700 dark:text-gray-200 rounded hover:bg-gray-300 dark:hover:bg-gray-500"
                        >
                          Skip
                        </button>
                      )}
                    </div>
                  )}
                </div>
              </div>
            );
          })}
        </div>

        {/* Total Duration */}
        {content.total_duration && (
          <div className="flex items-center gap-2 text-sm text-gray-500 dark:text-gray-400">
            <Clock className="w-4 h-4" />
            <span>Estimated total: {content.total_duration}</span>
          </div>
        )}
      </div>
    </CardBase>
  );
};
