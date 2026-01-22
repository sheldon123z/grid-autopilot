/**
 * AlarmClusterCardPlugin
 *
 * Displays clustered alarms grouped by severity or region
 * with actions to expand details, mark false positives, etc.
 */

import { useState } from 'react';
import {
  AlertTriangle,
  AlertCircle,
  Info,
  Bell,
  MapPin,
  Clock,
  EyeOff,
  Plus,
  ChevronDown,
  ChevronUp,
} from 'lucide-react';
import { CardCategory, type ReactCardPlugin, type CardPluginProps } from '../types';

/**
 * Severity types
 */
type SeverityLevel = 'critical' | 'high' | 'warning' | 'info';

/**
 * Data structure for AlarmClusterCard
 */
export interface AlarmClusterData {
  clusters?: Array<{
    cluster_id: string;
    root_cause?: string;
    severity: SeverityLevel;
    alarm_count: number;
    source?: string;
    first_alarm_time?: string;
    alarms?: Array<{
      alarm_id: string;
      message: string;
      level: string;
      timestamp: string;
    }>;
  }>;
  total_alarms?: number;
  noise_rate?: number;
  analysis_summary?: string;
  title?: string;
  expandable?: boolean;
  expanded?: boolean;
}

/**
 * Severity configuration mapping
 */
const severityConfig: Record<SeverityLevel, { icon: typeof AlertTriangle; color: string; bgColor: string }> = {
  critical: { icon: AlertTriangle, color: 'text-red-500', bgColor: 'bg-red-100 dark:bg-red-900/30' },
  high: { icon: AlertTriangle, color: 'text-orange-500', bgColor: 'bg-orange-100 dark:bg-orange-900/30' },
  warning: { icon: AlertCircle, color: 'text-yellow-500', bgColor: 'bg-yellow-100 dark:bg-yellow-900/30' },
  info: { icon: Info, color: 'text-blue-500', bgColor: 'bg-blue-100 dark:bg-blue-900/30' },
};

/**
 * Determine card variant based on severity
 */
function getCardVariant(hasCritical: boolean): string {
  if (hasCritical) {
    return 'border-red-200 dark:border-red-800 bg-red-50 dark:bg-red-900/20';
  }
  return 'border-yellow-200 dark:border-yellow-800 bg-yellow-50 dark:bg-yellow-900/20';
}

/**
 * AlarmClusterCard Component
 */
export function AlarmClusterCardComponent({
  cardId,
  data,
  actions = [],
  onAction,
}: CardPluginProps<AlarmClusterData>) {
  const clusters = data.clusters || [];
  const hasCritical = clusters.some(c => c.severity === 'critical');
  const expandable = data.expandable !== false;
  const [isExpanded, setIsExpanded] = useState(data.expanded !== false);

  const handleToggle = () => {
    if (expandable) {
      setIsExpanded(!isExpanded);
    }
  };

  const handleClusterAction = (clusterId: string, action: string) => {
    if (onAction) {
      onAction(`cluster_${action}`, cardId, { cluster_id: clusterId });
    }
  };

  const handleAction = (actionId: string) => {
    if (onAction) {
      onAction(actionId, cardId);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (expandable && (e.key === 'Enter' || e.key === ' ')) {
      e.preventDefault();
      handleToggle();
    }
  };

  const titleId = `${cardId}-title`;
  const contentId = `${cardId}-content`;
  const variant = getCardVariant(hasCritical);

  return (
    <article
      id={cardId}
      className={`
        rounded-lg border shadow-sm overflow-hidden
        ${variant}
      `}
      aria-labelledby={titleId}
    >
      {/* Header */}
      <header
        className={`
          flex items-center justify-between px-4 py-3
          ${expandable ? 'cursor-pointer hover:bg-gray-50 dark:hover:bg-gray-800' : ''}
          bg-white dark:bg-gray-900
        `}
        onClick={handleToggle}
        onKeyDown={handleKeyDown}
        role={expandable ? 'button' : undefined}
        tabIndex={expandable ? 0 : undefined}
        aria-expanded={expandable ? isExpanded : undefined}
        aria-controls={expandable ? contentId : undefined}
      >
        <h3 id={titleId} className="font-medium text-gray-900 dark:text-gray-100">
          {data.title || 'Alarm Clusters'}
        </h3>
        {expandable && (
          <button
            className="p-1 rounded hover:bg-gray-100 dark:hover:bg-gray-700 focus:outline-none focus:ring-2 focus:ring-blue-500/50"
            aria-label={isExpanded ? 'Collapse card' : 'Expand card'}
            onClick={(e) => {
              e.stopPropagation();
              handleToggle();
            }}
            tabIndex={-1}
            type="button"
          >
            {isExpanded ? (
              <ChevronUp className="w-4 h-4 text-gray-500" aria-hidden="true" />
            ) : (
              <ChevronDown className="w-4 h-4 text-gray-500" aria-hidden="true" />
            )}
          </button>
        )}
      </header>

      {/* Content */}
      {(!expandable || isExpanded) && (
        <div
          id={contentId}
          className="px-4 py-3 border-t border-gray-100 dark:border-gray-800"
          role="region"
          aria-labelledby={titleId}
        >
          <div className="space-y-4">
            {/* Summary */}
            <div className="flex items-center justify-between text-sm">
              <div className="flex items-center gap-2">
                <Bell className="w-4 h-4 text-gray-400" />
                <span className="text-gray-600 dark:text-gray-400">
                  {data.total_alarms || 0} total alarms in {clusters.length} clusters
                </span>
              </div>
              {data.noise_rate !== undefined && (
                <span className="text-gray-500 dark:text-gray-400">
                  Noise rate: {(data.noise_rate * 100).toFixed(1)}%
                </span>
              )}
            </div>

            {/* Analysis Summary */}
            {data.analysis_summary && (
              <div className="p-3 bg-gray-50 dark:bg-gray-800 rounded-lg">
                <p className="text-sm text-gray-600 dark:text-gray-400">
                  {data.analysis_summary}
                </p>
              </div>
            )}

            {/* Clusters */}
            <div className="space-y-3">
              {clusters.map((cluster) => {
                const config = severityConfig[cluster.severity] || severityConfig.info;
                const SeverityIcon = config.icon;

                return (
                  <div
                    key={cluster.cluster_id}
                    className={`p-3 rounded-lg border ${config.bgColor} border-${cluster.severity === 'critical' ? 'red' : cluster.severity === 'high' ? 'orange' : 'gray'}-200 dark:border-gray-700`}
                  >
                    <div className="flex items-start justify-between">
                      <div className="flex items-start gap-3">
                        <SeverityIcon className={`w-5 h-5 mt-0.5 ${config.color}`} />
                        <div>
                          <div className="font-medium text-gray-900 dark:text-gray-100">
                            {cluster.root_cause || `Cluster ${cluster.cluster_id}`}
                          </div>
                          <div className="flex items-center gap-3 mt-1 text-xs text-gray-500 dark:text-gray-400">
                            <span className="flex items-center gap-1">
                              <Bell className="w-3 h-3" />
                              {cluster.alarm_count} alarms
                            </span>
                            {cluster.source && (
                              <span className="flex items-center gap-1">
                                <MapPin className="w-3 h-3" />
                                {cluster.source}
                              </span>
                            )}
                            {cluster.first_alarm_time && (
                              <span className="flex items-center gap-1">
                                <Clock className="w-3 h-3" />
                                {new Date(cluster.first_alarm_time).toLocaleTimeString()}
                              </span>
                            )}
                          </div>
                        </div>
                      </div>

                      {/* Cluster Actions */}
                      <div className="flex gap-1">
                        <button
                          onClick={() => handleClusterAction(cluster.cluster_id, 'mark_false_positive')}
                          className="p-1 rounded hover:bg-gray-200 dark:hover:bg-gray-600"
                          title="Mark as false positive"
                        >
                          <EyeOff className="w-4 h-4 text-gray-400" />
                        </button>
                        <button
                          onClick={() => handleClusterAction(cluster.cluster_id, 'add_to_whitelist')}
                          className="p-1 rounded hover:bg-gray-200 dark:hover:bg-gray-600"
                          title="Add to whitelist"
                        >
                          <Plus className="w-4 h-4 text-gray-400" />
                        </button>
                      </div>
                    </div>

                    {/* Individual Alarms (collapsed by default) */}
                    {cluster.alarms && cluster.alarms.length > 0 && (
                      <details className="mt-2">
                        <summary className="text-xs text-gray-500 dark:text-gray-400 cursor-pointer hover:text-gray-700 dark:hover:text-gray-300">
                          Show {cluster.alarms.length} alarms
                        </summary>
                        <div className="mt-2 space-y-1 pl-4 border-l-2 border-gray-200 dark:border-gray-600">
                          {cluster.alarms.slice(0, 5).map((alarm, i) => (
                            <div key={alarm.alarm_id || i} className="text-xs text-gray-600 dark:text-gray-400">
                              <span className="font-mono">{alarm.alarm_id}</span>: {alarm.message}
                            </div>
                          ))}
                          {cluster.alarms.length > 5 && (
                            <div className="text-xs text-gray-400">
                              ... and {cluster.alarms.length - 5} more
                            </div>
                          )}
                        </div>
                      </details>
                    )}
                  </div>
                );
              })}
            </div>
          </div>
        </div>
      )}

      {/* Action Bar */}
      {actions.length > 0 && (!expandable || isExpanded) && (
        <footer
          className="px-4 py-3 border-t border-gray-100 dark:border-gray-800 bg-gray-50 dark:bg-gray-800/50 flex gap-2 flex-wrap"
          role="toolbar"
          aria-label="Card actions"
        >
          {actions.map((action) => (
            <button
              key={action.id}
              onClick={(e) => {
                e.stopPropagation();
                handleAction(action.id);
              }}
              className={`
                px-3 py-1.5 rounded-md text-sm font-medium transition-colors
                focus:outline-none focus:ring-2 focus:ring-offset-1
                ${action.style === 'primary'
                  ? 'bg-blue-600 text-white hover:bg-blue-700 focus:ring-blue-500'
                  : action.style === 'danger'
                  ? 'bg-red-600 text-white hover:bg-red-700 focus:ring-red-500'
                  : 'bg-white dark:bg-gray-700 text-gray-700 dark:text-gray-200 border border-gray-300 dark:border-gray-600 hover:bg-gray-50 dark:hover:bg-gray-600 focus:ring-gray-400'
                }
              `}
              aria-label={action.label}
              type="button"
            >
              {action.label}
            </button>
          ))}
        </footer>
      )}
    </article>
  );
}

/**
 * Plugin definition
 */
export const alarmClusterCardPlugin: ReactCardPlugin = {
  id: 'alarm_cluster',
  version: '1.0.0',
  name: 'Alarm Cluster Card',
  description: 'Displays clustered alarms grouped by severity or region with actions to expand details and manage alarms',
  category: CardCategory.SYSTEM,
  mode: 'react',
  component: AlarmClusterCardComponent as React.ComponentType<CardPluginProps>,
};

export default alarmClusterCardPlugin;
