// ============================================
// Grid AutoPilot - ISDP Knowledge Retrieval Search
// Electric Control Room v3.0 - Purple Theme
// ============================================
// RAG-powered knowledge search, vector similarity,
// and intelligent Q&A interface with sci-fi styling
// ============================================

import { useState, useEffect, useCallback, useMemo, useRef } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  Search,
  FileText,
  BookOpen,
  MessageSquare,
  Clock,
  Star,
  StarOff,
  Filter,
  Database,
  Zap,
  ChevronRight,
  Copy,
  Check,
  Loader2,
  RefreshCw,
  Sparkles,
  History,
  Bookmark,
  ExternalLink,
  Tag,
  File,
  X,
  Calendar,
  TrendingUp,
  Layers,
  Brain,
  ChevronDown,
} from "lucide-react";
import { useTranslation } from "../../hooks/useTranslation";
import { PageHeader } from "../../components/ui/PageHeader";
import { AnimatedGrid, DataStream } from "../../components/effects";
import { useMobile } from "../../hooks/useMobile";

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
// Types
// ============================================

interface SearchResult {
  id: string;
  title: string;
  content: string;
  source: string;
  sourceType: "document" | "regulation" | "manual" | "case" | "faq";
  score: number;
  highlights: string[];
  metadata: {
    author?: string;
    date?: string;
    version?: string;
    tags?: string[];
  };
}

interface QAMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  timestamp: string;
  sources?: SearchResult[];
  isStreaming?: boolean;
}

interface SearchHistory {
  query: string;
  timestamp: string;
  resultCount: number;
}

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

const historyDropdownVariants = {
  hidden: { opacity: 0, y: -10, scale: 0.95 },
  visible: {
    opacity: 1,
    y: 0,
    scale: 1,
    transition: {
      type: "spring",
      stiffness: 400,
      damping: 25,
    },
  },
  exit: {
    opacity: 0,
    y: -10,
    scale: 0.95,
    transition: { duration: 0.15 },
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
// Mock Data Generators
// ============================================

const SOURCE_TYPES = ["document", "regulation", "manual", "case", "faq"] as const;

const MOCK_TITLES = [
  "变电站倒闸操作规程",
  "主变压器检修作业指导书",
  "继电保护整定计算手册",
  "设备缺陷处理流程规范",
  "110kV母线保护配置原则",
  "电网故障恢复操作规程",
  "安全作业票填写指南",
  "设备状态评估标准",
  "调度规程汇编(2024版)",
  "电力系统稳定分析方法",
];

const MOCK_SNIPPETS = [
  "在进行倒闸操作前，必须核对设备编号和操作内容，确认设备处于正确状态...",
  "主变压器大修周期一般为10年，小修周期为2-3年，根据油色谱分析结果可适当调整...",
  "继电保护整定应遵循选择性、速动性、灵敏性和可靠性四项基本原则...",
  "设备缺陷分为紧急缺陷、重大缺陷和一般缺陷三类，处理时限分别为...",
  "母线保护采用高阻抗差动原理，动作电流整定应躲过最大穿越性故障电流...",
];

function generateMockResults(query: string, count: number = 8): SearchResult[] {
  return Array.from({ length: count }, (_, i) => ({
    id: `result-${i + 1}`,
    title: MOCK_TITLES[i % MOCK_TITLES.length],
    content: MOCK_SNIPPETS[i % MOCK_SNIPPETS.length],
    source: `知识库/${["技术规程", "操作手册", "案例库", "法规文件"][i % 4]}/DOC-${1000 + i}.pdf`,
    sourceType: SOURCE_TYPES[i % SOURCE_TYPES.length],
    score: 0.95 - i * 0.05,
    highlights: query.split(/\s+/).filter(w => w.length > 1),
    metadata: {
      author: ["张工程师", "李工程师", "王主任", "赵专家"][i % 4],
      date: `2024-${String((i % 12) + 1).padStart(2, "0")}-15`,
      version: `v${(i % 3) + 1}.0`,
      tags: [
        ["变电站", "倒闸操作"],
        ["检修", "主变压器"],
        ["继电保护", "整定计算"],
        ["设备管理", "缺陷处理"],
      ][i % 4],
    },
  }));
}

// ============================================
// Components
// ============================================

function SourceTypeIcon({ type }: { type: SearchResult["sourceType"] }) {
  const icons = {
    document: <FileText className="w-4 h-4" />,
    regulation: <BookOpen className="w-4 h-4" />,
    manual: <File className="w-4 h-4" />,
    case: <Bookmark className="w-4 h-4" />,
    faq: <MessageSquare className="w-4 h-4" />,
  };
  return icons[type] || <FileText className="w-4 h-4" />;
}

function SourceTypeBadge({ type }: { type: SearchResult["sourceType"] }) {
  const labels = {
    document: "文档",
    regulation: "法规",
    manual: "手册",
    case: "案例",
    faq: "问答",
  };
  const colors = {
    document: "bg-blue-500/20 text-blue-400 border-blue-500/30",
    regulation: "bg-amber-500/20 text-amber-400 border-amber-500/30",
    manual: "bg-emerald-500/20 text-emerald-400 border-emerald-500/30",
    case: "bg-purple-500/20 text-purple-400 border-purple-500/30",
    faq: "bg-cyan-500/20 text-cyan-400 border-cyan-500/30",
  };

  return (
    <span className={`px-2 py-0.5 rounded text-xs border font-mono ${colors[type]}`}>
      {labels[type]}
    </span>
  );
}

// Relevance Score Indicator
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

  return (
    <div className="flex items-center gap-2">
      <div className="w-16 h-1.5 bg-grid-border/50 rounded-full overflow-hidden">
        <motion.div
          className={`h-full rounded-full ${getBarColor()}`}
          initial={{ width: 0 }}
          animate={{ width: `${percentage}%` }}
          transition={{ duration: 0.8, ease: "easeOut" }}
          style={{
            boxShadow: `0 0 8px ${percentage >= 90 ? "rgba(52, 211, 153, 0.5)" : percentage >= 70 ? "rgba(250, 204, 21, 0.5)" : "rgba(249, 115, 22, 0.5)"}`,
          }}
        />
      </div>
      <span className={`text-xs font-mono font-bold ${getColor()}`}>
        {percentage}%
      </span>
    </div>
  );
}

// Search Result Card with Panel Styling
function SearchResultCard({
  result,
  isFavorite,
  onToggleFavorite,
  index,
}: {
  result: SearchResult;
  isFavorite: boolean;
  onToggleFavorite: () => void;
  index: number;
}) {
  const [copied, setCopied] = useState(false);

  const handleCopy = () => {
    navigator.clipboard.writeText(result.content);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  // Highlight keywords in content
  const highlightContent = (content: string, highlights: string[]) => {
    if (!highlights.length) return content;
    const regex = new RegExp(`(${highlights.join("|")})`, "gi");
    const parts = content.split(regex);
    return parts.map((part, i) =>
      highlights.some(h => h.toLowerCase() === part.toLowerCase()) ? (
        <span key={i} className="text-isdp-primary font-semibold bg-isdp-primary/10 px-0.5 rounded">
          {part}
        </span>
      ) : (
        part
      )
    );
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
          <div
            className="p-2 rounded-lg"
            style={{ background: ISDP_COLORS.accent }}
          >
            <SourceTypeIcon type={result.sourceType} />
          </div>
          <div className="min-w-0">
            <h3 className="font-semibold text-grid-text truncate text-sm">
              {result.title}
            </h3>
            <p className="text-xs text-grid-muted mt-0.5 font-mono truncate">
              {result.metadata.author} | {result.metadata.date}
            </p>
          </div>
        </div>
        <div className="flex items-center gap-2 shrink-0">
          <RelevanceIndicator score={result.score} />
          <SourceTypeBadge type={result.sourceType} />
        </div>
      </div>

      {/* Content */}
      <p className="text-sm text-grid-muted mb-3 line-clamp-2 leading-relaxed">
        {highlightContent(result.content, result.highlights)}
      </p>

      {/* Tags */}
      {result.metadata.tags && result.metadata.tags.length > 0 && (
        <div className="flex items-center gap-2 mb-3">
          <Tag className="w-3 h-3 text-grid-muted" />
          <div className="flex flex-wrap gap-1.5">
            {result.metadata.tags.map((tag, i) => (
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
                {tag}
              </motion.span>
            ))}
          </div>
        </div>
      )}

      {/* Footer */}
      <div className="flex items-center justify-between text-xs text-grid-muted pt-3 border-t border-grid-border/30">
        <span className="truncate max-w-[200px] font-mono">{result.source}</span>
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

// Chat Message Component
function ChatMessage({ message }: { message: QAMessage }) {
  const isUser = message.role === "user";

  return (
    <motion.div
      variants={itemVariants}
      initial="hidden"
      animate="visible"
      className={`flex gap-3 ${isUser ? "flex-row-reverse" : ""}`}
    >
      {/* Avatar */}
      <motion.div
        whileHover={{ scale: 1.05 }}
        className={`w-10 h-10 rounded-xl flex items-center justify-center shrink-0 ${
          isUser
            ? "bg-isdp-primary/20 text-isdp-primary border border-isdp-primary/30"
            : "bg-emerald-500/20 text-emerald-400 border border-emerald-500/30"
        }`}
        style={{
          boxShadow: isUser
            ? `0 0 15px ${ISDP_COLORS.glow}`
            : "0 0 15px rgba(52, 211, 153, 0.3)",
        }}
      >
        {isUser ? "U" : <Brain className="w-5 h-5" />}
      </motion.div>

      {/* Content */}
      <div className={`max-w-[80%] ${isUser ? "text-right" : ""}`}>
        <div
          className={`rounded-2xl p-4 ${
            isUser
              ? "bg-isdp-primary/15 text-grid-text border border-isdp-primary/30"
              : "panel"
          }`}
          style={
            isUser
              ? { borderRadius: "1.25rem 1.25rem 0.375rem 1.25rem" }
              : { borderRadius: "1.25rem 1.25rem 1.25rem 0.375rem" }
          }
        >
          <p className="text-sm whitespace-pre-wrap leading-relaxed">
            {message.content}
          </p>
          {message.isStreaming && (
            <motion.span
              animate={{ opacity: [1, 0] }}
              transition={{ duration: 0.5, repeat: Infinity }}
              className="inline-block w-2 h-4 ml-1 rounded-sm"
              style={{ background: ISDP_COLORS.primary }}
            />
          )}
        </div>

        {/* Sources */}
        {message.sources && message.sources.length > 0 && (
          <motion.div
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.3 }}
            className="mt-2 space-y-1"
          >
            <p className="text-xs text-grid-muted font-medium">参考来源:</p>
            {message.sources.slice(0, 3).map((source, i) => (
              <motion.div
                key={i}
                initial={{ opacity: 0, x: -10 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: 0.4 + i * 0.1 }}
                className="text-xs text-grid-muted bg-grid-bg/50 rounded-lg px-3 py-1.5 flex items-center gap-2 border border-grid-border/30"
              >
                <SourceTypeIcon type={source.sourceType} />
                <span className="truncate">{source.title}</span>
              </motion.div>
            ))}
          </motion.div>
        )}

        <p className="text-xs text-grid-muted mt-2 font-mono">
          {new Date(message.timestamp).toLocaleTimeString()}
        </p>
      </div>
    </motion.div>
  );
}

// Filter Dropdown Component
function FilterDropdown({
  label,
  value,
  options,
  onChange,
}: {
  label: string;
  value: string;
  options: { key: string; label: string }[];
  onChange: (value: string) => void;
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
          background: value !== "all" ? ISDP_COLORS.accent : "rgba(32, 45, 68, 0.5)",
          border: `1px solid ${value !== "all" ? "rgba(167, 139, 250, 0.4)" : "rgba(48, 68, 100, 0.5)"}`,
          color: value !== "all" ? ISDP_COLORS.primary : "rgb(var(--grid-muted-rgb))",
        }}
      >
        <span>{label}</span>
        <ChevronDown
          className={`w-4 h-4 transition-transform ${isOpen ? "rotate-180" : ""}`}
        />
      </motion.button>

      <AnimatePresence>
        {isOpen && (
          <motion.div
            variants={historyDropdownVariants}
            initial="hidden"
            animate="visible"
            exit="exit"
            className="absolute top-full left-0 mt-2 w-40 panel p-2 z-50"
          >
            {options.map((option) => (
              <motion.button
                key={option.key}
                whileHover={{ x: 4 }}
                onClick={() => {
                  onChange(option.key);
                  setIsOpen(false);
                }}
                className={`w-full text-left px-3 py-2 rounded-lg text-sm transition-all ${
                  value === option.key
                    ? "bg-isdp-primary/20 text-isdp-primary"
                    : "text-grid-muted hover:text-grid-text hover:bg-grid-panel/50"
                }`}
              >
                {option.label}
              </motion.button>
            ))}
          </motion.div>
        )}
      </AnimatePresence>

      {isOpen && (
        <div
          className="fixed inset-0 z-40"
          onClick={() => setIsOpen(false)}
        />
      )}
    </div>
  );
}

// ============================================
// Main Component
// ============================================

export function RetrievalSearch() {
  const { t } = useTranslation("retrieval");

  // State
  const [activeTab, setActiveTab] = useState<"search" | "qa" | "history">("search");
  const [searchQuery, setSearchQuery] = useState("");
  const [results, setResults] = useState<SearchResult[]>([]);
  const [isSearching, setIsSearching] = useState(false);
  const [favorites, setFavorites] = useState<Set<string>>(new Set());
  const [searchHistory, setSearchHistory] = useState<SearchHistory[]>([]);
  const [filterType, setFilterType] = useState<string>("all");
  const [filterTime, setFilterTime] = useState<string>("all");
  const [showHistoryDropdown, setShowHistoryDropdown] = useState(false);
  const [isFocused, setIsFocused] = useState(false);

  // Infinite scroll state
  const [page, setPage] = useState(1);
  const [hasMore, setHasMore] = useState(true);
  const [isLoadingMore, setIsLoadingMore] = useState(false);
  const scrollContainerRef = useRef<HTMLDivElement>(null);
  const searchInputRef = useRef<HTMLInputElement>(null);

  // QA State
  const [qaMessages, setQaMessages] = useState<QAMessage[]>([]);
  const [qaInput, setQaInput] = useState("");
  const [isAnswering, setIsAnswering] = useState(false);
  const chatEndRef = useRef<HTMLDivElement>(null);

  // Scroll to bottom on new messages
  useEffect(() => {
    if (activeTab === "qa") {
      chatEndRef.current?.scrollIntoView({ behavior: "smooth" });
    }
  }, [qaMessages, activeTab]);

  // Load history from localStorage
  useEffect(() => {
    const stored = localStorage.getItem("retrieval-history");
    if (stored) {
      try {
        setSearchHistory(JSON.parse(stored));
      } catch {
        // Ignore parse errors
      }
    }
  }, []);

  // Perform search
  const handleSearch = useCallback(
    async (query: string) => {
      if (!query.trim()) return;

      setIsSearching(true);
      setResults([]);
      setPage(1);
      setHasMore(true);
      setShowHistoryDropdown(false);

      // Simulate API delay
      await new Promise((r) => setTimeout(r, 800));

      const mockResults = generateMockResults(query, 8);
      setResults(mockResults);
      setIsSearching(false);

      // Save to history
      const newHistory: SearchHistory = {
        query,
        timestamp: new Date().toISOString(),
        resultCount: mockResults.length,
      };
      const updatedHistory = [newHistory, ...searchHistory.filter(h => h.query !== query).slice(0, 19)];
      setSearchHistory(updatedHistory);
      localStorage.setItem("retrieval-history", JSON.stringify(updatedHistory));
    },
    [searchHistory]
  );

  // Load more results (infinite scroll)
  const loadMoreResults = useCallback(async () => {
    if (isLoadingMore || !hasMore || !searchQuery.trim()) return;

    setIsLoadingMore(true);
    await new Promise((r) => setTimeout(r, 600));

    const nextPage = page + 1;
    if (nextPage > 5) {
      setHasMore(false);
      setIsLoadingMore(false);
      return;
    }

    const moreResults = generateMockResults(searchQuery, 8).map((r, i) => ({
      ...r,
      id: `result-page${nextPage}-${i + 1}`,
      score: r.score - (nextPage - 1) * 0.1,
    }));

    setResults((prev) => [...prev, ...moreResults]);
    setPage(nextPage);
    setIsLoadingMore(false);
  }, [isLoadingMore, hasMore, searchQuery, page]);

  // Scroll event handler for infinite scroll
  useEffect(() => {
    const container = scrollContainerRef.current;
    if (!container || activeTab !== "search") return;

    const handleScroll = () => {
      const { scrollTop, scrollHeight, clientHeight } = container;
      if (scrollTop + clientHeight >= scrollHeight * 0.8) {
        loadMoreResults();
      }
    };

    container.addEventListener("scroll", handleScroll);
    return () => container.removeEventListener("scroll", handleScroll);
  }, [loadMoreResults, activeTab]);

  // QA interaction
  const handleAskQuestion = useCallback(async () => {
    if (!qaInput.trim() || isAnswering) return;

    const userMessage: QAMessage = {
      id: `msg-${Date.now()}`,
      role: "user",
      content: qaInput,
      timestamp: new Date().toISOString(),
    };

    setQaMessages((prev) => [...prev, userMessage]);
    setQaInput("");
    setIsAnswering(true);

    const assistantId = `msg-${Date.now() + 1}`;
    setQaMessages((prev) => [
      ...prev,
      {
        id: assistantId,
        role: "assistant",
        content: "",
        timestamp: new Date().toISOString(),
        isStreaming: true,
      },
    ]);

    const mockAnswer = `根据知识库中的相关文档，关于"${qaInput}"的回答如下：

1. **操作规程要求**：在执行相关操作前，必须确认设备状态符合安全条件，并获得调度许可。

2. **安全注意事项**：
   - 作业人员必须持有效资质证书
   - 必须执行"两票三制"管理要求
   - 操作过程中需保持通讯畅通

3. **相关依据**：详见《电力安全工作规程》第4.2节及《变电站运行规程》相关条款。

如需更详细的信息，建议查阅上述参考文档的完整内容。`;

    const relatedSources = generateMockResults(qaInput, 3);

    for (let i = 0; i <= mockAnswer.length; i += 5) {
      await new Promise((r) => setTimeout(r, 30));
      setQaMessages((prev) =>
        prev.map((msg) =>
          msg.id === assistantId
            ? { ...msg, content: mockAnswer.slice(0, i) }
            : msg
        )
      );
    }

    setQaMessages((prev) =>
      prev.map((msg) =>
        msg.id === assistantId
          ? { ...msg, content: mockAnswer, isStreaming: false, sources: relatedSources }
          : msg
      )
    );
    setIsAnswering(false);
  }, [qaInput, isAnswering]);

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

  // Filter results
  const filteredResults = useMemo(() => {
    if (filterType === "all") return results;
    return results.filter((r) => r.sourceType === filterType);
  }, [results, filterType]);

  // Stats for display
  const stats = useMemo(() => ({
    totalDocs: 12847,
    indexedKnowledge: 98.5,
    avgResponseTime: 0.23,
    activeQueries: 156,
  }), []);

  return (
    <div className="h-full flex flex-col bg-grid-bg relative overflow-hidden">
      {/* Background Effects */}
      <AnimatedGrid opacity={0.015} color={`rgba(${ISDP_COLORS.primaryRgb}, VAR)`} />
      <DataStream count={6} className="opacity-20" />

      {/* Gradient Overlays */}
      <div
        className="absolute inset-0 pointer-events-none"
        style={{
          background: `radial-gradient(ellipse 80% 50% at 50% -10%, rgba(${ISDP_COLORS.primaryRgb}, 0.08), transparent 60%)`,
        }}
      />

      {/* Header */}
      <PageHeader
        icon={<Database className="w-6 h-6" />}
        title={t("title")}
        subtitle={t("subtitle")}
        platform="isdp"
        actions={
          <div className="flex items-center gap-1 bg-grid-bg/50 rounded-xl p-1 border border-grid-border/30">
            {[
              { key: "search", icon: Search, label: t("search") },
              { key: "qa", icon: Brain, label: t("qaPanel") },
              { key: "history", icon: History, label: t("recentSearches") },
            ].map(({ key, icon: Icon, label }) => (
              <motion.button
                key={key}
                whileHover={{ scale: 1.02 }}
                whileTap={{ scale: 0.98 }}
                onClick={() => setActiveTab(key as typeof activeTab)}
                className={`flex items-center gap-1.5 px-4 py-2 rounded-lg text-sm font-medium transition-all ${
                  activeTab === key
                    ? "text-white"
                    : "text-grid-muted hover:text-grid-text"
                }`}
                style={
                  activeTab === key
                    ? {
                        background: `linear-gradient(135deg, ${ISDP_COLORS.primary} 0%, ${ISDP_COLORS.dark} 100%)`,
                        boxShadow: `0 4px 15px ${ISDP_COLORS.glow}`,
                      }
                    : {}
                }
              >
                <Icon className="w-4 h-4" />
                {label}
              </motion.button>
            ))}
          </div>
        }
      />

      {/* Main Content */}
      <div className="flex-1 overflow-hidden relative z-10">
        {/* Search Tab */}
        {activeTab === "search" && (
          <div className="h-full flex flex-col p-6">
            {/* Large Search Bar with Grid Styling */}
            <motion.div
              initial={{ opacity: 0, y: -20 }}
              animate={{ opacity: 1, y: 0 }}
              className="relative mb-6"
            >
              <div className="flex gap-3">
                <div className="flex-1 relative">
                  {/* Search Input */}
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
                      onKeyDown={(e) => e.key === "Enter" && handleSearch(searchQuery)}
                      onFocus={() => {
                        setIsFocused(true);
                        if (searchHistory.length > 0) setShowHistoryDropdown(true);
                      }}
                      onBlur={() => {
                        setIsFocused(false);
                        setTimeout(() => setShowHistoryDropdown(false), 200);
                      }}
                      placeholder={t("searchPlaceholder")}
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

                  {/* Search History Dropdown */}
                  <AnimatePresence>
                    {showHistoryDropdown && searchHistory.length > 0 && !searchQuery && (
                      <motion.div
                        variants={historyDropdownVariants}
                        initial="hidden"
                        animate="visible"
                        exit="exit"
                        className="absolute top-full left-0 right-0 mt-2 panel p-3 z-50 max-h-64 overflow-auto"
                      >
                        <p className="text-xs text-grid-muted font-medium mb-2 px-2">
                          最近搜索
                        </p>
                        {searchHistory.slice(0, 5).map((item, i) => (
                          <motion.button
                            key={i}
                            initial={{ opacity: 0, x: -10 }}
                            animate={{ opacity: 1, x: 0 }}
                            transition={{ delay: i * 0.05 }}
                            onClick={() => {
                              setSearchQuery(item.query);
                              handleSearch(item.query);
                            }}
                            className="w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-left hover:bg-isdp-primary/10 transition-colors group"
                          >
                            <History className="w-4 h-4 text-grid-muted group-hover:text-isdp-primary transition-colors" />
                            <span className="flex-1 text-sm text-grid-text truncate">
                              {item.query}
                            </span>
                            <span className="text-xs text-grid-muted font-mono">
                              {item.resultCount} 结果
                            </span>
                          </motion.button>
                        ))}
                      </motion.div>
                    )}
                  </AnimatePresence>
                </div>

                {/* Search Button */}
                <motion.button
                  whileHover={{ scale: 1.02 }}
                  whileTap={{ scale: 0.98 }}
                  onClick={() => handleSearch(searchQuery)}
                  disabled={isSearching || !searchQuery.trim()}
                  className="px-8 py-4 rounded-2xl font-semibold text-white transition-all flex items-center gap-2 disabled:opacity-50 disabled:cursor-not-allowed"
                  style={{
                    background: `linear-gradient(135deg, ${ISDP_COLORS.primary} 0%, ${ISDP_COLORS.dark} 100%)`,
                    boxShadow: `0 4px 20px ${ISDP_COLORS.glow}`,
                  }}
                >
                  {isSearching ? (
                    <Loader2 className="w-5 h-5 animate-spin" />
                  ) : (
                    <Zap className="w-5 h-5" />
                  )}
                  {t("search")}
                </motion.button>
              </div>
            </motion.div>

            {/* Filters with Animation */}
            <motion.div
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.1 }}
              className="flex items-center gap-4 mb-5"
            >
              <div className="flex items-center gap-2 text-grid-muted">
                <Filter className="w-4 h-4" />
                <span className="text-sm font-medium">筛选:</span>
              </div>

              {/* Document Type Filter */}
              <FilterDropdown
                label={filterType === "all" ? "全部类型" : {
                  document: "文档",
                  regulation: "法规",
                  manual: "手册",
                  case: "案例",
                  faq: "问答",
                }[filterType] || "全部类型"}
                value={filterType}
                options={[
                  { key: "all", label: "全部类型" },
                  { key: "document", label: "文档" },
                  { key: "regulation", label: "法规" },
                  { key: "manual", label: "手册" },
                  { key: "case", label: "案例" },
                  { key: "faq", label: "问答" },
                ]}
                onChange={setFilterType}
              />

              {/* Time Range Filter */}
              <FilterDropdown
                label={filterTime === "all" ? "全部时间" : {
                  day: "今天",
                  week: "本周",
                  month: "本月",
                  year: "今年",
                }[filterTime] || "全部时间"}
                value={filterTime}
                options={[
                  { key: "all", label: "全部时间" },
                  { key: "day", label: "今天" },
                  { key: "week", label: "本周" },
                  { key: "month", label: "本月" },
                  { key: "year", label: "今年" },
                ]}
                onChange={setFilterTime}
              />

              {/* Results Count */}
              {results.length > 0 && (
                <motion.div
                  initial={{ opacity: 0, scale: 0.9 }}
                  animate={{ opacity: 1, scale: 1 }}
                  className="ml-auto flex items-center gap-2"
                >
                  <span className="text-sm text-grid-muted">
                    找到 <span className="font-bold text-isdp-primary">{filteredResults.length}</span> 条结果
                  </span>
                </motion.div>
              )}
            </motion.div>

            {/* Results */}
            <div ref={scrollContainerRef} className="flex-1 overflow-auto scrollbar-thin">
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
              ) : filteredResults.length > 0 ? (
                <motion.div
                  variants={containerVariants}
                  initial="hidden"
                  animate="visible"
                  className="grid gap-4"
                >
                  <AnimatePresence mode="popLayout">
                    {filteredResults.map((result, index) => (
                      <SearchResultCard
                        key={result.id}
                        result={result}
                        isFavorite={favorites.has(result.id)}
                        onToggleFavorite={() => toggleFavorite(result.id)}
                        index={index}
                      />
                    ))}
                  </AnimatePresence>

                  {/* Infinite scroll loader */}
                  {isLoadingMore && (
                    <motion.div
                      initial={{ opacity: 0 }}
                      animate={{ opacity: 1 }}
                      className="flex items-center justify-center py-6 text-grid-muted"
                    >
                      <Loader2 className="w-5 h-5 animate-spin mr-2" style={{ color: ISDP_COLORS.primary }} />
                      <span className="text-sm">加载更多...</span>
                    </motion.div>
                  )}

                  {/* End of results */}
                  {!hasMore && results.length > 8 && (
                    <motion.div
                      initial={{ opacity: 0 }}
                      animate={{ opacity: 1 }}
                      className="text-center py-6 text-grid-muted text-sm"
                    >
                      已显示全部结果
                    </motion.div>
                  )}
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
                  <p className="text-xl font-semibold mb-2">智能知识检索</p>
                  <p className="text-sm text-center max-w-md">
                    输入关键词搜索电网知识库，支持RAG增强检索和向量语义匹配
                  </p>

                  {/* Quick Stats */}
                  <div className="grid grid-cols-4 gap-4 mt-8">
                    {[
                      { label: "文档总数", value: stats.totalDocs.toLocaleString(), icon: FileText },
                      { label: "索引覆盖", value: `${stats.indexedKnowledge}%`, icon: Layers },
                      { label: "平均响应", value: `${stats.avgResponseTime}s`, icon: Zap },
                      { label: "活跃查询", value: stats.activeQueries.toString(), icon: TrendingUp },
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
        )}

        {/* QA Tab */}
        {activeTab === "qa" && (
          <div className="h-full flex flex-col">
            {/* Messages */}
            <div className="flex-1 overflow-auto p-6 space-y-6">
              {qaMessages.length === 0 ? (
                <motion.div
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                  className="flex flex-col items-center justify-center h-full text-grid-muted"
                >
                  <motion.div
                    animate={{ scale: [1, 1.05, 1] }}
                    transition={{ duration: 3, repeat: Infinity }}
                    className="relative mb-6"
                  >
                    <div
                      className="w-20 h-20 rounded-2xl flex items-center justify-center"
                      style={{
                        background: ISDP_COLORS.accent,
                        border: `2px solid rgba(${ISDP_COLORS.primaryRgb}, 0.3)`,
                        boxShadow: `0 0 40px ${ISDP_COLORS.glow}`,
                      }}
                    >
                      <Brain className="w-10 h-10" style={{ color: ISDP_COLORS.primary }} />
                    </div>
                  </motion.div>
                  <p className="text-xl font-semibold mb-2">智能问答助手</p>
                  <p className="text-sm text-center max-w-md mb-8">
                    基于RAG技术的智能问答系统，可回答电网调度相关问题并提供知识库来源
                  </p>

                  {/* Suggested Questions */}
                  <div className="grid grid-cols-2 gap-3 w-full max-w-2xl">
                    {[
                      "主变压器检修周期是多久？",
                      "继电保护整定原则有哪些？",
                      "如何处理设备紧急缺陷？",
                      "倒闸操作有哪些安全要求？",
                    ].map((q, i) => (
                      <motion.button
                        key={i}
                        initial={{ opacity: 0, y: 10 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ delay: 0.2 + i * 0.1 }}
                        whileHover={{ scale: 1.02, y: -2 }}
                        whileTap={{ scale: 0.98 }}
                        onClick={() => setQaInput(q)}
                        className="text-left px-4 py-3 rounded-xl text-sm transition-all"
                        style={{
                          background: "rgba(14, 20, 32, 0.8)",
                          border: "1px solid rgba(48, 68, 100, 0.5)",
                        }}
                      >
                        <ChevronRight
                          className="w-4 h-4 inline mr-2"
                          style={{ color: ISDP_COLORS.primary }}
                        />
                        <span className="text-grid-text">{q}</span>
                      </motion.button>
                    ))}
                  </div>
                </motion.div>
              ) : (
                <motion.div
                  variants={containerVariants}
                  initial="hidden"
                  animate="visible"
                  className="space-y-4"
                >
                  {qaMessages.map((msg) => (
                    <ChatMessage key={msg.id} message={msg} />
                  ))}
                  <div ref={chatEndRef} />
                </motion.div>
              )}
            </div>

            {/* Input */}
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              className="border-t border-grid-border/30 p-4"
              style={{
                background: "linear-gradient(180deg, rgba(14, 20, 32, 0.5) 0%, rgba(10, 14, 24, 0.8) 100%)",
              }}
            >
              <div className="flex gap-3">
                <input
                  type="text"
                  value={qaInput}
                  onChange={(e) => setQaInput(e.target.value)}
                  onKeyDown={(e) => e.key === "Enter" && !e.shiftKey && handleAskQuestion()}
                  placeholder="输入您的问题..."
                  disabled={isAnswering}
                  className="flex-1 px-5 py-4 rounded-xl text-grid-text placeholder-grid-muted disabled:opacity-50 transition-all outline-none"
                  style={{
                    background: "rgba(10, 14, 24, 0.8)",
                    border: "1px solid rgba(48, 68, 100, 0.5)",
                  }}
                />
                <motion.button
                  whileHover={{ scale: 1.02 }}
                  whileTap={{ scale: 0.98 }}
                  onClick={handleAskQuestion}
                  disabled={isAnswering || !qaInput.trim()}
                  className="px-6 py-4 rounded-xl font-semibold text-white transition-all flex items-center gap-2 disabled:opacity-50 disabled:cursor-not-allowed"
                  style={{
                    background: `linear-gradient(135deg, ${ISDP_COLORS.primary} 0%, ${ISDP_COLORS.dark} 100%)`,
                    boxShadow: `0 4px 15px ${ISDP_COLORS.glow}`,
                  }}
                >
                  {isAnswering ? (
                    <Loader2 className="w-5 h-5 animate-spin" />
                  ) : (
                    <Sparkles className="w-5 h-5" />
                  )}
                  发送
                </motion.button>
              </div>
            </motion.div>
          </div>
        )}

        {/* History Tab */}
        {activeTab === "history" && (
          <div className="h-full overflow-auto p-6">
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              className="flex items-center justify-between mb-6"
            >
              <h2 className="text-lg font-semibold text-grid-text">搜索历史</h2>
              {searchHistory.length > 0 && (
                <motion.button
                  whileHover={{ scale: 1.02 }}
                  whileTap={{ scale: 0.98 }}
                  onClick={() => {
                    setSearchHistory([]);
                    localStorage.removeItem("retrieval-history");
                  }}
                  className="text-sm text-grid-muted hover:text-red-400 transition-colors flex items-center gap-1"
                >
                  <X className="w-4 h-4" />
                  清除历史
                </motion.button>
              )}
            </motion.div>

            {searchHistory.length === 0 ? (
              <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                className="flex flex-col items-center justify-center h-64 text-grid-muted"
              >
                <motion.div
                  animate={{ y: [0, -5, 0] }}
                  transition={{ duration: 2, repeat: Infinity }}
                  className="w-16 h-16 rounded-xl flex items-center justify-center mb-4"
                  style={{ background: ISDP_COLORS.accent }}
                >
                  <Clock className="w-8 h-8" style={{ color: ISDP_COLORS.primary }} />
                </motion.div>
                <p className="text-lg font-medium">暂无搜索记录</p>
                <p className="text-sm">您的搜索历史将显示在这里</p>
              </motion.div>
            ) : (
              <motion.div
                variants={containerVariants}
                initial="hidden"
                animate="visible"
                className="space-y-3"
              >
                {searchHistory.map((item, i) => (
                  <motion.div
                    key={i}
                    variants={itemVariants}
                    custom={i}
                    whileHover={{ scale: 1.01, x: 4 }}
                    className="flex items-center justify-between p-4 panel cursor-pointer hover:border-isdp-primary/40 transition-all"
                    onClick={() => {
                      setSearchQuery(item.query);
                      setActiveTab("search");
                      handleSearch(item.query);
                    }}
                  >
                    <div className="flex items-center gap-4">
                      <div
                        className="p-2 rounded-lg"
                        style={{ background: ISDP_COLORS.accent }}
                      >
                        <Clock className="w-4 h-4" style={{ color: ISDP_COLORS.primary }} />
                      </div>
                      <span className="text-grid-text font-medium">{item.query}</span>
                    </div>
                    <div className="flex items-center gap-6 text-sm text-grid-muted">
                      <span className="font-mono">
                        <span style={{ color: ISDP_COLORS.primary }}>{item.resultCount}</span> 条结果
                      </span>
                      <span className="font-mono">
                        {new Date(item.timestamp).toLocaleString()}
                      </span>
                      <motion.div whileHover={{ rotate: 180 }} transition={{ duration: 0.3 }}>
                        <RefreshCw className="w-4 h-4" />
                      </motion.div>
                    </div>
                  </motion.div>
                ))}
              </motion.div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}

export default RetrievalSearch;
