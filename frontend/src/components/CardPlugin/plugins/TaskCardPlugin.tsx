/**
 * TaskCard Plugin
 *
 * Displays a structured task definition extracted from natural language.
 * Shows task type, scope, priority, risk level, and expected outputs.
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
  high: 'text-red-600 bg-red-100 dark:bg-red-900/30',
  medium: 'text-yellow-600 bg-yellow-100 dark:bg-yellow-900/30',
  low: 'text-green-600 bg-green-100 dark:bg-green-900/30',
};

const riskColors = {
  critical: 'text-red-600 bg-red-100 dark:bg-red-900/30',
  high: 'text-orange-600 bg-orange-100 dark:bg-orange-900/30',
  medium: 'text-yellow-600 bg-yellow-100 dark:bg-yellow-900/30',
  low: 'text-green-600 bg-green-100 dark:bg-green-900/30',
  unknown: 'text-gray-600 bg-gray-100 dark:bg-gray-700',
};

/**
 * TaskCard Component
 */
export function TaskCardComponent({ data: rawData }: CardPluginProps) {
  const content = rawData as TaskCardData;

  return (
    <div
      className="
        rounded-lg border border-blue-200 dark:border-blue-800
        bg-blue-50 dark:bg-blue-900/20 shadow-sm
        p-4
      "
    >
      <div className="space-y-4">
        {/* Task Type and ID */}
        <div className="flex items-center gap-2 text-sm">
          <Target className="w-4 h-4 text-blue-500" />
          <span className="font-medium text-gray-700 dark:text-gray-300">
            {content.task_type?.replace(/_/g, ' ').toUpperCase()}
          </span>
          {content.task_id && (
            <span className="text-gray-500 dark:text-gray-400">
              ({content.task_id})
            </span>
          )}
        </div>

        {/* Title */}
        {content.title && (
          <h3 className="font-semibold text-gray-900 dark:text-gray-100">
            {content.title}
          </h3>
        )}

        {/* Description */}
        {content.description && (
          <p className="text-sm text-gray-600 dark:text-gray-400">
            {content.description}
          </p>
        )}

        {/* Priority and Risk */}
        <div className="flex gap-3">
          {content.priority && (
            <span
              className={`px-2 py-1 rounded text-xs font-medium ${
                priorityColors[content.priority] || priorityColors.medium
              }`}
            >
              Priority: {content.priority.toUpperCase()}
            </span>
          )}
          {content.risk_level && (
            <span
              className={`px-2 py-1 rounded text-xs font-medium ${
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
            <h4 className="text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase tracking-wide">
              Scope
            </h4>
            <div className="grid grid-cols-2 gap-2 text-sm">
              {content.scope.regions && content.scope.regions.length > 0 && (
                <div className="flex items-start gap-2">
                  <MapPin className="w-4 h-4 text-gray-400 mt-0.5" />
                  <div>
                    <span className="text-gray-500 dark:text-gray-400">
                      Regions:
                    </span>
                    <p className="text-gray-700 dark:text-gray-300">
                      {content.scope.regions.join(', ')}
                    </p>
                  </div>
                </div>
              )}
              {content.scope.device_types &&
                content.scope.device_types.length > 0 && (
                  <div className="flex items-start gap-2">
                    <Settings className="w-4 h-4 text-gray-400 mt-0.5" />
                    <div>
                      <span className="text-gray-500 dark:text-gray-400">
                        Devices:
                      </span>
                      <p className="text-gray-700 dark:text-gray-300">
                        {content.scope.device_types.join(', ')}
                      </p>
                    </div>
                  </div>
                )}
              {content.scope.time_range && (
                <div className="flex items-start gap-2">
                  <Clock className="w-4 h-4 text-gray-400 mt-0.5" />
                  <div>
                    <span className="text-gray-500 dark:text-gray-400">
                      Time Range:
                    </span>
                    <p className="text-gray-700 dark:text-gray-300">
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
            <h4 className="text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase tracking-wide mb-2">
              Focus Areas
            </h4>
            <div className="flex flex-wrap gap-2">
              {content.focus_areas.map((area, i) => (
                <span
                  key={i}
                  className="px-2 py-1 bg-blue-100 dark:bg-blue-900/30 text-blue-700 dark:text-blue-300 rounded text-xs"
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
            <h4 className="text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase tracking-wide mb-2">
              Expected Outputs
            </h4>
            <div className="flex flex-wrap gap-2">
              {content.expected_outputs.map((output, i) => (
                <span
                  key={i}
                  className="flex items-center gap-1 px-2 py-1 bg-gray-100 dark:bg-gray-700 text-gray-700 dark:text-gray-300 rounded text-xs"
                >
                  <FileOutput className="w-3 h-3" />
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
