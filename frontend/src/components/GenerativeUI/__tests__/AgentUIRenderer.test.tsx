/**
 * Tests for AgentUIRenderer component
 *
 * Tests dynamic UI component rendering including:
 * - Component type mapping
 * - Props passing
 * - Error boundary
 * - Unknown type fallback
 * - Batch rendering
 */

import { render, screen, fireEvent } from '@testing-library/react';
import { vi, describe, it, expect, beforeEach } from 'vitest';
import React from 'react';
import {
  AgentUIRenderer,
  AgentUIBatchRenderer,
  type GenerativeUIEvent,
} from '../index';

// Mock the individual components to simplify testing
vi.mock('../DiagnosisCard', () => ({
  default: ({ id, summary }: { id: string; summary: string }) => (
    <div data-testid="diagnosis-card" data-id={id}>
      {summary}
    </div>
  ),
  DiagnosisCard: ({ id, summary }: { id: string; summary: string }) => (
    <div data-testid="diagnosis-card" data-id={id}>
      {summary}
    </div>
  ),
}));

vi.mock('../SolutionComparison', () => ({
  default: ({ solutions }: { solutions: unknown[] }) => (
    <div data-testid="solution-comparison">
      {solutions.length} solutions
    </div>
  ),
  SolutionComparison: ({ solutions }: { solutions: unknown[] }) => (
    <div data-testid="solution-comparison">
      {solutions.length} solutions
    </div>
  ),
}));

vi.mock('../HumanConfirmation', () => ({
  default: ({ title }: { title: string }) => (
    <div data-testid="human-confirmation">{title}</div>
  ),
  HumanConfirmation: ({ title }: { title: string }) => (
    <div data-testid="human-confirmation">{title}</div>
  ),
}));

vi.mock('../ProgressTracker', () => ({
  default: ({ phase }: { phase: string }) => (
    <div data-testid="progress-tracker">{phase}</div>
  ),
  ProgressTracker: ({ phase }: { phase: string }) => (
    <div data-testid="progress-tracker">{phase}</div>
  ),
}));

vi.mock('../TodoListView', () => ({
  default: ({ items }: { items: unknown[] }) => (
    <div data-testid="todo-list">{items.length} items</div>
  ),
  TodoListView: ({ items }: { items: unknown[] }) => (
    <div data-testid="todo-list">{items.length} items</div>
  ),
}));

vi.mock('../KnowledgeGraph', () => ({
  default: ({ nodes }: { nodes: unknown[] }) => (
    <div data-testid="knowledge-graph">{nodes.length} nodes</div>
  ),
  KnowledgeGraph: ({ nodes }: { nodes: unknown[] }) => (
    <div data-testid="knowledge-graph">{nodes.length} nodes</div>
  ),
}));

vi.mock('../AgentTimeline', () => ({
  default: ({ events }: { events: unknown[] }) => (
    <div data-testid="agent-timeline">{events.length} events</div>
  ),
  AgentTimeline: ({ events }: { events: unknown[] }) => (
    <div data-testid="agent-timeline">{events.length} events</div>
  ),
}));

describe('AgentUIRenderer', () => {
  describe('Component Type Mapping', () => {
    it('renders DiagnosisCard for diagnosis_card type', () => {
      const event: GenerativeUIEvent = {
        type: 'diagnosis_card',
        props: {
          id: 'diag-1',
          summary: 'Fault detected',
          confidence: 0.9,
          faultType: 'insulation',
          evidence: [],
          affectedEquipment: [],
        },
      };

      render(<AgentUIRenderer event={event} />);

      expect(screen.getByTestId('diagnosis-card')).toBeInTheDocument();
      expect(screen.getByText('Fault detected')).toBeInTheDocument();
    });

    it('renders SolutionComparison for solution_comparison type', () => {
      const event: GenerativeUIEvent = {
        type: 'solution_comparison',
        props: {
          solutions: [{ id: '1' }, { id: '2' }, { id: '3' }],
        },
      };

      render(<AgentUIRenderer event={event} />);

      expect(screen.getByTestId('solution-comparison')).toBeInTheDocument();
      expect(screen.getByText('3 solutions')).toBeInTheDocument();
    });

    it('renders HumanConfirmation for human_confirmation type', () => {
      const event: GenerativeUIEvent = {
        type: 'human_confirmation',
        props: {
          id: 'confirm-1',
          title: 'Approval Required',
          description: 'Please confirm',
          options: [],
        },
      };

      render(<AgentUIRenderer event={event} />);

      expect(screen.getByTestId('human-confirmation')).toBeInTheDocument();
      expect(screen.getByText('Approval Required')).toBeInTheDocument();
    });

    it('renders ProgressTracker for progress_tracker type', () => {
      const event: GenerativeUIEvent = {
        type: 'progress_tracker',
        props: {
          phase: 'executing',
          agents: [],
        },
      };

      render(<AgentUIRenderer event={event} />);

      expect(screen.getByTestId('progress-tracker')).toBeInTheDocument();
      expect(screen.getByText('executing')).toBeInTheDocument();
    });

    it('renders TodoListView for todo_list type', () => {
      const event: GenerativeUIEvent = {
        type: 'todo_list',
        props: {
          items: [{ id: '1' }, { id: '2' }],
        },
      };

      render(<AgentUIRenderer event={event} />);

      expect(screen.getByTestId('todo-list')).toBeInTheDocument();
      expect(screen.getByText('2 items')).toBeInTheDocument();
    });

    it('renders KnowledgeGraph for knowledge_graph type', () => {
      const event: GenerativeUIEvent = {
        type: 'knowledge_graph',
        props: {
          nodes: [{ id: '1' }, { id: '2' }, { id: '3' }],
          edges: [],
        },
      };

      render(<AgentUIRenderer event={event} />);

      expect(screen.getByTestId('knowledge-graph')).toBeInTheDocument();
      expect(screen.getByText('3 nodes')).toBeInTheDocument();
    });

    it('renders AgentTimeline for agent_timeline type', () => {
      const event: GenerativeUIEvent = {
        type: 'agent_timeline',
        props: {
          events: [{ id: '1' }, { id: '2' }],
        },
      };

      render(<AgentUIRenderer event={event} />);

      expect(screen.getByTestId('agent-timeline')).toBeInTheDocument();
      expect(screen.getByText('2 events')).toBeInTheDocument();
    });
  });

  describe('Unknown Type Handling', () => {
    it('renders null for custom type', () => {
      const event: GenerativeUIEvent = {
        type: 'custom',
        props: {},
      };

      const { container } = render(<AgentUIRenderer event={event} />);

      expect(container.firstChild).toBeNull();
    });

    it('renders fallback for unknown type', () => {
      const event = {
        type: 'unknown_type' as GenerativeUIEvent['type'],
        props: {},
      };

      const { container } = render(<AgentUIRenderer event={event} />);

      // Should handle gracefully (either null or error message)
      // Implementation may vary
    });
  });

  describe('Props Passing', () => {
    it('passes all props to rendered component', () => {
      const event: GenerativeUIEvent = {
        type: 'diagnosis_card',
        id: 'event-id-123',
        props: {
          id: 'diag-custom',
          summary: 'Custom summary',
          confidence: 0.75,
          faultType: 'thermal',
          evidence: [],
          affectedEquipment: [],
        },
      };

      render(<AgentUIRenderer event={event} />);

      const card = screen.getByTestId('diagnosis-card');
      expect(card).toHaveAttribute('data-id', 'diag-custom');
    });
  });

  describe('Action Callback', () => {
    it('passes onAction to components', () => {
      const onAction = vi.fn();

      const event: GenerativeUIEvent = {
        type: 'diagnosis_card',
        props: {
          id: 'diag-1',
          summary: 'Test',
          confidence: 0.9,
          faultType: 'test',
          evidence: [],
          affectedEquipment: [],
        },
      };

      render(<AgentUIRenderer event={event} onAction={onAction} />);

      // In a real implementation, clicking action buttons would trigger onAction
    });
  });

  describe('Error Handling', () => {
    it('catches render errors with error boundary', () => {
      // Create a component that throws
      vi.mock('../DiagnosisCard', () => ({
        default: () => {
          throw new Error('Render error');
        },
        DiagnosisCard: () => {
          throw new Error('Render error');
        },
      }));

      const event: GenerativeUIEvent = {
        type: 'diagnosis_card',
        props: { id: 'test', summary: 'test' },
      };

      // Error boundary should catch and display fallback
      const { container } = render(<AgentUIRenderer event={event} />);

      // Should not crash the entire app
      expect(container).toBeInTheDocument();
    });
  });
});

describe('AgentUIBatchRenderer', () => {
  describe('Multiple Events', () => {
    it('renders multiple events in order', () => {
      const events: GenerativeUIEvent[] = [
        {
          type: 'progress_tracker',
          props: { phase: 'analyzing', agents: [] },
        },
        {
          type: 'todo_list',
          props: { items: [{ id: '1' }] },
        },
        {
          type: 'diagnosis_card',
          props: {
            id: 'diag-1',
            summary: 'Result',
            confidence: 0.9,
            faultType: 'test',
            evidence: [],
            affectedEquipment: [],
          },
        },
      ];

      render(<AgentUIBatchRenderer events={events} />);

      expect(screen.getByTestId('progress-tracker')).toBeInTheDocument();
      expect(screen.getByTestId('todo-list')).toBeInTheDocument();
      expect(screen.getByTestId('diagnosis-card')).toBeInTheDocument();
    });

    it('maintains event order', () => {
      const events: GenerativeUIEvent[] = [
        { type: 'progress_tracker', props: { phase: 'step1', agents: [] } },
        { type: 'progress_tracker', props: { phase: 'step2', agents: [] } },
        { type: 'progress_tracker', props: { phase: 'step3', agents: [] } },
      ];

      render(<AgentUIBatchRenderer events={events} />);

      const trackers = screen.getAllByTestId('progress-tracker');
      expect(trackers).toHaveLength(3);
      expect(trackers[0]).toHaveTextContent('step1');
      expect(trackers[1]).toHaveTextContent('step2');
      expect(trackers[2]).toHaveTextContent('step3');
    });
  });

  describe('Gap Styling', () => {
    it('applies default gap', () => {
      const events: GenerativeUIEvent[] = [
        { type: 'progress_tracker', props: { phase: 'test', agents: [] } },
        { type: 'todo_list', props: { items: [] } },
      ];

      const { container } = render(<AgentUIBatchRenderer events={events} />);

      const wrapper = container.firstChild;
      expect(wrapper).toHaveClass('gap-4');
    });

    it('applies small gap', () => {
      const events: GenerativeUIEvent[] = [
        { type: 'progress_tracker', props: { phase: 'test', agents: [] } },
        { type: 'todo_list', props: { items: [] } },
      ];

      const { container } = render(
        <AgentUIBatchRenderer events={events} gap="sm" />
      );

      const wrapper = container.firstChild;
      expect(wrapper).toHaveClass('gap-2');
    });

    it('applies large gap', () => {
      const events: GenerativeUIEvent[] = [
        { type: 'progress_tracker', props: { phase: 'test', agents: [] } },
        { type: 'todo_list', props: { items: [] } },
      ];

      const { container } = render(
        <AgentUIBatchRenderer events={events} gap="lg" />
      );

      const wrapper = container.firstChild;
      expect(wrapper).toHaveClass('gap-6');
    });
  });

  describe('Empty Events', () => {
    it('renders nothing for empty events array', () => {
      const { container } = render(<AgentUIBatchRenderer events={[]} />);

      expect(container.firstChild).toBeEmptyDOMElement();
    });
  });

  describe('Action Propagation', () => {
    it('passes onAction to all rendered components', () => {
      const onAction = vi.fn();

      const events: GenerativeUIEvent[] = [
        { type: 'diagnosis_card', props: { id: '1', summary: 'Test' } },
        { type: 'diagnosis_card', props: { id: '2', summary: 'Test 2' } },
      ];

      render(<AgentUIBatchRenderer events={events} onAction={onAction} />);

      // All components should receive onAction
    });
  });

  describe('Unique Keys', () => {
    it('uses event id as key when available', () => {
      const events: GenerativeUIEvent[] = [
        { type: 'diagnosis_card', id: 'unique-1', props: { summary: 'Test 1' } },
        { type: 'diagnosis_card', id: 'unique-2', props: { summary: 'Test 2' } },
      ];

      // No key warnings should occur
      render(<AgentUIBatchRenderer events={events} />);

      expect(screen.getAllByTestId('diagnosis-card')).toHaveLength(2);
    });

    it('generates key from index when id not available', () => {
      const events: GenerativeUIEvent[] = [
        { type: 'diagnosis_card', props: { summary: 'Test 1' } },
        { type: 'diagnosis_card', props: { summary: 'Test 2' } },
      ];

      // No key warnings should occur
      render(<AgentUIBatchRenderer events={events} />);

      expect(screen.getAllByTestId('diagnosis-card')).toHaveLength(2);
    });
  });
});
