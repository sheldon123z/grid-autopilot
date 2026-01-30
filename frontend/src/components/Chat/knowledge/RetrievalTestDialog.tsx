/**
 * RetrievalTestDialog - 检索测试对话框
 *
 * 提供交互式界面测试知识库检索效果
 */

import React, { useCallback, useState } from "react";
import { ragflowApi, type RetrievalResult, type Dataset } from "../../../services/ragflowApi";

// ============================================
// Types
// ============================================

export interface RetrievalTestDialogProps {
  /** Whether the dialog is open */
  isOpen: boolean;
  /** Callback when dialog closes */
  onClose: () => void;
  /** Available datasets to test */
  datasets: Dataset[];
  /** Pre-selected dataset IDs */
  selectedDatasetIds?: string[];
}

interface TestResult {
  query: string;
  results: RetrievalResult[];
  duration: number;
  timestamp: Date;
}

// ============================================
// Result Item Component
// ============================================

function ResultItem({ result, index }: { result: RetrievalResult; index: number }) {
  const [isExpanded, setIsExpanded] = useState(false);
  const scorePercent = Math.round(result.score * 100);

  return (
    <div className="border border-grid-border rounded-lg overflow-hidden bg-grid-surface">
      {/* Header */}
      <div
        className="flex items-center gap-3 px-4 py-3 cursor-pointer hover:bg-grid-hover transition-colors"
        onClick={() => setIsExpanded(!isExpanded)}
      >
        <span className="flex-shrink-0 w-6 h-6 flex items-center justify-center rounded-full bg-grid-accent/10 text-grid-accent text-xs font-medium">
          {index + 1}
        </span>

        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2">
            <span className="text-sm font-medium text-grid-text truncate">
              {result.document_name || "Unknown Document"}
            </span>
            <span className="flex-shrink-0 px-1.5 py-0.5 text-xs bg-green-100 text-green-700 rounded">
              {scorePercent}%
            </span>
          </div>
          <p className="text-xs text-grid-text-tertiary truncate mt-0.5">
            {result.content.slice(0, 100)}...
          </p>
        </div>

        <svg
          className={`w-4 h-4 text-grid-text-tertiary transition-transform ${
            isExpanded ? "rotate-180" : ""
          }`}
          fill="none"
          viewBox="0 0 24 24"
          stroke="currentColor"
        >
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth={2}
            d="M19 9l-7 7-7-7"
          />
        </svg>
      </div>

      {/* Expanded content */}
      {isExpanded && (
        <div className="px-4 py-3 border-t border-grid-border bg-grid-hover">
          <div className="space-y-3">
            {/* Score bar */}
            <div>
              <div className="flex items-center justify-between mb-1">
                <span className="text-xs text-grid-text-secondary">
                  Relevance Score
                </span>
                <span className="text-xs font-medium text-grid-text">
                  {result.score.toFixed(4)}
                </span>
              </div>
              <div className="h-1.5 bg-gray-200 rounded-full overflow-hidden">
                <div
                  className="h-full bg-grid-accent rounded-full transition-all"
                  style={{ width: `${scorePercent}%` }}
                />
              </div>
            </div>

            {/* Content */}
            <div>
              <h4 className="text-xs font-medium text-grid-text-secondary mb-1">
                Content
              </h4>
              <p className="text-sm text-grid-text whitespace-pre-wrap leading-relaxed">
                {result.content}
              </p>
            </div>

            {/* Metadata */}
            {result.metadata && Object.keys(result.metadata).length > 0 && (
              <div>
                <h4 className="text-xs font-medium text-grid-text-secondary mb-1">
                  Metadata
                </h4>
                <div className="flex flex-wrap gap-1">
                  {Object.entries(result.metadata).map(([key, value]) => (
                    <span
                      key={key}
                      className="px-2 py-0.5 text-xs bg-gray-100 text-gray-600 rounded"
                    >
                      {key}: {String(value)}
                    </span>
                  ))}
                </div>
              </div>
            )}

            {/* Keywords */}
            {result.important_keywords && result.important_keywords.length > 0 && (
              <div>
                <h4 className="text-xs font-medium text-grid-text-secondary mb-1">
                  Keywords
                </h4>
                <div className="flex flex-wrap gap-1">
                  {result.important_keywords.map((kw, i) => (
                    <span
                      key={i}
                      className="px-2 py-0.5 text-xs bg-grid-accent/10 text-grid-accent rounded"
                    >
                      {kw}
                    </span>
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

// ============================================
// RetrievalTestDialog Component
// ============================================

export function RetrievalTestDialog({
  isOpen,
  onClose,
  datasets,
  selectedDatasetIds = [],
}: RetrievalTestDialogProps) {
  const [query, setQuery] = useState("");
  const [selectedIds, setSelectedIds] = useState<string[]>(selectedDatasetIds);
  const [topK, setTopK] = useState(5);
  const [threshold, setThreshold] = useState(0.0);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [testResults, setTestResults] = useState<TestResult[]>([]);

  // Toggle dataset selection
  const toggleDataset = useCallback((datasetId: string) => {
    setSelectedIds((prev) =>
      prev.includes(datasetId)
        ? prev.filter((id) => id !== datasetId)
        : [...prev, datasetId]
    );
  }, []);

  // Run retrieval test
  const handleTest = useCallback(async () => {
    if (!query.trim() || selectedIds.length === 0) return;

    setIsLoading(true);
    setError(null);

    const startTime = performance.now();

    try {
      const results = await ragflowApi.retrieve(selectedIds, query, {
        top_k: topK,
        score_threshold: threshold,
      });

      const duration = performance.now() - startTime;

      setTestResults((prev) => [
        {
          query,
          results,
          duration,
          timestamp: new Date(),
        },
        ...prev,
      ]);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Retrieval failed");
    } finally {
      setIsLoading(false);
    }
  }, [query, selectedIds, topK, threshold]);

  // Clear history
  const clearHistory = useCallback(() => {
    setTestResults([]);
  }, []);

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50">
      <div className="bg-grid-surface rounded-xl shadow-2xl w-full max-w-5xl max-h-[90vh] flex flex-col">
        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-grid-border">
          <div>
            <h2 className="text-lg font-semibold text-grid-text">
              Retrieval Test
            </h2>
            <p className="text-sm text-grid-text-secondary mt-1">
              Test your knowledge base retrieval quality
            </p>
          </div>
          <button
            onClick={onClose}
            className="p-2 text-grid-text-secondary hover:text-grid-text hover:bg-grid-hover rounded-lg transition-colors"
          >
            <svg
              className="w-5 h-5"
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M6 18L18 6M6 6l12 12"
              />
            </svg>
          </button>
        </div>

        {/* Content */}
        <div className="flex-1 overflow-hidden flex">
          {/* Left: Configuration */}
          <div className="w-80 border-r border-grid-border p-4 overflow-y-auto">
            {/* Dataset selection */}
            <div className="mb-6">
              <h3 className="text-sm font-medium text-grid-text mb-3">
                Select Knowledge Bases
              </h3>
              <div className="space-y-2">
                {datasets.length === 0 ? (
                  <p className="text-sm text-grid-text-tertiary">
                    No knowledge bases available
                  </p>
                ) : (
                  datasets.map((dataset) => (
                    <label
                      key={dataset.id}
                      className="flex items-center gap-2 p-2 rounded-lg hover:bg-grid-hover cursor-pointer transition-colors"
                    >
                      <input
                        type="checkbox"
                        checked={selectedIds.includes(dataset.id)}
                        onChange={() => toggleDataset(dataset.id)}
                        className="w-4 h-4 text-grid-accent rounded border-gray-300 focus:ring-grid-accent"
                      />
                      <span className="text-sm text-grid-text truncate">
                        {dataset.name}
                      </span>
                      <span className="text-xs text-grid-text-tertiary ml-auto">
                        {dataset.document_count} docs
                      </span>
                    </label>
                  ))
                )}
              </div>
            </div>

            {/* Parameters */}
            <div className="space-y-4">
              <h3 className="text-sm font-medium text-grid-text">Parameters</h3>

              <div>
                <label className="block text-xs text-grid-text-secondary mb-1">
                  Top K Results
                </label>
                <input
                  type="number"
                  value={topK}
                  onChange={(e) => setTopK(Number(e.target.value))}
                  min={1}
                  max={20}
                  className="w-full px-3 py-2 text-sm border border-grid-border rounded-lg focus:outline-none focus:ring-2 focus:ring-grid-accent bg-grid-surface text-grid-text"
                />
              </div>

              <div>
                <label className="block text-xs text-grid-text-secondary mb-1">
                  Score Threshold ({threshold.toFixed(2)})
                </label>
                <input
                  type="range"
                  value={threshold}
                  onChange={(e) => setThreshold(Number(e.target.value))}
                  min={0}
                  max={1}
                  step={0.05}
                  className="w-full"
                />
              </div>
            </div>
          </div>

          {/* Right: Query & Results */}
          <div className="flex-1 flex flex-col overflow-hidden">
            {/* Query input */}
            <div className="p-4 border-b border-grid-border">
              <div className="flex gap-2">
                <input
                  type="text"
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                  onKeyDown={(e) => e.key === "Enter" && handleTest()}
                  placeholder="Enter your test query..."
                  className="flex-1 px-4 py-2 text-sm border border-grid-border rounded-lg focus:outline-none focus:ring-2 focus:ring-grid-accent bg-grid-surface text-grid-text placeholder:text-grid-text-tertiary"
                />
                <button
                  onClick={handleTest}
                  disabled={isLoading || !query.trim() || selectedIds.length === 0}
                  className="px-4 py-2 text-sm text-white bg-grid-accent hover:bg-grid-accent-hover disabled:opacity-50 disabled:cursor-not-allowed rounded-lg transition-colors flex items-center gap-2"
                >
                  {isLoading ? (
                    <>
                      <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin" />
                      Testing...
                    </>
                  ) : (
                    <>
                      <svg
                        className="w-4 h-4"
                        fill="none"
                        viewBox="0 0 24 24"
                        stroke="currentColor"
                      >
                        <path
                          strokeLinecap="round"
                          strokeLinejoin="round"
                          strokeWidth={2}
                          d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"
                        />
                      </svg>
                      Test
                    </>
                  )}
                </button>
              </div>
              {error && (
                <p className="text-sm text-red-500 mt-2">{error}</p>
              )}
            </div>

            {/* Results */}
            <div className="flex-1 overflow-y-auto p-4">
              {testResults.length === 0 ? (
                <div className="flex flex-col items-center justify-center h-full text-center">
                  <svg
                    className="w-16 h-16 text-grid-text-tertiary mb-4"
                    fill="none"
                    viewBox="0 0 24 24"
                    stroke="currentColor"
                  >
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeWidth={1}
                      d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z"
                    />
                  </svg>
                  <p className="text-grid-text-secondary">
                    Enter a query and click Test to see retrieval results
                  </p>
                  <p className="text-sm text-grid-text-tertiary mt-1">
                    Select at least one knowledge base
                  </p>
                </div>
              ) : (
                <div className="space-y-6">
                  {testResults.map((test, testIndex) => (
                    <div
                      key={testIndex}
                      className="border border-grid-border rounded-lg overflow-hidden"
                    >
                      {/* Test header */}
                      <div className="px-4 py-3 bg-grid-hover border-b border-grid-border">
                        <div className="flex items-center justify-between">
                          <div>
                            <p className="text-sm font-medium text-grid-text">
                              "{test.query}"
                            </p>
                            <p className="text-xs text-grid-text-tertiary mt-0.5">
                              {test.results.length} results in {test.duration.toFixed(0)}ms
                              {" • "}
                              {test.timestamp.toLocaleTimeString()}
                            </p>
                          </div>
                        </div>
                      </div>

                      {/* Results */}
                      <div className="p-4 space-y-3">
                        {test.results.length === 0 ? (
                          <p className="text-sm text-grid-text-tertiary text-center py-4">
                            No results found
                          </p>
                        ) : (
                          test.results.map((result, resultIndex) => (
                            <ResultItem
                              key={result.id || resultIndex}
                              result={result}
                              index={resultIndex}
                            />
                          ))
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>

        {/* Footer */}
        <div className="px-6 py-4 border-t border-grid-border bg-grid-hover rounded-b-xl">
          <div className="flex items-center justify-between">
            <div className="text-sm text-grid-text-secondary">
              {testResults.length > 0 && (
                <span>
                  {testResults.length} test{testResults.length !== 1 ? "s" : ""} performed
                </span>
              )}
            </div>
            <div className="flex items-center gap-2">
              {testResults.length > 0 && (
                <button
                  onClick={clearHistory}
                  className="px-3 py-1.5 text-sm text-grid-text-secondary hover:text-grid-text border border-grid-border rounded-lg hover:bg-grid-surface transition-colors"
                >
                  Clear History
                </button>
              )}
              <button
                onClick={onClose}
                className="px-4 py-2 text-sm text-grid-text-secondary hover:text-grid-text border border-grid-border rounded-lg hover:bg-grid-surface transition-colors"
              >
                Close
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

export default RetrievalTestDialog;
