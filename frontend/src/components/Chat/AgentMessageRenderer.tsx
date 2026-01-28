/**
 * AgentMessageRenderer - Renders agent messages with Generative UI support
 *
 * Extends the standard message rendering to support:
 * - Generative UI components
 * - Agent metadata display
 * - Tool call visualization
 */

import React, { useMemo } from 'react';
import {
  AgentUIRenderer,
  AgentUIBatchRenderer,
  type GenerativeUIEvent,
} from '@/components/GenerativeUI';
import type { AgentMessage } from '@/stores/agentStore';

// ============================================
// Types
// ============================================

export interface AgentMessageRendererProps {
  /** The message to render */
  message: AgentMessage;
  /** Whether to show detailed metadata */
  showMetadata?: boolean;
  /** Callback when UI action is triggered */
  onUIAction?: (action: string, payload: Record<string, unknown>) => void;
}

export interface ToolCallDisplayProps {
  name: string;
  arguments?: Record<string, unknown>;
  result?: unknown;
  isExpanded?: boolean;
  onToggleExpand?: () => void;
}

// ============================================
// Tool Call Display
// ============================================

export function ToolCallDisplay({
  name,
  arguments: args,
  result,
  isExpanded = false,
  onToggleExpand,
}: ToolCallDisplayProps) {
  return (
    <div className="border border-gray-200 rounded-lg overflow-hidden text-sm">
      {/* Header */}
      <button
        onClick={onToggleExpand}
        className="w-full px-3 py-2 bg-gray-50 flex items-center justify-between hover:bg-gray-100 transition-colors"
      >
        <div className="flex items-center gap-2">
          <span className="text-purple-600">🔧</span>
          <span className="font-medium text-gray-700">{name}</span>
        </div>
        <span className="text-gray-400 text-xs">
          {isExpanded ? '▼' : '▶'}
        </span>
      </button>

      {/* Expanded Content */}
      {isExpanded && (
        <div className="px-3 py-2 space-y-2 border-t border-gray-200">
          {args && Object.keys(args).length > 0 && (
            <div>
              <div className="text-xs text-gray-500 mb-1">Arguments:</div>
              <pre className="bg-gray-100 p-2 rounded text-xs overflow-x-auto">
                {JSON.stringify(args, null, 2)}
              </pre>
            </div>
          )}
          {result !== undefined && (
            <div>
              <div className="text-xs text-gray-500 mb-1">Result:</div>
              <pre className="bg-green-50 p-2 rounded text-xs overflow-x-auto">
                {typeof result === 'object'
                  ? JSON.stringify(result, null, 2)
                  : String(result)}
              </pre>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

// ============================================
// Main Component
// ============================================

export function AgentMessageRenderer({
  message,
  showMetadata = false,
  onUIAction,
}: AgentMessageRendererProps) {
  // Extract UI events from metadata if present
  const uiEvents = useMemo<GenerativeUIEvent[]>(() => {
    if (!message.metadata?.ui_events) return [];
    return message.metadata.ui_events as GenerativeUIEvent[];
  }, [message.metadata]);

  // Extract tool calls from metadata if present
  const toolCalls = useMemo(() => {
    if (!message.metadata?.tool_calls) return [];
    return message.metadata.tool_calls as Array<{
      name: string;
      arguments?: Record<string, unknown>;
      result?: unknown;
    }>;
  }, [message.metadata]);

  const [expandedTools, setExpandedTools] = React.useState<Set<number>>(new Set());

  const toggleToolExpand = (index: number) => {
    setExpandedTools((prev) => {
      const next = new Set(prev);
      if (next.has(index)) {
        next.delete(index);
      } else {
        next.add(index);
      }
      return next;
    });
  };

  return (
    <div className="space-y-3">
      {/* Agent Badge */}
      {message.agent && (
        <div className="flex items-center gap-2">
          <span className="px-2 py-0.5 text-xs bg-blue-100 text-blue-700 rounded-full">
            {message.agent}
          </span>
          {showMetadata && message.timestamp && (
            <span className="text-xs text-gray-400">
              {new Date(message.timestamp).toLocaleTimeString()}
            </span>
          )}
        </div>
      )}

      {/* Text Content */}
      {message.content && (
        <div className="prose prose-sm max-w-none">
          {message.content.split('\n').map((line, i) => (
            <p key={i} className="my-1">
              {line}
            </p>
          ))}
        </div>
      )}

      {/* Tool Calls */}
      {toolCalls.length > 0 && (
        <div className="space-y-2">
          {toolCalls.map((tool, index) => (
            <ToolCallDisplay
              key={index}
              name={tool.name}
              arguments={tool.arguments}
              result={tool.result}
              isExpanded={expandedTools.has(index)}
              onToggleExpand={() => toggleToolExpand(index)}
            />
          ))}
        </div>
      )}

      {/* Generative UI Components */}
      {uiEvents.length > 0 && (
        <AgentUIBatchRenderer
          events={uiEvents}
          onAction={onUIAction}
          gap="md"
        />
      )}
    </div>
  );
}

export default AgentMessageRenderer;
