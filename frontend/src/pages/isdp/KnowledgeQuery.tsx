// ============================================
// Grid AutoPilot - ISDP Knowledge Query Center
// Electric Control Room v3.0 - Purple Theme
// ============================================
// Global RAGFlow-powered knowledge search with:
// - Semantic search across multiple datasets
// - Knowledge graph visualization
// - Real-time result highlighting
// ============================================

import { useState, useEffect, useCallback, useMemo, useRef } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  Search,
  Database,
  Zap,
  Loader2,
  X,
  Filter,
  ChevronDown,
  ChevronRight,
  BookOpen,
  FileText,
  Star,
  StarOff,
  Copy,
  Check,
  ExternalLink,
  Tag,
  Network,
  Layers,
  TrendingUp,
  RefreshCw,
  Settings2,
  Sparkles,
  Eye,
  BarChart3,
  Circle,
  ArrowRight,
  Maximize2,
  Minimize2,
} from "lucide-react";
import { useTranslation } from "../../hooks/useTranslation";
import { PageHeader } from "../../components/ui/PageHeader";
import { AnimatedGrid, DataStream } from "../../components/effects";
import DOMPurify from "dompurify";
import ragflowApi, {
  Dataset,
  RetrievalResult,
  KnowledgeGraph,
  GraphNode,
  GraphEdge,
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
  exit: {
    opacity: 0,
    y: -20,
    scale: 0.95,
    transition: { duration: 0.2 },
  },
};

const pulseVariants = {
  pulse: {
    boxShadow: [
      `0 0 0 0 ${ISDP_COLORS.glow}`,
      `0 0 0 8px rgba(167, 139, 250, 0)`,
    ],
    transition: {
      duration: 1.5,
      repeat: Infinity,
      ease: "easeInOut",
    },
  },
};

// ============================================
// Types
// ============================================

interface EnhancedRetrievalResult extends RetrievalResult {
  sourceDataset?: string;
  sourceDatasetId?: string;
}

// ============================================
// Components
// ============================================

// Relevance Score Indicator with Glow Effect
function RelevanceIndicator({ score }: { score: number }) {
  const percentage = Math.round(score * 100);
  const getColor = () => {
    if (percentage >= 90) return "text-emerald-400";
    if (percentage >= 70) return "text-yellow-400";
    return "text-orange-400";
  };
  const getBarColor = () => {
    if (percentage >= 90) return "bg-emerald-500";
    if (percentage >= 70) return "bg-yellow-500";
    return "bg-orange-500";
  };
  const getGlow = () => {
    if (percentage >= 90) return "rgba(52, 211, 153, 0.5)";
    if (percentage >= 70) return "rgba(250, 204, 21, 0.5)";
    return "rgba(249, 115, 22, 0.5)";
  };

  return (
    <div className="flex items-center gap-2">
      <div className="w-16 h-1.5 bg-grid-border/50 rounded-full overflow-hidden">
        <motion.div
          className={`h-full rounded-full ${getBarColor()}`}
          initial={{ width: 0 }}
          animate={{ width: `${percentage}%` }}
          transition={{ duration: 0.8, ease: "easeOut" }}
          style={{ boxShadow: `0 0 8px ${getGlow()}` }}
        />
      </div>
      <span className={`text-xs font-mono font-bold ${getColor()}`}>
        {percentage}%
      </span>
    </div>
  );
}

// Dataset Selection Chips
function DatasetChip({
  dataset,
  isSelected,
  onToggle,
}: {
  dataset: Dataset;
  isSelected: boolean;
  onToggle: () => void;
}) {
  return (
    <motion.button
      whileHover={{ scale: 1.02, y: -1 }}
      whileTap={{ scale: 0.98 }}
      onClick={onToggle}
      className={`flex items-center gap-2 px-3 py-2 rounded-xl text-sm font-medium transition-all ${
        isSelected
          ? "text-white"
          : "text-grid-muted hover:text-grid-text"
      }`}
      style={{
        background: isSelected
          ? `linear-gradient(135deg, ${ISDP_COLORS.primary} 0%, ${ISDP_COLORS.dark} 100%)`
          : "rgba(32, 45, 68, 0.5)",
        border: `1px solid ${isSelected ? "rgba(167, 139, 250, 0.5)" : "rgba(48, 68, 100, 0.5)"}`,
        boxShadow: isSelected ? `0 4px 15px ${ISDP_COLORS.glow}` : "none",
      }}
    >
      <Database className="w-3.5 h-3.5" />
      <span className="truncate max-w-[120px]">{dataset.name}</span>
      <span
        className="text-xs opacity-75 font-mono"
        style={{ color: isSelected ? "rgba(255,255,255,0.7)" : "inherit" }}
      >
        {dataset.document_count}
      </span>
    </motion.button>
  );
}

// Search Result Card
function SearchResultCard({
  result,
  index,
  isFavorite,
  onToggleFavorite,
}: {
  result: EnhancedRetrievalResult;
  index: number;
  isFavorite: boolean;
  onToggleFavorite: () => void;
}) {
  const [copied, setCopied] = useState(false);
  const [expanded, setExpanded] = useState(false);

  const handleCopy = () => {
    navigator.clipboard.writeText(result.content);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  // Safely render highlighted content
  const renderHighlight = () => {
    if (result.highlight) {
      return (
        <span
          dangerouslySetInnerHTML={{
            __html: DOMPurify.sanitize(result.highlight),
          }}
        />
      );
    }
    return result.content;
  };

  return (
    <motion.div
      variants={itemVariants}
      custom={index}
      initial="hidden"
      animate="visible"
      exit="exit"
      whileHover={{ scale: 1.01, y: -2 }}
      className="group relative panel p-5 hover:border-isdp-primary/50 transition-all duration-300"
      style={{
        background: `linear-gradient(165deg, rgba(14, 20, 32, 0.95) 0%, rgba(10, 14, 24, 0.9) 100%)`,
      }}
    >
      {/* Left accent bar */}
      <div
        className="absolute left-0 top-0 bottom-0 w-1 rounded-l-xl transition-all duration-300"
        style={{
          background: `linear-gradient(180deg, ${ISDP_COLORS.primary} 0%, ${ISDP_COLORS.dark} 100%)`,
          boxShadow: `0 0 12px ${ISDP_COLORS.glow}`,
        }}
      />

      {/* Header */}
      <div className="flex items-start justify-between gap-3 mb-3">
        <div className="flex items-center gap-3 min-w-0">
          <div className="p-2 rounded-lg" style={{ background: ISDP_COLORS.accent }}>
            <FileText className="w-4 h-4" style={{ color: ISDP_COLORS.primary }} />
          </div>
          <div className="min-w-0">
            <h3 className="font-semibold text-grid-text truncate text-sm">
              {result.document_name || `文档 ${result.document_id.slice(0, 8)}`}
            </h3>
            {result.sourceDataset && (
              <p className="text-xs text-grid-muted mt-0.5 font-mono truncate flex items-center gap-1">
                <Database className="w-3 h-3" />
                {result.sourceDataset}
              </p>
            )}
          </div>
        </div>
        <div className="flex items-center gap-2 shrink-0">
          <RelevanceIndicator score={result.score} />
        </div>
      </div>

      {/* Content */}
      <div
        className={`text-sm text-grid-muted mb-3 leading-relaxed ${
          expanded ? "" : "line-clamp-3"
        }`}
      >
        {renderHighlight()}
      </div>

      {/* Expand/Collapse */}
      {result.content.length > 200 && (
        <button
          onClick={() => setExpanded(!expanded)}
          className="text-xs text-isdp-primary hover:underline mb-3 flex items-center gap-1"
        >
          {expanded ? "收起" : "展开全文"}
          <ChevronDown
            className={`w-3 h-3 transition-transform ${expanded ? "rotate-180" : ""}`}
          />
        </button>
      )}

      {/* Keywords */}
      {result.important_keywords && result.important_keywords.length > 0 && (
        <div className="flex items-center gap-2 mb-3">
          <Tag className="w-3 h-3 text-grid-muted" />
          <div className="flex flex-wrap gap-1.5">
            {result.important_keywords.slice(0, 5).map((keyword, i) => (
              <motion.span
                key={i}
                initial={{ opacity: 0, scale: 0.8 }}
                animate={{ opacity: 1, scale: 1 }}
                transition={{ delay: 0.1 * i }}
                className="text-xs px-2 py-0.5 rounded-full font-medium"
                style={{
                  background: ISDP_COLORS.accent,
                  color: ISDP_COLORS.primary,
                  border: `1px solid rgba(167, 139, 250, 0.3)`,
                }}
              >
                {keyword}
              </motion.span>
            ))}
          </div>
        </div>
      )}

      {/* Footer */}
      <div className="flex items-center justify-between text-xs text-grid-muted pt-3 border-t border-grid-border/30">
        <span className="font-mono">ID: {result.document_id.slice(0, 12)}...</span>
        <div className="flex items-center gap-1 opacity-0 group-hover:opacity-100 transition-all duration-300">
          <motion.button
            whileHover={{ scale: 1.1 }}
            whileTap={{ scale: 0.95 }}
            onClick={handleCopy}
            className="p-1.5 rounded-lg hover:bg-isdp-primary/20 transition-colors"
            title="复制内容"
          >
            {copied ? (
              <Check className="w-3.5 h-3.5 text-emerald-400" />
            ) : (
              <Copy className="w-3.5 h-3.5" />
            )}
          </motion.button>
          <motion.button
            whileHover={{ scale: 1.1 }}
            whileTap={{ scale: 0.95 }}
            onClick={onToggleFavorite}
            className="p-1.5 rounded-lg hover:bg-isdp-primary/20 transition-colors"
            title={isFavorite ? "取消收藏" : "收藏"}
          >
            {isFavorite ? (
              <Star className="w-3.5 h-3.5 text-amber-400 fill-amber-400" />
            ) : (
              <StarOff className="w-3.5 h-3.5" />
            )}
          </motion.button>
          <motion.button
            whileHover={{ scale: 1.1 }}
            whileTap={{ scale: 0.95 }}
            className="p-1.5 rounded-lg hover:bg-isdp-primary/20 transition-colors"
            title="查看详情"
          >
            <ExternalLink className="w-3.5 h-3.5" />
          </motion.button>
        </div>
      </div>
    </motion.div>
  );
}

// Simple Knowledge Graph Visualization using CSS
function KnowledgeGraphViewer({
  graph,
  isExpanded,
  onToggleExpand,
}: {
  graph: { nodes: GraphNode[]; edges: GraphEdge[] } | null;
  isExpanded: boolean;
  onToggleExpand: () => void;
}) {
  if (!graph || graph.nodes.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center h-full text-grid-muted py-12">
        <Network className="w-12 h-12 mb-4 opacity-50" />
        <p className="text-sm">暂无知识图谱数据</p>
        <p className="text-xs mt-1">请先执行搜索或选择包含图谱的知识库</p>
      </div>
    );
  }

  // Group nodes by type
  const nodesByType = useMemo(() => {
    const grouped: Record<string, GraphNode[]> = {};
    graph.nodes.forEach((node) => {
      const type = node.type || "其他";
      if (!grouped[type]) grouped[type] = [];
      grouped[type].push(node);
    });
    return grouped;
  }, [graph.nodes]);

  const typeColors: Record<string, string> = {
    设备: "#00ffd0",
    人员: "#a78bfa",
    地点: "#ff6b8a",
    事件: "#ffc107",
    规程: "#00bcd4",
    其他: "#607d8b",
  };

  return (
    <div
      className={`relative panel p-4 transition-all duration-500 ${
        isExpanded ? "fixed inset-4 z-50" : ""
      }`}
    >
      {/* Header */}
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center gap-2">
          <Network className="w-5 h-5" style={{ color: ISDP_COLORS.primary }} />
          <h3 className="font-semibold text-grid-text">知识图谱</h3>
          <span className="text-xs text-grid-muted font-mono">
            {graph.nodes.length} 节点 / {graph.edges.length} 关系
          </span>
        </div>
        <motion.button
          whileHover={{ scale: 1.1 }}
          whileTap={{ scale: 0.95 }}
          onClick={onToggleExpand}
          className="p-1.5 rounded-lg hover:bg-isdp-primary/20 transition-colors"
        >
          {isExpanded ? (
            <Minimize2 className="w-4 h-4" />
          ) : (
            <Maximize2 className="w-4 h-4" />
          )}
        </motion.button>
      </div>

      {/* Legend */}
      <div className="flex flex-wrap gap-2 mb-4">
        {Object.entries(nodesByType).map(([type, nodes]) => (
          <div
            key={type}
            className="flex items-center gap-1.5 px-2 py-1 rounded-lg text-xs"
            style={{ background: "rgba(32, 45, 68, 0.5)" }}
          >
            <Circle
              className="w-2.5 h-2.5"
              style={{ color: typeColors[type] || typeColors["其他"], fill: typeColors[type] || typeColors["其他"] }}
            />
            <span className="text-grid-muted">{type}</span>
            <span className="text-grid-dim font-mono">({nodes.length})</span>
          </div>
        ))}
      </div>

      {/* Graph Content - Simplified Node List */}
      <div
        className={`overflow-auto ${isExpanded ? "max-h-[calc(100vh-200px)]" : "max-h-64"}`}
      >
        <div className="grid grid-cols-1 gap-2">
          {Object.entries(nodesByType).map(([type, nodes]) => (
            <div key={type} className="space-y-1">
              <p
                className="text-xs font-semibold uppercase tracking-wider px-2"
                style={{ color: typeColors[type] || typeColors["其他"] }}
              >
                {type}
              </p>
              <div className="flex flex-wrap gap-1.5 pl-2">
                {nodes.slice(0, isExpanded ? 50 : 10).map((node) => (
                  <motion.div
                    key={node.id}
                    initial={{ opacity: 0, scale: 0.8 }}
                    animate={{ opacity: 1, scale: 1 }}
                    whileHover={{ scale: 1.05 }}
                    className="px-2.5 py-1.5 rounded-lg text-xs cursor-pointer transition-all"
                    style={{
                      background: "rgba(14, 20, 32, 0.8)",
                      border: `1px solid ${typeColors[type] || typeColors["其他"]}40`,
                      boxShadow: `0 0 8px ${typeColors[type] || typeColors["其他"]}20`,
                    }}
                    title={node.description || node.name}
                  >
                    <span className="text-grid-text">{node.name}</span>
                  </motion.div>
                ))}
                {nodes.length > (isExpanded ? 50 : 10) && (
                  <span className="text-xs text-grid-muted self-center">
                    +{nodes.length - (isExpanded ? 50 : 10)} 更多
                  </span>
                )}
              </div>
            </div>
          ))}
        </div>

        {/* Relationships */}
        {graph.edges.length > 0 && (
          <div className="mt-4 pt-4 border-t border-grid-border/30">
            <p className="text-xs font-semibold text-grid-muted uppercase tracking-wider mb-2 px-2">
              关系 ({graph.edges.length})
            </p>
            <div className="space-y-1 pl-2">
              {graph.edges.slice(0, isExpanded ? 20 : 5).map((edge, i) => (
                <div
                  key={i}
                  className="flex items-center gap-2 text-xs text-grid-muted"
                >
                  <span className="text-grid-text">{edge.source}</span>
                  <ArrowRight className="w-3 h-3" style={{ color: ISDP_COLORS.primary }} />
                  <span
                    className="px-1.5 py-0.5 rounded text-2xs"
                    style={{ background: ISDP_COLORS.accent, color: ISDP_COLORS.primary }}
                  >
                    {edge.label || "关联"}
                  </span>
                  <ArrowRight className="w-3 h-3" style={{ color: ISDP_COLORS.primary }} />
                  <span className="text-grid-text">{edge.target}</span>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

// Advanced Search Options Panel
function SearchOptionsPanel({
  topK,
  setTopK,
  scoreThreshold,
  setScoreThreshold,
  enableHighlight,
  setEnableHighlight,
}: {
  topK: number;
  setTopK: (v: number) => void;
  scoreThreshold: number;
  setScoreThreshold: (v: number) => void;
  enableHighlight: boolean;
  setEnableHighlight: (v: boolean) => void;
}) {
  const [isOpen, setIsOpen] = useState(false);

  return (
    <div className="relative">
      <motion.button
        whileHover={{ scale: 1.02 }}
        whileTap={{ scale: 0.98 }}
        onClick={() => setIsOpen(!isOpen)}
        className="flex items-center gap-2 px-3 py-2 rounded-xl text-sm font-medium transition-all"
        style={{
          background: "rgba(32, 45, 68, 0.5)",
          border: "1px solid rgba(48, 68, 100, 0.5)",
        }}
      >
        <Settings2 className="w-4 h-4" />
        高级选项
        <ChevronDown
          className={`w-4 h-4 transition-transform ${isOpen ? "rotate-180" : ""}`}
        />
      </motion.button>

      <AnimatePresence>
        {isOpen && (
          <motion.div
            initial={{ opacity: 0, y: -10, scale: 0.95 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: -10, scale: 0.95 }}
            className="absolute top-full left-0 mt-2 w-72 panel p-4 z-50"
          >
            {/* Top K */}
            <div className="mb-4">
              <label className="flex items-center justify-between text-sm text-grid-text mb-2">
                <span>返回结果数量</span>
                <span className="font-mono text-isdp-primary">{topK}</span>
              </label>
              <input
                type="range"
                min={1}
                max={20}
                value={topK}
                onChange={(e) => setTopK(Number(e.target.value))}
                className="w-full h-2 rounded-full appearance-none cursor-pointer"
                style={{
                  background: `linear-gradient(to right, ${ISDP_COLORS.primary} ${(topK / 20) * 100}%, rgba(48, 68, 100, 0.5) ${(topK / 20) * 100}%)`,
                }}
              />
            </div>

            {/* Score Threshold */}
            <div className="mb-4">
              <label className="flex items-center justify-between text-sm text-grid-text mb-2">
                <span>相似度阈值</span>
                <span className="font-mono text-isdp-primary">{scoreThreshold.toFixed(2)}</span>
              </label>
              <input
                type="range"
                min={0}
                max={100}
                value={scoreThreshold * 100}
                onChange={(e) => setScoreThreshold(Number(e.target.value) / 100)}
                className="w-full h-2 rounded-full appearance-none cursor-pointer"
                style={{
                  background: `linear-gradient(to right, ${ISDP_COLORS.primary} ${scoreThreshold * 100}%, rgba(48, 68, 100, 0.5) ${scoreThreshold * 100}%)`,
                }}
              />
            </div>

            {/* Highlight Toggle */}
            <div className="flex items-center justify-between">
              <span className="text-sm text-grid-text">高亮关键词</span>
              <motion.button
                whileTap={{ scale: 0.95 }}
                onClick={() => setEnableHighlight(!enableHighlight)}
                className={`w-10 h-6 rounded-full transition-all ${
                  enableHighlight ? "bg-isdp-primary" : "bg-grid-border"
                }`}
              >
                <motion.div
                  animate={{ x: enableHighlight ? 18 : 2 }}
                  className="w-4 h-4 bg-white rounded-full"
                />
              </motion.button>
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {isOpen && (
        <div className="fixed inset-0 z-40" onClick={() => setIsOpen(false)} />
      )}
    </div>
  );
}

// ============================================
// Main Component
// ============================================

export function KnowledgeQuery() {
  const { t } = useTranslation("knowledge");

  // State
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [selectedDatasetIds, setSelectedDatasetIds] = useState<Set<string>>(new Set());
  const [searchQuery, setSearchQuery] = useState("");
  const [results, setResults] = useState<EnhancedRetrievalResult[]>([]);
  const [isSearching, setIsSearching] = useState(false);
  const [isLoadingDatasets, setIsLoadingDatasets] = useState(true);
  const [favorites, setFavorites] = useState<Set<string>>(new Set());
  const [error, setError] = useState<string | null>(null);
  const [isFocused, setIsFocused] = useState(false);

  // Graph state
  const [knowledgeGraph, setKnowledgeGraph] = useState<{
    nodes: GraphNode[];
    edges: GraphEdge[];
  } | null>(null);
  const [isGraphExpanded, setIsGraphExpanded] = useState(false);
  const [showGraph, setShowGraph] = useState(false);

  // Search options
  const [topK, setTopK] = useState(10);
  const [scoreThreshold, setScoreThreshold] = useState(0.3);
  const [enableHighlight, setEnableHighlight] = useState(true);

  const searchInputRef = useRef<HTMLInputElement>(null);

  // Load datasets on mount
  useEffect(() => {
    async function loadDatasets() {
      try {
        setIsLoadingDatasets(true);
        const data = await ragflowApi.listDatasets(1, 100);
        setDatasets(data);
        // Auto-select all datasets by default
        setSelectedDatasetIds(new Set(data.map((d) => d.id)));
      } catch (err) {
        console.error("Failed to load datasets:", err);
        setError("无法加载知识库列表，请检查 RAGFlow 服务状态");
      } finally {
        setIsLoadingDatasets(false);
      }
    }
    loadDatasets();
  }, []);

  // Toggle dataset selection
  const toggleDataset = (id: string) => {
    setSelectedDatasetIds((prev) => {
      const next = new Set(prev);
      if (next.has(id)) {
        next.delete(id);
      } else {
        next.add(id);
      }
      return next;
    });
  };

  // Select/Deselect all datasets
  const toggleAllDatasets = () => {
    if (selectedDatasetIds.size === datasets.length) {
      setSelectedDatasetIds(new Set());
    } else {
      setSelectedDatasetIds(new Set(datasets.map((d) => d.id)));
    }
  };

  // Perform search
  const handleSearch = useCallback(async () => {
    if (!searchQuery.trim()) return;
    if (selectedDatasetIds.size === 0) {
      setError("请至少选择一个知识库");
      return;
    }

    setIsSearching(true);
    setError(null);
    setResults([]);

    try {
      const datasetIds = Array.from(selectedDatasetIds);
      const data = await ragflowApi.retrieve(datasetIds, searchQuery, {
        top_k: topK,
        score_threshold: scoreThreshold,
        highlight: enableHighlight,
      });

      // Enhance results with dataset names
      const datasetMap = new Map(datasets.map((d) => [d.id, d.name]));
      const enhancedResults: EnhancedRetrievalResult[] = data.map((r) => ({
        ...r,
        sourceDataset: datasetMap.get(r.document_id.split("_")[0]) || "未知知识库",
        sourceDatasetId: r.document_id.split("_")[0],
      }));

      setResults(enhancedResults);

      // Try to load knowledge graph for first selected dataset
      if (datasetIds.length === 1) {
        try {
          const graphData = await ragflowApi.getKnowledgeGraph(datasetIds[0]);
          setKnowledgeGraph(graphData);
          setShowGraph(true);
        } catch {
          // Graph may not be available, that's OK
          setKnowledgeGraph(null);
        }
      }
    } catch (err) {
      console.error("Search failed:", err);
      setError("搜索失败，请稍后重试");
    } finally {
      setIsSearching(false);
    }
  }, [searchQuery, selectedDatasetIds, datasets, topK, scoreThreshold, enableHighlight]);

  // Toggle favorite
  const toggleFavorite = (id: string) => {
    setFavorites((prev) => {
      const next = new Set(prev);
      if (next.has(id)) {
        next.delete(id);
      } else {
        next.add(id);
      }
      return next;
    });
  };

  // Stats
  const stats = useMemo(() => {
    const totalDocs = datasets.reduce((sum, d) => sum + d.document_count, 0);
    const totalChunks = datasets.reduce((sum, d) => sum + d.chunk_count, 0);
    return {
      datasets: datasets.length,
      documents: totalDocs,
      chunks: totalChunks,
      selected: selectedDatasetIds.size,
    };
  }, [datasets, selectedDatasetIds]);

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
        icon={<Search className="w-6 h-6" />}
        title="知识库检索"
        subtitle="跨知识库语义搜索与知识图谱探索"
        platform="isdp"
        actions={
          <div className="flex items-center gap-3">
            <motion.button
              whileHover={{ scale: 1.02 }}
              whileTap={{ scale: 0.98 }}
              onClick={() => setShowGraph(!showGraph)}
              className={`flex items-center gap-2 px-4 py-2 rounded-xl text-sm font-medium transition-all ${
                showGraph ? "text-white" : "text-grid-muted hover:text-grid-text"
              }`}
              style={{
                background: showGraph
                  ? `linear-gradient(135deg, ${ISDP_COLORS.primary} 0%, ${ISDP_COLORS.dark} 100%)`
                  : "rgba(32, 45, 68, 0.5)",
                border: `1px solid ${showGraph ? "rgba(167, 139, 250, 0.5)" : "rgba(48, 68, 100, 0.5)"}`,
              }}
            >
              <Network className="w-4 h-4" />
              知识图谱
            </motion.button>
          </div>
        }
      />

      {/* Main Content */}
      <div className="flex-1 overflow-hidden relative z-10 flex">
        {/* Left Panel - Search & Results */}
        <div className={`flex-1 flex flex-col p-6 ${showGraph ? "w-2/3" : ""}`}>
          {/* Dataset Selection */}
          <motion.div
            initial={{ opacity: 0, y: -10 }}
            animate={{ opacity: 1, y: 0 }}
            className="mb-4"
          >
            <div className="flex items-center justify-between mb-3">
              <div className="flex items-center gap-2 text-sm text-grid-muted">
                <Database className="w-4 h-4" />
                <span>选择知识库</span>
                <span className="font-mono text-isdp-primary">
                  ({selectedDatasetIds.size}/{datasets.length})
                </span>
              </div>
              <motion.button
                whileHover={{ scale: 1.02 }}
                whileTap={{ scale: 0.98 }}
                onClick={toggleAllDatasets}
                className="text-xs text-isdp-primary hover:underline"
              >
                {selectedDatasetIds.size === datasets.length ? "取消全选" : "全选"}
              </motion.button>
            </div>

            {isLoadingDatasets ? (
              <div className="flex items-center gap-2 text-grid-muted">
                <Loader2 className="w-4 h-4 animate-spin" />
                <span className="text-sm">加载知识库...</span>
              </div>
            ) : (
              <div className="flex flex-wrap gap-2 max-h-24 overflow-auto scrollbar-thin">
                {datasets.map((dataset) => (
                  <DatasetChip
                    key={dataset.id}
                    dataset={dataset}
                    isSelected={selectedDatasetIds.has(dataset.id)}
                    onToggle={() => toggleDataset(dataset.id)}
                  />
                ))}
              </div>
            )}
          </motion.div>

          {/* Search Bar */}
          <motion.div
            initial={{ opacity: 0, y: -20 }}
            animate={{ opacity: 1, y: 0 }}
            className="relative mb-4"
          >
            <div className="flex gap-3">
              <div className="flex-1 relative">
                <motion.div
                  animate={isFocused ? pulseVariants.pulse : {}}
                  className="relative"
                >
                  <Search
                    className="absolute left-5 top-1/2 -translate-y-1/2 w-6 h-6 transition-colors duration-300"
                    style={{ color: isFocused ? ISDP_COLORS.primary : "rgb(var(--grid-muted-rgb))" }}
                  />
                  <input
                    ref={searchInputRef}
                    type="text"
                    value={searchQuery}
                    onChange={(e) => setSearchQuery(e.target.value)}
                    onKeyDown={(e) => e.key === "Enter" && handleSearch()}
                    onFocus={() => setIsFocused(true)}
                    onBlur={() => setIsFocused(false)}
                    placeholder="输入问题或关键词进行语义搜索..."
                    className="w-full text-lg py-4 pl-14 pr-12 rounded-2xl text-grid-text placeholder-grid-muted transition-all duration-300 outline-none"
                    style={{
                      background: "rgba(10, 14, 24, 0.8)",
                      border: `2px solid ${isFocused ? ISDP_COLORS.primary : "rgba(48, 68, 100, 0.5)"}`,
                      boxShadow: isFocused
                        ? `0 0 30px ${ISDP_COLORS.glow}, inset 0 2px 10px rgba(0, 0, 0, 0.3)`
                        : "inset 0 2px 10px rgba(0, 0, 0, 0.3)",
                    }}
                  />
                  {searchQuery && (
                    <motion.button
                      initial={{ opacity: 0, scale: 0.8 }}
                      animate={{ opacity: 1, scale: 1 }}
                      onClick={() => setSearchQuery("")}
                      className="absolute right-5 top-1/2 -translate-y-1/2 p-1 rounded-full hover:bg-grid-panel/50 transition-colors"
                    >
                      <X className="w-5 h-5 text-grid-muted" />
                    </motion.button>
                  )}
                </motion.div>
              </div>

              {/* Search Button */}
              <motion.button
                whileHover={{ scale: 1.02 }}
                whileTap={{ scale: 0.98 }}
                onClick={handleSearch}
                disabled={isSearching || !searchQuery.trim() || selectedDatasetIds.size === 0}
                className="px-8 py-4 rounded-2xl font-semibold text-white transition-all flex items-center gap-2 disabled:opacity-50 disabled:cursor-not-allowed"
                style={{
                  background: `linear-gradient(135deg, ${ISDP_COLORS.primary} 0%, ${ISDP_COLORS.dark} 100%)`,
                  boxShadow: `0 4px 20px ${ISDP_COLORS.glow}`,
                }}
              >
                {isSearching ? (
                  <Loader2 className="w-5 h-5 animate-spin" />
                ) : (
                  <Sparkles className="w-5 h-5" />
                )}
                搜索
              </motion.button>
            </div>
          </motion.div>

          {/* Search Options & Stats */}
          <motion.div
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.1 }}
            className="flex items-center justify-between mb-4"
          >
            <SearchOptionsPanel
              topK={topK}
              setTopK={setTopK}
              scoreThreshold={scoreThreshold}
              setScoreThreshold={setScoreThreshold}
              enableHighlight={enableHighlight}
              setEnableHighlight={setEnableHighlight}
            />

            <div className="flex items-center gap-4 text-xs text-grid-muted">
              <span className="flex items-center gap-1">
                <Layers className="w-3.5 h-3.5" />
                {stats.documents.toLocaleString()} 文档
              </span>
              <span className="flex items-center gap-1">
                <BarChart3 className="w-3.5 h-3.5" />
                {stats.chunks.toLocaleString()} Chunks
              </span>
            </div>
          </motion.div>

          {/* Error Message */}
          {error && (
            <motion.div
              initial={{ opacity: 0, y: -10 }}
              animate={{ opacity: 1, y: 0 }}
              className="mb-4 p-4 rounded-xl bg-red-500/10 border border-red-500/30 text-red-400 text-sm"
            >
              {error}
            </motion.div>
          )}

          {/* Results */}
          <div className="flex-1 overflow-auto scrollbar-thin">
            {isSearching ? (
              <motion.div
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                className="flex flex-col items-center justify-center h-64 text-grid-muted"
              >
                <div className="relative">
                  <motion.div
                    animate={{ rotate: 360 }}
                    transition={{ duration: 1.5, repeat: Infinity, ease: "linear" }}
                    className="w-16 h-16 rounded-full border-4 border-grid-border/30"
                    style={{ borderTopColor: ISDP_COLORS.primary }}
                  />
                  <div
                    className="absolute inset-2 rounded-full"
                    style={{
                      background: `radial-gradient(circle, ${ISDP_COLORS.glow}, transparent)`,
                    }}
                  />
                </div>
                <p className="mt-4 font-medium">正在搜索知识库...</p>
              </motion.div>
            ) : results.length > 0 ? (
              <motion.div
                variants={containerVariants}
                initial="hidden"
                animate="visible"
                className="grid gap-4"
              >
                <div className="flex items-center justify-between text-sm mb-2">
                  <span className="text-grid-muted">
                    找到 <span className="font-bold text-isdp-primary">{results.length}</span> 条相关结果
                  </span>
                  <motion.button
                    whileHover={{ rotate: 180 }}
                    transition={{ duration: 0.3 }}
                    onClick={handleSearch}
                    className="p-1.5 rounded-lg hover:bg-isdp-primary/20 transition-colors text-grid-muted"
                    title="刷新结果"
                  >
                    <RefreshCw className="w-4 h-4" />
                  </motion.button>
                </div>

                <AnimatePresence mode="popLayout">
                  {results.map((result, index) => (
                    <SearchResultCard
                      key={result.id || `${result.document_id}-${index}`}
                      result={result}
                      index={index}
                      isFavorite={favorites.has(result.id || result.document_id)}
                      onToggleFavorite={() => toggleFavorite(result.id || result.document_id)}
                    />
                  ))}
                </AnimatePresence>
              </motion.div>
            ) : (
              <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                className="flex flex-col items-center justify-center h-full text-grid-muted"
              >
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
                    <Search className="w-12 h-12" style={{ color: ISDP_COLORS.primary }} />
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
                <p className="text-xl font-semibold mb-2">跨知识库语义检索</p>
                <p className="text-sm text-center max-w-md mb-6">
                  支持多知识库联合查询，基于 RAGFlow 语义向量匹配，精准定位相关知识
                </p>

                {/* Quick Stats */}
                <div className="grid grid-cols-4 gap-4">
                  {[
                    { label: "知识库", value: stats.datasets, icon: Database },
                    { label: "文档总数", value: stats.documents.toLocaleString(), icon: FileText },
                    { label: "Chunks", value: stats.chunks.toLocaleString(), icon: Layers },
                    { label: "已选择", value: stats.selected, icon: Check },
                  ].map((stat, i) => (
                    <motion.div
                      key={stat.label}
                      initial={{ opacity: 0, y: 20 }}
                      animate={{ opacity: 1, y: 0 }}
                      transition={{ delay: 0.2 + i * 0.1 }}
                      className="text-center p-4 rounded-xl"
                      style={{
                        background: "rgba(14, 20, 32, 0.6)",
                        border: "1px solid rgba(48, 68, 100, 0.3)",
                      }}
                    >
                      <stat.icon className="w-5 h-5 mx-auto mb-2" style={{ color: ISDP_COLORS.primary }} />
                      <p className="text-lg font-bold font-mono" style={{ color: ISDP_COLORS.primary }}>
                        {stat.value}
                      </p>
                      <p className="text-xs text-grid-muted">{stat.label}</p>
                    </motion.div>
                  ))}
                </div>
              </motion.div>
            )}
          </div>
        </div>

        {/* Right Panel - Knowledge Graph */}
        <AnimatePresence>
          {showGraph && (
            <motion.div
              initial={{ opacity: 0, x: 50 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: 50 }}
              className="w-1/3 border-l border-grid-border/30 p-6 overflow-hidden"
            >
              <KnowledgeGraphViewer
                graph={knowledgeGraph}
                isExpanded={isGraphExpanded}
                onToggleExpand={() => setIsGraphExpanded(!isGraphExpanded)}
              />
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </div>
  );
}

export default KnowledgeQuery;
