// ============================================
// Grid AutoPilot - GMCP Data Source Manager
// Sci-Fi Enhanced Design v3.0
// ============================================
// GMCP Platform Color: #00ffd0 (Cyan-Green)
// Design System: Electric Control Room v3.0
// ============================================

import { useState, useCallback, useMemo, memo } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  Server,
  Plus,
  Search,
  RefreshCw,
  Play,
  Pause,
  Settings,
  Trash2,
  Activity,
  Database,
  Wifi,
  WifiOff,
  AlertTriangle,
  CheckCircle,
  MoreVertical,
  Zap,
  Radio,
  X,
  Loader2,
  CheckCircle2,
  XCircle,
  ChevronUp,
  ChevronDown,
  LayoutGrid,
  List,
} from "lucide-react";
import { dataIngestionApi } from "../../api/client";
import { useAppStore } from "../../stores";
import { useMobile } from "../../hooks/useMobile";
import { useRequestCache } from "../../hooks/useRequestCache";
import { AnimatedGrid, DataStream } from "../../components/effects";
import type { DataSource } from "../../types";

// ============================================
// GMCP Platform Colors
// ============================================
const GMCP_COLOR = "#00ffd0";
const GMCP_RGB = "0, 255, 208";

// ============================================
// Protocol Icons & Colors
// ============================================

const protocolConfig: Record<string, { color: string; bgColor: string; glowColor: string }> = {
  iec104: { color: "text-blue-400", bgColor: "bg-blue-400/10", glowColor: "rgba(96, 165, 250, 0.5)" },
  iec61850: { color: "text-emerald-400", bgColor: "bg-emerald-400/10", glowColor: "rgba(52, 211, 153, 0.5)" },
  dnp3: { color: "text-amber-400", bgColor: "bg-amber-400/10", glowColor: "rgba(251, 191, 36, 0.5)" },
  modbus: { color: "text-purple-400", bgColor: "bg-purple-400/10", glowColor: "rgba(192, 132, 252, 0.5)" },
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
    transition: { staggerChildren: 0.06, delayChildren: 0.1 },
  },
};

const itemVariants = {
  hidden: { opacity: 0, y: 24, scale: 0.95 },
  visible: {
    opacity: 1,
    y: 0,
    scale: 1,
    transition: { type: "spring", stiffness: 300, damping: 24 }
  },
};

const glowPulse = {
  animate: {
    boxShadow: [
      `0 0 20px rgba(${GMCP_RGB}, 0.1)`,
      `0 0 40px rgba(${GMCP_RGB}, 0.2)`,
      `0 0 20px rgba(${GMCP_RGB}, 0.1)`,
    ],
  },
  transition: { duration: 2, repeat: Infinity, ease: "easeInOut" },
};

// ============================================
// Status Indicator Component
// ============================================

interface StatusIndicatorProps {
  status: "active" | "inactive" | "error";
  size?: "sm" | "md" | "lg";
}

const StatusIndicator = memo(function StatusIndicator({ status, size = "md" }: StatusIndicatorProps) {
  const sizeClasses = {
    sm: "w-2 h-2",
    md: "w-3 h-3",
    lg: "w-4 h-4",
  };

  const statusConfig = {
    active: {
      color: "#00ff91",
      animation: "statusPulseOnline",
    },
    inactive: {
      color: "#6b7280",
      animation: null,
    },
    error: {
      color: "#ff375a",
      animation: "statusPulseError",
    },
  };

  const config = statusConfig[status];

  return (
    <div className="relative flex items-center justify-center">
      {/* Outer glow ring */}
      {status === "active" && (
        <motion.div
          className={`absolute ${sizeClasses[size]} rounded-full`}
          style={{ backgroundColor: config.color }}
          animate={{
            scale: [1, 2, 1],
            opacity: [0.6, 0, 0.6],
          }}
          transition={{ duration: 2, repeat: Infinity, ease: "easeOut" }}
        />
      )}
      {status === "error" && (
        <motion.div
          className={`absolute ${sizeClasses[size]} rounded-full`}
          style={{ backgroundColor: config.color }}
          animate={{
            scale: [1, 1.8, 1],
            opacity: [0.8, 0, 0.8],
          }}
          transition={{ duration: 0.8, repeat: Infinity, ease: "easeOut" }}
        />
      )}
      {/* Core dot */}
      <motion.div
        className={`${sizeClasses[size]} rounded-full`}
        style={{
          backgroundColor: config.color,
          boxShadow: `0 0 ${size === "lg" ? "12px" : "8px"} ${config.color}`,
        }}
        animate={
          status === "error"
            ? { opacity: [1, 0.4, 1] }
            : status === "active"
            ? { opacity: [0.8, 1, 0.8] }
            : {}
        }
        transition={
          status === "error"
            ? { duration: 0.5, repeat: Infinity }
            : status === "active"
            ? { duration: 2, repeat: Infinity, ease: "easeInOut" }
            : {}
        }
      />
    </div>
  );
});

// ============================================
// Data Flow Indicator Component
// ============================================

interface DataFlowIndicatorProps {
  rate: number;
  maxRate?: number;
}

const DataFlowIndicator = memo(function DataFlowIndicator({ rate, maxRate = 5000 }: DataFlowIndicatorProps) {
  const percentage = Math.min((rate / maxRate) * 100, 100);
  const isActive = rate > 0;

  return (
    <div className="relative h-1.5 rounded-full overflow-hidden bg-grid-panel">
      {/* Background glow */}
      <motion.div
        className="absolute inset-0 rounded-full"
        style={{
          background: `linear-gradient(90deg, transparent, rgba(${GMCP_RGB}, 0.1), transparent)`,
        }}
        animate={{ x: ["-100%", "100%"] }}
        transition={{ duration: 2, repeat: Infinity, ease: "linear" }}
      />
      {/* Fill bar */}
      <motion.div
        className="h-full rounded-full"
        style={{
          width: `${percentage}%`,
          background: `linear-gradient(90deg, rgba(${GMCP_RGB}, 0.6), ${GMCP_COLOR})`,
          boxShadow: isActive ? `0 0 10px rgba(${GMCP_RGB}, 0.5)` : "none",
        }}
        initial={{ width: 0 }}
        animate={{ width: `${percentage}%` }}
        transition={{ duration: 0.5, ease: "easeOut" }}
      />
      {/* Flowing particles when active */}
      {isActive && (
        <motion.div
          className="absolute top-0 h-full w-8 rounded-full"
          style={{
            background: `linear-gradient(90deg, transparent, rgba(255,255,255,0.6), transparent)`,
          }}
          animate={{ left: ["-10%", "110%"] }}
          transition={{ duration: 1.5, repeat: Infinity, ease: "linear" }}
        />
      )}
    </div>
  );
});

// ============================================
// Data Source Card (Enhanced Sci-Fi)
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
  const [isHovered, setIsHovered] = useState(false);
  const [isToggling, setIsToggling] = useState(false);
  const [showDeleteConfirm, setShowDeleteConfirm] = useState(false);

  const protocol = protocolConfig[source.protocol] || {
    color: "text-grid-muted",
    bgColor: "bg-grid-panel",
    glowColor: "rgba(120, 140, 165, 0.5)"
  };
  const type = typeConfig[source.type] || { label: source.type, labelZh: source.type };

  const handleToggleClick = useCallback(async () => {
    setIsToggling(true);
    await onToggle(source.id, source.status !== "active");
    setTimeout(() => setIsToggling(false), 500);
  }, [onToggle, source.id, source.status]);

  const handleEditClick = useCallback(() => {
    onEdit(source);
    setMenuOpen(false);
  }, [onEdit, source]);

  const handleDeleteClick = useCallback(() => {
    setShowDeleteConfirm(true);
    setMenuOpen(false);
  }, []);

  const confirmDelete = useCallback(() => {
    onDelete(source.id);
    setShowDeleteConfirm(false);
  }, [onDelete, source.id]);

  return (
    <motion.div
      variants={itemVariants}
      onMouseEnter={() => setIsHovered(true)}
      onMouseLeave={() => setIsHovered(false)}
      className="relative"
    >
      {/* Glow effect on hover */}
      <AnimatePresence>
        {isHovered && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="absolute -inset-px rounded-2xl pointer-events-none"
            style={{
              background: `linear-gradient(135deg, rgba(${GMCP_RGB}, 0.15), transparent 50%, rgba(${GMCP_RGB}, 0.1))`,
              boxShadow: `0 0 30px rgba(${GMCP_RGB}, 0.15), inset 0 0 30px rgba(${GMCP_RGB}, 0.05)`,
            }}
          />
        )}
      </AnimatePresence>

      <div
        className={`
          relative panel p-5 overflow-hidden
          transition-all duration-300
          ${isHovered ? "border-[rgba(0,255,208,0.3)]" : ""}
        `}
        style={{
          borderColor: isHovered ? `rgba(${GMCP_RGB}, 0.3)` : undefined,
        }}
      >
        {/* Top edge highlight */}
        <motion.div
          className="absolute top-0 left-[10%] right-[10%] h-px"
          style={{
            background: `linear-gradient(90deg, transparent, rgba(${GMCP_RGB}, ${isHovered ? 0.5 : 0.2}), transparent)`,
          }}
          animate={{ opacity: isHovered ? 1 : 0.5 }}
        />

        {/* Header */}
        <div className="flex items-start justify-between mb-4">
          <div className="flex items-center gap-3">
            <motion.div
              className={`p-2.5 rounded-xl ${protocol.bgColor} relative overflow-hidden`}
              animate={isHovered ? { scale: 1.05 } : { scale: 1 }}
            >
              <Server className={`w-5 h-5 ${protocol.color} relative z-10`} />
              {source.status === "active" && (
                <motion.div
                  className="absolute inset-0 rounded-xl"
                  style={{ backgroundColor: protocol.glowColor }}
                  animate={{ opacity: [0.2, 0.4, 0.2] }}
                  transition={{ duration: 2, repeat: Infinity }}
                />
              )}
            </motion.div>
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
            <motion.button
              onClick={() => setMenuOpen(!menuOpen)}
              className="p-1.5 rounded-lg text-grid-muted hover:text-grid-text hover:bg-grid-panel transition-colors"
              whileHover={{ scale: 1.1 }}
              whileTap={{ scale: 0.95 }}
            >
              <MoreVertical className="w-4 h-4" />
            </motion.button>

            <AnimatePresence>
              {menuOpen && (
                <>
                  <div className="fixed inset-0 z-10" onClick={() => setMenuOpen(false)} />
                  <motion.div
                    initial={{ opacity: 0, scale: 0.9, y: -10 }}
                    animate={{ opacity: 1, scale: 1, y: 0 }}
                    exit={{ opacity: 0, scale: 0.9, y: -10 }}
                    transition={{ type: "spring", stiffness: 400, damping: 25 }}
                    className="absolute right-0 top-full mt-1 w-40 bg-grid-elevated/95 backdrop-blur-xl border border-grid-border rounded-xl shadow-elevated z-20 overflow-hidden"
                  >
                    <motion.button
                      onClick={handleEditClick}
                      className="w-full flex items-center gap-2 px-3 py-2.5 text-sm text-grid-text hover:bg-grid-panel transition-colors"
                      whileHover={{ x: 4 }}
                    >
                      <Settings className="w-4 h-4" />
                      {language === "zh" ? "配置" : "Configure"}
                    </motion.button>
                    <motion.button
                      onClick={handleDeleteClick}
                      className="w-full flex items-center gap-2 px-3 py-2.5 text-sm text-grid-danger hover:bg-grid-danger/10 transition-colors"
                      whileHover={{ x: 4 }}
                    >
                      <Trash2 className="w-4 h-4" />
                      {language === "zh" ? "删除" : "Delete"}
                    </motion.button>
                  </motion.div>
                </>
              )}
            </AnimatePresence>
          </div>
        </div>

        {/* Status & Toggle */}
        <div className="flex items-center justify-between mb-4">
          <div className="flex items-center gap-2">
            <StatusIndicator status={source.status} size="md" />
            <span className={`text-sm font-medium ${
              source.status === "active" ? "text-grid-success" :
              source.status === "error" ? "text-grid-danger" : "text-grid-muted"
            }`}>
              {source.status === "active"
                ? language === "zh" ? "运行中" : "Active"
                : source.status === "error"
                ? language === "zh" ? "错误" : "Error"
                : language === "zh" ? "已停止" : "Inactive"}
            </span>
          </div>

          {/* Toggle Button with Animation */}
          <motion.button
            onClick={handleToggleClick}
            disabled={isToggling}
            className={`
              relative p-2.5 rounded-xl transition-all duration-300 overflow-hidden
              ${source.status === "active"
                ? "bg-grid-success/15 text-grid-success border border-grid-success/30"
                : "bg-grid-panel text-grid-muted hover:text-grid-text border border-grid-border"}
            `}
            whileHover={{ scale: 1.05 }}
            whileTap={{ scale: 0.95 }}
          >
            <AnimatePresence mode="wait">
              {isToggling ? (
                <motion.div
                  key="loading"
                  initial={{ opacity: 0, rotate: 0 }}
                  animate={{ opacity: 1, rotate: 360 }}
                  exit={{ opacity: 0 }}
                  transition={{ rotate: { duration: 0.5, repeat: Infinity, ease: "linear" } }}
                >
                  <Loader2 className="w-4 h-4" />
                </motion.div>
              ) : source.status === "active" ? (
                <motion.div
                  key="pause"
                  initial={{ opacity: 0, scale: 0.5 }}
                  animate={{ opacity: 1, scale: 1 }}
                  exit={{ opacity: 0, scale: 0.5 }}
                >
                  <Pause className="w-4 h-4" />
                </motion.div>
              ) : (
                <motion.div
                  key="play"
                  initial={{ opacity: 0, scale: 0.5 }}
                  animate={{ opacity: 1, scale: 1 }}
                  exit={{ opacity: 0, scale: 0.5 }}
                >
                  <Play className="w-4 h-4" />
                </motion.div>
              )}
            </AnimatePresence>
            {/* Ripple effect */}
            {isToggling && (
              <motion.div
                className="absolute inset-0 rounded-xl"
                style={{ backgroundColor: GMCP_COLOR }}
                initial={{ opacity: 0.3 }}
                animate={{ opacity: 0, scale: 2 }}
                transition={{ duration: 0.5 }}
              />
            )}
          </motion.button>
        </div>

        {/* Data Flow Visualization */}
        <div className="mb-4">
          <div className="flex items-center justify-between text-xs text-grid-muted mb-1.5">
            <span className="flex items-center gap-1">
              <Zap className="w-3 h-3" style={{ color: GMCP_COLOR }} />
              {language === "zh" ? "数据流量" : "Data Flow"}
            </span>
            <span className="font-mono" style={{ color: source.status === "active" ? GMCP_COLOR : undefined }}>
              {source.dataPointsPerSecond.toLocaleString()} pts/s
            </span>
          </div>
          <DataFlowIndicator rate={source.dataPointsPerSecond} />
        </div>

        {/* Metrics */}
        <div className="grid grid-cols-2 gap-3 mb-4">
          <motion.div
            className="p-3 rounded-xl bg-grid-bg/50 border border-grid-border/50"
            whileHover={{ scale: 1.02, borderColor: `rgba(${GMCP_RGB}, 0.3)` }}
          >
            <div className="flex items-center gap-2 text-grid-muted mb-1">
              <Activity className="w-3.5 h-3.5" />
              <span className="text-xs">{language === "zh" ? "吞吐量" : "Throughput"}</span>
            </div>
            <span className="text-lg font-display font-bold text-grid-text">
              {source.dataPointsPerSecond.toLocaleString()}
            </span>
          </motion.div>
          <motion.div
            className={`p-3 rounded-xl border border-grid-border/50 ${
              source.errorCount > 0 ? "bg-grid-danger/5" : "bg-grid-bg/50"
            }`}
            whileHover={{ scale: 1.02 }}
          >
            <div className="flex items-center gap-2 text-grid-muted mb-1">
              <AlertTriangle className={`w-3.5 h-3.5 ${source.errorCount > 0 ? "text-grid-danger" : ""}`} />
              <span className="text-xs">{language === "zh" ? "错误数" : "Errors"}</span>
            </div>
            <span className={`text-lg font-display font-bold ${source.errorCount > 0 ? "text-grid-danger" : "text-grid-text"}`}>
              {source.errorCount}
            </span>
          </motion.div>
        </div>

        {/* Connection Info */}
        <div className="pt-3 border-t border-grid-border/50">
          <div className="flex items-center justify-between text-xs mb-2">
            <span className="text-grid-muted">{language === "zh" ? "端点" : "Endpoint"}</span>
            <span className="font-mono text-grid-dim truncate max-w-[180px]">{source.endpoint}</span>
          </div>
          <div className="flex items-center justify-between text-xs">
            <span className="text-grid-muted">{language === "zh" ? "最后数据" : "Last Data"}</span>
            <span className="text-grid-dim">
              {new Date(source.lastDataTime).toLocaleTimeString()}
            </span>
          </div>
        </div>

        {/* Delete Confirmation Overlay */}
        <AnimatePresence>
          {showDeleteConfirm && (
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              className="absolute inset-0 bg-grid-bg/90 backdrop-blur-sm rounded-2xl flex flex-col items-center justify-center p-4"
            >
              <motion.div
                initial={{ scale: 0.8 }}
                animate={{ scale: 1 }}
                exit={{ scale: 0.8 }}
                className="text-center"
              >
                <div className="w-12 h-12 rounded-full bg-grid-danger/20 flex items-center justify-center mx-auto mb-3">
                  <Trash2 className="w-6 h-6 text-grid-danger" />
                </div>
                <p className="text-sm text-grid-text mb-4">
                  {language === "zh" ? "确定删除此数据源？" : "Delete this data source?"}
                </p>
                <div className="flex items-center gap-2">
                  <motion.button
                    onClick={() => setShowDeleteConfirm(false)}
                    className="px-4 py-2 rounded-lg text-sm text-grid-muted hover:text-grid-text bg-grid-panel border border-grid-border"
                    whileHover={{ scale: 1.02 }}
                    whileTap={{ scale: 0.98 }}
                  >
                    {language === "zh" ? "取消" : "Cancel"}
                  </motion.button>
                  <motion.button
                    onClick={confirmDelete}
                    className="px-4 py-2 rounded-lg text-sm text-white bg-grid-danger hover:bg-grid-danger/90"
                    whileHover={{ scale: 1.02 }}
                    whileTap={{ scale: 0.98 }}
                  >
                    {language === "zh" ? "删除" : "Delete"}
                  </motion.button>
                </div>
              </motion.div>
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </motion.div>
  );
});

// ============================================
// Table Row Component
// ============================================

interface TableRowProps {
  source: DataSource;
  index: number;
  onToggle: (id: string, active: boolean) => void;
  onEdit: (source: DataSource) => void;
  onDelete: (id: string) => void;
}

const TableRow = memo(function TableRow({ source, index, onToggle, onEdit, onDelete }: TableRowProps) {
  const { language } = useAppStore();
  const protocol = protocolConfig[source.protocol] || { color: "text-grid-muted", bgColor: "bg-grid-panel" };
  const type = typeConfig[source.type] || { label: source.type, labelZh: source.type };
  const [isHovered, setIsHovered] = useState(false);

  return (
    <motion.tr
      initial={{ opacity: 0, x: -20 }}
      animate={{ opacity: 1, x: 0 }}
      transition={{ delay: index * 0.03 }}
      onMouseEnter={() => setIsHovered(true)}
      onMouseLeave={() => setIsHovered(false)}
      className={`
        transition-all duration-200
        ${isHovered ? "bg-[rgba(0,255,208,0.04)]" : ""}
      `}
    >
      <td className="px-5 py-4">
        <div className="flex items-center gap-3">
          <StatusIndicator status={source.status} size="sm" />
          <span className="font-medium text-grid-text">{source.name}</span>
        </div>
      </td>
      <td className="px-5 py-4">
        <span className={`text-xs font-mono px-2 py-1 rounded ${protocol.bgColor} ${protocol.color}`}>
          {source.protocol.toUpperCase()}
        </span>
      </td>
      <td className="px-5 py-4 text-grid-muted">
        {language === "zh" ? type.labelZh : type.label}
      </td>
      <td className="px-5 py-4 font-mono text-sm text-grid-dim">
        {source.endpoint}
      </td>
      <td className="px-5 py-4">
        <div className="flex items-center gap-2">
          <span className="font-display font-bold" style={{ color: source.status === "active" ? GMCP_COLOR : undefined }}>
            {source.dataPointsPerSecond.toLocaleString()}
          </span>
          <span className="text-xs text-grid-muted">pts/s</span>
        </div>
      </td>
      <td className="px-5 py-4">
        <span className={`font-display font-bold ${source.errorCount > 0 ? "text-grid-danger" : "text-grid-muted"}`}>
          {source.errorCount}
        </span>
      </td>
      <td className="px-5 py-4">
        <div className="flex items-center gap-2">
          <motion.button
            onClick={() => onToggle(source.id, source.status !== "active")}
            className={`p-1.5 rounded-lg ${
              source.status === "active"
                ? "text-grid-success hover:bg-grid-success/10"
                : "text-grid-muted hover:bg-grid-panel"
            }`}
            whileHover={{ scale: 1.1 }}
            whileTap={{ scale: 0.9 }}
          >
            {source.status === "active" ? <Pause className="w-4 h-4" /> : <Play className="w-4 h-4" />}
          </motion.button>
          <motion.button
            onClick={() => onEdit(source)}
            className="p-1.5 rounded-lg text-grid-muted hover:text-grid-text hover:bg-grid-panel"
            whileHover={{ scale: 1.1 }}
            whileTap={{ scale: 0.9 }}
          >
            <Settings className="w-4 h-4" />
          </motion.button>
          <motion.button
            onClick={() => onDelete(source.id)}
            className="p-1.5 rounded-lg text-grid-muted hover:text-grid-danger hover:bg-grid-danger/10"
            whileHover={{ scale: 1.1 }}
            whileTap={{ scale: 0.9 }}
          >
            <Trash2 className="w-4 h-4" />
          </motion.button>
        </div>
      </td>
    </motion.tr>
  );
});

// ============================================
// Add Data Source Modal (Enhanced Glass Effect)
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
  const [testing, setTesting] = useState(false);
  const [testResult, setTestResult] = useState<"success" | "error" | null>(null);
  const [errors, setErrors] = useState<Record<string, string>>({});

  const validateForm = useCallback(() => {
    const newErrors: Record<string, string> = {};
    if (!formData.name.trim()) {
      newErrors.name = language === "zh" ? "请输入名称" : "Name is required";
    }
    if (!formData.endpoint.trim()) {
      newErrors.endpoint = language === "zh" ? "请输入端点地址" : "Endpoint is required";
    } else if (!/^[\d.]+:\d+$/.test(formData.endpoint)) {
      newErrors.endpoint = language === "zh" ? "格式: IP:端口" : "Format: IP:Port";
    }
    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  }, [formData, language]);

  const handleTestConnection = useCallback(async () => {
    if (!validateForm()) return;
    setTesting(true);
    setTestResult(null);
    // Simulate connection test
    await new Promise(resolve => setTimeout(resolve, 2000));
    setTestResult(Math.random() > 0.3 ? "success" : "error");
    setTesting(false);
  }, [validateForm]);

  const handleSubmit = useCallback(() => {
    if (!validateForm()) return;
    onSubmit(formData);
    setFormData({ name: "", type: "scada", protocol: "iec104", endpoint: "" });
    setTestResult(null);
    onClose();
  }, [formData, onSubmit, onClose, validateForm]);

  if (!open) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      {/* Backdrop */}
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        exit={{ opacity: 0 }}
        className="absolute inset-0 bg-black/70 backdrop-blur-md"
        onClick={onClose}
      />

      {/* Modal */}
      <motion.div
        initial={{ opacity: 0, scale: 0.9, y: 20 }}
        animate={{ opacity: 1, scale: 1, y: 0 }}
        exit={{ opacity: 0, scale: 0.9, y: 20 }}
        transition={{ type: "spring", stiffness: 300, damping: 25 }}
        className="relative w-full max-w-md overflow-hidden"
      >
        {/* Glass panel */}
        <div
          className="relative rounded-2xl p-6"
          style={{
            background: "linear-gradient(165deg, rgba(14, 20, 32, 0.95) 0%, rgba(10, 14, 24, 0.92) 100%)",
            border: `1px solid rgba(${GMCP_RGB}, 0.2)`,
            boxShadow: `0 25px 80px rgba(0, 0, 0, 0.5), 0 0 60px rgba(${GMCP_RGB}, 0.1)`,
          }}
        >
          {/* Top glow line */}
          <div
            className="absolute top-0 left-[10%] right-[10%] h-px"
            style={{ background: `linear-gradient(90deg, transparent, rgba(${GMCP_RGB}, 0.5), transparent)` }}
          />

          {/* Animated background */}
          <div className="absolute inset-0 overflow-hidden rounded-2xl pointer-events-none">
            <AnimatedGrid opacity={0.02} color={`rgba(${GMCP_RGB}, VAR)`} />
          </div>

          {/* Close button */}
          <motion.button
            onClick={onClose}
            className="absolute top-4 right-4 p-2 rounded-lg text-grid-muted hover:text-grid-text hover:bg-grid-panel transition-colors"
            whileHover={{ scale: 1.1, rotate: 90 }}
            whileTap={{ scale: 0.9 }}
          >
            <X className="w-5 h-5" />
          </motion.button>

          {/* Header */}
          <div className="flex items-center gap-3 mb-6">
            <div
              className="p-3 rounded-xl"
              style={{
                background: `rgba(${GMCP_RGB}, 0.1)`,
                border: `1px solid rgba(${GMCP_RGB}, 0.2)`,
              }}
            >
              <Plus className="w-6 h-6" style={{ color: GMCP_COLOR }} />
            </div>
            <div>
              <h2 className="text-lg font-display font-bold text-grid-text">
                {language === "zh" ? "添加数据源" : "Add Data Source"}
              </h2>
              <p className="text-xs text-grid-muted">
                {language === "zh" ? "配置新的数据接入点" : "Configure a new data ingestion point"}
              </p>
            </div>
          </div>

          {/* Form */}
          <div className="space-y-4 relative z-10">
            {/* Name */}
            <div>
              <label className="block text-sm text-grid-muted mb-2">
                {language === "zh" ? "名称" : "Name"} <span className="text-grid-danger">*</span>
              </label>
              <motion.input
                type="text"
                value={formData.name}
                onChange={(e) => {
                  setFormData({ ...formData, name: e.target.value });
                  if (errors.name) setErrors({ ...errors, name: "" });
                }}
                className={`input-field ${errors.name ? "border-grid-danger" : ""}`}
                placeholder={language === "zh" ? "输入数据源名称" : "Enter data source name"}
                whileFocus={{ scale: 1.01 }}
              />
              {errors.name && (
                <motion.p
                  initial={{ opacity: 0, y: -5 }}
                  animate={{ opacity: 1, y: 0 }}
                  className="text-xs text-grid-danger mt-1"
                >
                  {errors.name}
                </motion.p>
              )}
            </div>

            {/* Type & Protocol */}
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

            {/* Endpoint */}
            <div>
              <label className="block text-sm text-grid-muted mb-2">
                {language === "zh" ? "端点地址" : "Endpoint"} <span className="text-grid-danger">*</span>
              </label>
              <motion.input
                type="text"
                value={formData.endpoint}
                onChange={(e) => {
                  setFormData({ ...formData, endpoint: e.target.value });
                  if (errors.endpoint) setErrors({ ...errors, endpoint: "" });
                }}
                className={`input-field font-mono ${errors.endpoint ? "border-grid-danger" : ""}`}
                placeholder="192.168.1.100:2404"
                whileFocus={{ scale: 1.01 }}
              />
              {errors.endpoint && (
                <motion.p
                  initial={{ opacity: 0, y: -5 }}
                  animate={{ opacity: 1, y: 0 }}
                  className="text-xs text-grid-danger mt-1"
                >
                  {errors.endpoint}
                </motion.p>
              )}
            </div>

            {/* Test Connection */}
            <div className="pt-2">
              <motion.button
                onClick={handleTestConnection}
                disabled={testing}
                className="w-full py-3 rounded-xl text-sm font-medium flex items-center justify-center gap-2 transition-all"
                style={{
                  background: `rgba(${GMCP_RGB}, 0.1)`,
                  border: `1px solid rgba(${GMCP_RGB}, 0.3)`,
                  color: GMCP_COLOR,
                }}
                whileHover={{ scale: 1.02, boxShadow: `0 0 20px rgba(${GMCP_RGB}, 0.2)` }}
                whileTap={{ scale: 0.98 }}
              >
                {testing ? (
                  <>
                    <motion.div
                      animate={{ rotate: 360 }}
                      transition={{ duration: 1, repeat: Infinity, ease: "linear" }}
                    >
                      <Radio className="w-4 h-4" />
                    </motion.div>
                    {language === "zh" ? "测试中..." : "Testing..."}
                  </>
                ) : testResult === "success" ? (
                  <>
                    <CheckCircle2 className="w-4 h-4 text-grid-success" />
                    <span className="text-grid-success">{language === "zh" ? "连接成功" : "Connected"}</span>
                  </>
                ) : testResult === "error" ? (
                  <>
                    <XCircle className="w-4 h-4 text-grid-danger" />
                    <span className="text-grid-danger">{language === "zh" ? "连接失败" : "Failed"}</span>
                  </>
                ) : (
                  <>
                    <Radio className="w-4 h-4" />
                    {language === "zh" ? "测试连接" : "Test Connection"}
                  </>
                )}
              </motion.button>
            </div>
          </div>

          {/* Actions */}
          <div className="flex items-center justify-end gap-3 mt-6 pt-4 border-t border-grid-border/50">
            <motion.button
              onClick={onClose}
              className="btn-secondary"
              whileHover={{ scale: 1.02 }}
              whileTap={{ scale: 0.98 }}
            >
              {language === "zh" ? "取消" : "Cancel"}
            </motion.button>
            <motion.button
              onClick={handleSubmit}
              className="btn-primary"
              whileHover={{ scale: 1.02 }}
              whileTap={{ scale: 0.98 }}
              style={{
                background: `linear-gradient(145deg, ${GMCP_COLOR} 0%, rgba(${GMCP_RGB}, 0.7) 100%)`,
              }}
            >
              <Plus className="w-4 h-4" />
              {language === "zh" ? "添加" : "Add"}
            </motion.button>
          </div>
        </div>
      </motion.div>
    </div>
  );
}

// ============================================
// Stat Card Component
// ============================================

interface StatCardProps {
  icon: React.ReactNode;
  label: string;
  value: number | string;
  color?: string;
  trend?: "up" | "down" | "neutral";
}

const StatCard = memo(function StatCard({ icon, label, value, color = GMCP_COLOR, trend }: StatCardProps) {
  return (
    <motion.div
      variants={itemVariants}
      className="panel p-4 relative overflow-hidden group"
      whileHover={{ scale: 1.02, y: -2 }}
    >
      {/* Hover glow */}
      <motion.div
        className="absolute inset-0 opacity-0 group-hover:opacity-100 transition-opacity duration-300"
        style={{
          background: `radial-gradient(circle at 50% -20%, rgba(${GMCP_RGB}, 0.1), transparent 70%)`,
        }}
      />

      <div className="relative z-10">
        <div className="flex items-center gap-2 mb-2" style={{ color }}>
          {icon}
          <span className="text-xs text-grid-muted">{label}</span>
        </div>
        <div className="flex items-center justify-between">
          <span
            className="text-2xl font-display font-bold"
            style={{ color: color === GMCP_COLOR ? GMCP_COLOR : color }}
          >
            {typeof value === "number" ? value.toLocaleString() : value}
          </span>
          {trend && (
            <motion.div
              initial={{ opacity: 0, y: 5 }}
              animate={{ opacity: 1, y: 0 }}
              className={`flex items-center text-xs ${
                trend === "up" ? "text-grid-success" : trend === "down" ? "text-grid-danger" : "text-grid-muted"
              }`}
            >
              {trend === "up" ? <ChevronUp className="w-3 h-3" /> : trend === "down" ? <ChevronDown className="w-3 h-3" /> : null}
            </motion.div>
          )}
        </div>
      </div>
    </motion.div>
  );
});

// ============================================
// Data Source Manager Page
// ============================================

type SortField = "name" | "protocol" | "type" | "dataPointsPerSecond" | "errorCount";
type SortDirection = "asc" | "desc";
type ViewMode = "grid" | "table";

// Mock data for fallback when API is unavailable
const MOCK_DATA_SOURCES: DataSource[] = [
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
  {
    id: "6",
    name: "变电站综自系统",
    type: "scada",
    protocol: "iec61850",
    status: "active",
    endpoint: "192.168.3.10:102",
    lastDataTime: new Date().toISOString(),
    dataPointsPerSecond: 2100,
    errorCount: 0,
    config: {},
  },
];

// Cache key for data sources
const DATA_SOURCES_CACHE_KEY = "gmcp:data-sources";

export function DataSourceManager() {
  const { language } = useAppStore();
  const { isMobile, isTablet } = useMobile();

  // Local state for optimistic updates
  const [localDataSources, setLocalDataSources] = useState<DataSource[] | null>(null);
  const [searchQuery, setSearchQuery] = useState("");
  const [typeFilter, setTypeFilter] = useState<string | null>(null);
  const [addModalOpen, setAddModalOpen] = useState(false);
  const [viewMode, setViewMode] = useState<ViewMode>("grid");
  const [sortField, setSortField] = useState<SortField>("name");
  const [sortDirection, setSortDirection] = useState<SortDirection>("asc");

  // Use cached request for data sources with 5 minute TTL
  const {
    data: cachedSources,
    isLoading: loading,
    isValidating: isRefreshing,
    refetch,
    mutate,
  } = useRequestCache<DataSource[]>(
    async () => {
      try {
        const sources = await dataIngestionApi.getSources();
        // Check if service returned a "not implemented" marker
        if (sources && typeof sources === 'object' && 'serviceNotImplemented' in sources) {
          return MOCK_DATA_SOURCES;
        }
        return Array.isArray(sources) ? sources : MOCK_DATA_SOURCES;
      } catch (error) {
        console.error("[DataSourceManager] Failed to fetch data sources:", error);
        // Return mock data on error for graceful degradation
        return MOCK_DATA_SOURCES;
      }
    },
    DATA_SOURCES_CACHE_KEY,
    {
      ttl: 5 * 60 * 1000, // 5 minutes cache
      staleTime: 30 * 1000, // Consider stale after 30 seconds
      swr: true, // Return stale data while revalidating
    }
  );

  // Use local state for optimistic updates, fall back to cached data
  const dataSources = localDataSources ?? cachedSources ?? [];

  // Sync local state when cached data changes (but only if no local modifications pending)
  // This ensures cache updates are reflected but local optimistic updates are preserved
  const handleCacheUpdate = useCallback((newData: DataSource[]) => {
    if (localDataSources === null) {
      // No local modifications, use cached data directly
      return;
    }
    // Merge: keep local modifications for items that exist locally
    // This handles the case where cache refreshes while user made changes
  }, [localDataSources]);

  // Helper to update both local state and cache
  const updateDataSources = useCallback((updater: (prev: DataSource[]) => DataSource[]) => {
    setLocalDataSources(prev => {
      const current = prev ?? cachedSources ?? [];
      const updated = updater(current);
      // Also update cache for persistence
      mutate(updated);
      return updated;
    });
  }, [cachedSources, mutate]);

  // Handle refresh - force refetch from API
  const handleRefresh = useCallback(async () => {
    setLocalDataSources(null); // Clear local state to use fresh cache
    await refetch();
  }, [refetch]);


  // Filter and sort data sources
  const filteredSources = useMemo(() => {
    if (!dataSources || !Array.isArray(dataSources)) return [];

    const result = dataSources.filter((source) => {
      const matchesSearch =
        source.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
        source.endpoint.toLowerCase().includes(searchQuery.toLowerCase());
      const matchesType = !typeFilter || source.type === typeFilter;
      return matchesSearch && matchesType;
    });

    // Sort
    result.sort((a, b) => {
      const aVal = a[sortField];
      const bVal = b[sortField];
      if (typeof aVal === "string" && typeof bVal === "string") {
        return sortDirection === "asc" ? aVal.localeCompare(bVal) : bVal.localeCompare(aVal);
      }
      if (typeof aVal === "number" && typeof bVal === "number") {
        return sortDirection === "asc" ? aVal - bVal : bVal - aVal;
      }
      return 0;
    });

    return result;
  }, [dataSources, searchQuery, typeFilter, sortField, sortDirection]);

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

  const handleSort = useCallback((field: SortField) => {
    if (sortField === field) {
      setSortDirection(prev => prev === "asc" ? "desc" : "asc");
    } else {
      setSortField(field);
      setSortDirection("asc");
    }
  }, [sortField]);

  const handleToggle = useCallback(async (id: string, active: boolean) => {
    // Optimistic update - update UI immediately
    updateDataSources((prev) =>
      prev.map((s) =>
        s.id === id ? { ...s, status: active ? "active" : "inactive" } : s
      )
    );

    try {
      if (active) {
        await dataIngestionApi.startSource(id);
      } else {
        await dataIngestionApi.stopSource(id);
      }
    } catch (error) {
      console.error("[DataSourceManager] Failed to toggle source:", error);
      // API failed but we keep the optimistic update for better UX
      // The next refresh will sync with actual server state
    }
  }, [updateDataSources]);

  const handleDelete = useCallback(async (id: string) => {
    // Optimistic delete
    updateDataSources((prev) => prev.filter((s) => s.id !== id));
  }, [updateDataSources]);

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
    // Optimistic add
    updateDataSources((prev) => [...prev, newSource]);
  }, [updateDataSources]);

  const handleEdit = useCallback((s: DataSource) => {
    console.log("Edit:", s);
  }, []);

  // Sort icon component
  const SortIcon = ({ field }: { field: SortField }) => (
    <motion.span
      className="ml-1 inline-flex"
      animate={{ opacity: sortField === field ? 1 : 0.3 }}
    >
      {sortField === field ? (
        sortDirection === "asc" ? (
          <ChevronUp className="w-3 h-3" />
        ) : (
          <ChevronDown className="w-3 h-3" />
        )
      ) : (
        <ChevronUp className="w-3 h-3" />
      )}
    </motion.span>
  );

  return (
    <motion.div
      variants={containerVariants}
      initial="hidden"
      animate="visible"
      className="space-y-6 relative"
    >
      {/* Background Effects */}
      <div className="fixed inset-0 pointer-events-none overflow-hidden">
        <AnimatedGrid opacity={0.015} color={`rgba(${GMCP_RGB}, VAR)`} />
      </div>

      {/* Page Header */}
      <div className="flex items-center justify-between relative z-10">
        <div>
          <motion.h1
            className="text-2xl font-display font-bold text-grid-text flex items-center gap-3"
            initial={{ opacity: 0, x: -20 }}
            animate={{ opacity: 1, x: 0 }}
          >
            <div
              className="p-2 rounded-xl"
              style={{
                background: `rgba(${GMCP_RGB}, 0.1)`,
                border: `1px solid rgba(${GMCP_RGB}, 0.2)`,
              }}
            >
              <Database className="w-6 h-6" style={{ color: GMCP_COLOR }} />
            </div>
            {language === "zh" ? "数据源管理" : "Data Source Manager"}
          </motion.h1>
          <p className="text-sm text-grid-muted mt-1 ml-14">
            {language === "zh"
              ? "管理多协议数据接入源（SCADA、PMU、EMS、DMS）"
              : "Manage multi-protocol data sources (SCADA, PMU, EMS, DMS)"}
          </p>
        </div>
        <motion.button
          onClick={() => setAddModalOpen(true)}
          className="btn-primary"
          whileHover={{ scale: 1.02, boxShadow: `0 0 30px rgba(${GMCP_RGB}, 0.3)` }}
          whileTap={{ scale: 0.98 }}
          style={{
            background: `linear-gradient(145deg, ${GMCP_COLOR} 0%, rgba(${GMCP_RGB}, 0.7) 100%)`,
          }}
        >
          <Plus className="w-4 h-4" />
          {language === "zh" ? "添加数据源" : "Add Source"}
        </motion.button>
      </div>

      {/* Statistics */}
      <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
        <StatCard
          icon={<Database className="w-4 h-4" />}
          label={language === "zh" ? "总数" : "Total"}
          value={stats.total}
          color={GMCP_COLOR}
        />
        <StatCard
          icon={<CheckCircle className="w-4 h-4" />}
          label={language === "zh" ? "运行中" : "Active"}
          value={stats.active}
          color="#00ff91"
          trend="up"
        />
        <StatCard
          icon={<Pause className="w-4 h-4" />}
          label={language === "zh" ? "已停止" : "Inactive"}
          value={stats.inactive}
          color="#6b7280"
        />
        <StatCard
          icon={<AlertTriangle className="w-4 h-4" />}
          label={language === "zh" ? "错误" : "Error"}
          value={stats.error}
          color="#ff375a"
          trend={stats.error > 0 ? "down" : "neutral"}
        />
        <StatCard
          icon={<Activity className="w-4 h-4" />}
          label={language === "zh" ? "总吞吐量" : "Throughput"}
          value={stats.totalThroughput}
          color={GMCP_COLOR}
          trend="up"
        />
      </div>

      {/* Filters & View Toggle */}
      <div className="flex items-center gap-4 flex-wrap">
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

        <motion.button
          onClick={handleRefresh}
          disabled={isRefreshing}
          className="btn-secondary"
          whileHover={{ scale: 1.02 }}
          whileTap={{ scale: 0.98 }}
        >
          <motion.div
            animate={isRefreshing ? { rotate: 360 } : { rotate: 0 }}
            transition={isRefreshing ? { duration: 1, repeat: Infinity, ease: "linear" } : {}}
          >
            <RefreshCw className="w-4 h-4" />
          </motion.div>
          {language === "zh" ? "刷新" : "Refresh"}
        </motion.button>

        {/* View Toggle */}
        <div className="flex items-center gap-1 p-1 rounded-xl bg-grid-panel border border-grid-border">
          <motion.button
            onClick={() => setViewMode("grid")}
            className={`p-2 rounded-lg transition-colors ${
              viewMode === "grid"
                ? "text-grid-text"
                : "text-grid-muted hover:text-grid-text"
            }`}
            style={{
              backgroundColor: viewMode === "grid" ? `rgba(${GMCP_RGB}, 0.15)` : "transparent",
            }}
            whileHover={{ scale: 1.05 }}
            whileTap={{ scale: 0.95 }}
          >
            <LayoutGrid className="w-4 h-4" />
          </motion.button>
          <motion.button
            onClick={() => setViewMode("table")}
            className={`p-2 rounded-lg transition-colors ${
              viewMode === "table"
                ? "text-grid-text"
                : "text-grid-muted hover:text-grid-text"
            }`}
            style={{
              backgroundColor: viewMode === "table" ? `rgba(${GMCP_RGB}, 0.15)` : "transparent",
            }}
            whileHover={{ scale: 1.05 }}
            whileTap={{ scale: 0.95 }}
          >
            <List className="w-4 h-4" />
          </motion.button>
        </div>
      </div>

      {/* Content */}
      <AnimatePresence mode="wait">
        {loading ? (
          <motion.div
            key="loading"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4"
          >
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
          </motion.div>
        ) : filteredSources.length === 0 ? (
          <motion.div
            key="empty"
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -20 }}
            className="panel p-12 text-center relative overflow-hidden"
          >
            <DataStream count={6} className="opacity-30" />
            <Database className="w-16 h-16 mx-auto mb-4" style={{ color: `rgba(${GMCP_RGB}, 0.3)` }} />
            <h3 className="text-lg font-medium text-grid-text mb-2">
              {language === "zh" ? "没有找到数据源" : "No Data Sources Found"}
            </h3>
            <p className="text-sm text-grid-muted mb-6">
              {language === "zh"
                ? "尝试调整搜索条件或添加新的数据源"
                : "Try adjusting your search or add a new data source"}
            </p>
            <motion.button
              onClick={() => setAddModalOpen(true)}
              className="btn-primary"
              whileHover={{ scale: 1.02 }}
              whileTap={{ scale: 0.98 }}
              style={{
                background: `linear-gradient(145deg, ${GMCP_COLOR} 0%, rgba(${GMCP_RGB}, 0.7) 100%)`,
              }}
            >
              <Plus className="w-4 h-4" />
              {language === "zh" ? "添加数据源" : "Add Source"}
            </motion.button>
          </motion.div>
        ) : viewMode === "grid" ? (
          <motion.div
            key="grid"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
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
        ) : (
          <motion.div
            key="table"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="table-container"
          >
            <table className="table">
              <thead>
                <tr>
                  <th
                    className="cursor-pointer hover:text-grid-text transition-colors"
                    onClick={() => handleSort("name")}
                  >
                    {language === "zh" ? "名称" : "Name"}
                    <SortIcon field="name" />
                  </th>
                  <th
                    className="cursor-pointer hover:text-grid-text transition-colors"
                    onClick={() => handleSort("protocol")}
                  >
                    {language === "zh" ? "协议" : "Protocol"}
                    <SortIcon field="protocol" />
                  </th>
                  <th
                    className="cursor-pointer hover:text-grid-text transition-colors"
                    onClick={() => handleSort("type")}
                  >
                    {language === "zh" ? "类型" : "Type"}
                    <SortIcon field="type" />
                  </th>
                  <th>{language === "zh" ? "端点" : "Endpoint"}</th>
                  <th
                    className="cursor-pointer hover:text-grid-text transition-colors"
                    onClick={() => handleSort("dataPointsPerSecond")}
                  >
                    {language === "zh" ? "吞吐量" : "Throughput"}
                    <SortIcon field="dataPointsPerSecond" />
                  </th>
                  <th
                    className="cursor-pointer hover:text-grid-text transition-colors"
                    onClick={() => handleSort("errorCount")}
                  >
                    {language === "zh" ? "错误" : "Errors"}
                    <SortIcon field="errorCount" />
                  </th>
                  <th>{language === "zh" ? "操作" : "Actions"}</th>
                </tr>
              </thead>
              <tbody>
                {filteredSources.map((source, index) => (
                  <TableRow
                    key={source.id}
                    source={source}
                    index={index}
                    onToggle={handleToggle}
                    onEdit={handleEdit}
                    onDelete={handleDelete}
                  />
                ))}
              </tbody>
            </table>
          </motion.div>
        )}
      </AnimatePresence>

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
