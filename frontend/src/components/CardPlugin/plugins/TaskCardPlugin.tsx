/**
 * TaskCard Plugin
 *
 * Displays a structured task definition extracted from natural language.
 * Shows task type, scope, priority, risk level, and expected outputs.
 *
 * Design System: Electric Control Room v3.0
 */

import {
  Target,
  Clock,
  MapPin,
  Settings,
  FileOutput,
} from 'lucide-react';
import { CardCategory, type ReactCardPlugin, type CardPluginProps } from '../types';

/**
 * Task card data structure
 */
export interface TaskCardData {
  task_id?: string;
  task_type?: string;
  title?: string;
  description?: string;
  scope?: {
    regions?: string[];
    device_types?: string[];
    time_range?: { start?: string; end?: string };
    equipment_ids?: string[];
  };
  priority?: 'high' | 'medium' | 'low';
  risk_level?: 'critical' | 'high' | 'medium' | 'low' | 'unknown';
  focus_areas?: string[];
  expected_outputs?: string[];
}

const priorityColors = {
  high: 'text-grid-danger bg-grid-danger/20 border border-grid-danger/30',
  medium: 'text-grid-warning bg-grid-warning/20 border border-grid-warning/30',
  low: 'text-grid-success bg-grid-success/20 border border-grid-success/30',
};

const riskColors = {
  critical: 'text-grid-danger bg-grid-danger/20 border border-grid-danger/30 shadow-[0_0_8px_rgba(255,55,90,0.3)]',
  high: 'text-orange-400 bg-orange-500/20 border border-orange-500/30',
  medium: 'text-grid-warning bg-grid-warning/20 border border-grid-warning/30',
  low: 'text-grid-success bg-grid-success/20 border border-grid-success/30',
  unknown: 'text-grid-muted bg-grid-surface border border-grid-border/30',
};

/**
 * TaskCard Component
 */
export function TaskCardComponent({ data: rawData }: CardPluginProps) {
  const content = rawData as TaskCardData;

  return (
    <div
      className="
        rounded-lg border border-grid-isdp/40
        bg-grid-isdp/10 backdrop-blur-sm
        shadow-lg shadow-grid-isdp/10
        p-4
      "
    >
      <div className="space-y-4">
        {/* Task Type and ID */}
        <div className="flex items-center gap-2 text-sm">
          <Target className="w-4 h-4 text-grid-isdp" />
          <span className="font-medium text-grid-text font-display">
            {content.task_type?.replace(/_/g, ' ').toUpperCase()}
          </span>
          {content.task_id && (
            <span className="text-grid-muted font-mono text-xs">
              ({content.task_id})
            </span>
          )}
        </div>

        {/* Title */}
        {content.title && (
          <h3 className="font-semibold text-grid-text font-display">
            {content.title}
          </h3>
        )}

        {/* Description */}
        {content.description && (
          <p className="text-sm text-grid-muted font-body">
            {content.description}
          </p>
        )}

        {/* Priority and Risk */}
        <div className="flex gap-3">
          {content.priority && (
            <span
              className={`px-2 py-1 rounded text-xs font-mono ${
                priorityColors[content.priority] || priorityColors.medium
              }`}
            >
              Priority: {content.priority.toUpperCase()}
            </span>
          )}
          {content.risk_level && (
            <span
              className={`px-2 py-1 rounded text-xs font-mono ${
                riskColors[content.risk_level] || riskColors.unknown
              }`}
            >
              Risk: {content.risk_level.toUpperCase()}
            </span>
          )}
        </div>

        {/* Scope */}
        {content.scope && (
          <div className="space-y-2">
            <h4 className="text-xs font-mono text-grid-muted uppercase tracking-wider">
              Scope
            </h4>
            <div className="grid grid-cols-2 gap-2 text-sm">
              {content.scope.regions && content.scope.regions.length > 0 && (
                <div className="flex items-start gap-2 p-2 rounded bg-grid-surface/30 border border-grid-border/20">
                  <MapPin className="w-4 h-4 text-grid-accent mt-0.5" />
                  <div>
                    <span className="text-grid-dim font-mono text-xs">
                      Regions:
                    </span>
                    <p className="text-grid-text font-mono">
                      {content.scope.regions.join(', ')}
                    </p>
                  </div>
                </div>
              )}
              {content.scope.device_types &&
                content.scope.device_types.length > 0 && (
                  <div className="flex items-start gap-2 p-2 rounded bg-grid-surface/30 border border-grid-border/20">
                    <Settings className="w-4 h-4 text-grid-accent mt-0.5" />
                    <div>
                      <span className="text-grid-dim font-mono text-xs">
                        Devices:
                      </span>
                      <p className="text-grid-text font-mono">
                        {content.scope.device_types.join(', ')}
                      </p>
                    </div>
                  </div>
                )}
              {content.scope.time_range && (
                <div className="flex items-start gap-2 p-2 rounded bg-grid-surface/30 border border-grid-border/20">
                  <Clock className="w-4 h-4 text-grid-accent mt-0.5" />
                  <div>
                    <span className="text-grid-dim font-mono text-xs">
                      Time Range:
                    </span>
                    <p className="text-grid-text font-mono">
                      {content.scope.time_range.start} -{' '}
                      {content.scope.time_range.end}
                    </p>
                  </div>
                </div>
              )}
            </div>
          </div>
        )}

        {/* Focus Areas */}
        {content.focus_areas && content.focus_areas.length > 0 && (
          <div>
            <h4 className="text-xs font-mono text-grid-muted uppercase tracking-wider mb-2">
              Focus Areas
            </h4>
            <div className="flex flex-wrap gap-2">
              {content.focus_areas.map((area, i) => (
                <span
                  key={i}
                  className="px-2 py-1 bg-grid-isdp/20 text-grid-isdp border border-grid-isdp/30 rounded text-xs font-mono"
                >
                  {area.replace(/_/g, ' ')}
                </span>
              ))}
            </div>
          </div>
        )}

        {/* Expected Outputs */}
        {content.expected_outputs && content.expected_outputs.length > 0 && (
          <div>
            <h4 className="text-xs font-mono text-grid-muted uppercase tracking-wider mb-2">
              Expected Outputs
            </h4>
            <div className="flex flex-wrap gap-2">
              {content.expected_outputs.map((output, i) => (
                <span
                  key={i}
                  className="flex items-center gap-1 px-2 py-1 bg-grid-surface/50 text-grid-text border border-grid-border/30 rounded text-xs font-mono"
                >
                  <FileOutput className="w-3 h-3 text-grid-accent" />
                  {output.replace(/_/g, ' ')}
                </span>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

/**
 * Task Card Plugin Definition
 */
export const taskCardPlugin: ReactCardPlugin = {
  id: 'task',
  version: '1.0.0',
  name: 'Task Card',
  description:
    'Displays structured task definitions with scope, priority, and expected outputs',
  category: CardCategory.BUSINESS,
  mode: 'react',
  component: TaskCardComponent,
};

export default taskCardPlugin;
