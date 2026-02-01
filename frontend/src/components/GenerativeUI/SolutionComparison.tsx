/**
 * SolutionComparison - Compare multiple solution options
 *
 * Shows:
 * - Comparison table with scores
 * - Best score highlighting
 * - Sorting by different criteria
 * - Solution selection interaction
 * - Detail modal on click
 */

import React, { useState, useMemo } from 'react';

// ============================================
// Types
// ============================================

export interface SolutionScore {
  safety: number;      // 安全性 (0-1)
  feasibility: number; // 可行性 (0-1)
  cost: number;        // 成本 (0-1, 越低越好)
  timeliness: number;  // 时效性 (0-1)
}

export interface Solution {
  id: string;
  name: string;
  description: string;
  scores: SolutionScore;
  steps?: string[];
  risks?: string[];
  estimatedTime?: string;
  resourceRequirements?: string[];
  isRecommended?: boolean;
}

export interface SolutionComparisonProps {
  /** List of solutions to compare */
  solutions: Solution[];
  /** Callback when a solution is selected */
  onSelect?: (solutionId: string) => void;
  /** Currently selected solution ID */
  selectedId?: string;
  /** Weight configuration for scoring */
  weights?: Partial<SolutionScore>;
  /** Title for the comparison */
  title?: string;
}

// ============================================
// Constants
// ============================================

const DEFAULT_WEIGHTS: SolutionScore = {
  safety: 0.3,
  feasibility: 0.3,
  cost: 0.2,
  timeliness: 0.2,
};

const SCORE_LABELS: Record<keyof SolutionScore, string> = {
  safety: 'Safety',
  feasibility: 'Feasibility',
  cost: 'Cost Efficiency',
  timeliness: 'Timeliness',
};

const SCORE_LABELS_CN: Record<keyof SolutionScore, string> = {
  safety: '安全性',
  feasibility: '可行性',
  cost: '成本效益',
  timeliness: '时效性',
};

// ============================================
// Helper Functions
// ============================================

function calculateOverallScore(scores: SolutionScore, weights: SolutionScore): number {
  return (
    scores.safety * weights.safety +
    scores.feasibility * weights.feasibility +
    (1 - scores.cost) * weights.cost + // Invert cost (lower is better)
    scores.timeliness * weights.timeliness
  );
}

function getScoreColor(score: number): string {
  if (score >= 0.8) return 'text-green-600 bg-green-50';
  if (score >= 0.6) return 'text-yellow-600 bg-yellow-50';
  if (score >= 0.4) return 'text-orange-600 bg-orange-50';
  return 'text-red-600 bg-red-50';
}

function formatScore(score: number): string {
  return (score * 100).toFixed(0);
}

// ============================================
// Sub Components
// ============================================

interface ScoreCellProps {
  score: number;
  isInverted?: boolean;
  isBest?: boolean;
}

function ScoreCell({ score, isInverted = false, isBest = false }: ScoreCellProps) {
  const displayScore = isInverted ? (1 - score) : score;
  const colorClass = getScoreColor(displayScore);

  return (
    <td className={`px-3 py-2 text-center ${isBest ? 'font-bold' : ''}`}>
      <span className={`inline-block px-2 py-0.5 rounded ${colorClass}`}>
        {formatScore(displayScore)}
        {isBest && <span className="ml-1">★</span>}
      </span>
    </td>
  );
}

interface SolutionDetailModalProps {
  solution: Solution;
  onClose: () => void;
  onSelect?: () => void;
}

function SolutionDetailModal({ solution, onClose, onSelect }: SolutionDetailModalProps) {
  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
      <div className="bg-white rounded-lg shadow-xl max-w-2xl w-full mx-4 max-h-[80vh] overflow-y-auto">
        {/* Header */}
        <div className="px-6 py-4 border-b border-gray-200 flex items-center justify-between sticky top-0 bg-white">
          <div>
            <h3 className="text-lg font-semibold text-gray-900">{solution.name}</h3>
            {solution.isRecommended && (
              <span className="text-xs text-green-600 font-medium">Recommended</span>
            )}
          </div>
          <button
            onClick={onClose}
            className="text-gray-400 hover:text-gray-600 transition-colors"
          >
            ✕
          </button>
        </div>

        {/* Content */}
        <div className="px-6 py-4 space-y-4">
          {/* Description */}
          <div>
            <h4 className="text-sm font-medium text-gray-700 mb-1">Description</h4>
            <p className="text-gray-600">{solution.description}</p>
          </div>

          {/* Scores */}
          <div>
            <h4 className="text-sm font-medium text-gray-700 mb-2">Scores</h4>
            <div className="grid grid-cols-2 gap-2">
              {(Object.keys(solution.scores) as Array<keyof SolutionScore>).map((key) => (
                <div key={key} className="flex items-center justify-between p-2 bg-gray-50 rounded">
                  <span className="text-sm text-gray-600">{SCORE_LABELS[key]}</span>
                  <span className={`font-medium ${getScoreColor(key === 'cost' ? 1 - solution.scores[key] : solution.scores[key])}`}>
                    {formatScore(key === 'cost' ? 1 - solution.scores[key] : solution.scores[key])}%
                  </span>
                </div>
              ))}
            </div>
          </div>

          {/* Steps */}
          {solution.steps && solution.steps.length > 0 && (
            <div>
              <h4 className="text-sm font-medium text-gray-700 mb-2">Implementation Steps</h4>
              <ol className="list-decimal list-inside space-y-1">
                {solution.steps.map((step, index) => (
                  <li key={index} className="text-sm text-gray-600">{step}</li>
                ))}
              </ol>
            </div>
          )}

          {/* Risks */}
          {solution.risks && solution.risks.length > 0 && (
            <div>
              <h4 className="text-sm font-medium text-gray-700 mb-2">Potential Risks</h4>
              <ul className="list-disc list-inside space-y-1">
                {solution.risks.map((risk, index) => (
                  <li key={index} className="text-sm text-red-600">{risk}</li>
                ))}
              </ul>
            </div>
          )}

          {/* Additional Info */}
          <div className="flex gap-4 text-sm text-gray-500">
            {solution.estimatedTime && (
              <span>⏱️ {solution.estimatedTime}</span>
            )}
            {solution.resourceRequirements && (
              <span>📦 {solution.resourceRequirements.length} resources</span>
            )}
          </div>
        </div>

        {/* Footer */}
        <div className="px-6 py-4 border-t border-gray-200 flex justify-end gap-2 sticky bottom-0 bg-white">
          <button
            onClick={onClose}
            className="px-4 py-2 text-gray-600 hover:bg-gray-100 rounded transition-colors"
          >
            Close
          </button>
          {onSelect && (
            <button
              onClick={() => {
                onSelect();
                onClose();
              }}
              className="px-4 py-2 bg-blue-600 text-white rounded hover:bg-blue-700 transition-colors"
            >
              Select This Solution
            </button>
          )}
        </div>
      </div>
    </div>
  );
}

// ============================================
// Main Component
// ============================================

export function SolutionComparison({
  solutions,
  onSelect,
  selectedId,
  weights: customWeights,
  title = 'Solution Comparison',
}: SolutionComparisonProps) {
  const [sortBy, setSortBy] = useState<keyof SolutionScore | 'overall'>('overall');
  const [sortOrder, setSortOrder] = useState<'asc' | 'desc'>('desc');
  const [detailSolution, setDetailSolution] = useState<Solution | null>(null);

  const weights = { ...DEFAULT_WEIGHTS, ...customWeights };

  // Calculate overall scores and find best in each category
  const processedSolutions = useMemo(() => {
    const withOverall = solutions.map((s) => ({
      ...s,
      overallScore: calculateOverallScore(s.scores, weights),
    }));

    // Find best scores for each category
    const bestScores = {
      safety: Math.max(...solutions.map((s) => s.scores.safety)),
      feasibility: Math.max(...solutions.map((s) => s.scores.feasibility)),
      cost: Math.min(...solutions.map((s) => s.scores.cost)), // Lower is better
      timeliness: Math.max(...solutions.map((s) => s.scores.timeliness)),
      overall: Math.max(...withOverall.map((s) => s.overallScore)),
    };

    return { withOverall, bestScores };
  }, [solutions, weights]);

  // Sort solutions
  const sortedSolutions = useMemo(() => {
    const sorted = [...processedSolutions.withOverall].sort((a, b) => {
      let valueA: number, valueB: number;

      if (sortBy === 'overall') {
        valueA = a.overallScore;
        valueB = b.overallScore;
      } else if (sortBy === 'cost') {
        valueA = a.scores[sortBy];
        valueB = b.scores[sortBy];
        // Reverse for cost (lower is better)
        return sortOrder === 'asc' ? valueB - valueA : valueA - valueB;
      } else {
        valueA = a.scores[sortBy];
        valueB = b.scores[sortBy];
      }

      return sortOrder === 'asc' ? valueA - valueB : valueB - valueA;
    });

    return sorted;
  }, [processedSolutions.withOverall, sortBy, sortOrder]);

  const handleSort = (column: keyof SolutionScore | 'overall') => {
    if (sortBy === column) {
      setSortOrder(sortOrder === 'asc' ? 'desc' : 'asc');
    } else {
      setSortBy(column);
      setSortOrder('desc');
    }
  };

  const SortIndicator = ({ column }: { column: keyof SolutionScore | 'overall' }) => {
    if (sortBy !== column) return <span className="text-gray-300 ml-1">↕</span>;
    return <span className="ml-1">{sortOrder === 'asc' ? '↑' : '↓'}</span>;
  };

  if (solutions.length === 0) {
    return (
      <div className="bg-white border border-gray-200 rounded-lg p-8 text-center text-gray-500">
        No solutions available for comparison
      </div>
    );
  }

  return (
    <div className="bg-white border border-gray-200 rounded-lg shadow-sm overflow-hidden">
      {/* Header */}
      <div className="px-4 py-3 bg-gray-50 border-b border-gray-200">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <span className="text-lg">⚖️</span>
            <h3 className="font-semibold text-gray-900">{title}</h3>
            <span className="text-sm text-gray-500">
              ({solutions.length} options)
            </span>
          </div>
        </div>
      </div>

      {/* Comparison Table */}
      <div className="overflow-x-auto">
        <table className="w-full">
          <thead className="bg-gray-50 border-b border-gray-200">
            <tr>
              <th className="px-4 py-3 text-left text-sm font-medium text-gray-700">
                Solution
              </th>
              <th
                className="px-3 py-3 text-center text-sm font-medium text-gray-700 cursor-pointer hover:bg-gray-100"
                onClick={() => handleSort('safety')}
              >
                {SCORE_LABELS.safety}
                <SortIndicator column="safety" />
              </th>
              <th
                className="px-3 py-3 text-center text-sm font-medium text-gray-700 cursor-pointer hover:bg-gray-100"
                onClick={() => handleSort('feasibility')}
              >
                {SCORE_LABELS.feasibility}
                <SortIndicator column="feasibility" />
              </th>
              <th
                className="px-3 py-3 text-center text-sm font-medium text-gray-700 cursor-pointer hover:bg-gray-100"
                onClick={() => handleSort('cost')}
              >
                {SCORE_LABELS.cost}
                <SortIndicator column="cost" />
              </th>
              <th
                className="px-3 py-3 text-center text-sm font-medium text-gray-700 cursor-pointer hover:bg-gray-100"
                onClick={() => handleSort('timeliness')}
              >
                {SCORE_LABELS.timeliness}
                <SortIndicator column="timeliness" />
              </th>
              <th
                className="px-3 py-3 text-center text-sm font-medium text-gray-700 cursor-pointer hover:bg-gray-100"
                onClick={() => handleSort('overall')}
              >
                Overall
                <SortIndicator column="overall" />
              </th>
              <th className="px-3 py-3 text-center text-sm font-medium text-gray-700">
                Action
              </th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-100">
            {sortedSolutions.map((solution) => {
              const isSelected = selectedId === solution.id;
              const isBestOverall = solution.overallScore === processedSolutions.bestScores.overall;

              return (
                <tr
                  key={solution.id}
                  className={`
                    hover:bg-gray-50 transition-colors
                    ${isSelected ? 'bg-blue-50' : ''}
                    ${isBestOverall ? 'bg-green-50' : ''}
                  `}
                >
                  <td className="px-4 py-3">
                    <div className="flex items-center gap-2">
                      <span className="font-medium text-gray-900">{solution.name}</span>
                      {solution.isRecommended && (
                        <span className="px-1.5 py-0.5 text-xs bg-green-100 text-green-700 rounded">
                          Recommended
                        </span>
                      )}
                    </div>
                    <p className="text-sm text-gray-500 truncate max-w-xs">
                      {solution.description}
                    </p>
                  </td>
                  <ScoreCell
                    score={solution.scores.safety}
                    isBest={solution.scores.safety === processedSolutions.bestScores.safety}
                  />
                  <ScoreCell
                    score={solution.scores.feasibility}
                    isBest={solution.scores.feasibility === processedSolutions.bestScores.feasibility}
                  />
                  <ScoreCell
                    score={solution.scores.cost}
                    isInverted
                    isBest={solution.scores.cost === processedSolutions.bestScores.cost}
                  />
                  <ScoreCell
                    score={solution.scores.timeliness}
                    isBest={solution.scores.timeliness === processedSolutions.bestScores.timeliness}
                  />
                  <ScoreCell
                    score={solution.overallScore}
                    isBest={isBestOverall}
                  />
                  <td className="px-3 py-2 text-center">
                    <div className="flex items-center justify-center gap-1">
                      <button
                        onClick={() => setDetailSolution(solution)}
                        className="px-2 py-1 text-xs text-gray-600 hover:bg-gray-100 rounded transition-colors"
                        title="View details"
                      >
                        Details
                      </button>
                      {onSelect && (
                        <button
                          onClick={() => onSelect(solution.id)}
                          className={`px-2 py-1 text-xs rounded transition-colors ${
                            isSelected
                              ? 'bg-blue-600 text-white'
                              : 'text-blue-600 hover:bg-blue-50'
                          }`}
                        >
                          {isSelected ? 'Selected' : 'Select'}
                        </button>
                      )}
                    </div>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      {/* Weights Legend */}
      <div className="px-4 py-2 bg-gray-50 border-t border-gray-200 text-xs text-gray-500 flex gap-4">
        <span>Weights:</span>
        <span>Safety: {(weights.safety * 100).toFixed(0)}%</span>
        <span>Feasibility: {(weights.feasibility * 100).toFixed(0)}%</span>
        <span>Cost: {(weights.cost * 100).toFixed(0)}%</span>
        <span>Timeliness: {(weights.timeliness * 100).toFixed(0)}%</span>
      </div>

      {/* Detail Modal */}
      {detailSolution && (
        <SolutionDetailModal
          solution={detailSolution}
          onClose={() => setDetailSolution(null)}
          onSelect={onSelect ? () => onSelect(detailSolution.id) : undefined}
        />
      )}
    </div>
  );
}

export default SolutionComparison;
