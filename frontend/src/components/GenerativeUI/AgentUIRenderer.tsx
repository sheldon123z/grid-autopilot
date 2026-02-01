/**
 * AgentUIRenderer - Dynamic UI component renderer
 *
 * Renders agent-generated UI components based on event type.
 * Provides fallback rendering for unknown types and error handling.
 */

import React, { useMemo } from 'react';
import type { GenerativeUIEvent, GenerativeUIType } from './index';
import { UI_COMPONENTS } from './index';

// ============================================
// Types
// ============================================

export interface AgentUIRendererProps {
  /** UI event to render */
  event: GenerativeUIEvent;
  /** Callback for component interactions */
  onAction?: (action: string, payload: Record<string, unknown>) => void;
  /** Custom component overrides */
  componentOverrides?: Partial<Record<GenerativeUIType, React.ComponentType<Record<string, unknown>>>>;
  /** Error boundary fallback */
  errorFallback?: React.ReactNode;
  /** Loading state */
  isLoading?: boolean;
}

// ============================================
// Error Boundary Component
// ============================================

interface ErrorBoundaryProps {
  children: React.ReactNode;
  fallback?: React.ReactNode;
}

interface ErrorBoundaryState {
  hasError: boolean;
  error?: Error;
}

class UIErrorBoundary extends React.Component<ErrorBoundaryProps, ErrorBoundaryState> {
  constructor(props: ErrorBoundaryProps) {
    super(props);
    this.state = { hasError: false };
  }

  static getDerivedStateFromError(error: Error): ErrorBoundaryState {
    return { hasError: true, error };
  }

  render() {
    if (this.state.hasError) {
      return this.props.fallback || (
        <div className="p-4 bg-red-50 border border-red-200 rounded-lg">
          <div className="flex items-center gap-2 text-red-700">
            <span>⚠️</span>
            <span className="font-medium">Failed to render component</span>
          </div>
          <p className="text-sm text-red-600 mt-1">
            {this.state.error?.message || 'Unknown error'}
          </p>
        </div>
      );
    }

    return this.props.children;
  }
}

// ============================================
// Fallback Component
// ============================================

interface FallbackComponentProps {
  event: GenerativeUIEvent;
}

function FallbackComponent({ event }: FallbackComponentProps) {
  return (
    <div className="p-4 bg-gray-50 border border-gray-200 rounded-lg">
      <div className="flex items-center gap-2 text-gray-600">
        <span>📦</span>
        <span className="font-medium">Unknown Component: {event.type}</span>
      </div>
      <div className="mt-2 text-sm">
        <pre className="bg-gray-100 p-2 rounded overflow-x-auto text-xs">
          {JSON.stringify(event.props, null, 2)}
        </pre>
      </div>
    </div>
  );
}

// ============================================
// Loading Component
// ============================================

function LoadingComponent() {
  return (
    <div className="p-4 bg-gray-50 border border-gray-200 rounded-lg animate-pulse">
      <div className="h-4 bg-gray-200 rounded w-1/3 mb-2" />
      <div className="h-3 bg-gray-200 rounded w-2/3 mb-2" />
      <div className="h-3 bg-gray-200 rounded w-1/2" />
    </div>
  );
}

// ============================================
// Props Validation
// ============================================

function validateProps(
  type: GenerativeUIType,
  props: Record<string, unknown>
): { valid: boolean; errors: string[] } {
  const errors: string[] = [];

  // Basic required props per type
  const requiredProps: Partial<Record<GenerativeUIType, string[]>> = {
    diagnosis_card: ['id', 'summary', 'confidence', 'faultType', 'evidence'],
    solution_comparison: ['solutions'],
    knowledge_graph: ['nodes', 'edges'],
    human_confirmation: ['id', 'title', 'options', 'onSelect'],
    progress_tracker: ['phase', 'agentExecutions'],
    todo_list: ['items'],
    agent_timeline: ['events'],
  };

  const required = requiredProps[type] || [];
  for (const prop of required) {
    if (!(prop in props) || props[prop] === undefined) {
      errors.push(`Missing required prop: ${prop}`);
    }
  }

  return { valid: errors.length === 0, errors };
}

// ============================================
// Main Component
// ============================================

export function AgentUIRenderer({
  event,
  onAction,
  componentOverrides = {},
  errorFallback,
  isLoading = false,
}: AgentUIRendererProps) {
  // Get component for this event type
  const Component = useMemo(() => {
    // Check overrides first
    if (componentOverrides[event.type]) {
      return componentOverrides[event.type];
    }

    // Then check registry
    return UI_COMPONENTS[event.type] || null;
  }, [event.type, componentOverrides]);

  // Validate props
  const validation = useMemo(() => validateProps(event.type, event.props), [event.type, event.props]);

  // Show loading state
  if (isLoading) {
    return <LoadingComponent />;
  }

  // Show fallback for unknown types
  if (!Component) {
    return <FallbackComponent event={event} />;
  }

  // Show validation errors in development
  if (!validation.valid && process.env.NODE_ENV === 'development') {
    console.warn(`[AgentUIRenderer] Validation errors for ${event.type}:`, validation.errors);
  }

  // Inject onAction handler if component uses it
  const propsWithAction = {
    ...event.props,
    ...(onAction && {
      onAction: (actionType: string, payload: Record<string, unknown>) => {
        onAction(actionType, { ...payload, componentId: event.id });
      },
    }),
  };

  return (
    <UIErrorBoundary fallback={errorFallback}>
      <div data-ui-type={event.type} data-ui-id={event.id}>
        <Component {...propsWithAction} />
      </div>
    </UIErrorBoundary>
  );
}

// ============================================
// Batch Renderer
// ============================================

export interface AgentUIBatchRendererProps {
  /** List of UI events to render */
  events: GenerativeUIEvent[];
  /** Callback for component interactions */
  onAction?: (action: string, payload: Record<string, unknown>) => void;
  /** Custom component overrides */
  componentOverrides?: Partial<Record<GenerativeUIType, React.ComponentType<Record<string, unknown>>>>;
  /** Gap between components */
  gap?: 'sm' | 'md' | 'lg';
}

export function AgentUIBatchRenderer({
  events,
  onAction,
  componentOverrides,
  gap = 'md',
}: AgentUIBatchRendererProps) {
  const gapClass = {
    sm: 'space-y-2',
    md: 'space-y-4',
    lg: 'space-y-6',
  }[gap];

  return (
    <div className={gapClass}>
      {events.map((event, index) => (
        <AgentUIRenderer
          key={event.id || `ui-${index}`}
          event={event}
          onAction={onAction}
          componentOverrides={componentOverrides}
        />
      ))}
    </div>
  );
}

export default AgentUIRenderer;
