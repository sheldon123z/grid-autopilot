/**
 * Grid AutoPilot - ISDP Knowledge Management
 * RAGFlow-powered knowledge base management
 */

import { useState, useEffect, useMemo, useRef } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  Database,
  Plus,
  Upload,
  FileText,
  Trash2,
  RefreshCw,
  Loader2,
  X,
  Check,
  Play,
  AlertTriangle,
  CheckCircle2,
  Clock,
  Layers,
  Network,
  Search,
  MoreVertical,
  Eye,
  Cpu,
  HardDrive,
  FileUp,
  FolderOpen,
} from "lucide-react";
import { PageHeader } from "../../components/ui/PageHeader";
import { AnimatedGrid, DataStream } from "../../components/effects";
import { ThemedModal, ThemedButton } from "../../components/ui/ThemedModal";
import { SearchInput } from "../../components/ui/SearchInput";
import { EmptyState } from "../../components/ui/EmptyState";
import { Spinner } from "../../components/ui/LoadingState";
import { containerFastVariants, itemSpringVariants, PLATFORM_COLORS } from "../../utils/animations";
import ragflowApi, {
  Dataset,
  Document as RagflowDocument,
  CreateDatasetRequest,
  HealthStatus,
} from "../../services/ragflowApi";

const COLORS = PLATFORM_COLORS.isdp;

// ============================================
// Types
// ============================================

interface DocumentWithStatus extends RagflowDocument {
  parsing?: boolean;
}

// ============================================
// StatusBadge Component
// ============================================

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
      {status === "RUNNING" && <Loader2 className="w-3 h-3 inline mr-1 animate-spin" />}
      {label}
    </span>
  );
}

// ============================================
// ProgressBar Component
// ============================================

function ProgressBar({ progress, status }: { progress: number; status: string }) {
  const colorClass = status === "FAIL" ? "bg-red-500" : status === "DONE" ? "bg-emerald-500" : "bg-blue-500";
  const glowColor = status === "DONE" ? "rgba(52, 211, 153, 0.5)" : "rgba(59, 130, 246, 0.5)";

  return (
    <div className="w-full h-1.5 bg-grid-border/30 rounded-full overflow-hidden">
      <motion.div
        className={`h-full rounded-full ${colorClass}`}
        initial={{ width: 0 }}
        animate={{ width: `${progress}%` }}
        transition={{ duration: 0.5 }}
        style={{ boxShadow: `0 0 8px ${glowColor}` }}
      />
    </div>
  );
}

// ============================================
// DatasetCard Component
// ============================================

function DatasetCard({
  dataset,
  isSelected,
  onSelect,
  onDelete,
  onViewDocuments,
  onBuildGraph,
}: {
  dataset: Dataset;
  isSelected: boolean;
  onSelect: () => void;
  onDelete: () => void;
  onViewDocuments: () => void;
  onBuildGraph: () => void;
}) {
  const [showMenu, setShowMenu] = useState(false);

  return (
    <motion.div
      variants={itemSpringVariants}
      whileHover={{ scale: 1.02, y: -2 }}
      className={`relative panel p-5 cursor-pointer transition-all duration-300 ${
        isSelected ? "border-isdp-primary/50" : "hover:border-isdp-primary/30"
      }`}
      onClick={onSelect}
      style={{
        background: isSelected
          ? `linear-gradient(165deg, rgba(${COLORS.primaryRgb}, 0.08) 0%, rgba(14, 20, 32, 0.95) 100%)`
          : `linear-gradient(165deg, rgba(14, 20, 32, 0.95) 0%, rgba(10, 14, 24, 0.9) 100%)`,
      }}
    >
      {isSelected && (
        <motion.div
          initial={{ scale: 0 }}
          animate={{ scale: 1 }}
          className="absolute top-3 right-3 w-5 h-5 rounded-full flex items-center justify-center"
          style={{ background: COLORS.primary }}
        >
          <Check className="w-3 h-3 text-white" />
        </motion.div>
      )}

      <div className="flex items-start justify-between mb-4">
        <div className="flex items-center gap-3">
          <div
            className="p-2.5 rounded-xl"
            style={{ background: `rgba(${COLORS.primaryRgb}, 0.15)`, border: `1px solid rgba(${COLORS.primaryRgb}, 0.3)` }}
          >
            <Database className="w-5 h-5" style={{ color: COLORS.primary }} />
          </div>
          <div>
            <h3 className="font-semibold text-grid-text text-sm">{dataset.name}</h3>
            <p className="text-xs text-grid-muted mt-0.5 truncate max-w-[180px]">{dataset.description || "无描述"}</p>
          </div>
        </div>

        <div className="relative">
          <motion.button
            whileHover={{ scale: 1.1 }}
            whileTap={{ scale: 0.95 }}
            onClick={(e) => { e.stopPropagation(); setShowMenu(!showMenu); }}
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
                {[
                  { label: "查看文档", icon: FileText, onClick: onViewDocuments },
                  { label: "构建图谱", icon: Network, onClick: onBuildGraph },
                  { label: "删除", icon: Trash2, onClick: onDelete, danger: true },
                ].map((item) => (
                  <button
                    key={item.label}
                    onClick={() => { item.onClick(); setShowMenu(false); }}
                    className={`w-full flex items-center gap-2 px-3 py-2 text-sm rounded-lg transition-colors ${
                      item.danger ? "text-red-400 hover:bg-red-500/10" : "text-grid-text hover:bg-isdp-primary/10"
                    }`}
                  >
                    <item.icon className="w-4 h-4" />
                    {item.label}
                  </button>
                ))}
              </motion.div>
            )}
          </AnimatePresence>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-3 mb-4">
        {[
          { label: "文档", value: dataset.document_count },
          { label: "Chunks", value: dataset.chunk_count },
        ].map((stat) => (
          <div key={stat.label} className="p-2.5 rounded-lg bg-grid-bg/50">
            <p className="text-2xs text-grid-muted uppercase tracking-wider mb-1">{stat.label}</p>
            <p className="text-lg font-bold font-mono" style={{ color: COLORS.primary }}>{stat.value}</p>
          </div>
        ))}
      </div>

      <div className="flex items-center justify-between text-2xs text-grid-muted pt-3 border-t border-grid-border/30">
        <span className="flex items-center gap-1">
          <Cpu className="w-3 h-3" />
          {dataset.embedding_model || "默认模型"}
        </span>
        <span className="font-mono">{new Date(dataset.update_date).toLocaleDateString()}</span>
      </div>

      {showMenu && <div className="fixed inset-0 z-40" onClick={() => setShowMenu(false)} />}
    </motion.div>
  );
}

// ============================================
// DocumentRow Component
// ============================================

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
      variants={itemSpringVariants}
      className="group flex items-center gap-4 p-4 panel hover:border-isdp-primary/30 transition-all"
    >
      <div className="p-2 rounded-lg shrink-0" style={{ background: `rgba(${COLORS.primaryRgb}, 0.15)` }}>
        <FileText className="w-4 h-4" style={{ color: COLORS.primary }} />
      </div>

      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-2">
          <h4 className="font-medium text-grid-text text-sm truncate">{document.name}</h4>
          <StatusBadge status={document.status} />
        </div>
        <div className="flex items-center gap-4 mt-1 text-xs text-grid-muted">
          <span className="flex items-center gap-1"><HardDrive className="w-3 h-3" />{(document.size / 1024).toFixed(1)} KB</span>
          <span className="flex items-center gap-1"><Layers className="w-3 h-3" />{document.chunk_count} chunks</span>
          <span className="flex items-center gap-1"><Clock className="w-3 h-3" />{new Date(document.create_date).toLocaleDateString()}</span>
        </div>
        {document.status === "RUNNING" && (
          <div className="mt-2">
            <ProgressBar progress={document.progress} status={document.status} />
            <p className="text-xs text-grid-muted mt-1">{document.progress_msg || "处理中..."}</p>
          </div>
        )}
      </div>

      <div className="flex items-center gap-2 opacity-0 group-hover:opacity-100 transition-opacity">
        {document.status === "UNSTART" && (
          <motion.button whileHover={{ scale: 1.1 }} whileTap={{ scale: 0.95 }} onClick={onParse}
            className="p-2 rounded-lg hover:bg-emerald-500/20 transition-colors text-emerald-400" title="开始解析">
            <Play className="w-4 h-4" />
          </motion.button>
        )}
        {document.status === "DONE" && (
          <motion.button whileHover={{ scale: 1.1 }} whileTap={{ scale: 0.95 }} onClick={onViewChunks}
            className="p-2 rounded-lg hover:bg-isdp-primary/20 transition-colors" title="查看 Chunks">
            <Eye className="w-4 h-4" style={{ color: COLORS.primary }} />
          </motion.button>
        )}
        <motion.button whileHover={{ scale: 1.1 }} whileTap={{ scale: 0.95 }} onClick={onDelete}
          className="p-2 rounded-lg hover:bg-red-500/20 transition-colors text-red-400" title="删除">
          <Trash2 className="w-4 h-4" />
        </motion.button>
      </div>
    </motion.div>
  );
}

// ============================================
// HealthStatusIndicator Component
// ============================================

function HealthStatusIndicator({ status }: { status: HealthStatus | null }) {
  if (!status) return null;

  const config = {
    healthy: { color: "text-emerald-400", bg: "bg-emerald-500/20", icon: CheckCircle2, label: "正常" },
    degraded: { color: "text-yellow-400", bg: "bg-yellow-500/20", icon: AlertTriangle, label: "降级" },
    unhealthy: { color: "text-red-400", bg: "bg-red-500/20", icon: AlertTriangle, label: "异常" },
  };

  const { color, bg, icon: Icon, label } = config[status.status];

  return (
    <div className={`flex items-center gap-2 px-3 py-1.5 rounded-xl ${bg}`}>
      <Icon className={`w-4 h-4 ${color}`} />
      <span className={`text-sm font-medium ${color}`}>RAGFlow {label}</span>
      {status.latency_ms && <span className="text-xs text-grid-muted font-mono">{status.latency_ms}ms</span>}
    </div>
  );
}

// ============================================
// Main Component
// ============================================

export function KnowledgeManage() {
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [selectedDataset, setSelectedDataset] = useState<Dataset | null>(null);
  const [documents, setDocuments] = useState<DocumentWithStatus[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isLoadingDocuments, setIsLoadingDocuments] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [healthStatus, setHealthStatus] = useState<HealthStatus | null>(null);
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [showUploadModal, setShowUploadModal] = useState(false);
  const [searchQuery, setSearchQuery] = useState("");

  // Create modal state
  const [createName, setCreateName] = useState("");
  const [createDescription, setCreateDescription] = useState("");
  const [createChunkMethod, setCreateChunkMethod] = useState("naive");
  const [isCreating, setIsCreating] = useState(false);
  const [createError, setCreateError] = useState<string | null>(null);

  // Upload modal state
  const [uploadFiles, setUploadFiles] = useState<File[]>([]);
  const [isUploading, setIsUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState<Record<string, number>>({});
  const fileInputRef = useRef<HTMLInputElement>(null);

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

  useEffect(() => {
    async function loadDatasets() {
      try {
        setIsLoading(true);
        const data = await ragflowApi.listDatasets(1, 100);
        setDatasets(data);
      } catch {
        setError("无法加载知识库列表");
      } finally {
        setIsLoading(false);
      }
    }
    loadDatasets();
  }, []);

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

  const handleCreateDataset = async () => {
    if (!createName.trim()) {
      setCreateError("请输入知识库名称");
      return;
    }
    setIsCreating(true);
    setCreateError(null);
    try {
      const newDataset = await ragflowApi.createDataset({
        name: createName.trim(),
        description: createDescription.trim() || undefined,
        chunk_method: createChunkMethod,
      });
      setDatasets((prev) => [newDataset, ...prev]);
      setCreateName("");
      setCreateDescription("");
      setShowCreateModal(false);
    } catch {
      setCreateError("创建失败，请稍后重试");
    } finally {
      setIsCreating(false);
    }
  };

  const handleDeleteDataset = async (id: string) => {
    if (!confirm("确定要删除该知识库吗？此操作不可恢复。")) return;
    try {
      await ragflowApi.deleteDataset(id);
      setDatasets((prev) => prev.filter((d) => d.id !== id));
      if (selectedDataset?.id === id) setSelectedDataset(null);
    } catch {
      setError("删除失败，请稍后重试");
    }
  };

  const handleParseDocument = async (documentId: string) => {
    if (!selectedDataset) return;
    try {
      await ragflowApi.parseDocuments(selectedDataset.id, [documentId]);
      const docs = await ragflowApi.listDocuments(selectedDataset.id);
      setDocuments(docs);
    } catch {
      setError("解析失败，请稍后重试");
    }
  };

  const handleDeleteDocument = async (documentId: string) => {
    if (!selectedDataset || !confirm("确定要删除该文档吗？")) return;
    try {
      await ragflowApi.deleteDocument(selectedDataset.id, documentId);
      setDocuments((prev) => prev.filter((d) => d.id !== documentId));
    } catch {
      setError("删除失败，请稍后重试");
    }
  };

  const handleBuildGraph = async (datasetId: string) => {
    try {
      await ragflowApi.runGraphRAG(datasetId);
      alert("知识图谱构建任务已启动");
    } catch {
      setError("启动图谱构建失败");
    }
  };

  const handleUpload = async () => {
    if (!uploadFiles.length || !selectedDataset) return;
    setIsUploading(true);
    try {
      for (const file of uploadFiles) {
        await ragflowApi.uploadDocument(selectedDataset.id, file, (progress) => {
          setUploadProgress((prev) => ({ ...prev, [file.name]: progress }));
        });
      }
      const docs = await ragflowApi.listDocuments(selectedDataset.id);
      setDocuments(docs);
      setUploadFiles([]);
      setShowUploadModal(false);
    } catch {
      setError("上传失败，请稍后重试");
    } finally {
      setIsUploading(false);
    }
  };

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

  const filteredDatasets = useMemo(() => {
    if (!searchQuery.trim()) return datasets;
    const query = searchQuery.toLowerCase();
    return datasets.filter((d) => d.name.toLowerCase().includes(query) || d.description?.toLowerCase().includes(query));
  }, [datasets, searchQuery]);

  const stats = useMemo(() => ({
    datasets: datasets.length,
    documents: datasets.reduce((sum, d) => sum + d.document_count, 0),
    chunks: datasets.reduce((sum, d) => sum + d.chunk_count, 0),
  }), [datasets]);

  return (
    <div className="h-full flex flex-col bg-grid-bg relative overflow-hidden">
      <AnimatedGrid opacity={0.015} color={`rgba(${COLORS.primaryRgb}, VAR)`} />
      <DataStream count={6} className="opacity-20" />
      <div className="absolute inset-0 pointer-events-none" style={{
        background: `radial-gradient(ellipse 80% 50% at 50% -10%, rgba(${COLORS.primaryRgb}, 0.08), transparent 60%)`,
      }} />

      <PageHeader
        icon={<Database className="w-6 h-6" />}
        title="知识库管理"
        subtitle="RAGFlow 知识库创建、文档管理与图谱构建"
        platform="isdp"
        actions={
          <div className="flex items-center gap-3">
            <HealthStatusIndicator status={healthStatus} />
            <ThemedButton onClick={() => setShowCreateModal(true)} platform="isdp" icon={<Plus className="w-4 h-4" />}>
              新建知识库
            </ThemedButton>
          </div>
        }
      />

      <div className="flex-1 overflow-hidden relative z-10 flex">
        {/* Left Panel - Datasets */}
        <div className="w-80 border-r border-grid-border/30 flex flex-col">
          <div className="p-4 border-b border-grid-border/30">
            <SearchInput value={searchQuery} onChange={setSearchQuery} placeholder="搜索知识库..." size="sm"
              glowColor={`rgba(${COLORS.primaryRgb}, 0.5)`} className="mb-4" />
            <div className="grid grid-cols-3 gap-2">
              {[
                { label: "知识库", value: stats.datasets, icon: Database },
                { label: "文档", value: stats.documents, icon: FileText },
                { label: "Chunks", value: stats.chunks, icon: Layers },
              ].map((stat) => (
                <div key={stat.label} className="p-2 rounded-lg text-center" style={{ background: "rgba(14, 20, 32, 0.6)" }}>
                  <stat.icon className="w-4 h-4 mx-auto mb-1" style={{ color: COLORS.primary }} />
                  <p className="text-sm font-bold font-mono" style={{ color: COLORS.primary }}>{stat.value}</p>
                  <p className="text-2xs text-grid-muted">{stat.label}</p>
                </div>
              ))}
            </div>
          </div>

          <div className="flex-1 overflow-auto p-4">
            {isLoading ? (
              <div className="flex items-center justify-center h-32"><Spinner /></div>
            ) : filteredDatasets.length > 0 ? (
              <motion.div variants={containerFastVariants} initial="hidden" animate="visible" className="space-y-3">
                {filteredDatasets.map((dataset) => (
                  <DatasetCard
                    key={dataset.id}
                    dataset={dataset}
                    isSelected={selectedDataset?.id === dataset.id}
                    onSelect={() => setSelectedDataset(dataset)}
                    onDelete={() => handleDeleteDataset(dataset.id)}
                    onViewDocuments={() => setSelectedDataset(dataset)}
                    onBuildGraph={() => handleBuildGraph(dataset.id)}
                  />
                ))}
              </motion.div>
            ) : (
              <EmptyState type="empty" icon={<FolderOpen className="w-12 h-12" />} title="暂无知识库" />
            )}
          </div>

          <div className="p-4 border-t border-grid-border/30">
            <motion.button whileHover={{ scale: 1.02 }} whileTap={{ scale: 0.98 }} onClick={refreshDatasets} disabled={isLoading}
              className="w-full flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl text-sm font-medium text-grid-muted hover:text-grid-text transition-colors"
              style={{ background: "rgba(32, 45, 68, 0.5)" }}>
              <RefreshCw className={`w-4 h-4 ${isLoading ? "animate-spin" : ""}`} />
              刷新列表
            </motion.button>
          </div>
        </div>

        {/* Right Panel - Documents */}
        <div className="flex-1 flex flex-col">
          {selectedDataset ? (
            <>
              <div className="p-6 border-b border-grid-border/30">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-4">
                    <div className="p-3 rounded-xl" style={{ background: `rgba(${COLORS.primaryRgb}, 0.15)` }}>
                      <Database className="w-6 h-6" style={{ color: COLORS.primary }} />
                    </div>
                    <div>
                      <h2 className="text-lg font-semibold text-grid-text">{selectedDataset.name}</h2>
                      <p className="text-sm text-grid-muted">{selectedDataset.document_count} 文档 · {selectedDataset.chunk_count} Chunks</p>
                    </div>
                  </div>
                  <div className="flex items-center gap-3">
                    <ThemedButton onClick={() => handleBuildGraph(selectedDataset.id)} variant="secondary" platform="isdp"
                      icon={<Network className="w-4 h-4" />}>构建图谱</ThemedButton>
                    <ThemedButton onClick={() => setShowUploadModal(true)} platform="isdp" icon={<Upload className="w-4 h-4" />}>
                      上传文档
                    </ThemedButton>
                  </div>
                </div>
              </div>

              <div className="flex-1 overflow-auto p-6">
                {isLoadingDocuments ? (
                  <div className="flex items-center justify-center h-32"><Spinner /></div>
                ) : documents.length > 0 ? (
                  <motion.div variants={containerFastVariants} initial="hidden" animate="visible" className="space-y-3">
                    {documents.map((doc) => (
                      <DocumentRow key={doc.id} document={doc} onParse={() => handleParseDocument(doc.id)}
                        onDelete={() => handleDeleteDocument(doc.id)} onViewChunks={() => {}} />
                    ))}
                  </motion.div>
                ) : (
                  <EmptyState type="empty" icon={<FileUp className="w-12 h-12" />} title="暂无文档" description="上传文档开始构建知识库"
                    action={{ label: "上传文档", onClick: () => setShowUploadModal(true) }} />
                )}
              </div>
            </>
          ) : (
            <div className="flex flex-col items-center justify-center h-full text-grid-muted">
              <motion.div animate={{ y: [0, -10, 0] }} transition={{ duration: 3, repeat: Infinity, ease: "easeInOut" }}
                className="relative mb-6">
                <div className="w-24 h-24 rounded-2xl flex items-center justify-center"
                  style={{ background: `rgba(${COLORS.primaryRgb}, 0.15)`, border: `2px solid rgba(${COLORS.primaryRgb}, 0.3)` }}>
                  <Database className="w-12 h-12" style={{ color: COLORS.primary }} />
                </div>
              </motion.div>
              <p className="text-xl font-semibold mb-2">选择知识库</p>
              <p className="text-sm text-center max-w-md">从左侧选择一个知识库查看文档，或创建新的知识库开始</p>
            </div>
          )}
        </div>
      </div>

      {/* Error Toast */}
      <AnimatePresence>
        {error && (
          <motion.div initial={{ opacity: 0, y: 50 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: 50 }}
            className="fixed bottom-6 right-6 p-4 rounded-xl bg-red-500/10 border border-red-500/30 text-red-400 flex items-center gap-3 z-50">
            <AlertTriangle className="w-5 h-5" />
            <span className="text-sm">{error}</span>
            <button onClick={() => setError(null)}><X className="w-4 h-4" /></button>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Create Dataset Modal */}
      <ThemedModal isOpen={showCreateModal} onClose={() => setShowCreateModal(false)} title="创建知识库"
        icon={<Plus className="w-5 h-5" />} platform="isdp"
        footer={
          <>
            <ThemedButton onClick={() => setShowCreateModal(false)} variant="secondary">取消</ThemedButton>
            <ThemedButton onClick={handleCreateDataset} disabled={isCreating || !createName.trim()} loading={isCreating}
              platform="isdp" icon={<Plus className="w-4 h-4" />}>创建</ThemedButton>
          </>
        }>
        <div className="space-y-4">
          <div>
            <label className="block text-sm text-grid-text mb-2">知识库名称 <span className="text-red-400">*</span></label>
            <input type="text" value={createName} onChange={(e) => setCreateName(e.target.value)} placeholder="例如：电网规程知识库"
              className="w-full px-4 py-3 rounded-xl bg-grid-bg/80 border border-grid-border/50 text-grid-text placeholder-grid-muted focus:border-isdp-primary/50 focus:outline-none" />
          </div>
          <div>
            <label className="block text-sm text-grid-text mb-2">描述</label>
            <textarea value={createDescription} onChange={(e) => setCreateDescription(e.target.value)} placeholder="知识库的用途和内容描述..." rows={3}
              className="w-full px-4 py-3 rounded-xl bg-grid-bg/80 border border-grid-border/50 text-grid-text placeholder-grid-muted focus:border-isdp-primary/50 focus:outline-none resize-none" />
          </div>
          <div>
            <label className="block text-sm text-grid-text mb-2">分块方法</label>
            <div className="grid grid-cols-3 gap-2">
              {[{ key: "naive", label: "通用分块" }, { key: "qa", label: "问答对" }, { key: "manual", label: "手动分块" }].map((method) => (
                <motion.button key={method.key} whileHover={{ scale: 1.02 }} whileTap={{ scale: 0.98 }} onClick={() => setCreateChunkMethod(method.key)}
                  className={`px-3 py-2 rounded-xl text-sm font-medium transition-all ${createChunkMethod === method.key ? "text-white" : "text-grid-muted hover:text-grid-text"}`}
                  style={{
                    background: createChunkMethod === method.key ? `linear-gradient(135deg, ${COLORS.primary} 0%, ${COLORS.dim} 100%)` : "rgba(32, 45, 68, 0.5)",
                    border: `1px solid ${createChunkMethod === method.key ? `rgba(${COLORS.primaryRgb}, 0.5)` : "rgba(48, 68, 100, 0.5)"}`,
                  }}>
                  {method.label}
                </motion.button>
              ))}
            </div>
          </div>
          {createError && <div className="p-3 rounded-xl bg-red-500/10 border border-red-500/30 text-red-400 text-sm">{createError}</div>}
        </div>
      </ThemedModal>

      {/* Upload Modal */}
      <ThemedModal isOpen={showUploadModal} onClose={() => setShowUploadModal(false)} title="上传文档"
        icon={<Upload className="w-5 h-5" />} platform="isdp"
        footer={
          <>
            <ThemedButton onClick={() => setShowUploadModal(false)} variant="secondary">取消</ThemedButton>
            <ThemedButton onClick={handleUpload} disabled={isUploading || !uploadFiles.length} loading={isUploading}
              platform="isdp" icon={<Upload className="w-4 h-4" />}>上传</ThemedButton>
          </>
        }>
        <div
          onDrop={(e) => { e.preventDefault(); if (e.dataTransfer.files) setUploadFiles(Array.from(e.dataTransfer.files)); }}
          onDragOver={(e) => e.preventDefault()}
          onClick={() => fileInputRef.current?.click()}
          className="border-2 border-dashed border-grid-border/50 rounded-2xl p-8 text-center cursor-pointer hover:border-isdp-primary/50 transition-colors">
          <input ref={fileInputRef} type="file" multiple accept=".pdf,.doc,.docx,.txt,.md"
            onChange={(e) => { if (e.target.files) setUploadFiles(Array.from(e.target.files)); }} className="hidden" />
          <motion.div animate={{ y: [0, -5, 0] }} transition={{ duration: 2, repeat: Infinity }}>
            <FileUp className="w-12 h-12 mx-auto mb-4" style={{ color: COLORS.primary }} />
          </motion.div>
          <p className="text-grid-text font-medium mb-1">拖拽文件到此处或点击选择</p>
          <p className="text-xs text-grid-muted">支持 PDF, Word, TXT, Markdown</p>
        </div>
        {uploadFiles.length > 0 && (
          <div className="mt-4 space-y-2 max-h-40 overflow-auto">
            {uploadFiles.map((file, i) => (
              <div key={i} className="flex items-center justify-between p-3 rounded-xl bg-grid-bg/50">
                <div className="flex items-center gap-2 min-w-0">
                  <FileText className="w-4 h-4 text-isdp-primary shrink-0" />
                  <span className="text-sm text-grid-text truncate">{file.name}</span>
                </div>
                <div className="flex items-center gap-2 shrink-0">
                  {uploadProgress[file.name] !== undefined && (
                    <span className="text-xs text-grid-muted font-mono">{Math.round(uploadProgress[file.name])}%</span>
                  )}
                  <button onClick={() => setUploadFiles(uploadFiles.filter((_, j) => j !== i))} className="p-1 rounded hover:bg-grid-panel/50">
                    <X className="w-3 h-3 text-grid-muted" />
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </ThemedModal>
    </div>
  );
}

export default KnowledgeManage;
