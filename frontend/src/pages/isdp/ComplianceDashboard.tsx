// ============================================
// ComplianceDashboard - ISDP Compliance Feedback Dashboard
// ============================================
// Sci-fi styled compliance monitoring dashboard with
// animated metrics, ring charts, and feedback tracking
// Design System: Electric Control Room v3.0 (ISDP Purple)
// ============================================

import { useEffect, useState, useMemo, useCallback } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  ShieldCheck,
  Star,
  AlertTriangle,
  MessageSquare,
  CheckCircle,
  XCircle,
  TrendingUp,
  TrendingDown,
  Clock,
  Filter,
  RefreshCw,
  ChevronRight,
  Eye,
  FileText,
  Activity,
  BarChart3,
} from "lucide-react";
import { feedbackApi, FeedbackRecord, FeedbackSummary } from "../../services/feedbackApi";
import { AnimatedGrid } from "../../components/effects";
import { useMobile } from "../../hooks/useMobile";

// ============================================
// Types & Constants
// ============================================

type FeedbackType = "rating" | "correction" | "rejection";

interface MetricConfig {
  id: keyof FeedbackSummary;
  label: string;
  icon: React.ElementType;
  color: string;
  gradientFrom: string;
  gradientTo: string;
  description: string;
  unit?: string;
  isPercentage?: boolean;
}

const ISDP_PURPLE = "#a78bfa";
const ISDP_PURPLE_LIGHT = "#c4b5fd";
const ISDP_PURPLE_DARK = "#7c3aed";

const metricConfigs: MetricConfig[] = [
  {
    id: "total",
    label: "Total Feedback",
    icon: ShieldCheck,
    color: ISDP_PURPLE,
    gradientFrom: ISDP_PURPLE,
    gradientTo: ISDP_PURPLE_LIGHT,
    description: "Total feedback submissions in period",
  },
  {
    id: "ratingsAvg",
    label: "Avg Rating",
    icon: Star,
    color: "#fbbf24",
    gradientFrom: "#fbbf24",
    gradientTo: "#fde68a",
    description: "Average star rating from users",
    unit: "/5",
  },
  {
    id: "correctionRate",
    label: "Correction Rate",
    icon: MessageSquare,
    color: "#38bdf8",
    gradientFrom: "#38bdf8",
    gradientTo: "#7dd3fc",
    description: "Percentage of corrected suggestions",
    isPercentage: true,
  },
  {
    id: "rejectionRate",
    label: "Rejection Rate",
    icon: AlertTriangle,
    color: "#fb7185",
    gradientFrom: "#fb7185",
    gradientTo: "#fda4af",
    description: "Percentage of rejected suggestions",
    isPercentage: true,
  },
];

const feedbackTypeConfig: Record<FeedbackType, { label: string; color: string; bgColor: string; icon: React.ElementType }> = {
  rating: { label: "Rating", color: "text-yellow-400", bgColor: "bg-yellow-500/10", icon: Star },
  correction: { label: "Correction", color: "text-blue-400", bgColor: "bg-blue-500/10", icon: MessageSquare },
  rejection: { label: "Rejection", color: "text-red-400", bgColor: "bg-red-500/10", icon: XCircle },
};

// ============================================
// Animation Variants
// ============================================

const containerVariants = {
  hidden: { opacity: 0 },
  visible: {
    opacity: 1,
    transition: {
      staggerChildren: 0.1,
      delayChildren: 0.1,
    },
  },
};

const cardVariants = {
  hidden: { opacity: 0, y: 20, scale: 0.95 },
  visible: {
    opacity: 1,
    y: 0,
    scale: 1,
    transition: {
      type: "spring",
      stiffness: 100,
      damping: 15,
    },
  },
};

const listItemVariants = {
  hidden: { opacity: 0, x: -20 },
  visible: {
    opacity: 1,
    x: 0,
    transition: {
      type: "spring",
      stiffness: 100,
      damping: 15,
    },
  },
  exit: {
    opacity: 0,
    x: 20,
    transition: { duration: 0.2 },
  },
};

// ============================================
// Animated Ring Chart Component
// ============================================

interface RingChartProps {
  value: number;
  maxValue: number;
  size?: number;
  strokeWidth?: number;
  gradientId: string;
  gradientFrom: string;
  gradientTo: string;
  children?: React.ReactNode;
}

const RingChart = ({
  value,
  maxValue,
  size = 100,
  strokeWidth = 8,
  gradientId,
  gradientFrom,
  gradientTo,
  children,
}: RingChartProps) => {
  const radius = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;
  const percentage = Math.min(value / maxValue, 1);
  const strokeDashoffset = circumference * (1 - percentage);

  return (
    <div className="relative" style={{ width: size, height: size }}>
      <svg
        width={size}
        height={size}
        className="transform -rotate-90"
        viewBox={`0 0 ${size} ${size}`}
      >
        <defs>
          <linearGradient id={gradientId} x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stopColor={gradientFrom} />
            <stop offset="100%" stopColor={gradientTo} />
          </linearGradient>
          <filter id={`${gradientId}-glow`}>
            <feGaussianBlur stdDeviation="3" result="coloredBlur" />
            <feMerge>
              <feMergeNode in="coloredBlur" />
              <feMergeNode in="SourceGraphic" />
            </feMerge>
          </filter>
        </defs>
        {/* Background ring */}
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke="rgba(32, 45, 68, 0.6)"
          strokeWidth={strokeWidth}
        />
        {/* Animated progress ring */}
        <motion.circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke={`url(#${gradientId})`}
          strokeWidth={strokeWidth}
          strokeLinecap="round"
          strokeDasharray={circumference}
          initial={{ strokeDashoffset: circumference }}
          animate={{ strokeDashoffset }}
          transition={{ duration: 1.5, ease: "easeOut", delay: 0.3 }}
          filter={`url(#${gradientId}-glow)`}
        />
      </svg>
      {/* Center content */}
      <div className="absolute inset-0 flex items-center justify-center">
        {children}
      </div>
    </div>
  );
};

// ============================================
// Animated Counter Component
// ============================================

interface AnimatedCounterProps {
  value: number;
  decimals?: number;
  suffix?: string;
  className?: string;
}

const AnimatedCounter = ({ value, decimals = 0, suffix = "", className = "" }: AnimatedCounterProps) => {
  const [displayValue, setDisplayValue] = useState(0);

  useEffect(() => {
    const duration = 1500;
    const startTime = Date.now();
    const startValue = displayValue;

    const animate = () => {
      const elapsed = Date.now() - startTime;
      const progress = Math.min(elapsed / duration, 1);
      // Ease out cubic
      const easeProgress = 1 - Math.pow(1 - progress, 3);
      const currentValue = startValue + (value - startValue) * easeProgress;
      setDisplayValue(currentValue);

      if (progress < 1) {
        requestAnimationFrame(animate);
      }
    };

    requestAnimationFrame(animate);
  }, [value]);

  return (
    <span className={className}>
      {displayValue.toFixed(decimals)}
      {suffix}
    </span>
  );
};

// ============================================
// Metric Card Component
// ============================================

interface MetricCardProps {
  config: MetricConfig;
  value: number;
  trend?: number;
  index: number;
}

const MetricCard = ({ config, value, trend, index }: MetricCardProps) => {
  const Icon = config.icon;
  const displayValue = config.isPercentage ? value * 100 : value;
  const maxValue = config.isPercentage ? 100 : config.id === "ratingsAvg" ? 5 : Math.max(value * 1.5, 100);

  return (
    <motion.div
      variants={cardVariants}
      className="relative group"
    >
      <div className="panel p-5 h-full border border-grid-border/40 hover:border-[#a78bfa]/40 transition-all duration-300 overflow-hidden">
        {/* Subtle gradient background on hover */}
        <div
          className="absolute inset-0 opacity-0 group-hover:opacity-100 transition-opacity duration-500"
          style={{
            background: `radial-gradient(circle at 50% 0%, ${config.gradientFrom}10, transparent 70%)`,
          }}
        />

        <div className="relative z-10">
          {/* Header */}
          <div className="flex items-center justify-between mb-4">
            <div className="flex items-center gap-2">
              <motion.div
                className="p-2 rounded-lg"
                style={{ backgroundColor: `${config.color}15` }}
                whileHover={{ scale: 1.1, rotate: 5 }}
                transition={{ type: "spring", stiffness: 400 }}
              >
                <Icon className="w-4 h-4" style={{ color: config.color }} />
              </motion.div>
              <span className="text-xs font-medium text-grid-muted">{config.label}</span>
            </div>
            {trend !== undefined && (
              <div
                className={`flex items-center gap-1 text-xs font-mono ${
                  trend >= 0 ? "text-green-400" : "text-red-400"
                }`}
              >
                {trend >= 0 ? (
                  <TrendingUp className="w-3 h-3" />
                ) : (
                  <TrendingDown className="w-3 h-3" />
                )}
                {Math.abs(trend).toFixed(1)}%
              </div>
            )}
          </div>

          {/* Ring Chart & Value */}
          <div className="flex items-center gap-4">
            <RingChart
              value={displayValue}
              maxValue={maxValue}
              size={72}
              strokeWidth={6}
              gradientId={`metric-${config.id}`}
              gradientFrom={config.gradientFrom}
              gradientTo={config.gradientTo}
            >
              <div
                className="text-lg font-display font-bold"
                style={{ color: config.color }}
              >
                <AnimatedCounter
                  value={displayValue}
                  decimals={config.id === "ratingsAvg" ? 1 : config.isPercentage ? 1 : 0}
                />
              </div>
            </RingChart>

            <div className="flex-1">
              <div className="text-2xl font-display font-bold text-grid-text">
                <AnimatedCounter
                  value={displayValue}
                  decimals={config.id === "ratingsAvg" ? 1 : config.isPercentage ? 1 : 0}
                  suffix={config.isPercentage ? "%" : config.unit || ""}
                />
              </div>
              <p className="text-xs text-grid-muted mt-1">{config.description}</p>
            </div>
          </div>
        </div>

        {/* Bottom accent line */}
        <motion.div
          className="absolute bottom-0 left-0 h-0.5"
          style={{ backgroundColor: config.color }}
          initial={{ width: 0 }}
          animate={{ width: "100%" }}
          transition={{ duration: 1, delay: 0.5 + index * 0.1 }}
        />
      </div>
    </motion.div>
  );
};

// ============================================
// Feedback Record Item Component
// ============================================

interface FeedbackItemProps {
  item: FeedbackRecord;
  index: number;
  onSelect: (item: FeedbackRecord) => void;
  isSelected: boolean;
}

const FeedbackItem = ({ item, index, onSelect, isSelected }: FeedbackItemProps) => {
  const feedbackType = item.feedback_type as FeedbackType;
  const typeConfig = feedbackTypeConfig[feedbackType] || feedbackTypeConfig.rating;
  const TypeIcon = typeConfig.icon;

  const getDisplayValue = () => {
    if (item.rating) return `${item.rating.stars} Star${item.rating.stars !== 1 ? "s" : ""}`;
    if (item.rejection?.reason) return item.rejection.reason;
    if (item.correction?.user_correction) return item.correction.user_correction;
    return "-";
  };

  return (
    <motion.div
      variants={listItemVariants}
      layout
      onClick={() => onSelect(item)}
      className={`group relative p-4 rounded-xl border cursor-pointer transition-all duration-300 ${
        isSelected
          ? "bg-[#a78bfa]/10 border-[#a78bfa]/40"
          : "bg-grid-surface/40 border-grid-border/40 hover:border-grid-border hover:bg-grid-surface/60"
      }`}
    >
      {/* Selection indicator */}
      {isSelected && (
        <motion.div
          layoutId="selection-indicator"
          className="absolute left-0 top-0 bottom-0 w-1 rounded-l-xl"
          style={{ backgroundColor: ISDP_PURPLE }}
        />
      )}

      <div className="flex items-start gap-4">
        {/* Type indicator */}
        <div className={`p-2 rounded-lg ${typeConfig.bgColor} flex-shrink-0`}>
          <TypeIcon className={`w-4 h-4 ${typeConfig.color}`} />
        </div>

        {/* Content */}
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 mb-1">
            <span className={`text-xs font-medium ${typeConfig.color}`}>
              {typeConfig.label}
            </span>
            <span className="text-xs text-grid-muted">
              {new Date(item.timestamp).toLocaleString("zh-CN", {
                month: "short",
                day: "numeric",
                hour: "2-digit",
                minute: "2-digit",
              })}
            </span>
          </div>

          <p className="text-sm text-grid-text truncate">{getDisplayValue()}</p>

          <div className="flex items-center gap-3 mt-2 text-xs text-grid-muted">
            <span className="font-mono">{item.session_id.slice(0, 8)}...</span>
            <span className="flex items-center gap-1">
              <Activity className="w-3 h-3" />
              {item.agent_id}
            </span>
          </div>
        </div>

        {/* Arrow indicator */}
        <ChevronRight
          className={`w-4 h-4 text-grid-muted transition-all duration-300 ${
            isSelected ? "text-[#a78bfa] translate-x-1" : "group-hover:translate-x-1"
          }`}
        />
      </div>

      {/* Star rating visualization for rating type */}
      {item.rating && (
        <div className="flex items-center gap-1 mt-3 pl-12">
          {Array.from({ length: 5 }).map((_, i) => (
            <motion.div
              key={i}
              initial={{ opacity: 0, scale: 0 }}
              animate={{ opacity: 1, scale: 1 }}
              transition={{ delay: index * 0.05 + i * 0.1 }}
            >
              <Star
                className={`w-3.5 h-3.5 ${
                  i < item.rating!.stars
                    ? "text-yellow-400 fill-yellow-400"
                    : "text-grid-border"
                }`}
              />
            </motion.div>
          ))}
        </div>
      )}
    </motion.div>
  );
};

// ============================================
// Detail Panel Component
// ============================================

interface DetailPanelProps {
  item: FeedbackRecord | null;
}

const DetailPanel = ({ item }: DetailPanelProps) => {
  if (!item) {
    return (
      <div className="panel p-6 h-full flex flex-col items-center justify-center text-center">
        <motion.div
          initial={{ opacity: 0, scale: 0.8 }}
          animate={{ opacity: 1, scale: 1 }}
          className="p-4 rounded-xl bg-grid-surface/50 mb-4"
        >
          <Eye className="w-8 h-8 text-grid-muted" />
        </motion.div>
        <p className="text-grid-muted">Select a feedback item to view details</p>
      </div>
    );
  }

  const feedbackType = item.feedback_type as FeedbackType;
  const typeConfig = feedbackTypeConfig[feedbackType] || feedbackTypeConfig.rating;
  const TypeIcon = typeConfig.icon;

  return (
    <motion.div
      key={item.feedback_id}
      initial={{ opacity: 0, x: 20 }}
      animate={{ opacity: 1, x: 0 }}
      exit={{ opacity: 0, x: -20 }}
      className="panel p-6 h-full"
    >
      {/* Header */}
      <div className="flex items-center gap-3 mb-6">
        <div className={`p-3 rounded-xl ${typeConfig.bgColor}`}>
          <TypeIcon className={`w-5 h-5 ${typeConfig.color}`} />
        </div>
        <div>
          <h3 className="font-display text-lg font-semibold text-grid-text">
            {typeConfig.label} Details
          </h3>
          <p className="text-xs text-grid-muted font-mono">{item.feedback_id}</p>
        </div>
      </div>

      {/* Metadata */}
      <div className="grid grid-cols-2 gap-4 mb-6">
        <div className="p-3 rounded-lg bg-grid-surface/50 border border-grid-border/30">
          <p className="text-xs text-grid-muted mb-1">Session ID</p>
          <p className="text-sm text-grid-text font-mono">{item.session_id}</p>
        </div>
        <div className="p-3 rounded-lg bg-grid-surface/50 border border-grid-border/30">
          <p className="text-xs text-grid-muted mb-1">Task ID</p>
          <p className="text-sm text-grid-text font-mono">{item.task_id}</p>
        </div>
        <div className="p-3 rounded-lg bg-grid-surface/50 border border-grid-border/30">
          <p className="text-xs text-grid-muted mb-1">Agent ID</p>
          <p className="text-sm text-grid-text font-mono">{item.agent_id}</p>
        </div>
        <div className="p-3 rounded-lg bg-grid-surface/50 border border-grid-border/30">
          <p className="text-xs text-grid-muted mb-1">Timestamp</p>
          <p className="text-sm text-grid-text">{new Date(item.timestamp).toLocaleString("zh-CN")}</p>
        </div>
      </div>

      {/* Type-specific content */}
      {item.rating && (
        <div className="space-y-4">
          <div className="p-4 rounded-xl bg-yellow-500/5 border border-yellow-500/20">
            <p className="text-xs text-grid-muted mb-2">Rating</p>
            <div className="flex items-center gap-2">
              {Array.from({ length: 5 }).map((_, i) => (
                <Star
                  key={i}
                  className={`w-6 h-6 ${
                    i < item.rating!.stars
                      ? "text-yellow-400 fill-yellow-400"
                      : "text-grid-border"
                  }`}
                />
              ))}
              <span className="ml-2 text-lg font-display font-bold text-yellow-400">
                {item.rating.stars}/5
              </span>
            </div>
          </div>
          {item.rating.tags && item.rating.tags.length > 0 && (
            <div>
              <p className="text-xs text-grid-muted mb-2">Tags</p>
              <div className="flex flex-wrap gap-2">
                {item.rating.tags.map((tag, i) => (
                  <span
                    key={i}
                    className="px-2 py-1 text-xs rounded-full bg-[#a78bfa]/10 text-[#a78bfa] border border-[#a78bfa]/30"
                  >
                    {tag}
                  </span>
                ))}
              </div>
            </div>
          )}
          {item.rating.comment && (
            <div>
              <p className="text-xs text-grid-muted mb-2">Comment</p>
              <p className="text-sm text-grid-text p-3 rounded-lg bg-grid-surface/50 border border-grid-border/30">
                {item.rating.comment}
              </p>
            </div>
          )}
        </div>
      )}

      {item.correction && (
        <div className="space-y-4">
          <div className="p-4 rounded-xl bg-red-500/5 border border-red-500/20">
            <p className="text-xs text-red-400 mb-2">Original Suggestion</p>
            <p className="text-sm text-grid-text">{item.correction.original_suggestion}</p>
          </div>
          <div className="p-4 rounded-xl bg-green-500/5 border border-green-500/20">
            <p className="text-xs text-green-400 mb-2">User Correction</p>
            <p className="text-sm text-grid-text">{item.correction.user_correction}</p>
          </div>
        </div>
      )}

      {item.rejection && (
        <div className="space-y-4">
          {item.rejection.reason && (
            <div className="p-4 rounded-xl bg-red-500/5 border border-red-500/20">
              <p className="text-xs text-red-400 mb-2">Rejection Reason</p>
              <p className="text-sm text-grid-text">{item.rejection.reason}</p>
            </div>
          )}
          {item.rejection.alternative_action && (
            <div className="p-4 rounded-xl bg-blue-500/5 border border-blue-500/20">
              <p className="text-xs text-blue-400 mb-2">Alternative Action</p>
              <p className="text-sm text-grid-text">{item.rejection.alternative_action}</p>
            </div>
          )}
        </div>
      )}
    </motion.div>
  );
};

// ============================================
// Main Component
// ============================================

export function ComplianceDashboard() {
  const [summary, setSummary] = useState<FeedbackSummary>({
    total: 0,
    ratingsAvg: 0,
    correctionRate: 0,
    rejectionRate: 0,
  });
  const [recent, setRecent] = useState<FeedbackRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [selectedItem, setSelectedItem] = useState<FeedbackRecord | null>(null);
  const [typeFilter, setTypeFilter] = useState<FeedbackType | "all">("all");

  const loadData = useCallback(async (showRefreshing = false) => {
    if (showRefreshing) setRefreshing(true);
    try {
      const [summaryData, recentData] = await Promise.all([
        feedbackApi.getSummary(),
        feedbackApi.getRecent(30),
      ]);
      setSummary(summaryData);
      setRecent(recentData);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const filteredRecent = useMemo(() => {
    if (typeFilter === "all") return recent;
    return recent.filter((item) => item.feedback_type === typeFilter);
  }, [recent, typeFilter]);

  const typeStats = useMemo(() => {
    const stats = { rating: 0, correction: 0, rejection: 0 };
    recent.forEach((item) => {
      const type = item.feedback_type as FeedbackType;
      if (type in stats) stats[type]++;
    });
    return stats;
  }, [recent]);

  return (
    <div className="relative min-h-screen">
      {/* Background Effects */}
      <AnimatedGrid
        opacity={0.015}
        color="rgba(167, 139, 250, VAR)"
        animate={true}
      />

      {/* Purple gradient overlay */}
      <div
        className="absolute inset-0 pointer-events-none"
        style={{
          background: `
            radial-gradient(ellipse at 0% 0%, rgba(167, 139, 250, 0.08) 0%, transparent 50%),
            radial-gradient(ellipse at 100% 100%, rgba(124, 58, 237, 0.05) 0%, transparent 50%)
          `,
        }}
      />

      {/* Main Content */}
      <motion.div
        className="relative z-10 space-y-6"
        variants={containerVariants}
        initial="hidden"
        animate="visible"
      >
        {/* Header */}
        <motion.div variants={cardVariants} className="flex items-center justify-between">
          <div className="flex items-center gap-4">
            <motion.div
              className="p-3 rounded-xl"
              style={{ backgroundColor: `${ISDP_PURPLE}15` }}
              whileHover={{ scale: 1.05, rotate: 5 }}
              transition={{ type: "spring", stiffness: 400 }}
            >
              <ShieldCheck className="w-6 h-6" style={{ color: ISDP_PURPLE }} />
            </motion.div>
            <div>
              <h1 className="font-display text-2xl font-bold text-grid-text">
                Compliance Dashboard
              </h1>
              <p className="text-sm text-grid-muted">
                Monitor AI agent feedback quality and compliance metrics
              </p>
            </div>
          </div>

          <motion.button
            onClick={() => loadData(true)}
            disabled={refreshing}
            className="flex items-center gap-2 px-4 py-2 rounded-lg bg-[#a78bfa]/10 border border-[#a78bfa]/30 text-[#a78bfa] hover:bg-[#a78bfa]/20 transition-all disabled:opacity-50"
            whileHover={{ scale: 1.02 }}
            whileTap={{ scale: 0.98 }}
          >
            <RefreshCw className={`w-4 h-4 ${refreshing ? "animate-spin" : ""}`} />
            <span className="text-sm font-medium">Refresh</span>
          </motion.button>
        </motion.div>

        {/* Metric Cards */}
        <motion.div
          className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-4"
          variants={containerVariants}
        >
          {metricConfigs.map((config, index) => (
            <MetricCard
              key={config.id}
              config={config}
              value={summary[config.id]}
              trend={index === 0 ? 12.5 : index === 1 ? 0.3 : index === 2 ? -2.1 : 1.8}
              index={index}
            />
          ))}
        </motion.div>

        {/* Main Content Grid */}
        <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
          {/* Feedback List */}
          <motion.div variants={cardVariants} className="xl:col-span-2">
            <div className="panel p-5">
              {/* List Header */}
              <div className="flex items-center justify-between mb-4">
                <div className="flex items-center gap-3">
                  <FileText className="w-5 h-5 text-[#a78bfa]" />
                  <h2 className="font-display text-lg font-semibold text-grid-text">
                    Recent Feedback
                  </h2>
                  <span className="px-2 py-0.5 rounded-full text-xs font-mono bg-grid-surface text-grid-muted">
                    {filteredRecent.length}
                  </span>
                </div>

                {/* Filter Tabs */}
                <div className="flex items-center gap-1 p-1 rounded-lg bg-grid-surface/50 border border-grid-border/40">
                  <button
                    onClick={() => setTypeFilter("all")}
                    className={`px-3 py-1.5 rounded-md text-xs font-medium transition-all ${
                      typeFilter === "all"
                        ? "bg-[#a78bfa]/20 text-[#a78bfa]"
                        : "text-grid-muted hover:text-grid-text"
                    }`}
                  >
                    All ({recent.length})
                  </button>
                  {(["rating", "correction", "rejection"] as FeedbackType[]).map((type) => {
                    const config = feedbackTypeConfig[type];
                    return (
                      <button
                        key={type}
                        onClick={() => setTypeFilter(type)}
                        className={`px-3 py-1.5 rounded-md text-xs font-medium transition-all ${
                          typeFilter === type
                            ? `${config.bgColor} ${config.color}`
                            : "text-grid-muted hover:text-grid-text"
                        }`}
                      >
                        {config.label} ({typeStats[type]})
                      </button>
                    );
                  })}
                </div>
              </div>

              {/* Feedback List */}
              <div className="space-y-3 max-h-[600px] overflow-y-auto pr-2 custom-scrollbar">
                {loading ? (
                  <div className="flex items-center justify-center py-12">
                    <motion.div
                      animate={{ rotate: 360 }}
                      transition={{ duration: 1, repeat: Infinity, ease: "linear" }}
                    >
                      <RefreshCw className="w-6 h-6 text-[#a78bfa]" />
                    </motion.div>
                    <span className="ml-3 text-grid-muted">Loading feedback...</span>
                  </div>
                ) : filteredRecent.length === 0 ? (
                  <div className="flex flex-col items-center justify-center py-12 text-center">
                    <BarChart3 className="w-12 h-12 text-grid-muted/50 mb-3" />
                    <p className="text-grid-muted">No feedback records found</p>
                  </div>
                ) : (
                  <AnimatePresence mode="popLayout">
                    {filteredRecent.map((item, index) => (
                      <FeedbackItem
                        key={item.feedback_id}
                        item={item}
                        index={index}
                        onSelect={setSelectedItem}
                        isSelected={selectedItem?.feedback_id === item.feedback_id}
                      />
                    ))}
                  </AnimatePresence>
                )}
              </div>
            </div>
          </motion.div>

          {/* Detail Panel */}
          <motion.div variants={cardVariants}>
            <AnimatePresence mode="wait">
              <DetailPanel item={selectedItem} />
            </AnimatePresence>
          </motion.div>
        </div>

        {/* Footer Stats */}
        <motion.div variants={cardVariants}>
          <div className="panel p-4 flex items-center justify-between text-xs text-grid-muted">
            <div className="flex items-center gap-4">
              <span className="flex items-center gap-2">
                <Clock className="w-4 h-4" />
                Last 30 days
              </span>
              <span className="flex items-center gap-2">
                <CheckCircle className="w-4 h-4 text-green-400" />
                Compliance Rate: {((1 - summary.rejectionRate) * 100).toFixed(1)}%
              </span>
            </div>
            <span className="font-mono">
              Updated: {new Date().toLocaleString("zh-CN")}
            </span>
          </div>
        </motion.div>
      </motion.div>
    </div>
  );
}

export default ComplianceDashboard;
