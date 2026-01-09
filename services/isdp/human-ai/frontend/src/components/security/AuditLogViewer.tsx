/**
 * AuditLogViewer Component
 *
 * Displays audit logs with filtering and search capabilities.
 * Used for compliance and traceability review.
 */

import React, { useState, useMemo } from 'react';
import {
  Search,
  Filter,
  ChevronDown,
  ChevronUp,
  Clock,
  User,
  FileText,
  CheckCircle,
  XCircle,
  AlertTriangle,
  Activity,
} from 'lucide-react';

export type AuditAction =
  | 'tool_invoke'
  | 'tool_success'
  | 'tool_failure'
  | 'decision_made'
  | 'decision_override'
  | 'approval_requested'
  | 'approval_granted'
  | 'approval_denied'
  | 'disposal_recommend'
  | 'disposal_execute'
  | 'disposal_cancel'
  | 'data_read'
  | 'data_write'
  | 'data_delete'
  | 'config_change'
  | 'permission_change'
  | 'session_start'
  | 'session_end'
  | 'error_occurred';

export interface AuditLog {
  id: string;
  timestamp: string;
  action: AuditAction;
  userId: string;
  sessionId?: string;
  resourceType?: string;
  resourceId?: string;
  details?: Record<string, unknown>;
  rationale?: string;
  result?: string;
  success: boolean;
  durationMs?: number;
}

export interface AuditLogViewerProps {
  logs: AuditLog[];
  onLoadMore?: () => void;
  hasMore?: boolean;
  loading?: boolean;
}

const actionConfig: Record<string, { icon: React.ElementType; color: string; label: string }> = {
  tool_invoke: { icon: Activity, color: 'text-blue-500', label: 'Tool Invoked' },
  tool_success: { icon: CheckCircle, color: 'text-green-500', label: 'Tool Success' },
  tool_failure: { icon: XCircle, color: 'text-red-500', label: 'Tool Failed' },
  decision_made: { icon: FileText, color: 'text-purple-500', label: 'Decision Made' },
  decision_override: { icon: AlertTriangle, color: 'text-orange-500', label: 'Decision Override' },
  approval_requested: { icon: Clock, color: 'text-yellow-500', label: 'Approval Requested' },
  approval_granted: { icon: CheckCircle, color: 'text-green-500', label: 'Approved' },
  approval_denied: { icon: XCircle, color: 'text-red-500', label: 'Denied' },
  disposal_recommend: { icon: FileText, color: 'text-blue-500', label: 'Disposal Recommended' },
  disposal_execute: { icon: Activity, color: 'text-orange-500', label: 'Disposal Executed' },
  disposal_cancel: { icon: XCircle, color: 'text-gray-500', label: 'Disposal Cancelled' },
  data_read: { icon: FileText, color: 'text-gray-500', label: 'Data Read' },
  data_write: { icon: FileText, color: 'text-blue-500', label: 'Data Write' },
  data_delete: { icon: XCircle, color: 'text-red-500', label: 'Data Delete' },
  config_change: { icon: Activity, color: 'text-yellow-500', label: 'Config Change' },
  permission_change: { icon: User, color: 'text-purple-500', label: 'Permission Change' },
  session_start: { icon: Activity, color: 'text-green-500', label: 'Session Start' },
  session_end: { icon: Activity, color: 'text-gray-500', label: 'Session End' },
  error_occurred: { icon: AlertTriangle, color: 'text-red-500', label: 'Error' },
};

export const AuditLogViewer: React.FC<AuditLogViewerProps> = ({
  logs,
  onLoadMore,
  hasMore = false,
  loading = false,
}) => {
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedActions, setSelectedActions] = useState<Set<AuditAction>>(new Set());
  const [successFilter, setSuccessFilter] = useState<'all' | 'success' | 'failure'>('all');
  const [expandedLogs, setExpandedLogs] = useState<Set<string>>(new Set());
  const [showFilters, setShowFilters] = useState(false);

  // Filter logs
  const filteredLogs = useMemo(() => {
    return logs.filter((log) => {
      // Search filter
      if (searchQuery) {
        const query = searchQuery.toLowerCase();
        const matchesSearch =
          log.userId.toLowerCase().includes(query) ||
          log.resourceType?.toLowerCase().includes(query) ||
          log.resourceId?.toLowerCase().includes(query) ||
          log.action.toLowerCase().includes(query) ||
          log.rationale?.toLowerCase().includes(query);
        if (!matchesSearch) return false;
      }

      // Action filter
      if (selectedActions.size > 0 && !selectedActions.has(log.action)) {
        return false;
      }

      // Success filter
      if (successFilter === 'success' && !log.success) return false;
      if (successFilter === 'failure' && log.success) return false;

      return true;
    });
  }, [logs, searchQuery, selectedActions, successFilter]);

  const toggleExpand = (logId: string) => {
    const newExpanded = new Set(expandedLogs);
    if (newExpanded.has(logId)) {
      newExpanded.delete(logId);
    } else {
      newExpanded.add(logId);
    }
    setExpandedLogs(newExpanded);
  };

  const toggleActionFilter = (action: AuditAction) => {
    const newSelected = new Set(selectedActions);
    if (newSelected.has(action)) {
      newSelected.delete(action);
    } else {
      newSelected.add(action);
    }
    setSelectedActions(newSelected);
  };

  return (
    <div className="bg-white dark:bg-gray-900 rounded-lg shadow-lg">
      {/* Header */}
      <div className="p-4 border-b border-gray-200 dark:border-gray-700">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-semibold text-gray-900 dark:text-gray-100">
            Audit Logs
          </h2>
          <button
            onClick={() => setShowFilters(!showFilters)}
            className={`
              flex items-center gap-2 px-3 py-1.5 text-sm rounded-lg
              ${showFilters
                ? 'bg-blue-100 text-blue-700 dark:bg-blue-900/30 dark:text-blue-300'
                : 'bg-gray-100 text-gray-600 dark:bg-gray-800 dark:text-gray-400'
              }
            `}
          >
            <Filter className="w-4 h-4" />
            Filters
            {selectedActions.size > 0 && (
              <span className="px-1.5 py-0.5 text-xs bg-blue-500 text-white rounded-full">
                {selectedActions.size}
              </span>
            )}
          </button>
        </div>

        {/* Search */}
        <div className="relative">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search logs..."
            className="w-full pl-10 pr-4 py-2 bg-gray-50 dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
        </div>

        {/* Filters */}
        {showFilters && (
          <div className="mt-4 p-4 bg-gray-50 dark:bg-gray-800 rounded-lg space-y-4">
            {/* Action Type Filter */}
            <div>
              <h4 className="text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase mb-2">
                Action Type
              </h4>
              <div className="flex flex-wrap gap-2">
                {Object.entries(actionConfig).map(([action, config]) => (
                  <button
                    key={action}
                    onClick={() => toggleActionFilter(action as AuditAction)}
                    className={`
                      px-2 py-1 text-xs rounded-full
                      ${selectedActions.has(action as AuditAction)
                        ? 'bg-blue-500 text-white'
                        : 'bg-gray-200 text-gray-600 dark:bg-gray-700 dark:text-gray-400'
                      }
                    `}
                  >
                    {config.label}
                  </button>
                ))}
              </div>
            </div>

            {/* Success Filter */}
            <div>
              <h4 className="text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase mb-2">
                Status
              </h4>
              <div className="flex gap-2">
                {(['all', 'success', 'failure'] as const).map((filter) => (
                  <button
                    key={filter}
                    onClick={() => setSuccessFilter(filter)}
                    className={`
                      px-3 py-1 text-xs rounded-full
                      ${successFilter === filter
                        ? 'bg-blue-500 text-white'
                        : 'bg-gray-200 text-gray-600 dark:bg-gray-700 dark:text-gray-400'
                      }
                    `}
                  >
                    {filter.charAt(0).toUpperCase() + filter.slice(1)}
                  </button>
                ))}
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Log List */}
      <div className="divide-y divide-gray-100 dark:divide-gray-800">
        {filteredLogs.length === 0 ? (
          <div className="p-8 text-center text-gray-500 dark:text-gray-400">
            No audit logs found
          </div>
        ) : (
          filteredLogs.map((log) => {
            const config = actionConfig[log.action] || actionConfig.tool_invoke;
            const Icon = config.icon;
            const isExpanded = expandedLogs.has(log.id);

            return (
              <div
                key={log.id}
                className="hover:bg-gray-50 dark:hover:bg-gray-800/50"
              >
                <button
                  onClick={() => toggleExpand(log.id)}
                  className="w-full p-4 text-left"
                >
                  <div className="flex items-start gap-3">
                    <div className={`mt-0.5 ${config.color}`}>
                      <Icon className="w-5 h-5" />
                    </div>

                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-2">
                        <span className="font-medium text-gray-900 dark:text-gray-100">
                          {config.label}
                        </span>
                        {!log.success && (
                          <span className="px-1.5 py-0.5 text-xs bg-red-100 text-red-700 dark:bg-red-900/30 dark:text-red-300 rounded">
                            Failed
                          </span>
                        )}
                      </div>

                      <div className="flex items-center gap-3 mt-1 text-xs text-gray-500 dark:text-gray-400">
                        <span className="flex items-center gap-1">
                          <User className="w-3 h-3" />
                          {log.userId}
                        </span>
                        {log.resourceType && (
                          <span>
                            {log.resourceType}/{log.resourceId}
                          </span>
                        )}
                        <span className="flex items-center gap-1">
                          <Clock className="w-3 h-3" />
                          {new Date(log.timestamp).toLocaleString()}
                        </span>
                        {log.durationMs !== undefined && (
                          <span>{log.durationMs}ms</span>
                        )}
                      </div>
                    </div>

                    <div className="text-gray-400">
                      {isExpanded ? (
                        <ChevronUp className="w-5 h-5" />
                      ) : (
                        <ChevronDown className="w-5 h-5" />
                      )}
                    </div>
                  </div>
                </button>

                {/* Expanded Details */}
                {isExpanded && (
                  <div className="px-4 pb-4 ml-8 space-y-3">
                    {log.rationale && (
                      <div>
                        <h5 className="text-xs font-medium text-gray-500 dark:text-gray-400 uppercase">
                          Rationale
                        </h5>
                        <p className="mt-1 text-sm text-gray-700 dark:text-gray-300">
                          {log.rationale}
                        </p>
                      </div>
                    )}

                    {log.result && (
                      <div>
                        <h5 className="text-xs font-medium text-gray-500 dark:text-gray-400 uppercase">
                          Result
                        </h5>
                        <p className="mt-1 text-sm text-gray-700 dark:text-gray-300">
                          {log.result}
                        </p>
                      </div>
                    )}

                    {log.details && Object.keys(log.details).length > 0 && (
                      <div>
                        <h5 className="text-xs font-medium text-gray-500 dark:text-gray-400 uppercase">
                          Details
                        </h5>
                        <pre className="mt-1 p-2 bg-gray-100 dark:bg-gray-800 rounded text-xs overflow-x-auto">
                          {JSON.stringify(log.details, null, 2)}
                        </pre>
                      </div>
                    )}

                    <div className="flex gap-4 text-xs text-gray-400">
                      <span>ID: {log.id}</span>
                      {log.sessionId && <span>Session: {log.sessionId}</span>}
                    </div>
                  </div>
                )}
              </div>
            );
          })
        )}
      </div>

      {/* Load More */}
      {hasMore && (
        <div className="p-4 border-t border-gray-200 dark:border-gray-700">
          <button
            onClick={onLoadMore}
            disabled={loading}
            className="w-full py-2 text-sm text-blue-600 dark:text-blue-400 hover:bg-blue-50 dark:hover:bg-blue-900/20 rounded-lg disabled:opacity-50"
          >
            {loading ? 'Loading...' : 'Load More'}
          </button>
        </div>
      )}
    </div>
  );
};

export default AuditLogViewer;
