/**
 * Tests for AgentStatusPanel component
 *
 * Tests agent status display including:
 * - Phase indicators
 * - Progress display
 * - Cancel button
 * - Running agents list
 */

import { render, screen, fireEvent } from '@testing-library/react';
import { vi, describe, it, expect, beforeEach } from 'vitest';
import React from 'react';
import { AgentStatusPanel } from '../AgentStatusPanel';
import type { SupervisorPhase, AgentExecInfo, TodoProgress } from '@/stores/agentStore';

// Mock the agentStore
const mockPhase: SupervisorPhase = 'idle';
const mockIsProcessing = false;
const mockTodoProgress: TodoProgress | null = null;
const mockAgentExecutions: Record<string, AgentExecInfo> = {};

vi.mock('@/stores/agentStore', () => ({
  useAgentStore: vi.fn((selector) => {
    const state = {
      phase: mockPhase,
      isProcessing: mockIsProcessing,
      todoProgress: mockTodoProgress,
      agentExecutions: mockAgentExecutions,
    };
    if (typeof selector === 'function') {
      return selector(state);
    }
    return state;
  }),
  selectPhase: (state: { phase: SupervisorPhase }) => state.phase,
  selectIsProcessing: (state: { isProcessing: boolean }) => state.isProcessing,
}));

// Helper to update mock state
function setMockState(overrides: {
  phase?: SupervisorPhase;
  isProcessing?: boolean;
  todoProgress?: TodoProgress | null;
  agentExecutions?: Record<string, AgentExecInfo>;
}) {
  const { useAgentStore } = require('@/stores/agentStore');
  useAgentStore.mockImplementation((selector: (state: unknown) => unknown) => {
    const state = {
      phase: overrides.phase ?? 'idle',
      isProcessing: overrides.isProcessing ?? false,
      todoProgress: overrides.todoProgress ?? null,
      agentExecutions: overrides.agentExecutions ?? {},
    };
    if (typeof selector === 'function') {
      return selector(state);
    }
    return state;
  });
}

describe('AgentStatusPanel', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    setMockState({ phase: 'idle' });
  });

  describe('Visibility', () => {
    it('returns null when phase is idle', () => {
      setMockState({ phase: 'idle' });
      const { container } = render(<AgentStatusPanel />);
      expect(container.firstChild).toBeNull();
    });

    it('renders when phase is not idle', () => {
      setMockState({ phase: 'analyzing' });
      const { container } = render(<AgentStatusPanel />);
      expect(container.firstChild).not.toBeNull();
    });
  });

  describe('Phase Display', () => {
    it('shows analyzing phase', () => {
      setMockState({ phase: 'analyzing' });
      render(<AgentStatusPanel />);
      expect(screen.getByText('Analyzing...')).toBeInTheDocument();
    });

    it('shows dispatching phase', () => {
      setMockState({ phase: 'dispatching' });
      render(<AgentStatusPanel />);
      expect(screen.getByText('Dispatching...')).toBeInTheDocument();
    });

    it('shows executing phase', () => {
      setMockState({ phase: 'executing' });
      render(<AgentStatusPanel />);
      expect(screen.getByText('Executing...')).toBeInTheDocument();
    });

    it('shows waiting_human phase', () => {
      setMockState({ phase: 'waiting_human' });
      render(<AgentStatusPanel />);
      expect(screen.getByText('Awaiting Input')).toBeInTheDocument();
    });

    it('shows aggregating phase', () => {
      setMockState({ phase: 'aggregating' });
      render(<AgentStatusPanel />);
      expect(screen.getByText('Aggregating...')).toBeInTheDocument();
    });

    it('shows completed phase', () => {
      setMockState({ phase: 'completed' });
      render(<AgentStatusPanel />);
      expect(screen.getByText('Completed')).toBeInTheDocument();
    });

    it('shows failed phase', () => {
      setMockState({ phase: 'failed' });
      render(<AgentStatusPanel />);
      expect(screen.getByText('Failed')).toBeInTheDocument();
    });

    it('shows cancelled phase', () => {
      setMockState({ phase: 'cancelled' });
      render(<AgentStatusPanel />);
      expect(screen.getByText('Cancelled')).toBeInTheDocument();
    });
  });

  describe('Phase Icons', () => {
    it('shows analyzing icon', () => {
      setMockState({ phase: 'analyzing' });
      render(<AgentStatusPanel />);
      expect(screen.getByText('🔍')).toBeInTheDocument();
    });

    it('shows executing icon', () => {
      setMockState({ phase: 'executing' });
      render(<AgentStatusPanel />);
      expect(screen.getByText('⚡')).toBeInTheDocument();
    });

    it('shows completed icon', () => {
      setMockState({ phase: 'completed' });
      render(<AgentStatusPanel />);
      expect(screen.getByText('✅')).toBeInTheDocument();
    });
  });

  describe('Todo Progress', () => {
    it('shows todo progress when available', () => {
      setMockState({
        phase: 'executing',
        todoProgress: { completed: 3, total: 5, items: [] },
      });
      render(<AgentStatusPanel />);
      expect(screen.getByText('3')).toBeInTheDocument();
      expect(screen.getByText('/5')).toBeInTheDocument();
    });

    it('does not show progress when total is 0', () => {
      setMockState({
        phase: 'executing',
        todoProgress: { completed: 0, total: 0, items: [] },
      });
      render(<AgentStatusPanel />);
      expect(screen.queryByText('/0')).not.toBeInTheDocument();
    });

    it('shows progress bar in detailed mode', () => {
      setMockState({
        phase: 'executing',
        todoProgress: { completed: 3, total: 5, items: [] },
      });
      const { container } = render(<AgentStatusPanel detailed />);
      const progressBar = container.querySelector('.bg-blue-500');
      expect(progressBar).toBeInTheDocument();
      expect(progressBar?.style.width).toBe('60%');
    });
  });

  describe('Processing Indicator', () => {
    it('shows spinner when processing', () => {
      setMockState({ phase: 'executing', isProcessing: true });
      const { container } = render(<AgentStatusPanel />);
      const spinner = container.querySelector('.animate-spin');
      expect(spinner).toBeInTheDocument();
    });

    it('hides spinner when not processing', () => {
      setMockState({ phase: 'completed', isProcessing: false });
      const { container } = render(<AgentStatusPanel />);
      const spinner = container.querySelector('.animate-spin');
      expect(spinner).not.toBeInTheDocument();
    });
  });

  describe('Cancel Button', () => {
    it('shows cancel button when processing and onCancel provided', () => {
      const onCancel = vi.fn();
      setMockState({ phase: 'executing', isProcessing: true });
      render(<AgentStatusPanel onCancel={onCancel} />);
      expect(screen.getByText('Cancel')).toBeInTheDocument();
    });

    it('does not show cancel button when not processing', () => {
      const onCancel = vi.fn();
      setMockState({ phase: 'completed', isProcessing: false });
      render(<AgentStatusPanel onCancel={onCancel} />);
      expect(screen.queryByText('Cancel')).not.toBeInTheDocument();
    });

    it('does not show cancel button when onCancel not provided', () => {
      setMockState({ phase: 'executing', isProcessing: true });
      render(<AgentStatusPanel />);
      expect(screen.queryByText('Cancel')).not.toBeInTheDocument();
    });

    it('calls onCancel when clicked', () => {
      const onCancel = vi.fn();
      setMockState({ phase: 'executing', isProcessing: true });
      render(<AgentStatusPanel onCancel={onCancel} />);
      fireEvent.click(screen.getByText('Cancel'));
      expect(onCancel).toHaveBeenCalled();
    });
  });

  describe('Running Agents Display', () => {
    it('shows running agents in detailed mode', () => {
      setMockState({
        phase: 'executing',
        agentExecutions: {
          deep_research: {
            agentName: 'deep_research',
            status: 'running',
            startedAt: new Date().toISOString(),
          },
          knowledge: {
            agentName: 'knowledge',
            status: 'completed',
            startedAt: new Date().toISOString(),
          },
        },
      });
      render(<AgentStatusPanel detailed />);
      expect(screen.getByText('deep_research')).toBeInTheDocument();
    });

    it('does not show completed agents', () => {
      setMockState({
        phase: 'executing',
        detailed: true,
        agentExecutions: {
          knowledge: {
            agentName: 'knowledge',
            status: 'completed',
            startedAt: new Date().toISOString(),
          },
        },
      });
      render(<AgentStatusPanel detailed />);
      // knowledge is completed, should not be shown in running list
      const panel = screen.getByText('Executing...').closest('div');
      expect(panel?.textContent).not.toContain('knowledge');
    });
  });

  describe('Styling', () => {
    it('applies custom className', () => {
      setMockState({ phase: 'executing' });
      const { container } = render(<AgentStatusPanel className="custom-class" />);
      expect(container.firstChild).toHaveClass('custom-class');
    });

    it('applies phase-specific background color', () => {
      setMockState({ phase: 'completed' });
      const { container } = render(<AgentStatusPanel />);
      expect(container.firstChild).toHaveClass('bg-green-50');
    });

    it('applies error background for failed phase', () => {
      setMockState({ phase: 'failed' });
      const { container } = render(<AgentStatusPanel />);
      expect(container.firstChild).toHaveClass('bg-red-50');
    });
  });
});
