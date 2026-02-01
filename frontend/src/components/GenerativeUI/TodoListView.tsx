/**
 * TodoListView - Agent TodoList visualization
 *
 * Shows:
 * - Todo items with status
 * - Progress indicator
 * - Blocked items highlighting
 * - Dependency visualization
 */

import React, { useState } from 'react';

// ============================================
// Types
// ============================================

export type TodoStatus = 'pending' | 'in_progress' | 'completed' | 'blocked';

export interface TodoItemDisplay {
  id: string;
  subject: string;
  description?: string;
  status: TodoStatus;
  priority?: 'high' | 'medium' | 'low';
  dependsOn?: string[];
  blockedBy?: string[];
  completedAt?: string;
}

export interface TodoListViewProps {
  /** Title of the todo list */
  title?: string;
  /** Todo items */
  items: TodoItemDisplay[];
  /** Number of completed items */
  completed?: number;
  /** Total number of items */
  total?: number;
  /** Whether to show dependencies */
  showDependencies?: boolean;
  /** Callback when an item is clicked */
  onItemClick?: (itemId: string) => void;
  /** Compact mode */
  compact?: boolean;
}

// ============================================
// Constants
// ============================================

const STATUS_CONFIG: Record<TodoStatus, {
  icon: string;
  bg: string;
  text: string;
  label: string;
}> = {
  pending: { icon: '○', bg: 'bg-gray-100', text: 'text-gray-600', label: 'Pending' },
  in_progress: { icon: '◐', bg: 'bg-blue-100', text: 'text-blue-700', label: 'In Progress' },
  completed: { icon: '●', bg: 'bg-green-100', text: 'text-green-700', label: 'Completed' },
  blocked: { icon: '⊘', bg: 'bg-red-100', text: 'text-red-700', label: 'Blocked' },
};

const PRIORITY_CONFIG: Record<NonNullable<TodoItemDisplay['priority']>, {
  bg: string;
  text: string;
}> = {
  high: { bg: 'bg-red-50 border-red-200', text: 'text-red-700' },
  medium: { bg: 'bg-yellow-50 border-yellow-200', text: 'text-yellow-700' },
  low: { bg: 'bg-gray-50 border-gray-200', text: 'text-gray-600' },
};

// ============================================
// Sub Components
// ============================================

interface TodoItemCardProps {
  item: TodoItemDisplay;
  onClick?: () => void;
  showDependencies?: boolean;
  compact?: boolean;
}

function TodoItemCard({ item, onClick, showDependencies, compact }: TodoItemCardProps) {
  const statusConfig = STATUS_CONFIG[item.status];
  const priorityConfig = item.priority ? PRIORITY_CONFIG[item.priority] : null;

  return (
    <div
      className={`
        p-3 rounded-lg border transition-all cursor-pointer
        ${statusConfig.bg}
        ${onClick ? 'hover:shadow-sm' : ''}
        ${priorityConfig ? priorityConfig.bg : ''}
      `}
      onClick={onClick}
    >
      <div className="flex items-start gap-2">
        {/* Status Icon */}
        <span
          className={`text-lg leading-none flex-shrink-0 ${statusConfig.text}`}
          title={statusConfig.label}
        >
          {statusConfig.icon}
        </span>

        {/* Content */}
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2">
            <span
              className={`font-medium ${
                item.status === 'completed' ? 'line-through text-gray-400' : 'text-gray-900'
              }`}
            >
              {item.subject}
            </span>
            {item.priority && (
              <span className={`text-xs px-1.5 py-0.5 rounded ${priorityConfig?.text || ''}`}>
                {item.priority.toUpperCase()}
              </span>
            )}
          </div>

          {!compact && item.description && (
            <p className="text-sm text-gray-500 mt-1 line-clamp-2">
              {item.description}
            </p>
          )}

          {/* Dependencies */}
          {showDependencies && item.blockedBy && item.blockedBy.length > 0 && (
            <div className="mt-2 text-xs text-red-600 flex items-center gap-1">
              <span>⚠️</span>
              <span>Blocked by: {item.blockedBy.join(', ')}</span>
            </div>
          )}

          {/* Completion Time */}
          {item.status === 'completed' && item.completedAt && (
            <div className="mt-1 text-xs text-gray-400">
              Completed: {new Date(item.completedAt).toLocaleTimeString()}
            </div>
          )}
        </div>

        {/* In Progress Indicator */}
        {item.status === 'in_progress' && (
          <div className="w-4 h-4 border-2 border-blue-500 border-t-transparent rounded-full animate-spin flex-shrink-0" />
        )}
      </div>
    </div>
  );
}

interface ProgressRingProps {
  completed: number;
  total: number;
  size?: number;
}

function ProgressRing({ completed, total, size = 60 }: ProgressRingProps) {
  const percentage = total > 0 ? Math.round((completed / total) * 100) : 0;
  const strokeWidth = 4;
  const radius = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - (percentage / 100) * circumference;

  return (
    <div className="relative" style={{ width: size, height: size }}>
      <svg width={size} height={size} className="transform -rotate-90">
        {/* Background circle */}
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke="#E5E7EB"
          strokeWidth={strokeWidth}
        />
        {/* Progress circle */}
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke="#3B82F6"
          strokeWidth={strokeWidth}
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={offset}
          className="transition-all duration-500"
        />
      </svg>
      <div className="absolute inset-0 flex items-center justify-center">
        <span className="text-sm font-semibold text-gray-700">{percentage}%</span>
      </div>
    </div>
  );
}

// ============================================
// Main Component
// ============================================

export function TodoListView({
  title = 'Task Progress',
  items,
  completed: completedProp,
  total: totalProp,
  showDependencies = true,
  onItemClick,
  compact = false,
}: TodoListViewProps) {
  const [filter, setFilter] = useState<TodoStatus | 'all'>('all');

  // Calculate stats
  const stats = {
    total: totalProp ?? items.length,
    completed: completedProp ?? items.filter((i) => i.status === 'completed').length,
    inProgress: items.filter((i) => i.status === 'in_progress').length,
    blocked: items.filter((i) => i.status === 'blocked').length,
    pending: items.filter((i) => i.status === 'pending').length,
  };

  // Filter items
  const filteredItems = filter === 'all'
    ? items
    : items.filter((i) => i.status === filter);

  // Sort: in_progress first, then pending, then blocked, then completed
  const sortedItems = [...filteredItems].sort((a, b) => {
    const order: Record<TodoStatus, number> = {
      in_progress: 0,
      pending: 1,
      blocked: 2,
      completed: 3,
    };
    return order[a.status] - order[b.status];
  });

  if (items.length === 0) {
    return (
      <div className="bg-white border border-gray-200 rounded-lg p-8 text-center text-gray-500">
        No tasks available
      </div>
    );
  }

  return (
    <div className="bg-white border border-gray-200 rounded-lg shadow-sm overflow-hidden">
      {/* Header */}
      <div className="px-4 py-3 bg-gray-50 border-b border-gray-200">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <span className="text-lg">📋</span>
            <h3 className="font-semibold text-gray-900">{title}</h3>
            <span className="text-sm text-gray-500">
              ({stats.completed}/{stats.total})
            </span>
          </div>
          <ProgressRing completed={stats.completed} total={stats.total} size={40} />
        </div>
      </div>

      {/* Filter Tabs */}
      <div className="px-4 py-2 border-b border-gray-100 flex gap-2 overflow-x-auto">
        {(['all', 'in_progress', 'pending', 'blocked', 'completed'] as const).map((f) => {
          const count = f === 'all' ? stats.total : stats[f === 'in_progress' ? 'inProgress' : f];
          const isActive = filter === f;

          return (
            <button
              key={f}
              onClick={() => setFilter(f)}
              className={`
                px-3 py-1 rounded-full text-xs font-medium whitespace-nowrap transition-colors
                ${isActive
                  ? 'bg-blue-100 text-blue-700'
                  : 'bg-gray-100 text-gray-600 hover:bg-gray-200'
                }
              `}
            >
              {f === 'all' ? 'All' : STATUS_CONFIG[f].label} ({count})
            </button>
          );
        })}
      </div>

      {/* Items List */}
      <div className={`p-4 space-y-2 ${compact ? 'max-h-60' : 'max-h-96'} overflow-y-auto`}>
        {sortedItems.length === 0 ? (
          <div className="text-center text-gray-500 py-4">
            No {filter === 'all' ? '' : filter.replace('_', ' ')} tasks
          </div>
        ) : (
          sortedItems.map((item) => (
            <TodoItemCard
              key={item.id}
              item={item}
              onClick={onItemClick ? () => onItemClick(item.id) : undefined}
              showDependencies={showDependencies}
              compact={compact}
            />
          ))
        )}
      </div>

      {/* Summary Footer */}
      <div className="px-4 py-2 bg-gray-50 border-t border-gray-200 text-xs text-gray-500 flex gap-4">
        {stats.inProgress > 0 && (
          <span className="text-blue-600">
            {stats.inProgress} in progress
          </span>
        )}
        {stats.blocked > 0 && (
          <span className="text-red-600">
            {stats.blocked} blocked
          </span>
        )}
        <span className="text-green-600">
          {stats.completed} completed
        </span>
      </div>
    </div>
  );
}

export default TodoListView;
