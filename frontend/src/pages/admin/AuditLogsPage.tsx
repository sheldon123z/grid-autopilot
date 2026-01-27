/**
 * AuditLogsPage - Sci-Fi Audit Log Viewer
 *
 * Electric Control Room v3.0 Design System
 *
 * Features:
 * - Paginated audit log table with sci-fi grid theme
 * - Advanced filtering with animated transitions
 * - Expandable row details with JSON syntax highlighting
 * - Export to CSV with glow effects
 * - Operation type color coding
 * - Animated table rows and filter panels
 */

import { useState, useEffect, useCallback, useMemo, memo } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Download,
  Filter,
  ChevronDown,
  ChevronUp,
  X,
  Calendar,
  Shield,
  Activity,
  AlertTriangle,
  CheckCircle,
  XCircle,
  Clock,
  User,
  Database,
  RefreshCw,
  FileText,
  Zap,
} from 'lucide-react';
import { auditApi } from '../../api/auditApi';
import type { AuditLog, AuditLogFilters } from '../../types/auth';
import { DataTable, ColumnDef, SortState } from '../../components/ui/DataTable';
import { Select } from '../../components/ui/FormInput';
import { useAuthStore } from '../../stores/authStore';
import { AnimatedGrid, DataStream, ScanLine } from '../../components/effects';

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
// Animation Variants
// ============================================

const containerVariants = {
  hidden: { opacity: 0 },
  visible: {
    opacity: 1,
    transition: {
      staggerChildren: 0.05,
    },
  },
};

const itemVariants = {
  hidden: { opacity: 0, y: 20, scale: 0.95 },
  visible: {
    opacity: 1,
    y: 0,
    scale: 1,
    transition: {
      type: 'spring',
      stiffness: 300,
      damping: 24,
    },
  },
};

const filterPanelVariants = {
  hidden: {
    opacity: 0,
    height: 0,
    scale: 0.98,
    transition: {
      duration: 0.2,
    },
  },
  visible: {
    opacity: 1,
    height: 'auto',
    scale: 1,
    transition: {
      duration: 0.3,
      ease: [0.4, 0, 0.2, 1],
    },
  },
};

const detailsVariants = {
  hidden: {
    opacity: 0,
    height: 0,
    y: -10,
  },
  visible: {
    opacity: 1,
    height: 'auto',
    y: 0,
    transition: {
      duration: 0.3,
      ease: 'easeOut',
    },
  },
  exit: {
    opacity: 0,
    height: 0,
    y: -10,
    transition: {
      duration: 0.2,
    },
  },
};

// ============================================
// JSON Syntax Highlighter Component
// ============================================

interface JsonHighlighterProps {
  data: Record<string, unknown>;
  className?: string;
}

const JsonHighlighter = memo(function JsonHighlighter({ data, className = '' }: JsonHighlighterProps) {
  const highlightJson = (obj: unknown, indent = 0): JSX.Element[] => {
    const elements: JSX.Element[] = [];
    const spaces = '  '.repeat(indent);

    if (obj === null) {
      return [<span key="null" className="text-grid-warning">null</span>];
    }

    if (typeof obj === 'boolean') {
      return [<span key="bool" className="text-purple-400">{String(obj)}</span>];
    }

    if (typeof obj === 'number') {
      return [<span key="num" className="text-amber-400">{obj}</span>];
    }

    if (typeof obj === 'string') {
      return [<span key="str" className="text-green-400">"{obj}"</span>];
    }

    if (Array.isArray(obj)) {
      if (obj.length === 0) {
        return [<span key="empty-arr" className="text-gray-400">[]</span>];
      }
      elements.push(<span key="arr-open" className="text-gray-400">[</span>);
      elements.push(<br key="arr-open-br" />);
      obj.forEach((item, i) => {
        elements.push(
          <span key={`arr-${i}`}>
            <span className="text-gray-600">{spaces}  </span>
            {highlightJson(item, indent + 1)}
            {i < obj.length - 1 && <span className="text-gray-400">,</span>}
            <br />
          </span>
        );
      });
      elements.push(<span key="arr-indent" className="text-gray-600">{spaces}</span>);
      elements.push(<span key="arr-close" className="text-gray-400">]</span>);
      return elements;
    }

    if (typeof obj === 'object') {
      const keys = Object.keys(obj as Record<string, unknown>);
      if (keys.length === 0) {
        return [<span key="empty-obj" className="text-gray-400">{'{}'}</span>];
      }
      elements.push(<span key="obj-open" className="text-gray-400">{'{'}</span>);
      elements.push(<br key="obj-open-br" />);
      keys.forEach((key, i) => {
        elements.push(
          <span key={`obj-${key}`}>
            <span className="text-gray-600">{spaces}  </span>
            <span className="text-cyan-400">"{key}"</span>
            <span className="text-gray-400">: </span>
            {highlightJson((obj as Record<string, unknown>)[key], indent + 1)}
            {i < keys.length - 1 && <span className="text-gray-400">,</span>}
            <br />
          </span>
        );
      });
      elements.push(<span key="obj-indent" className="text-gray-600">{spaces}</span>);
      elements.push(<span key="obj-close" className="text-gray-400">{'}'}</span>);
      return elements;
    }

    return [<span key="unknown" className="text-gray-400">{String(obj)}</span>];
  };

  return (
    <pre className={`font-mono text-xs leading-relaxed ${className}`}>
      {highlightJson(data)}
    </pre>
  );
});

// ============================================
// Stat Card Component
// ============================================

interface StatCardProps {
  label: string;
  value: number | string;
  icon: React.ReactNode;
  color: 'cyan' | 'green' | 'red' | 'amber' | 'purple';
  delay?: number;
}

const StatCard = memo(function StatCard({ label, value, icon, color, delay = 0 }: StatCardProps) {
  const colorClasses = {
    cyan: 'from-cyan-500/20 to-cyan-500/5 border-cyan-500/30 text-cyan-400',
    green: 'from-green-500/20 to-green-500/5 border-green-500/30 text-green-400',
    red: 'from-red-500/20 to-red-500/5 border-red-500/30 text-red-400',
    amber: 'from-amber-500/20 to-amber-500/5 border-amber-500/30 text-amber-400',
    purple: 'from-purple-500/20 to-purple-500/5 border-purple-500/30 text-purple-400',
  };

  const glowClasses = {
    cyan: 'shadow-cyan-500/20',
    green: 'shadow-green-500/20',
    red: 'shadow-red-500/20',
    amber: 'shadow-amber-500/20',
    purple: 'shadow-purple-500/20',
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 20, scale: 0.9 }}
      animate={{ opacity: 1, y: 0, scale: 1 }}
      transition={{ delay, type: 'spring', stiffness: 300, damping: 24 }}
      className={`
        relative overflow-hidden p-4 rounded-lg border
        bg-gradient-to-br ${colorClasses[color]}
        shadow-lg ${glowClasses[color]}
        hover:scale-[1.02] transition-transform duration-200
      `}
    >
      <div className="relative z-10">
        <div className="flex items-center gap-2 mb-2">
          {icon}
          <span className="text-sm text-gray-400">{label}</span>
        </div>
        <div className={`text-3xl font-bold font-mono ${colorClasses[color].split(' ').pop()}`}>
          {typeof value === 'number' ? value.toLocaleString() : value}
        </div>
      </div>
      {/* Decorative corner accent */}
      <div className="absolute -top-2 -right-2 w-16 h-16 opacity-20">
        <div className={`w-full h-full rounded-full bg-gradient-to-br ${colorClasses[color]}`} />
      </div>
    </motion.div>
  );
});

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
        status: filters.status || undefined,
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
        status: filters.status || undefined,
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
  // Statistics
  // ============================================

  const stats = useMemo(() => {
    const successCount = logs.filter(l => l.status === 'success').length;
    const failureCount = logs.filter(l => l.status === 'failure').length;
    const pendingCount = logs.filter(l => l.status === 'pending').length;
    return { successCount, failureCount, pendingCount };
  }, [logs]);

  // ============================================
  // Table Configuration
  // ============================================

  const getStatusConfig = (status: string) => {
    switch (status) {
      case 'success':
        return {
          bg: 'bg-green-500/10',
          border: 'border-green-500/30',
          text: 'text-green-400',
          glow: 'shadow-green-500/20',
          icon: <CheckCircle className="w-3 h-3" />,
        };
      case 'failure':
        return {
          bg: 'bg-red-500/10',
          border: 'border-red-500/30',
          text: 'text-red-400',
          glow: 'shadow-red-500/20',
          icon: <XCircle className="w-3 h-3" />,
        };
      case 'pending':
        return {
          bg: 'bg-amber-500/10',
          border: 'border-amber-500/30',
          text: 'text-amber-400',
          glow: 'shadow-amber-500/20',
          icon: <Clock className="w-3 h-3" />,
        };
      default:
        return {
          bg: 'bg-gray-500/10',
          border: 'border-gray-500/30',
          text: 'text-gray-400',
          glow: '',
          icon: <Activity className="w-3 h-3" />,
        };
    }
  };

  const getActionConfig = (action: string) => {
    if (action.includes('create')) {
      return { color: 'text-green-400', icon: <Zap className="w-3 h-3" />, label: 'CREATE' };
    }
    if (action.includes('update')) {
      return { color: 'text-cyan-400', icon: <RefreshCw className="w-3 h-3" />, label: 'UPDATE' };
    }
    if (action.includes('delete')) {
      return { color: 'text-red-400', icon: <AlertTriangle className="w-3 h-3" />, label: 'DELETE' };
    }
    if (action.includes('login')) {
      return { color: 'text-purple-400', icon: <User className="w-3 h-3" />, label: 'AUTH' };
    }
    if (action.includes('logout')) {
      return { color: 'text-amber-400', icon: <User className="w-3 h-3" />, label: 'AUTH' };
    }
    return { color: 'text-gray-400', icon: <Activity className="w-3 h-3" />, label: 'OTHER' };
  };

  const columns: ColumnDef<AuditLog>[] = [
    {
      id: 'expand',
      header: '',
      accessor: () => null,
      sortable: false,
      width: 48,
      cell: (_, row) => (
        <motion.button
          whileHover={{ scale: 1.1 }}
          whileTap={{ scale: 0.9 }}
          onClick={(e) => {
            e.stopPropagation();
            toggleRowExpanded(row.id);
          }}
          className={`
            p-1.5 rounded-md transition-all duration-200
            ${expandedRows.has(row.id)
              ? 'bg-cyan-500/20 text-cyan-400 shadow-lg shadow-cyan-500/20'
              : 'hover:bg-gray-700/50 text-gray-500 hover:text-cyan-400'
            }
          `}
        >
          <motion.div
            animate={{ rotate: expandedRows.has(row.id) ? 180 : 0 }}
            transition={{ duration: 0.2 }}
          >
            <ChevronDown className="w-4 h-4" />
          </motion.div>
        </motion.button>
      ),
    },
    {
      id: 'created_at',
      header: 'Timestamp',
      accessor: 'created_at',
      sortable: true,
      width: 180,
      cell: (value) => (
        <div className="flex items-center gap-2">
          <Clock className="w-3.5 h-3.5 text-cyan-500/50" />
          <span className="font-mono text-sm text-cyan-300/90 tracking-tight">
            {new Date(value as string).toLocaleString('en-US', {
              year: 'numeric',
              month: '2-digit',
              day: '2-digit',
              hour: '2-digit',
              minute: '2-digit',
              second: '2-digit',
              hour12: false,
            })}
          </span>
        </div>
      ),
    },
    {
      id: 'user_name',
      header: 'User',
      accessor: 'user_name',
      sortable: true,
      cell: (value) => (
        <div className="flex items-center gap-2">
          <div className="w-7 h-7 rounded-md bg-gradient-to-br from-purple-500/30 to-blue-500/30 border border-purple-500/30 flex items-center justify-center">
            <User className="w-3.5 h-3.5 text-purple-400" />
          </div>
          <span className="text-white font-medium">{(value as string | null) || 'System'}</span>
        </div>
      ),
    },
    {
      id: 'action',
      header: 'Action',
      accessor: 'action',
      sortable: true,
      cell: (value) => {
        const config = getActionConfig(value as string);
        return (
          <div className="flex items-center gap-2">
            <span className={`flex items-center gap-1 px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider bg-current/10 ${config.color}`}>
              {config.icon}
              {config.label}
            </span>
            <span className={`font-medium ${config.color}`}>
              {String(value).replace(/_/g, ' ')}
            </span>
          </div>
        );
      },
    },
    {
      id: 'resource_type',
      header: 'Resource',
      accessor: 'resource_type',
      sortable: true,
      cell: (value, row) => (
        <div className="flex items-center gap-2">
          <Database className="w-3.5 h-3.5 text-amber-500/60" />
          <div>
            <div className="text-white capitalize">{(value as string | null)?.replace(/_/g, ' ') || '-'}</div>
            {row.resource_id && (
              <div className="font-mono text-[10px] text-gray-500 mt-0.5">
                ID: {row.resource_id}
              </div>
            )}
          </div>
        </div>
      ),
    },
    {
      id: 'status',
      header: 'Status',
      accessor: 'status',
      sortable: true,
      width: 120,
      cell: (value) => {
        const config = getStatusConfig(value as string);
        return (
          <span
            className={`
              inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md text-xs font-semibold
              ${config.bg} ${config.text} border ${config.border}
              shadow ${config.glow}
            `}
          >
            {config.icon}
            <span className="uppercase tracking-wide">{String(value)}</span>
          </span>
        );
      },
    },
    {
      id: 'ip_address',
      header: 'IP Address',
      accessor: 'ip_address',
      sortable: true,
      cell: (value) => (
        <span className="font-mono text-sm text-gray-400 bg-gray-800/50 px-2 py-0.5 rounded">
          {(value as string | null) || '-'}
        </span>
      ),
    },
  ];

  // ============================================
  // Render
  // ============================================

  if (!hasPermission('audit:read')) {
    return (
      <div className="relative min-h-[60vh] flex items-center justify-center overflow-hidden">
        <AnimatedGrid opacity={0.02} />
        <motion.div
          initial={{ opacity: 0, scale: 0.9 }}
          animate={{ opacity: 1, scale: 1 }}
          className="relative z-10 flex flex-col items-center text-center p-8"
        >
          <motion.div
            initial={{ scale: 0 }}
            animate={{ scale: 1 }}
            transition={{ type: 'spring', stiffness: 200, delay: 0.2 }}
            className="w-20 h-20 rounded-2xl bg-gradient-to-br from-red-500/20 to-red-600/10 border border-red-500/30 flex items-center justify-center mb-6 shadow-lg shadow-red-500/20"
          >
            <Shield className="w-10 h-10 text-red-400" />
          </motion.div>
          <h1 className="text-3xl font-bold text-white mb-3">Access Denied</h1>
          <p className="text-gray-400 max-w-md leading-relaxed">
            You need <span className="text-cyan-400 font-mono">audit:read</span> permission to view audit logs.
          </p>
        </motion.div>
      </div>
    );
  }

  return (
    <div className="relative min-h-screen p-6 space-y-6 overflow-hidden">
      {/* Background Effects */}
      <AnimatedGrid opacity={0.02} />
      <DataStream count={6} className="opacity-30" />

      {/* Toast Notification */}
      <AnimatePresence>
        {toast && (
          <motion.div
            initial={{ opacity: 0, y: -50, scale: 0.9 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: -20, scale: 0.9 }}
            className={`
              fixed top-4 right-4 z-50 px-5 py-3 rounded-lg shadow-xl
              backdrop-blur-sm border
              ${toast.type === 'success'
                ? 'bg-green-500/20 border-green-500/30 text-green-400'
                : 'bg-red-500/20 border-red-500/30 text-red-400'
              }
            `}
          >
            <div className="flex items-center gap-2">
              {toast.type === 'success' ? (
                <CheckCircle className="w-5 h-5" />
              ) : (
                <XCircle className="w-5 h-5" />
              )}
              {toast.message}
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Header */}
      <motion.div
        initial={{ opacity: 0, y: -20 }}
        animate={{ opacity: 1, y: 0 }}
        className="relative z-10 flex items-center justify-between"
      >
        <div>
          <div className="flex items-center gap-3 mb-2">
            <div className="w-10 h-10 rounded-lg bg-gradient-to-br from-cyan-500/20 to-blue-500/20 border border-cyan-500/30 flex items-center justify-center shadow-lg shadow-cyan-500/20">
              <FileText className="w-5 h-5 text-cyan-400" />
            </div>
            <h1 className="text-3xl font-bold text-white tracking-tight">
              Audit Logs
            </h1>
          </div>
          <p className="text-gray-400 ml-13">
            System activity monitoring and security event tracking
          </p>
        </div>
        <div className="flex items-center gap-3">
          <motion.button
            whileHover={{ scale: 1.02 }}
            whileTap={{ scale: 0.98 }}
            onClick={() => setShowFilters(!showFilters)}
            className={`
              relative flex items-center gap-2 px-4 py-2.5 rounded-lg transition-all duration-200
              ${showFilters
                ? 'bg-cyan-500/20 text-cyan-400 border border-cyan-500/40 shadow-lg shadow-cyan-500/20'
                : 'bg-gray-800/80 border border-gray-700/50 text-gray-300 hover:text-white hover:border-gray-600'
              }
            `}
          >
            <Filter className="w-5 h-5" />
            Filters
            {hasActiveFilters && (
              <motion.span
                initial={{ scale: 0 }}
                animate={{ scale: 1 }}
                className="absolute -top-1 -right-1 w-3 h-3 bg-cyan-400 rounded-full shadow-lg shadow-cyan-500/50"
              />
            )}
          </motion.button>
          <motion.button
            whileHover={{ scale: 1.02 }}
            whileTap={{ scale: 0.98 }}
            onClick={handleExport}
            disabled={exporting}
            className={`
              flex items-center gap-2 px-4 py-2.5 rounded-lg transition-all duration-200
              bg-gradient-to-r from-green-500/20 to-emerald-500/20
              border border-green-500/40 text-green-400
              hover:from-green-500/30 hover:to-emerald-500/30
              shadow-lg shadow-green-500/20
              disabled:opacity-50 disabled:cursor-not-allowed
            `}
          >
            {exporting ? (
              <>
                <motion.div
                  animate={{ rotate: 360 }}
                  transition={{ duration: 1, repeat: Infinity, ease: 'linear' }}
                >
                  <RefreshCw className="w-5 h-5" />
                </motion.div>
                Exporting...
              </>
            ) : (
              <>
                <Download className="w-5 h-5" />
                Export CSV
              </>
            )}
          </motion.button>
        </div>
      </motion.div>

      {/* Stats Cards */}
      <motion.div
        variants={containerVariants}
        initial="hidden"
        animate="visible"
        className="relative z-10 grid grid-cols-4 gap-4"
      >
        <StatCard
          label="Total Logs"
          value={totalLogs}
          icon={<FileText className="w-4 h-4" />}
          color="cyan"
          delay={0}
        />
        <StatCard
          label="Success"
          value={stats.successCount}
          icon={<CheckCircle className="w-4 h-4" />}
          color="green"
          delay={0.1}
        />
        <StatCard
          label="Failures"
          value={stats.failureCount}
          icon={<XCircle className="w-4 h-4" />}
          color="red"
          delay={0.2}
        />
        <StatCard
          label="Showing"
          value={logs.length}
          icon={<Activity className="w-4 h-4" />}
          color="purple"
          delay={0.3}
        />
      </motion.div>

      {/* Filter Panel */}
      <AnimatePresence>
        {showFilters && (
          <motion.div
            variants={filterPanelVariants}
            initial="hidden"
            animate="visible"
            exit="hidden"
            className="relative z-10 overflow-hidden"
          >
            <div className="relative bg-gray-900/80 backdrop-blur-sm rounded-xl border border-cyan-500/20 p-5 shadow-xl shadow-cyan-500/5">
              <ScanLine speed={12} color="rgba(0, 240, 255, 0.15)" />
              <div className="relative z-10 space-y-4">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <Filter className="w-5 h-5 text-cyan-400" />
                    <h3 className="text-lg font-semibold text-white">Advanced Filters</h3>
                  </div>
                  {hasActiveFilters && (
                    <motion.button
                      whileHover={{ scale: 1.05 }}
                      whileTap={{ scale: 0.95 }}
                      onClick={clearFilters}
                      className="flex items-center gap-1.5 text-sm text-gray-400 hover:text-red-400 transition-colors px-3 py-1.5 rounded-md hover:bg-red-500/10"
                    >
                      <X className="w-4 h-4" />
                      Clear All
                    </motion.button>
                  )}
                </div>
                <div className="grid grid-cols-3 gap-4">
                  <div className="space-y-1.5">
                    <label className="block text-sm font-medium text-cyan-300/80">
                      Action Type
                    </label>
                    <select
                      value={filters.action}
                      onChange={(e) => setFilters({ ...filters, action: e.target.value })}
                      className="w-full px-3 py-2.5 bg-gray-800/80 border border-gray-700/50 rounded-lg text-white focus:outline-none focus:ring-2 focus:ring-cyan-500/50 focus:border-cyan-500/50 transition-all"
                    >
                      {ACTION_OPTIONS.map(opt => (
                        <option key={opt.value} value={opt.value}>{opt.label}</option>
                      ))}
                    </select>
                  </div>
                  <div className="space-y-1.5">
                    <label className="block text-sm font-medium text-cyan-300/80">
                      Resource Type
                    </label>
                    <select
                      value={filters.resource_type}
                      onChange={(e) => setFilters({ ...filters, resource_type: e.target.value })}
                      className="w-full px-3 py-2.5 bg-gray-800/80 border border-gray-700/50 rounded-lg text-white focus:outline-none focus:ring-2 focus:ring-cyan-500/50 focus:border-cyan-500/50 transition-all"
                    >
                      {RESOURCE_OPTIONS.map(opt => (
                        <option key={opt.value} value={opt.value}>{opt.label}</option>
                      ))}
                    </select>
                  </div>
                  <div className="space-y-1.5">
                    <label className="block text-sm font-medium text-cyan-300/80">
                      Status
                    </label>
                    <select
                      value={filters.status || ''}
                      onChange={(e) => {
                        const val = e.target.value as 'success' | 'failure' | 'pending' | '';
                        setFilters({ ...filters, status: val || undefined });
                      }}
                      className="w-full px-3 py-2.5 bg-gray-800/80 border border-gray-700/50 rounded-lg text-white focus:outline-none focus:ring-2 focus:ring-cyan-500/50 focus:border-cyan-500/50 transition-all"
                    >
                      {STATUS_OPTIONS.map(opt => (
                        <option key={opt.value} value={opt.value}>{opt.label}</option>
                      ))}
                    </select>
                  </div>
                </div>
                <div className="grid grid-cols-2 gap-4">
                  <div className="space-y-1.5">
                    <label className="block text-sm font-medium text-cyan-300/80 flex items-center gap-2">
                      <Calendar className="w-4 h-4" />
                      Start Date
                    </label>
                    <input
                      type="date"
                      value={filters.start_date || ''}
                      onChange={(e) => setFilters({ ...filters, start_date: e.target.value || undefined })}
                      className="w-full px-3 py-2.5 bg-gray-800/80 border border-gray-700/50 rounded-lg text-white focus:outline-none focus:ring-2 focus:ring-cyan-500/50 focus:border-cyan-500/50 transition-all font-mono"
                    />
                  </div>
                  <div className="space-y-1.5">
                    <label className="block text-sm font-medium text-cyan-300/80 flex items-center gap-2">
                      <Calendar className="w-4 h-4" />
                      End Date
                    </label>
                    <input
                      type="date"
                      value={filters.end_date || ''}
                      onChange={(e) => setFilters({ ...filters, end_date: e.target.value || undefined })}
                      className="w-full px-3 py-2.5 bg-gray-800/80 border border-gray-700/50 rounded-lg text-white focus:outline-none focus:ring-2 focus:ring-cyan-500/50 focus:border-cyan-500/50 transition-all font-mono"
                    />
                  </div>
                </div>
              </div>
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Audit Logs Table */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.2 }}
        className="relative z-10 bg-gray-900/80 backdrop-blur-sm rounded-xl border border-gray-700/50 overflow-hidden shadow-xl"
      >
        <div className="absolute inset-0 bg-gradient-to-b from-cyan-500/5 to-transparent pointer-events-none" />
        <DataTable
          data={logs}
          columns={columns}
          loading={loading}
          height={600}
          sortState={sortState}
          onSortChange={setSortState}
          emptyMessage="No audit logs found"
        />
      </motion.div>

      {/* Expanded Row Details */}
      <AnimatePresence>
        {logs.map(log => (
          expandedRows.has(log.id) && (
            <motion.div
              key={`detail-${log.id}`}
              variants={detailsVariants}
              initial="hidden"
              animate="visible"
              exit="exit"
              className="relative z-10"
            >
              <div className="relative bg-gray-900/90 backdrop-blur-sm rounded-xl border border-cyan-500/20 overflow-hidden shadow-xl shadow-cyan-500/5">
                <ScanLine speed={15} color="rgba(0, 240, 255, 0.1)" />
                <div className="relative z-10 p-6 space-y-5">
                  {/* Header */}
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-3">
                      <div className="w-8 h-8 rounded-lg bg-cyan-500/20 border border-cyan-500/30 flex items-center justify-center">
                        <FileText className="w-4 h-4 text-cyan-400" />
                      </div>
                      <div>
                        <h4 className="text-lg font-semibold text-white">
                          Audit Log Details
                        </h4>
                        <span className="font-mono text-sm text-cyan-400/70">
                          #{log.id}
                        </span>
                      </div>
                    </div>
                    <motion.button
                      whileHover={{ scale: 1.1 }}
                      whileTap={{ scale: 0.9 }}
                      onClick={() => toggleRowExpanded(log.id)}
                      className="p-2 rounded-lg hover:bg-gray-800/50 text-gray-400 hover:text-white transition-colors"
                    >
                      <X className="w-5 h-5" />
                    </motion.button>
                  </div>

                  {/* Metadata Grid */}
                  <div className="grid grid-cols-2 gap-4">
                    <div className="p-3 bg-gray-800/50 rounded-lg border border-gray-700/50">
                      <div className="text-xs text-gray-500 uppercase tracking-wider mb-1">Organization</div>
                      <div className="text-white font-medium">{log.organization_name || `#${log.organization_id}`}</div>
                    </div>
                    <div className="p-3 bg-gray-800/50 rounded-lg border border-gray-700/50">
                      <div className="text-xs text-gray-500 uppercase tracking-wider mb-1">User Agent</div>
                      <div className="text-gray-300 text-xs font-mono break-all leading-relaxed max-h-16 overflow-auto">
                        {log.user_agent || '-'}
                      </div>
                    </div>
                  </div>

                  {/* Old Values */}
                  {log.old_values && Object.keys(log.old_values).length > 0 && (
                    <div className="space-y-2">
                      <div className="flex items-center gap-2 text-sm font-medium text-amber-400">
                        <ChevronUp className="w-4 h-4" />
                        Old Values
                      </div>
                      <div className="p-4 bg-gray-800/70 border border-amber-500/20 rounded-lg overflow-auto max-h-48">
                        <JsonHighlighter data={log.old_values} />
                      </div>
                    </div>
                  )}

                  {/* New Values */}
                  {log.new_values && Object.keys(log.new_values).length > 0 && (
                    <div className="space-y-2">
                      <div className="flex items-center gap-2 text-sm font-medium text-green-400">
                        <ChevronDown className="w-4 h-4" />
                        New Values
                      </div>
                      <div className="p-4 bg-gray-800/70 border border-green-500/20 rounded-lg overflow-auto max-h-48">
                        <JsonHighlighter data={log.new_values} />
                      </div>
                    </div>
                  )}

                  {/* Diff View (if both old and new values exist) */}
                  {log.old_values && log.new_values && Object.keys(log.old_values).length > 0 && Object.keys(log.new_values).length > 0 && (
                    <div className="space-y-2">
                      <div className="flex items-center gap-2 text-sm font-medium text-purple-400">
                        <Activity className="w-4 h-4" />
                        Changes Summary
                      </div>
                      <div className="p-4 bg-gray-800/70 border border-purple-500/20 rounded-lg">
                        <div className="space-y-2">
                          {Object.keys(log.new_values).map(key => {
                            const oldVal = log.old_values?.[key];
                            const newVal = log.new_values?.[key];
                            if (JSON.stringify(oldVal) !== JSON.stringify(newVal)) {
                              return (
                                <div key={key} className="flex items-start gap-2 text-sm">
                                  <span className="font-mono text-cyan-400 font-medium">{key}:</span>
                                  <span className="text-red-400/80 line-through">{JSON.stringify(oldVal)}</span>
                                  <span className="text-gray-500">-{'>'}</span>
                                  <span className="text-green-400">{JSON.stringify(newVal)}</span>
                                </div>
                              );
                            }
                            return null;
                          })}
                        </div>
                      </div>
                    </div>
                  )}

                  {/* Error Message */}
                  {log.error_message && (
                    <div className="space-y-2">
                      <div className="flex items-center gap-2 text-sm font-medium text-red-400">
                        <AlertTriangle className="w-4 h-4" />
                        Error Message
                      </div>
                      <div className="p-4 bg-red-500/10 border border-red-500/30 rounded-lg">
                        <p className="text-red-300 font-mono text-sm">{log.error_message}</p>
                      </div>
                    </div>
                  )}
                </div>
              </div>
            </motion.div>
          )
        ))}
      </AnimatePresence>

      {/* Pagination */}
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        transition={{ delay: 0.3 }}
        className="relative z-10 flex items-center justify-between text-sm"
      >
        <span className="text-gray-400 font-mono">
          Showing{' '}
          <span className="text-cyan-400">{(page - 1) * pageSize + 1}</span>
          {' - '}
          <span className="text-cyan-400">{Math.min(page * pageSize, totalLogs)}</span>
          {' of '}
          <span className="text-white font-semibold">{totalLogs.toLocaleString()}</span>
          {' logs'}
        </span>
        <div className="flex items-center gap-2">
          <motion.button
            whileHover={{ scale: 1.02 }}
            whileTap={{ scale: 0.98 }}
            onClick={() => setPage(p => Math.max(1, p - 1))}
            disabled={page === 1}
            className="px-4 py-2 bg-gray-800/80 border border-gray-700/50 rounded-lg text-gray-300 hover:text-white hover:border-cyan-500/30 transition-all disabled:opacity-50 disabled:cursor-not-allowed"
          >
            Previous
          </motion.button>
          <div className="px-4 py-2 bg-gray-800/50 border border-gray-700/30 rounded-lg font-mono">
            <span className="text-gray-400">Page </span>
            <span className="text-cyan-400">{page}</span>
            <span className="text-gray-400"> of </span>
            <span className="text-white">{Math.ceil(totalLogs / pageSize)}</span>
          </div>
          <motion.button
            whileHover={{ scale: 1.02 }}
            whileTap={{ scale: 0.98 }}
            onClick={() => setPage(p => p + 1)}
            disabled={page * pageSize >= totalLogs}
            className="px-4 py-2 bg-gray-800/80 border border-gray-700/50 rounded-lg text-gray-300 hover:text-white hover:border-cyan-500/30 transition-all disabled:opacity-50 disabled:cursor-not-allowed"
          >
            Next
          </motion.button>
        </div>
      </motion.div>
    </div>
  );
}

export default AuditLogsPage;
