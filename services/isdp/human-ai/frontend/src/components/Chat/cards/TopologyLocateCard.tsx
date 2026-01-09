/**
 * TopologyLocateCard Component
 *
 * Displays topology localization with fault node highlighting.
 * Shows simplified topology view with affected nodes marked.
 */

import React from 'react';
import {
  Network,
  MapPin,
  AlertTriangle,
  Zap,
  Activity,
} from 'lucide-react';
import { CardBase } from './CardBase';
import type { CardData } from './index';

export interface TopologyLocateCardProps {
  data: CardData;
  onAction?: (actionId: string, payload?: Record<string, unknown>) => void;
}

export const TopologyLocateCard: React.FC<TopologyLocateCardProps> = ({ data, onAction }) => {
  const content = data.content as {
    fault_location?: string;
    confidence?: number;
    affected_nodes?: string[];
    propagation_path?: string[];
    isolation_points?: string[];
    topology_summary?: {
      total_nodes?: number;
      affected_count?: number;
    };
  };

  const confidence = content.confidence || 0;
  const confidenceColor = confidence > 0.7 ? 'text-green-500' : confidence > 0.4 ? 'text-yellow-500' : 'text-red-500';

  return (
    <CardBase
      cardId={data.card_id}
      title={data.title}
      expandable={data.expandable}
      defaultExpanded={data.expanded}
      actions={data.actions}
      onAction={onAction}
      variant="warning"
    >
      <div className="space-y-4">
        {/* Fault Location */}
        <div className="flex items-center gap-3 p-3 bg-red-50 dark:bg-red-900/20 rounded-lg border border-red-200 dark:border-red-800">
          <AlertTriangle className="w-6 h-6 text-red-500" />
          <div>
            <div className="font-semibold text-red-700 dark:text-red-300">
              Fault Location: {content.fault_location || 'Unknown'}
            </div>
            <div className={`text-sm ${confidenceColor}`}>
              Confidence: {(confidence * 100).toFixed(0)}%
            </div>
          </div>
        </div>

        {/* Topology Summary */}
        {content.topology_summary && (
          <div className="flex gap-4 text-sm">
            <div className="flex items-center gap-2">
              <Network className="w-4 h-4 text-gray-400" />
              <span className="text-gray-600 dark:text-gray-400">
                Total nodes: {content.topology_summary.total_nodes || 0}
              </span>
            </div>
            <div className="flex items-center gap-2">
              <Zap className="w-4 h-4 text-orange-500" />
              <span className="text-orange-600 dark:text-orange-400">
                Affected: {content.topology_summary.affected_count || content.affected_nodes?.length || 0}
              </span>
            </div>
          </div>
        )}

        {/* Simplified Topology View */}
        <div className="p-4 bg-gray-50 dark:bg-gray-800 rounded-lg">
          <div className="flex flex-col items-center space-y-4">
            {/* Visual Representation */}
            <div className="flex items-center gap-4 flex-wrap justify-center">
              {content.affected_nodes?.map((node, index) => (
                <React.Fragment key={node}>
                  {index > 0 && (
                    <Activity className="w-4 h-4 text-gray-400" />
                  )}
                  <div
                    className={`
                      px-3 py-2 rounded-lg text-sm font-medium
                      ${node === content.fault_location
                        ? 'bg-red-200 dark:bg-red-800 text-red-800 dark:text-red-200 border-2 border-red-500'
                        : 'bg-yellow-100 dark:bg-yellow-900/30 text-yellow-800 dark:text-yellow-200'
                      }
                    `}
                  >
                    <div className="flex items-center gap-2">
                      {node === content.fault_location && (
                        <AlertTriangle className="w-4 h-4" />
                      )}
                      {node}
                    </div>
                  </div>
                </React.Fragment>
              ))}
            </div>
          </div>
        </div>

        {/* Propagation Path */}
        {content.propagation_path && content.propagation_path.length > 0 && (
          <div>
            <h4 className="text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase tracking-wide mb-2">
              Propagation Path
            </h4>
            <div className="flex items-center gap-2 text-sm flex-wrap">
              {content.propagation_path.map((node, index) => (
                <React.Fragment key={index}>
                  {index > 0 && (
                    <span className="text-gray-400">→</span>
                  )}
                  <span className="px-2 py-1 bg-gray-100 dark:bg-gray-700 rounded">
                    {node}
                  </span>
                </React.Fragment>
              ))}
            </div>
          </div>
        )}

        {/* Isolation Points */}
        {content.isolation_points && content.isolation_points.length > 0 && (
          <div>
            <h4 className="text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase tracking-wide mb-2">
              Recommended Isolation Points
            </h4>
            <div className="flex flex-wrap gap-2">
              {content.isolation_points.map((point, index) => (
                <span
                  key={index}
                  className="flex items-center gap-1 px-2 py-1 bg-blue-100 dark:bg-blue-900/30 text-blue-700 dark:text-blue-300 rounded text-sm"
                >
                  <MapPin className="w-3 h-3" />
                  {point}
                </span>
              ))}
            </div>
          </div>
        )}
      </div>
    </CardBase>
  );
};
