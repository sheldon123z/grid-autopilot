/**
 * AlarmClusterCardPlugin
 *
 * Displays clustered alarms grouped by severity or region
 * with actions to expand details, mark false positives, etc.
 *
 * Design System: Electric Control Room v3.0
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
const severityConfig: Record<SeverityLevel, {
  icon: typeof AlertTriangle;
  color: string;
  bgColor: string;
  borderColor: string;
  glow: string;
}> = {
  critical: {
    icon: AlertTriangle,
    color: 'text-grid-danger',
    bgColor: 'bg-grid-danger/10',
    borderColor: 'border-grid-danger/40',
    glow: 'shadow-[0_0_15px_rgba(255,55,90,0.2)]',
  },
  high: {
    icon: AlertTriangle,
    color: 'text-orange-400',
    bgColor: 'bg-orange-500/10',
    borderColor: 'border-orange-500/40',
    glow: 'shadow-[0_0_10px_rgba(249,115,22,0.15)]',
  },
  warning: {
    icon: AlertCircle,
    color: 'text-grid-warning',
    bgColor: 'bg-grid-warning/10',
    borderColor: 'border-grid-warning/40',
    glow: '',
  },
  info: {
    icon: Info,
    color: 'text-grid-accent',
    bgColor: 'bg-grid-accent/10',
    borderColor: 'border-grid-accent/40',
    glow: '',
  },
};

/**
 * Determine card variant based on severity
 */
function getCardVariant(hasCritical: boolean): string {
  if (hasCritical) {
    return 'border-grid-danger/40 bg-grid-danger/5 shadow-[0_0_20px_rgba(255,55,90,0.1)]';
  }
  return 'border-grid-warning/40 bg-grid-warning/5';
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
        rounded-lg border shadow-lg overflow-hidden
        bg-grid-panel/80 backdrop-blur-sm
        ${variant}
      `}
      aria-labelledby={titleId}
    >
      {/* Header */}
      <header
        className={`
          flex items-center justify-between px-4 py-3
          ${expandable ? 'cursor-pointer hover:bg-grid-surface/30' : ''}
          bg-grid-panel/60 border-b border-grid-border/20
        `}
        onClick={handleToggle}
        onKeyDown={handleKeyDown}
        role={expandable ? 'button' : undefined}
        tabIndex={expandable ? 0 : undefined}
        aria-expanded={expandable ? isExpanded : undefined}
        aria-controls={expandable ? contentId : undefined}
      >
        <h3 id={titleId} className="font-medium text-grid-text font-display">
          {data.title || 'Alarm Clusters'}
        </h3>
        {expandable && (
          <button
            className="p-1 rounded hover:bg-grid-surface/50 focus:outline-none focus:ring-2 focus:ring-grid-accent/50"
            aria-label={isExpanded ? 'Collapse card' : 'Expand card'}
            onClick={(e) => {
              e.stopPropagation();
              handleToggle();
            }}
            tabIndex={-1}
            type="button"
          >
            {isExpanded ? (
              <ChevronUp className="w-4 h-4 text-grid-muted" aria-hidden="true" />
            ) : (
              <ChevronDown className="w-4 h-4 text-grid-muted" aria-hidden="true" />
            )}
          </button>
        )}
      </header>

      {/* Content */}
      {(!expandable || isExpanded) && (
        <div
          id={contentId}
          className="px-4 py-3"
          role="region"
          aria-labelledby={titleId}
        >
          <div className="space-y-4">
            {/* Summary */}
            <div className="flex items-center justify-between text-sm">
              <div className="flex items-center gap-2">
                <Bell className="w-4 h-4 text-grid-muted" />
                <span className="text-grid-muted font-mono">
                  {data.total_alarms || 0} total alarms in {clusters.length} clusters
                </span>
              </div>
              {data.noise_rate !== undefined && (
                <span className="text-grid-dim font-mono">
                  Noise rate: {(data.noise_rate * 100).toFixed(1)}%
                </span>
              )}
            </div>

            {/* Analysis Summary */}
            {data.analysis_summary && (
              <div className="p-3 bg-grid-surface/50 rounded-lg border border-grid-border/30">
                <p className="text-sm text-grid-muted font-body">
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
                    className={`p-3 rounded-lg border ${config.bgColor} ${config.borderColor} ${config.glow}`}
                  >
                    <div className="flex items-start justify-between">
                      <div className="flex items-start gap-3">
                        <SeverityIcon className={`w-5 h-5 mt-0.5 ${config.color}`} />
                        <div>
                          <div className="font-medium text-grid-text font-display">
                            {cluster.root_cause || `Cluster ${cluster.cluster_id}`}
                          </div>
                          <div className="flex items-center gap-3 mt-1 text-xs text-grid-muted font-mono">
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
                          className="p-1 rounded hover:bg-grid-surface/50 transition-colors cursor-pointer"
                          title="Mark as false positive"
                        >
                          <EyeOff className="w-4 h-4 text-grid-muted hover:text-grid-text" />
                        </button>
                        <button
                          onClick={() => handleClusterAction(cluster.cluster_id, 'add_to_whitelist')}
                          className="p-1 rounded hover:bg-grid-surface/50 transition-colors cursor-pointer"
                          title="Add to whitelist"
                        >
                          <Plus className="w-4 h-4 text-grid-muted hover:text-grid-text" />
                        </button>
                      </div>
                    </div>

                    {/* Individual Alarms (collapsed by default) */}
                    {cluster.alarms && cluster.alarms.length > 0 && (
                      <details className="mt-2">
                        <summary className="text-xs text-grid-muted cursor-pointer hover:text-grid-text font-mono">
                          Show {cluster.alarms.length} alarms
                        </summary>
                        <div className="mt-2 space-y-1 pl-4 border-l-2 border-grid-border/30">
                          {cluster.alarms.slice(0, 5).map((alarm, i) => (
                            <div key={alarm.alarm_id || i} className="text-xs text-grid-muted font-mono">
                              <span className="text-grid-accent">{alarm.alarm_id}</span>: {alarm.message}
                            </div>
                          ))}
                          {cluster.alarms.length > 5 && (
                            <div className="text-xs text-grid-dim font-mono">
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
          className="px-4 py-3 border-t border-grid-border/20 bg-grid-surface/30 flex gap-2 flex-wrap"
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
                px-3 py-1.5 rounded-md text-sm font-medium transition-colors cursor-pointer
                focus:outline-none focus:ring-2 focus:ring-offset-1 focus:ring-offset-grid-bg
                ${action.style === 'primary'
                  ? 'bg-grid-accent text-grid-bg hover:bg-grid-accent-bright focus:ring-grid-accent shadow-[0_0_10px_rgba(0,240,255,0.3)]'
                  : action.style === 'danger'
                  ? 'bg-grid-danger text-white hover:bg-grid-danger/80 focus:ring-grid-danger shadow-[0_0_10px_rgba(255,55,90,0.3)]'
                  : 'bg-grid-surface text-grid-text border border-grid-border/30 hover:bg-grid-elevated focus:ring-grid-accent'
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
