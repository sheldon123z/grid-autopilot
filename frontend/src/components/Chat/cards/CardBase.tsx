/**
 * CardBase Component
 *
 * Base component for all autopilot chat cards providing consistent
 * layout, expand/collapse functionality, and action bar.
 */

import React, { useState } from 'react';
import { ChevronDown, ChevronUp } from 'lucide-react';
import type { CardAction } from './index';

export interface CardBaseProps {
  /** Card ID */
  cardId: string;
  /** Card title */
  title: string;
  /** Whether the card can be expanded */
  expandable?: boolean;
  /** Initial expanded state */
  defaultExpanded?: boolean;
  /** Card actions */
  actions?: CardAction[];
  /** Action callback */
  onAction?: (actionId: string, payload?: Record<string, unknown>) => void;
  /** Card content */
  children: React.ReactNode;
  /** Additional CSS classes */
  className?: string;
  /** Card variant for styling */
  variant?: 'default' | 'success' | 'warning' | 'error' | 'info';
}

const variantStyles = {
  default: 'border-gray-200 dark:border-gray-700',
  success: 'border-green-200 dark:border-green-800 bg-green-50 dark:bg-green-900/20',
  warning: 'border-yellow-200 dark:border-yellow-800 bg-yellow-50 dark:bg-yellow-900/20',
  error: 'border-red-200 dark:border-red-800 bg-red-50 dark:bg-red-900/20',
  info: 'border-blue-200 dark:border-blue-800 bg-blue-50 dark:bg-blue-900/20',
};

export const CardBase: React.FC<CardBaseProps> = ({
  cardId,
  title,
  expandable = true,
  defaultExpanded = false,
  actions = [],
  onAction,
  children,
  className = '',
  variant = 'default',
}) => {
  const [isExpanded, setIsExpanded] = useState(defaultExpanded);

  const handleToggle = () => {
    if (expandable) {
      setIsExpanded(!isExpanded);
    }
  };

  const handleAction = (action: CardAction) => {
    if (onAction) {
      onAction(action.action_id, action.payload);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (expandable && (e.key === 'Enter' || e.key === ' ')) {
      e.preventDefault();
      handleToggle();
    }
  };

  const titleId = `${cardId}-title`;
  const contentId = `${cardId}-content`;

  return (
    <article
      id={cardId}
      className={`
        rounded-lg border shadow-sm overflow-hidden
        ${variantStyles[variant]}
        ${className}
      `}
      aria-labelledby={titleId}
    >
      {/* Header */}
      <header
        className={`
          flex items-center justify-between px-4 py-3
          ${expandable ? 'cursor-pointer hover:bg-gray-50 dark:hover:bg-gray-800' : ''}
          bg-white dark:bg-gray-900
        `}
        onClick={handleToggle}
        onKeyDown={handleKeyDown}
        role={expandable ? 'button' : undefined}
        tabIndex={expandable ? 0 : undefined}
        aria-expanded={expandable ? isExpanded : undefined}
        aria-controls={expandable ? contentId : undefined}
      >
        <h3 id={titleId} className="font-medium text-gray-900 dark:text-gray-100">
          {title}
        </h3>
        {expandable && (
          <button
            className="p-1 rounded hover:bg-gray-100 dark:hover:bg-gray-700 focus:outline-none focus:ring-2 focus:ring-blue-500/50"
            aria-label={isExpanded ? 'Collapse card' : 'Expand card'}
            onClick={(e) => {
              e.stopPropagation();
              handleToggle();
            }}
            tabIndex={-1}
            type="button"
          >
            {isExpanded ? (
              <ChevronUp className="w-4 h-4 text-gray-500" aria-hidden="true" />
            ) : (
              <ChevronDown className="w-4 h-4 text-gray-500" aria-hidden="true" />
            )}
          </button>
        )}
      </header>

      {/* Content */}
      {(!expandable || isExpanded) && (
        <div
          id={contentId}
          className="px-4 py-3 border-t border-gray-100 dark:border-gray-800"
          role="region"
          aria-labelledby={titleId}
        >
          {children}
        </div>
      )}

      {/* Action Bar */}
      {actions.length > 0 && (!expandable || isExpanded) && (
        <footer
          className="px-4 py-3 border-t border-gray-100 dark:border-gray-800 bg-gray-50 dark:bg-gray-800/50 flex gap-2 flex-wrap"
          role="toolbar"
          aria-label="Card actions"
        >
          {actions.map((action) => (
            <button
              key={action.action_id}
              onClick={(e) => {
                e.stopPropagation();
                handleAction(action);
              }}
              className={`
                px-3 py-1.5 rounded-md text-sm font-medium transition-colors
                focus:outline-none focus:ring-2 focus:ring-offset-1
                ${action.primary
                  ? 'bg-blue-600 text-white hover:bg-blue-700 focus:ring-blue-500'
                  : 'bg-white dark:bg-gray-700 text-gray-700 dark:text-gray-200 border border-gray-300 dark:border-gray-600 hover:bg-gray-50 dark:hover:bg-gray-600 focus:ring-gray-400'
                }
              `}
              aria-label={action.label}
              type="button"
            >
              {action.label}
            </button>
          ))}
        </footer>
      )}
    </article>
  );
};
