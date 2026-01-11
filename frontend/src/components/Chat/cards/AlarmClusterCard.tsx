/**
 * AlarmClusterCard Component
 *
 * Displays clustered alarms grouped by severity or region
 * with actions to expand details, mark false positives, etc.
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
  critical: { icon: AlertTriangle, color: 'text-red-500', bgColor: 'bg-red-100 dark:bg-red-900/30' },
  high: { icon: AlertTriangle, color: 'text-orange-500', bgColor: 'bg-orange-100 dark:bg-orange-900/30' },
  warning: { icon: AlertCircle, color: 'text-yellow-500', bgColor: 'bg-yellow-100 dark:bg-yellow-900/30' },
  info: { icon: Info, color: 'text-blue-500', bgColor: 'bg-blue-100 dark:bg-blue-900/30' },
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
            <Bell className="w-4 h-4 text-gray-400" />
            <span className="text-gray-600 dark:text-gray-400">
              {content.total_alarms || 0} total alarms in {clusters.length} clusters
            </span>
          </div>
          {content.noise_rate !== undefined && (
            <span className="text-gray-500 dark:text-gray-400">
              Noise rate: {(content.noise_rate * 100).toFixed(1)}%
            </span>
          )}
        </div>

        {/* Analysis Summary */}
        {content.analysis_summary && (
          <div className="p-3 bg-gray-50 dark:bg-gray-800 rounded-lg">
            <p className="text-sm text-gray-600 dark:text-gray-400">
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
    </CardBase>
  );
};
