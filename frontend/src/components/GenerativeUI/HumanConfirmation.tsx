/**
 * HumanConfirmation - Human intervention dialog
 *
 * Shows:
 * - AlertDialog structure for intervention requests
 * - Options rendering with descriptions
 * - Custom input for "Other" option
 * - Timeout countdown
 */

import React, { useState, useEffect, useCallback } from 'react';

// ============================================
// Types
// ============================================

export interface ConfirmationOption {
  id: string;
  label: string;
  description?: string;
  isDestructive?: boolean;
  isRecommended?: boolean;
}

export interface HumanConfirmationProps {
  /** Unique ID for this intervention */
  id: string;
  /** Title/reason for the intervention */
  title: string;
  /** Detailed description of what needs confirmation */
  description?: string;
  /** Available options to choose from */
  options: ConfirmationOption[];
  /** Whether to show "Other" option for custom input */
  allowOther?: boolean;
  /** Timeout in seconds (countdown to auto-dismiss) */
  timeout?: number;
  /** Urgency level */
  urgency?: 'low' | 'medium' | 'high' | 'critical';
  /** Context information */
  context?: Record<string, unknown>;
  /** Callback when an option is selected */
  onSelect: (optionId: string, comment?: string) => void;
  /** Callback when dialog is dismissed */
  onDismiss?: () => void;
  /** Callback when timeout is reached */
  onTimeout?: () => void;
  /** Whether the dialog is open */
  isOpen?: boolean;
}

// ============================================
// Constants
// ============================================

const URGENCY_STYLES: Record<NonNullable<HumanConfirmationProps['urgency']>, {
  border: string;
  badge: string;
  icon: string;
}> = {
  low: {
    border: 'border-gray-300',
    badge: 'bg-gray-100 text-gray-700',
    icon: 'ℹ️',
  },
  medium: {
    border: 'border-yellow-300',
    badge: 'bg-yellow-100 text-yellow-700',
    icon: '⚡',
  },
  high: {
    border: 'border-orange-300',
    badge: 'bg-orange-100 text-orange-700',
    icon: '⚠️',
  },
  critical: {
    border: 'border-red-400',
    badge: 'bg-red-100 text-red-700',
    icon: '🚨',
  },
};

// ============================================
// Sub Components
// ============================================

interface CountdownProps {
  seconds: number;
  total: number;
}

function Countdown({ seconds, total }: CountdownProps) {
  const percentage = (seconds / total) * 100;
  const isLow = seconds <= 30;

  return (
    <div className="flex items-center gap-2">
      <div className="flex-1 h-1.5 bg-gray-200 rounded-full overflow-hidden">
        <div
          className={`h-full transition-all duration-1000 ${
            isLow ? 'bg-red-500' : 'bg-blue-500'
          }`}
          style={{ width: `${percentage}%` }}
        />
      </div>
      <span className={`text-xs font-mono ${isLow ? 'text-red-600' : 'text-gray-500'}`}>
        {Math.floor(seconds / 60)}:{(seconds % 60).toString().padStart(2, '0')}
      </span>
    </div>
  );
}

interface OptionButtonProps {
  option: ConfirmationOption;
  isSelected: boolean;
  onSelect: () => void;
}

function OptionButton({ option, isSelected, onSelect }: OptionButtonProps) {
  return (
    <button
      onClick={onSelect}
      className={`
        w-full p-3 rounded-lg border-2 text-left transition-all
        ${isSelected
          ? option.isDestructive
            ? 'border-red-500 bg-red-50'
            : 'border-blue-500 bg-blue-50'
          : 'border-gray-200 hover:border-gray-300 hover:bg-gray-50'
        }
      `}
    >
      <div className="flex items-start justify-between">
        <div>
          <div className="flex items-center gap-2">
            <span className={`font-medium ${option.isDestructive ? 'text-red-700' : 'text-gray-900'}`}>
              {option.label}
            </span>
            {option.isRecommended && (
              <span className="px-1.5 py-0.5 text-xs bg-green-100 text-green-700 rounded">
                Recommended
              </span>
            )}
            {option.isDestructive && (
              <span className="px-1.5 py-0.5 text-xs bg-red-100 text-red-700 rounded">
                Destructive
              </span>
            )}
          </div>
          {option.description && (
            <p className="text-sm text-gray-500 mt-1">{option.description}</p>
          )}
        </div>
        <div
          className={`
            w-5 h-5 rounded-full border-2 flex items-center justify-center flex-shrink-0
            ${isSelected
              ? option.isDestructive
                ? 'border-red-500 bg-red-500'
                : 'border-blue-500 bg-blue-500'
              : 'border-gray-300'
            }
          `}
        >
          {isSelected && <span className="text-white text-xs">✓</span>}
        </div>
      </div>
    </button>
  );
}

// ============================================
// Main Component
// ============================================

export function HumanConfirmation({
  id,
  title,
  description,
  options,
  allowOther = true,
  timeout,
  urgency = 'medium',
  context,
  onSelect,
  onDismiss,
  onTimeout,
  isOpen = true,
}: HumanConfirmationProps) {
  const [selectedOption, setSelectedOption] = useState<string | null>(null);
  const [customInput, setCustomInput] = useState('');
  const [comment, setComment] = useState('');
  const [remainingTime, setRemainingTime] = useState(timeout || 0);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const urgencyStyle = URGENCY_STYLES[urgency];

  // Countdown timer
  useEffect(() => {
    if (!timeout || !isOpen) return;

    setRemainingTime(timeout);

    const timer = setInterval(() => {
      setRemainingTime((prev) => {
        if (prev <= 1) {
          clearInterval(timer);
          onTimeout?.();
          return 0;
        }
        return prev - 1;
      });
    }, 1000);

    return () => clearInterval(timer);
  }, [timeout, isOpen, onTimeout]);

  const handleSubmit = useCallback(() => {
    if (!selectedOption || isSubmitting) return;

    setIsSubmitting(true);

    const optionValue = selectedOption === '__other__' ? customInput : selectedOption;
    onSelect(optionValue, comment || undefined);

    setIsSubmitting(false);
  }, [selectedOption, customInput, comment, isSubmitting, onSelect]);

  const handleKeyDown = useCallback(
    (e: React.KeyboardEvent) => {
      if (e.key === 'Escape' && onDismiss) {
        onDismiss();
      }
      if (e.key === 'Enter' && selectedOption && !isSubmitting) {
        handleSubmit();
      }
    },
    [selectedOption, isSubmitting, handleSubmit, onDismiss]
  );

  if (!isOpen) return null;

  const isOtherSelected = selectedOption === '__other__';
  const canSubmit = selectedOption && (!isOtherSelected || customInput.trim());

  return (
    <div
      className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4"
      onKeyDown={handleKeyDown}
      role="dialog"
      aria-modal="true"
      aria-labelledby={`intervention-title-${id}`}
    >
      <div
        className={`bg-white rounded-lg shadow-xl max-w-lg w-full border-2 ${urgencyStyle.border}`}
        onClick={(e) => e.stopPropagation()}
      >
        {/* Header */}
        <div className="px-6 py-4 border-b border-gray-200">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <span className="text-xl">{urgencyStyle.icon}</span>
              <h2
                id={`intervention-title-${id}`}
                className="text-lg font-semibold text-gray-900"
              >
                Human Decision Required
              </h2>
            </div>
            <span className={`px-2 py-1 text-xs rounded ${urgencyStyle.badge}`}>
              {urgency.toUpperCase()}
            </span>
          </div>
          {timeout && remainingTime > 0 && (
            <div className="mt-3">
              <Countdown seconds={remainingTime} total={timeout} />
            </div>
          )}
        </div>

        {/* Content */}
        <div className="px-6 py-4 space-y-4">
          {/* Title/Reason */}
          <div>
            <h3 className="font-medium text-gray-900">{title}</h3>
            {description && (
              <p className="text-sm text-gray-600 mt-1">{description}</p>
            )}
          </div>

          {/* Context Info */}
          {context && Object.keys(context).length > 0 && (
            <div className="bg-gray-50 rounded-lg p-3">
              <div className="text-xs font-medium text-gray-500 mb-2">Context</div>
              <div className="space-y-1 text-sm">
                {Object.entries(context).slice(0, 5).map(([key, value]) => (
                  <div key={key} className="flex justify-between">
                    <span className="text-gray-500">{key}:</span>
                    <span className="text-gray-700">{String(value)}</span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Options */}
          <div className="space-y-2">
            <div className="text-sm font-medium text-gray-700">Select an option:</div>
            {options.map((option) => (
              <OptionButton
                key={option.id}
                option={option}
                isSelected={selectedOption === option.id}
                onSelect={() => setSelectedOption(option.id)}
              />
            ))}

            {/* Other Option */}
            {allowOther && (
              <button
                onClick={() => setSelectedOption('__other__')}
                className={`
                  w-full p-3 rounded-lg border-2 text-left transition-all
                  ${isOtherSelected
                    ? 'border-blue-500 bg-blue-50'
                    : 'border-gray-200 hover:border-gray-300 hover:bg-gray-50'
                  }
                `}
              >
                <div className="flex items-start justify-between">
                  <div className="flex-1">
                    <span className="font-medium text-gray-900">Other</span>
                    <p className="text-sm text-gray-500 mt-1">
                      Provide a custom response
                    </p>
                    {isOtherSelected && (
                      <input
                        type="text"
                        value={customInput}
                        onChange={(e) => setCustomInput(e.target.value)}
                        placeholder="Enter your response..."
                        className="mt-2 w-full px-3 py-2 border border-gray-300 rounded focus:ring-2 focus:ring-blue-500 focus:border-blue-500 text-sm"
                        autoFocus
                        onClick={(e) => e.stopPropagation()}
                      />
                    )}
                  </div>
                  <div
                    className={`
                      w-5 h-5 rounded-full border-2 flex items-center justify-center flex-shrink-0
                      ${isOtherSelected ? 'border-blue-500 bg-blue-500' : 'border-gray-300'}
                    `}
                  >
                    {isOtherSelected && <span className="text-white text-xs">✓</span>}
                  </div>
                </div>
              </button>
            )}
          </div>

          {/* Optional Comment */}
          {selectedOption && (
            <div>
              <label className="text-sm text-gray-600 block mb-1">
                Add a comment (optional)
              </label>
              <textarea
                value={comment}
                onChange={(e) => setComment(e.target.value)}
                placeholder="Explain your decision..."
                className="w-full px-3 py-2 border border-gray-300 rounded focus:ring-2 focus:ring-blue-500 focus:border-blue-500 text-sm resize-none"
                rows={2}
              />
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="px-6 py-4 border-t border-gray-200 flex justify-end gap-2">
          {onDismiss && (
            <button
              onClick={onDismiss}
              className="px-4 py-2 text-gray-600 hover:bg-gray-100 rounded transition-colors"
            >
              Dismiss
            </button>
          )}
          <button
            onClick={handleSubmit}
            disabled={!canSubmit || isSubmitting}
            className={`
              px-4 py-2 rounded font-medium transition-colors
              ${canSubmit && !isSubmitting
                ? 'bg-blue-600 text-white hover:bg-blue-700'
                : 'bg-gray-200 text-gray-400 cursor-not-allowed'
              }
            `}
          >
            {isSubmitting ? 'Submitting...' : 'Confirm Decision'}
          </button>
        </div>
      </div>
    </div>
  );
}

export default HumanConfirmation;
