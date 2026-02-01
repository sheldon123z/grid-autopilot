/**
 * AgentModeWrapper - Wrapper component for agent mode integration
 *
 * Provides:
 * - Agent mode toggle
 * - AgentProvider integration
 * - Status panel display
 * - Intervention modal
 */

import React, { useState, useCallback } from 'react';
import { AgentProvider, useAgent } from '@/providers/AgentProvider';
import { AgentStatusPanel } from '@/components/agent/AgentStatusPanel';
import { HumanInterventionModal } from '@/components/agent/HumanInterventionModal';
import { ConnectionStatusIndicator } from '@/components/agent/ConnectionStatusIndicator';

// ============================================
// Types
// ============================================

export interface AgentModeWrapperProps {
  children: React.ReactNode;
  /** Whether agent mode is enabled */
  agentMode: boolean;
  /** Callback to toggle agent mode */
  onToggleAgentMode?: (enabled: boolean) => void;
  /** WebSocket URL for agent connection */
  wsUrl?: string;
  /** Whether to auto-connect when agent mode is enabled */
  autoConnect?: boolean;
}

// ============================================
// Inner Component (with access to agent context)
// ============================================

interface AgentModeContentProps {
  children: React.ReactNode;
  agentMode: boolean;
  onToggleAgentMode?: (enabled: boolean) => void;
}

function AgentModeContent({
  children,
  agentMode,
  onToggleAgentMode,
}: AgentModeContentProps) {
  const agent = useAgent();
  const [showStatus, setShowStatus] = useState(true);

  const handleResolveIntervention = useCallback(
    (optionId: string, comment?: string) => {
      if (agent.intervention.intervention) {
        agent.stream.submitIntervention(
          agent.intervention.intervention.id,
          optionId,
          comment
        );
      }
    },
    [agent]
  );

  const handleCancel = useCallback(() => {
    agent.cancelExecution();
  }, [agent]);

  return (
    <div className="relative h-full flex flex-col">
      {/* Agent Mode Header Bar */}
      {agentMode && (
        <div className="flex items-center justify-between px-3 py-1.5 bg-blue-50 border-b border-blue-100">
          <div className="flex items-center gap-2">
            <span className="text-sm font-medium text-blue-700">
              Agent Mode
            </span>
            <ConnectionStatusIndicator
              status={agent.stream.connectionState}
              onReconnect={agent.stream.connect}
              compact
            />
          </div>
          <div className="flex items-center gap-2">
            {onToggleAgentMode && (
              <button
                onClick={() => onToggleAgentMode(false)}
                className="text-xs text-blue-600 hover:text-blue-800"
              >
                Exit Agent Mode
              </button>
            )}
          </div>
        </div>
      )}

      {/* Status Panel */}
      {agentMode && showStatus && (
        <div className="px-3 py-2">
          <AgentStatusPanel
            onCancel={handleCancel}
            detailed
          />
        </div>
      )}

      {/* Main Content */}
      <div className="flex-1 min-h-0">
        {children}
      </div>

      {/* Intervention Modal */}
      <HumanInterventionModal
        onResolve={handleResolveIntervention}
        allowDismiss={false}
      />
    </div>
  );
}

// ============================================
// Main Component
// ============================================

export function AgentModeWrapper({
  children,
  agentMode,
  onToggleAgentMode,
  wsUrl,
  autoConnect = true,
}: AgentModeWrapperProps) {
  // If agent mode is disabled, just render children
  if (!agentMode) {
    return <>{children}</>;
  }

  // If agent mode is enabled, wrap with AgentProvider
  return (
    <AgentProvider
      autoConnect={autoConnect}
      wsUrl={wsUrl}
      onComplete={(result) => {
        console.log('Agent completed:', result);
      }}
      onError={(error) => {
        console.error('Agent error:', error);
      }}
    >
      <AgentModeContent
        agentMode={agentMode}
        onToggleAgentMode={onToggleAgentMode}
      >
        {children}
      </AgentModeContent>
    </AgentProvider>
  );
}

export default AgentModeWrapper;
