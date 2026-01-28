/**
 * AgentTimeline - Execution history timeline
 *
 * Shows:
 * - Chronological list of agent events
 * - Event type icons and colors
 * - Expandable details
 * - Time elapsed between events
 */

import React, { useState } from 'react';

// ============================================
// Types
// ============================================

export type TimelineEventType =
  | 'start'
  | 'agent_started'
  | 'agent_completed'
  | 'agent_failed'
  | 'tool_call'
  | 'tool_result'
  | 'intervention_requested'
  | 'intervention_resolved'
  | 'checkpoint'
  | 'message'
  | 'error'
  | 'complete';

export interface TimelineEvent {
  id: string;
  type: TimelineEventType;
  timestamp: string;
  title: string;
  description?: string;
  agentName?: string;
  details?: Record<string, unknown>;
  duration?: number; // milliseconds
}

export interface AgentTimelineProps {
  /** List of events */
  events: TimelineEvent[];
  /** Maximum events to show initially */
  maxInitialEvents?: number;
  /** Title for the timeline */
  title?: string;
  /** Whether the execution is still running */
  isRunning?: boolean;
  /** Callback when an event is clicked */
  onEventClick?: (eventId: string) => void;
}

// ============================================
// Constants
// ============================================

const EVENT_CONFIG: Record<TimelineEventType, {
  icon: string;
  color: string;
  bg: string;
  label: string;
}> = {
  start: { icon: '▶️', color: 'text-green-600', bg: 'bg-green-100', label: 'Started' },
  agent_started: { icon: '🤖', color: 'text-blue-600', bg: 'bg-blue-100', label: 'Agent Started' },
  agent_completed: { icon: '✅', color: 'text-green-600', bg: 'bg-green-100', label: 'Agent Completed' },
  agent_failed: { icon: '❌', color: 'text-red-600', bg: 'bg-red-100', label: 'Agent Failed' },
  tool_call: { icon: '🔧', color: 'text-purple-600', bg: 'bg-purple-100', label: 'Tool Called' },
  tool_result: { icon: '📄', color: 'text-indigo-600', bg: 'bg-indigo-100', label: 'Tool Result' },
  intervention_requested: { icon: '👤', color: 'text-orange-600', bg: 'bg-orange-100', label: 'Human Input Requested' },
  intervention_resolved: { icon: '✔️', color: 'text-teal-600', bg: 'bg-teal-100', label: 'Human Input Received' },
  checkpoint: { icon: '💾', color: 'text-gray-600', bg: 'bg-gray-100', label: 'Checkpoint' },
  message: { icon: '💬', color: 'text-blue-600', bg: 'bg-blue-50', label: 'Message' },
  error: { icon: '⚠️', color: 'text-red-600', bg: 'bg-red-50', label: 'Error' },
  complete: { icon: '🎉', color: 'text-green-600', bg: 'bg-green-100', label: 'Completed' },
};

// ============================================
// Helper Functions
// ============================================

function formatTime(timestamp: string): string {
  return new Date(timestamp).toLocaleTimeString();
}

function formatDuration(ms: number): string {
  if (ms < 1000) return `${ms}ms`;
  if (ms < 60000) return `${(ms / 1000).toFixed(1)}s`;
  return `${Math.floor(ms / 60000)}m ${Math.round((ms % 60000) / 1000)}s`;
}

function getTimeDiff(prev: string, current: string): string {
  const diff = new Date(current).getTime() - new Date(prev).getTime();
  if (diff < 1000) return '';
  return `+${formatDuration(diff)}`;
}

// ============================================
// Sub Components
// ============================================

interface TimelineEventCardProps {
  event: TimelineEvent;
  prevEvent?: TimelineEvent;
  isLast: boolean;
  isExpanded: boolean;
  onToggle: () => void;
  onClick?: () => void;
}

function TimelineEventCard({
  event,
  prevEvent,
  isLast,
  isExpanded,
  onToggle,
  onClick,
}: TimelineEventCardProps) {
  const config = EVENT_CONFIG[event.type];
  const timeDiff = prevEvent ? getTimeDiff(prevEvent.timestamp, event.timestamp) : '';
  const hasDetails = event.details && Object.keys(event.details).length > 0;

  return (
    <div className="flex gap-3">
      {/* Timeline Line */}
      <div className="flex flex-col items-center">
        <div
          className={`w-8 h-8 rounded-full flex items-center justify-center ${config.bg}`}
          title={config.label}
        >
          <span className="text-sm">{config.icon}</span>
        </div>
        {!isLast && (
          <div className="w-0.5 flex-1 bg-gray-200 my-1" />
        )}
      </div>

      {/* Content */}
      <div className="flex-1 pb-4">
        <div
          className={`${onClick ? 'cursor-pointer hover:bg-gray-50' : ''} rounded-lg transition-colors`}
          onClick={onClick}
        >
          {/* Header */}
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <span className={`font-medium ${config.color}`}>
                {event.title}
              </span>
              {event.agentName && (
                <span className="text-xs px-1.5 py-0.5 bg-gray-100 text-gray-600 rounded">
                  {event.agentName}
                </span>
              )}
            </div>
            <div className="flex items-center gap-2 text-xs text-gray-500">
              {timeDiff && <span className="text-gray-400">{timeDiff}</span>}
              <span>{formatTime(event.timestamp)}</span>
              {event.duration && (
                <span className="text-gray-400">({formatDuration(event.duration)})</span>
              )}
            </div>
          </div>

          {/* Description */}
          {event.description && (
            <p className="text-sm text-gray-600 mt-1">{event.description}</p>
          )}

          {/* Details Toggle */}
          {hasDetails && (
            <button
              onClick={(e) => {
                e.stopPropagation();
                onToggle();
              }}
              className="mt-2 text-xs text-blue-600 hover:text-blue-800 flex items-center gap-1"
            >
              {isExpanded ? '▼ Hide details' : '▶ Show details'}
            </button>
          )}

          {/* Expanded Details */}
          {isExpanded && hasDetails && (
            <div className="mt-2 p-2 bg-gray-50 rounded text-xs space-y-1">
              {Object.entries(event.details!).map(([key, value]) => (
                <div key={key} className="flex justify-between">
                  <span className="text-gray-500">{key}:</span>
                  <span className="text-gray-700 max-w-xs truncate">
                    {typeof value === 'object' ? JSON.stringify(value) : String(value)}
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

// ============================================
// Main Component
// ============================================

export function AgentTimeline({
  events,
  maxInitialEvents = 10,
  title = 'Execution Timeline',
  isRunning = false,
  onEventClick,
}: AgentTimelineProps) {
  const [showAll, setShowAll] = useState(false);
  const [expandedIds, setExpandedIds] = useState<Set<string>>(new Set());

  const toggleExpanded = (id: string) => {
    setExpandedIds((prev) => {
      const next = new Set(prev);
      if (next.has(id)) {
        next.delete(id);
      } else {
        next.add(id);
      }
      return next;
    });
  };

  // Sort events by timestamp (newest first for display, but we'll reverse for timeline)
  const sortedEvents = [...events].sort(
    (a, b) => new Date(a.timestamp).getTime() - new Date(b.timestamp).getTime()
  );

  const displayEvents = showAll
    ? sortedEvents
    : sortedEvents.slice(-maxInitialEvents);

  if (events.length === 0) {
    return (
      <div className="bg-white border border-gray-200 rounded-lg p-8 text-center text-gray-500">
        No events recorded yet
      </div>
    );
  }

  return (
    <div className="bg-white border border-gray-200 rounded-lg shadow-sm overflow-hidden">
      {/* Header */}
      <div className="px-4 py-3 bg-gray-50 border-b border-gray-200">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <span className="text-lg">📜</span>
            <h3 className="font-semibold text-gray-900">{title}</h3>
            <span className="text-sm text-gray-500">
              ({events.length} events)
            </span>
          </div>
          {isRunning && (
            <div className="flex items-center gap-2 text-blue-600">
              <div className="w-2 h-2 bg-blue-600 rounded-full animate-pulse" />
              <span className="text-sm">Running</span>
            </div>
          )}
        </div>
      </div>

      {/* Show More Button (at top if hiding events) */}
      {!showAll && sortedEvents.length > maxInitialEvents && (
        <div className="px-4 py-2 border-b border-gray-100">
          <button
            onClick={() => setShowAll(true)}
            className="text-sm text-blue-600 hover:text-blue-800"
          >
            Show {sortedEvents.length - maxInitialEvents} earlier events...
          </button>
        </div>
      )}

      {/* Timeline */}
      <div className="p-4 max-h-96 overflow-y-auto">
        {displayEvents.map((event, index) => (
          <TimelineEventCard
            key={event.id}
            event={event}
            prevEvent={index > 0 ? displayEvents[index - 1] : undefined}
            isLast={index === displayEvents.length - 1}
            isExpanded={expandedIds.has(event.id)}
            onToggle={() => toggleExpanded(event.id)}
            onClick={onEventClick ? () => onEventClick(event.id) : undefined}
          />
        ))}

        {/* Running Indicator */}
        {isRunning && (
          <div className="flex gap-3 items-center">
            <div className="w-8 h-8 rounded-full bg-blue-100 flex items-center justify-center">
              <div className="w-4 h-4 border-2 border-blue-500 border-t-transparent rounded-full animate-spin" />
            </div>
            <span className="text-sm text-gray-500">Processing...</span>
          </div>
        )}
      </div>

      {/* Footer Stats */}
      <div className="px-4 py-2 bg-gray-50 border-t border-gray-200 text-xs text-gray-500 flex gap-4">
        {events.length > 0 && (
          <>
            <span>
              Started: {formatTime(sortedEvents[0].timestamp)}
            </span>
            {!isRunning && sortedEvents.length > 1 && (
              <span>
                Duration: {formatDuration(
                  new Date(sortedEvents[sortedEvents.length - 1].timestamp).getTime() -
                  new Date(sortedEvents[0].timestamp).getTime()
                )}
              </span>
            )}
          </>
        )}
      </div>
    </div>
  );
}

export default AgentTimeline;
