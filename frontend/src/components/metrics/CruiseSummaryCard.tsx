/**
 * CruiseSummaryCard Component
 *
 * Displays current cruise effectiveness metrics in a card format.
 */

import React from 'react';
import {
  BarChart3,
  TrendingUp,
  TrendingDown,
  AlertTriangle,
  CheckCircle,
  Clock,
  Target,
  Zap,
  FileText,
} from 'lucide-react';

export interface CruiseSummary {
  cruiseId: string;
  title: string;
  status: 'running' | 'completed' | 'paused';
  startedAt: string;
  completedAt?: string;
  durationHours: number;
  coverageRate: number;
  totalAlarms: number;
  noiseReductionRate: number;
  totalFaults: number;
  diagnosedFaults: number;
  avgLocateTimeSeconds: number;
  ticketsGenerated: number;
  adoptionRate: number;
  falsePositiveRate: number;
  highlights: string[];
  areasForImprovement: string[];
}

export interface CruiseSummaryCardProps {
  summary: CruiseSummary;
  onGenerateReport?: () => void;
  onViewDetails?: () => void;
}

const MetricItem: React.FC<{
  icon: React.ElementType;
  label: string;
  value: string | number;
  subtext?: string;
  color?: string;
  trend?: 'up' | 'down' | 'stable';
}> = ({ icon: Icon, label, value, subtext, color = 'text-blue-500', trend }) => (
  <div className="p-3 bg-gray-50 dark:bg-gray-800 rounded-lg">
    <div className="flex items-center justify-between mb-1">
      <Icon className={`w-4 h-4 ${color}`} />
      {trend && (
        <span className={trend === 'up' ? 'text-green-500' : trend === 'down' ? 'text-red-500' : 'text-gray-400'}>
          {trend === 'up' ? <TrendingUp className="w-3 h-3" /> : trend === 'down' ? <TrendingDown className="w-3 h-3" /> : null}
        </span>
      )}
    </div>
    <div className="text-lg font-bold text-gray-900 dark:text-gray-100">
      {value}
    </div>
    <div className="text-xs text-gray-500 dark:text-gray-400">{label}</div>
    {subtext && (
      <div className="text-xs text-gray-400 dark:text-gray-500 mt-1">{subtext}</div>
    )}
  </div>
);

export const CruiseSummaryCard: React.FC<CruiseSummaryCardProps> = ({
  summary,
  onGenerateReport,
  onViewDetails,
}) => {
  const statusColors = {
    running: 'bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-300',
    completed: 'bg-blue-100 text-blue-700 dark:bg-blue-900/30 dark:text-blue-300',
    paused: 'bg-yellow-100 text-yellow-700 dark:bg-yellow-900/30 dark:text-yellow-300',
  };

  return (
    <div className="bg-white dark:bg-gray-900 rounded-lg shadow-lg overflow-hidden">
      {/* Header */}
      <div className="p-4 border-b border-gray-200 dark:border-gray-700">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="font-semibold text-gray-900 dark:text-gray-100">
              {summary.title}
            </h3>
            <div className="flex items-center gap-2 mt-1 text-sm text-gray-500 dark:text-gray-400">
              <span className="font-mono">{summary.cruiseId}</span>
              <span className={`px-2 py-0.5 rounded text-xs ${statusColors[summary.status]}`}>
                {summary.status.toUpperCase()}
              </span>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <Clock className="w-4 h-4 text-gray-400" />
            <span className="text-sm text-gray-600 dark:text-gray-400">
              {summary.durationHours.toFixed(1)}h
            </span>
          </div>
        </div>
      </div>

      {/* Metrics Grid */}
      <div className="p-4">
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
          <MetricItem
            icon={Target}
            label="Coverage"
            value={`${(summary.coverageRate * 100).toFixed(1)}%`}
            color={summary.coverageRate >= 0.8 ? 'text-green-500' : 'text-yellow-500'}
          />
          <MetricItem
            icon={AlertTriangle}
            label="Noise Reduction"
            value={`${(summary.noiseReductionRate * 100).toFixed(1)}%`}
            subtext={`${summary.totalAlarms} alarms`}
            color="text-purple-500"
          />
          <MetricItem
            icon={Zap}
            label="Avg Locate Time"
            value={`${summary.avgLocateTimeSeconds.toFixed(0)}s`}
            subtext={`${summary.diagnosedFaults} faults`}
            color="text-blue-500"
          />
          <MetricItem
            icon={FileText}
            label="Tickets"
            value={summary.ticketsGenerated}
            subtext={`${(summary.adoptionRate * 100).toFixed(0)}% adopted`}
            color="text-green-500"
          />
        </div>

        {/* Secondary Metrics */}
        <div className="mt-4 grid grid-cols-2 gap-4">
          <div className="flex items-center justify-between p-2 bg-gray-50 dark:bg-gray-800 rounded">
            <span className="text-sm text-gray-600 dark:text-gray-400">
              Adoption Rate
            </span>
            <span className="font-medium text-gray-900 dark:text-gray-100">
              {(summary.adoptionRate * 100).toFixed(1)}%
            </span>
          </div>
          <div className="flex items-center justify-between p-2 bg-gray-50 dark:bg-gray-800 rounded">
            <span className="text-sm text-gray-600 dark:text-gray-400">
              False Positive Rate
            </span>
            <span className={`font-medium ${summary.falsePositiveRate > 0.1 ? 'text-red-500' : 'text-green-500'}`}>
              {(summary.falsePositiveRate * 100).toFixed(1)}%
            </span>
          </div>
        </div>

        {/* Highlights */}
        {summary.highlights.length > 0 && (
          <div className="mt-4">
            <h4 className="text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase mb-2">
              Highlights
            </h4>
            <ul className="space-y-1">
              {summary.highlights.map((highlight, i) => (
                <li key={i} className="flex items-start gap-2 text-sm">
                  <CheckCircle className="w-4 h-4 text-green-500 mt-0.5 flex-shrink-0" />
                  <span className="text-gray-600 dark:text-gray-400">{highlight}</span>
                </li>
              ))}
            </ul>
          </div>
        )}

        {/* Areas for Improvement */}
        {summary.areasForImprovement.length > 0 && (
          <div className="mt-4">
            <h4 className="text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase mb-2">
              Areas for Improvement
            </h4>
            <ul className="space-y-1">
              {summary.areasForImprovement.map((area, i) => (
                <li key={i} className="flex items-start gap-2 text-sm">
                  <AlertTriangle className="w-4 h-4 text-yellow-500 mt-0.5 flex-shrink-0" />
                  <span className="text-gray-600 dark:text-gray-400">{area}</span>
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>

      {/* Actions */}
      <div className="p-4 border-t border-gray-200 dark:border-gray-700 flex justify-end gap-2">
        {onViewDetails && (
          <button
            onClick={onViewDetails}
            className="px-3 py-1.5 text-sm text-gray-600 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800 rounded"
          >
            View Details
          </button>
        )}
        {onGenerateReport && (
          <button
            onClick={onGenerateReport}
            className="px-3 py-1.5 text-sm bg-blue-600 text-white hover:bg-blue-700 rounded flex items-center gap-1"
          >
            <BarChart3 className="w-4 h-4" />
            Generate Report
          </button>
        )}
      </div>
    </div>
  );
};

export default CruiseSummaryCard;
