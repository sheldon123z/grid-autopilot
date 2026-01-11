/**
 * useAgentExecution Hook
 *
 * React hook for managing agent execution lifecycle.
 * Handles SSE connection, event parsing, and execution control.
 */

import { useState, useCallback, useRef, useEffect } from 'react';
import type { CardData } from '../components/Chat/cards';

// ============================================
// Types
// ============================================

export type ExecutionStatus =
  | 'idle'
  | 'routing'
  | 'planning'
  | 'executing'
  | 'waiting_confirmation'
  | 'paused'
  | 'completed'
  | 'failed'
  | 'cancelled';

export type EventType =
  | 'status'
  | 'progress'
  | 'tool_call'
  | 'tool_result'
  | 'card'
  | 'message'
  | 'thinking'
  | 'confirmation_required'
  | 'error'
  | 'done';

export interface AgentEvent {
  event_type: EventType;
  timestamp: string;
  execution_id?: string;
  session_id?: string;
  [key: string]: unknown;
}

export interface StatusEvent extends AgentEvent {
  event_type: 'status';
  status: string;
  message: string;
}

export interface ProgressEvent extends AgentEvent {
  event_type: 'progress';
  current_step: number;
  total_steps: number;
  step_title: string;
  percentage: number;
}

export interface ToolCallEvent extends AgentEvent {
  event_type: 'tool_call';
  tool_name: string;
  tool_params: Record<string, unknown>;
  tool_call_id: string;
}

export interface ToolResultEvent extends AgentEvent {
  event_type: 'tool_result';
  tool_call_id: string;
  tool_name: string;
  success: boolean;
  result_summary: string;
  duration_ms: number;
  data?: unknown;
}

export interface CardEvent extends AgentEvent {
  event_type: 'card';
  card_id: string;
  card_type: string;
  title: string;
  content: Record<string, unknown>;
  actions: Array<{
    action_id: string;
    label: string;
    action_type: string;
    payload?: Record<string, unknown>;
    primary?: boolean;
  }>;
}

export interface AgentMessageEvent extends AgentEvent {
  event_type: 'message';
  content: string;
  role: string;
  is_partial: boolean;
}

export interface ThinkingEvent extends AgentEvent {
  event_type: 'thinking';
  thought: string;
  phase: string;
}

export interface ConfirmationRequiredEvent extends AgentEvent {
  event_type: 'confirmation_required';
  confirmation_id: string;
  message: string;
  details: Record<string, unknown>;
  options: Array<{
    id: string;
    label: string;
    style: string;
  }>;
}

export interface ErrorEvent extends AgentEvent {
  event_type: 'error';
  error_code: string;
  error_message: string;
  recoverable: boolean;
  retry_action?: string;
}

export interface DoneEvent extends AgentEvent {
  event_type: 'done';
  success: boolean;
  summary: string;
  cards_count: number;
  execution_time_ms: number;
}

export interface ExecutionProgress {
  currentStep: number;
  totalSteps: number;
  stepTitle: string;
  percentage: number;
}

export interface ToolCall {
  id: string;
  name: string;
  params: Record<string, unknown>;
  status: 'pending' | 'running' | 'success' | 'error';
  result?: {
    success: boolean;
    summary: string;
    durationMs: number;
    data?: unknown;
  };
}

export interface ConfirmationRequest {
  id: string;
  message: string;
  details: Record<string, unknown>;
  options: Array<{
    id: string;
    label: string;
    style: string;
  }>;
}

export interface UseAgentExecutionState {
  status: ExecutionStatus;
  executionId: string | null;
  progress: ExecutionProgress | null;
  toolCalls: ToolCall[];
  cards: CardData[];
  messages: string[];
  thinking: string[];
  confirmation: ConfirmationRequest | null;
  error: { code: string; message: string } | null;
  executionTimeMs: number;
}

export interface UseAgentExecutionActions {
  execute: (sessionId: string, message: string) => Promise<void>;
  pause: () => Promise<void>;
  resume: () => Promise<void>;
  cancel: () => Promise<void>;
  confirm: (confirmationId: string, optionId: string) => Promise<void>;
  reset: () => void;
}

export interface UseAgentExecutionReturn extends UseAgentExecutionState, UseAgentExecutionActions {
  isExecuting: boolean;
  isPaused: boolean;
  isWaitingConfirmation: boolean;
}

// ============================================
// API Helpers
// ============================================

const API_BASE = '/api/v1/agent/executions';

async function postRequest<T>(endpoint: string, body?: Record<string, unknown>): Promise<T> {
  const response = await fetch(`${API_BASE}${endpoint}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: body ? JSON.stringify(body) : undefined,
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({ message: 'Request failed' }));
    throw new Error(error.message || 'Request failed');
  }

  return response.json();
}

// ============================================
// Hook Implementation
// ============================================

export function useAgentExecution(): UseAgentExecutionReturn {
  // State
  const [status, setStatus] = useState<ExecutionStatus>('idle');
  const [executionId, setExecutionId] = useState<string | null>(null);
  const [progress, setProgress] = useState<ExecutionProgress | null>(null);
  const [toolCalls, setToolCalls] = useState<ToolCall[]>([]);
  const [cards, setCards] = useState<CardData[]>([]);
  const [messages, setMessages] = useState<string[]>([]);
  const [thinking, setThinking] = useState<string[]>([]);
  const [confirmation, setConfirmation] = useState<ConfirmationRequest | null>(null);
  const [error, setError] = useState<{ code: string; message: string } | null>(null);
  const [executionTimeMs, setExecutionTimeMs] = useState(0);

  // Refs
  const eventSourceRef = useRef<EventSource | null>(null);
  const abortControllerRef = useRef<AbortController | null>(null);

  // Cleanup function
  const cleanup = useCallback(() => {
    if (eventSourceRef.current) {
      eventSourceRef.current.close();
      eventSourceRef.current = null;
    }
    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
      abortControllerRef.current = null;
    }
  }, []);

  // Cleanup on unmount
  useEffect(() => {
    return cleanup;
  }, [cleanup]);

  // Parse SSE event
  const handleEvent = useCallback((event: MessageEvent<string>) => {
    try {
      const data = JSON.parse(event.data as string) as AgentEvent;
      if (data.execution_id) {
        setExecutionId(data.execution_id);
      }
      const eventType = data.event_type;

      switch (eventType) {
        case 'status': {
          const statusEvent = data as StatusEvent;
          setStatus(statusEvent.status as ExecutionStatus);
          break;
        }

        case 'progress': {
          const progressEvent = data as ProgressEvent;
          setProgress({
            currentStep: progressEvent.current_step,
            totalSteps: progressEvent.total_steps,
            stepTitle: progressEvent.step_title,
            percentage: progressEvent.percentage,
          });
          break;
        }

        case 'tool_call': {
          const toolCallEvent = data as ToolCallEvent;
          setToolCalls((prev) => [
            ...prev,
            {
              id: toolCallEvent.tool_call_id,
              name: toolCallEvent.tool_name,
              params: toolCallEvent.tool_params,
              status: 'running',
            },
          ]);
          break;
        }

        case 'tool_result': {
          const resultEvent = data as ToolResultEvent;
          setToolCalls((prev) =>
            prev.map((tc) =>
              tc.id === resultEvent.tool_call_id
                ? {
                    ...tc,
                    status: resultEvent.success ? 'success' : 'error',
                    result: {
                      success: resultEvent.success,
                      summary: resultEvent.result_summary,
                      durationMs: resultEvent.duration_ms,
                      data: resultEvent.data,
                    },
                  }
                : tc
            )
          );
          break;
        }

        case 'card': {
          const cardEvent = data as CardEvent;
          const cardData: CardData = {
            card_id: cardEvent.card_id,
            card_type: cardEvent.card_type as CardData['card_type'],
            title: cardEvent.title,
            content: cardEvent.content,
            actions: cardEvent.actions.map((a) => ({
              action_id: a.action_id,
              label: a.label,
              action_type: a.action_type,
              payload: a.payload,
              primary: a.primary,
            })),
            expandable: false,
            expanded: false,
          };
          setCards((prev) => [...prev, cardData]);
          break;
        }

        case 'message': {
          const msgEvent = data as AgentMessageEvent;
          if (msgEvent.is_partial) {
            setMessages((prev) => {
              if (prev.length === 0) return [msgEvent.content];
              const newMessages = [...prev];
              newMessages[newMessages.length - 1] += msgEvent.content;
              return newMessages;
            });
          } else {
            setMessages((prev) => [...prev, msgEvent.content]);
          }
          break;
        }

        case 'thinking': {
          const thinkingEvent = data as ThinkingEvent;
          setThinking((prev) => [...prev, thinkingEvent.thought]);
          break;
        }

        case 'confirmation_required': {
          const confirmEvent = data as ConfirmationRequiredEvent;
          setStatus('waiting_confirmation');
          setConfirmation({
            id: confirmEvent.confirmation_id,
            message: confirmEvent.message,
            details: confirmEvent.details,
            options: confirmEvent.options,
          });
          break;
        }

        case 'error': {
          const errorEvent = data as ErrorEvent;
          setError({
            code: errorEvent.error_code,
            message: errorEvent.error_message,
          });
          if (!errorEvent.recoverable) {
            setStatus('failed');
          }
          break;
        }

        case 'done': {
          const doneEvent = data as DoneEvent;
          setStatus(doneEvent.success ? 'completed' : 'failed');
          setExecutionTimeMs(doneEvent.execution_time_ms);
          cleanup();
          break;
        }
      }
    } catch (e) {
      console.error('Failed to parse SSE event:', e);
    }
  }, [cleanup]);

  // Execute agent with SSE streaming
  const execute = useCallback(
    async (sessionId: string, message: string): Promise<void> => {
      // Reset state
      setStatus('routing');
      setExecutionId(null);
      setProgress(null);
      setToolCalls([]);
      setCards([]);
      setMessages([]);
      setThinking([]);
      setConfirmation(null);
      setError(null);
      setExecutionTimeMs(0);

      // Cleanup any existing connection
      cleanup();

      // Create abort controller
      abortControllerRef.current = new AbortController();

      try {
        // Start SSE connection
        const url = new URL(`${window.location.origin}${API_BASE}/execute`);
        url.searchParams.set('session_id', sessionId);
        url.searchParams.set('message', message);

        const eventSource = new EventSource(url.toString());
        eventSourceRef.current = eventSource;

        eventSource.onmessage = handleEvent;

        // Handle specific event types
        eventSource.addEventListener('status', handleEvent);
        eventSource.addEventListener('progress', handleEvent);
        eventSource.addEventListener('tool_call', handleEvent);
        eventSource.addEventListener('tool_result', handleEvent);
        eventSource.addEventListener('card', handleEvent);
        eventSource.addEventListener('message', handleEvent);
        eventSource.addEventListener('thinking', handleEvent);
        eventSource.addEventListener('confirmation_required', handleEvent);
        eventSource.addEventListener('error', (e) => {
          handleEvent(e as MessageEvent);
        });
        eventSource.addEventListener('done', (e) => {
          handleEvent(e as MessageEvent);
          eventSource.close();
        });

        eventSource.onerror = (e) => {
          console.error('SSE connection error:', e);
          setError({
            code: 'CONNECTION_ERROR',
            message: 'Lost connection to server',
          });
          setStatus('failed');
          cleanup();
        };
      } catch (e) {
        const errorMessage = e instanceof Error ? e.message : 'Unknown error';
        setError({
          code: 'EXECUTION_ERROR',
          message: errorMessage,
        });
        setStatus('failed');
      }
    },
    [cleanup, handleEvent]
  );

  // Pause execution
  const pause = useCallback(async (): Promise<void> => {
    if (!executionId) return;

    try {
      await postRequest(`/${executionId}/pause`);
      setStatus('paused');
    } catch (e) {
      const errorMessage = e instanceof Error ? e.message : 'Failed to pause';
      setError({ code: 'PAUSE_ERROR', message: errorMessage });
    }
  }, [executionId]);

  // Resume execution
  const resume = useCallback(async (): Promise<void> => {
    if (!executionId) return;

    try {
      await postRequest(`/${executionId}/resume`);
      setStatus('executing');
    } catch (e) {
      const errorMessage = e instanceof Error ? e.message : 'Failed to resume';
      setError({ code: 'RESUME_ERROR', message: errorMessage });
    }
  }, [executionId]);

  // Cancel execution
  const cancel = useCallback(async (): Promise<void> => {
    if (!executionId) return;

    try {
      await postRequest(`/${executionId}/cancel`);
      setStatus('cancelled');
      cleanup();
    } catch (e) {
      const errorMessage = e instanceof Error ? e.message : 'Failed to cancel';
      setError({ code: 'CANCEL_ERROR', message: errorMessage });
    }
  }, [executionId, cleanup]);

  // Confirm action
  const confirm = useCallback(
    async (confirmationId: string, optionId: string): Promise<void> => {
      if (!executionId) return;

      try {
        await postRequest(`/${executionId}/confirm`, {
          confirmation_id: confirmationId,
          option_id: optionId,
        });
        setConfirmation(null);
        setStatus('executing');
      } catch (e) {
        const errorMessage = e instanceof Error ? e.message : 'Failed to confirm';
        setError({ code: 'CONFIRM_ERROR', message: errorMessage });
      }
    },
    [executionId]
  );

  // Reset state
  const reset = useCallback((): void => {
    cleanup();
    setStatus('idle');
    setExecutionId(null);
    setProgress(null);
    setToolCalls([]);
    setCards([]);
    setMessages([]);
    setThinking([]);
    setConfirmation(null);
    setError(null);
    setExecutionTimeMs(0);
  }, [cleanup]);

  // Computed values
  const isExecuting = status === 'routing' || status === 'planning' || status === 'executing';
  const isPaused = status === 'paused';
  const isWaitingConfirmation = status === 'waiting_confirmation';

  return {
    // State
    status,
    executionId,
    progress,
    toolCalls,
    cards,
    messages,
    thinking,
    confirmation,
    error,
    executionTimeMs,
    // Computed
    isExecuting,
    isPaused,
    isWaitingConfirmation,
    // Actions
    execute,
    pause,
    resume,
    cancel,
    confirm,
    reset,
  };
}

export default useAgentExecution;
