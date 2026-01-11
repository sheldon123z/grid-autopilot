/**
 * ImprovementCard Component
 *
 * Displays comparison between current and previous cruise metrics.
 */

import React from 'react';
import {
  TrendingUp,
  TrendingDown,
  Minus,
  ArrowRight,
  AlertCircle,
  CheckCircle,
  Lightbulb,
} from 'lucide-react';

export interface ImprovementReport {
  cruiseId: string;
  comparisonPeriod: string;
  generatedAt: string;
  coverageChange: number;
  coverageTrend: 'improved' | 'declined' | 'stable';
  noiseReductionChange: number;
  noiseReductionTrend: 'improved' | 'declined' | 'stable';
  locateTimeChange: number;
  locateTimeTrend: 'improved' | 'declined' | 'stable';
  adoptionRateChange: number;
  adoptionRateTrend: 'improved' | 'declined' | 'stable';
  falsePositiveChange: number;
  falsePositiveTrend: 'improved' | 'declined' | 'stable';
  overallTrend: 'improved' | 'declined' | 'stable';
  improvementScore: number;
  improvements: string[];
  regressions: string[];
  recommendations: string[];
}

export interface ImprovementCardProps {
  report: ImprovementReport;
  onViewHistory?: () => void;
}

const TrendIcon: React.FC<{ trend: 'improved' | 'declined' | 'stable' }> = ({ trend }) => {
  if (trend === 'improved') {
    return <TrendingUp className="w-4 h-4 text-green-500" />;
  }
  if (trend === 'declined') {
    return <TrendingDown className="w-4 h-4 text-red-500" />;
  }
  return <Minus className="w-4 h-4 text-gray-400" />;
};

const MetricChange: React.FC<{
  label: string;
  change: number;
  trend: 'improved' | 'declined' | 'stable';
  format?: 'percent' | 'seconds' | 'number';
  invertColors?: boolean;
}> = ({ label, change, trend, format = 'percent', invertColors = false }) => {
  const formatValue = () => {
    const absChange = Math.abs(change);
    const prefix = change >= 0 ? '+' : '-';
    switch (format) {
      case 'percent':
        return `${prefix}${(absChange * 100).toFixed(1)}%`;
      case 'seconds':
        return `${prefix}${absChange.toFixed(0)}s`;
      default:
        return `${prefix}${absChange.toFixed(1)}`;
    }
  };

  const getColor = () => {
    if (trend === 'stable') return 'text-gray-500';
    const isPositive = invertColors ? trend === 'declined' : trend === 'improved';
    return isPositive ? 'text-green-500' : 'text-red-500';
  };

  return (
    <div className="flex items-center justify-between p-3 bg-gray-50 dark:bg-gray-800 rounded-lg">
      <div className="flex items-center gap-2">
        <TrendIcon trend={trend} />
        <span className="text-sm text-gray-600 dark:text-gray-400">{label}</span>
      </div>
      <span className={`font-medium ${getColor()}`}>
        {formatValue()}
      </span>
    </div>
  );
};

export const ImprovementCard: React.FC<ImprovementCardProps> = ({
  report,
  onViewHistory,
}) => {
  const overallColor = {
    improved: 'text-green-500 bg-green-50 dark:bg-green-900/20',
    declined: 'text-red-500 bg-red-50 dark:bg-red-900/20',
    stable: 'text-gray-500 bg-gray-50 dark:bg-gray-800',
  }[report.overallTrend];

  const scoreColor = report.improvementScore > 0 ? 'text-green-500' : report.improvementScore < 0 ? 'text-red-500' : 'text-gray-500';

  return (
    <div className="bg-white dark:bg-gray-900 rounded-lg shadow-lg overflow-hidden">
      {/* Header */}
      <div className="p-4 border-b border-gray-200 dark:border-gray-700">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="font-semibold text-gray-900 dark:text-gray-100">
              Performance Comparison
            </h3>
            <p className="text-sm text-gray-500 dark:text-gray-400 mt-1">
              vs {report.comparisonPeriod}
            </p>
          </div>
          <div className={`px-3 py-2 rounded-lg ${overallColor}`}>
            <div className="text-xs uppercase font-medium">Overall</div>
            <div className="flex items-center gap-1 mt-1">
              <TrendIcon trend={report.overallTrend} />
              <span className="font-bold capitalize">{report.overallTrend}</span>
            </div>
          </div>
        </div>
      </div>

      {/* Improvement Score */}
      <div className="p-4 border-b border-gray-100 dark:border-gray-800">
        <div className="flex items-center justify-between">
          <span className="text-sm text-gray-600 dark:text-gray-400">
            Improvement Score
          </span>
          <span className={`text-2xl font-bold ${scoreColor}`}>
            {report.improvementScore >= 0 ? '+' : ''}{report.improvementScore.toFixed(1)}
          </span>
        </div>
        <div className="mt-2 h-2 bg-gray-200 dark:bg-gray-700 rounded-full overflow-hidden">
          <div
            className={`h-full transition-all ${
              report.improvementScore > 0 ? 'bg-green-500' : 'bg-red-500'
            }`}
            style={{
              width: `${Math.min(Math.abs(report.improvementScore), 100)}%`,
              marginLeft: report.improvementScore < 0 ? 'auto' : 0,
            }}
          />
        </div>
      </div>

      {/* Metric Changes */}
      <div className="p-4 space-y-2">
        <MetricChange
          label="Coverage Rate"
          change={report.coverageChange}
          trend={report.coverageTrend}
        />
        <MetricChange
          label="Noise Reduction"
          change={report.noiseReductionChange}
          trend={report.noiseReductionTrend}
        />
        <MetricChange
          label="Locate Time"
          change={report.locateTimeChange}
          trend={report.locateTimeTrend}
          format="seconds"
          invertColors={true}
        />
        <MetricChange
          label="Adoption Rate"
          change={report.adoptionRateChange}
          trend={report.adoptionRateTrend}
        />
        <MetricChange
          label="False Positives"
          change={report.falsePositiveChange}
          trend={report.falsePositiveTrend}
          invertColors={true}
        />
      </div>

      {/* Improvements */}
      {report.improvements.length > 0 && (
        <div className="px-4 pb-4">
          <h4 className="text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase mb-2">
            Improvements
          </h4>
          <ul className="space-y-1">
            {report.improvements.map((item, i) => (
              <li key={i} className="flex items-start gap-2 text-sm">
                <CheckCircle className="w-4 h-4 text-green-500 mt-0.5 flex-shrink-0" />
                <span className="text-gray-600 dark:text-gray-400">{item}</span>
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Regressions */}
      {report.regressions.length > 0 && (
        <div className="px-4 pb-4">
          <h4 className="text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase mb-2">
            Regressions
          </h4>
          <ul className="space-y-1">
            {report.regressions.map((item, i) => (
              <li key={i} className="flex items-start gap-2 text-sm">
                <AlertCircle className="w-4 h-4 text-red-500 mt-0.5 flex-shrink-0" />
                <span className="text-gray-600 dark:text-gray-400">{item}</span>
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Recommendations */}
      {report.recommendations.length > 0 && (
        <div className="px-4 pb-4">
          <h4 className="text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase mb-2">
            Recommendations
          </h4>
          <ul className="space-y-1">
            {report.recommendations.map((item, i) => (
              <li key={i} className="flex items-start gap-2 text-sm">
                <Lightbulb className="w-4 h-4 text-yellow-500 mt-0.5 flex-shrink-0" />
                <span className="text-gray-600 dark:text-gray-400">{item}</span>
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Actions */}
      {onViewHistory && (
        <div className="p-4 border-t border-gray-200 dark:border-gray-700">
          <button
            onClick={onViewHistory}
            className="w-full px-3 py-2 text-sm text-blue-600 dark:text-blue-400 hover:bg-blue-50 dark:hover:bg-blue-900/20 rounded flex items-center justify-center gap-2"
          >
            View Historical Trends
            <ArrowRight className="w-4 h-4" />
          </button>
        </div>
      )}
    </div>
  );
};

export default ImprovementCard;
