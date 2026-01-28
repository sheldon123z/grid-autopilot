/**
 * DiagnosisCard - Displays fault diagnosis results
 *
 * Shows:
 * - Summary of the diagnosis
 * - Confidence indicator with color coding
 * - Evidence list (expandable)
 * - Equipment highlight on hover
 */

import React, { useState } from 'react';

// ============================================
// Types
// ============================================

export interface Evidence {
  id: string;
  type: 'alarm' | 'measurement' | 'topology' | 'history' | 'rule';
  description: string;
  source: string;
  timestamp?: string;
  weight?: number;
}

export interface AffectedEquipment {
  id: string;
  name: string;
  type: string;
  status: 'fault' | 'warning' | 'suspected' | 'normal';
}

export interface DiagnosisCardProps {
  /** Unique identifier for the diagnosis */
  id: string;
  /** Summary of the diagnosis result */
  summary: string;
  /** Confidence score (0-1) */
  confidence: number;
  /** Type of fault identified */
  faultType: string;
  /** Evidence supporting the diagnosis */
  evidence: Evidence[];
  /** Equipment affected by the fault */
  affectedEquipment?: AffectedEquipment[];
  /** When the diagnosis was made */
  timestamp?: string;
  /** Callback when equipment is hovered */
  onEquipmentHover?: (equipmentId: string | null) => void;
  /** Callback when equipment is clicked */
  onEquipmentClick?: (equipmentId: string) => void;
  /** Whether to show in compact mode */
  compact?: boolean;
}

// ============================================
// Helper Components
// ============================================

/**
 * Confidence indicator with color coding
 */
function ConfidenceIndicator({ confidence }: { confidence: number }) {
  const percentage = Math.round(confidence * 100);

  const getColor = () => {
    if (confidence >= 0.8) return 'bg-green-500';
    if (confidence >= 0.6) return 'bg-yellow-500';
    if (confidence >= 0.4) return 'bg-orange-500';
    return 'bg-red-500';
  };

  const getLabel = () => {
    if (confidence >= 0.8) return 'High Confidence';
    if (confidence >= 0.6) return 'Medium Confidence';
    if (confidence >= 0.4) return 'Low Confidence';
    return 'Very Low Confidence';
  };

  return (
    <div className="flex items-center gap-2">
      <div className="flex-1 h-2 bg-gray-200 rounded-full overflow-hidden">
        <div
          className={`h-full ${getColor()} transition-all duration-300`}
          style={{ width: `${percentage}%` }}
        />
      </div>
      <span className="text-sm font-medium text-gray-600 min-w-[40px]">
        {percentage}%
      </span>
      <span className="text-xs text-gray-500 hidden sm:inline">
        {getLabel()}
      </span>
    </div>
  );
}

/**
 * Evidence type badge
 */
function EvidenceBadge({ type }: { type: Evidence['type'] }) {
  const styles: Record<Evidence['type'], string> = {
    alarm: 'bg-red-100 text-red-700',
    measurement: 'bg-blue-100 text-blue-700',
    topology: 'bg-purple-100 text-purple-700',
    history: 'bg-gray-100 text-gray-700',
    rule: 'bg-green-100 text-green-700',
  };

  const labels: Record<Evidence['type'], string> = {
    alarm: 'Alarm',
    measurement: 'Measurement',
    topology: 'Topology',
    history: 'History',
    rule: 'Rule',
  };

  return (
    <span className={`px-2 py-0.5 text-xs rounded-full ${styles[type]}`}>
      {labels[type]}
    </span>
  );
}

/**
 * Equipment status indicator
 */
function EquipmentStatusDot({ status }: { status: AffectedEquipment['status'] }) {
  const colors: Record<AffectedEquipment['status'], string> = {
    fault: 'bg-red-500',
    warning: 'bg-yellow-500',
    suspected: 'bg-orange-400',
    normal: 'bg-green-500',
  };

  return (
    <span
      className={`inline-block w-2 h-2 rounded-full ${colors[status]}`}
      title={status}
    />
  );
}

// ============================================
// Main Component
// ============================================

export function DiagnosisCard({
  id,
  summary,
  confidence,
  faultType,
  evidence,
  affectedEquipment = [],
  timestamp,
  onEquipmentHover,
  onEquipmentClick,
  compact = false,
}: DiagnosisCardProps) {
  const [isEvidenceExpanded, setIsEvidenceExpanded] = useState(!compact);
  const [isEquipmentExpanded, setIsEquipmentExpanded] = useState(!compact);

  return (
    <div
      className="bg-white border border-gray-200 rounded-lg shadow-sm overflow-hidden"
      data-diagnosis-id={id}
    >
      {/* Header */}
      <div className="px-4 py-3 bg-gray-50 border-b border-gray-200">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <span className="text-lg">🔍</span>
            <h3 className="font-semibold text-gray-900">Fault Diagnosis</h3>
            <span className="px-2 py-0.5 text-xs bg-blue-100 text-blue-700 rounded-full">
              {faultType}
            </span>
          </div>
          {timestamp && (
            <span className="text-xs text-gray-500">
              {new Date(timestamp).toLocaleString()}
            </span>
          )}
        </div>
      </div>

      {/* Summary */}
      <div className="px-4 py-3 border-b border-gray-100">
        <p className="text-gray-700">{summary}</p>
      </div>

      {/* Confidence */}
      <div className="px-4 py-3 border-b border-gray-100">
        <div className="text-sm text-gray-500 mb-1">Diagnosis Confidence</div>
        <ConfidenceIndicator confidence={confidence} />
      </div>

      {/* Evidence Section */}
      <div className="border-b border-gray-100">
        <button
          className="w-full px-4 py-2 flex items-center justify-between text-left hover:bg-gray-50 transition-colors"
          onClick={() => setIsEvidenceExpanded(!isEvidenceExpanded)}
        >
          <span className="text-sm font-medium text-gray-700">
            Evidence ({evidence.length})
          </span>
          <span className="text-gray-400">
            {isEvidenceExpanded ? '▼' : '▶'}
          </span>
        </button>

        {isEvidenceExpanded && (
          <div className="px-4 pb-3 space-y-2">
            {evidence.map((item) => (
              <div
                key={item.id}
                className="p-2 bg-gray-50 rounded text-sm"
              >
                <div className="flex items-center gap-2 mb-1">
                  <EvidenceBadge type={item.type} />
                  <span className="text-gray-500 text-xs">{item.source}</span>
                  {item.weight !== undefined && (
                    <span className="text-gray-400 text-xs ml-auto">
                      Weight: {(item.weight * 100).toFixed(0)}%
                    </span>
                  )}
                </div>
                <p className="text-gray-700">{item.description}</p>
                {item.timestamp && (
                  <span className="text-xs text-gray-400 mt-1 block">
                    {new Date(item.timestamp).toLocaleString()}
                  </span>
                )}
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Affected Equipment Section */}
      {affectedEquipment.length > 0 && (
        <div>
          <button
            className="w-full px-4 py-2 flex items-center justify-between text-left hover:bg-gray-50 transition-colors"
            onClick={() => setIsEquipmentExpanded(!isEquipmentExpanded)}
          >
            <span className="text-sm font-medium text-gray-700">
              Affected Equipment ({affectedEquipment.length})
            </span>
            <span className="text-gray-400">
              {isEquipmentExpanded ? '▼' : '▶'}
            </span>
          </button>

          {isEquipmentExpanded && (
            <div className="px-4 pb-3">
              <div className="space-y-1">
                {affectedEquipment.map((equipment) => (
                  <div
                    key={equipment.id}
                    className="flex items-center gap-2 p-2 rounded hover:bg-gray-50 cursor-pointer transition-colors"
                    onMouseEnter={() => onEquipmentHover?.(equipment.id)}
                    onMouseLeave={() => onEquipmentHover?.(null)}
                    onClick={() => onEquipmentClick?.(equipment.id)}
                  >
                    <EquipmentStatusDot status={equipment.status} />
                    <span className="font-medium text-gray-700">
                      {equipment.name}
                    </span>
                    <span className="text-xs text-gray-500">
                      ({equipment.type})
                    </span>
                    <span className="text-xs text-gray-400 ml-auto capitalize">
                      {equipment.status}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

export default DiagnosisCard;
