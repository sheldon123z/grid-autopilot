/**
 * CruiseReportCard Component
 *
 * Displays a comprehensive cruise report with summary statistics,
 * findings, and export actions.
 */

import React, { useState } from 'react';
import {
  FileText,
  Download,
  Copy,
  BarChart3,
  CheckCircle,
  AlertTriangle,
  Clock,
  ChevronDown,
  ChevronUp,
} from 'lucide-react';
import { CardBase } from './CardBase';
import type { CardData } from './index';

export interface CruiseReportCardProps {
  data: CardData;
  onAction?: (actionId: string, payload?: Record<string, unknown>) => void;
}

export const CruiseReportCard: React.FC<CruiseReportCardProps> = ({ data, onAction }) => {
  const [expandedSections, setExpandedSections] = useState<Set<string>>(new Set(['summary']));

  const content = data.content as {
    report_id?: string;
    title?: string;
    generated_at?: string;
    task_info?: {
      task_id?: string;
      task_type?: string;
      title?: string;
    };
    sections?: Array<{
      title: string;
      content?: string;
      subsections?: Array<{
        title: string;
        content: string;
      }>;
    }>;
    metrics?: {
      total_alarms?: number;
      critical_issues?: number;
      recommendations?: number;
      duration_minutes?: number;
    };
  };

  const toggleSection = (sectionTitle: string) => {
    const newExpanded = new Set(expandedSections);
    if (newExpanded.has(sectionTitle)) {
      newExpanded.delete(sectionTitle);
    } else {
      newExpanded.add(sectionTitle);
    }
    setExpandedSections(newExpanded);
  };

  const handleExport = (format: string) => {
    if (onAction) {
      onAction('export_report', { report_id: content.report_id, format });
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
      variant="success"
    >
      <div className="space-y-4">
        {/* Report Header */}
        <div className="flex items-start justify-between">
          <div>
            <h3 className="font-semibold text-gray-900 dark:text-gray-100">
              {content.title}
            </h3>
            <div className="flex items-center gap-2 mt-1 text-sm text-gray-500 dark:text-gray-400">
              <FileText className="w-4 h-4" />
              <span className="font-mono">{content.report_id}</span>
              {content.generated_at && (
                <>
                  <span>•</span>
                  <Clock className="w-4 h-4" />
                  <span>{new Date(content.generated_at).toLocaleString()}</span>
                </>
              )}
            </div>
          </div>

          {/* Export Buttons */}
          <div className="flex gap-2">
            <button
              onClick={() => handleExport('pdf')}
              className="flex items-center gap-1 px-2 py-1 text-xs bg-red-100 dark:bg-red-900/30 text-red-700 dark:text-red-300 rounded hover:bg-red-200 dark:hover:bg-red-900/50"
            >
              <Download className="w-3 h-3" />
              PDF
            </button>
            <button
              onClick={() => handleExport('markdown')}
              className="flex items-center gap-1 px-2 py-1 text-xs bg-gray-100 dark:bg-gray-700 text-gray-700 dark:text-gray-300 rounded hover:bg-gray-200 dark:hover:bg-gray-600"
            >
              <Copy className="w-3 h-3" />
              MD
            </button>
          </div>
        </div>

        {/* Task Info */}
        {content.task_info && (
          <div className="p-3 bg-blue-50 dark:bg-blue-900/20 rounded-lg text-sm">
            <div className="flex items-center gap-2 text-blue-700 dark:text-blue-300">
              <span className="font-medium">{content.task_info.title}</span>
              <span className="text-blue-500 dark:text-blue-400">
                ({content.task_info.task_type?.replace(/_/g, ' ')})
              </span>
            </div>
          </div>
        )}

        {/* Metrics Summary */}
        {content.metrics && (
          <div className="grid grid-cols-4 gap-3">
            {content.metrics.total_alarms !== undefined && (
              <div className="p-3 bg-gray-50 dark:bg-gray-800 rounded-lg text-center">
                <BarChart3 className="w-5 h-5 mx-auto mb-1 text-blue-500" />
                <div className="text-lg font-bold text-gray-900 dark:text-gray-100">
                  {content.metrics.total_alarms}
                </div>
                <div className="text-xs text-gray-500 dark:text-gray-400">Alarms</div>
              </div>
            )}
            {content.metrics.critical_issues !== undefined && (
              <div className="p-3 bg-gray-50 dark:bg-gray-800 rounded-lg text-center">
                <AlertTriangle className="w-5 h-5 mx-auto mb-1 text-red-500" />
                <div className="text-lg font-bold text-gray-900 dark:text-gray-100">
                  {content.metrics.critical_issues}
                </div>
                <div className="text-xs text-gray-500 dark:text-gray-400">Critical</div>
              </div>
            )}
            {content.metrics.recommendations !== undefined && (
              <div className="p-3 bg-gray-50 dark:bg-gray-800 rounded-lg text-center">
                <CheckCircle className="w-5 h-5 mx-auto mb-1 text-green-500" />
                <div className="text-lg font-bold text-gray-900 dark:text-gray-100">
                  {content.metrics.recommendations}
                </div>
                <div className="text-xs text-gray-500 dark:text-gray-400">Actions</div>
              </div>
            )}
            {content.metrics.duration_minutes !== undefined && (
              <div className="p-3 bg-gray-50 dark:bg-gray-800 rounded-lg text-center">
                <Clock className="w-5 h-5 mx-auto mb-1 text-purple-500" />
                <div className="text-lg font-bold text-gray-900 dark:text-gray-100">
                  {content.metrics.duration_minutes}m
                </div>
                <div className="text-xs text-gray-500 dark:text-gray-400">Duration</div>
              </div>
            )}
          </div>
        )}

        {/* Report Sections */}
        {content.sections && content.sections.length > 0 && (
          <div className="space-y-2">
            {content.sections.map((section, index) => {
              const isExpanded = expandedSections.has(section.title);

              return (
                <div
                  key={index}
                  className="border border-gray-200 dark:border-gray-700 rounded-lg overflow-hidden"
                >
                  <button
                    onClick={() => toggleSection(section.title)}
                    className="w-full flex items-center justify-between p-3 bg-gray-50 dark:bg-gray-800 hover:bg-gray-100 dark:hover:bg-gray-700 transition-colors"
                  >
                    <span className="font-medium text-gray-900 dark:text-gray-100">
                      {section.title}
                    </span>
                    {isExpanded ? (
                      <ChevronUp className="w-4 h-4 text-gray-500" />
                    ) : (
                      <ChevronDown className="w-4 h-4 text-gray-500" />
                    )}
                  </button>

                  {isExpanded && (
                    <div className="p-3 bg-white dark:bg-gray-900">
                      {section.content && (
                        <div className="text-sm text-gray-600 dark:text-gray-400 whitespace-pre-wrap">
                          {section.content}
                        </div>
                      )}

                      {section.subsections && section.subsections.length > 0 && (
                        <div className="mt-3 space-y-3">
                          {section.subsections.map((subsection, subIndex) => (
                            <div key={subIndex}>
                              <h5 className="text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                                {subsection.title}
                              </h5>
                              <div className="text-sm text-gray-600 dark:text-gray-400 pl-3 border-l-2 border-gray-200 dark:border-gray-700">
                                {subsection.content}
                              </div>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </div>
    </CardBase>
  );
};
