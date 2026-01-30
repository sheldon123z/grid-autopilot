// ============================================
// Grid AutoPilot - ISDP Knowledge Management
// Electric Control Room v3.0 - Purple Theme
// ============================================
// RAGFlow-powered knowledge base management:
// - Dataset CRUD operations
// - Document upload and parsing
// - Chunk management
// - GraphRAG construction
// ============================================

import { useState, useEffect, useCallback, useMemo, useRef } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  Database,
  Plus,
  Upload,
  FileText,
  Trash2,
  Edit3,
  RefreshCw,
  Loader2,
  X,
  Check,
  ChevronRight,
  ChevronDown,
  Play,
  Pause,
  AlertTriangle,
  CheckCircle2,
  Clock,
  Layers,
  Settings2,
  Network,
  BarChart3,
  Search,
  Filter,
  MoreVertical,
  Eye,
  Download,
  Zap,
  HardDrive,
  FileUp,
  FolderOpen,
  PieChart,
  Activity,
  Cpu,
} from "lucide-react";
import { useTranslation } from "../../hooks/useTranslation";
import { PageHeader } from "../../components/ui/PageHeader";
import { AnimatedGrid, DataStream } from "../../components/effects";
import ragflowApi, {
  Dataset,
  Document as RagflowDocument,
  Chunk,
  CreateDatasetRequest,
  HealthStatus,
} from "../../services/ragflowApi";

// ============================================
// ISDP Theme Colors (Purple: #a78bfa)
// ============================================

const ISDP_COLORS = {
  primary: "#a78bfa",
  primaryRgb: "167, 139, 250",
  secondary: "#c4b5fd",
  dark: "#7c3aed",
  glow: "rgba(167, 139, 250, 0.4)",
  accent: "rgba(167, 139, 250, 0.15)",
};

// ============================================
// Animation Variants
// ============================================

const containerVariants = {
  hidden: { opacity: 0 },
  visible: {
    opacity: 1,
    transition: {
      staggerChildren: 0.05,
      delayChildren: 0.1,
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
      type: "spring",
      stiffness: 300,
      damping: 25,
    },
  },
};

const modalVariants = {
  hidden: { opacity: 0, scale: 0.95, y: 20 },
  visible: {
    opacity: 1,
    scale: 1,
    y: 0,
    transition: { type: "spring", stiffness: 300, damping: 25 },
  },
  exit: {
    opacity: 0,
    scale: 0.95,
    y: 20,
    transition: { duration: 0.2 },
  },
};

// ============================================
// Types
// ============================================

type ViewMode = "grid" | "list";
type TabType = "datasets" | "documents" | "chunks" | "graphrag";

interface DocumentWithStatus extends RagflowDocument {
  parsing?: boolean;
}

// ============================================
// Components
// ============================================

// Status Badge Component
function StatusBadge({ status }: { status: RagflowDocument["status"] }) {
  const config = {
    UNSTART: { label: "未开始", color: "text-gray-400", bg: "bg-gray-500/10", border: "border-gray-500/30" },
    RUNNING: { label: "处理中", color: "text-blue-400", bg: "bg-blue-500/10", border: "border-blue-500/30" },
    DONE: { label: "已完成", color: "text-emerald-400", bg: "bg-emerald-500/10", border: "border-emerald-500/30" },
    FAIL: { label: "失败", color: "text-red-400", bg: "bg-red-500/10", border: "border-red-500/30" },
  };

  const { label, color, bg, border } = config[status] || config.UNSTART;

  return (
    <span className={`px-2 py-0.5 rounded text-xs font-mono border ${color} ${bg} ${border}`}>
      {status === "RUNNING" && (
        <Loader2 className="w-3 h-3 inline mr-1 animate-spin" />
      )}
      {label}
    </span>
  );
}

// Progress Bar Component
function ProgressBar({ progress, status }: { progress: number; status: string }) {
  const getColor = () => {
    if (status === "FAIL") return "bg-red-500";
    if (status === "DONE") return "bg-emerald-500";
    return "bg-blue-500";
  };

  return (
    <div className="w-full h-1.5 bg-grid-border/30 rounded-full overflow-hidden">
      <motion.div
        className={`h-full rounded-full ${getColor()}`}
        initial={{ width: 0 }}
        animate={{ width: `${progress}%` }}
        transition={{ duration: 0.5 }}
        style={{ boxShadow: `0 0 8px ${status === "DONE" ? "rgba(52, 211, 153, 0.5)" : "rgba(59, 130, 246, 0.5)"}` }}
      />
    </div>
  );
}

// Dataset Card Component
function DatasetCard({
  dataset,
  isSelected,
  onSelect,
  onEdit,
  onDelete,
  onViewDocuments,
  onBuildGraph,
}: {
  dataset: Dataset;
  isSelected: boolean;
  onSelect: () => void;
  onEdit: () => void;
  onDelete: () => void;
  onViewDocuments: () => void;
  onBuildGraph: () => void;
}) {
  const [showMenu, setShowMenu] = useState(false);

  return (
    <motion.div
      variants={itemVariants}
      whileHover={{ scale: 1.02, y: -2 }}
      className={`relative panel p-5 cursor-pointer transition-all duration-300 ${
        isSelected ? "border-isdp-primary/50" : "hover:border-isdp-primary/30"
      }`}
      onClick={onSelect}
      style={{
        background: isSelected
          ? `linear-gradient(165deg, rgba(167, 139, 250, 0.08) 0%, rgba(14, 20, 32, 0.95) 100%)`
          : `linear-gradient(165deg, rgba(14, 20, 32, 0.95) 0%, rgba(10, 14, 24, 0.9) 100%)`,
      }}
    >
      {/* Selection indicator */}
      {isSelected && (
        <motion.div
          initial={{ scale: 0 }}
          animate={{ scale: 1 }}
          className="absolute top-3 right-3 w-5 h-5 rounded-full flex items-center justify-center"
          style={{ background: ISDP_COLORS.primary }}
        >
          <Check className="w-3 h-3 text-white" />
        </motion.div>
      )}

      {/* Header */}
      <div className="flex items-start justify-between mb-4">
        <div className="flex items-center gap-3">
          <div
            className="p-2.5 rounded-xl"
            style={{
              background: ISDP_COLORS.accent,
              border: `1px solid rgba(${ISDP_COLORS.primaryRgb}, 0.3)`,
            }}
          >
            <Database className="w-5 h-5" style={{ color: ISDP_COLORS.primary }} />
          </div>
          <div>
            <h3 className="font-semibold text-grid-text text-sm">{dataset.name}</h3>
            <p className="text-xs text-grid-muted mt-0.5 truncate max-w-[180px]">
              {dataset.description || "无描述"}
            </p>
          </div>
        </div>

        {/* More menu */}
        <div className="relative">
          <motion.button
            whileHover={{ scale: 1.1 }}
            whileTap={{ scale: 0.95 }}
            onClick={(e) => {
              e.stopPropagation();
              setShowMenu(!showMenu);
            }}
            className="p-1.5 rounded-lg hover:bg-grid-panel/50 transition-colors"
          >
            <MoreVertical className="w-4 h-4 text-grid-muted" />
          </motion.button>

          <AnimatePresence>
            {showMenu && (
              <motion.div
                initial={{ opacity: 0, scale: 0.95, y: -5 }}
                animate={{ opacity: 1, scale: 1, y: 0 }}
                exit={{ opacity: 0, scale: 0.95, y: -5 }}
                className="absolute right-0 top-full mt-1 w-40 panel p-1 z-50"
                onClick={(e) => e.stopPropagation()}
              >
                <button
                  onClick={() => { onViewDocuments(); setShowMenu(false); }}
                  className="w-full flex items-center gap-2 px-3 py-2 text-sm text-grid-text hover:bg-isdp-primary/10 rounded-lg transition-colors"
                >
                  <FileText className="w-4 h-4" />
                  查看文档
                </button>
                <button
                  onClick={() => { onBuildGraph(); setShowMenu(false); }}
                  className="w-full flex items-center gap-2 px-3 py-2 text-sm text-grid-text hover:bg-isdp-primary/10 rounded-lg transition-colors"
                >
                  <Network className="w-4 h-4" />
                  构建图谱
                </button>
                <button
                  onClick={() => { onEdit(); setShowMenu(false); }}
                  className="w-full flex items-center gap-2 px-3 py-2 text-sm text-grid-text hover:bg-isdp-primary/10 rounded-lg transition-colors"
                >
                  <Edit3 className="w-4 h-4" />
                  编辑
                </button>
                <button
                  onClick={() => { onDelete(); setShowMenu(false); }}
                  className="w-full flex items-center gap-2 px-3 py-2 text-sm text-red-400 hover:bg-red-500/10 rounded-lg transition-colors"
                >
                  <Trash2 className="w-4 h-4" />
                  删除
                </button>
              </motion.div>
            )}
          </AnimatePresence>
        </div>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-2 gap-3 mb-4">
        <div className="p-2.5 rounded-lg bg-grid-bg/50">
          <p className="text-2xs text-grid-muted uppercase tracking-wider mb-1">文档</p>
          <p className="text-lg font-bold font-mono" style={{ color: ISDP_COLORS.primary }}>
            {dataset.document_count}
          </p>
        </div>
        <div className="p-2.5 rounded-lg bg-grid-bg/50">
          <p className="text-2xs text-grid-muted uppercase tracking-wider mb-1">Chunks</p>
          <p className="text-lg font-bold font-mono" style={{ color: ISDP_COLORS.primary }}>
            {dataset.chunk_count}
          </p>
        </div>
      </div>

      {/* Footer */}
      <div className="flex items-center justify-between text-2xs text-grid-muted pt-3 border-t border-grid-border/30">
        <span className="flex items-center gap-1">
          <Cpu className="w-3 h-3" />
          {dataset.embedding_model || "默认模型"}
        </span>
        <span className="font-mono">
          {new Date(dataset.update_date).toLocaleDateString()}
        </span>
      </div>

      {/* Click overlay for menu */}
      {showMenu && (
        <div className="fixed inset-0 z-40" onClick={() => setShowMenu(false)} />
      )}
    </motion.div>
  );
}

// Document Row Component
function DocumentRow({
  document,
  onParse,
  onDelete,
  onViewChunks,
}: {
  document: DocumentWithStatus;
  onParse: () => void;
  onDelete: () => void;
  onViewChunks: () => void;
}) {
  return (
    <motion.div
      variants={itemVariants}
      className="group flex items-center gap-4 p-4 panel hover:border-isdp-primary/30 transition-all"
    >
      {/* Icon */}
      <div
        className="p-2 rounded-lg shrink-0"
        style={{ background: ISDP_COLORS.accent }}
      >
        <FileText className="w-4 h-4" style={{ color: ISDP_COLORS.primary }} />
      </div>

      {/* Info */}
      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-2">
          <h4 className="font-medium text-grid-text text-sm truncate">{document.name}</h4>
          <StatusBadge status={document.status} />
        </div>
        <div className="flex items-center gap-4 mt-1 text-xs text-grid-muted">
          <span className="flex items-center gap-1">
            <HardDrive className="w-3 h-3" />
            {(document.size / 1024).toFixed(1)} KB
          </span>
          <span className="flex items-center gap-1">
            <Layers className="w-3 h-3" />
            {document.chunk_count} chunks
          </span>
          <span className="flex items-center gap-1">
            <Clock className="w-3 h-3" />
            {new Date(document.create_date).toLocaleDateString()}
          </span>
        </div>
        {document.status === "RUNNING" && (
          <div className="mt-2">
            <ProgressBar progress={document.progress} status={document.status} />
            <p className="text-xs text-grid-muted mt-1">{document.progress_msg || "处理中..."}</p>
          </div>
        )}
      </div>

      {/* Actions */}
      <div className="flex items-center gap-2 opacity-0 group-hover:opacity-100 transition-opacity">
        {document.status === "UNSTART" && (
          <motion.button
            whileHover={{ scale: 1.1 }}
            whileTap={{ scale: 0.95 }}
            onClick={onParse}
            className="p-2 rounded-lg hover:bg-emerald-500/20 transition-colors text-emerald-400"
            title="开始解析"
          >
            <Play className="w-4 h-4" />
          </motion.button>
        )}
        {document.status === "DONE" && (
          <motion.button
            whileHover={{ scale: 1.1 }}
            whileTap={{ scale: 0.95 }}
            onClick={onViewChunks}
            className="p-2 rounded-lg hover:bg-isdp-primary/20 transition-colors"
            title="查看 Chunks"
          >
            <Eye className="w-4 h-4" style={{ color: ISDP_COLORS.primary }} />
          </motion.button>
        )}
        <motion.button
          whileHover={{ scale: 1.1 }}
          whileTap={{ scale: 0.95 }}
          onClick={onDelete}
          className="p-2 rounded-lg hover:bg-red-500/20 transition-colors text-red-400"
          title="删除"
        >
          <Trash2 className="w-4 h-4" />
        </motion.button>
      </div>
    </motion.div>
  );
}

// Create Dataset Modal
function CreateDatasetModal({
  isOpen,
  onClose,
  onCreate,
}: {
  isOpen: boolean;
  onClose: () => void;
  onCreate: (data: CreateDatasetRequest) => Promise<void>;
}) {
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [chunkMethod, setChunkMethod] = useState("naive");
  const [isCreating, setIsCreating] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleCreate = async () => {
    if (!name.trim()) {
      setError("请输入知识库名称");
      return;
    }

    setIsCreating(true);
    setError(null);

    try {
      await onCreate({
        name: name.trim(),
        description: description.trim() || undefined,
        chunk_method: chunkMethod,
      });
      setName("");
      setDescription("");
      onClose();
    } catch (err) {
      setError("创建失败，请稍后重试");
    } finally {
      setIsCreating(false);
    }
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        exit={{ opacity: 0 }}
        className="absolute inset-0 bg-grid-bg/80 backdrop-blur-sm"
        onClick={onClose}
      />

      <motion.div
        variants={modalVariants}
        initial="hidden"
        animate="visible"
        exit="exit"
        className="relative w-full max-w-lg panel p-6"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Header */}
        <div className="flex items-center justify-between mb-6">
          <div className="flex items-center gap-3">
            <div
              className="p-2.5 rounded-xl"
              style={{ background: ISDP_COLORS.accent }}
            >
              <Plus className="w-5 h-5" style={{ color: ISDP_COLORS.primary }} />
            </div>
            <h2 className="text-lg font-semibold text-grid-text">创建知识库</h2>
          </div>
          <motion.button
            whileHover={{ scale: 1.1 }}
            whileTap={{ scale: 0.95 }}
            onClick={onClose}
            className="p-2 rounded-lg hover:bg-grid-panel/50 transition-colors"
          >
            <X className="w-5 h-5 text-grid-muted" />
          </motion.button>
        </div>

        {/* Form */}
        <div className="space-y-4">
          {/* Name */}
          <div>
            <label className="block text-sm text-grid-text mb-2">
              知识库名称 <span className="text-red-400">*</span>
            </label>
            <input
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="例如：电网规程知识库"
              className="w-full px-4 py-3 rounded-xl bg-grid-bg/80 border border-grid-border/50 text-grid-text placeholder-grid-muted focus:border-isdp-primary/50 focus:outline-none transition-colors"
            />
          </div>

          {/* Description */}
          <div>
            <label className="block text-sm text-grid-text mb-2">描述</label>
            <textarea
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="知识库的用途和内容描述..."
              rows={3}
              className="w-full px-4 py-3 rounded-xl bg-grid-bg/80 border border-grid-border/50 text-grid-text placeholder-grid-muted focus:border-isdp-primary/50 focus:outline-none transition-colors resize-none"
            />
          </div>

          {/* Chunk Method */}
          <div>
            <label className="block text-sm text-grid-text mb-2">分块方法</label>
            <div className="grid grid-cols-3 gap-2">
              {[
                { key: "naive", label: "通用分块" },
                { key: "qa", label: "问答对" },
                { key: "manual", label: "手动分块" },
              ].map((method) => (
                <motion.button
                  key={method.key}
                  whileHover={{ scale: 1.02 }}
                  whileTap={{ scale: 0.98 }}
                  onClick={() => setChunkMethod(method.key)}
                  className={`px-3 py-2 rounded-xl text-sm font-medium transition-all ${
                    chunkMethod === method.key
                      ? "text-white"
                      : "text-grid-muted hover:text-grid-text"
                  }`}
                  style={{
                    background: chunkMethod === method.key
                      ? `linear-gradient(135deg, ${ISDP_COLORS.primary} 0%, ${ISDP_COLORS.dark} 100%)`
                      : "rgba(32, 45, 68, 0.5)",
                    border: `1px solid ${chunkMethod === method.key ? "rgba(167, 139, 250, 0.5)" : "rgba(48, 68, 100, 0.5)"}`,
                  }}
                >
                  {method.label}
                </motion.button>
              ))}
            </div>
          </div>

          {/* Error */}
          {error && (
            <div className="p-3 rounded-xl bg-red-500/10 border border-red-500/30 text-red-400 text-sm">
              {error}
            </div>
          )}
        </div>

        {/* Actions */}
        <div className="flex items-center justify-end gap-3 mt-6 pt-4 border-t border-grid-border/30">
          <motion.button
            whileHover={{ scale: 1.02 }}
            whileTap={{ scale: 0.98 }}
            onClick={onClose}
            className="px-4 py-2.5 rounded-xl text-sm font-medium text-grid-muted hover:text-grid-text transition-colors"
          >
            取消
          </motion.button>
          <motion.button
            whileHover={{ scale: 1.02 }}
            whileTap={{ scale: 0.98 }}
            onClick={handleCreate}
            disabled={isCreating || !name.trim()}
            className="px-6 py-2.5 rounded-xl text-sm font-semibold text-white transition-all flex items-center gap-2 disabled:opacity-50"
            style={{
              background: `linear-gradient(135deg, ${ISDP_COLORS.primary} 0%, ${ISDP_COLORS.dark} 100%)`,
              boxShadow: `0 4px 15px ${ISDP_COLORS.glow}`,
            }}
          >
            {isCreating ? (
              <Loader2 className="w-4 h-4 animate-spin" />
            ) : (
              <Plus className="w-4 h-4" />
            )}
            创建
          </motion.button>
        </div>
      </motion.div>
    </div>
  );
}

// Upload Documents Modal
function UploadModal({
  isOpen,
  onClose,
  datasetId,
  onUploadComplete,
}: {
  isOpen: boolean;
  onClose: () => void;
  datasetId: string;
  onUploadComplete: () => void;
}) {
  const [files, setFiles] = useState<File[]>([]);
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState<Record<string, number>>({});
  const [error, setError] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files) {
      setFiles(Array.from(e.target.files));
    }
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    if (e.dataTransfer.files) {
      setFiles(Array.from(e.dataTransfer.files));
    }
  };

  const handleUpload = async () => {
    if (files.length === 0) return;

    setUploading(true);
    setError(null);

    try {
      for (const file of files) {
        await ragflowApi.uploadDocument(datasetId, file, (progress) => {
          setUploadProgress((prev) => ({ ...prev, [file.name]: progress }));
        });
      }
      onUploadComplete();
      setFiles([]);
      onClose();
    } catch (err) {
      setError("上传失败，请稍后重试");
    } finally {
      setUploading(false);
    }
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        exit={{ opacity: 0 }}
        className="absolute inset-0 bg-grid-bg/80 backdrop-blur-sm"
        onClick={onClose}
      />

      <motion.div
        variants={modalVariants}
        initial="hidden"
        animate="visible"
        exit="exit"
        className="relative w-full max-w-lg panel p-6"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Header */}
        <div className="flex items-center justify-between mb-6">
          <div className="flex items-center gap-3">
            <div
              className="p-2.5 rounded-xl"
              style={{ background: ISDP_COLORS.accent }}
            >
              <Upload className="w-5 h-5" style={{ color: ISDP_COLORS.primary }} />
            </div>
            <h2 className="text-lg font-semibold text-grid-text">上传文档</h2>
          </div>
          <motion.button
            whileHover={{ scale: 1.1 }}
            whileTap={{ scale: 0.95 }}
            onClick={onClose}
            className="p-2 rounded-lg hover:bg-grid-panel/50 transition-colors"
          >
            <X className="w-5 h-5 text-grid-muted" />
          </motion.button>
        </div>

        {/* Drop Zone */}
        <div
          onDrop={handleDrop}
          onDragOver={(e) => e.preventDefault()}
          onClick={() => fileInputRef.current?.click()}
          className="border-2 border-dashed border-grid-border/50 rounded-2xl p-8 text-center cursor-pointer hover:border-isdp-primary/50 transition-colors"
        >
          <input
            ref={fileInputRef}
            type="file"
            multiple
            accept=".pdf,.doc,.docx,.txt,.md"
            onChange={handleFileSelect}
            className="hidden"
          />
          <motion.div
            animate={{ y: [0, -5, 0] }}
            transition={{ duration: 2, repeat: Infinity }}
          >
            <FileUp className="w-12 h-12 mx-auto mb-4" style={{ color: ISDP_COLORS.primary }} />
          </motion.div>
          <p className="text-grid-text font-medium mb-1">拖拽文件到此处或点击选择</p>
          <p className="text-xs text-grid-muted">支持 PDF, Word, TXT, Markdown</p>
        </div>

        {/* Selected Files */}
        {files.length > 0 && (
          <div className="mt-4 space-y-2 max-h-40 overflow-auto">
            {files.map((file, i) => (
              <div
                key={i}
                className="flex items-center justify-between p-3 rounded-xl bg-grid-bg/50"
              >
                <div className="flex items-center gap-2 min-w-0">
                  <FileText className="w-4 h-4 text-isdp-primary shrink-0" />
                  <span className="text-sm text-grid-text truncate">{file.name}</span>
                </div>
                <div className="flex items-center gap-2 shrink-0">
                  {uploadProgress[file.name] !== undefined && (
                    <span className="text-xs text-grid-muted font-mono">
                      {Math.round(uploadProgress[file.name])}%
                    </span>
                  )}
                  <button
                    onClick={() => setFiles(files.filter((_, j) => j !== i))}
                    className="p-1 rounded hover:bg-grid-panel/50"
                  >
                    <X className="w-3 h-3 text-grid-muted" />
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}

        {/* Error */}
        {error && (
          <div className="mt-4 p-3 rounded-xl bg-red-500/10 border border-red-500/30 text-red-400 text-sm">
            {error}
          </div>
        )}

        {/* Actions */}
        <div className="flex items-center justify-end gap-3 mt-6 pt-4 border-t border-grid-border/30">
          <motion.button
            whileHover={{ scale: 1.02 }}
            whileTap={{ scale: 0.98 }}
            onClick={onClose}
            className="px-4 py-2.5 rounded-xl text-sm font-medium text-grid-muted hover:text-grid-text transition-colors"
          >
            取消
          </motion.button>
          <motion.button
            whileHover={{ scale: 1.02 }}
            whileTap={{ scale: 0.98 }}
            onClick={handleUpload}
            disabled={uploading || files.length === 0}
            className="px-6 py-2.5 rounded-xl text-sm font-semibold text-white transition-all flex items-center gap-2 disabled:opacity-50"
            style={{
              background: `linear-gradient(135deg, ${ISDP_COLORS.primary} 0%, ${ISDP_COLORS.dark} 100%)`,
              boxShadow: `0 4px 15px ${ISDP_COLORS.glow}`,
            }}
          >
            {uploading ? (
              <Loader2 className="w-4 h-4 animate-spin" />
            ) : (
              <Upload className="w-4 h-4" />
            )}
            上传
          </motion.button>
        </div>
      </motion.div>
    </div>
  );
}

// Health Status Component
function HealthStatusIndicator({ status }: { status: HealthStatus | null }) {
  if (!status) return null;

  const config = {
    healthy: { color: "text-emerald-400", bg: "bg-emerald-500/20", icon: CheckCircle2 },
    degraded: { color: "text-yellow-400", bg: "bg-yellow-500/20", icon: AlertTriangle },
    unhealthy: { color: "text-red-400", bg: "bg-red-500/20", icon: AlertTriangle },
  };

  const { color, bg, icon: Icon } = config[status.status];

  return (
    <div className={`flex items-center gap-2 px-3 py-1.5 rounded-xl ${bg}`}>
      <Icon className={`w-4 h-4 ${color}`} />
      <span className={`text-sm font-medium ${color}`}>
        RAGFlow {status.status === "healthy" ? "正常" : status.status === "degraded" ? "降级" : "异常"}
      </span>
      {status.latency_ms && (
        <span className="text-xs text-grid-muted font-mono">{status.latency_ms}ms</span>
      )}
    </div>
  );
}

// ============================================
// Main Component
// ============================================

export function KnowledgeManage() {
  const { t } = useTranslation("knowledge");

  // State
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [selectedDataset, setSelectedDataset] = useState<Dataset | null>(null);
  const [documents, setDocuments] = useState<DocumentWithStatus[]>([]);
  const [chunks, setChunks] = useState<Chunk[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isLoadingDocuments, setIsLoadingDocuments] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [healthStatus, setHealthStatus] = useState<HealthStatus | null>(null);

  // Modals
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [showUploadModal, setShowUploadModal] = useState(false);

  // Tab state
  const [activeTab, setActiveTab] = useState<TabType>("datasets");

  // Search
  const [searchQuery, setSearchQuery] = useState("");

  // Load health status
  useEffect(() => {
    async function checkHealth() {
      try {
        const status = await ragflowApi.getHealth();
        setHealthStatus(status);
      } catch {
        setHealthStatus({ status: "unhealthy", circuit_state: "unknown", configured: false });
      }
    }
    checkHealth();
  }, []);

  // Load datasets
  useEffect(() => {
    async function loadDatasets() {
      try {
        setIsLoading(true);
        const data = await ragflowApi.listDatasets(1, 100);
        setDatasets(data);
      } catch (err) {
        setError("无法加载知识库列表");
      } finally {
        setIsLoading(false);
      }
    }
    loadDatasets();
  }, []);

  // Load documents when dataset is selected
  useEffect(() => {
    if (!selectedDataset) {
      setDocuments([]);
      return;
    }

    const datasetId = selectedDataset.id;
    async function loadDocuments() {
      try {
        setIsLoadingDocuments(true);
        const docs = await ragflowApi.listDocuments(datasetId);
        setDocuments(docs);
      } catch {
        setError("无法加载文档列表");
      } finally {
        setIsLoadingDocuments(false);
      }
    }
    loadDocuments();
  }, [selectedDataset]);

  // Create dataset handler
  const handleCreateDataset = async (data: CreateDatasetRequest) => {
    const newDataset = await ragflowApi.createDataset(data);
    setDatasets((prev) => [newDataset, ...prev]);
  };

  // Delete dataset handler
  const handleDeleteDataset = async (id: string) => {
    if (!confirm("确定要删除该知识库吗？此操作不可恢复。")) return;

    try {
      await ragflowApi.deleteDataset(id);
      setDatasets((prev) => prev.filter((d) => d.id !== id));
      if (selectedDataset?.id === id) {
        setSelectedDataset(null);
      }
    } catch {
      setError("删除失败，请稍后重试");
    }
  };

  // Parse document handler
  const handleParseDocument = async (documentId: string) => {
    if (!selectedDataset) return;

    try {
      await ragflowApi.parseDocuments(selectedDataset.id, [documentId]);
      // Refresh documents
      const docs = await ragflowApi.listDocuments(selectedDataset.id);
      setDocuments(docs);
    } catch {
      setError("解析失败，请稍后重试");
    }
  };

  // Delete document handler
  const handleDeleteDocument = async (documentId: string) => {
    if (!selectedDataset) return;
    if (!confirm("确定要删除该文档吗？")) return;

    try {
      await ragflowApi.deleteDocument(selectedDataset.id, documentId);
      setDocuments((prev) => prev.filter((d) => d.id !== documentId));
    } catch {
      setError("删除失败，请稍后重试");
    }
  };

  // Build GraphRAG handler
  const handleBuildGraph = async (datasetId: string) => {
    try {
      await ragflowApi.runGraphRAG(datasetId);
      setError(null);
      alert("知识图谱构建任务已启动");
    } catch {
      setError("启动图谱构建失败");
    }
  };

  // Refresh datasets
  const refreshDatasets = async () => {
    try {
      setIsLoading(true);
      const data = await ragflowApi.listDatasets(1, 100);
      setDatasets(data);
    } catch {
      setError("刷新失败");
    } finally {
      setIsLoading(false);
    }
  };

  // Filtered datasets
  const filteredDatasets = useMemo(() => {
    if (!searchQuery.trim()) return datasets;
    const query = searchQuery.toLowerCase();
    return datasets.filter(
      (d) =>
        d.name.toLowerCase().includes(query) ||
        (d.description && d.description.toLowerCase().includes(query))
    );
  }, [datasets, searchQuery]);

  // Stats
  const stats = useMemo(() => {
    const totalDocs = datasets.reduce((sum, d) => sum + d.document_count, 0);
    const totalChunks = datasets.reduce((sum, d) => sum + d.chunk_count, 0);
    return {
      datasets: datasets.length,
      documents: totalDocs,
      chunks: totalChunks,
    };
  }, [datasets]);

  return (
    <div className="h-full flex flex-col bg-grid-bg relative overflow-hidden">
      {/* Background Effects */}
      <AnimatedGrid opacity={0.015} color={`rgba(${ISDP_COLORS.primaryRgb}, VAR)`} />
      <DataStream count={6} className="opacity-20" />

      {/* Gradient Overlay */}
      <div
        className="absolute inset-0 pointer-events-none"
        style={{
          background: `radial-gradient(ellipse 80% 50% at 50% -10%, rgba(${ISDP_COLORS.primaryRgb}, 0.08), transparent 60%)`,
        }}
      />

      {/* Header */}
      <PageHeader
        icon={<Database className="w-6 h-6" />}
        title="知识库管理"
        subtitle="RAGFlow 知识库创建、文档管理与图谱构建"
        platform="isdp"
        actions={
          <div className="flex items-center gap-3">
            <HealthStatusIndicator status={healthStatus} />
            <motion.button
              whileHover={{ scale: 1.02 }}
              whileTap={{ scale: 0.98 }}
              onClick={() => setShowCreateModal(true)}
              className="flex items-center gap-2 px-4 py-2 rounded-xl text-sm font-semibold text-white transition-all"
              style={{
                background: `linear-gradient(135deg, ${ISDP_COLORS.primary} 0%, ${ISDP_COLORS.dark} 100%)`,
                boxShadow: `0 4px 15px ${ISDP_COLORS.glow}`,
              }}
            >
              <Plus className="w-4 h-4" />
              新建知识库
            </motion.button>
          </div>
        }
      />

      {/* Main Content */}
      <div className="flex-1 overflow-hidden relative z-10 flex">
        {/* Left Panel - Datasets */}
        <div className="w-80 border-r border-grid-border/30 flex flex-col">
          {/* Search & Stats */}
          <div className="p-4 border-b border-grid-border/30">
            <div className="relative mb-4">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-grid-muted" />
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="搜索知识库..."
                className="w-full pl-10 pr-4 py-2.5 rounded-xl bg-grid-bg/80 border border-grid-border/50 text-sm text-grid-text placeholder-grid-muted focus:border-isdp-primary/50 focus:outline-none"
              />
            </div>

            {/* Stats Grid */}
            <div className="grid grid-cols-3 gap-2">
              {[
                { label: "知识库", value: stats.datasets, icon: Database },
                { label: "文档", value: stats.documents, icon: FileText },
                { label: "Chunks", value: stats.chunks, icon: Layers },
              ].map((stat) => (
                <div
                  key={stat.label}
                  className="p-2 rounded-lg text-center"
                  style={{ background: "rgba(14, 20, 32, 0.6)" }}
                >
                  <stat.icon className="w-4 h-4 mx-auto mb-1" style={{ color: ISDP_COLORS.primary }} />
                  <p className="text-sm font-bold font-mono" style={{ color: ISDP_COLORS.primary }}>
                    {stat.value}
                  </p>
                  <p className="text-2xs text-grid-muted">{stat.label}</p>
                </div>
              ))}
            </div>
          </div>

          {/* Dataset List */}
          <div className="flex-1 overflow-auto p-4">
            {isLoading ? (
              <div className="flex items-center justify-center h-32">
                <Loader2 className="w-6 h-6 animate-spin" style={{ color: ISDP_COLORS.primary }} />
              </div>
            ) : filteredDatasets.length > 0 ? (
              <motion.div
                variants={containerVariants}
                initial="hidden"
                animate="visible"
                className="space-y-3"
              >
                {filteredDatasets.map((dataset) => (
                  <DatasetCard
                    key={dataset.id}
                    dataset={dataset}
                    isSelected={selectedDataset?.id === dataset.id}
                    onSelect={() => setSelectedDataset(dataset)}
                    onEdit={() => {}}
                    onDelete={() => handleDeleteDataset(dataset.id)}
                    onViewDocuments={() => setSelectedDataset(dataset)}
                    onBuildGraph={() => handleBuildGraph(dataset.id)}
                  />
                ))}
              </motion.div>
            ) : (
              <div className="flex flex-col items-center justify-center h-32 text-grid-muted">
                <FolderOpen className="w-8 h-8 mb-2 opacity-50" />
                <p className="text-sm">暂无知识库</p>
              </div>
            )}
          </div>

          {/* Refresh Button */}
          <div className="p-4 border-t border-grid-border/30">
            <motion.button
              whileHover={{ scale: 1.02 }}
              whileTap={{ scale: 0.98 }}
              onClick={refreshDatasets}
              disabled={isLoading}
              className="w-full flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl text-sm font-medium text-grid-muted hover:text-grid-text transition-colors"
              style={{ background: "rgba(32, 45, 68, 0.5)" }}
            >
              <RefreshCw className={`w-4 h-4 ${isLoading ? "animate-spin" : ""}`} />
              刷新列表
            </motion.button>
          </div>
        </div>

        {/* Right Panel - Documents */}
        <div className="flex-1 flex flex-col">
          {selectedDataset ? (
            <>
              {/* Dataset Header */}
              <div className="p-6 border-b border-grid-border/30">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-4">
                    <div
                      className="p-3 rounded-xl"
                      style={{ background: ISDP_COLORS.accent }}
                    >
                      <Database className="w-6 h-6" style={{ color: ISDP_COLORS.primary }} />
                    </div>
                    <div>
                      <h2 className="text-lg font-semibold text-grid-text">{selectedDataset.name}</h2>
                      <p className="text-sm text-grid-muted">
                        {selectedDataset.document_count} 文档 · {selectedDataset.chunk_count} Chunks
                      </p>
                    </div>
                  </div>

                  <div className="flex items-center gap-3">
                    <motion.button
                      whileHover={{ scale: 1.02 }}
                      whileTap={{ scale: 0.98 }}
                      onClick={() => handleBuildGraph(selectedDataset.id)}
                      className="flex items-center gap-2 px-4 py-2 rounded-xl text-sm font-medium text-grid-muted hover:text-grid-text transition-colors"
                      style={{ background: "rgba(32, 45, 68, 0.5)" }}
                    >
                      <Network className="w-4 h-4" />
                      构建图谱
                    </motion.button>
                    <motion.button
                      whileHover={{ scale: 1.02 }}
                      whileTap={{ scale: 0.98 }}
                      onClick={() => setShowUploadModal(true)}
                      className="flex items-center gap-2 px-4 py-2 rounded-xl text-sm font-semibold text-white transition-all"
                      style={{
                        background: `linear-gradient(135deg, ${ISDP_COLORS.primary} 0%, ${ISDP_COLORS.dark} 100%)`,
                        boxShadow: `0 4px 15px ${ISDP_COLORS.glow}`,
                      }}
                    >
                      <Upload className="w-4 h-4" />
                      上传文档
                    </motion.button>
                  </div>
                </div>
              </div>

              {/* Documents List */}
              <div className="flex-1 overflow-auto p-6">
                {isLoadingDocuments ? (
                  <div className="flex items-center justify-center h-32">
                    <Loader2 className="w-6 h-6 animate-spin" style={{ color: ISDP_COLORS.primary }} />
                  </div>
                ) : documents.length > 0 ? (
                  <motion.div
                    variants={containerVariants}
                    initial="hidden"
                    animate="visible"
                    className="space-y-3"
                  >
                    {documents.map((doc) => (
                      <DocumentRow
                        key={doc.id}
                        document={doc}
                        onParse={() => handleParseDocument(doc.id)}
                        onDelete={() => handleDeleteDocument(doc.id)}
                        onViewChunks={() => {}}
                      />
                    ))}
                  </motion.div>
                ) : (
                  <div className="flex flex-col items-center justify-center h-64 text-grid-muted">
                    <motion.div
                      animate={{ y: [0, -5, 0] }}
                      transition={{ duration: 2, repeat: Infinity }}
                    >
                      <FileUp className="w-12 h-12 mb-4 opacity-50" />
                    </motion.div>
                    <p className="text-lg font-medium mb-1">暂无文档</p>
                    <p className="text-sm mb-4">上传文档开始构建知识库</p>
                    <motion.button
                      whileHover={{ scale: 1.02 }}
                      whileTap={{ scale: 0.98 }}
                      onClick={() => setShowUploadModal(true)}
                      className="flex items-center gap-2 px-6 py-3 rounded-xl text-sm font-semibold text-white"
                      style={{
                        background: `linear-gradient(135deg, ${ISDP_COLORS.primary} 0%, ${ISDP_COLORS.dark} 100%)`,
                        boxShadow: `0 4px 15px ${ISDP_COLORS.glow}`,
                      }}
                    >
                      <Upload className="w-4 h-4" />
                      上传文档
                    </motion.button>
                  </div>
                )}
              </div>
            </>
          ) : (
            <div className="flex flex-col items-center justify-center h-full text-grid-muted">
              <motion.div
                animate={{ y: [0, -10, 0] }}
                transition={{ duration: 3, repeat: Infinity, ease: "easeInOut" }}
                className="relative mb-6"
              >
                <div
                  className="w-24 h-24 rounded-2xl flex items-center justify-center"
                  style={{
                    background: ISDP_COLORS.accent,
                    border: `2px solid rgba(${ISDP_COLORS.primaryRgb}, 0.3)`,
                  }}
                >
                  <Database className="w-12 h-12" style={{ color: ISDP_COLORS.primary }} />
                </div>
                <motion.div
                  animate={{ scale: [1, 1.2, 1], opacity: [0.5, 1, 0.5] }}
                  transition={{ duration: 2, repeat: Infinity }}
                  className="absolute -inset-4 rounded-3xl"
                  style={{
                    background: `radial-gradient(circle, ${ISDP_COLORS.glow}, transparent 70%)`,
                  }}
                />
              </motion.div>
              <p className="text-xl font-semibold mb-2">选择知识库</p>
              <p className="text-sm text-center max-w-md">
                从左侧选择一个知识库查看文档，或创建新的知识库开始
              </p>
            </div>
          )}
        </div>
      </div>

      {/* Error Toast */}
      <AnimatePresence>
        {error && (
          <motion.div
            initial={{ opacity: 0, y: 50 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: 50 }}
            className="fixed bottom-6 right-6 p-4 rounded-xl bg-red-500/10 border border-red-500/30 text-red-400 flex items-center gap-3 z-50"
          >
            <AlertTriangle className="w-5 h-5" />
            <span className="text-sm">{error}</span>
            <button onClick={() => setError(null)}>
              <X className="w-4 h-4" />
            </button>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Modals */}
      <AnimatePresence>
        {showCreateModal && (
          <CreateDatasetModal
            isOpen={showCreateModal}
            onClose={() => setShowCreateModal(false)}
            onCreate={handleCreateDataset}
          />
        )}
        {showUploadModal && selectedDataset && (
          <UploadModal
            isOpen={showUploadModal}
            onClose={() => setShowUploadModal(false)}
            datasetId={selectedDataset.id}
            onUploadComplete={async () => {
              const docs = await ragflowApi.listDocuments(selectedDataset.id);
              setDocuments(docs);
            }}
          />
        )}
      </AnimatePresence>
    </div>
  );
}

export default KnowledgeManage;
