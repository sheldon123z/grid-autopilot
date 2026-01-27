/**
 * PlanCard Plugin
 *
 * Displays an execution plan with steps, status indicators,
 * and action buttons for plan interaction.
 *
 * Design System: Electric Control Room v3.0
 */

import {
  CheckCircle,
  Circle,
  PlayCircle,
  SkipForward,
  XCircle,
  Clock,
  AlertCircle,
} from 'lucide-react';
import { CardCategory, type ReactCardPlugin, type CardPluginProps } from '../types';

/**
 * Step status types
 */
type StepStatus =
  | 'pending'
  | 'in_progress'
  | 'completed'
  | 'skipped'
  | 'failed'
  | 'waiting_confirmation';

/**
 * Plan step data structure
 */
interface PlanStep {
  step_id: number;
  phase: string;
  title: string;
  description?: string;
  status: StepStatus;
  can_skip?: boolean;
  requires_confirmation?: boolean;
  estimated_duration?: string;
}

/**
 * Plan card data structure
 */
export interface PlanCardData {
  plan_id?: string;
  task_id?: string;
  steps?: PlanStep[];
  total_duration?: string;
  reasoning?: string;
}

const statusConfig: Record<
  StepStatus,
  { icon: React.FC<{ className?: string }>; color: string; glow?: string }
> = {
  pending: { icon: Circle, color: 'text-grid-muted' },
  in_progress: { icon: PlayCircle, color: 'text-grid-accent animate-pulse', glow: 'shadow-[0_0_8px_rgba(0,240,255,0.4)]' },
  completed: { icon: CheckCircle, color: 'text-grid-success' },
  skipped: { icon: SkipForward, color: 'text-grid-dim' },
  failed: { icon: XCircle, color: 'text-grid-danger' },
  waiting_confirmation: { icon: AlertCircle, color: 'text-grid-warning animate-pulse' },
};

const phaseColors: Record<string, string> = {
  data_fetch: 'bg-grid-accent/20 text-grid-accent border border-grid-accent/30',
  diagnosis: 'bg-purple-500/20 text-purple-400 border border-purple-500/30',
  hypothesis: 'bg-indigo-500/20 text-indigo-400 border border-indigo-500/30',
  validation: 'bg-grid-gmcp/20 text-grid-gmcp border border-grid-gmcp/30',
  disposal: 'bg-orange-500/20 text-orange-400 border border-orange-500/30',
  review: 'bg-grid-success/20 text-grid-success border border-grid-success/30',
};

/**
 * PlanCard Component
 */
export function PlanCardComponent({
  cardId,
  data: rawData,
  onAction,
}: CardPluginProps) {
  const content = rawData as PlanCardData;
  const steps = content.steps || [];
  const completedSteps = steps.filter((s) => s.status === 'completed').length;
  const progress = steps.length > 0 ? (completedSteps / steps.length) * 100 : 0;

  const handleStepAction = (stepId: number, action: string) => {
    if (onAction) {
      onAction(`step_${action}`, cardId, { step_id: stepId });
    }
  };

  return (
    <div
      className="
        rounded-lg border border-grid-border/50
        bg-grid-panel/80 backdrop-blur-sm
        shadow-lg
        p-4
      "
    >
      <div className="space-y-4">
        {/* Progress Bar */}
        <div className="space-y-2">
          <div className="flex justify-between text-sm">
            <span className="text-grid-muted font-mono">Progress</span>
            <span className="text-grid-text font-mono">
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
            <p className="text-sm text-grid-muted italic font-body">
              {content.reasoning}
            </p>
          </div>
        )}

        {/* Steps List */}
        <div className="space-y-2">
          {steps.map((step) => {
            const StatusIcon = statusConfig[step.status]?.icon || Circle;
            const statusColor = statusConfig[step.status]?.color || 'text-grid-muted';
            const statusGlow = statusConfig[step.status]?.glow || '';

            return (
              <div
                key={step.step_id}
                className={`
                  p-3 rounded-lg border transition-all duration-300
                  ${
                    step.status === 'in_progress'
                      ? 'border-grid-accent/50 bg-grid-accent/10 shadow-[0_0_15px_rgba(0,240,255,0.15)]'
                      : step.status === 'waiting_confirmation'
                        ? 'border-grid-warning/50 bg-grid-warning/10 shadow-[0_0_15px_rgba(255,200,0,0.15)]'
                        : 'border-grid-border/30 bg-grid-surface/30'
                  }
                `}
              >
                <div className="flex items-start gap-3">
                  {/* Status Icon */}
                  <div className={statusGlow ? `rounded-full ${statusGlow}` : ''}>
                    <StatusIcon className={`w-5 h-5 mt-0.5 ${statusColor}`} />
                  </div>

                  {/* Step Content */}
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2 flex-wrap">
                      <span className="font-medium text-grid-text font-display">
                        {step.step_id}. {step.title}
                      </span>
                      <span
                        className={`px-2 py-0.5 rounded text-xs font-mono ${
                          phaseColors[step.phase] || 'bg-grid-surface text-grid-muted border border-grid-border/30'
                        }`}
                      >
                        {step.phase.replace(/_/g, ' ')}
                      </span>
                    </div>

                    {step.description && (
                      <p className="mt-1 text-sm text-grid-muted font-body">
                        {step.description}
                      </p>
                    )}

                    <div className="flex items-center gap-3 mt-2 text-xs text-grid-dim font-mono">
                      {step.estimated_duration && (
                        <span className="flex items-center gap-1">
                          <Clock className="w-3 h-3" />
                          {step.estimated_duration}
                        </span>
                      )}
                      {step.can_skip && (
                        <span className="text-grid-muted">Can skip</span>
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
                          className="px-2 py-1 text-xs bg-grid-surface text-grid-text border border-grid-border/30 rounded hover:bg-grid-elevated transition-colors cursor-pointer"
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
          <div className="flex items-center gap-2 text-sm text-grid-muted font-mono">
            <Clock className="w-4 h-4" />
            <span>Estimated total: {content.total_duration}</span>
          </div>
        )}
      </div>
    </div>
  );
}

/**
 * Plan Card Plugin Definition
 */
export const planCardPlugin: ReactCardPlugin = {
  id: 'plan',
  version: '1.0.0',
  name: 'Plan Card',
  description:
    'Displays execution plans with steps, status indicators, and interactive actions',
  category: CardCategory.BUSINESS,
  mode: 'react',
  component: PlanCardComponent,
};

export default planCardPlugin;
