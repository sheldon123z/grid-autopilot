/**
 * AuditLogsPage - Audit Log Viewer
 *
 * Features:
 * - Paginated audit log table
 * - Advanced filtering (user, action, resource, date range, status)
 * - Expandable row details
 * - Export to CSV
 */

import { useState, useEffect, useCallback, useMemo } from 'react';
import { Download, Filter, ChevronDown, ChevronUp, X } from 'lucide-react';
import { auditApi } from '../../api/auditApi';
import type { AuditLog, AuditLogFilters } from '../../types/auth';
import { DataTable, ColumnDef, SortState } from '../../components/ui/DataTable';
import { Select } from '../../components/ui/FormInput';
import { useAuthStore } from '../../stores/authStore';

// ============================================
// Constants
// ============================================

const ACTION_OPTIONS = [
  { value: '', label: 'All Actions' },
  { value: 'login', label: 'Login' },
  { value: 'logout', label: 'Logout' },
  { value: 'create_user', label: 'Create User' },
  { value: 'update_user', label: 'Update User' },
  { value: 'delete_user', label: 'Delete User' },
  { value: 'create_role', label: 'Create Role' },
  { value: 'update_role', label: 'Update Role' },
  { value: 'delete_role', label: 'Delete Role' },
  { value: 'create_organization', label: 'Create Organization' },
  { value: 'update_organization', label: 'Update Organization' },
  { value: 'delete_organization', label: 'Delete Organization' },
];

const RESOURCE_OPTIONS = [
  { value: '', label: 'All Resources' },
  { value: 'user', label: 'User' },
  { value: 'role', label: 'Role' },
  { value: 'permission', label: 'Permission' },
  { value: 'organization', label: 'Organization' },
  { value: 'audit_log', label: 'Audit Log' },
];

const STATUS_OPTIONS = [
  { value: '', label: 'All Statuses' },
  { value: 'success', label: 'Success' },
  { value: 'failure', label: 'Failure' },
  { value: 'pending', label: 'Pending' },
];

// ============================================
// Main Component
// ============================================

export function AuditLogsPage() {
  const { hasPermission } = useAuthStore();

  // State
  const [logs, setLogs] = useState<AuditLog[]>([]);
  const [totalLogs, setTotalLogs] = useState(0);
  const [loading, setLoading] = useState(false);
  const [page, setPage] = useState(1);
  const [pageSize] = useState(50);
  const [sortState, setSortState] = useState<SortState | null>({
    columnId: 'created_at',
    direction: 'desc',
  });

  // Filters
  const [filters, setFilters] = useState<AuditLogFilters>({
    action: '',
    resource_type: '',
    status: undefined,
    start_date: undefined,
    end_date: undefined,
  });
  const [showFilters, setShowFilters] = useState(false);

  // Expanded rows for details
  const [expandedRows, setExpandedRows] = useState<Set<number>>(new Set());

  // Export loading
  const [exporting, setExporting] = useState(false);

  // Toast notification
  const [toast, setToast] = useState<{ type: 'success' | 'error'; message: string } | null>(null);

  // ============================================
  // Data Fetching
  // ============================================

  const fetchLogs = useCallback(async () => {
    setLoading(true);
    try {
      const response = await auditApi.getAuditLogs({
        page,
        size: pageSize,
        action: filters.action || undefined,
        resource_type: filters.resource_type || undefined,
        status: filters.status as any || undefined,
        start_date: filters.start_date || undefined,
        end_date: filters.end_date || undefined,
      });
      setLogs(response.items);
      setTotalLogs(response.total);
    } catch (error) {
      showToast('error', 'Failed to load audit logs');
      console.error('Error fetching audit logs:', error);
    } finally {
      setLoading(false);
    }
  }, [page, pageSize, filters]);

  useEffect(() => {
    fetchLogs();
  }, [fetchLogs]);

  // ============================================
  // Toast Helper
  // ============================================

  const showToast = (type: 'success' | 'error', message: string) => {
    setToast({ type, message });
    setTimeout(() => setToast(null), 3000);
  };

  // ============================================
  // Export Handler
  // ============================================

  const handleExport = async () => {
    setExporting(true);
    try {
      const blob = await auditApi.exportAuditLogs({
        action: filters.action || undefined,
        resource_type: filters.resource_type || undefined,
        status: filters.status as any || undefined,
        start_date: filters.start_date || undefined,
        end_date: filters.end_date || undefined,
      });

      // Create download link
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `audit-logs-${new Date().toISOString().split('T')[0]}.csv`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      window.URL.revokeObjectURL(url);

      showToast('success', 'Audit logs exported successfully');
    } catch (error) {
      showToast('error', 'Failed to export audit logs');
      console.error('Error exporting audit logs:', error);
    } finally {
      setExporting(false);
    }
  };

  // ============================================
  // Row Expansion
  // ============================================

  const toggleRowExpanded = (logId: number) => {
    const newExpanded = new Set(expandedRows);
    if (newExpanded.has(logId)) {
      newExpanded.delete(logId);
    } else {
      newExpanded.add(logId);
    }
    setExpandedRows(newExpanded);
  };

  // ============================================
  // Filter Helpers
  // ============================================

  const clearFilters = () => {
    setFilters({
      action: '',
      resource_type: '',
      status: undefined,
      start_date: undefined,
      end_date: undefined,
    });
    setPage(1);
  };

  const hasActiveFilters = useMemo(() => {
    return Object.values(filters).some(v => v !== '' && v !== undefined);
  }, [filters]);

  // ============================================
  // Table Configuration
  // ============================================

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'success':
        return 'bg-green-600/20 text-green-400';
      case 'failure':
        return 'bg-red-600/20 text-red-400';
      case 'pending':
        return 'bg-yellow-600/20 text-yellow-400';
      default:
        return 'bg-gray-600/20 text-gray-400';
    }
  };

  const getActionColor = (action: string) => {
    if (action.includes('create')) return 'text-green-400';
    if (action.includes('update')) return 'text-blue-400';
    if (action.includes('delete')) return 'text-red-400';
    if (action.includes('login')) return 'text-purple-400';
    return 'text-gray-400';
  };

  const columns: ColumnDef<AuditLog>[] = [
    {
      id: 'expand',
      header: '',
      accessor: () => null,
      sortable: false,
      width: 40,
      cell: (_, row) => (
        <button
          onClick={(e) => {
            e.stopPropagation();
            toggleRowExpanded(row.id);
          }}
          className="p-1 rounded hover:bg-gray-700 transition-colors"
        >
          {expandedRows.has(row.id) ? (
            <ChevronUp className="w-4 h-4 text-gray-400" />
          ) : (
            <ChevronDown className="w-4 h-4 text-gray-400" />
          )}
        </button>
      ),
    },
    {
      id: 'created_at',
      header: 'Timestamp',
      accessor: 'created_at',
      sortable: true,
      width: 180,
      cell: (value) => (
        <span className="text-gray-300 text-sm">
          {new Date(value as string).toLocaleString()}
        </span>
      ),
    },
    {
      id: 'user_name',
      header: 'User',
      accessor: 'user_name',
      sortable: true,
      cell: (value) => (
        <span className="text-white font-medium">{(value as string | null) || 'System'}</span>
      ),
    },
    {
      id: 'action',
      header: 'Action',
      accessor: 'action',
      sortable: true,
      cell: (value) => (
        <span className={`font-medium ${getActionColor(value as string)}`}>
          {String(value)}
        </span>
      ),
    },
    {
      id: 'resource_type',
      header: 'Resource',
      accessor: 'resource_type',
      sortable: true,
      cell: (value, row) => (
        <div className="text-sm">
          <div className="text-white">{(value as string | null) || '-'}</div>
          {row.resource_id && (
            <div className="text-gray-400 text-xs">ID: {row.resource_id}</div>
          )}
        </div>
      ),
    },
    {
      id: 'status',
      header: 'Status',
      accessor: 'status',
      sortable: true,
      width: 100,
      cell: (value) => (
        <span className={`px-2 py-1 rounded text-xs font-medium ${getStatusColor(value as string)}`}>
          {String(value)}
        </span>
      ),
    },
    {
      id: 'ip_address',
      header: 'IP Address',
      accessor: 'ip_address',
      sortable: true,
      cell: (value) => (
        <span className="text-gray-400 text-sm">{(value as string | null) || '-'}</span>
      ),
    },
  ];

  // ============================================
  // Render
  // ============================================

  if (!hasPermission('audit:read')) {
    return (
      <div className="flex flex-col items-center justify-center h-[60vh] text-center p-6">
        <div className="w-16 h-16 rounded-2xl bg-red-600/20 flex items-center justify-center mb-6">
          <span className="text-2xl">🔒</span>
        </div>
        <h1 className="text-2xl font-bold text-white mb-2">Access Denied</h1>
        <p className="text-gray-400 max-w-md">
          You need audit:read permission to view audit logs.
        </p>
      </div>
    );
  }

  return (
    <div className="p-6 space-y-6">
      {/* Toast Notification */}
      {toast && (
        <div
          className={`
            fixed top-4 right-4 z-50 px-4 py-3 rounded-lg shadow-lg
            ${toast.type === 'success' ? 'bg-green-600 text-white' : 'bg-red-600 text-white'}
            animate-in slide-in-from-top duration-300
          `}
        >
          {toast.message}
        </div>
      )}

      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Audit Logs</h1>
          <p className="text-gray-400 mt-1">View system activity and security events</p>
        </div>
        <div className="flex items-center gap-3">
          <button
            onClick={() => setShowFilters(!showFilters)}
            className={`
              flex items-center gap-2 px-4 py-2 rounded-lg transition-colors
              ${showFilters
                ? 'bg-blue-600 text-white'
                : 'bg-gray-800 border border-gray-700 text-white hover:bg-gray-700'
              }
            `}
          >
            <Filter className="w-5 h-5" />
            Filters
            {hasActiveFilters && (
              <span className="w-2 h-2 bg-blue-400 rounded-full"></span>
            )}
          </button>
          <button
            onClick={handleExport}
            disabled={exporting}
            className="flex items-center gap-2 px-4 py-2 bg-green-600 hover:bg-green-700 text-white rounded-lg transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {exporting ? (
              <>
                <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin"></div>
                Exporting...
              </>
            ) : (
              <>
                <Download className="w-5 h-5" />
                Export CSV
              </>
            )}
          </button>
        </div>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-4 gap-4">
        <div className="p-4 bg-gray-800 rounded-lg border border-gray-700">
          <div className="text-sm text-gray-400">Total Logs</div>
          <div className="text-2xl font-bold text-white mt-1">{totalLogs.toLocaleString()}</div>
        </div>
        <div className="p-4 bg-gray-800 rounded-lg border border-gray-700">
          <div className="text-sm text-gray-400">Success</div>
          <div className="text-2xl font-bold text-green-400 mt-1">
            {logs.filter(l => l.status === 'success').length}
          </div>
        </div>
        <div className="p-4 bg-gray-800 rounded-lg border border-gray-700">
          <div className="text-sm text-gray-400">Failures</div>
          <div className="text-2xl font-bold text-red-400 mt-1">
            {logs.filter(l => l.status === 'failure').length}
          </div>
        </div>
        <div className="p-4 bg-gray-800 rounded-lg border border-gray-700">
          <div className="text-sm text-gray-400">Showing</div>
          <div className="text-2xl font-bold text-blue-400 mt-1">{logs.length}</div>
        </div>
      </div>

      {/* Filter Panel */}
      {showFilters && (
        <div className="bg-gray-900 rounded-lg border border-gray-800 p-4 space-y-4 animate-in slide-in-from-top duration-200">
          <div className="flex items-center justify-between">
            <h3 className="text-lg font-semibold text-white">Advanced Filters</h3>
            {hasActiveFilters && (
              <button
                onClick={clearFilters}
                className="flex items-center gap-1 text-sm text-gray-400 hover:text-white transition-colors"
              >
                <X className="w-4 h-4" />
                Clear All
              </button>
            )}
          </div>
          <div className="grid grid-cols-3 gap-4">
            <Select
              label="Action"
              value={filters.action}
              onChange={(e) => setFilters({ ...filters, action: e.target.value })}
              options={ACTION_OPTIONS}
            />
            <Select
              label="Resource Type"
              value={filters.resource_type}
              onChange={(e) => setFilters({ ...filters, resource_type: e.target.value })}
              options={RESOURCE_OPTIONS}
            />
            <Select
              label="Status"
              value={filters.status || ''}
              onChange={(e) => {
                const val = e.target.value as 'success' | 'failure' | 'pending' | '';
                setFilters({ ...filters, status: val || undefined });
              }}
              options={STATUS_OPTIONS}
            />
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div className="space-y-1">
              <label className="block text-sm font-medium text-gray-200">
                Start Date
              </label>
              <input
                type="date"
                value={filters.start_date || ''}
                onChange={(e) => setFilters({ ...filters, start_date: e.target.value || undefined })}
                className="w-full px-3 py-2 bg-gray-800 border border-gray-700 rounded-lg text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>
            <div className="space-y-1">
              <label className="block text-sm font-medium text-gray-200">
                End Date
              </label>
              <input
                type="date"
                value={filters.end_date || ''}
                onChange={(e) => setFilters({ ...filters, end_date: e.target.value || undefined })}
                className="w-full px-3 py-2 bg-gray-800 border border-gray-700 rounded-lg text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>
          </div>
        </div>
      )}

      {/* Audit Logs Table */}
      <div className="bg-gray-900 rounded-lg border border-gray-800 overflow-hidden">
        <DataTable
          data={logs}
          columns={columns}
          loading={loading}
          height={600}
          sortState={sortState}
          onSortChange={setSortState}
          emptyMessage="No audit logs found"
        />
      </div>

      {/* Expanded Row Details */}
      {logs.map(log => (
        expandedRows.has(log.id) && (
          <div key={log.id} className="bg-gray-900 rounded-lg border border-gray-800 p-6 space-y-4 animate-in fade-in duration-200">
            <h4 className="text-lg font-semibold text-white">Audit Log Details - #{log.id}</h4>
            <div className="grid grid-cols-2 gap-4 text-sm">
              <div>
                <div className="text-gray-400">Organization</div>
                <div className="text-white">{log.organization_name || `#${log.organization_id}`}</div>
              </div>
              <div>
                <div className="text-gray-400">User Agent</div>
                <div className="text-white text-xs break-all">{log.user_agent || '-'}</div>
              </div>
            </div>
            {log.old_values && Object.keys(log.old_values).length > 0 && (
              <div>
                <div className="text-sm font-medium text-gray-400 mb-2">Old Values</div>
                <pre className="p-3 bg-gray-800 rounded text-xs text-gray-300 overflow-auto max-h-40">
                  {JSON.stringify(log.old_values, null, 2)}
                </pre>
              </div>
            )}
            {log.new_values && Object.keys(log.new_values).length > 0 && (
              <div>
                <div className="text-sm font-medium text-gray-400 mb-2">New Values</div>
                <pre className="p-3 bg-gray-800 rounded text-xs text-gray-300 overflow-auto max-h-40">
                  {JSON.stringify(log.new_values, null, 2)}
                </pre>
              </div>
            )}
            {log.error_message && (
              <div>
                <div className="text-sm font-medium text-red-400 mb-2">Error Message</div>
                <div className="p-3 bg-red-600/10 border border-red-600/30 rounded text-sm text-red-300">
                  {log.error_message}
                </div>
              </div>
            )}
          </div>
        )
      ))}

      {/* Pagination */}
      <div className="flex items-center justify-between text-sm text-gray-400">
        <span>
          Showing {(page - 1) * pageSize + 1}-{Math.min(page * pageSize, totalLogs)} of {totalLogs.toLocaleString()} logs
        </span>
        <div className="flex items-center gap-2">
          <button
            onClick={() => setPage(p => Math.max(1, p - 1))}
            disabled={page === 1}
            className="px-3 py-1 bg-gray-800 border border-gray-700 rounded hover:bg-gray-700 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            Previous
          </button>
          <span className="px-3">Page {page} of {Math.ceil(totalLogs / pageSize)}</span>
          <button
            onClick={() => setPage(p => p + 1)}
            disabled={page * pageSize >= totalLogs}
            className="px-3 py-1 bg-gray-800 border border-gray-700 rounded hover:bg-gray-700 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            Next
          </button>
        </div>
      </div>
    </div>
  );
}

export default AuditLogsPage;
