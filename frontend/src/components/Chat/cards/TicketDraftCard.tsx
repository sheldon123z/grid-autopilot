/**
 * TicketDraftCard Component
 *
 * Displays a work ticket draft with preview content
 * and actions for editing, generating, and exporting.
 *
 * Design System: Electric Control Room v3.0
 */

import React from 'react';
import {
  FileText,
  AlertCircle,
  Edit,
  Send,
  Download,
  Clock,
  User,
  Tag,
} from 'lucide-react';
import { CardBase } from './CardBase';
import type { CardData } from './index';

export interface TicketDraftCardProps {
  data: CardData;
  onAction?: (actionId: string, payload?: Record<string, unknown>) => void;
}

const priorityBadge = {
  high: 'text-grid-danger bg-grid-danger/20 border border-grid-danger/30',
  medium: 'text-grid-warning bg-grid-warning/20 border border-grid-warning/30',
  low: 'text-grid-success bg-grid-success/20 border border-grid-success/30',
};

const statusBadge = {
  draft: 'text-grid-muted bg-grid-surface border border-grid-border/30',
  pending: 'text-grid-accent bg-grid-accent/20 border border-grid-accent/30',
  submitted: 'text-grid-success bg-grid-success/20 border border-grid-success/30',
};

export const TicketDraftCard: React.FC<TicketDraftCardProps> = ({ data, onAction }) => {
  const content = data.content as {
    ticket_id?: string;
    title?: string;
    description?: string;
    priority?: 'high' | 'medium' | 'low';
    status?: 'draft' | 'pending' | 'submitted';
    equipment_ids?: string[];
    created_at?: string;
    source?: string;
    diagnosis_id?: string;
    risk_assessment?: {
      risk_level?: string;
      risk_score?: number;
      risk_factors?: string[];
    };
  };

  return (
    <CardBase
      cardId={data.card_id}
      title={data.title}
      expandable={data.expandable}
      defaultExpanded={data.expanded}
      actions={data.actions}
      onAction={onAction}
    >
      <div className="space-y-4">
        {/* Header with ID and Status */}
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <FileText className="w-5 h-5 text-grid-accent" />
            <span className="font-mono text-sm text-grid-muted">
              {content.ticket_id}
            </span>
          </div>
          <div className="flex gap-2">
            {content.priority && (
              <span className={`px-2 py-1 rounded text-xs font-mono ${priorityBadge[content.priority]}`}>
                {content.priority.toUpperCase()}
              </span>
            )}
            {content.status && (
              <span className={`px-2 py-1 rounded text-xs font-mono ${statusBadge[content.status] || statusBadge.draft}`}>
                {content.status.toUpperCase()}
              </span>
            )}
          </div>
        </div>

        {/* Title */}
        <h4 className="font-semibold text-grid-text">
          {content.title}
        </h4>

        {/* Description */}
        {content.description && (
          <div className="p-3 bg-grid-surface/50 rounded-lg border border-grid-border/30">
            <pre className="text-sm text-grid-muted whitespace-pre-wrap font-body">
              {content.description}
            </pre>
          </div>
        )}

        {/* Equipment */}
        {content.equipment_ids && content.equipment_ids.length > 0 && (
          <div>
            <h5 className="text-xs font-mono text-grid-muted uppercase tracking-wider mb-2">
              Equipment
            </h5>
            <div className="flex flex-wrap gap-2">
              {content.equipment_ids.map((eq, i) => (
                <span
                  key={i}
                  className="flex items-center gap-1 px-2 py-1 bg-grid-accent/20 text-grid-accent border border-grid-accent/30 rounded text-xs font-mono"
                >
                  <Tag className="w-3 h-3" />
                  {eq}
                </span>
              ))}
            </div>
          </div>
        )}

        {/* Risk Assessment */}
        {content.risk_assessment && (
          <div className="p-3 border rounded-lg border-grid-warning/40 bg-grid-warning/10">
            <div className="flex items-center gap-2 mb-2">
              <AlertCircle className="w-4 h-4 text-grid-warning" />
              <span className="font-medium text-grid-warning">
                Risk: {content.risk_assessment.risk_level?.toUpperCase()}
              </span>
              {content.risk_assessment.risk_score !== undefined && (
                <span className="text-sm text-grid-warning/80 font-mono">
                  (Score: {(content.risk_assessment.risk_score * 100).toFixed(0)}%)
                </span>
              )}
            </div>
            {content.risk_assessment.risk_factors && content.risk_assessment.risk_factors.length > 0 && (
              <ul className="text-sm text-grid-warning/80 list-disc list-inside space-y-1">
                {content.risk_assessment.risk_factors.map((factor, i) => (
                  <li key={i}>{factor}</li>
                ))}
              </ul>
            )}
          </div>
        )}

        {/* Metadata */}
        <div className="flex items-center gap-4 text-xs text-grid-muted font-mono">
          {content.created_at && (
            <span className="flex items-center gap-1">
              <Clock className="w-3 h-3" />
              {new Date(content.created_at).toLocaleString()}
            </span>
          )}
          {content.source && (
            <span className="flex items-center gap-1">
              <User className="w-3 h-3" />
              Source: {content.source}
            </span>
          )}
          {content.diagnosis_id && (
            <span className="text-grid-accent">
              Linked to: {content.diagnosis_id}
            </span>
          )}
        </div>

        {/* Quick Actions */}
        <div className="flex gap-2 pt-2 border-t border-grid-border/20">
          <button
            onClick={() => onAction?.('edit_ticket', { ticket_id: content.ticket_id })}
            className="flex items-center gap-1 px-3 py-1.5 text-sm text-grid-text hover:bg-grid-surface rounded transition-colors cursor-pointer"
          >
            <Edit className="w-4 h-4" />
            Edit
          </button>
          <button
            onClick={() => onAction?.('submit_ticket', { ticket_id: content.ticket_id })}
            className="flex items-center gap-1 px-3 py-1.5 text-sm bg-grid-accent text-grid-bg hover:bg-grid-accent-bright rounded transition-colors cursor-pointer shadow-[0_0_10px_rgba(0,240,255,0.3)]"
          >
            <Send className="w-4 h-4" />
            Submit
          </button>
          <button
            onClick={() => onAction?.('export_ticket', { ticket_id: content.ticket_id })}
            className="flex items-center gap-1 px-3 py-1.5 text-sm text-grid-text hover:bg-grid-surface rounded transition-colors cursor-pointer"
          >
            <Download className="w-4 h-4" />
            Export
          </button>
        </div>
      </div>
    </CardBase>
  );
};
