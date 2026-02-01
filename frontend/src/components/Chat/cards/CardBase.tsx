/**
 * CardBase Component
 *
 * Base component for all autopilot chat cards providing consistent
 * layout, expand/collapse functionality, and action bar.
 *
 * Design System: Electric Control Room v3.0
 * - Glassmorphism with grid-panel backgrounds
 * - Neon accent colors and glow effects
 * - Smooth transitions and hover states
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
  variant?: 'default' | 'success' | 'warning' | 'error' | 'info' | 'gmcp' | 'isdp' | 'fcds';
}

const variantStyles = {
  default: {
    border: 'border-grid-border/50',
    bg: 'bg-grid-panel/80',
    glow: '',
  },
  success: {
    border: 'border-grid-success/30',
    bg: 'bg-grid-success/10',
    glow: 'shadow-[0_0_20px_rgba(0,255,145,0.1)]',
  },
  warning: {
    border: 'border-grid-warning/30',
    bg: 'bg-grid-warning/10',
    glow: 'shadow-[0_0_20px_rgba(255,200,0,0.1)]',
  },
  error: {
    border: 'border-grid-danger/30',
    bg: 'bg-grid-danger/10',
    glow: 'shadow-[0_0_20px_rgba(255,55,90,0.1)]',
  },
  info: {
    border: 'border-grid-info/30',
    bg: 'bg-grid-info/10',
    glow: 'shadow-[0_0_20px_rgba(100,140,255,0.1)]',
  },
  gmcp: {
    border: 'border-grid-gmcp/30',
    bg: 'bg-grid-gmcp/10',
    glow: 'shadow-[0_0_20px_rgba(0,255,208,0.1)]',
  },
  isdp: {
    border: 'border-grid-isdp/30',
    bg: 'bg-grid-isdp/10',
    glow: 'shadow-[0_0_20px_rgba(167,139,250,0.1)]',
  },
  fcds: {
    border: 'border-grid-fcds/30',
    bg: 'bg-grid-fcds/10',
    glow: 'shadow-[0_0_20px_rgba(255,107,138,0.1)]',
  },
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
  const styles = variantStyles[variant];

  return (
    <article
      id={cardId}
      className={`
        rounded-lg border overflow-hidden backdrop-blur-sm
        transition-all duration-300 ease-out
        ${styles.border} ${styles.bg} ${styles.glow}
        hover:border-grid-border-bright/50
        ${className}
      `}
      aria-labelledby={titleId}
    >
      {/* Header */}
      <header
        className={`
          flex items-center justify-between px-4 py-3
          ${expandable ? 'cursor-pointer hover:bg-grid-surface/50' : ''}
          bg-grid-panel/60 border-b border-grid-border/30
          transition-colors duration-200
        `}
        onClick={handleToggle}
        onKeyDown={handleKeyDown}
        role={expandable ? 'button' : undefined}
        tabIndex={expandable ? 0 : undefined}
        aria-expanded={expandable ? isExpanded : undefined}
        aria-controls={expandable ? contentId : undefined}
      >
        <h3 id={titleId} className="font-medium text-grid-text font-body">
          {title}
        </h3>
        {expandable && (
          <button
            className="
              p-1 rounded
              hover:bg-grid-surface/80
              focus:outline-none focus:ring-2 focus:ring-grid-accent/50
              transition-colors duration-200
            "
            aria-label={isExpanded ? 'Collapse card' : 'Expand card'}
            onClick={(e) => {
              e.stopPropagation();
              handleToggle();
            }}
            tabIndex={-1}
            type="button"
          >
            {isExpanded ? (
              <ChevronUp className="w-4 h-4 text-grid-muted" aria-hidden="true" />
            ) : (
              <ChevronDown className="w-4 h-4 text-grid-muted" aria-hidden="true" />
            )}
          </button>
        )}
      </header>

      {/* Content */}
      {(!expandable || isExpanded) && (
        <div
          id={contentId}
          className="px-4 py-3 border-t border-grid-border/20"
          role="region"
          aria-labelledby={titleId}
        >
          {children}
        </div>
      )}

      {/* Action Bar */}
      {actions.length > 0 && (!expandable || isExpanded) && (
        <footer
          className="
            px-4 py-3 border-t border-grid-border/20
            bg-grid-surface/30 flex gap-2 flex-wrap
          "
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
                px-3 py-1.5 rounded-md text-sm font-medium
                transition-all duration-200 cursor-pointer
                focus:outline-none focus:ring-2 focus:ring-offset-1 focus:ring-offset-grid-panel
                ${action.primary
                  ? 'bg-grid-accent text-grid-bg hover:bg-grid-accent-bright focus:ring-grid-accent shadow-[0_0_10px_rgba(0,240,255,0.3)]'
                  : 'bg-grid-surface text-grid-text border border-grid-border/50 hover:bg-grid-elevated hover:border-grid-border-bright/50 focus:ring-grid-border'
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
