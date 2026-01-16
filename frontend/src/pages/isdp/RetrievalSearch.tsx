// ============================================
// RetrievalSearch - ISDP Knowledge Retrieval
// ============================================
// RAG-powered knowledge search, vector similarity,
// and intelligent Q&A interface
// ============================================

import { useState, useEffect, useCallback, useMemo, useRef } from "react";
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
} from "lucide-react";
import { useTranslation } from "../../hooks/useTranslation";
import { PageHeader } from "../../components/ui/PageHeader";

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
    <span className={`px-2 py-0.5 rounded text-xs border ${colors[type]}`}>
      {labels[type]}
    </span>
  );
}

function SearchResultCard({
  result,
  isFavorite,
  onToggleFavorite,
}: {
  result: SearchResult;
  isFavorite: boolean;
  onToggleFavorite: () => void;
}) {
  const [copied, setCopied] = useState(false);

  const handleCopy = () => {
    navigator.clipboard.writeText(result.content);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="group bg-grid-card/60 border border-grid-border rounded-lg p-4 hover:border-grid-accent/50 transition-all">
      {/* Header */}
      <div className="flex items-start justify-between gap-3 mb-2">
        <div className="flex items-center gap-2 min-w-0">
          <SourceTypeIcon type={result.sourceType} />
          <h3 className="font-medium text-grid-text truncate">{result.title}</h3>
        </div>
        <div className="flex items-center gap-1 shrink-0">
          <span className="text-xs text-grid-muted bg-grid-bg/50 px-2 py-0.5 rounded">
            {(result.score * 100).toFixed(0)}%
          </span>
          <SourceTypeBadge type={result.sourceType} />
        </div>
      </div>

      {/* Content */}
      <p className="text-sm text-grid-muted mb-3 line-clamp-2">{result.content}</p>

      {/* Tags */}
      {result.metadata.tags && result.metadata.tags.length > 0 && (
        <div className="flex items-center gap-2 mb-3">
          <Tag className="w-3 h-3 text-grid-muted" />
          <div className="flex flex-wrap gap-1">
            {result.metadata.tags.map((tag, i) => (
              <span
                key={i}
                className="text-xs px-1.5 py-0.5 bg-grid-panel rounded text-grid-muted"
              >
                {tag}
              </span>
            ))}
          </div>
        </div>
      )}

      {/* Footer */}
      <div className="flex items-center justify-between text-xs text-grid-muted">
        <span className="truncate max-w-[200px]">{result.source}</span>
        <div className="flex items-center gap-2 opacity-0 group-hover:opacity-100 transition-opacity">
          <button
            onClick={handleCopy}
            className="p-1 hover:text-grid-accent transition-colors"
            title="复制内容"
          >
            {copied ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
          </button>
          <button
            onClick={onToggleFavorite}
            className="p-1 hover:text-grid-accent transition-colors"
            title={isFavorite ? "取消收藏" : "收藏"}
          >
            {isFavorite ? (
              <Star className="w-3.5 h-3.5 text-amber-400 fill-amber-400" />
            ) : (
              <StarOff className="w-3.5 h-3.5" />
            )}
          </button>
          <button className="p-1 hover:text-grid-accent transition-colors" title="查看详情">
            <ExternalLink className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>
    </div>
  );
}

function ChatMessage({ message }: { message: QAMessage }) {
  const isUser = message.role === "user";

  return (
    <div className={`flex gap-3 ${isUser ? "flex-row-reverse" : ""}`}>
      {/* Avatar */}
      <div
        className={`w-8 h-8 rounded-lg flex items-center justify-center shrink-0 ${
          isUser ? "bg-grid-accent/20 text-grid-accent" : "bg-emerald-500/20 text-emerald-400"
        }`}
      >
        {isUser ? "U" : <Sparkles className="w-4 h-4" />}
      </div>

      {/* Content */}
      <div className={`max-w-[80%] ${isUser ? "text-right" : ""}`}>
        <div
          className={`rounded-lg p-3 ${
            isUser ? "bg-grid-accent/20 text-grid-text" : "bg-grid-card border border-grid-border"
          }`}
        >
          <p className="text-sm whitespace-pre-wrap">{message.content}</p>
          {message.isStreaming && (
            <span className="inline-block w-2 h-4 bg-grid-accent animate-pulse ml-1" />
          )}
        </div>

        {/* Sources */}
        {message.sources && message.sources.length > 0 && (
          <div className="mt-2 space-y-1">
            <p className="text-xs text-grid-muted">参考来源:</p>
            {message.sources.slice(0, 3).map((source, i) => (
              <div
                key={i}
                className="text-xs text-grid-muted bg-grid-bg/30 rounded px-2 py-1 flex items-center gap-1"
              >
                <SourceTypeIcon type={source.sourceType} />
                <span className="truncate">{source.title}</span>
              </div>
            ))}
          </div>
        )}

        <p className="text-xs text-grid-muted mt-1">
          {new Date(message.timestamp).toLocaleTimeString()}
        </p>
      </div>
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

  // Infinite scroll state
  const [page, setPage] = useState(1);
  const [hasMore, setHasMore] = useState(true);
  const [isLoadingMore, setIsLoadingMore] = useState(false);
  const scrollContainerRef = useRef<HTMLDivElement>(null);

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
      const updatedHistory = [newHistory, ...searchHistory.slice(0, 19)];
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
      // Max 5 pages (40 results)
      setHasMore(false);
      setIsLoadingMore(false);
      return;
    }

    const moreResults = generateMockResults(searchQuery, 8).map((r, i) => ({
      ...r,
      id: `result-page${nextPage}-${i + 1}`,
      score: r.score - (nextPage - 1) * 0.1, // Decrease relevance for later pages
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
      // Load more when scrolled to 80% of content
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

    // Add streaming assistant message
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

    // Simulate streaming response
    const mockAnswer = `根据知识库中的相关文档，关于"${qaInput}"的回答如下：

1. **操作规程要求**：在执行相关操作前，必须确认设备状态符合安全条件，并获得调度许可。

2. **安全注意事项**：
   - 作业人员必须持有效资质证书
   - 必须执行"两票三制"管理要求
   - 操作过程中需保持通讯畅通

3. **相关依据**：详见《电力安全工作规程》第4.2节及《变电站运行规程》相关条款。

如需更详细的信息，建议查阅上述参考文档的完整内容。`;

    const relatedSources = generateMockResults(qaInput, 3);

    // Stream the response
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

    // Finish streaming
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

  return (
    <div className="h-full flex flex-col bg-grid-bg">
      {/* Header */}
      <PageHeader
        icon={<Database className="w-6 h-6" />}
        title={t("title")}
        subtitle={t("subtitle")}
        platform="isdp"
        actions={
          <div className="flex items-center gap-1 bg-grid-bg/50 rounded-lg p-1">
            {[
              { key: "search", icon: Search, label: t("search") },
              { key: "qa", icon: MessageSquare, label: t("qaPanel") },
              { key: "history", icon: History, label: t("recentSearches") },
            ].map(({ key, icon: Icon, label }) => (
              <button
                key={key}
                onClick={() => setActiveTab(key as typeof activeTab)}
                className={`flex items-center gap-1.5 px-3 py-1.5 rounded text-sm transition-all ${
                  activeTab === key
                    ? "bg-isdp-primary text-white"
                    : "text-grid-muted hover:text-grid-text"
                }`}
              >
                <Icon className="w-4 h-4" />
                {label}
              </button>
            ))}
          </div>
        }
      />

      {/* Main Content */}
      <div className="flex-1 overflow-hidden">
        {/* Search Tab */}
        {activeTab === "search" && (
          <div className="h-full flex flex-col p-6">
            {/* Search Bar */}
            <div className="flex gap-3 mb-4">
              <div className="flex-1 relative">
                <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-grid-muted" />
                <input
                  type="text"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  onKeyDown={(e) => e.key === "Enter" && handleSearch(searchQuery)}
                  placeholder={t("searchPlaceholder")}
                  className="w-full bg-grid-card border border-grid-border rounded-lg pl-10 pr-4 py-3 text-grid-text placeholder-grid-muted focus:outline-none focus:border-isdp-primary transition-colors"
                />
              </div>
              <button
                onClick={() => handleSearch(searchQuery)}
                disabled={isSearching || !searchQuery.trim()}
                className="px-6 py-3 bg-isdp-primary text-white rounded-lg hover:bg-isdp-primary/80 disabled:opacity-50 disabled:cursor-not-allowed transition-colors flex items-center gap-2"
              >
                {isSearching ? (
                  <Loader2 className="w-5 h-5 animate-spin" />
                ) : (
                  <Zap className="w-5 h-5" />
                )}
                {t("search")}
              </button>
            </div>

            {/* Filters */}
            <div className="flex items-center gap-3 mb-4">
              <Filter className="w-4 h-4 text-grid-muted" />
              <span className="text-sm text-grid-muted">{t("documentType")}:</span>
              {[
                { key: "all", labelKey: "sources" },
                { key: "document", labelKey: "sources" },
                { key: "regulation", labelKey: "regulation" },
                { key: "manual", labelKey: "manual" },
                { key: "case", labelKey: "record" },
                { key: "faq", labelKey: "qaPanel" },
              ].map(({ key, labelKey }) => (
                <button
                  key={key}
                  onClick={() => setFilterType(key)}
                  className={`px-2 py-1 text-xs rounded transition-colors ${
                    filterType === key
                      ? "bg-isdp-primary/20 text-isdp-primary border border-isdp-primary/30"
                      : "text-grid-muted hover:text-grid-text bg-grid-card border border-grid-border"
                  }`}
                >
                  {key === "all" ? t("sources") : t(labelKey)}
                </button>
              ))}
              {results.length > 0 && (
                <span className="ml-auto text-sm text-grid-muted">
                  {filteredResults.length} {t("results")}
                </span>
              )}
            </div>

            {/* Results */}
            <div ref={scrollContainerRef} className="flex-1 overflow-auto">
              {isSearching ? (
                <div className="flex flex-col items-center justify-center h-64 text-grid-muted">
                  <Loader2 className="w-8 h-8 animate-spin mb-3" />
                  <p>{t("searching")}</p>
                </div>
              ) : filteredResults.length > 0 ? (
                <div className="grid gap-3">
                  {filteredResults.map((result) => (
                    <SearchResultCard
                      key={result.id}
                      result={result}
                      isFavorite={favorites.has(result.id)}
                      onToggleFavorite={() => toggleFavorite(result.id)}
                    />
                  ))}
                  {/* Infinite scroll loader */}
                  {isLoadingMore && (
                    <div className="flex items-center justify-center py-4 text-grid-muted">
                      <Loader2 className="w-5 h-5 animate-spin mr-2" />
                      <span className="text-sm">{t("searching")}</span>
                    </div>
                  )}
                  {/* End of results indicator */}
                  {!hasMore && results.length > 8 && (
                    <div className="text-center py-4 text-grid-muted text-sm">
                      {t("noResults")}
                    </div>
                  )}
                </div>
              ) : (
                <div className="flex flex-col items-center justify-center h-64 text-grid-muted">
                  <Search className="w-12 h-12 mb-4 opacity-50" />
                  <p className="text-lg mb-2">{t("searchPlaceholder")}</p>
                  <p className="text-sm">{t("subtitle")}</p>
                </div>
              )}
            </div>
          </div>
        )}

        {/* QA Tab */}
        {activeTab === "qa" && (
          <div className="h-full flex flex-col">
            {/* Messages */}
            <div className="flex-1 overflow-auto p-6 space-y-4">
              {qaMessages.length === 0 ? (
                <div className="flex flex-col items-center justify-center h-full text-grid-muted">
                  <div className="w-16 h-16 rounded-2xl bg-isdp-primary/10 flex items-center justify-center mb-4">
                    <Sparkles className="w-8 h-8 text-isdp-primary" />
                  </div>
                  <p className="text-lg mb-2">{t("qaPanel")}</p>
                  <p className="text-sm text-center max-w-md">
                    {t("subtitle")}
                  </p>
                  <div className="mt-6 grid grid-cols-2 gap-2">
                    {[
                      "主变压器检修周期是多久？",
                      "继电保护整定原则有哪些？",
                      "如何处理设备紧急缺陷？",
                      "倒闸操作有哪些安全要求？",
                    ].map((q, i) => (
                      <button
                        key={i}
                        onClick={() => {
                          setQaInput(q);
                        }}
                        className="text-left px-3 py-2 bg-grid-card border border-grid-border rounded-lg text-sm text-grid-text hover:border-isdp-primary/50 transition-colors"
                      >
                        <ChevronRight className="w-3 h-3 inline mr-1 text-isdp-primary" />
                        {q}
                      </button>
                    ))}
                  </div>
                </div>
              ) : (
                <>
                  {qaMessages.map((msg) => (
                    <ChatMessage key={msg.id} message={msg} />
                  ))}
                  <div ref={chatEndRef} />
                </>
              )}
            </div>

            {/* Input */}
            <div className="border-t border-grid-border p-4 bg-grid-panel/30">
              <div className="flex gap-3">
                <input
                  type="text"
                  value={qaInput}
                  onChange={(e) => setQaInput(e.target.value)}
                  onKeyDown={(e) => e.key === "Enter" && !e.shiftKey && handleAskQuestion()}
                  placeholder={t("searchPlaceholder")}
                  disabled={isAnswering}
                  className="flex-1 bg-grid-card border border-grid-border rounded-lg px-4 py-3 text-grid-text placeholder-grid-muted focus:outline-none focus:border-isdp-primary disabled:opacity-50 transition-colors"
                />
                <button
                  onClick={handleAskQuestion}
                  disabled={isAnswering || !qaInput.trim()}
                  className="px-6 py-3 bg-isdp-primary text-white rounded-lg hover:bg-isdp-primary/80 disabled:opacity-50 disabled:cursor-not-allowed transition-colors flex items-center gap-2"
                >
                  {isAnswering ? (
                    <Loader2 className="w-5 h-5 animate-spin" />
                  ) : (
                    <MessageSquare className="w-5 h-5" />
                  )}
                  {t("askQuestion")}
                </button>
              </div>
            </div>
          </div>
        )}

        {/* History Tab */}
        {activeTab === "history" && (
          <div className="h-full overflow-auto p-6">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-medium text-grid-text">{t("recentSearches")}</h2>
              {searchHistory.length > 0 && (
                <button
                  onClick={() => {
                    setSearchHistory([]);
                    localStorage.removeItem("retrieval-history");
                  }}
                  className="text-sm text-grid-muted hover:text-red-400 transition-colors"
                >
                  {t("noResults")}
                </button>
              )}
            </div>

            {searchHistory.length === 0 ? (
              <div className="flex flex-col items-center justify-center h-64 text-grid-muted">
                <Clock className="w-12 h-12 mb-4 opacity-50" />
                <p>{t("noResults")}</p>
              </div>
            ) : (
              <div className="space-y-2">
                {searchHistory.map((item, i) => (
                  <div
                    key={i}
                    className="flex items-center justify-between p-3 bg-grid-card border border-grid-border rounded-lg hover:border-isdp-primary/30 transition-colors cursor-pointer"
                    onClick={() => {
                      setSearchQuery(item.query);
                      setActiveTab("search");
                      handleSearch(item.query);
                    }}
                  >
                    <div className="flex items-center gap-3">
                      <Clock className="w-4 h-4 text-grid-muted" />
                      <span className="text-grid-text">{item.query}</span>
                    </div>
                    <div className="flex items-center gap-4 text-sm text-grid-muted">
                      <span>{item.resultCount} {t("results")}</span>
                      <span>{new Date(item.timestamp).toLocaleString()}</span>
                      <RefreshCw className="w-4 h-4" />
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}

export default RetrievalSearch;
