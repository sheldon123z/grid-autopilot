/**
 * ConfirmationDialog Component
 *
 * A dialog for secondary confirmation of high-risk operations.
 * Displays risk level, warnings, and requires explicit user confirmation.
 */

import React, { useState } from 'react';
import {
  AlertTriangle,
  AlertCircle,
  Info,
  Shield,
  X,
  Check,
  Clock,
} from 'lucide-react';

export type RiskLevel = 'low' | 'medium' | 'high' | 'critical';

export interface ConfirmationRequest {
  requestId: string;
  operation: string;
  riskLevel: RiskLevel;
  message: string;
  details?: Record<string, unknown>;
  warnings?: string[];
  expiresAt?: string;
}

export interface ConfirmationDialogProps {
  request: ConfirmationRequest;
  onConfirm: (requestId: string) => void;
  onCancel: (requestId: string) => void;
  isOpen: boolean;
}

const riskConfig = {
  low: {
    icon: Info,
    color: 'text-blue-600 dark:text-blue-400',
    bgColor: 'bg-blue-50 dark:bg-blue-900/20',
    borderColor: 'border-blue-200 dark:border-blue-800',
    label: 'Low Risk',
  },
  medium: {
    icon: AlertCircle,
    color: 'text-yellow-600 dark:text-yellow-400',
    bgColor: 'bg-yellow-50 dark:bg-yellow-900/20',
    borderColor: 'border-yellow-200 dark:border-yellow-800',
    label: 'Medium Risk',
  },
  high: {
    icon: AlertTriangle,
    color: 'text-orange-600 dark:text-orange-400',
    bgColor: 'bg-orange-50 dark:bg-orange-900/20',
    borderColor: 'border-orange-200 dark:border-orange-800',
    label: 'High Risk',
  },
  critical: {
    icon: Shield,
    color: 'text-red-600 dark:text-red-400',
    bgColor: 'bg-red-50 dark:bg-red-900/20',
    borderColor: 'border-red-200 dark:border-red-800',
    label: 'Critical Risk',
  },
};

export const ConfirmationDialog: React.FC<ConfirmationDialogProps> = ({
  request,
  onConfirm,
  onCancel,
  isOpen,
}) => {
  const [confirmText, setConfirmText] = useState('');
  const config = riskConfig[request.riskLevel] || riskConfig.medium;
  const RiskIcon = config.icon;

  const requiresTextConfirmation = ['high', 'critical'].includes(request.riskLevel);
  const confirmationPhrase = 'CONFIRM';
  const canConfirm = !requiresTextConfirmation || confirmText === confirmationPhrase;

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center">
      {/* Backdrop */}
      <div
        className="absolute inset-0 bg-black/50"
        onClick={() => onCancel(request.requestId)}
      />

      {/* Dialog */}
      <div className="relative w-full max-w-md mx-4 bg-white dark:bg-gray-900 rounded-lg shadow-xl">
        {/* Header */}
        <div className={`flex items-center gap-3 p-4 ${config.bgColor} rounded-t-lg border-b ${config.borderColor}`}>
          <RiskIcon className={`w-6 h-6 ${config.color}`} />
          <div className="flex-1">
            <h3 className={`font-semibold ${config.color}`}>
              {config.label} Operation
            </h3>
            <p className="text-sm text-gray-600 dark:text-gray-400">
              {request.operation}
            </p>
          </div>
          <button
            onClick={() => onCancel(request.requestId)}
            className="p-1 rounded-full hover:bg-gray-200 dark:hover:bg-gray-700"
          >
            <X className="w-5 h-5 text-gray-500" />
          </button>
        </div>

        {/* Body */}
        <div className="p-4 space-y-4">
          {/* Message */}
          <p className="text-gray-700 dark:text-gray-300">
            {request.message}
          </p>

          {/* Warnings */}
          {request.warnings && request.warnings.length > 0 && (
            <div className={`p-3 rounded-lg ${config.bgColor} border ${config.borderColor}`}>
              <h4 className="text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                Warnings
              </h4>
              <ul className="space-y-1">
                {request.warnings.map((warning, i) => (
                  <li
                    key={i}
                    className={`flex items-start gap-2 text-sm ${config.color}`}
                  >
                    <AlertTriangle className="w-4 h-4 mt-0.5 flex-shrink-0" />
                    {warning}
                  </li>
                ))}
              </ul>
            </div>
          )}

          {/* Details */}
          {request.details && Object.keys(request.details).length > 0 && (
            <div className="p-3 bg-gray-50 dark:bg-gray-800 rounded-lg">
              <h4 className="text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                Operation Details
              </h4>
              <dl className="space-y-1 text-sm">
                {Object.entries(request.details).map(([key, value]) => (
                  <div key={key} className="flex">
                    <dt className="text-gray-500 dark:text-gray-400 min-w-[100px]">
                      {key}:
                    </dt>
                    <dd className="text-gray-700 dark:text-gray-300">
                      {String(value)}
                    </dd>
                  </div>
                ))}
              </dl>
            </div>
          )}

          {/* Expiration */}
          {request.expiresAt && (
            <div className="flex items-center gap-2 text-sm text-gray-500 dark:text-gray-400">
              <Clock className="w-4 h-4" />
              Expires: {new Date(request.expiresAt).toLocaleString()}
            </div>
          )}

          {/* Text Confirmation for High/Critical */}
          {requiresTextConfirmation && (
            <div className="p-3 bg-gray-50 dark:bg-gray-800 rounded-lg">
              <p className="text-sm text-gray-600 dark:text-gray-400 mb-2">
                Type <span className="font-mono font-bold text-red-600">{confirmationPhrase}</span> to confirm this operation:
              </p>
              <input
                type="text"
                value={confirmText}
                onChange={(e) => setConfirmText(e.target.value)}
                placeholder={confirmationPhrase}
                className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-900 text-gray-900 dark:text-gray-100 focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="flex justify-end gap-3 p-4 border-t border-gray-200 dark:border-gray-700">
          <button
            onClick={() => onCancel(request.requestId)}
            className="px-4 py-2 text-sm text-gray-600 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800 rounded-lg"
          >
            Cancel
          </button>
          <button
            onClick={() => onConfirm(request.requestId)}
            disabled={!canConfirm}
            className={`
              flex items-center gap-2 px-4 py-2 text-sm font-medium rounded-lg
              ${canConfirm
                ? 'bg-blue-600 text-white hover:bg-blue-700'
                : 'bg-gray-300 text-gray-500 cursor-not-allowed dark:bg-gray-700 dark:text-gray-400'
              }
            `}
          >
            <Check className="w-4 h-4" />
            Confirm
          </button>
        </div>
      </div>
    </div>
  );
};

export default ConfirmationDialog;
