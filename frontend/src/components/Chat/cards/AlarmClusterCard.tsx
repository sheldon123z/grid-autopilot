/**
 * AlarmClusterCard Component
 *
 * Displays clustered alarms grouped by severity or region
 * with actions to expand details, mark false positives, etc.
 *
 * Design System: Electric Control Room v3.0
 */

import React from 'react';
import {
  AlertTriangle,
  AlertCircle,
  Info,
  Bell,
  MapPin,
  Clock,
  EyeOff,
  Plus,
} from 'lucide-react';
import { CardBase } from './CardBase';
import type { CardData } from './index';

export interface AlarmClusterCardProps {
  data: CardData;
  onAction?: (actionId: string, payload?: Record<string, unknown>) => void;
}

const severityConfig = {
  critical: {
    icon: AlertTriangle,
    color: 'text-grid-danger',
    bgColor: 'bg-grid-danger/20',
    borderColor: 'border-grid-danger/40',
    glow: 'shadow-[0_0_15px_rgba(255,55,90,0.2)]',
  },
  high: {
    icon: AlertTriangle,
    color: 'text-orange-400',
    bgColor: 'bg-orange-500/20',
    borderColor: 'border-orange-500/40',
    glow: 'shadow-[0_0_15px_rgba(249,115,22,0.2)]',
  },
  warning: {
    icon: AlertCircle,
    color: 'text-grid-warning',
    bgColor: 'bg-grid-warning/20',
    borderColor: 'border-grid-warning/40',
    glow: 'shadow-[0_0_15px_rgba(255,200,0,0.15)]',
  },
  info: {
    icon: Info,
    color: 'text-grid-info',
    bgColor: 'bg-grid-info/20',
    borderColor: 'border-grid-info/40',
    glow: '',
  },
};

export const AlarmClusterCard: React.FC<AlarmClusterCardProps> = ({ data, onAction }) => {
  const content = data.content as {
    clusters?: Array<{
      cluster_id: string;
      root_cause?: string;
      severity: keyof typeof severityConfig;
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
  };

  const clusters = content.clusters || [];

  const handleClusterAction = (clusterId: string, action: string) => {
    if (onAction) {
      onAction(`cluster_${action}`, { cluster_id: clusterId });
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
      variant={clusters.some(c => c.severity === 'critical') ? 'error' : 'warning'}
    >
      <div className="space-y-4">
        {/* Summary */}
        <div className="flex items-center justify-between text-sm">
          <div className="flex items-center gap-2">
            <Bell className="w-4 h-4 text-grid-muted" />
            <span className="text-grid-muted font-mono">
              {content.total_alarms || 0} total alarms in {clusters.length} clusters
            </span>
          </div>
          {content.noise_rate !== undefined && (
            <span className="text-grid-dim font-mono text-xs">
              Noise rate: {(content.noise_rate * 100).toFixed(1)}%
            </span>
          )}
        </div>

        {/* Analysis Summary */}
        {content.analysis_summary && (
          <div className="p-3 bg-grid-surface/50 rounded-lg border border-grid-border/30">
            <p className="text-sm text-grid-muted">
              {content.analysis_summary}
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
                className={`
                  p-3 rounded-lg border transition-all duration-200
                  ${config.bgColor} ${config.borderColor} ${config.glow}
                  hover:bg-opacity-30
                `}
              >
                <div className="flex items-start justify-between">
                  <div className="flex items-start gap-3">
                    <SeverityIcon className={`w-5 h-5 mt-0.5 ${config.color}`} />
                    <div>
                      <div className="font-medium text-grid-text">
                        {cluster.root_cause || `Cluster ${cluster.cluster_id}`}
                      </div>
                      <div className="flex items-center gap-3 mt-1 text-xs text-grid-muted">
                        <span className="flex items-center gap-1 font-mono">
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
                          <span className="flex items-center gap-1 font-mono">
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
                      className="p-1.5 rounded hover:bg-grid-surface/80 transition-colors cursor-pointer group"
                      title="Mark as false positive"
                    >
                      <EyeOff className="w-4 h-4 text-grid-muted group-hover:text-grid-text" />
                    </button>
                    <button
                      onClick={() => handleClusterAction(cluster.cluster_id, 'add_to_whitelist')}
                      className="p-1.5 rounded hover:bg-grid-surface/80 transition-colors cursor-pointer group"
                      title="Add to whitelist"
                    >
                      <Plus className="w-4 h-4 text-grid-muted group-hover:text-grid-text" />
                    </button>
                  </div>
                </div>

                {/* Individual Alarms (collapsed by default) */}
                {cluster.alarms && cluster.alarms.length > 0 && (
                  <details className="mt-2 group">
                    <summary className="text-xs text-grid-muted cursor-pointer hover:text-grid-text transition-colors font-mono">
                      Show {cluster.alarms.length} alarms
                    </summary>
                    <div className="mt-2 space-y-1 pl-4 border-l-2 border-grid-border/40">
                      {cluster.alarms.slice(0, 5).map((alarm, i) => (
                        <div key={alarm.alarm_id || i} className="text-xs text-grid-muted">
                          <span className="font-mono text-grid-accent">{alarm.alarm_id}</span>: {alarm.message}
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
    </CardBase>
  );
};
