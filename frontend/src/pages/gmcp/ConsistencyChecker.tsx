// ============================================
// ConsistencyChecker - GMCP Model Verification (Optimized)
// ============================================
// Electric Control Room v3.0 - GMCP Platform (#00ffd0)
// Performance optimizations:
// - React.memo for all sub-components
// - useMemo for filtered data and statistics
// - useCallback for event handlers
// - Framer Motion for smooth animations
// ============================================

import { useState, useEffect, useMemo, useCallback, memo } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  CheckCircle,
  XCircle,
  AlertTriangle,
  RefreshCw,
  FileSearch,
  GitCompare,
  Activity,
  Database,
  Network,
  Clock,
  Filter,
  Download,
  Eye,
  Wrench,
  Info,
  Zap,
  Target,
  BarChart3,
  TrendingUp,
  MapPin,
  ChevronDown,
  Layers,
  CircleDot,
} from "lucide-react";
import { useTranslation } from "../../hooks/useTranslation";
import { useMobile } from "../../hooks/useMobile";
import { PageHeader } from "../../components/ui/PageHeader";
import { AnimatedGrid } from "../../components/effects";

// ============================================
// Types
// ============================================

type DiscrepancyType = "topology_mismatch" | "state_mismatch" | "missing_entity" | "orphan_relation";
type SeverityLevel = "critical" | "major" | "minor" | "warning";

interface Discrepancy {
  id: string;
  type: DiscrepancyType;
  severity: SeverityLevel;
  description: string;
  affectedEntities: string[];
  suggestedFix?: string;
  detectedAt: string;
  status: "open" | "acknowledged" | "resolved" | "ignored";
  modelValue?: string;
  realValue?: string;
}

interface CheckResult {
  id: string;
  timestamp: string;
  isConsistent: boolean;
  totalChecked: number;
  discrepancyCount: number;
  confidence: number;
  duration: number;
  categories: {
    topology: { checked: number; issues: number };
    state: { checked: number; issues: number };
    entities: { checked: number; issues: number };
    relations: { checked: number; issues: number };
  };
}

interface CheckPhase {
  id: string;
  name: string;
  status: "pending" | "running" | "completed" | "error";
  progress: number;
}

// ============================================
// Animation Variants
// ============================================

const containerVariants = {
  hidden: { opacity: 0 },
  visible: {
    opacity: 1,
    transition: { staggerChildren: 0.08, delayChildren: 0.1 },
  },
};

const itemVariants = {
  hidden: { opacity: 0, y: 20, scale: 0.95 },
  visible: {
    opacity: 1,
    y: 0,
    scale: 1,
    transition: { type: "spring", stiffness: 300, damping: 25 },
  },
};

const cardVariants = {
  hidden: { opacity: 0, x: -20 },
  visible: {
    opacity: 1,
    x: 0,
    transition: { type: "spring", stiffness: 200, damping: 20 },
  },
  exit: {
    opacity: 0,
    x: 20,
    transition: { duration: 0.2 },
  },
};

const pulseVariants = {
  initial: { scale: 1, opacity: 0.5 },
  animate: {
    scale: [1, 1.2, 1],
    opacity: [0.5, 1, 0.5],
    transition: { duration: 2, repeat: Infinity, ease: "easeInOut" },
  },
};

const checkmarkVariants = {
  hidden: { pathLength: 0, opacity: 0 },
  visible: {
    pathLength: 1,
    opacity: 1,
    transition: { duration: 0.5, ease: "easeOut" },
  },
};

// ============================================
// Mock Data Generators
// ============================================

const generateMockDiscrepancies = (): Discrepancy[] => [
  {
    id: "DISC-001",
    type: "state_mismatch",
    severity: "critical",
    description: "断路器CB-220-01状态不一致：模型显示合闸，实际为分闸状态",
    affectedEntities: ["CB-220-01", "BUS-220-A"],
    suggestedFix: "更新模型中断路器状态为分闸，或验证现场设备状态",
    detectedAt: new Date(Date.now() - 1000 * 60 * 15).toISOString(),
    status: "open",
    modelValue: "合闸 (CLOSED)",
    realValue: "分闸 (OPEN)",
  },
  {
    id: "DISC-002",
    type: "topology_mismatch",
    severity: "major",
    description: "110kV线路L-110-05拓扑连接关系与实际不符",
    affectedEntities: ["L-110-05", "SUB-EAST", "SUB-WEST"],
    suggestedFix: "检查线路两端连接点，更新拓扑模型",
    detectedAt: new Date(Date.now() - 1000 * 60 * 45).toISOString(),
    status: "acknowledged",
    modelValue: "SUB-EAST -> SUB-NORTH",
    realValue: "SUB-EAST -> SUB-WEST",
  },
  {
    id: "DISC-003",
    type: "missing_entity",
    severity: "major",
    description: "新投运电容器组CAP-35-03未在模型中注册",
    affectedEntities: ["CAP-35-03"],
    suggestedFix: "在知识图谱中添加新设备实体及其属性",
    detectedAt: new Date(Date.now() - 1000 * 60 * 120).toISOString(),
    status: "open",
  },
  {
    id: "DISC-004",
    type: "state_mismatch",
    severity: "minor",
    description: "主变T2温度测量值偏差超过阈值",
    affectedEntities: ["TRANS-T2"],
    suggestedFix: "校验温度传感器或更新模型温度参数",
    detectedAt: new Date(Date.now() - 1000 * 60 * 30).toISOString(),
    status: "open",
    modelValue: "45.2C",
    realValue: "52.8C",
  },
  {
    id: "DISC-005",
    type: "orphan_relation",
    severity: "warning",
    description: "模型中存在指向已退役设备PT-10-OLD的关联",
    affectedEntities: ["PT-10-OLD", "BUS-10-A"],
    suggestedFix: "清理知识图谱中的过期关联关系",
    detectedAt: new Date(Date.now() - 1000 * 60 * 180).toISOString(),
    status: "ignored",
  },
  {
    id: "DISC-006",
    type: "topology_mismatch",
    severity: "minor",
    description: "母线分段开关BS-110-02的连接顺序与实际接线图不符",
    affectedEntities: ["BS-110-02", "BUS-110-I", "BUS-110-II"],
    detectedAt: new Date(Date.now() - 1000 * 60 * 90).toISOString(),
    status: "open",
  },
];

const generateMockCheckResults = (): CheckResult[] => [
  {
    id: "CHK-001",
    timestamp: new Date().toISOString(),
    isConsistent: false,
    totalChecked: 1256,
    discrepancyCount: 6,
    confidence: 0.92,
    duration: 12.5,
    categories: {
      topology: { checked: 328, issues: 2 },
      state: { checked: 456, issues: 2 },
      entities: { checked: 312, issues: 1 },
      relations: { checked: 160, issues: 1 },
    },
  },
  {
    id: "CHK-002",
    timestamp: new Date(Date.now() - 1000 * 60 * 60 * 4).toISOString(),
    isConsistent: false,
    totalChecked: 1254,
    discrepancyCount: 4,
    confidence: 0.94,
    duration: 11.8,
    categories: {
      topology: { checked: 326, issues: 1 },
      state: { checked: 456, issues: 2 },
      entities: { checked: 312, issues: 0 },
      relations: { checked: 160, issues: 1 },
    },
  },
  {
    id: "CHK-003",
    timestamp: new Date(Date.now() - 1000 * 60 * 60 * 8).toISOString(),
    isConsistent: true,
    totalChecked: 1250,
    discrepancyCount: 0,
    confidence: 0.98,
    duration: 10.2,
    categories: {
      topology: { checked: 324, issues: 0 },
      state: { checked: 454, issues: 0 },
      entities: { checked: 312, issues: 0 },
      relations: { checked: 160, issues: 0 },
    },
  },
];

// ============================================
// Sub-Components (Memoized)
// ============================================

// Severity Badge with glow effect
const SeverityBadge = memo(function SeverityBadge({ severity }: { severity: SeverityLevel }) {
  const config = {
    critical: {
      label: "严重",
      bg: "bg-red-500/20",
      border: "border-red-500/50",
      text: "text-red-400",
      glow: "shadow-[0_0_10px_rgba(239,68,68,0.3)]",
    },
    major: {
      label: "重要",
      bg: "bg-orange-500/20",
      border: "border-orange-500/50",
      text: "text-orange-400",
      glow: "shadow-[0_0_10px_rgba(249,115,22,0.3)]",
    },
    minor: {
      label: "一般",
      bg: "bg-yellow-500/20",
      border: "border-yellow-500/50",
      text: "text-yellow-400",
      glow: "shadow-[0_0_10px_rgba(234,179,8,0.3)]",
    },
    warning: {
      label: "提示",
      bg: "bg-blue-500/20",
      border: "border-blue-500/50",
      text: "text-blue-400",
      glow: "shadow-[0_0_10px_rgba(59,130,246,0.3)]",
    },
  };
  const c = config[severity];

  return (
    <motion.span
      initial={{ scale: 0.8, opacity: 0 }}
      animate={{ scale: 1, opacity: 1 }}
      className={`px-2.5 py-0.5 text-xs font-mono font-bold rounded border ${c.bg} ${c.border} ${c.text} ${c.glow}`}
    >
      {c.label}
    </motion.span>
  );
});

// Type Badge with icon
const TypeBadge = memo(function TypeBadge({ type }: { type: DiscrepancyType }) {
  const config = {
    topology_mismatch: { label: "拓扑不一致", icon: Network, color: "text-purple-400" },
    state_mismatch: { label: "状态不一致", icon: Activity, color: "text-cyan-400" },
    missing_entity: { label: "缺失实体", icon: Database, color: "text-amber-400" },
    orphan_relation: { label: "孤立关系", icon: GitCompare, color: "text-emerald-400" },
  };
  const c = config[type];
  const Icon = c.icon;

  return (
    <span className={`inline-flex items-center gap-1.5 px-2 py-0.5 text-xs rounded bg-grid-surface/80 border border-grid-border/50 ${c.color}`}>
      <Icon className="w-3 h-3" />
      {c.label}
    </span>
  );
});

// Status Badge with animation
const StatusBadge = memo(function StatusBadge({ status }: { status: Discrepancy["status"] }) {
  const config = {
    open: { label: "待处理", color: "text-red-400", dot: "bg-red-400" },
    acknowledged: { label: "已确认", color: "text-yellow-400", dot: "bg-yellow-400" },
    resolved: { label: "已解决", color: "text-green-400", dot: "bg-green-400" },
    ignored: { label: "已忽略", color: "text-gray-400", dot: "bg-gray-400" },
  };
  const c = config[status];

  return (
    <span className={`inline-flex items-center gap-1.5 text-xs font-medium ${c.color}`}>
      <motion.span
        className={`w-1.5 h-1.5 rounded-full ${c.dot}`}
        animate={status === "open" ? { opacity: [1, 0.3, 1] } : {}}
        transition={{ duration: 1.5, repeat: Infinity }}
      />
      {c.label}
    </span>
  );
});

// Animated Checkmark SVG
const AnimatedCheckmark = memo(function AnimatedCheckmark({ size = 24 }: { size?: number }) {
  return (
    <motion.svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      initial="hidden"
      animate="visible"
    >
      <motion.circle
        cx="12"
        cy="12"
        r="10"
        stroke="currentColor"
        strokeWidth="2"
        variants={checkmarkVariants}
        className="text-green-400/30"
      />
      <motion.path
        d="M7 12l3 3 7-7"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
        variants={checkmarkVariants}
        className="text-green-400"
      />
    </motion.svg>
  );
});

// Progress Phase Indicator
const PhaseIndicator = memo(function PhaseIndicator({ phases }: { phases: CheckPhase[] }) {
  return (
    <div className="flex items-center gap-2">
      {phases.map((phase, index) => (
        <div key={phase.id} className="flex items-center">
          <motion.div
            className={`relative w-8 h-8 rounded-full flex items-center justify-center border-2 ${
              phase.status === "completed"
                ? "border-green-400 bg-green-400/20"
                : phase.status === "running"
                ? "border-[#00ffd0] bg-[#00ffd0]/20"
                : phase.status === "error"
                ? "border-red-400 bg-red-400/20"
                : "border-grid-border bg-grid-surface/50"
            }`}
            animate={phase.status === "running" ? pulseVariants.animate : {}}
          >
            {phase.status === "completed" ? (
              <CheckCircle className="w-4 h-4 text-green-400" />
            ) : phase.status === "running" ? (
              <RefreshCw className="w-4 h-4 text-[#00ffd0] animate-spin" />
            ) : phase.status === "error" ? (
              <XCircle className="w-4 h-4 text-red-400" />
            ) : (
              <CircleDot className="w-4 h-4 text-grid-muted" />
            )}

            {/* Pulse ring for running phase */}
            {phase.status === "running" && (
              <motion.div
                className="absolute inset-0 rounded-full border-2 border-[#00ffd0]"
                animate={{ scale: [1, 1.5], opacity: [0.5, 0] }}
                transition={{ duration: 1.5, repeat: Infinity }}
              />
            )}
          </motion.div>

          {/* Connector line */}
          {index < phases.length - 1 && (
            <div
              className={`w-8 h-0.5 mx-1 ${
                phase.status === "completed" ? "bg-green-400/50" : "bg-grid-border"
              }`}
            />
          )}
        </div>
      ))}
    </div>
  );
});

// Animated Progress Bar with gradient
const AnimatedProgressBar = memo(function AnimatedProgressBar({
  progress,
  label,
  color = "#00ffd0",
}: {
  progress: number;
  label: string;
  color?: string;
}) {
  return (
    <div className="space-y-2">
      <div className="flex items-center justify-between text-xs">
        <span className="text-grid-muted">{label}</span>
        <span className="font-mono text-grid-text">{progress}%</span>
      </div>
      <div className="h-2 bg-grid-surface rounded-full overflow-hidden">
        <motion.div
          className="h-full rounded-full relative overflow-hidden"
          style={{
            background: `linear-gradient(90deg, ${color}80, ${color})`,
          }}
          initial={{ width: 0 }}
          animate={{ width: `${progress}%` }}
          transition={{ duration: 0.5, ease: "easeOut" }}
        >
          {/* Shimmer effect */}
          <motion.div
            className="absolute inset-0"
            style={{
              background: `linear-gradient(90deg, transparent, rgba(255,255,255,0.3), transparent)`,
            }}
            animate={{ x: ["-100%", "100%"] }}
            transition={{ duration: 1.5, repeat: Infinity, ease: "linear" }}
          />
        </motion.div>
      </div>
    </div>
  );
});

// Metric Card with glow
const MetricCard = memo(function MetricCard({
  icon: Icon,
  label,
  value,
  subValue,
  color = "accent",
  trend,
}: {
  icon: React.ElementType;
  label: string;
  value: string | number;
  subValue?: string;
  color?: "accent" | "success" | "warning" | "danger";
  trend?: { value: number; positive: boolean };
}) {
  const colorConfig = {
    accent: { text: "text-[#00ffd0]", bg: "bg-[#00ffd0]/10", border: "border-[#00ffd0]/30", glow: "shadow-[0_0_20px_rgba(0,255,208,0.15)]" },
    success: { text: "text-green-400", bg: "bg-green-400/10", border: "border-green-400/30", glow: "shadow-[0_0_20px_rgba(74,222,128,0.15)]" },
    warning: { text: "text-yellow-400", bg: "bg-yellow-400/10", border: "border-yellow-400/30", glow: "shadow-[0_0_20px_rgba(250,204,21,0.15)]" },
    danger: { text: "text-red-400", bg: "bg-red-400/10", border: "border-red-400/30", glow: "shadow-[0_0_20px_rgba(248,113,113,0.15)]" },
  };
  const c = colorConfig[color];

  return (
    <motion.div
      variants={itemVariants}
      whileHover={{ scale: 1.02, y: -2 }}
      className={`relative p-4 rounded-xl bg-grid-surface/50 border ${c.border} ${c.glow} backdrop-blur-sm overflow-hidden`}
    >
      {/* Background gradient */}
      <div className={`absolute inset-0 ${c.bg} opacity-50`} />

      <div className="relative z-10">
        <div className="flex items-center justify-between mb-3">
          <div className={`p-2 rounded-lg ${c.bg} border ${c.border}`}>
            <Icon className={`w-5 h-5 ${c.text}`} />
          </div>
          {trend && (
            <div className={`flex items-center gap-1 text-xs font-mono ${trend.positive ? "text-green-400" : "text-red-400"}`}>
              <TrendingUp className={`w-3 h-3 ${!trend.positive ? "rotate-180" : ""}`} />
              {trend.value}%
            </div>
          )}
        </div>
        <div className={`text-2xl font-display font-bold ${c.text}`}>{value}</div>
        <div className="text-xs text-grid-muted font-medium mt-1">{label}</div>
        {subValue && <div className="text-xs text-grid-dim mt-0.5">{subValue}</div>}
      </div>
    </motion.div>
  );
});

// Discrepancy Card with panel styling
const DiscrepancyCard = memo(function DiscrepancyCard({
  discrepancy,
  isSelected,
  isExpanded,
  onClick,
  onToggleExpand,
}: {
  discrepancy: Discrepancy;
  isSelected: boolean;
  isExpanded: boolean;
  onClick: () => void;
  onToggleExpand: () => void;
}) {
  const severityConfig = {
    critical: { border: "border-l-red-500", glow: "hover:shadow-[0_0_15px_rgba(239,68,68,0.2)]" },
    major: { border: "border-l-orange-500", glow: "hover:shadow-[0_0_15px_rgba(249,115,22,0.2)]" },
    minor: { border: "border-l-yellow-500", glow: "hover:shadow-[0_0_15px_rgba(234,179,8,0.2)]" },
    warning: { border: "border-l-blue-500", glow: "hover:shadow-[0_0_15px_rgba(59,130,246,0.2)]" },
  };
  const sc = severityConfig[discrepancy.severity];

  return (
    <motion.div
      variants={cardVariants}
      layout
      onClick={onClick}
      className={`relative p-4 rounded-xl border-l-4 ${sc.border} ${sc.glow} transition-all cursor-pointer ${
        isSelected
          ? "bg-[#00ffd0]/10 border border-[#00ffd0]/40 shadow-[0_0_20px_rgba(0,255,208,0.15)]"
          : "bg-grid-surface/50 border border-grid-border/40 hover:border-grid-border"
      }`}
    >
      <div className="flex items-start justify-between mb-2">
        <div className="flex items-center gap-2 flex-wrap">
          <SeverityBadge severity={discrepancy.severity} />
          <TypeBadge type={discrepancy.type} />
        </div>
        <StatusBadge status={discrepancy.status} />
      </div>

      <p className="text-sm text-grid-text mb-3 leading-relaxed">{discrepancy.description}</p>

      {/* Expandable details */}
      <AnimatePresence>
        {isExpanded && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: "auto", opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.3 }}
            className="overflow-hidden"
          >
            {(discrepancy.modelValue || discrepancy.realValue) && (
              <div className="p-3 rounded-lg bg-grid-bg/50 mb-3 space-y-2">
                {discrepancy.modelValue && (
                  <div className="flex items-center gap-2">
                    <span className="text-xs text-grid-muted w-16">模型值:</span>
                    <span className="text-sm font-mono text-orange-400">{discrepancy.modelValue}</span>
                  </div>
                )}
                {discrepancy.realValue && (
                  <div className="flex items-center gap-2">
                    <span className="text-xs text-grid-muted w-16">实际值:</span>
                    <span className="text-sm font-mono text-green-400">{discrepancy.realValue}</span>
                  </div>
                )}
              </div>
            )}

            {discrepancy.suggestedFix && (
              <div className="p-3 rounded-lg bg-green-500/10 border border-green-500/30 mb-3">
                <div className="text-xs font-semibold text-green-400 mb-1 flex items-center gap-1">
                  <Wrench className="w-3 h-3" />
                  建议修复
                </div>
                <p className="text-xs text-green-300">{discrepancy.suggestedFix}</p>
              </div>
            )}

            <div className="flex flex-wrap gap-2">
              {discrepancy.affectedEntities.map((entity) => (
                <span
                  key={entity}
                  className="px-2 py-1 text-xs font-mono rounded bg-grid-surface border border-grid-border/50 text-grid-text"
                >
                  {entity}
                </span>
              ))}
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      <div className="flex items-center justify-between text-xs text-grid-muted mt-3 pt-3 border-t border-grid-border/30">
        <span className="flex items-center gap-1">
          <Clock className="w-3 h-3" />
          {new Date(discrepancy.detectedAt).toLocaleString()}
        </span>
        <button
          onClick={(e) => {
            e.stopPropagation();
            onToggleExpand();
          }}
          className="flex items-center gap-1 text-[#00ffd0] hover:text-[#00ffd0]/80 transition-colors"
        >
          {isExpanded ? "收起" : "展开"}
          <motion.span animate={{ rotate: isExpanded ? 180 : 0 }}>
            <ChevronDown className="w-3 h-3" />
          </motion.span>
        </button>
      </div>
    </motion.div>
  );
});

// ============================================
// Topology Overlay Visualization
// ============================================

interface TopologyNode {
  id: string;
  label: string;
  x: number;
  y: number;
  type: "substation" | "bus" | "breaker" | "transformer" | "line";
  hasIssue?: boolean;
  severity?: SeverityLevel;
}

interface TopologyEdge {
  source: string;
  target: string;
  hasIssue?: boolean;
}

const mockTopologyNodes: TopologyNode[] = [
  { id: "SUB-EAST", label: "东风变", x: 80, y: 100, type: "substation" },
  { id: "SUB-WEST", label: "西风变", x: 350, y: 100, type: "substation" },
  { id: "SUB-NORTH", label: "北风变", x: 215, y: 40, type: "substation" },
  { id: "BUS-220-A", label: "220kV-A母", x: 80, y: 180, type: "bus", hasIssue: true, severity: "critical" },
  { id: "BUS-110-I", label: "110kV-I母", x: 350, y: 180, type: "bus" },
  { id: "BUS-110-II", label: "110kV-II母", x: 420, y: 220, type: "bus", hasIssue: true, severity: "minor" },
  { id: "CB-220-01", label: "CB-01", x: 150, y: 180, type: "breaker", hasIssue: true, severity: "critical" },
  { id: "TRANS-T2", label: "T2主变", x: 215, y: 140, type: "transformer", hasIssue: true, severity: "minor" },
  { id: "BS-110-02", label: "BS-02", x: 385, y: 200, type: "breaker", hasIssue: true, severity: "minor" },
  { id: "L-110-05", label: "L-05线", x: 280, y: 70, type: "line", hasIssue: true, severity: "major" },
];

const mockTopologyEdges: TopologyEdge[] = [
  { source: "SUB-EAST", target: "BUS-220-A" },
  { source: "BUS-220-A", target: "CB-220-01" },
  { source: "CB-220-01", target: "TRANS-T2" },
  { source: "TRANS-T2", target: "SUB-NORTH" },
  { source: "SUB-NORTH", target: "L-110-05", hasIssue: true },
  { source: "L-110-05", target: "SUB-WEST", hasIssue: true },
  { source: "SUB-WEST", target: "BUS-110-I" },
  { source: "BUS-110-I", target: "BS-110-02" },
  { source: "BS-110-02", target: "BUS-110-II" },
];

const TopologyOverlay = memo(function TopologyOverlay({
  discrepancies,
  onNodeClick,
}: {
  discrepancies: Discrepancy[];
  onNodeClick: (entityIds: string[]) => void;
}) {
  const [hoveredNode, setHoveredNode] = useState<string | null>(null);

  const getNodeColor = useCallback((node: TopologyNode) => {
    if (!node.hasIssue) return "#00ffd0";
    switch (node.severity) {
      case "critical": return "#ef4444";
      case "major": return "#f97316";
      case "minor": return "#eab308";
      case "warning": return "#3b82f6";
      default: return "#00ffd0";
    }
  }, []);

  const getNodeShape = useCallback((type: TopologyNode["type"]) => {
    switch (type) {
      case "substation": return { shape: "rect", w: 60, h: 30 };
      case "bus": return { shape: "rect", w: 50, h: 12 };
      case "breaker": return { shape: "circle", r: 12 };
      case "transformer": return { shape: "polygon", points: "0,-18 15,12 -15,12" };
      case "line": return { shape: "rect", w: 40, h: 10 };
      default: return { shape: "circle", r: 10 };
    }
  }, []);

  const handleNodeClick = useCallback((node: TopologyNode) => {
    if (node.hasIssue) {
      const relatedDiscrepancies = discrepancies.filter((d) =>
        d.affectedEntities.includes(node.id)
      );
      if (relatedDiscrepancies.length > 0) {
        onNodeClick(relatedDiscrepancies[0].affectedEntities);
      }
    }
  }, [discrepancies, onNodeClick]);

  return (
    <motion.div
      variants={itemVariants}
      className="relative p-5 rounded-xl bg-grid-surface/50 border border-[#00ffd0]/20 backdrop-blur-sm overflow-hidden"
    >
      {/* Background grid effect */}
      <div className="absolute inset-0 opacity-20">
        <AnimatedGrid opacity={0.05} color="rgba(0, 255, 208, VAR)" />
      </div>

      <div className="relative z-10">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-sm font-semibold text-grid-text flex items-center gap-2">
            <MapPin className="w-4 h-4 text-[#00ffd0]" />
            拓扑差异分布
          </h3>
          <div className="flex items-center gap-4 text-xs text-grid-muted">
            {[
              { label: "严重", color: "bg-red-500" },
              { label: "重要", color: "bg-orange-500" },
              { label: "一般", color: "bg-yellow-500" },
              { label: "正常", color: "bg-[#00ffd0]" },
            ].map((item) => (
              <span key={item.label} className="flex items-center gap-1">
                <span className={`w-3 h-3 rounded-full ${item.color}`} />
                {item.label}
              </span>
            ))}
          </div>
        </div>

        <svg viewBox="0 0 500 260" className="w-full h-[240px] bg-grid-bg/30 rounded-lg">
          <defs>
            <filter id="issueGlow" x="-50%" y="-50%" width="200%" height="200%">
              <feGaussianBlur stdDeviation="4" result="blur" />
              <feMerge>
                <feMergeNode in="blur" />
                <feMergeNode in="SourceGraphic" />
              </feMerge>
            </filter>
            <filter id="nodeGlow" x="-50%" y="-50%" width="200%" height="200%">
              <feGaussianBlur stdDeviation="2" result="blur" />
              <feMerge>
                <feMergeNode in="blur" />
                <feMergeNode in="SourceGraphic" />
              </feMerge>
            </filter>
            <marker id="arrowConsistency" markerWidth="8" markerHeight="6" refX="8" refY="3" orient="auto">
              <polygon points="0 0, 8 3, 0 6" fill="rgba(0, 255, 208, 0.5)" />
            </marker>
          </defs>

          {/* Grid lines */}
          <g opacity={0.1}>
            {Array.from({ length: 10 }, (_, i) => (
              <line key={`h${i}`} x1={0} y1={i * 30} x2={500} y2={i * 30} stroke="#00ffd0" strokeWidth={0.5} />
            ))}
            {Array.from({ length: 17 }, (_, i) => (
              <line key={`v${i}`} x1={i * 30} y1={0} x2={i * 30} y2={260} stroke="#00ffd0" strokeWidth={0.5} />
            ))}
          </g>

          {/* Edges */}
          {mockTopologyEdges.map((edge, idx) => {
            const source = mockTopologyNodes.find((n) => n.id === edge.source);
            const target = mockTopologyNodes.find((n) => n.id === edge.target);
            if (!source || !target) return null;
            return (
              <motion.line
                key={idx}
                x1={source.x}
                y1={source.y}
                x2={target.x}
                y2={target.y}
                stroke={edge.hasIssue ? "#f97316" : "rgba(0, 255, 208, 0.4)"}
                strokeWidth={edge.hasIssue ? 2 : 1}
                strokeDasharray={edge.hasIssue ? "6 3" : "none"}
                markerEnd="url(#arrowConsistency)"
                initial={{ pathLength: 0 }}
                animate={{ pathLength: 1 }}
                transition={{ duration: 1, delay: idx * 0.1 }}
              />
            );
          })}

          {/* Nodes */}
          {mockTopologyNodes.map((node, idx) => {
            const shape = getNodeShape(node.type);
            const color = getNodeColor(node);
            const isHovered = hoveredNode === node.id;
            const filter = node.hasIssue ? "url(#issueGlow)" : "url(#nodeGlow)";

            return (
              <motion.g
                key={node.id}
                transform={`translate(${node.x}, ${node.y})`}
                onClick={() => handleNodeClick(node)}
                onMouseEnter={() => setHoveredNode(node.id)}
                onMouseLeave={() => setHoveredNode(null)}
                className={node.hasIssue ? "cursor-pointer" : ""}
                initial={{ scale: 0, opacity: 0 }}
                animate={{ scale: isHovered ? 1.1 : 1, opacity: 1 }}
                transition={{ type: "spring", stiffness: 300, delay: idx * 0.05 }}
              >
                {shape.shape === "rect" && (
                  <rect
                    x={-(shape.w || 40) / 2}
                    y={-(shape.h || 20) / 2}
                    width={shape.w || 40}
                    height={shape.h || 20}
                    fill={`${color}20`}
                    stroke={color}
                    strokeWidth={node.hasIssue ? 2 : 1}
                    rx={4}
                    filter={filter}
                  />
                )}
                {shape.shape === "circle" && (
                  <circle
                    r={shape.r || 10}
                    fill={`${color}20`}
                    stroke={color}
                    strokeWidth={node.hasIssue ? 2 : 1}
                    filter={filter}
                  />
                )}
                {shape.shape === "polygon" && (
                  <polygon
                    points={shape.points}
                    fill={`${color}20`}
                    stroke={color}
                    strokeWidth={node.hasIssue ? 2 : 1}
                    filter={filter}
                  />
                )}
                <text
                  y={node.type === "transformer" ? 28 : (shape.h || 24) / 2 + 14}
                  textAnchor="middle"
                  fontSize={9}
                  fill="rgba(200, 210, 220, 0.9)"
                  fontFamily="'JetBrains Mono', monospace"
                >
                  {node.label}
                </text>
                {node.hasIssue && (
                  <motion.circle
                    cx={(shape.w || 20) / 2 - 2}
                    cy={-(shape.h || 20) / 2 + 2}
                    r={5}
                    fill={color}
                    stroke="#0a0f18"
                    strokeWidth={1}
                    animate={{ opacity: [1, 0.4, 1], scale: [1, 1.2, 1] }}
                    transition={{ duration: 1.5, repeat: Infinity }}
                  />
                )}
              </motion.g>
            );
          })}

          {/* Hovered tooltip */}
          <AnimatePresence>
            {hoveredNode && (() => {
              const node = mockTopologyNodes.find((n) => n.id === hoveredNode);
              if (!node || !node.hasIssue) return null;
              return (
                <motion.g
                  key="tooltip"
                  transform={`translate(${Math.min(node.x + 40, 420)}, ${Math.max(node.y - 30, 20)})`}
                  initial={{ opacity: 0, scale: 0.8 }}
                  animate={{ opacity: 1, scale: 1 }}
                  exit={{ opacity: 0, scale: 0.8 }}
                >
                  <rect x={0} y={0} width={85} height={32} fill="rgba(10, 15, 24, 0.95)" stroke="rgba(0, 255, 208, 0.5)" rx={4} />
                  <text x={8} y={13} fontSize={8} fill="#9ca3af">
                    {node.severity === "critical" ? "严重问题" : node.severity === "major" ? "重要问题" : node.severity === "minor" ? "一般问题" : "提示"}
                  </text>
                  <text x={8} y={25} fontSize={9} fill="#00ffd0" fontWeight="bold">
                    点击查看详情
                  </text>
                </motion.g>
              );
            })()}
          </AnimatePresence>
        </svg>
      </div>
    </motion.div>
  );
});

// ============================================
// Main Component
// ============================================

export const ConsistencyChecker = () => {
  const { t } = useTranslation("consistency");
  const { isMobile, isTablet } = useMobile();

  // State
  const [discrepancies, setDiscrepancies] = useState<Discrepancy[]>([]);
  const [checkResults, setCheckResults] = useState<CheckResult[]>([]);
  const [selectedDiscrepancy, setSelectedDiscrepancy] = useState<Discrepancy | null>(null);
  const [expandedIds, setExpandedIds] = useState<Set<string>>(new Set());
  const [isChecking, setIsChecking] = useState(false);
  const [checkProgress, setCheckProgress] = useState(0);
  const [checkPhases, setCheckPhases] = useState<CheckPhase[]>([
    { id: "topology", name: "拓扑校验", status: "pending", progress: 0 },
    { id: "state", name: "状态校验", status: "pending", progress: 0 },
    { id: "entity", name: "实体校验", status: "pending", progress: 0 },
    { id: "relation", name: "关系校验", status: "pending", progress: 0 },
  ]);
  const [activeTab, setActiveTab] = useState<"discrepancies" | "topology" | "history" | "report">("discrepancies");
  const [severityFilter, setSeverityFilter] = useState<SeverityLevel | "all">("all");
  const [typeFilter, setTypeFilter] = useState<DiscrepancyType | "all">("all");
  const [statusFilter, setStatusFilter] = useState<Discrepancy["status"] | "all">("all");
  const [selectedForBatch, setSelectedForBatch] = useState<Set<string>>(new Set());

  // Initialize data
  useEffect(() => {
    setDiscrepancies(generateMockDiscrepancies());
    setCheckResults(generateMockCheckResults());
  }, []);

  // Latest check result
  const latestResult = checkResults[0];

  // Filtered discrepancies
  const filteredDiscrepancies = useMemo(() => {
    return discrepancies.filter((d) => {
      const matchesSeverity = severityFilter === "all" || d.severity === severityFilter;
      const matchesType = typeFilter === "all" || d.type === typeFilter;
      const matchesStatus = statusFilter === "all" || d.status === statusFilter;
      return matchesSeverity && matchesType && matchesStatus;
    });
  }, [discrepancies, severityFilter, typeFilter, statusFilter]);

  // Summary statistics
  const summary = useMemo(() => ({
    total: discrepancies.length,
    critical: discrepancies.filter((d) => d.severity === "critical").length,
    major: discrepancies.filter((d) => d.severity === "major").length,
    open: discrepancies.filter((d) => d.status === "open").length,
    resolved: discrepancies.filter((d) => d.status === "resolved").length,
  }), [discrepancies]);

  // Toggle expand
  const toggleExpand = useCallback((id: string) => {
    setExpandedIds((prev) => {
      const next = new Set(prev);
      if (next.has(id)) {
        next.delete(id);
      } else {
        next.add(id);
      }
      return next;
    });
  }, []);

  // Run consistency check with animated phases
  const runCheck = useCallback(() => {
    setIsChecking(true);
    setCheckProgress(0);
    setCheckPhases([
      { id: "topology", name: "拓扑校验", status: "pending", progress: 0 },
      { id: "state", name: "状态校验", status: "pending", progress: 0 },
      { id: "entity", name: "实体校验", status: "pending", progress: 0 },
      { id: "relation", name: "关系校验", status: "pending", progress: 0 },
    ]);

    const phaseIds = ["topology", "state", "entity", "relation"];
    let currentPhaseIndex = 0;

    const runPhase = () => {
      if (currentPhaseIndex >= phaseIds.length) {
        // All phases complete
        setIsChecking(false);
        const newResult: CheckResult = {
          id: `CHK-${String(checkResults.length + 1).padStart(3, "0")}`,
          timestamp: new Date().toISOString(),
          isConsistent: Math.random() > 0.7,
          totalChecked: 1256 + Math.floor(Math.random() * 10),
          discrepancyCount: Math.floor(Math.random() * 8),
          confidence: 0.9 + Math.random() * 0.08,
          duration: 10 + Math.random() * 5,
          categories: {
            topology: { checked: 328, issues: Math.floor(Math.random() * 3) },
            state: { checked: 456, issues: Math.floor(Math.random() * 4) },
            entities: { checked: 312, issues: Math.floor(Math.random() * 2) },
            relations: { checked: 160, issues: Math.floor(Math.random() * 2) },
          },
        };
        setCheckResults((prev) => [newResult, ...prev]);
        return;
      }

      const phaseId = phaseIds[currentPhaseIndex];

      // Start current phase
      setCheckPhases((prev) =>
        prev.map((p) =>
          p.id === phaseId ? { ...p, status: "running", progress: 0 } : p
        )
      );

      // Animate progress
      let progress = 0;
      const progressInterval = setInterval(() => {
        progress += Math.random() * 15 + 5;
        if (progress >= 100) {
          progress = 100;
          clearInterval(progressInterval);

          // Complete current phase
          setCheckPhases((prev) =>
            prev.map((p) =>
              p.id === phaseId ? { ...p, status: "completed", progress: 100 } : p
            )
          );

          setCheckProgress(((currentPhaseIndex + 1) / phaseIds.length) * 100);
          currentPhaseIndex++;

          setTimeout(runPhase, 300);
        } else {
          setCheckPhases((prev) =>
            prev.map((p) => (p.id === phaseId ? { ...p, progress } : p))
          );
          setCheckProgress(
            ((currentPhaseIndex + progress / 100) / phaseIds.length) * 100
          );
        }
      }, 100);
    };

    runPhase();
  }, [checkResults.length]);

  // Update discrepancy status
  const updateStatus = useCallback((id: string, status: Discrepancy["status"]) => {
    setDiscrepancies((prev) =>
      prev.map((d) => (d.id === id ? { ...d, status } : d))
    );
    if (selectedDiscrepancy?.id === id) {
      setSelectedDiscrepancy((prev) => (prev ? { ...prev, status } : null));
    }
  }, [selectedDiscrepancy?.id]);

  // Batch status update
  const batchUpdateStatus = useCallback((status: Discrepancy["status"]) => {
    setDiscrepancies((prev) =>
      prev.map((d) => (selectedForBatch.has(d.id) ? { ...d, status } : d))
    );
    setSelectedForBatch(new Set());
  }, [selectedForBatch]);

  // Toggle batch selection
  const toggleBatchSelect = useCallback((id: string) => {
    setSelectedForBatch((prev) => {
      const next = new Set(prev);
      if (next.has(id)) {
        next.delete(id);
      } else {
        next.add(id);
      }
      return next;
    });
  }, []);

  // Handle topology node click
  const handleTopologyNodeClick = useCallback((entityIds: string[]) => {
    const relatedDiscrepancy = discrepancies.find((d) =>
      d.affectedEntities.some((e) => entityIds.includes(e))
    );
    if (relatedDiscrepancy) {
      setSelectedDiscrepancy(relatedDiscrepancy);
      setActiveTab("discrepancies");
    }
  }, [discrepancies]);

  // Export handlers
  const handleExportJSON = useCallback(() => {
    const report = {
      generatedAt: new Date().toISOString(),
      summary: {
        totalDiscrepancies: discrepancies.length,
        bySeverity: {
          critical: discrepancies.filter((d) => d.severity === "critical").length,
          major: discrepancies.filter((d) => d.severity === "major").length,
          minor: discrepancies.filter((d) => d.severity === "minor").length,
          warning: discrepancies.filter((d) => d.severity === "warning").length,
        },
        byStatus: {
          open: discrepancies.filter((d) => d.status === "open").length,
          acknowledged: discrepancies.filter((d) => d.status === "acknowledged").length,
          resolved: discrepancies.filter((d) => d.status === "resolved").length,
          ignored: discrepancies.filter((d) => d.status === "ignored").length,
        },
      },
      latestCheck: latestResult,
      discrepancies,
      checkHistory: checkResults,
    };

    const blob = new Blob([JSON.stringify(report, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `consistency-report-${new Date().toISOString().split("T")[0]}.json`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  }, [discrepancies, latestResult, checkResults]);

  const handleExportCSV = useCallback(() => {
    const headers = ["ID", "类型", "严重度", "状态", "描述", "受影响实体", "模型值", "实际值", "建议修复", "检测时间"];
    const rows = discrepancies.map((d) => [
      d.id,
      d.type,
      d.severity,
      d.status,
      `"${d.description.replace(/"/g, '""')}"`,
      `"${d.affectedEntities.join(", ")}"`,
      d.modelValue || "",
      d.realValue || "",
      d.suggestedFix ? `"${d.suggestedFix.replace(/"/g, '""')}"` : "",
      d.detectedAt,
    ]);

    const csv = [headers.join(","), ...rows.map((r) => r.join(","))].join("\n");
    const blob = new Blob(["\uFEFF" + csv], { type: "text/csv;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `consistency-discrepancies-${new Date().toISOString().split("T")[0]}.csv`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  }, [discrepancies]);

  return (
    <div className="relative min-h-screen p-6 space-y-6">
      {/* Background Effects */}
      <div className="fixed inset-0 pointer-events-none">
        <AnimatedGrid opacity={0.02} color="rgba(0, 255, 208, VAR)" />
        <div className="absolute inset-0 bg-gradient-to-br from-[#00ffd0]/5 via-transparent to-transparent" />
      </div>

      <div className="relative z-10">
        {/* Header */}
        <motion.div initial={{ opacity: 0, y: -20 }} animate={{ opacity: 1, y: 0 }}>
          <PageHeader
            icon={<GitCompare className="w-6 h-6" />}
            title={t("title")}
            subtitle={t("subtitle")}
            platform="gmcp"
            actions={
              <div className="flex items-center gap-3">
                {latestResult && (
                  <div className="flex items-center gap-2 text-xs text-grid-muted">
                    <Clock className="w-4 h-4" />
                    {t("lastCheck")}: {new Date(latestResult.timestamp).toLocaleTimeString()}
                  </div>
                )}
                <motion.button
                  onClick={runCheck}
                  disabled={isChecking}
                  whileHover={{ scale: 1.02 }}
                  whileTap={{ scale: 0.98 }}
                  className={`relative flex items-center gap-2 px-4 py-2 rounded-lg font-medium transition-all ${
                    isChecking
                      ? "bg-[#00ffd0]/20 text-[#00ffd0] cursor-not-allowed"
                      : "bg-[#00ffd0] text-grid-bg hover:bg-[#00ffd0]/90 shadow-[0_0_20px_rgba(0,255,208,0.3)]"
                  }`}
                >
                  {isChecking ? (
                    <>
                      <RefreshCw className="w-4 h-4 animate-spin" />
                      {t("checking")}
                    </>
                  ) : (
                    <>
                      <FileSearch className="w-4 h-4" />
                      {t("runCheck")}
                    </>
                  )}
                </motion.button>
              </div>
            }
          />
        </motion.div>

        {/* Check Progress */}
        <AnimatePresence>
          {isChecking && (
            <motion.div
              initial={{ opacity: 0, height: 0 }}
              animate={{ opacity: 1, height: "auto" }}
              exit={{ opacity: 0, height: 0 }}
              className="overflow-hidden"
            >
              <div className="p-5 rounded-xl bg-grid-surface/50 border border-[#00ffd0]/30 backdrop-blur-sm">
                <div className="flex items-center justify-between mb-4">
                  <h3 className="text-sm font-semibold text-grid-text flex items-center gap-2">
                    <RefreshCw className="w-4 h-4 text-[#00ffd0] animate-spin" />
                    一致性校验进行中...
                  </h3>
                  <PhaseIndicator phases={checkPhases} />
                </div>

                <AnimatedProgressBar
                  progress={Math.round(checkProgress)}
                  label="总体进度"
                  color="#00ffd0"
                />

                <div className="grid grid-cols-4 gap-3 mt-4">
                  {checkPhases.map((phase) => (
                    <div
                      key={phase.id}
                      className={`p-3 rounded-lg ${
                        phase.status === "completed"
                          ? "bg-green-500/10 border border-green-500/30"
                          : phase.status === "running"
                          ? "bg-[#00ffd0]/10 border border-[#00ffd0]/30"
                          : "bg-grid-bg/50 border border-grid-border/30"
                      }`}
                    >
                      <div className="flex items-center gap-2 mb-2">
                        {phase.status === "completed" ? (
                          <AnimatedCheckmark size={16} />
                        ) : phase.status === "running" ? (
                          <motion.div animate={{ rotate: 360 }} transition={{ duration: 1, repeat: Infinity, ease: "linear" }}>
                            <RefreshCw className="w-4 h-4 text-[#00ffd0]" />
                          </motion.div>
                        ) : (
                          <CircleDot className="w-4 h-4 text-grid-muted" />
                        )}
                        <span className="text-xs font-medium text-grid-text">{phase.name}</span>
                      </div>
                      <div className="h-1 bg-grid-border/30 rounded-full overflow-hidden">
                        <motion.div
                          className={`h-full rounded-full ${
                            phase.status === "completed" ? "bg-green-400" : "bg-[#00ffd0]"
                          }`}
                          initial={{ width: 0 }}
                          animate={{ width: `${phase.progress}%` }}
                        />
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </motion.div>
          )}
        </AnimatePresence>

        {/* Summary Metrics */}
        <motion.div
          variants={containerVariants}
          initial="hidden"
          animate="visible"
          className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-6 gap-4"
        >
          <MetricCard
            icon={latestResult?.isConsistent ? CheckCircle : XCircle}
            label="一致性状态"
            value={latestResult?.isConsistent ? "一致" : "不一致"}
            color={latestResult?.isConsistent ? "success" : "danger"}
          />
          <MetricCard
            icon={AlertTriangle}
            label="差异总数"
            value={summary.total}
            subValue={`${summary.open} 个待处理`}
            color={summary.critical > 0 ? "danger" : summary.major > 0 ? "warning" : "success"}
          />
          <MetricCard
            icon={XCircle}
            label="严重问题"
            value={summary.critical}
            color={summary.critical > 0 ? "danger" : "success"}
          />
          <MetricCard
            icon={Activity}
            label="重要问题"
            value={summary.major}
            color={summary.major > 0 ? "warning" : "success"}
          />
          <MetricCard
            icon={Target}
            label="置信度"
            value={`${((latestResult?.confidence || 0) * 100).toFixed(1)}%`}
            color="accent"
          />
          <MetricCard
            icon={BarChart3}
            label="已检查项"
            value={latestResult?.totalChecked || 0}
            subValue={`${latestResult?.duration?.toFixed(1) || 0}s`}
            color="accent"
          />
        </motion.div>

        {/* Tab Navigation */}
        <div className={`flex items-center gap-2 p-1.5 bg-grid-surface/50 rounded-xl border border-grid-border/40 backdrop-blur-sm ${isMobile ? 'overflow-x-auto scrollbar-hide -mx-3 px-3' : ''}`}>
          {[
            { id: "discrepancies", label: isMobile ? "差异" : "差异列表", icon: AlertTriangle },
            { id: "topology", label: isMobile ? "拓扑" : "拓扑分布", icon: MapPin },
            { id: "history", label: isMobile ? "历史" : "校验历史", icon: Clock },
            { id: "report", label: isMobile ? "报告" : "分析报告", icon: BarChart3 },
          ].map((tab) => (
            <motion.button
              key={tab.id}
              onClick={() => setActiveTab(tab.id as typeof activeTab)}
              whileTap={{ scale: 0.98 }}
              className={`flex items-center gap-1.5 ${isMobile ? 'px-3 py-1.5 text-xs' : 'px-4 py-2 text-sm'} rounded-lg font-medium transition-all flex-shrink-0 ${
                activeTab === tab.id
                  ? "bg-[#00ffd0]/20 text-[#00ffd0] border border-[#00ffd0]/30 shadow-[0_0_15px_rgba(0,255,208,0.15)]"
                  : "text-grid-muted hover:text-grid-text hover:bg-grid-panel/50"
              }`}
            >
              <tab.icon className={isMobile ? "w-3.5 h-3.5" : "w-4 h-4"} />
              {tab.label}
            </motion.button>
          ))}
        </div>

        {/* Main Content */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Left Panel */}
          <div className="lg:col-span-2 space-y-4">
            <AnimatePresence mode="wait">
              {activeTab === "discrepancies" && (
                <motion.div
                  key="discrepancies"
                  initial={{ opacity: 0, x: -20 }}
                  animate={{ opacity: 1, x: 0 }}
                  exit={{ opacity: 0, x: 20 }}
                  className="space-y-4"
                >
                  {/* Filters */}
                  <div className="flex items-center gap-3 flex-wrap">
                    <div className="flex items-center gap-2">
                      <Filter className="w-4 h-4 text-grid-muted" />
                      <select
                        value={severityFilter}
                        onChange={(e) => setSeverityFilter(e.target.value as SeverityLevel | "all")}
                        className="px-3 py-1.5 text-sm rounded-lg bg-grid-surface border border-grid-border/50 text-grid-text focus:border-[#00ffd0]/50 focus:outline-none"
                      >
                        <option value="all">全部严重度</option>
                        <option value="critical">严重</option>
                        <option value="major">重要</option>
                        <option value="minor">一般</option>
                        <option value="warning">提示</option>
                      </select>
                    </div>
                    <select
                      value={typeFilter}
                      onChange={(e) => setTypeFilter(e.target.value as DiscrepancyType | "all")}
                      className="px-3 py-1.5 text-sm rounded-lg bg-grid-surface border border-grid-border/50 text-grid-text focus:border-[#00ffd0]/50 focus:outline-none"
                    >
                      <option value="all">全部类型</option>
                      <option value="topology_mismatch">拓扑不一致</option>
                      <option value="state_mismatch">状态不一致</option>
                      <option value="missing_entity">缺失实体</option>
                      <option value="orphan_relation">孤立关系</option>
                    </select>
                    <select
                      value={statusFilter}
                      onChange={(e) => setStatusFilter(e.target.value as Discrepancy["status"] | "all")}
                      className="px-3 py-1.5 text-sm rounded-lg bg-grid-surface border border-grid-border/50 text-grid-text focus:border-[#00ffd0]/50 focus:outline-none"
                    >
                      <option value="all">全部状态</option>
                      <option value="open">待处理</option>
                      <option value="acknowledged">已确认</option>
                      <option value="resolved">已解决</option>
                      <option value="ignored">已忽略</option>
                    </select>

                    {/* Batch Actions */}
                    {selectedForBatch.size > 0 && (
                      <motion.div
                        initial={{ opacity: 0, scale: 0.9 }}
                        animate={{ opacity: 1, scale: 1 }}
                        className="flex items-center gap-2 ml-auto"
                      >
                        <span className="text-xs text-grid-muted">
                          已选择 {selectedForBatch.size} 项
                        </span>
                        <motion.button
                          whileHover={{ scale: 1.05 }}
                          whileTap={{ scale: 0.95 }}
                          onClick={() => batchUpdateStatus("resolved")}
                          className="px-3 py-1.5 text-xs rounded-lg bg-green-500/20 text-green-400 border border-green-500/30 hover:bg-green-500/30"
                        >
                          批量解决
                        </motion.button>
                        <motion.button
                          whileHover={{ scale: 1.05 }}
                          whileTap={{ scale: 0.95 }}
                          onClick={() => batchUpdateStatus("ignored")}
                          className="px-3 py-1.5 text-xs rounded-lg bg-gray-500/20 text-gray-400 border border-gray-500/30 hover:bg-gray-500/30"
                        >
                          批量忽略
                        </motion.button>
                        <button
                          onClick={() => setSelectedForBatch(new Set())}
                          className="px-2 py-1.5 text-xs text-grid-muted hover:text-grid-text"
                        >
                          取消
                        </button>
                      </motion.div>
                    )}
                  </div>

                  {/* Discrepancy List */}
                  <motion.div variants={containerVariants} initial="hidden" animate="visible" className="space-y-3">
                    {filteredDiscrepancies.map((d) => (
                      <div key={d.id} className="flex items-start gap-2">
                        <input
                          type="checkbox"
                          checked={selectedForBatch.has(d.id)}
                          onChange={() => toggleBatchSelect(d.id)}
                          className="mt-5 w-4 h-4 rounded border-grid-border bg-grid-surface text-[#00ffd0] focus:ring-[#00ffd0]/50"
                        />
                        <div className="flex-1">
                          <DiscrepancyCard
                            discrepancy={d}
                            isSelected={selectedDiscrepancy?.id === d.id}
                            isExpanded={expandedIds.has(d.id)}
                            onClick={() => setSelectedDiscrepancy(d)}
                            onToggleExpand={() => toggleExpand(d.id)}
                          />
                        </div>
                      </div>
                    ))}

                    {filteredDiscrepancies.length === 0 && (
                      <motion.div
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        className="p-12 rounded-xl bg-grid-surface/50 border border-grid-border/40 text-center"
                      >
                        <CheckCircle className="w-12 h-12 text-green-400 mx-auto mb-4" />
                        <p className="text-grid-muted">没有找到匹配的差异记录</p>
                      </motion.div>
                    )}
                  </motion.div>
                </motion.div>
              )}

              {activeTab === "topology" && (
                <motion.div
                  key="topology"
                  initial={{ opacity: 0, x: -20 }}
                  animate={{ opacity: 1, x: 0 }}
                  exit={{ opacity: 0, x: 20 }}
                >
                  <TopologyOverlay
                    discrepancies={discrepancies}
                    onNodeClick={handleTopologyNodeClick}
                  />
                </motion.div>
              )}

              {activeTab === "history" && (
                <motion.div
                  key="history"
                  initial={{ opacity: 0, x: -20 }}
                  animate={{ opacity: 1, x: 0 }}
                  exit={{ opacity: 0, x: 20 }}
                  className="p-5 rounded-xl bg-grid-surface/50 border border-[#00ffd0]/20 backdrop-blur-sm"
                >
                  <h3 className="text-sm font-semibold text-grid-text mb-4 flex items-center gap-2">
                    <Clock className="w-4 h-4 text-[#00ffd0]" />
                    校验历史记录
                  </h3>
                  <motion.div variants={containerVariants} initial="hidden" animate="visible" className="space-y-3">
                    {checkResults.map((result, idx) => (
                      <motion.div
                        key={result.id}
                        variants={itemVariants}
                        className="p-4 rounded-xl bg-grid-bg/50 border border-grid-border/40 hover:border-[#00ffd0]/30 transition-all"
                      >
                        <div className="flex items-center justify-between mb-3">
                          <div className="flex items-center gap-3">
                            {result.isConsistent ? (
                              <motion.div
                                initial={{ scale: 0 }}
                                animate={{ scale: 1 }}
                                transition={{ delay: idx * 0.1 }}
                              >
                                <CheckCircle className="w-5 h-5 text-green-400" />
                              </motion.div>
                            ) : (
                              <XCircle className="w-5 h-5 text-red-400" />
                            )}
                            <span className="text-sm font-medium text-grid-text">
                              {result.isConsistent ? "校验通过" : "发现差异"}
                            </span>
                            <span className="text-xs text-grid-muted">
                              {result.discrepancyCount} 个问题
                            </span>
                          </div>
                          <span className="text-xs text-grid-muted">
                            {new Date(result.timestamp).toLocaleString()}
                          </span>
                        </div>

                        <div className="grid grid-cols-4 gap-3">
                          {Object.entries(result.categories).map(([key, val]) => (
                            <div key={key} className="p-2 rounded bg-grid-surface/50">
                              <div className="text-xs text-grid-dim capitalize">{key}</div>
                              <div className="flex items-baseline gap-1">
                                <span className="text-sm font-mono text-grid-text">{val.checked}</span>
                                {val.issues > 0 && (
                                  <span className="text-xs text-red-400">({val.issues})</span>
                                )}
                              </div>
                            </div>
                          ))}
                        </div>

                        <div className="flex items-center justify-between mt-3 pt-3 border-t border-grid-border/30 text-xs text-grid-muted">
                          <span>置信度: {(result.confidence * 100).toFixed(1)}%</span>
                          <span>耗时: {result.duration.toFixed(1)}s</span>
                        </div>
                      </motion.div>
                    ))}
                  </motion.div>
                </motion.div>
              )}

              {activeTab === "report" && (
                <motion.div
                  key="report"
                  initial={{ opacity: 0, x: -20 }}
                  animate={{ opacity: 1, x: 0 }}
                  exit={{ opacity: 0, x: 20 }}
                  className="p-5 rounded-xl bg-grid-surface/50 border border-[#00ffd0]/20 backdrop-blur-sm"
                >
                  <div className="flex items-center justify-between mb-4">
                    <h3 className="text-sm font-semibold text-grid-text flex items-center gap-2">
                      <BarChart3 className="w-4 h-4 text-[#00ffd0]" />
                      一致性分析报告
                    </h3>
                    <div className="flex items-center gap-2">
                      <motion.button
                        whileHover={{ scale: 1.05, boxShadow: "0 0 15px rgba(0,255,208,0.3)" }}
                        whileTap={{ scale: 0.95 }}
                        onClick={handleExportJSON}
                        className="flex items-center gap-1 px-3 py-1.5 text-xs rounded-lg bg-[#00ffd0]/10 text-[#00ffd0] border border-[#00ffd0]/30 hover:bg-[#00ffd0]/20"
                      >
                        <Download className="w-3 h-3" />
                        JSON
                      </motion.button>
                      <motion.button
                        whileHover={{ scale: 1.05, boxShadow: "0 0 15px rgba(0,255,208,0.3)" }}
                        whileTap={{ scale: 0.95 }}
                        onClick={handleExportCSV}
                        className="flex items-center gap-1 px-3 py-1.5 text-xs rounded-lg bg-[#00ffd0]/10 text-[#00ffd0] border border-[#00ffd0]/30 hover:bg-[#00ffd0]/20"
                      >
                        <Download className="w-3 h-3" />
                        CSV
                      </motion.button>
                    </div>
                  </div>

                  <div className="space-y-4">
                    {/* Distribution Chart */}
                    <div className="p-4 rounded-xl bg-grid-bg/50 border border-grid-border/40">
                      <h4 className="text-xs font-semibold text-grid-muted mb-3">差异分布</h4>
                      <div className="space-y-3">
                        {[
                          { label: "状态不一致", count: discrepancies.filter((d) => d.type === "state_mismatch").length, color: "#06b6d4" },
                          { label: "拓扑不一致", count: discrepancies.filter((d) => d.type === "topology_mismatch").length, color: "#a855f7" },
                          { label: "缺失实体", count: discrepancies.filter((d) => d.type === "missing_entity").length, color: "#f59e0b" },
                          { label: "孤立关系", count: discrepancies.filter((d) => d.type === "orphan_relation").length, color: "#10b981" },
                        ].map((item) => (
                          <div key={item.label} className="flex items-center gap-3">
                            <span className="text-xs text-grid-muted w-20">{item.label}</span>
                            <div className="flex-1 h-2 bg-grid-border/30 rounded-full overflow-hidden">
                              <motion.div
                                className="h-full rounded-full"
                                style={{ backgroundColor: item.color }}
                                initial={{ width: 0 }}
                                animate={{ width: `${(item.count / Math.max(summary.total, 1)) * 100}%` }}
                                transition={{ duration: 0.5, delay: 0.2 }}
                              />
                            </div>
                            <span className="text-xs font-mono text-grid-text w-8 text-right">{item.count}</span>
                          </div>
                        ))}
                      </div>
                    </div>

                    {/* Severity Distribution */}
                    <div className="p-4 rounded-xl bg-grid-bg/50 border border-grid-border/40">
                      <h4 className="text-xs font-semibold text-grid-muted mb-3">严重度分布</h4>
                      <div className="grid grid-cols-4 gap-3">
                        {[
                          { label: "严重", count: summary.critical, color: "text-red-400", bg: "bg-red-500/20", border: "border-red-500/30" },
                          { label: "重要", count: summary.major, color: "text-orange-400", bg: "bg-orange-500/20", border: "border-orange-500/30" },
                          { label: "一般", count: discrepancies.filter((d) => d.severity === "minor").length, color: "text-yellow-400", bg: "bg-yellow-500/20", border: "border-yellow-500/30" },
                          { label: "提示", count: discrepancies.filter((d) => d.severity === "warning").length, color: "text-blue-400", bg: "bg-blue-500/20", border: "border-blue-500/30" },
                        ].map((item) => (
                          <motion.div
                            key={item.label}
                            whileHover={{ scale: 1.05 }}
                            className={`p-3 rounded-lg ${item.bg} border ${item.border} text-center`}
                          >
                            <div className={`text-2xl font-display font-bold ${item.color}`}>{item.count}</div>
                            <div className="text-xs text-grid-muted mt-1">{item.label}</div>
                          </motion.div>
                        ))}
                      </div>
                    </div>

                    {/* Recommendations */}
                    <div className="p-4 rounded-xl bg-grid-bg/50 border border-grid-border/40">
                      <h4 className="text-xs font-semibold text-grid-muted mb-3">建议措施</h4>
                      <ul className="space-y-2">
                        {summary.critical > 0 && (
                          <motion.li
                            initial={{ opacity: 0, x: -10 }}
                            animate={{ opacity: 1, x: 0 }}
                            className="flex items-start gap-2 text-sm text-red-400"
                          >
                            <Zap className="w-4 h-4 mt-0.5" />
                            立即处理 {summary.critical} 个严重差异，可能影响系统安全运行
                          </motion.li>
                        )}
                        {summary.major > 0 && (
                          <motion.li
                            initial={{ opacity: 0, x: -10 }}
                            animate={{ opacity: 1, x: 0 }}
                            transition={{ delay: 0.1 }}
                            className="flex items-start gap-2 text-sm text-orange-400"
                          >
                            <AlertTriangle className="w-4 h-4 mt-0.5" />
                            尽快处理 {summary.major} 个重要差异，以确保数据准确性
                          </motion.li>
                        )}
                        <motion.li
                          initial={{ opacity: 0, x: -10 }}
                          animate={{ opacity: 1, x: 0 }}
                          transition={{ delay: 0.2 }}
                          className="flex items-start gap-2 text-sm text-grid-muted"
                        >
                          <Info className="w-4 h-4 mt-0.5" />
                          建议定期运行一致性校验，保持模型与实际状态同步
                        </motion.li>
                      </ul>
                    </div>
                  </div>
                </motion.div>
              )}
            </AnimatePresence>
          </div>

          {/* Right Panel - Detail */}
          <div className="space-y-4">
            {/* Selected Discrepancy Detail */}
            <AnimatePresence mode="wait">
              {selectedDiscrepancy ? (
                <motion.div
                  key="detail"
                  initial={{ opacity: 0, scale: 0.95 }}
                  animate={{ opacity: 1, scale: 1 }}
                  exit={{ opacity: 0, scale: 0.95 }}
                  className="p-5 rounded-xl bg-grid-surface/50 border-l-2 border-l-[#00ffd0] border border-[#00ffd0]/20 backdrop-blur-sm"
                >
                  <div className="flex items-center justify-between mb-4">
                    <h3 className="text-sm font-semibold text-grid-text">差异详情</h3>
                    <button
                      onClick={() => setSelectedDiscrepancy(null)}
                      className="text-xs text-grid-muted hover:text-grid-text transition-colors"
                    >
                      关闭
                    </button>
                  </div>

                  <div className="space-y-4">
                    <div className="flex items-center gap-2 flex-wrap">
                      <SeverityBadge severity={selectedDiscrepancy.severity} />
                      <TypeBadge type={selectedDiscrepancy.type} />
                      <StatusBadge status={selectedDiscrepancy.status} />
                    </div>

                    <div>
                      <div className="text-xs text-grid-muted mb-1">差异描述</div>
                      <p className="text-sm text-grid-text leading-relaxed">{selectedDiscrepancy.description}</p>
                    </div>

                    {(selectedDiscrepancy.modelValue || selectedDiscrepancy.realValue) && (
                      <div className="p-3 rounded-lg bg-grid-bg/50 space-y-2">
                        {selectedDiscrepancy.modelValue && (
                          <div className="flex items-center gap-2">
                            <span className="text-xs text-grid-muted w-16">模型值:</span>
                            <span className="text-sm font-mono text-orange-400">{selectedDiscrepancy.modelValue}</span>
                          </div>
                        )}
                        {selectedDiscrepancy.realValue && (
                          <div className="flex items-center gap-2">
                            <span className="text-xs text-grid-muted w-16">实际值:</span>
                            <span className="text-sm font-mono text-green-400">{selectedDiscrepancy.realValue}</span>
                          </div>
                        )}
                      </div>
                    )}

                    <div>
                      <div className="text-xs text-grid-muted mb-2">受影响实体</div>
                      <div className="flex flex-wrap gap-2">
                        {selectedDiscrepancy.affectedEntities.map((entity) => (
                          <span
                            key={entity}
                            className="px-2 py-1 text-xs font-mono rounded bg-grid-surface border border-grid-border/50 text-grid-text"
                          >
                            {entity}
                          </span>
                        ))}
                      </div>
                    </div>

                    {selectedDiscrepancy.suggestedFix && (
                      <div className="p-3 rounded-lg bg-green-500/10 border border-green-500/30">
                        <div className="text-xs font-semibold text-green-400 mb-1 flex items-center gap-1">
                          <Wrench className="w-3 h-3" />
                          建议修复
                        </div>
                        <p className="text-xs text-green-300">{selectedDiscrepancy.suggestedFix}</p>
                      </div>
                    )}

                    <div>
                      <div className="text-xs text-grid-muted mb-1">检测时间</div>
                      <div className="text-sm text-grid-text">
                        {new Date(selectedDiscrepancy.detectedAt).toLocaleString()}
                      </div>
                    </div>

                    {/* Actions */}
                    <div className="flex flex-wrap gap-2 pt-4 border-t border-grid-border/30">
                      {selectedDiscrepancy.status === "open" && (
                        <>
                          <motion.button
                            whileHover={{ scale: 1.05 }}
                            whileTap={{ scale: 0.95 }}
                            onClick={() => updateStatus(selectedDiscrepancy.id, "acknowledged")}
                            className="flex items-center gap-1 px-3 py-1.5 text-xs rounded-lg bg-yellow-500/20 text-yellow-400 border border-yellow-500/30 hover:bg-yellow-500/30"
                          >
                            <Eye className="w-3 h-3" />
                            确认
                          </motion.button>
                          <motion.button
                            whileHover={{ scale: 1.05, boxShadow: "0 0 15px rgba(74,222,128,0.3)" }}
                            whileTap={{ scale: 0.95 }}
                            onClick={() => updateStatus(selectedDiscrepancy.id, "resolved")}
                            className="flex items-center gap-1 px-3 py-1.5 text-xs rounded-lg bg-green-500/20 text-green-400 border border-green-500/30 hover:bg-green-500/30"
                          >
                            <CheckCircle className="w-3 h-3" />
                            标记解决
                          </motion.button>
                          <motion.button
                            whileHover={{ scale: 1.05 }}
                            whileTap={{ scale: 0.95 }}
                            onClick={() => updateStatus(selectedDiscrepancy.id, "ignored")}
                            className="flex items-center gap-1 px-3 py-1.5 text-xs rounded-lg bg-gray-500/20 text-gray-400 border border-gray-500/30 hover:bg-gray-500/30"
                          >
                            忽略
                          </motion.button>
                        </>
                      )}
                      {selectedDiscrepancy.status === "acknowledged" && (
                        <motion.button
                          whileHover={{ scale: 1.05, boxShadow: "0 0 15px rgba(74,222,128,0.3)" }}
                          whileTap={{ scale: 0.95 }}
                          onClick={() => updateStatus(selectedDiscrepancy.id, "resolved")}
                          className="flex items-center gap-1 px-3 py-1.5 text-xs rounded-lg bg-green-500/20 text-green-400 border border-green-500/30 hover:bg-green-500/30"
                        >
                          <CheckCircle className="w-3 h-3" />
                          标记解决
                        </motion.button>
                      )}
                      {(selectedDiscrepancy.status === "resolved" || selectedDiscrepancy.status === "ignored") && (
                        <motion.button
                          whileHover={{ scale: 1.05 }}
                          whileTap={{ scale: 0.95 }}
                          onClick={() => updateStatus(selectedDiscrepancy.id, "open")}
                          className="flex items-center gap-1 px-3 py-1.5 text-xs rounded-lg bg-[#00ffd0]/20 text-[#00ffd0] border border-[#00ffd0]/30 hover:bg-[#00ffd0]/30"
                        >
                          <RefreshCw className="w-3 h-3" />
                          重新打开
                        </motion.button>
                      )}
                    </div>
                  </div>
                </motion.div>
              ) : (
                <motion.div
                  key="empty"
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  exit={{ opacity: 0 }}
                  className="p-5 rounded-xl bg-grid-surface/50 border border-grid-border/40"
                >
                  <div className="text-center py-8">
                    <Info className="w-10 h-10 text-grid-dim mx-auto mb-3" />
                    <p className="text-sm text-grid-muted">选择一个差异项查看详情</p>
                  </div>
                </motion.div>
              )}
            </AnimatePresence>

            {/* Quick Stats */}
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.3 }}
              className="p-5 rounded-xl bg-grid-surface/50 border border-[#00ffd0]/20 backdrop-blur-sm"
            >
              <h3 className="text-sm font-semibold text-grid-text mb-4 flex items-center gap-2">
                <Layers className="w-4 h-4 text-[#00ffd0]" />
                分类统计
              </h3>
              <div className="space-y-3">
                {latestResult && Object.entries(latestResult.categories).map(([key, val], idx) => (
                  <motion.div
                    key={key}
                    initial={{ opacity: 0, x: -10 }}
                    animate={{ opacity: 1, x: 0 }}
                    transition={{ delay: 0.1 * idx }}
                    className="flex items-center justify-between p-2 rounded-lg bg-grid-bg/30 hover:bg-grid-bg/50 transition-colors"
                  >
                    <span className="text-xs text-grid-muted capitalize">{key}</span>
                    <div className="flex items-center gap-2">
                      <span className="text-sm font-mono text-grid-text">{val.checked}</span>
                      {val.issues > 0 ? (
                        <span className="text-xs text-red-400 font-mono">({val.issues})</span>
                      ) : (
                        <CheckCircle className="w-3 h-3 text-green-400" />
                      )}
                    </div>
                  </motion.div>
                ))}
              </div>
            </motion.div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default ConsistencyChecker;
