/**
 * Generative UI Components Registry
 *
 * Provides a registry and renderer for agent-generated UI components.
 * Components are dynamically rendered based on type from agent stream events.
 */

import React from 'react';
import DiagnosisCard from './DiagnosisCard';
import SolutionComparison from './SolutionComparison';
import KnowledgeGraph from './KnowledgeGraph';
import HumanConfirmation from './HumanConfirmation';
import ProgressTracker from './ProgressTracker';
import TodoListView from './TodoListView';
import AgentTimeline from './AgentTimeline';

// ============================================
// Component Type Definitions
// ============================================

export type GenerativeUIType =
  | 'diagnosis_card'
  | 'solution_comparison'
  | 'knowledge_graph'
  | 'human_confirmation'
  | 'progress_tracker'
  | 'todo_list'
  | 'agent_timeline'
  | 'custom';

export interface GenerativeUIEvent {
  type: GenerativeUIType;
  props: Record<string, unknown>;
  id?: string;
}

// ============================================
// Component Registry
// ============================================

/**
 * Registry mapping UI types to React components.
 * Uses 'unknown' cast to allow flexible props while maintaining type safety in AgentUIRenderer.
 */
export const UI_COMPONENTS: Record<
  GenerativeUIType,
  React.ComponentType<Record<string, unknown>>
> = {
  diagnosis_card: DiagnosisCard as unknown as React.ComponentType<Record<string, unknown>>,
  solution_comparison: SolutionComparison as unknown as React.ComponentType<Record<string, unknown>>,
  knowledge_graph: KnowledgeGraph as unknown as React.ComponentType<Record<string, unknown>>,
  human_confirmation: HumanConfirmation as unknown as React.ComponentType<Record<string, unknown>>,
  progress_tracker: ProgressTracker as unknown as React.ComponentType<Record<string, unknown>>,
  todo_list: TodoListView as unknown as React.ComponentType<Record<string, unknown>>,
  agent_timeline: AgentTimeline as unknown as React.ComponentType<Record<string, unknown>>,
  custom: (() => null) as unknown as React.ComponentType<Record<string, unknown>>,
};

// ============================================
// Component Exports
// ============================================

export { DiagnosisCard } from './DiagnosisCard';
export { SolutionComparison } from './SolutionComparison';
export { KnowledgeGraph } from './KnowledgeGraph';
export { HumanConfirmation } from './HumanConfirmation';
export { ProgressTracker } from './ProgressTracker';
export { TodoListView } from './TodoListView';
export { AgentTimeline } from './AgentTimeline';
export { AgentUIRenderer, AgentUIBatchRenderer } from './AgentUIRenderer';

// Re-export types
export type { DiagnosisCardProps } from './DiagnosisCard';
export type { SolutionComparisonProps, Solution } from './SolutionComparison';
export type { KnowledgeGraphProps, GraphNode, GraphEdge } from './KnowledgeGraph';
export type { HumanConfirmationProps } from './HumanConfirmation';
export type { ProgressTrackerProps } from './ProgressTracker';
export type { TodoListViewProps, TodoItemDisplay } from './TodoListView';
export type { AgentTimelineProps, TimelineEvent } from './AgentTimeline';
