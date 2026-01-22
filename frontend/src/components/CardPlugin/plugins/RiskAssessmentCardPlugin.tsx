/**
 * RiskAssessmentCardPlugin
 *
 * Displays risk assessment results with risk level,
 * impact scope, and recommended measures.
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
    color: 'text-red-600 dark:text-red-400',
    bgColor: 'bg-red-100 dark:bg-red-900/30',
    borderColor: 'border-red-300 dark:border-red-700',
    icon: XCircle,
  },
  high: {
    color: 'text-orange-600 dark:text-orange-400',
    bgColor: 'bg-orange-100 dark:bg-orange-900/30',
    borderColor: 'border-orange-300 dark:border-orange-700',
    icon: AlertTriangle,
  },
  medium: {
    color: 'text-yellow-600 dark:text-yellow-400',
    bgColor: 'bg-yellow-100 dark:bg-yellow-900/30',
    borderColor: 'border-yellow-300 dark:border-yellow-700',
    icon: Info,
  },
  low: {
    color: 'text-green-600 dark:text-green-400',
    bgColor: 'bg-green-100 dark:bg-green-900/30',
    borderColor: 'border-green-300 dark:border-green-700',
    icon: CheckCircle,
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
      <div className={`flex items-center gap-4 p-4 rounded-lg ${config.bgColor} border ${config.borderColor}`}>
        <RiskIcon className={`w-8 h-8 ${config.color}`} />
        <div className="flex-1">
          <div className={`text-lg font-bold ${config.color}`}>
            {riskLevel.toUpperCase()} RISK
          </div>
          <div className="text-sm text-gray-600 dark:text-gray-400">
            Risk Score: {(riskScore * 100).toFixed(0)}%
          </div>
        </div>

        {/* Risk Gauge */}
        <div className="w-24">
          <div className="h-2 bg-gray-200 dark:bg-gray-700 rounded-full overflow-hidden">
            <div
              className={`h-full ${
                riskScore > 0.7 ? 'bg-red-500' :
                riskScore > 0.4 ? 'bg-yellow-500' : 'bg-green-500'
              }`}
              style={{ width: `${riskScore * 100}%` }}
            />
          </div>
        </div>
      </div>

      {/* Approval Required Warning */}
      {data.requires_approval && (
        <div className="flex items-center gap-2 p-3 bg-yellow-50 dark:bg-yellow-900/20 rounded-lg border border-yellow-200 dark:border-yellow-800">
          <AlertTriangle className="w-5 h-5 text-yellow-600 dark:text-yellow-400" />
          <span className="text-sm font-medium text-yellow-700 dark:text-yellow-300">
            This operation requires approval due to high risk level
          </span>
        </div>
      )}

      {/* Risk Factors */}
      {data.risk_factors && data.risk_factors.length > 0 && (
        <div>
          <h4 className="text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase tracking-wide mb-2">
            Risk Factors
          </h4>
          <ul className="space-y-1">
            {data.risk_factors.map((factor, i) => (
              <li key={i} className="flex items-start gap-2 text-sm text-gray-600 dark:text-gray-400">
                <AlertTriangle className="w-4 h-4 text-orange-500 mt-0.5 flex-shrink-0" />
                {factor}
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Impact Scope */}
      {data.impact_scope && (
        <div>
          <h4 className="text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase tracking-wide mb-2">
            Impact Scope
          </h4>
          <div className="space-y-2 text-sm">
            {data.impact_scope.affected_equipment && data.impact_scope.affected_equipment.length > 0 && (
              <div className="flex items-start gap-2">
                <span className="text-gray-500 dark:text-gray-400 min-w-[100px]">Equipment:</span>
                <span className="text-gray-700 dark:text-gray-300">
                  {data.impact_scope.affected_equipment.join(', ')}
                </span>
              </div>
            )}
            {data.impact_scope.affected_areas && data.impact_scope.affected_areas.length > 0 && (
              <div className="flex items-start gap-2">
                <span className="text-gray-500 dark:text-gray-400 min-w-[100px]">Areas:</span>
                <span className="text-gray-700 dark:text-gray-300">
                  {data.impact_scope.affected_areas.join(', ')}
                </span>
              </div>
            )}
            {data.impact_scope.customer_impact && (
              <div className="flex items-start gap-2">
                <span className="text-gray-500 dark:text-gray-400 min-w-[100px]">Customers:</span>
                <span className="text-gray-700 dark:text-gray-300">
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
          <h4 className="text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase tracking-wide mb-2">
            Recommended Mitigations
          </h4>
          <ul className="space-y-1">
            {data.mitigations.map((mitigation, i) => (
              <li key={i} className="flex items-start gap-2 text-sm text-gray-600 dark:text-gray-400">
                <Shield className="w-4 h-4 text-blue-500 mt-0.5 flex-shrink-0" />
                {mitigation}
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Timestamp */}
      {data.assessed_at && (
        <div className="text-xs text-gray-400 dark:text-gray-500">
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
