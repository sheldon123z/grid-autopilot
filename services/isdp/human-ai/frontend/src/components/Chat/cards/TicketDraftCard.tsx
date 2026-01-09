/**
 * TicketDraftCard Component
 *
 * Displays a work ticket draft with preview content
 * and actions for editing, generating, and exporting.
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
  high: 'bg-red-100 text-red-700 dark:bg-red-900/30 dark:text-red-300',
  medium: 'bg-yellow-100 text-yellow-700 dark:bg-yellow-900/30 dark:text-yellow-300',
  low: 'bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-300',
};

const statusBadge = {
  draft: 'bg-gray-100 text-gray-700 dark:bg-gray-700 dark:text-gray-300',
  pending: 'bg-blue-100 text-blue-700 dark:bg-blue-900/30 dark:text-blue-300',
  submitted: 'bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-300',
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
            <FileText className="w-5 h-5 text-blue-500" />
            <span className="font-mono text-sm text-gray-500 dark:text-gray-400">
              {content.ticket_id}
            </span>
          </div>
          <div className="flex gap-2">
            {content.priority && (
              <span className={`px-2 py-1 rounded text-xs font-medium ${priorityBadge[content.priority]}`}>
                {content.priority.toUpperCase()}
              </span>
            )}
            {content.status && (
              <span className={`px-2 py-1 rounded text-xs font-medium ${statusBadge[content.status] || statusBadge.draft}`}>
                {content.status.toUpperCase()}
              </span>
            )}
          </div>
        </div>

        {/* Title */}
        <h4 className="font-semibold text-gray-900 dark:text-gray-100">
          {content.title}
        </h4>

        {/* Description */}
        {content.description && (
          <div className="p-3 bg-gray-50 dark:bg-gray-800 rounded-lg">
            <pre className="text-sm text-gray-600 dark:text-gray-400 whitespace-pre-wrap font-sans">
              {content.description}
            </pre>
          </div>
        )}

        {/* Equipment */}
        {content.equipment_ids && content.equipment_ids.length > 0 && (
          <div>
            <h5 className="text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase tracking-wide mb-2">
              Equipment
            </h5>
            <div className="flex flex-wrap gap-2">
              {content.equipment_ids.map((eq, i) => (
                <span
                  key={i}
                  className="flex items-center gap-1 px-2 py-1 bg-blue-100 dark:bg-blue-900/30 text-blue-700 dark:text-blue-300 rounded text-xs"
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
          <div className="p-3 border rounded-lg border-orange-200 dark:border-orange-800 bg-orange-50 dark:bg-orange-900/20">
            <div className="flex items-center gap-2 mb-2">
              <AlertCircle className="w-4 h-4 text-orange-500" />
              <span className="font-medium text-orange-700 dark:text-orange-300">
                Risk: {content.risk_assessment.risk_level?.toUpperCase()}
              </span>
              {content.risk_assessment.risk_score !== undefined && (
                <span className="text-sm text-orange-600 dark:text-orange-400">
                  (Score: {(content.risk_assessment.risk_score * 100).toFixed(0)}%)
                </span>
              )}
            </div>
            {content.risk_assessment.risk_factors && content.risk_assessment.risk_factors.length > 0 && (
              <ul className="text-sm text-orange-600 dark:text-orange-400 list-disc list-inside">
                {content.risk_assessment.risk_factors.map((factor, i) => (
                  <li key={i}>{factor}</li>
                ))}
              </ul>
            )}
          </div>
        )}

        {/* Metadata */}
        <div className="flex items-center gap-4 text-xs text-gray-500 dark:text-gray-400">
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
            <span className="text-blue-500 dark:text-blue-400">
              Linked to: {content.diagnosis_id}
            </span>
          )}
        </div>

        {/* Quick Actions */}
        <div className="flex gap-2 pt-2 border-t border-gray-100 dark:border-gray-800">
          <button
            onClick={() => onAction?.('edit_ticket', { ticket_id: content.ticket_id })}
            className="flex items-center gap-1 px-3 py-1.5 text-sm text-gray-600 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-700 rounded"
          >
            <Edit className="w-4 h-4" />
            Edit
          </button>
          <button
            onClick={() => onAction?.('submit_ticket', { ticket_id: content.ticket_id })}
            className="flex items-center gap-1 px-3 py-1.5 text-sm bg-blue-600 text-white hover:bg-blue-700 rounded"
          >
            <Send className="w-4 h-4" />
            Submit
          </button>
          <button
            onClick={() => onAction?.('export_ticket', { ticket_id: content.ticket_id })}
            className="flex items-center gap-1 px-3 py-1.5 text-sm text-gray-600 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-700 rounded"
          >
            <Download className="w-4 h-4" />
            Export
          </button>
        </div>
      </div>
    </CardBase>
  );
};
