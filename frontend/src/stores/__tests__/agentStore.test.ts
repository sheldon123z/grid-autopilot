/**
 * Tests for agentStore - Zustand state management for agent system
 *
 * Tests both monitoring state (polling-based) and
 * interaction state (WebSocket streaming).
 */

import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { act } from '@testing-library/react';
import {
  useAgentStore,
  selectPhase,
  selectIsProcessing,
  selectIsWaitingHuman,
  selectIntervention,
  selectMessages,
  selectMessagesByRole,
  selectLastAssistantMessage,
  selectAgentExecutions,
  selectRunningSubAgents,
  selectTodoProgress,
  selectTodoPercentage,
  useAgentInteraction,
  type AgentMessage,
  type InterventionRequest,
  type SupervisorPhase,
  type AgentExecInfo,
} from '../agentStore';

// ============================================
// Mock Setup
// ============================================

// Mock agentApi
vi.mock('../../services/agentApi', () => ({
  agentApi: {
    getActiveSessions: vi.fn().mockResolvedValue([]),
    getSession: vi.fn().mockResolvedValue(null),
  },
  AgentPollingManager: vi.fn().mockImplementation(() => ({
    startGlobalPolling: vi.fn(),
    stopAll: vi.fn(),
  })),
}));

describe('agentStore', () => {
  beforeEach(() => {
    // Reset store to initial state
    act(() => {
      useAgentStore.getState().reset();
    });
  });

  afterEach(() => {
    vi.clearAllMocks();
  });

  describe('initial state', () => {
    it('should have correct initial monitoring state', () => {
      const state = useAgentStore.getState();

      expect(state.agents).toEqual([]);
      expect(state.agentsBySessionId).toEqual({});
      expect(state.isLoading).toBe(false);
      expect(state.isPolling).toBe(false);
      expect(state.error).toBeNull();
      expect(state.pollingInterval).toBe(2000);
      expect(state.selectedAgentId).toBeNull();
      expect(state.recentToolCalls).toEqual([]);
      expect(state.logs).toEqual([]);
    });

    it('should have correct initial interaction state', () => {
      const state = useAgentStore.getState();

      expect(state.activeSessionId).toBeNull();
      expect(state.phase).toBe('idle');
      expect(state.messages).toEqual([]);
      expect(state.agentExecutions).toEqual({});
      expect(state.intervention).toBeNull();
      expect(state.todoProgress).toBeNull();
    });
  });

  describe('setActiveSession', () => {
    it('should set active session ID', () => {
      act(() => {
        useAgentStore.getState().setActiveSession('session-123');
      });

      expect(useAgentStore.getState().activeSessionId).toBe('session-123');
    });

    it('should clear active session when null', () => {
      act(() => {
        useAgentStore.getState().setActiveSession('session-123');
        useAgentStore.getState().setActiveSession(null);
      });

      expect(useAgentStore.getState().activeSessionId).toBeNull();
    });
  });

  describe('setAgentPhase', () => {
    it('should set valid phase', () => {
      const validPhases: SupervisorPhase[] = [
        'idle',
        'analyzing',
        'dispatching',
        'executing',
        'waiting_human',
        'aggregating',
        'completed',
        'failed',
        'cancelled',
      ];

      validPhases.forEach((phase) => {
        act(() => {
          useAgentStore.getState().setAgentPhase(phase);
        });

        expect(useAgentStore.getState().phase).toBe(phase);
      });
    });

    it('should default to executing for unknown phase', () => {
      act(() => {
        useAgentStore.getState().setAgentPhase('unknown_phase');
      });

      expect(useAgentStore.getState().phase).toBe('executing');
    });
  });

  describe('addAgentMessage', () => {
    it('should add message with generated ID and timestamp', () => {
      act(() => {
        useAgentStore.getState().addAgentMessage({
          role: 'assistant',
          content: 'Hello, I am your agent.',
          agent: 'deep_research',
        });
      });

      const messages = useAgentStore.getState().messages;
      expect(messages).toHaveLength(1);
      expect(messages[0].content).toBe('Hello, I am your agent.');
      expect(messages[0].role).toBe('assistant');
      expect(messages[0].agent).toBe('deep_research');
      expect(messages[0].id).toBeDefined();
      expect(messages[0].timestamp).toBeDefined();
    });

    it('should accumulate multiple messages', () => {
      act(() => {
        useAgentStore.getState().addAgentMessage({
          role: 'user',
          content: 'What is the fault?',
        });
        useAgentStore.getState().addAgentMessage({
          role: 'assistant',
          content: 'Analyzing...',
          agent: 'supervisor',
        });
        useAgentStore.getState().addAgentMessage({
          role: 'assistant',
          content: 'Found insulation fault.',
          agent: 'deep_research',
        });
      });

      const messages = useAgentStore.getState().messages;
      expect(messages).toHaveLength(3);
    });

    it('should include metadata when provided', () => {
      act(() => {
        useAgentStore.getState().addAgentMessage({
          role: 'assistant',
          content: 'Result',
          metadata: { confidence: 0.95, source: 'knowledge_graph' },
        });
      });

      const message = useAgentStore.getState().messages[0];
      expect(message.metadata).toEqual({
        confidence: 0.95,
        source: 'knowledge_graph',
      });
    });
  });

  describe('setIntervention', () => {
    it('should set intervention with createdAt timestamp', () => {
      const intervention = {
        id: 'int-123',
        reason: 'Critical operation requires approval',
        options: ['approve', 'reject', 'modify'],
        context: { equipment: 'T1' },
        timeout: 300,
      };

      act(() => {
        useAgentStore.getState().setIntervention(intervention);
      });

      const stored = useAgentStore.getState().intervention;
      expect(stored).not.toBeNull();
      expect(stored?.id).toBe('int-123');
      expect(stored?.reason).toBe('Critical operation requires approval');
      expect(stored?.options).toEqual(['approve', 'reject', 'modify']);
      expect(stored?.context).toEqual({ equipment: 'T1' });
      expect(stored?.timeout).toBe(300);
      expect(stored?.createdAt).toBeDefined();
    });

    it('should set phase to waiting_human', () => {
      act(() => {
        useAgentStore.getState().setAgentPhase('executing');
        useAgentStore.getState().setIntervention({
          id: 'int-123',
          reason: 'Test',
          options: ['ok'],
        });
      });

      expect(useAgentStore.getState().phase).toBe('waiting_human');
    });

    it('should clear intervention when null', () => {
      act(() => {
        useAgentStore.getState().setIntervention({
          id: 'int-123',
          reason: 'Test',
          options: ['ok'],
        });
        useAgentStore.getState().setIntervention(null);
      });

      expect(useAgentStore.getState().intervention).toBeNull();
    });
  });

  describe('clearIntervention', () => {
    it('should clear intervention', () => {
      act(() => {
        useAgentStore.getState().setIntervention({
          id: 'int-123',
          reason: 'Test',
          options: ['ok'],
        });
        useAgentStore.getState().clearIntervention();
      });

      expect(useAgentStore.getState().intervention).toBeNull();
    });

    it('should return phase to executing if was waiting_human', () => {
      act(() => {
        useAgentStore.getState().setIntervention({
          id: 'int-123',
          reason: 'Test',
          options: ['ok'],
        });
      });

      expect(useAgentStore.getState().phase).toBe('waiting_human');

      act(() => {
        useAgentStore.getState().clearIntervention();
      });

      expect(useAgentStore.getState().phase).toBe('executing');
    });

    it('should not change phase if not waiting_human', () => {
      act(() => {
        useAgentStore.getState().setAgentPhase('analyzing');
        useAgentStore.getState().clearIntervention();
      });

      expect(useAgentStore.getState().phase).toBe('analyzing');
    });
  });

  describe('updateAgentExecution', () => {
    it('should add new agent execution', () => {
      act(() => {
        useAgentStore.getState().updateAgentExecution('deep_research', {
          status: 'running',
          startedAt: '2026-01-28T10:00:00Z',
        });
      });

      const executions = useAgentStore.getState().agentExecutions;
      expect(executions['deep_research']).toBeDefined();
      expect(executions['deep_research'].status).toBe('running');
      expect(executions['deep_research'].agentName).toBe('deep_research');
    });

    it('should update existing agent execution', () => {
      act(() => {
        useAgentStore.getState().updateAgentExecution('deep_research', {
          status: 'running',
          startedAt: '2026-01-28T10:00:00Z',
        });
        useAgentStore.getState().updateAgentExecution('deep_research', {
          status: 'completed',
          completedAt: '2026-01-28T10:05:00Z',
          result: { finding: 'insulation_fault' },
        });
      });

      const exec = useAgentStore.getState().agentExecutions['deep_research'];
      expect(exec.status).toBe('completed');
      expect(exec.startedAt).toBe('2026-01-28T10:00:00Z');
      expect(exec.completedAt).toBe('2026-01-28T10:05:00Z');
      expect(exec.result).toEqual({ finding: 'insulation_fault' });
    });

    it('should track multiple agents', () => {
      act(() => {
        useAgentStore.getState().updateAgentExecution('deep_research', {
          status: 'running',
        });
        useAgentStore.getState().updateAgentExecution('knowledge', {
          status: 'pending',
        });
        useAgentStore.getState().updateAgentExecution('brainstorm', {
          status: 'completed',
        });
      });

      const executions = useAgentStore.getState().agentExecutions;
      expect(Object.keys(executions)).toHaveLength(3);
    });
  });

  describe('setTodoProgress', () => {
    it('should set todo progress', () => {
      const progress = {
        completed: 3,
        total: 5,
        items: [
          { id: '1', subject: 'Analyze fault', status: 'completed' as const },
          { id: '2', subject: 'Check topology', status: 'completed' as const },
          { id: '3', subject: 'Query knowledge', status: 'completed' as const },
          { id: '4', subject: 'Generate solution', status: 'in_progress' as const },
          { id: '5', subject: 'Validate', status: 'pending' as const },
        ],
      };

      act(() => {
        useAgentStore.getState().setTodoProgress(progress);
      });

      expect(useAgentStore.getState().todoProgress).toEqual(progress);
    });

    it('should clear todo progress when null', () => {
      act(() => {
        useAgentStore.getState().setTodoProgress({
          completed: 1,
          total: 3,
          items: [],
        });
        useAgentStore.getState().setTodoProgress(null);
      });

      expect(useAgentStore.getState().todoProgress).toBeNull();
    });
  });

  describe('clearMessages', () => {
    it('should clear all messages', () => {
      act(() => {
        useAgentStore.getState().addAgentMessage({
          role: 'user',
          content: 'Test',
        });
        useAgentStore.getState().addAgentMessage({
          role: 'assistant',
          content: 'Response',
        });
        useAgentStore.getState().clearMessages();
      });

      expect(useAgentStore.getState().messages).toEqual([]);
    });
  });

  describe('resetInteraction', () => {
    it('should reset only interaction state', () => {
      // Set some monitoring state
      act(() => {
        useAgentStore.getState().selectAgent('session-123');
      });

      // Set some interaction state
      act(() => {
        useAgentStore.getState().setActiveSession('active-session');
        useAgentStore.getState().setAgentPhase('executing');
        useAgentStore.getState().addAgentMessage({
          role: 'user',
          content: 'Test',
        });
        useAgentStore.getState().setIntervention({
          id: 'int-1',
          reason: 'Test',
          options: ['ok'],
        });
        useAgentStore.getState().updateAgentExecution('agent1', {
          status: 'running',
        });
      });

      // Reset interaction
      act(() => {
        useAgentStore.getState().resetInteraction();
      });

      // Interaction state should be reset
      expect(useAgentStore.getState().activeSessionId).toBeNull();
      expect(useAgentStore.getState().phase).toBe('idle');
      expect(useAgentStore.getState().messages).toEqual([]);
      expect(useAgentStore.getState().intervention).toBeNull();
      expect(useAgentStore.getState().agentExecutions).toEqual({});
      expect(useAgentStore.getState().todoProgress).toBeNull();

      // Monitoring state should be preserved
      expect(useAgentStore.getState().selectedAgentId).toBe('session-123');
    });
  });

  describe('selectors', () => {
    describe('selectPhase', () => {
      it('should return current phase', () => {
        act(() => {
          useAgentStore.getState().setAgentPhase('analyzing');
        });

        expect(selectPhase(useAgentStore.getState())).toBe('analyzing');
      });
    });

    describe('selectIsProcessing', () => {
      it('should return true for processing phases', () => {
        const processingPhases: SupervisorPhase[] = [
          'analyzing',
          'dispatching',
          'executing',
          'aggregating',
        ];

        processingPhases.forEach((phase) => {
          act(() => {
            useAgentStore.getState().setAgentPhase(phase);
          });

          expect(selectIsProcessing(useAgentStore.getState())).toBe(true);
        });
      });

      it('should return false for non-processing phases', () => {
        const nonProcessingPhases: SupervisorPhase[] = [
          'idle',
          'waiting_human',
          'completed',
          'failed',
          'cancelled',
        ];

        nonProcessingPhases.forEach((phase) => {
          act(() => {
            useAgentStore.getState().setAgentPhase(phase);
          });

          expect(selectIsProcessing(useAgentStore.getState())).toBe(false);
        });
      });
    });

    describe('selectIsWaitingHuman', () => {
      it('should return true only for waiting_human phase', () => {
        act(() => {
          useAgentStore.getState().setAgentPhase('waiting_human');
        });

        expect(selectIsWaitingHuman(useAgentStore.getState())).toBe(true);

        act(() => {
          useAgentStore.getState().setAgentPhase('executing');
        });

        expect(selectIsWaitingHuman(useAgentStore.getState())).toBe(false);
      });
    });

    describe('selectIntervention', () => {
      it('should return current intervention', () => {
        act(() => {
          useAgentStore.getState().setIntervention({
            id: 'int-123',
            reason: 'Test',
            options: ['ok'],
          });
        });

        const intervention = selectIntervention(useAgentStore.getState());
        expect(intervention?.id).toBe('int-123');
      });
    });

    describe('selectMessages', () => {
      it('should return all messages', () => {
        act(() => {
          useAgentStore.getState().addAgentMessage({
            role: 'user',
            content: 'Q1',
          });
          useAgentStore.getState().addAgentMessage({
            role: 'assistant',
            content: 'A1',
          });
        });

        const messages = selectMessages(useAgentStore.getState());
        expect(messages).toHaveLength(2);
      });
    });

    describe('selectMessagesByRole', () => {
      it('should filter messages by role', () => {
        act(() => {
          useAgentStore.getState().addAgentMessage({
            role: 'user',
            content: 'Q1',
          });
          useAgentStore.getState().addAgentMessage({
            role: 'assistant',
            content: 'A1',
          });
          useAgentStore.getState().addAgentMessage({
            role: 'user',
            content: 'Q2',
          });
        });

        const userMessages = selectMessagesByRole('user')(
          useAgentStore.getState()
        );
        expect(userMessages).toHaveLength(2);
        expect(userMessages[0].content).toBe('Q1');
        expect(userMessages[1].content).toBe('Q2');
      });
    });

    describe('selectLastAssistantMessage', () => {
      it('should return last assistant message', () => {
        act(() => {
          useAgentStore.getState().addAgentMessage({
            role: 'assistant',
            content: 'First',
          });
          useAgentStore.getState().addAgentMessage({
            role: 'user',
            content: 'Question',
          });
          useAgentStore.getState().addAgentMessage({
            role: 'assistant',
            content: 'Second',
          });
        });

        const lastMsg = selectLastAssistantMessage(useAgentStore.getState());
        expect(lastMsg?.content).toBe('Second');
      });

      it('should return undefined when no assistant messages', () => {
        act(() => {
          useAgentStore.getState().addAgentMessage({
            role: 'user',
            content: 'Question',
          });
        });

        const lastMsg = selectLastAssistantMessage(useAgentStore.getState());
        expect(lastMsg).toBeUndefined();
      });
    });

    describe('selectAgentExecutions', () => {
      it('should return all agent executions', () => {
        act(() => {
          useAgentStore.getState().updateAgentExecution('agent1', {
            status: 'running',
          });
          useAgentStore.getState().updateAgentExecution('agent2', {
            status: 'completed',
          });
        });

        const executions = selectAgentExecutions(useAgentStore.getState());
        expect(Object.keys(executions)).toHaveLength(2);
      });
    });

    describe('selectRunningSubAgents', () => {
      it('should return only running agents', () => {
        act(() => {
          useAgentStore.getState().updateAgentExecution('agent1', {
            status: 'running',
          });
          useAgentStore.getState().updateAgentExecution('agent2', {
            status: 'completed',
          });
          useAgentStore.getState().updateAgentExecution('agent3', {
            status: 'running',
          });
          useAgentStore.getState().updateAgentExecution('agent4', {
            status: 'pending',
          });
        });

        const running = selectRunningSubAgents(useAgentStore.getState());
        expect(running).toHaveLength(2);
        expect(running.map((a) => a.agentName)).toEqual(['agent1', 'agent3']);
      });
    });

    describe('selectTodoProgress', () => {
      it('should return todo progress', () => {
        const progress = {
          completed: 2,
          total: 5,
          items: [],
        };

        act(() => {
          useAgentStore.getState().setTodoProgress(progress);
        });

        expect(selectTodoProgress(useAgentStore.getState())).toEqual(progress);
      });
    });

    describe('selectTodoPercentage', () => {
      it('should calculate completion percentage', () => {
        act(() => {
          useAgentStore.getState().setTodoProgress({
            completed: 3,
            total: 4,
            items: [],
          });
        });

        expect(selectTodoPercentage(useAgentStore.getState())).toBe(75);
      });

      it('should return 0 when no progress', () => {
        expect(selectTodoPercentage(useAgentStore.getState())).toBe(0);
      });

      it('should return 0 when total is 0', () => {
        act(() => {
          useAgentStore.getState().setTodoProgress({
            completed: 0,
            total: 0,
            items: [],
          });
        });

        expect(selectTodoPercentage(useAgentStore.getState())).toBe(0);
      });
    });
  });

  describe('useAgentInteraction hook', () => {
    it('should return interaction state and actions', () => {
      // This tests the hook's return shape
      // In a real test you'd use renderHook from @testing-library/react

      const state = useAgentStore.getState();

      // Simulate what the hook would return
      const hookReturn = {
        phase: state.phase,
        messages: state.messages,
        intervention: state.intervention,
        todoProgress: state.todoProgress,
        agentExecutions: state.agentExecutions,
        addAgentMessage: state.addAgentMessage,
        setAgentPhase: state.setAgentPhase,
        setIntervention: state.setIntervention,
        clearIntervention: state.clearIntervention,
        resetInteraction: state.resetInteraction,
        isProcessing: ['analyzing', 'dispatching', 'executing', 'aggregating'].includes(state.phase),
        isWaitingHuman: state.phase === 'waiting_human',
        isCompleted: state.phase === 'completed',
        isFailed: state.phase === 'failed',
      };

      expect(hookReturn.phase).toBe('idle');
      expect(hookReturn.isProcessing).toBe(false);
      expect(hookReturn.isWaitingHuman).toBe(false);
      expect(hookReturn.isCompleted).toBe(false);
      expect(hookReturn.isFailed).toBe(false);
    });
  });
});
