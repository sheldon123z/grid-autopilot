// ============================================
// Grid AutoPilot - GMCP Data Source Manager (Optimized)
// ============================================
// Performance optimizations:
// - React.memo for card components
// - useMemo for filtered data and statistics
// - useCallback for event handlers

import { useState, useEffect, useCallback, useMemo, memo } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  Server,
  Plus,
  Search,
  Filter,
  RefreshCw,
  Play,
  Pause,
  Settings,
  Trash2,
  Activity,
  Database,
  Wifi,
  WifiOff,
  Clock,
  AlertTriangle,
  CheckCircle,
  ChevronDown,
  MoreVertical,
} from "lucide-react";
import { dataIngestionApi } from "../../api/client";
import { useAppStore } from "../../stores";
import type { DataSource } from "../../types";

// ============================================
// Protocol Icons & Colors
// ============================================

const protocolConfig: Record<string, { color: string; bgColor: string }> = {
  iec104: { color: "text-blue-400", bgColor: "bg-blue-400/10" },
  iec61850: { color: "text-emerald-400", bgColor: "bg-emerald-400/10" },
  dnp3: { color: "text-amber-400", bgColor: "bg-amber-400/10" },
  modbus: { color: "text-purple-400", bgColor: "bg-purple-400/10" },
};

const typeConfig: Record<string, { label: string; labelZh: string }> = {
  scada: { label: "SCADA", labelZh: "监控系统" },
  pmu: { label: "PMU", labelZh: "相量测量" },
  ems: { label: "EMS", labelZh: "能量管理" },
  dms: { label: "DMS", labelZh: "配电管理" },
  oms: { label: "OMS", labelZh: "停电管理" },
};

// ============================================
// Animation Variants
// ============================================

const containerVariants = {
  hidden: { opacity: 0 },
  visible: {
    opacity: 1,
    transition: { staggerChildren: 0.05 },
  },
};

const itemVariants = {
  hidden: { opacity: 0, y: 20 },
  visible: { opacity: 1, y: 0 },
};

// ============================================
// Data Source Card (memoized for performance)
// ============================================

interface DataSourceCardProps {
  source: DataSource;
  onToggle: (id: string, active: boolean) => void;
  onEdit: (source: DataSource) => void;
  onDelete: (id: string) => void;
}

const DataSourceCard = memo(function DataSourceCard({ source, onToggle, onEdit, onDelete }: DataSourceCardProps) {
  const { language } = useAppStore();
  const [menuOpen, setMenuOpen] = useState(false);

  const protocol = protocolConfig[source.protocol] || { color: "text-grid-muted", bgColor: "bg-grid-panel" };
  const type = typeConfig[source.type] || { label: source.type, labelZh: source.type };

  const statusColor =
    source.status === "active"
      ? "text-grid-success"
      : source.status === "error"
      ? "text-grid-danger"
      : "text-grid-muted";

  const statusBg =
    source.status === "active"
      ? "bg-grid-success/10"
      : source.status === "error"
      ? "bg-grid-danger/10"
      : "bg-grid-panel";

  const handleToggleClick = useCallback(() => {
    onToggle(source.id, source.status !== "active");
  }, [onToggle, source.id, source.status]);

  const handleEditClick = useCallback(() => {
    onEdit(source);
    setMenuOpen(false);
  }, [onEdit, source]);

  const handleDeleteClick = useCallback(() => {
    onDelete(source.id);
    setMenuOpen(false);
  }, [onDelete, source.id]);

  return (
    <motion.div
      variants={itemVariants}
      className="panel p-5 hover:border-grid-border-bright transition-colors"
    >
      {/* Header */}
      <div className="flex items-start justify-between mb-4">
        <div className="flex items-center gap-3">
          <div className={`p-2.5 rounded-xl ${protocol.bgColor}`}>
            <Server className={`w-5 h-5 ${protocol.color}`} />
          </div>
          <div>
            <h3 className="font-medium text-grid-text">{source.name}</h3>
            <div className="flex items-center gap-2 mt-0.5">
              <span className={`text-xs font-mono px-1.5 py-0.5 rounded ${protocol.bgColor} ${protocol.color}`}>
                {source.protocol.toUpperCase()}
              </span>
              <span className="text-xs text-grid-muted">
                {language === "zh" ? type.labelZh : type.label}
              </span>
            </div>
          </div>
        </div>

        {/* Actions Menu */}
        <div className="relative">
          <button
            onClick={() => setMenuOpen(!menuOpen)}
            className="p-1.5 rounded-lg text-grid-muted hover:text-grid-text hover:bg-grid-panel transition-colors"
          >
            <MoreVertical className="w-4 h-4" />
          </button>

          <AnimatePresence>
            {menuOpen && (
              <>
                <div className="fixed inset-0 z-10" onClick={() => setMenuOpen(false)} />
                <motion.div
                  initial={{ opacity: 0, scale: 0.95 }}
                  animate={{ opacity: 1, scale: 1 }}
                  exit={{ opacity: 0, scale: 0.95 }}
                  className="absolute right-0 top-full mt-1 w-40 bg-grid-elevated border border-grid-border rounded-lg shadow-elevated z-20 overflow-hidden"
                >
                  <button
                    onClick={handleEditClick}
                    className="w-full flex items-center gap-2 px-3 py-2 text-sm text-grid-text hover:bg-grid-panel transition-colors"
                  >
                    <Settings className="w-4 h-4" />
                    {language === "zh" ? "配置" : "Configure"}
                  </button>
                  <button
                    onClick={handleDeleteClick}
                    className="w-full flex items-center gap-2 px-3 py-2 text-sm text-grid-danger hover:bg-grid-danger/10 transition-colors"
                  >
                    <Trash2 className="w-4 h-4" />
                    {language === "zh" ? "删除" : "Delete"}
                  </button>
                </motion.div>
              </>
            )}
          </AnimatePresence>
        </div>
      </div>

      {/* Status & Metrics */}
      <div className="space-y-3">
        {/* Status */}
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            {source.status === "active" ? (
              <Wifi className={`w-4 h-4 ${statusColor}`} />
            ) : source.status === "error" ? (
              <AlertTriangle className={`w-4 h-4 ${statusColor}`} />
            ) : (
              <WifiOff className={`w-4 h-4 ${statusColor}`} />
            )}
            <span className={`text-sm ${statusColor}`}>
              {source.status === "active"
                ? language === "zh" ? "运行中" : "Active"
                : source.status === "error"
                ? language === "zh" ? "错误" : "Error"
                : language === "zh" ? "已停止" : "Inactive"}
            </span>
          </div>
          <button
            onClick={handleToggleClick}
            className={`
              p-2 rounded-lg transition-colors
              ${source.status === "active" ? "bg-grid-success/10 text-grid-success" : "bg-grid-panel text-grid-muted hover:text-grid-text"}
            `}
          >
            {source.status === "active" ? <Pause className="w-4 h-4" /> : <Play className="w-4 h-4" />}
          </button>
        </div>

        {/* Metrics */}
        <div className="grid grid-cols-2 gap-3">
          <div className="p-3 rounded-lg bg-grid-panel">
            <div className="flex items-center gap-2 text-grid-muted mb-1">
              <Activity className="w-3.5 h-3.5" />
              <span className="text-xs">{language === "zh" ? "数据点/秒" : "Points/sec"}</span>
            </div>
            <span className="text-lg font-display font-bold text-grid-text">
              {source.dataPointsPerSecond.toLocaleString()}
            </span>
          </div>
          <div className="p-3 rounded-lg bg-grid-panel">
            <div className="flex items-center gap-2 text-grid-muted mb-1">
              <AlertTriangle className="w-3.5 h-3.5" />
              <span className="text-xs">{language === "zh" ? "错误数" : "Errors"}</span>
            </div>
            <span className={`text-lg font-display font-bold ${source.errorCount > 0 ? "text-grid-danger" : "text-grid-text"}`}>
              {source.errorCount}
            </span>
          </div>
        </div>

        {/* Connection Info */}
        <div className="pt-3 border-t border-grid-border">
          <div className="flex items-center justify-between text-xs">
            <span className="text-grid-muted">{language === "zh" ? "端点" : "Endpoint"}</span>
            <span className="font-mono text-grid-dim truncate max-w-[180px]">{source.endpoint}</span>
          </div>
          <div className="flex items-center justify-between text-xs mt-2">
            <span className="text-grid-muted">{language === "zh" ? "最后数据" : "Last Data"}</span>
            <span className="text-grid-dim">
              {new Date(source.lastDataTime).toLocaleTimeString()}
            </span>
          </div>
        </div>
      </div>
    </motion.div>
  );
});

// ============================================
// Add Data Source Modal
// ============================================

interface AddDataSourceModalProps {
  open: boolean;
  onClose: () => void;
  onSubmit: (data: Partial<DataSource>) => void;
}

function AddDataSourceModal({ open, onClose, onSubmit }: AddDataSourceModalProps) {
  const { language } = useAppStore();
  const [formData, setFormData] = useState({
    name: "",
    type: "scada" as DataSource["type"],
    protocol: "iec104" as DataSource["protocol"],
    endpoint: "",
  });

  if (!open) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center">
      <div className="absolute inset-0 bg-black/60 backdrop-blur-sm" onClick={onClose} />
      <motion.div
        initial={{ opacity: 0, scale: 0.95 }}
        animate={{ opacity: 1, scale: 1 }}
        exit={{ opacity: 0, scale: 0.95 }}
        className="relative w-full max-w-md bg-grid-elevated border border-grid-border rounded-2xl shadow-elevated p-6"
      >
        <h2 className="text-lg font-display font-bold text-grid-text mb-6">
          {language === "zh" ? "添加数据源" : "Add Data Source"}
        </h2>

        <div className="space-y-4">
          <div>
            <label className="block text-sm text-grid-muted mb-2">
              {language === "zh" ? "名称" : "Name"}
            </label>
            <input
              type="text"
              value={formData.name}
              onChange={(e) => setFormData({ ...formData, name: e.target.value })}
              className="input-field"
              placeholder={language === "zh" ? "输入数据源名称" : "Enter data source name"}
            />
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-sm text-grid-muted mb-2">
                {language === "zh" ? "类型" : "Type"}
              </label>
              <select
                value={formData.type}
                onChange={(e) => setFormData({ ...formData, type: e.target.value as DataSource["type"] })}
                className="input-field"
              >
                {Object.entries(typeConfig).map(([key, config]) => (
                  <option key={key} value={key}>
                    {language === "zh" ? config.labelZh : config.label}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-sm text-grid-muted mb-2">
                {language === "zh" ? "协议" : "Protocol"}
              </label>
              <select
                value={formData.protocol}
                onChange={(e) => setFormData({ ...formData, protocol: e.target.value as DataSource["protocol"] })}
                className="input-field"
              >
                <option value="iec104">IEC 104</option>
                <option value="iec61850">IEC 61850</option>
                <option value="dnp3">DNP3</option>
                <option value="modbus">Modbus</option>
              </select>
            </div>
          </div>

          <div>
            <label className="block text-sm text-grid-muted mb-2">
              {language === "zh" ? "端点地址" : "Endpoint"}
            </label>
            <input
              type="text"
              value={formData.endpoint}
              onChange={(e) => setFormData({ ...formData, endpoint: e.target.value })}
              className="input-field"
              placeholder="192.168.1.100:2404"
            />
          </div>
        </div>

        <div className="flex items-center justify-end gap-3 mt-6">
          <button onClick={onClose} className="btn-secondary">
            {language === "zh" ? "取消" : "Cancel"}
          </button>
          <button
            onClick={() => {
              onSubmit(formData);
              onClose();
            }}
            className="btn-primary"
          >
            {language === "zh" ? "添加" : "Add"}
          </button>
        </div>
      </motion.div>
    </div>
  );
}

// ============================================
// Data Source Manager Page
// ============================================

export function DataSourceManager() {
  const { language } = useAppStore();
  const [dataSources, setDataSources] = useState<DataSource[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState("");
  const [typeFilter, setTypeFilter] = useState<string | null>(null);
  const [addModalOpen, setAddModalOpen] = useState(false);

  // Fetch data sources
  useEffect(() => {
    const fetchSources = async () => {
      try {
        const sources = await dataIngestionApi.getSources();
        // Check if response indicates service not implemented
        if (sources && typeof sources === 'object' && 'serviceNotImplemented' in sources) {
          console.log("[DataSourceManager] Service not implemented, using mock data");
          // Use mock data since service is not available
          setDataSources(getMockDataSources());
          return;
        }
        setDataSources(Array.isArray(sources) ? sources : []);
      } catch (error) {
        console.error("[DataSourceManager] Failed to fetch data sources:", error);
        // Always fallback to mock data on error
        setDataSources(getMockDataSources());
      }
    };
    fetchSources();
  }, []);

  // Extracted mock data generator function
  const getMockDataSources = (): DataSource[] => [
    {
      id: "1",
      name: "主站SCADA接入",
      type: "scada",
      protocol: "iec104",
      status: "active",
      endpoint: "192.168.1.100:2404",
      lastDataTime: new Date().toISOString(),
      dataPointsPerSecond: 1250,
      errorCount: 0,
      config: {},
    },
    {
      id: "2",
      name: "PMU实时采集",
      type: "pmu",
      protocol: "iec61850",
      status: "active",
      endpoint: "192.168.1.101:102",
      lastDataTime: new Date().toISOString(),
      dataPointsPerSecond: 4800,
      errorCount: 2,
      config: {},
    },
    {
      id: "3",
      name: "EMS能量管理",
      type: "ems",
      protocol: "dnp3",
      status: "inactive",
      endpoint: "192.168.1.102:20000",
      lastDataTime: new Date(Date.now() - 3600000).toISOString(),
      dataPointsPerSecond: 0,
      errorCount: 0,
      config: {},
    },
    {
      id: "4",
      name: "配电自动化",
      type: "dms",
      protocol: "iec104",
      status: "active",
      endpoint: "192.168.2.50:2404",
      lastDataTime: new Date().toISOString(),
      dataPointsPerSecond: 860,
      errorCount: 0,
      config: {},
    },
    {
      id: "5",
      name: "Modbus RTU采集",
      type: "scada",
      protocol: "modbus",
      status: "error",
      endpoint: "192.168.1.200:502",
      lastDataTime: new Date(Date.now() - 1800000).toISOString(),
      dataPointsPerSecond: 0,
      errorCount: 15,
      config: {},
    },
  ];

  // Filter data sources with memoization for performance
  const filteredSources = useMemo(() => {
    if (!dataSources || !Array.isArray(dataSources)) return [];
    return dataSources.filter((source) => {
      const matchesSearch =
        source.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
        source.endpoint.toLowerCase().includes(searchQuery.toLowerCase());
      const matchesType = !typeFilter || source.type === typeFilter;
      return matchesSearch && matchesType;
    });
  }, [dataSources, searchQuery, typeFilter]);

  const stats = useMemo(() => {
    if (!dataSources || !Array.isArray(dataSources)) {
      return { total: 0, active: 0, inactive: 0, error: 0, totalThroughput: 0 };
    }
    return {
      total: dataSources.length,
      active: dataSources.filter((s) => s.status === "active").length,
      inactive: dataSources.filter((s) => s.status === "inactive").length,
      error: dataSources.filter((s) => s.status === "error").length,
      totalThroughput: dataSources.reduce((sum, s) => sum + s.dataPointsPerSecond, 0),
    };
  }, [dataSources]);

  const handleToggle = useCallback(async (id: string, active: boolean) => {
    try {
      if (active) {
        await dataIngestionApi.startSource(id);
      } else {
        await dataIngestionApi.stopSource(id);
      }
      setDataSources((prev) =>
        prev.map((s) =>
          s.id === id ? { ...s, status: active ? "active" : "inactive" } : s
        )
      );
    } catch (error) {
      console.error("[DataSourceManager] Failed to toggle source:", error);
      // Update local state anyway for demo purposes
      setDataSources((prev) =>
        prev.map((s) =>
          s.id === id ? { ...s, status: active ? "active" : "inactive" } : s
        )
      );
    }
  }, []);

  const handleDelete = useCallback(async (id: string) => {
    // In real app, show confirmation dialog
    setDataSources((prev) => prev.filter((s) => s.id !== id));
  }, []);

  const handleAdd = useCallback((data: Partial<DataSource>) => {
    const newSource: DataSource = {
      id: Date.now().toString(),
      name: data.name || "New Source",
      type: data.type || "scada",
      protocol: data.protocol || "iec104",
      status: "inactive",
      endpoint: data.endpoint || "",
      lastDataTime: new Date().toISOString(),
      dataPointsPerSecond: 0,
      errorCount: 0,
      config: {},
    };
    setDataSources((prev) => [...prev, newSource]);
  }, []);

  const handleEdit = useCallback((s: DataSource) => {
    console.log("Edit:", s);
  }, []);

  return (
    <motion.div
      variants={containerVariants}
      initial="hidden"
      animate="visible"
      className="space-y-6"
    >
      {/* Page Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-display font-bold text-grid-text">
            {language === "zh" ? "数据源管理" : "Data Source Manager"}
          </h1>
          <p className="text-sm text-grid-muted mt-1">
            {language === "zh"
              ? "管理多协议数据接入源（SCADA、PMU、EMS、DMS）"
              : "Manage multi-protocol data sources (SCADA, PMU, EMS, DMS)"}
          </p>
        </div>
        <button onClick={() => setAddModalOpen(true)} className="btn-primary">
          <Plus className="w-4 h-4" />
          {language === "zh" ? "添加数据源" : "Add Source"}
        </button>
      </div>

      {/* Statistics */}
      <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
        <motion.div variants={itemVariants} className="panel p-4">
          <div className="flex items-center gap-2 text-grid-muted mb-2">
            <Database className="w-4 h-4" />
            <span className="text-xs">{language === "zh" ? "总数" : "Total"}</span>
          </div>
          <span className="text-2xl font-display font-bold text-grid-text">{stats.total}</span>
        </motion.div>
        <motion.div variants={itemVariants} className="panel p-4">
          <div className="flex items-center gap-2 text-grid-success mb-2">
            <CheckCircle className="w-4 h-4" />
            <span className="text-xs">{language === "zh" ? "运行中" : "Active"}</span>
          </div>
          <span className="text-2xl font-display font-bold text-grid-success">{stats.active}</span>
        </motion.div>
        <motion.div variants={itemVariants} className="panel p-4">
          <div className="flex items-center gap-2 text-grid-muted mb-2">
            <Pause className="w-4 h-4" />
            <span className="text-xs">{language === "zh" ? "已停止" : "Inactive"}</span>
          </div>
          <span className="text-2xl font-display font-bold text-grid-muted">{stats.inactive}</span>
        </motion.div>
        <motion.div variants={itemVariants} className="panel p-4">
          <div className="flex items-center gap-2 text-grid-danger mb-2">
            <AlertTriangle className="w-4 h-4" />
            <span className="text-xs">{language === "zh" ? "错误" : "Error"}</span>
          </div>
          <span className="text-2xl font-display font-bold text-grid-danger">{stats.error}</span>
        </motion.div>
        <motion.div variants={itemVariants} className="panel p-4">
          <div className="flex items-center gap-2 text-grid-accent mb-2">
            <Activity className="w-4 h-4" />
            <span className="text-xs">{language === "zh" ? "总吞吐量" : "Throughput"}</span>
          </div>
          <span className="text-2xl font-display font-bold text-grid-accent">
            {stats.totalThroughput.toLocaleString()}
          </span>
        </motion.div>
      </div>

      {/* Filters */}
      <div className="flex items-center gap-4">
        <div className="relative flex-1 max-w-md">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-grid-muted" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="input-field pl-10"
            placeholder={language === "zh" ? "搜索数据源..." : "Search data sources..."}
          />
        </div>

        <select
          value={typeFilter || ""}
          onChange={(e) => setTypeFilter(e.target.value || null)}
          className="input-field w-40"
        >
          <option value="">{language === "zh" ? "所有类型" : "All Types"}</option>
          {Object.entries(typeConfig).map(([key, config]) => (
            <option key={key} value={key}>
              {language === "zh" ? config.labelZh : config.label}
            </option>
          ))}
        </select>

        <button className="btn-secondary">
          <RefreshCw className="w-4 h-4" />
          {language === "zh" ? "刷新" : "Refresh"}
        </button>
      </div>

      {/* Data Source Grid */}
      {loading ? (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {[...Array(6)].map((_, i) => (
            <div key={i} className="panel p-5 animate-pulse">
              <div className="flex items-center gap-3 mb-4">
                <div className="w-10 h-10 rounded-xl bg-grid-panel" />
                <div className="flex-1">
                  <div className="h-4 w-32 bg-grid-panel rounded" />
                  <div className="h-3 w-24 bg-grid-panel rounded mt-2" />
                </div>
              </div>
              <div className="space-y-3">
                <div className="h-8 bg-grid-panel rounded" />
                <div className="grid grid-cols-2 gap-3">
                  <div className="h-16 bg-grid-panel rounded" />
                  <div className="h-16 bg-grid-panel rounded" />
                </div>
              </div>
            </div>
          ))}
        </div>
      ) : filteredSources.length === 0 ? (
        <div className="panel p-12 text-center">
          <Database className="w-12 h-12 text-grid-muted mx-auto mb-4" />
          <h3 className="text-lg font-medium text-grid-text mb-2">
            {language === "zh" ? "没有找到数据源" : "No Data Sources Found"}
          </h3>
          <p className="text-sm text-grid-muted mb-4">
            {language === "zh"
              ? "尝试调整搜索条件或添加新的数据源"
              : "Try adjusting your search or add a new data source"}
          </p>
          <button onClick={() => setAddModalOpen(true)} className="btn-primary">
            <Plus className="w-4 h-4" />
            {language === "zh" ? "添加数据源" : "Add Source"}
          </button>
        </div>
      ) : (
        <motion.div
          variants={containerVariants}
          className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4"
        >
          {filteredSources.map((source) => (
            <DataSourceCard
              key={source.id}
              source={source}
              onToggle={handleToggle}
              onEdit={handleEdit}
              onDelete={handleDelete}
            />
          ))}
        </motion.div>
      )}

      {/* Add Modal */}
      <AnimatePresence>
        {addModalOpen && (
          <AddDataSourceModal
            open={addModalOpen}
            onClose={() => setAddModalOpen(false)}
            onSubmit={handleAdd}
          />
        )}
      </AnimatePresence>
    </motion.div>
  );
}

export default DataSourceManager;
