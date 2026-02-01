/**
 * TopologyLocateCard Component
 *
 * Displays topology localization with fault node highlighting.
 * Shows simplified topology view with affected nodes marked.
 *
 * Design System: Electric Control Room v3.0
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
  const confidenceColor = confidence > 0.7 ? 'text-grid-success' : confidence > 0.4 ? 'text-grid-warning' : 'text-grid-danger';
  const confidenceGlow = confidence > 0.7
    ? 'shadow-[0_0_10px_rgba(0,255,145,0.3)]'
    : confidence > 0.4
      ? 'shadow-[0_0_10px_rgba(255,200,0,0.3)]'
      : 'shadow-[0_0_10px_rgba(255,55,90,0.3)]';

  return (
    <CardBase
      cardId={data.card_id}
      title={data.title}
      expandable={data.expandable}
      defaultExpanded={data.expanded}
      actions={data.actions}
      onAction={onAction}
      variant="fcds"
    >
      <div className="space-y-4">
        {/* Fault Location */}
        <div className={`flex items-center gap-3 p-3 bg-grid-danger/10 rounded-lg border border-grid-danger/40 ${confidenceGlow}`}>
          <AlertTriangle className="w-6 h-6 text-grid-danger animate-pulse" />
          <div>
            <div className="font-semibold text-grid-danger font-display">
              Fault Location: {content.fault_location || 'Unknown'}
            </div>
            <div className={`text-sm font-mono ${confidenceColor}`}>
              Confidence: {(confidence * 100).toFixed(0)}%
            </div>
          </div>
        </div>

        {/* Topology Summary */}
        {content.topology_summary && (
          <div className="flex gap-4 text-sm">
            <div className="flex items-center gap-2">
              <Network className="w-4 h-4 text-grid-muted" />
              <span className="text-grid-muted font-mono">
                Total nodes: {content.topology_summary.total_nodes || 0}
              </span>
            </div>
            <div className="flex items-center gap-2">
              <Zap className="w-4 h-4 text-grid-warning" />
              <span className="text-grid-warning font-mono">
                Affected: {content.topology_summary.affected_count || content.affected_nodes?.length || 0}
              </span>
            </div>
          </div>
        )}

        {/* Simplified Topology View */}
        <div className="p-4 bg-grid-surface/50 rounded-lg border border-grid-border/30">
          <div className="flex flex-col items-center space-y-4">
            {/* Visual Representation */}
            <div className="flex items-center gap-4 flex-wrap justify-center">
              {content.affected_nodes?.map((node, index) => (
                <React.Fragment key={node}>
                  {index > 0 && (
                    <Activity className="w-4 h-4 text-grid-muted animate-pulse" />
                  )}
                  <div
                    className={`
                      px-3 py-2 rounded-lg text-sm font-mono font-medium transition-all duration-300
                      ${node === content.fault_location
                        ? 'bg-grid-danger/30 text-grid-danger border-2 border-grid-danger shadow-[0_0_15px_rgba(255,55,90,0.3)] animate-pulse'
                        : 'bg-grid-warning/20 text-grid-warning border border-grid-warning/40'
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
            <h4 className="text-xs font-mono text-grid-muted uppercase tracking-wider mb-2">
              Propagation Path
            </h4>
            <div className="flex items-center gap-2 text-sm flex-wrap">
              {content.propagation_path.map((node, index) => (
                <React.Fragment key={index}>
                  {index > 0 && (
                    <span className="text-grid-accent">→</span>
                  )}
                  <span className="px-2 py-1 bg-grid-surface border border-grid-border/30 rounded font-mono text-grid-text">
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
            <h4 className="text-xs font-mono text-grid-muted uppercase tracking-wider mb-2">
              Recommended Isolation Points
            </h4>
            <div className="flex flex-wrap gap-2">
              {content.isolation_points.map((point, index) => (
                <span
                  key={index}
                  className="flex items-center gap-1 px-2 py-1 bg-grid-accent/20 text-grid-accent border border-grid-accent/30 rounded text-sm font-mono"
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
