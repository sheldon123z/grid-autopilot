/**
 * RiskAssessmentCardPlugin
 *
 * Displays risk assessment results with risk level,
 * impact scope, and recommended measures.
 *
 * Design System: Electric Control Room v3.0
 */

import { ComponentType } from 'react';
import {
  Shield,
  AlertTriangle,
  CheckCircle,
  XCircle,
  Info,
} from 'lucide-react';
import { CardPluginProps, ReactCardPlugin, CardCategory } from '../types';

/**
 * Risk assessment card data interface
 */
export interface RiskAssessmentData {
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

/**
 * RiskAssessmentCard Component
 */
export function RiskAssessmentCardComponent({
  data,
}: CardPluginProps<RiskAssessmentData>) {
  const riskLevel = data.risk_level || 'medium';
  const config = riskLevelConfig[riskLevel] || riskLevelConfig.medium;
  const RiskIcon = config.icon;
  const riskScore = data.risk_score || 0;

  return (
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
      {data.requires_approval && (
        <div className="flex items-center gap-2 p-3 bg-grid-warning/10 rounded-lg border border-grid-warning/40">
          <AlertTriangle className="w-5 h-5 text-grid-warning" />
          <span className="text-sm font-medium text-grid-warning">
            This operation requires approval due to high risk level
          </span>
        </div>
      )}

      {/* Risk Factors */}
      {data.risk_factors && data.risk_factors.length > 0 && (
        <div>
          <h4 className="text-xs font-mono text-grid-muted uppercase tracking-wider mb-2">
            Risk Factors
          </h4>
          <ul className="space-y-1">
            {data.risk_factors.map((factor, i) => (
              <li key={i} className="flex items-start gap-2 text-sm text-grid-muted">
                <AlertTriangle className="w-4 h-4 text-orange-400 mt-0.5 flex-shrink-0" />
                {factor}
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Impact Scope */}
      {data.impact_scope && (
        <div>
          <h4 className="text-xs font-mono text-grid-muted uppercase tracking-wider mb-2">
            Impact Scope
          </h4>
          <div className="space-y-2 text-sm">
            {data.impact_scope.affected_equipment && data.impact_scope.affected_equipment.length > 0 && (
              <div className="flex items-start gap-2 p-2 rounded bg-grid-surface/30 border border-grid-border/20">
                <span className="text-grid-dim min-w-[100px] font-mono text-xs">Equipment:</span>
                <span className="text-grid-text font-mono">
                  {data.impact_scope.affected_equipment.join(', ')}
                </span>
              </div>
            )}
            {data.impact_scope.affected_areas && data.impact_scope.affected_areas.length > 0 && (
              <div className="flex items-start gap-2 p-2 rounded bg-grid-surface/30 border border-grid-border/20">
                <span className="text-grid-dim min-w-[100px] font-mono text-xs">Areas:</span>
                <span className="text-grid-text font-mono">
                  {data.impact_scope.affected_areas.join(', ')}
                </span>
              </div>
            )}
            {data.impact_scope.customer_impact && (
              <div className="flex items-start gap-2 p-2 rounded bg-grid-surface/30 border border-grid-border/20">
                <span className="text-grid-dim min-w-[100px] font-mono text-xs">Customers:</span>
                <span className="text-grid-text font-mono">
                  {data.impact_scope.customer_impact}
                </span>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Mitigations */}
      {data.mitigations && data.mitigations.length > 0 && (
        <div>
          <h4 className="text-xs font-mono text-grid-muted uppercase tracking-wider mb-2">
            Recommended Mitigations
          </h4>
          <ul className="space-y-1">
            {data.mitigations.map((mitigation, i) => (
              <li key={i} className="flex items-start gap-2 text-sm text-grid-muted">
                <Shield className="w-4 h-4 text-grid-accent mt-0.5 flex-shrink-0" />
                {mitigation}
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Timestamp */}
      {data.assessed_at && (
        <div className="text-xs text-grid-dim font-mono">
          Assessed: {new Date(data.assessed_at).toLocaleString()}
        </div>
      )}
    </div>
  );
}

/**
 * Risk Assessment Card Plugin Definition
 */
export const riskAssessmentCardPlugin: ReactCardPlugin = {
  id: 'risk_assessment',
  version: '1.0.0',
  name: 'Risk Assessment Card',
  description: 'Displays risk assessment results with risk level, impact scope, and recommended measures',
  category: CardCategory.BUSINESS,
  mode: 'react',
  component: RiskAssessmentCardComponent as ComponentType<CardPluginProps<unknown>>,
};

export default riskAssessmentCardPlugin;
