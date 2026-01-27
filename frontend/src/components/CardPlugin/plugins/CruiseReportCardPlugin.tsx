/**
 * CruiseReportCardPlugin
 *
 * Displays a comprehensive cruise report with summary statistics,
 * findings, and export actions.
 *
 * Design System: Electric Control Room v3.0
 */

import { useState, ComponentType } from 'react';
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
import { CardPluginProps, ReactCardPlugin, CardCategory } from '../types';

/**
 * Cruise report card data interface
 */
export interface CruiseReportData {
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
}

/**
 * CruiseReportCard Component
 */
export function CruiseReportCardComponent({
  cardId,
  data,
  onAction,
}: CardPluginProps<CruiseReportData>) {
  const [expandedSections, setExpandedSections] = useState<Set<string>>(new Set(['summary']));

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
      onAction('export_report', cardId, { report_id: data.report_id, format });
    }
  };

  return (
    <div className="space-y-4">
      {/* Report Header */}
      <div className="flex items-start justify-between">
        <div>
          <h3 className="font-semibold text-grid-text font-display">
            {data.title}
          </h3>
          <div className="flex items-center gap-2 mt-1 text-sm text-grid-muted">
            <FileText className="w-4 h-4" />
            <span className="font-mono">{data.report_id}</span>
            {data.generated_at && (
              <>
                <span className="text-grid-dim">•</span>
                <Clock className="w-4 h-4" />
                <span className="font-mono">{new Date(data.generated_at).toLocaleString()}</span>
              </>
            )}
          </div>
        </div>

        {/* Export Buttons */}
        <div className="flex gap-2">
          <button
            onClick={() => handleExport('pdf')}
            className="flex items-center gap-1 px-2 py-1 text-xs bg-grid-danger/20 text-grid-danger border border-grid-danger/30 rounded hover:bg-grid-danger/30 transition-colors cursor-pointer"
            aria-label="Export as PDF"
          >
            <Download className="w-3 h-3" />
            PDF
          </button>
          <button
            onClick={() => handleExport('markdown')}
            className="flex items-center gap-1 px-2 py-1 text-xs bg-grid-surface text-grid-text border border-grid-border/30 rounded hover:bg-grid-elevated transition-colors cursor-pointer"
            aria-label="Export as Markdown"
          >
            <Copy className="w-3 h-3" />
            MD
          </button>
        </div>
      </div>

      {/* Task Info */}
      {data.task_info && (
        <div className="p-3 bg-grid-accent/10 rounded-lg border border-grid-accent/30 text-sm">
          <div className="flex items-center gap-2 text-grid-accent">
            <span className="font-medium font-display">{data.task_info.title}</span>
            <span className="text-grid-accent/70 font-mono text-xs">
              ({data.task_info.task_type?.replace(/_/g, ' ')})
            </span>
          </div>
        </div>
      )}

      {/* Metrics Summary */}
      {data.metrics && (
        <div className="grid grid-cols-4 gap-3">
          {data.metrics.total_alarms !== undefined && (
            <div className="p-3 bg-grid-surface/50 rounded-lg border border-grid-border/20 text-center">
              <BarChart3 className="w-5 h-5 mx-auto mb-1 text-grid-accent" />
              <div className="text-lg font-bold text-grid-text font-mono">
                {data.metrics.total_alarms}
              </div>
              <div className="text-xs text-grid-muted font-mono">Alarms</div>
            </div>
          )}
          {data.metrics.critical_issues !== undefined && (
            <div className="p-3 bg-grid-surface/50 rounded-lg border border-grid-border/20 text-center">
              <AlertTriangle className="w-5 h-5 mx-auto mb-1 text-grid-danger" />
              <div className="text-lg font-bold text-grid-text font-mono">
                {data.metrics.critical_issues}
              </div>
              <div className="text-xs text-grid-muted font-mono">Critical</div>
            </div>
          )}
          {data.metrics.recommendations !== undefined && (
            <div className="p-3 bg-grid-surface/50 rounded-lg border border-grid-border/20 text-center">
              <CheckCircle className="w-5 h-5 mx-auto mb-1 text-grid-success" />
              <div className="text-lg font-bold text-grid-text font-mono">
                {data.metrics.recommendations}
              </div>
              <div className="text-xs text-grid-muted font-mono">Actions</div>
            </div>
          )}
          {data.metrics.duration_minutes !== undefined && (
            <div className="p-3 bg-grid-surface/50 rounded-lg border border-grid-border/20 text-center">
              <Clock className="w-5 h-5 mx-auto mb-1 text-purple-400" />
              <div className="text-lg font-bold text-grid-text font-mono">
                {data.metrics.duration_minutes}m
              </div>
              <div className="text-xs text-grid-muted font-mono">Duration</div>
            </div>
          )}
        </div>
      )}

      {/* Report Sections */}
      {data.sections && data.sections.length > 0 && (
        <div className="space-y-2">
          {data.sections.map((section, index) => {
            const isExpanded = expandedSections.has(section.title);

            return (
              <div
                key={index}
                className="border border-grid-border/30 rounded-lg overflow-hidden"
              >
                <button
                  onClick={() => toggleSection(section.title)}
                  className="w-full flex items-center justify-between p-3 bg-grid-surface/50 hover:bg-grid-surface transition-colors cursor-pointer"
                  aria-expanded={isExpanded}
                  aria-label={`Toggle ${section.title} section`}
                >
                  <span className="font-medium text-grid-text font-display">
                    {section.title}
                  </span>
                  {isExpanded ? (
                    <ChevronUp className="w-4 h-4 text-grid-muted" />
                  ) : (
                    <ChevronDown className="w-4 h-4 text-grid-muted" />
                  )}
                </button>

                {isExpanded && (
                  <div className="p-3 bg-grid-panel/60">
                    {section.content && (
                      <div className="text-sm text-grid-muted whitespace-pre-wrap font-body">
                        {section.content}
                      </div>
                    )}

                    {section.subsections && section.subsections.length > 0 && (
                      <div className="mt-3 space-y-3">
                        {section.subsections.map((subsection, subIndex) => (
                          <div key={subIndex}>
                            <h5 className="text-sm font-medium text-grid-text mb-1 font-display">
                              {subsection.title}
                            </h5>
                            <div className="text-sm text-grid-muted pl-3 border-l-2 border-grid-border/40 font-body">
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
  );
}

/**
 * Cruise Report Card Plugin Definition
 */
export const cruiseReportCardPlugin: ReactCardPlugin = {
  id: 'cruise_report',
  version: '1.0.0',
  name: 'Cruise Report Card',
  description: 'Displays comprehensive cruise reports with summary statistics, findings, and export actions',
  category: CardCategory.SYSTEM,
  mode: 'react',
  component: CruiseReportCardComponent as ComponentType<CardPluginProps<unknown>>,
};

export default cruiseReportCardPlugin;
