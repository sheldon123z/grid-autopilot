/**
 * RiskAssessmentCard Component
 *
 * Displays risk assessment results with risk level,
 * impact scope, and recommended measures.
 *
 * Design System: Electric Control Room v3.0
 */

import React from 'react';
import {
  Shield,
  AlertTriangle,
  CheckCircle,
  XCircle,
  Info,
} from 'lucide-react';
import { CardBase } from './CardBase';
import type { CardData } from './index';

export interface RiskAssessmentCardProps {
  data: CardData;
  onAction?: (actionId: string, payload?: Record<string, unknown>) => void;
}

const riskLevelConfig = {
  critical: {
    color: 'text-grid-danger',
    bgColor: 'bg-grid-danger/20',
    borderColor: 'border-grid-danger/40',
    icon: XCircle,
    glow: 'shadow-[0_0_20px_rgba(255,55,90,0.2)]',
  },
  high: {
    color: 'text-orange-400',
    bgColor: 'bg-orange-500/20',
    borderColor: 'border-orange-500/40',
    icon: AlertTriangle,
    glow: 'shadow-[0_0_20px_rgba(249,115,22,0.2)]',
  },
  medium: {
    color: 'text-grid-warning',
    bgColor: 'bg-grid-warning/20',
    borderColor: 'border-grid-warning/40',
    icon: Info,
    glow: 'shadow-[0_0_15px_rgba(255,200,0,0.15)]',
  },
  low: {
    color: 'text-grid-success',
    bgColor: 'bg-grid-success/20',
    borderColor: 'border-grid-success/40',
    icon: CheckCircle,
    glow: 'shadow-[0_0_15px_rgba(0,255,145,0.15)]',
  },
};

export const RiskAssessmentCard: React.FC<RiskAssessmentCardProps> = ({ data, onAction }) => {
  const content = data.content as {
    risk_level?: 'critical' | 'high' | 'medium' | 'low';
    risk_score?: number;
    risk_factors?: string[];
    mitigations?: string[];
    requires_approval?: boolean;
    impact_scope?: {
      affected_equipment?: string[];
      affected_areas?: string[];
      customer_impact?: string;
    };
    assessed_at?: string;
  };

  const riskLevel = content.risk_level || 'medium';
  const config = riskLevelConfig[riskLevel] || riskLevelConfig.medium;
  const RiskIcon = config.icon;
  const riskScore = content.risk_score || 0;

  return (
    <CardBase
      cardId={data.card_id}
      title={data.title}
      expandable={data.expandable}
      defaultExpanded={data.expanded}
      actions={data.actions}
      onAction={onAction}
      variant={riskLevel === 'critical' || riskLevel === 'high' ? 'error' : riskLevel === 'medium' ? 'warning' : 'success'}
    >
      <div className="space-y-4">
        {/* Risk Level Header */}
        <div className={`flex items-center gap-4 p-4 rounded-lg ${config.bgColor} border ${config.borderColor} ${config.glow}`}>
          <RiskIcon className={`w-8 h-8 ${config.color}`} />
          <div className="flex-1">
            <div className={`text-lg font-bold font-display ${config.color}`}>
              {riskLevel.toUpperCase()} RISK
            </div>
            <div className="text-sm text-grid-muted font-mono">
              Risk Score: {(riskScore * 100).toFixed(0)}%
            </div>
          </div>

          {/* Risk Gauge */}
          <div className="w-24">
            <div className="h-2 bg-grid-surface rounded-full overflow-hidden">
              <div
                className={`h-full transition-all duration-500 ${
                  riskScore > 0.7 ? 'bg-grid-danger shadow-[0_0_10px_rgba(255,55,90,0.5)]' :
                  riskScore > 0.4 ? 'bg-grid-warning shadow-[0_0_10px_rgba(255,200,0,0.5)]' :
                  'bg-grid-success shadow-[0_0_10px_rgba(0,255,145,0.5)]'
                }`}
                style={{ width: `${riskScore * 100}%` }}
              />
            </div>
          </div>
        </div>

        {/* Approval Required Warning */}
        {content.requires_approval && (
          <div className="flex items-center gap-2 p-3 bg-grid-warning/10 rounded-lg border border-grid-warning/40">
            <AlertTriangle className="w-5 h-5 text-grid-warning" />
            <span className="text-sm font-medium text-grid-warning">
              This operation requires approval due to high risk level
            </span>
          </div>
        )}

        {/* Risk Factors */}
        {content.risk_factors && content.risk_factors.length > 0 && (
          <div>
            <h4 className="text-xs font-mono text-grid-muted uppercase tracking-wider mb-2">
              Risk Factors
            </h4>
            <ul className="space-y-1">
              {content.risk_factors.map((factor, i) => (
                <li key={i} className="flex items-start gap-2 text-sm text-grid-muted">
                  <AlertTriangle className="w-4 h-4 text-orange-400 mt-0.5 flex-shrink-0" />
                  {factor}
                </li>
              ))}
            </ul>
          </div>
        )}

        {/* Impact Scope */}
        {content.impact_scope && (
          <div>
            <h4 className="text-xs font-mono text-grid-muted uppercase tracking-wider mb-2">
              Impact Scope
            </h4>
            <div className="space-y-2 text-sm">
              {content.impact_scope.affected_equipment && content.impact_scope.affected_equipment.length > 0 && (
                <div className="flex items-start gap-2 p-2 rounded bg-grid-surface/30 border border-grid-border/20">
                  <span className="text-grid-dim min-w-[100px] font-mono text-xs">Equipment:</span>
                  <span className="text-grid-text">
                    {content.impact_scope.affected_equipment.join(', ')}
                  </span>
                </div>
              )}
              {content.impact_scope.affected_areas && content.impact_scope.affected_areas.length > 0 && (
                <div className="flex items-start gap-2 p-2 rounded bg-grid-surface/30 border border-grid-border/20">
                  <span className="text-grid-dim min-w-[100px] font-mono text-xs">Areas:</span>
                  <span className="text-grid-text">
                    {content.impact_scope.affected_areas.join(', ')}
                  </span>
                </div>
              )}
              {content.impact_scope.customer_impact && (
                <div className="flex items-start gap-2 p-2 rounded bg-grid-surface/30 border border-grid-border/20">
                  <span className="text-grid-dim min-w-[100px] font-mono text-xs">Customers:</span>
                  <span className="text-grid-text">
                    {content.impact_scope.customer_impact}
                  </span>
                </div>
              )}
            </div>
          </div>
        )}

        {/* Mitigations */}
        {content.mitigations && content.mitigations.length > 0 && (
          <div>
            <h4 className="text-xs font-mono text-grid-muted uppercase tracking-wider mb-2">
              Recommended Mitigations
            </h4>
            <ul className="space-y-1">
              {content.mitigations.map((mitigation, i) => (
                <li key={i} className="flex items-start gap-2 text-sm text-grid-muted">
                  <Shield className="w-4 h-4 text-grid-accent mt-0.5 flex-shrink-0" />
                  {mitigation}
                </li>
              ))}
            </ul>
          </div>
        )}

        {/* Timestamp */}
        {content.assessed_at && (
          <div className="text-xs text-grid-dim font-mono">
            Assessed: {new Date(content.assessed_at).toLocaleString()}
          </div>
        )}
      </div>
    </CardBase>
  );
};
