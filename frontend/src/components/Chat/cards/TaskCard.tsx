/**
 * TaskCard Component
 *
 * Displays a structured task definition extracted from natural language.
 * Shows task type, scope, priority, risk level, and expected outputs.
 *
 * Design System: Electric Control Room v3.0
 */

import React from 'react';
import {
  Target,
  Clock,
  MapPin,
  Settings,
  FileOutput,
} from 'lucide-react';
import { CardBase } from './CardBase';
import type { CardData } from './index';

export interface TaskCardProps {
  data: CardData;
  onAction?: (actionId: string, payload?: Record<string, unknown>) => void;
}

const priorityColors = {
  high: 'text-grid-danger bg-grid-danger/20 border border-grid-danger/30',
  medium: 'text-grid-warning bg-grid-warning/20 border border-grid-warning/30',
  low: 'text-grid-success bg-grid-success/20 border border-grid-success/30',
};

const riskColors = {
  critical: 'text-grid-danger bg-grid-danger/20 border border-grid-danger/30',
  high: 'text-orange-400 bg-orange-500/20 border border-orange-500/30',
  medium: 'text-grid-warning bg-grid-warning/20 border border-grid-warning/30',
  low: 'text-grid-success bg-grid-success/20 border border-grid-success/30',
  unknown: 'text-grid-muted bg-grid-surface border border-grid-border/30',
};

export const TaskCard: React.FC<TaskCardProps> = ({ data, onAction }) => {
  const content = data.content as {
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
    priority?: keyof typeof priorityColors;
    risk_level?: keyof typeof riskColors;
    focus_areas?: string[];
    expected_outputs?: string[];
  };

  return (
    <CardBase
      cardId={data.card_id}
      title={data.title}
      expandable={data.expandable}
      defaultExpanded={data.expanded}
      actions={data.actions}
      onAction={onAction}
      variant="info"
    >
      <div className="space-y-4">
        {/* Task Type and ID */}
        <div className="flex items-center gap-2 text-sm">
          <Target className="w-4 h-4 text-grid-accent" />
          <span className="font-medium text-grid-text font-mono uppercase tracking-wide">
            {content.task_type?.replace(/_/g, ' ')}
          </span>
          {content.task_id && (
            <span className="text-grid-muted font-mono text-xs">
              ({content.task_id})
            </span>
          )}
        </div>

        {/* Description */}
        {content.description && (
          <p className="text-sm text-grid-muted">
            {content.description}
          </p>
        )}

        {/* Priority and Risk */}
        <div className="flex gap-3 flex-wrap">
          {content.priority && (
            <span className={`px-2 py-1 rounded text-xs font-mono ${priorityColors[content.priority] || priorityColors.medium}`}>
              Priority: {content.priority.toUpperCase()}
            </span>
          )}
          {content.risk_level && (
            <span className={`px-2 py-1 rounded text-xs font-mono ${riskColors[content.risk_level] || riskColors.unknown}`}>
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
                    <span className="text-grid-dim text-xs font-mono">Regions:</span>
                    <p className="text-grid-text text-sm">
                      {content.scope.regions.join(', ')}
                    </p>
                  </div>
                </div>
              )}
              {content.scope.device_types && content.scope.device_types.length > 0 && (
                <div className="flex items-start gap-2 p-2 rounded bg-grid-surface/30 border border-grid-border/20">
                  <Settings className="w-4 h-4 text-grid-accent mt-0.5" />
                  <div>
                    <span className="text-grid-dim text-xs font-mono">Devices:</span>
                    <p className="text-grid-text text-sm">
                      {content.scope.device_types.join(', ')}
                    </p>
                  </div>
                </div>
              )}
              {content.scope.time_range && (
                <div className="flex items-start gap-2 p-2 rounded bg-grid-surface/30 border border-grid-border/20">
                  <Clock className="w-4 h-4 text-grid-accent mt-0.5" />
                  <div>
                    <span className="text-grid-dim text-xs font-mono">Time Range:</span>
                    <p className="text-grid-text text-sm font-mono">
                      {content.scope.time_range.start} - {content.scope.time_range.end}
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
                  className="px-2 py-1 bg-grid-accent/20 text-grid-accent border border-grid-accent/30 rounded text-xs font-mono"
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
                  className="flex items-center gap-1 px-2 py-1 bg-grid-surface border border-grid-border/30 text-grid-text rounded text-xs"
                >
                  <FileOutput className="w-3 h-3 text-grid-muted" />
                  {output.replace(/_/g, ' ')}
                </span>
              ))}
            </div>
          </div>
        )}
      </div>
    </CardBase>
  );
};
