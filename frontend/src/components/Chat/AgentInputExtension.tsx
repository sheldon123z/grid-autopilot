/**
 * AgentInputExtension - Extension for ChatInput with agent mode toggle
 *
 * Provides:
 * - Agent mode toggle button
 * - Mode-specific placeholder text
 * - Keyboard shortcut for mode toggle
 */

import React, { useCallback, useEffect } from 'react';
import { Bot, MessageSquare } from 'lucide-react';

// ============================================
// Types
// ============================================

export interface AgentInputExtensionProps {
  /** Whether agent mode is active */
  agentMode: boolean;
  /** Callback to toggle agent mode */
  onToggleAgentMode: (enabled: boolean) => void;
  /** Whether the toggle is disabled (e.g., while processing) */
  disabled?: boolean;
  /** Language */
  isZh?: boolean;
}

// ============================================
// Main Component
// ============================================

export function AgentInputExtension({
  agentMode,
  onToggleAgentMode,
  disabled = false,
  isZh = false,
}: AgentInputExtensionProps) {
  // Keyboard shortcut: Ctrl/Cmd + Shift + A to toggle
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.shiftKey && e.key === 'A') {
        e.preventDefault();
        if (!disabled) {
          onToggleAgentMode(!agentMode);
        }
      }
    };

    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [agentMode, disabled, onToggleAgentMode]);

  const tooltipText = agentMode
    ? isZh
      ? '切换到普通模式 (Ctrl+Shift+A)'
      : 'Switch to Regular Mode (Ctrl+Shift+A)'
    : isZh
      ? '切换到智能体模式 (Ctrl+Shift+A)'
      : 'Switch to Agent Mode (Ctrl+Shift+A)';

  return (
    <button
      onClick={() => onToggleAgentMode(!agentMode)}
      disabled={disabled}
      className={`
        p-2 rounded-lg transition-colors
        ${agentMode
          ? 'bg-blue-100 text-blue-700 hover:bg-blue-200'
          : 'bg-gray-100 text-gray-500 hover:bg-gray-200'
        }
        ${disabled ? 'opacity-50 cursor-not-allowed' : 'cursor-pointer'}
      `}
      title={tooltipText}
      aria-label={tooltipText}
      aria-pressed={agentMode}
    >
      {agentMode ? (
        <Bot className="w-5 h-5" />
      ) : (
        <MessageSquare className="w-5 h-5" />
      )}
    </button>
  );
}

// ============================================
// Placeholder Text Helper
// ============================================

export function getAgentModePlaceholder(agentMode: boolean, isZh: boolean): string {
  if (agentMode) {
    return isZh
      ? '描述您需要AI智能体帮助完成的任务...'
      : 'Describe the task you need the AI agent to help with...';
  }
  return isZh
    ? '输入消息...'
    : 'Type a message...';
}

export default AgentInputExtension;
