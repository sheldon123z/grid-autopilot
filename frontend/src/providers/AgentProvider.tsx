/**
 * AgentProvider - Context provider for agent system integration
 *
 * Provides:
 * - WebSocket connection management
 * - Agent state synchronization
 * - Event handling and dispatch
 * - Intervention management
 */

import React, { createContext, useContext, useEffect, useCallback, useRef } from 'react';
import { useAgentStream, type UseAgentStreamReturn } from '@/hooks/useAgentStream';
import { useAgentIntervention, type UseAgentInterventionReturn } from '@/hooks/useAgentIntervention';
import { useAgentStore } from '@/stores/agentStore';
import type { AgentStreamEvent } from '@/hooks/useAgentStream';

// ============================================
// Types
// ============================================

export interface AgentContextValue {
  // Stream state and actions
  stream: UseAgentStreamReturn;

  // Intervention state and actions
  intervention: UseAgentInterventionReturn;

  // Connection status
  isConnected: boolean;
  isConnecting: boolean;

  // Convenience methods
  sendUserMessage: (message: string, context?: Record<string, unknown>) => void;
  cancelExecution: () => void;
  resetAgent: () => void;
}

export interface AgentProviderProps {
  children: React.ReactNode;
  /** Auto-connect on mount */
  autoConnect?: boolean;
  /** Custom WebSocket URL */
  wsUrl?: string;
  /** Callback when agent completes */
  onComplete?: (result: unknown) => void;
  /** Callback on errors */
  onError?: (error: Error) => void;
  /** Callback for intervention requests */
  onInterventionRequest?: (intervention: { id: string; reason: string }) => void;
}

// ============================================
// Context
// ============================================

const AgentContext = createContext<AgentContextValue | null>(null);

// ============================================
// Provider Component
// ============================================

export function AgentProvider({
  children,
  autoConnect = false,
  wsUrl,
  onComplete,
  onError,
  onInterventionRequest,
}: AgentProviderProps) {
  const callbacksRef = useRef({ onComplete, onError, onInterventionRequest });

  // Update refs when callbacks change
  useEffect(() => {
    callbacksRef.current = { onComplete, onError, onInterventionRequest };
  }, [onComplete, onError, onInterventionRequest]);

  // Store actions
  const {
    setAgentPhase,
    addAgentMessage,
    setIntervention,
    clearIntervention,
    updateAgentExecution,
    setTodoProgress,
    resetInteraction,
  } = useAgentStore();

  // Stream hook
  const stream = useAgentStream({
    autoConnect,
    wsUrl,
  });

  // Intervention hook
  const intervention = useAgentIntervention({
    onTimeout: (interventionId) => {
      // Auto-dismiss timed out intervention
      console.warn(`Intervention ${interventionId} timed out`);
    },
  });

  // Handle incoming events
  const handleEvent = useCallback((event: AgentStreamEvent) => {
    switch (event.type) {
      case 'progress':
        setAgentPhase(event.payload.phase as string);
        break;

      case 'text':
        addAgentMessage({
          role: 'assistant',
          content: event.payload.content as string,
          agent: event.payload.agent as string,
        });
        break;

      case 'tool_call':
        // Track tool calls if needed
        break;

      case 'tool_result':
        // Handle tool results if needed
        break;

      case 'ui':
        // UI events are handled by GenerativeUI components
        break;

      case 'intervention':
        setIntervention({
          id: event.payload.id as string,
          reason: event.payload.reason as string,
          options: event.payload.options as string[],
          context: event.payload.context as Record<string, unknown>,
          timeout: event.payload.timeout as number | undefined,
        });
        callbacksRef.current.onInterventionRequest?.({
          id: event.payload.id as string,
          reason: event.payload.reason as string,
        });
        break;

      case 'intervention_resolved':
        clearIntervention();
        break;

      case 'done':
        setAgentPhase('completed');
        callbacksRef.current.onComplete?.(event.payload.result);
        break;

      case 'error':
        setAgentPhase('failed');
        callbacksRef.current.onError?.(new Error(event.payload.message as string));
        break;

      case 'cancelled':
        setAgentPhase('cancelled');
        break;
    }
  }, [setAgentPhase, addAgentMessage, setIntervention, clearIntervention]);

  // Process stream events
  useEffect(() => {
    const events = stream.events;
    if (events.length === 0) return;

    // Process the latest event
    const latestEvent = events[events.length - 1];
    handleEvent(latestEvent);
  }, [stream.events, handleEvent]);

  // Send user message
  const sendUserMessage = useCallback((message: string, context?: Record<string, unknown>) => {
    // Add to local messages
    addAgentMessage({
      role: 'user',
      content: message,
    });

    // Set phase to analyzing
    setAgentPhase('analyzing');

    // Send via WebSocket
    stream.sendMessage(message, context);
  }, [addAgentMessage, setAgentPhase, stream]);

  // Cancel execution
  const cancelExecution = useCallback(() => {
    stream.cancelStream();
    setAgentPhase('cancelled');
  }, [stream, setAgentPhase]);

  // Reset agent state
  const resetAgent = useCallback(() => {
    stream.clearEvents();
    resetInteraction();
  }, [stream, resetInteraction]);

  // Context value
  const contextValue: AgentContextValue = {
    stream,
    intervention,
    isConnected: stream.connectionState === 'connected',
    isConnecting: stream.connectionState === 'connecting',
    sendUserMessage,
    cancelExecution,
    resetAgent,
  };

  return (
    <AgentContext.Provider value={contextValue}>
      {children}
    </AgentContext.Provider>
  );
}

// ============================================
// Hook
// ============================================

export function useAgent(): AgentContextValue {
  const context = useContext(AgentContext);
  if (!context) {
    throw new Error('useAgent must be used within an AgentProvider');
  }
  return context;
}

// ============================================
// Exports
// ============================================

export default AgentProvider;
