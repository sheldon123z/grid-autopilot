/**
 * PlanCard Component
 *
 * Displays an execution plan with steps, status indicators,
 * and action buttons for plan interaction.
 *
 * Design System: Electric Control Room v3.0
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
  pending: { icon: Circle, color: 'text-grid-muted' },
  in_progress: { icon: PlayCircle, color: 'text-grid-accent animate-pulse' },
  completed: { icon: CheckCircle, color: 'text-grid-success' },
  skipped: { icon: SkipForward, color: 'text-grid-dim' },
  failed: { icon: XCircle, color: 'text-grid-danger' },
  waiting_confirmation: { icon: AlertCircle, color: 'text-grid-warning' },
};

const phaseColors: Record<string, string> = {
  data_fetch: 'bg-grid-info/20 text-grid-info border border-grid-info/30',
  diagnosis: 'bg-purple-500/20 text-purple-400 border border-purple-500/30',
  hypothesis: 'bg-indigo-500/20 text-indigo-400 border border-indigo-500/30',
  validation: 'bg-grid-accent/20 text-grid-accent border border-grid-accent/30',
  disposal: 'bg-orange-500/20 text-orange-400 border border-orange-500/30',
  review: 'bg-grid-success/20 text-grid-success border border-grid-success/30',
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
            <span className="text-grid-muted font-mono text-xs uppercase tracking-wider">Progress</span>
            <span className="text-grid-text/80 font-mono">
              {completedSteps} / {steps.length} steps
            </span>
          </div>
          <div className="w-full bg-grid-surface rounded-full h-2 overflow-hidden">
            <div
              className="bg-gradient-to-r from-grid-accent to-grid-accent-bright h-2 rounded-full transition-all duration-500 shadow-[0_0_10px_rgba(0,240,255,0.4)]"
              style={{ width: `${progress}%` }}
            />
          </div>
        </div>

        {/* Reasoning */}
        {content.reasoning && (
          <div className="p-3 bg-grid-surface/50 rounded-lg border border-grid-border/30">
            <p className="text-sm text-grid-muted italic">
              {content.reasoning}
            </p>
          </div>
        )}

        {/* Steps List */}
        <div className="space-y-2">
          {steps.map((step) => {
            const StatusIcon = statusConfig[step.status]?.icon || Circle;
            const statusColor = statusConfig[step.status]?.color || 'text-grid-muted';

            return (
              <div
                key={step.step_id}
                className={`
                  p-3 rounded-lg border transition-all duration-200
                  ${step.status === 'in_progress'
                    ? 'border-grid-accent/50 bg-grid-accent/10 shadow-[0_0_15px_rgba(0,240,255,0.1)]'
                    : step.status === 'waiting_confirmation'
                      ? 'border-grid-warning/50 bg-grid-warning/10 shadow-[0_0_15px_rgba(255,200,0,0.1)]'
                      : 'border-grid-border/30 bg-grid-surface/30 hover:bg-grid-surface/50'
                  }
                `}
              >
                <div className="flex items-start gap-3">
                  {/* Status Icon */}
                  <StatusIcon className={`w-5 h-5 mt-0.5 ${statusColor}`} />

                  {/* Step Content */}
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2 flex-wrap">
                      <span className="font-medium text-grid-text">
                        {step.step_id}. {step.title}
                      </span>
                      <span className={`px-2 py-0.5 rounded text-xs font-mono ${phaseColors[step.phase] || 'bg-grid-surface text-grid-muted'}`}>
                        {step.phase.replace(/_/g, ' ')}
                      </span>
                    </div>

                    {step.description && (
                      <p className="mt-1 text-sm text-grid-muted">
                        {step.description}
                      </p>
                    )}

                    <div className="flex items-center gap-3 mt-2 text-xs text-grid-dim">
                      {step.estimated_duration && (
                        <span className="flex items-center gap-1">
                          <Clock className="w-3 h-3" />
                          {step.estimated_duration}
                        </span>
                      )}
                      {step.can_skip && (
                        <span className="text-grid-dim">Can skip</span>
                      )}
                      {step.requires_confirmation && (
                        <span className="text-grid-warning">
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
                        className="px-2 py-1 text-xs bg-grid-success text-grid-bg rounded hover:bg-grid-success/80 transition-colors cursor-pointer shadow-[0_0_10px_rgba(0,255,145,0.3)]"
                      >
                        Confirm
                      </button>
                      {step.can_skip && (
                        <button
                          onClick={() => handleStepAction(step.step_id, 'skip')}
                          className="px-2 py-1 text-xs bg-grid-surface text-grid-text border border-grid-border/50 rounded hover:bg-grid-elevated transition-colors cursor-pointer"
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
          <div className="flex items-center gap-2 text-sm text-grid-muted">
            <Clock className="w-4 h-4" />
            <span className="font-mono">Estimated total: {content.total_duration}</span>
          </div>
        )}
      </div>
    </CardBase>
  );
};
