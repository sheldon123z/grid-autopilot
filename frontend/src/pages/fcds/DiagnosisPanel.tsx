// ============================================
// Grid AutoPilot - FCDS Diagnosis Panel
// Electric Control Room v3.0 - Coral Red Theme
// ============================================

import { useEffect, useMemo, useState, useCallback } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  Activity,
  AlertTriangle,
  CheckCircle2,
  ChevronDown,
  Clock,
  ClipboardList,
  FileSearch,
  Flame,
  MapPin,
  RefreshCw,
  Search,
  ShieldCheck,
  XCircle,
  Cpu,
  GitBranch,
  Zap,
  Target,
  ArrowRight,
  Layers,
} from "lucide-react";
import { useFaultStore } from "../../stores";
import { useLocale } from "../../hooks/useLocale";
import { PageHeader } from "../../components/ui/PageHeader";
import { StatCard, StatGrid } from "../../components/ui/StatCard";
import { FilterBar } from "../../components/ui/FilterBar";
import { AnimatedGrid } from "../../components/effects";
import { useMobile } from "../../hooks/useMobile";
import type { FaultDiagnosisView, FaultStatus, RiskLevel } from "../../types/fault";

// ============================================
// FCDS Theme Colors
// ============================================

const FCDS_CORAL = "#ff6b8a";
const FCDS_CORAL_GLOW = "rgba(255, 107, 138, 0.4)";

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
  visible: {
    opacity: 1,
    y: 0,
    transition: { type: "spring", stiffness: 300, damping: 24 }
  },
};

const expandVariants = {
  collapsed: { height: 0, opacity: 0 },
  expanded: {
    height: "auto",
    opacity: 1,
    transition: { duration: 0.3, ease: "easeOut" }
  },
};

const pulseVariants = {
  pulse: {
    scale: [1, 1.05, 1],
    boxShadow: [
      `0 0 0 0 ${FCDS_CORAL_GLOW}`,
      `0 0 20px 10px ${FCDS_CORAL_GLOW}`,
      `0 0 0 0 ${FCDS_CORAL_GLOW}`,
    ],
    transition: { duration: 2, repeat: Infinity }
  }
};

const checkVariants = {
  hidden: { pathLength: 0, opacity: 0 },
  visible: {
    pathLength: 1,
    opacity: 1,
    transition: { duration: 0.5, ease: "easeOut" }
  }
};

// ============================================
// Configuration
// ============================================

const severityStyles: Record<
  RiskLevel,
  { labelKey: string; badge: string; ring: string; icon: typeof Flame; color: string }
> = {
  low: {
    labelKey: "situationAwareness.low",
    badge: "bg-grid-info/20 text-grid-info border-grid-info/30",
    ring: "ring-grid-info/30",
    icon: ShieldCheck,
    color: "#22d3ee",
  },
  medium: {
    labelKey: "situationAwareness.medium",
    badge: "bg-grid-warning/20 text-grid-warning border-grid-warning/30",
    ring: "ring-grid-warning/30",
    icon: AlertTriangle,
    color: "#fbbf24",
  },
  high: {
    labelKey: "situationAwareness.high",
    badge: "bg-orange-500/20 text-orange-400 border-orange-500/30",
    ring: "ring-orange-500/30",
    icon: Flame,
    color: "#f97316",
  },
  critical: {
    labelKey: "situationAwareness.critical",
    badge: "bg-grid-danger/20 text-grid-danger border-grid-danger/30",
    ring: "ring-grid-danger/30",
    icon: AlertTriangle,
    color: FCDS_CORAL,
  },
};

const statusIcons: Record<FaultStatus, React.ElementType> = {
  detected: Target,
  analyzing: Activity,
  diagnosed: CheckCircle2,
  resolved: ShieldCheck,
};

// ============================================
// Mock Data
// ============================================

const mockFaults: FaultDiagnosisView[] = [
  {
    id: "FD-2024-118",
    faultType: "Transformer differential trip",
    location: "Substation A / Transformer T2",
    severity: "critical",
    detectedAt: new Date(Date.now() - 1000 * 60 * 12).toISOString(),
    affectedArea: ["BUS-110-A", "TRANS-T2", "LINE-110-4"],
    rootCause: "Oil temperature spike triggered differential protection.",
    confidence: 0.93,
    suggestedActions: [
      "Isolate Transformer T2",
      "Verify cooling system telemetry",
      "Prepare standby transformer",
    ],
    status: "diagnosed",
    diagnosticChain: [
      {
        step: 1,
        analysis: "Matched protection relay signatures",
        evidence: ["Relay 87T operated", "T2 temperature 96C"],
        confidence: 0.91,
        timestamp: new Date(Date.now() - 1000 * 60 * 11).toISOString(),
      },
      {
        step: 2,
        analysis: "Excluded external fault based on line currents",
        evidence: ["Line currents stable", "No bus fault alarms"],
        confidence: 0.87,
        timestamp: new Date(Date.now() - 1000 * 60 * 10).toISOString(),
      },
      {
        step: 3,
        analysis: "Confirmed internal transformer fault",
        evidence: ["Buchholz relay activated", "Oil analysis pending"],
        confidence: 0.93,
        timestamp: new Date(Date.now() - 1000 * 60 * 8).toISOString(),
      },
    ],
  },
  {
    id: "FD-2024-119",
    faultType: "Line overload",
    location: "Line L-220-07",
    severity: "high",
    detectedAt: new Date(Date.now() - 1000 * 60 * 35).toISOString(),
    affectedArea: ["LINE-220-07", "BUS-220-B"],
    rootCause: "Sustained overload above 120% for 8 minutes.",
    confidence: 0.79,
    suggestedActions: ["Reduce corridor transfer", "Re-dispatch feeder loads"],
    status: "analyzing",
    diagnosticChain: [
      {
        step: 1,
        analysis: "Detected sustained current above thermal limit",
        evidence: ["Current 1.22 pu for 8 min", "Temperature rising"],
        confidence: 0.79,
        timestamp: new Date(Date.now() - 1000 * 60 * 30).toISOString(),
      },
    ],
  },
  {
    id: "FD-2024-120",
    faultType: "Breaker misoperation",
    location: "Breaker CB-35-02",
    severity: "medium",
    detectedAt: new Date(Date.now() - 1000 * 60 * 90).toISOString(),
    affectedArea: ["CB-35-02", "BUS-35-A"],
    rootCause: "Trip coil current spike without fault current.",
    confidence: 0.68,
    suggestedActions: ["Inspect breaker mechanism", "Run insulation test"],
    status: "detected",
  },
];

// ============================================
// Helper Functions
// ============================================

function formatTime(value: string) {
  return new Date(value).toLocaleString();
}

function formatTimeAgo(value: string) {
  const diff = Date.now() - new Date(value).getTime();
  const minutes = Math.floor(diff / 60000);
  if (minutes < 60) return `${minutes}m ago`;
  const hours = Math.floor(minutes / 60);
  if (hours < 24) return `${hours}h ago`;
  return `${Math.floor(hours / 24)}d ago`;
}

// ============================================
// Animated Check Icon Component
// ============================================

function AnimatedCheckIcon({ className = "w-4 h-4" }: { className?: string }) {
  return (
    <motion.svg
      className={className}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="3"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <motion.path
        d="M5 12l5 5L20 7"
        variants={checkVariants}
        initial="hidden"
        animate="visible"
      />
    </motion.svg>
  );
}

// ============================================
// Confidence Progress Bar Component
// ============================================

function ConfidenceBar({
  value,
  showLabel = true,
  size = "default"
}: {
  value: number;
  showLabel?: boolean;
  size?: "small" | "default" | "large";
}) {
  const percentage = Math.round(value * 100);
  const heights = { small: "h-1.5", default: "h-2", large: "h-3" };

  // Gradient based on confidence level
  const getGradient = () => {
    if (percentage >= 90) return "from-emerald-500 to-emerald-400";
    if (percentage >= 70) return "from-cyan-500 to-cyan-400";
    if (percentage >= 50) return "from-amber-500 to-amber-400";
    return "from-red-500 to-red-400";
  };

  return (
    <div className="flex items-center gap-3">
      <div className={`flex-1 ${heights[size]} bg-grid-border/50 rounded-full overflow-hidden`}>
        <motion.div
          className={`h-full bg-gradient-to-r ${getGradient()} rounded-full`}
          initial={{ width: 0 }}
          animate={{ width: `${percentage}%` }}
          transition={{ duration: 0.8, ease: "easeOut" }}
        />
      </div>
      {showLabel && (
        <span className="text-sm font-mono text-grid-text min-w-[3rem] text-right">
          {percentage}%
        </span>
      )}
    </div>
  );
}

// ============================================
// Diagnosis Tree Node Component
// ============================================

interface DiagnosisTreeNodeProps {
  step: {
    step: number;
    analysis: string;
    evidence: string[];
    confidence: number;
    timestamp: string;
  };
  isActive: boolean;
  isLast: boolean;
  isFaultPath: boolean;
}

function DiagnosisTreeNode({ step, isActive, isLast, isFaultPath }: DiagnosisTreeNodeProps) {
  const [expanded, setExpanded] = useState(isActive);

  return (
    <motion.div
      variants={itemVariants}
      className="relative"
    >
      {/* Connection Line */}
      {!isLast && (
        <div
          className={`absolute left-5 top-12 w-0.5 h-[calc(100%-2rem)] ${
            isFaultPath ? "bg-gradient-to-b from-[#ff6b8a] to-[#ff6b8a]/30" : "bg-grid-border"
          }`}
        />
      )}

      <motion.div
        className={`relative p-4 rounded-xl border transition-all cursor-pointer ${
          isActive
            ? "border-[#ff6b8a]/60 bg-[#ff6b8a]/10"
            : isFaultPath
              ? "border-[#ff6b8a]/30 bg-[#ff6b8a]/5"
              : "border-grid-border bg-grid-bg/40 hover:border-[#ff6b8a]/40"
        }`}
        onClick={() => setExpanded(!expanded)}
        whileHover={{ scale: 1.01 }}
        transition={{ type: "spring", stiffness: 400, damping: 25 }}
      >
        {/* Active pulse effect */}
        {isActive && (
          <motion.div
            className="absolute inset-0 rounded-xl border-2 border-[#ff6b8a]"
            variants={pulseVariants}
            animate="pulse"
          />
        )}

        <div className="flex items-start gap-4 relative z-10">
          {/* Step Number */}
          <motion.div
            className={`flex-shrink-0 w-10 h-10 rounded-full flex items-center justify-center text-sm font-bold ${
              isActive
                ? "bg-[#ff6b8a] text-white"
                : isFaultPath
                  ? "bg-[#ff6b8a]/30 text-[#ff6b8a]"
                  : "bg-grid-border text-grid-muted"
            }`}
            animate={isActive ? { scale: [1, 1.1, 1] } : {}}
            transition={{ duration: 1, repeat: isActive ? Infinity : 0 }}
          >
            {step.step}
          </motion.div>

          <div className="flex-1 min-w-0">
            {/* Header */}
            <div className="flex items-center justify-between mb-2">
              <div className="flex items-center gap-2">
                <span className="text-sm text-grid-text font-medium">
                  {step.analysis}
                </span>
                {isActive && (
                  <motion.span
                    className="px-2 py-0.5 text-xs rounded-full bg-[#ff6b8a]/20 text-[#ff6b8a] border border-[#ff6b8a]/30"
                    initial={{ opacity: 0, scale: 0.8 }}
                    animate={{ opacity: 1, scale: 1 }}
                  >
                    Current
                  </motion.span>
                )}
              </div>
              <motion.div
                animate={{ rotate: expanded ? 180 : 0 }}
                transition={{ duration: 0.2 }}
              >
                <ChevronDown className="w-4 h-4 text-grid-muted" />
              </motion.div>
            </div>

            {/* Confidence Bar */}
            <div className="mb-2">
              <ConfidenceBar value={step.confidence} size="small" />
            </div>

            {/* Timestamp */}
            <div className="text-xs text-grid-muted flex items-center gap-1">
              <Clock className="w-3 h-3" />
              {formatTime(step.timestamp)}
            </div>

            {/* Evidence List (Expandable) */}
            <AnimatePresence>
              {expanded && (
                <motion.div
                  variants={expandVariants}
                  initial="collapsed"
                  animate="expanded"
                  exit="collapsed"
                  className="mt-3 pt-3 border-t border-grid-border/50"
                >
                  <div className="text-xs text-grid-muted uppercase tracking-wider mb-2 flex items-center gap-1">
                    <Layers className="w-3 h-3" />
                    Evidence
                  </div>
                  <motion.ul
                    className="space-y-2"
                    variants={containerVariants}
                    initial="hidden"
                    animate="visible"
                  >
                    {step.evidence.map((ev) => (
                      <motion.li
                        key={ev}
                        variants={itemVariants}
                        className="flex items-center gap-2 text-sm text-grid-text"
                      >
                        <span className="text-emerald-400">
                          <AnimatedCheckIcon className="w-3 h-3" />
                        </span>
                        {ev}
                      </motion.li>
                    ))}
                  </motion.ul>
                </motion.div>
              )}
            </AnimatePresence>
          </div>
        </div>
      </motion.div>
    </motion.div>
  );
}

// ============================================
// Topology Overlay Component
// ============================================

function TopologyOverlay({
  fault,
  t
}: {
  fault: FaultDiagnosisView | null;
  t: (key: string) => string
}) {
  const nodes = [
    { id: "BUS-110-A", x: 40, y: 40 },
    { id: "BUS-110-B", x: 140, y: 40 },
    { id: "TRANS-T2", x: 90, y: 95 },
    { id: "LINE-110-4", x: 40, y: 150 },
    { id: "CB-35-02", x: 140, y: 150 },
  ];

  const highlight = new Set(
    fault?.affectedArea?.length ? fault.affectedArea : fault?.location ? [fault.location] : []
  );

  return (
    <motion.div
      className="panel-inset p-4"
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: 0.2 }}
    >
      <div className="flex items-center justify-between mb-3">
        <div className="flex items-center gap-2 text-sm font-semibold text-grid-text">
          <MapPin className="w-4 h-4 text-[#ff6b8a]" />
          {t('diagnosisPanel.locationOverlay')}
        </div>
        <span className="text-xs text-grid-muted">{t('diagnosisPanel.simplifiedTopology')}</span>
      </div>
      <svg viewBox="0 0 180 190" className="w-full h-44 rounded-lg bg-grid-bg/60 border border-grid-border overflow-visible">
        {/* Grid pattern */}
        <defs>
          <pattern id="diagnosis-grid" width="20" height="20" patternUnits="userSpaceOnUse">
            <path d="M 20 0 L 0 0 0 20" fill="none" stroke="rgba(255, 107, 138, 0.05)" strokeWidth="0.5"/>
          </pattern>
          <filter id="fault-glow">
            <feGaussianBlur stdDeviation="3" result="coloredBlur"/>
            <feMerge>
              <feMergeNode in="coloredBlur"/>
              <feMergeNode in="SourceGraphic"/>
            </feMerge>
          </filter>
        </defs>
        <rect width="180" height="190" fill="url(#diagnosis-grid)" />

        {/* Connection lines */}
        <motion.line
          x1="40" y1="40" x2="90" y2="95"
          stroke={highlight.has("BUS-110-A") || highlight.has("TRANS-T2") ? FCDS_CORAL : "#334155"}
          strokeWidth="2"
          initial={{ pathLength: 0 }}
          animate={{ pathLength: 1 }}
          transition={{ duration: 0.5 }}
        />
        <motion.line
          x1="140" y1="40" x2="90" y2="95"
          stroke="#334155"
          strokeWidth="2"
          initial={{ pathLength: 0 }}
          animate={{ pathLength: 1 }}
          transition={{ duration: 0.5, delay: 0.1 }}
        />
        <motion.line
          x1="90" y1="95" x2="40" y2="150"
          stroke={highlight.has("LINE-110-4") || highlight.has("TRANS-T2") ? FCDS_CORAL : "#334155"}
          strokeWidth="2"
          initial={{ pathLength: 0 }}
          animate={{ pathLength: 1 }}
          transition={{ duration: 0.5, delay: 0.2 }}
        />
        <motion.line
          x1="90" y1="95" x2="140" y2="150"
          stroke="#334155"
          strokeWidth="2"
          initial={{ pathLength: 0 }}
          animate={{ pathLength: 1 }}
          transition={{ duration: 0.5, delay: 0.3 }}
        />

        {/* Nodes */}
        {nodes.map((node, index) => {
          const isHot = highlight.has(node.id);
          return (
            <motion.g
              key={node.id}
              initial={{ scale: 0, opacity: 0 }}
              animate={{ scale: 1, opacity: 1 }}
              transition={{ delay: 0.4 + index * 0.1, type: "spring" }}
            >
              {isHot && (
                <motion.circle
                  cx={node.x}
                  cy={node.y}
                  r={18}
                  fill="none"
                  stroke={FCDS_CORAL}
                  strokeWidth="1"
                  opacity={0.5}
                  animate={{
                    r: [18, 24, 18],
                    opacity: [0.5, 0.2, 0.5]
                  }}
                  transition={{ duration: 2, repeat: Infinity }}
                />
              )}
              <circle
                cx={node.x}
                cy={node.y}
                r={12}
                className={isHot ? "fill-[#ff6b8a]" : "fill-grid-accent"}
                opacity={isHot ? 0.9 : 0.6}
                filter={isHot ? "url(#fault-glow)" : undefined}
              />
              <text
                x={node.x}
                y={node.y + 22}
                textAnchor="middle"
                className="fill-grid-muted text-[7px]"
              >
                {node.id}
              </text>
            </motion.g>
          );
        })}
      </svg>
    </motion.div>
  );
}

// ============================================
// Similar Fault Card Component
// ============================================

interface SimilarFault {
  id: string;
  type: string;
  location: string;
  date: string;
  similarity: number;
}

function SimilarFaultCard({ fault, onClick }: { fault: SimilarFault; onClick: () => void }) {
  return (
    <motion.div
      variants={itemVariants}
      whileHover={{ scale: 1.02, x: 4 }}
      className="p-3 rounded-lg border border-grid-border bg-grid-bg/40 hover:border-[#ff6b8a]/30 cursor-pointer transition-colors"
      onClick={onClick}
    >
      <div className="flex items-center justify-between mb-1">
        <span className="text-xs font-mono text-grid-muted">{fault.id}</span>
        <motion.span
          className="text-xs px-2 py-0.5 rounded-full bg-[#ff6b8a]/20 text-[#ff6b8a]"
          initial={{ scale: 0 }}
          animate={{ scale: 1 }}
          transition={{ type: "spring", delay: 0.2 }}
        >
          {(fault.similarity * 100).toFixed(0)}% match
        </motion.span>
      </div>
      <div className="text-sm text-grid-text font-medium mb-1">{fault.type}</div>
      <div className="flex items-center justify-between text-xs text-grid-muted">
        <span className="flex items-center gap-1">
          <MapPin className="w-3 h-3" />
          {fault.location}
        </span>
        <span>{fault.date}</span>
      </div>
    </motion.div>
  );
}

// ============================================
// Main Component
// ============================================

export function DiagnosisPanel() {
  const { t } = useLocale();
  const {
    faultViews,
    selectedFault,
    selectFault,
    isLoadingDiagnosis,
    error,
    fetchDiagnosisHistory,
  } = useFaultStore();

  const [useMock, setUseMock] = useState(false);
  const [statusFilter, setStatusFilter] = useState<FaultStatus | "all">("all");
  const [search, setSearch] = useState("");
  const [localSelectedId, setLocalSelectedId] = useState<string | null>(null);
  const [showFeedback, setShowFeedback] = useState(false);
  const [feedbackNotes, setFeedbackNotes] = useState("");
  const [feedbackResult, setFeedbackResult] = useState<"correct" | "incorrect" | null>(null);
  const [showSimilarFaults, setShowSimilarFaults] = useState(false);
  const [showDiagnosticChain, setShowDiagnosticChain] = useState(true);
  const [showSimilarSection, setShowSimilarSection] = useState(false);

  // Fetch diagnosis history on mount
  useEffect(() => {
    fetchDiagnosisHistory(12);
  }, [fetchDiagnosisHistory]);

  // Derive useMock from error state - use useMemo for derived state instead of useEffect
  const shouldUseMock = useMemo(() => {
    if (error && faultViews.length === 0) return true;
    if (!error && faultViews.length > 0) return false;
    return useMock; // Keep current state if neither condition matches
  }, [error, faultViews.length, useMock]);

  // Sync useMock state with derived value only when explicitly changed
  useEffect(() => {
    if (shouldUseMock !== useMock) {
      // Use requestAnimationFrame to avoid synchronous setState in effect
      requestAnimationFrame(() => setUseMock(shouldUseMock));
    }
  }, [shouldUseMock, useMock]);

  const faults = shouldUseMock ? mockFaults : faultViews;
  const selectedId = shouldUseMock ? localSelectedId : selectedFault?.id ?? null;

  // Auto-select first fault when list changes
  useEffect(() => {
    if (!faults.length) return;
    if (selectedId) return;
    const firstId = faults[0].id;
    // Use requestAnimationFrame to avoid synchronous setState in effect
    requestAnimationFrame(() => {
      if (shouldUseMock) {
        setLocalSelectedId(firstId);
      } else {
        selectFault(firstId);
      }
    });
  }, [faults, selectedId, selectFault, shouldUseMock]);

  const filteredFaults = useMemo(() => {
    return faults.filter((fault) => {
      if (statusFilter !== "all" && fault.status !== statusFilter) {
        return false;
      }
      const query = search.trim().toLowerCase();
      if (!query) return true;
      return (
        fault.faultType.toLowerCase().includes(query) ||
        fault.location.toLowerCase().includes(query)
      );
    });
  }, [faults, search, statusFilter]);

  const activeFault = useMemo(() => {
    if (shouldUseMock) {
      return mockFaults.find((fault) => fault.id === selectedId) ?? null;
    }
    return selectedFault ?? null;
  }, [selectedId, selectedFault, shouldUseMock]);

  const stats = useMemo(() => {
    const total = faults.length;
    const active = faults.filter((fault) => fault.status !== "resolved").length;
    const avgConfidence =
      faults.reduce((sum, fault) => sum + fault.confidence, 0) / Math.max(total, 1);
    const critical = faults.filter((fault) => fault.severity === "critical").length;
    return { total, active, avgConfidence, critical };
  }, [faults]);

  const handleSelect = useCallback((faultId: string) => {
    if (shouldUseMock) {
      setLocalSelectedId(faultId);
    } else {
      selectFault(faultId);
    }
  }, [shouldUseMock, selectFault]);

  const similarFaults: SimilarFault[] = useMemo(() => {
    if (!activeFault) return [];
    return [
      { id: 'SIM-001', type: activeFault.faultType, location: 'Substation B / Transformer T1', date: '2023-12-15', similarity: 0.94 },
      { id: 'SIM-002', type: activeFault.faultType, location: 'Substation C / Transformer T3', date: '2023-11-22', similarity: 0.87 },
      { id: 'SIM-003', type: activeFault.faultType, location: 'Substation A / Transformer T4', date: '2023-09-08', similarity: 0.82 },
    ];
  }, [activeFault]);

  return (
    <div className="relative min-h-screen">
      {/* Background Effects */}
      <div className="fixed inset-0 pointer-events-none">
        <AnimatedGrid
          opacity={0.02}
          color="rgba(255, 107, 138, VAR)"
          animate={true}
        />
        {/* Gradient overlay */}
        <div className="absolute inset-0 bg-gradient-to-br from-[#ff6b8a]/5 via-transparent to-[#ff6b8a]/3" />
      </div>

      <motion.div
        className="relative space-y-6"
        initial="hidden"
        animate="visible"
        variants={containerVariants}
      >
        <motion.div variants={itemVariants}>
          <PageHeader
            icon={<FileSearch className="w-6 h-6" />}
            title={t('diagnosisPanel.title')}
            subtitle={t('diagnosisPanel.subtitle')}
            platform="fcds"
            badge={shouldUseMock ? { text: t('decisionCenter.mockData'), variant: 'warning' } : undefined}
            actions={
              <motion.button
                onClick={() => fetchDiagnosisHistory(12)}
                className="btn-secondary btn-sm flex items-center gap-2"
                whileHover={{ scale: 1.05 }}
                whileTap={{ scale: 0.95 }}
              >
                <RefreshCw className={`w-4 h-4 ${isLoadingDiagnosis ? "animate-spin" : ""}`} />
                {t('common.refresh')}
              </motion.button>
            }
          />
        </motion.div>

        <motion.div variants={itemVariants}>
          <StatGrid columns={4}>
            <StatCard
              icon={<ClipboardList className="w-5 h-5" />}
              label={t('diagnosisPanel.totalDiagnoses')}
              value={stats.total}
              variant="default"
            />
            <StatCard
              icon={<Activity className="w-5 h-5" />}
              label={t('diagnosisPanel.activeFaults')}
              value={stats.active}
              variant="accent"
            />
            <StatCard
              icon={<Flame className="w-5 h-5" />}
              label={t('diagnosisPanel.criticalFaults')}
              value={stats.critical}
              variant="danger"
            />
            <StatCard
              icon={<ShieldCheck className="w-5 h-5" />}
              label={t('diagnosisPanel.averageConfidence')}
              value={`${(stats.avgConfidence * 100).toFixed(0)}%`}
              variant="success"
            />
          </StatGrid>
        </motion.div>

        <AnimatePresence>
          {error && !shouldUseMock && (
            <motion.div
              className="panel p-4 border border-orange-500/30 bg-orange-500/10"
              initial={{ opacity: 0, y: -20 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -20 }}
            >
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2 text-orange-400 text-sm">
                  <AlertTriangle className="w-4 h-4" />
                  {error}
                </div>
                <motion.button
                  onClick={() => setUseMock(true)}
                  className="btn-secondary btn-sm"
                  whileHover={{ scale: 1.05 }}
                >
                  {t('diagnosisPanel.switchToMock')}
                </motion.button>
              </div>
            </motion.div>
          )}
        </AnimatePresence>

        <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
          <div className="xl:col-span-2 space-y-6">
            {/* Primary Diagnosis Card (Hero) */}
            <AnimatePresence mode="wait">
              {activeFault && (
                <motion.div
                  key={activeFault.id}
                  className="panel-elevated p-6 rounded-2xl border-2 border-[#ff6b8a]/30 bg-gradient-to-br from-[#ff6b8a]/10 via-transparent to-[#ff6b8a]/5 backdrop-blur-sm"
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, y: -20 }}
                  transition={{ type: "spring", stiffness: 300, damping: 30 }}
                >
                  <div className="flex items-start justify-between mb-4">
                    <div className="flex items-center gap-3">
                      <motion.div
                        className="p-3 rounded-xl bg-[#ff6b8a]/20 border border-[#ff6b8a]/30"
                        whileHover={{ scale: 1.1, rotate: 5 }}
                      >
                        <Cpu className="w-6 h-6 text-[#ff6b8a]" />
                      </motion.div>
                      <div>
                        <h2 className="text-xl font-display font-bold text-grid-text">
                          {activeFault.faultType}
                        </h2>
                        <div className="flex items-center gap-2 mt-1">
                          <MapPin className="w-3 h-3 text-grid-muted" />
                          <p className="text-sm text-grid-muted">{activeFault.location}</p>
                        </div>
                      </div>
                    </div>
                    <motion.span
                      className={`text-xs px-3 py-1.5 rounded-lg border font-semibold ${severityStyles[activeFault.severity].badge}`}
                      initial={{ scale: 0 }}
                      animate={{ scale: 1 }}
                      transition={{ type: "spring", delay: 0.2 }}
                    >
                      {t(severityStyles[activeFault.severity].labelKey)}
                    </motion.span>
                  </div>

                  <div className="grid grid-cols-2 gap-4 mb-4">
                    <motion.div
                      className="panel-inset p-3 rounded-lg"
                      whileHover={{ scale: 1.02 }}
                    >
                      <div className="text-xs text-grid-muted mb-1">{t('diagnosisPanel.detectedAt')}</div>
                      <div className="text-sm text-grid-text font-medium flex items-center gap-2">
                        <Clock className="w-3 h-3 text-[#ff6b8a]" />
                        {formatTime(activeFault.detectedAt)}
                      </div>
                    </motion.div>
                    <motion.div
                      className="panel-inset p-3 rounded-lg"
                      whileHover={{ scale: 1.02 }}
                    >
                      <div className="text-xs text-grid-muted mb-2">{t('diagnosisPanel.confidence')}</div>
                      <ConfidenceBar value={activeFault.confidence} size="default" />
                    </motion.div>
                  </div>

                  <div className="space-y-4">
                    <div>
                      <div className="text-xs text-grid-muted uppercase tracking-wider mb-2 flex items-center gap-1">
                        <GitBranch className="w-3 h-3" />
                        {t('diagnosisPanel.rootCause')}
                      </div>
                      <motion.div
                        className="panel-inset p-3 rounded-lg text-sm text-grid-text border-l-2 border-[#ff6b8a]"
                        initial={{ x: -20, opacity: 0 }}
                        animate={{ x: 0, opacity: 1 }}
                        transition={{ delay: 0.3 }}
                      >
                        {activeFault.rootCause}
                      </motion.div>
                    </div>

                    <div>
                      <div className="text-xs text-grid-muted uppercase tracking-wider mb-2 flex items-center gap-1">
                        <Zap className="w-3 h-3" />
                        {t('diagnosisPanel.suggestedActions')}
                      </div>
                      <motion.div
                        className="space-y-2"
                        variants={containerVariants}
                        initial="hidden"
                        animate="visible"
                      >
                        {activeFault.suggestedActions?.length ? (
                          activeFault.suggestedActions.map((action, index) => (
                            <motion.div
                              key={action}
                              variants={itemVariants}
                              className="flex items-center gap-3 p-3 rounded-lg panel-inset hover:bg-grid-bg/60 transition-colors group"
                              whileHover={{ x: 4 }}
                            >
                              <motion.div
                                className="flex items-center justify-center w-6 h-6 rounded-full bg-emerald-500/20 text-emerald-400 text-xs font-bold"
                                whileHover={{ scale: 1.2 }}
                              >
                                {index + 1}
                              </motion.div>
                              <span className="text-sm text-grid-text flex-1">{action}</span>
                              <ArrowRight className="w-4 h-4 text-grid-muted opacity-0 group-hover:opacity-100 transition-opacity" />
                            </motion.div>
                          ))
                        ) : (
                          <div className="text-sm text-grid-muted">{t('diagnosisPanel.noActionsProvided')}</div>
                        )}
                      </motion.div>
                    </div>

                    <div className="flex items-center gap-3 pt-2">
                      <motion.button
                        onClick={() => setShowFeedback(true)}
                        className="btn-primary flex-1"
                        whileHover={{ scale: 1.02 }}
                        whileTap={{ scale: 0.98 }}
                        style={{
                          background: `linear-gradient(135deg, ${FCDS_CORAL}, #ff8fa3)`,
                          borderColor: FCDS_CORAL
                        }}
                      >
                        {t('diagnosisPanel.provideOutcome')}
                      </motion.button>
                      <motion.button
                        onClick={() => setShowSimilarFaults(true)}
                        className="btn-secondary flex items-center gap-2"
                        whileHover={{ scale: 1.02 }}
                        whileTap={{ scale: 0.98 }}
                      >
                        <Search className="w-4 h-4" />
                        {t('diagnosisPanel.findSimilar') || 'Find Similar'}
                      </motion.button>
                    </div>
                  </div>
                </motion.div>
              )}
            </AnimatePresence>

            {/* Horizontal Timeline */}
            <motion.div
              className="panel p-5"
              variants={itemVariants}
            >
              <div className="flex items-center justify-between mb-4">
                <h3 className="text-sm font-semibold text-grid-text flex items-center gap-2">
                  <Clock className="w-4 h-4 text-[#ff6b8a]" />
                  {t('diagnosisPanel.diagnosticTimeline')}
                </h3>
                <span className="text-xs text-grid-muted">{t('diagnosisPanel.last24h')}</span>
              </div>
              <div className="overflow-x-auto pb-2">
                <motion.div
                  className="flex gap-4 min-w-max"
                  variants={containerVariants}
                  initial="hidden"
                  animate="visible"
                >
                  {faults.slice(0, 6).map((fault) => {
                    const severity = severityStyles[fault.severity];
                    const Icon = severity.icon;
                    const StatusIcon = statusIcons[fault.status];
                    return (
                      <motion.button
                        key={fault.id}
                        variants={itemVariants}
                        onClick={() => handleSelect(fault.id)}
                        className={`flex-shrink-0 w-52 p-4 rounded-xl border transition-all ${
                          fault.id === selectedId
                            ? "border-[#ff6b8a]/60 bg-[#ff6b8a]/10 shadow-lg shadow-[#ff6b8a]/20"
                            : "border-grid-border bg-grid-bg/40 hover:border-[#ff6b8a]/40"
                        }`}
                        whileHover={{ scale: 1.03, y: -2 }}
                        whileTap={{ scale: 0.98 }}
                      >
                        <div className="flex items-center justify-between mb-2">
                          <div className="flex items-center gap-2">
                            <Icon className="w-4 h-4" style={{ color: severity.color }} />
                            <span className={`text-xs px-1.5 py-0.5 rounded border ${severity.badge}`}>
                              {t(severity.labelKey)}
                            </span>
                          </div>
                          <StatusIcon className="w-3 h-3 text-grid-muted" />
                        </div>
                        <div className="text-sm text-grid-text font-medium truncate mb-1">
                          {fault.faultType}
                        </div>
                        <div className="flex items-center justify-between text-xs text-grid-muted">
                          <span>{formatTimeAgo(fault.detectedAt)}</span>
                          <span className="font-mono">{(fault.confidence * 100).toFixed(0)}%</span>
                        </div>
                      </motion.button>
                    );
                  })}
                </motion.div>
              </div>
            </motion.div>

            {/* Diagnostic Chain / Reasoning Process */}
            <AnimatePresence>
              {activeFault?.diagnosticChain?.length ? (
                <motion.div
                  className="panel p-5"
                  variants={itemVariants}
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, y: -20 }}
                >
                  <motion.button
                    onClick={() => setShowDiagnosticChain(!showDiagnosticChain)}
                    className="w-full flex items-center justify-between mb-4"
                    whileHover={{ x: 4 }}
                  >
                    <h3 className="text-sm font-semibold text-grid-text flex items-center gap-2">
                      <GitBranch className="w-4 h-4 text-[#ff6b8a]" />
                      {t('diagnosisPanel.diagnosticChain')}
                      <span className="text-xs px-2 py-0.5 rounded-full bg-[#ff6b8a]/20 text-[#ff6b8a]">
                        {activeFault.diagnosticChain.length} steps
                      </span>
                    </h3>
                    <motion.div
                      animate={{ rotate: showDiagnosticChain ? 180 : 0 }}
                      transition={{ duration: 0.3 }}
                    >
                      <ChevronDown className="w-4 h-4 text-grid-muted" />
                    </motion.div>
                  </motion.button>

                  <AnimatePresence>
                    {showDiagnosticChain && (
                      <motion.div
                        className="space-y-4"
                        variants={containerVariants}
                        initial="hidden"
                        animate="visible"
                        exit="hidden"
                      >
                        {activeFault.diagnosticChain.map((step, index, arr) => (
                          <DiagnosisTreeNode
                            key={step.step}
                            step={step}
                            isActive={index === arr.length - 1}
                            isLast={index === arr.length - 1}
                            isFaultPath={step.confidence >= 0.8}
                          />
                        ))}
                      </motion.div>
                    )}
                  </AnimatePresence>
                </motion.div>
              ) : null}
            </AnimatePresence>

            {/* Similar Faults Section */}
            <motion.div
              className="panel p-5"
              variants={itemVariants}
            >
              <motion.button
                onClick={() => setShowSimilarSection(!showSimilarSection)}
                className="w-full flex items-center justify-between mb-4"
                whileHover={{ x: 4 }}
              >
                <h3 className="text-sm font-semibold text-grid-text flex items-center gap-2">
                  <Search className="w-4 h-4 text-[#ff6b8a]" />
                  {t('diagnosisPanel.similarFaults') || 'Similar Historical Faults'}
                </h3>
                <motion.div
                  animate={{ rotate: showSimilarSection ? 180 : 0 }}
                  transition={{ duration: 0.3 }}
                >
                  <ChevronDown className="w-4 h-4 text-grid-muted" />
                </motion.div>
              </motion.button>

              <AnimatePresence>
                {showSimilarSection && activeFault && (
                  <motion.div
                    className="space-y-2"
                    variants={containerVariants}
                    initial="hidden"
                    animate="visible"
                    exit="hidden"
                  >
                    {similarFaults.map((similar) => (
                      <SimilarFaultCard
                        key={similar.id}
                        fault={similar}
                        onClick={() => setShowSimilarFaults(false)}
                      />
                    ))}
                  </motion.div>
                )}
              </AnimatePresence>
            </motion.div>
          </div>

          {/* Sidebar */}
          <motion.div
            className="space-y-6"
            variants={itemVariants}
          >
            {/* Filter Bar */}
            <FilterBar
              searchValue={search}
              onSearchChange={setSearch}
              searchPlaceholder={t('diagnosisPanel.searchPlaceholder')}
              filters={[
                {
                  key: 'status',
                  label: t('diagnosisPanel.status') || 'Status',
                  value: statusFilter,
                  onChange: (value) => setStatusFilter(value as FaultStatus | "all"),
                  options: [
                    { value: 'all', label: t('diagnosisPanel.allStatus') },
                    { value: 'detected', label: t('diagnosisPanel.detected') },
                    { value: 'analyzing', label: t('diagnosisPanel.analyzing') },
                    { value: 'diagnosed', label: t('diagnosisPanel.diagnosed') },
                    { value: 'resolved', label: t('diagnosisPanel.resolved') },
                  ],
                },
              ]}
            />

            {/* Fault List */}
            <div className="panel p-4">
              <h3 className="text-sm font-semibold text-grid-text mb-3 flex items-center gap-2">
                <ClipboardList className="w-4 h-4 text-[#ff6b8a]" />
                {t('diagnosisPanel.faultList') || 'All Diagnoses'}
              </h3>
              <motion.div
                className="space-y-2 max-h-[600px] overflow-y-auto custom-scrollbar"
                variants={containerVariants}
                initial="hidden"
                animate="visible"
              >
                {filteredFaults.length === 0 && (
                  <motion.div
                    className="text-sm text-grid-muted text-center py-8"
                    variants={itemVariants}
                  >
                    <Search className="w-8 h-8 mx-auto mb-2 opacity-30" />
                    {t('diagnosisPanel.noDiagnosisRecords')}
                  </motion.div>
                )}
                {filteredFaults.map((fault) => {
                  const severity = severityStyles[fault.severity];
                  const Icon = severity.icon;
                  const StatusIcon = statusIcons[fault.status];
                  const isSelected = fault.id === selectedId;
                  return (
                    <motion.button
                      key={fault.id}
                      variants={itemVariants}
                      onClick={() => handleSelect(fault.id)}
                      className={`w-full text-left p-3 rounded-lg border transition-all ${
                        isSelected
                          ? "border-[#ff6b8a]/60 bg-[#ff6b8a]/10 shadow-md shadow-[#ff6b8a]/10"
                          : "border-grid-border bg-grid-bg/40 hover:border-[#ff6b8a]/40"
                      }`}
                      whileHover={{ scale: 1.02, x: 4 }}
                      whileTap={{ scale: 0.98 }}
                    >
                      <div className="flex items-center justify-between mb-1">
                        <div className="flex items-center gap-2">
                          <Icon className="w-3 h-3" style={{ color: severity.color }} />
                          <span className={`text-xs px-1.5 py-0.5 rounded border ${severity.badge}`}>
                            {t(severity.labelKey)}
                          </span>
                        </div>
                        <StatusIcon className="w-3 h-3 text-grid-muted" />
                      </div>
                      <div className="text-sm text-grid-text font-medium mb-1 line-clamp-1">
                        {fault.faultType}
                      </div>
                      <div className="text-xs text-grid-muted line-clamp-1 mb-2">
                        {fault.location}
                      </div>
                      <div className="flex items-center gap-2">
                        <div className="flex-1">
                          <ConfidenceBar value={fault.confidence} showLabel={false} size="small" />
                        </div>
                        <span className="text-xs font-mono text-grid-muted">
                          {(fault.confidence * 100).toFixed(0)}%
                        </span>
                      </div>
                    </motion.button>
                  );
                })}
              </motion.div>
            </div>

            {/* Topology Overlay */}
            <TopologyOverlay fault={activeFault} t={t} />
          </motion.div>
        </div>

        {/* Feedback Modal */}
        <AnimatePresence>
          {showFeedback && (
            <motion.div
              className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center z-50"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              onClick={() => setShowFeedback(false)}
            >
              <motion.div
                className="panel p-6 w-full max-w-md border-2 border-[#ff6b8a]/30"
                initial={{ scale: 0.9, y: 20 }}
                animate={{ scale: 1, y: 0 }}
                exit={{ scale: 0.9, y: 20 }}
                onClick={(e) => e.stopPropagation()}
              >
                <div className="flex items-center gap-3 mb-4">
                  <div className="p-2 rounded-lg bg-[#ff6b8a]/20">
                    <CheckCircle2 className="w-5 h-5 text-[#ff6b8a]" />
                  </div>
                  <div>
                    <h3 className="text-lg font-display font-bold text-grid-text">
                      {t('diagnosisPanel.outcomeFeedback')}
                    </h3>
                    <p className="text-sm text-grid-muted">
                      {t('diagnosisPanel.confirmDiagnosis')}
                    </p>
                  </div>
                </div>

                <div className="flex gap-2 mb-4">
                  <motion.button
                    onClick={() => setFeedbackResult("correct")}
                    className={`flex-1 btn-secondary btn-sm flex items-center justify-center gap-2 ${
                      feedbackResult === "correct" ? "bg-emerald-500/20 border-emerald-500/50" : ""
                    }`}
                    whileHover={{ scale: 1.02 }}
                    whileTap={{ scale: 0.98 }}
                  >
                    <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                    {t('diagnosisPanel.correct')}
                  </motion.button>
                  <motion.button
                    onClick={() => setFeedbackResult("incorrect")}
                    className={`flex-1 btn-secondary btn-sm flex items-center justify-center gap-2 ${
                      feedbackResult === "incorrect" ? "bg-red-500/20 border-red-500/50" : ""
                    }`}
                    whileHover={{ scale: 1.02 }}
                    whileTap={{ scale: 0.98 }}
                  >
                    <AlertTriangle className="w-4 h-4 text-red-400" />
                    {t('diagnosisPanel.incorrect')}
                  </motion.button>
                </div>

                <textarea
                  value={feedbackNotes}
                  onChange={(event) => setFeedbackNotes(event.target.value)}
                  className="w-full h-24 bg-grid-bg/60 border border-grid-border rounded-lg p-3 text-sm text-grid-text focus:border-[#ff6b8a]/50 focus:ring-1 focus:ring-[#ff6b8a]/30 transition-all"
                  placeholder={t('diagnosisPanel.optionalNotes')}
                />

                <div className="mt-4 flex items-center justify-between">
                  <span className="text-xs text-grid-muted">{feedbackNotes.length} {t('diagnosisPanel.chars')}</span>
                  <div className="flex items-center gap-2">
                    <motion.button
                      onClick={() => setShowFeedback(false)}
                      className="btn-ghost btn-sm"
                      whileHover={{ scale: 1.05 }}
                    >
                      {t('common.cancel')}
                    </motion.button>
                    <motion.button
                      onClick={() => setShowFeedback(false)}
                      className="btn-primary btn-sm"
                      whileHover={{ scale: 1.05 }}
                      whileTap={{ scale: 0.95 }}
                      style={{
                        background: `linear-gradient(135deg, ${FCDS_CORAL}, #ff8fa3)`,
                        borderColor: FCDS_CORAL
                      }}
                    >
                      {t('common.submit')}
                    </motion.button>
                  </div>
                </div>
              </motion.div>
            </motion.div>
          )}
        </AnimatePresence>

        {/* Loading Indicator */}
        <AnimatePresence>
          {isLoadingDiagnosis && (
            <motion.div
              className="fixed bottom-6 right-6 panel px-4 py-3 flex items-center gap-2 border border-[#ff6b8a]/30"
              initial={{ opacity: 0, y: 20, scale: 0.9 }}
              animate={{ opacity: 1, y: 0, scale: 1 }}
              exit={{ opacity: 0, y: 20, scale: 0.9 }}
            >
              <motion.div
                animate={{ rotate: 360 }}
                transition={{ duration: 1, repeat: Infinity, ease: "linear" }}
              >
                <Activity className="w-4 h-4 text-[#ff6b8a]" />
              </motion.div>
              <span className="text-xs text-grid-muted">{t('diagnosisPanel.loadingHistory')}</span>
            </motion.div>
          )}
        </AnimatePresence>

        {/* Similar Faults Modal */}
        <AnimatePresence>
          {showSimilarFaults && activeFault && (
            <motion.div
              className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center z-50"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              onClick={() => setShowSimilarFaults(false)}
            >
              <motion.div
                className="panel p-6 w-full max-w-lg border-2 border-[#ff6b8a]/30"
                initial={{ scale: 0.9, y: 20 }}
                animate={{ scale: 1, y: 0 }}
                exit={{ scale: 0.9, y: 20 }}
                onClick={(e) => e.stopPropagation()}
              >
                <div className="flex items-center justify-between mb-4">
                  <h3 className="text-lg font-display font-bold text-grid-text flex items-center gap-2">
                    <Search className="w-5 h-5 text-[#ff6b8a]" />
                    {t('diagnosisPanel.similarFaults') || 'Similar Faults'}
                  </h3>
                  <motion.button
                    onClick={() => setShowSimilarFaults(false)}
                    className="text-grid-muted hover:text-grid-text p-1 rounded-lg hover:bg-grid-border/30"
                    whileHover={{ scale: 1.1 }}
                    whileTap={{ scale: 0.9 }}
                  >
                    <XCircle className="w-5 h-5" />
                  </motion.button>
                </div>
                <p className="text-sm text-grid-muted mb-4">
                  {t('diagnosisPanel.similarFaultsDesc') || 'Historical faults similar to:'}{' '}
                  <span className="text-[#ff6b8a] font-medium">{activeFault.faultType}</span>
                </p>

                <motion.div
                  className="space-y-3 max-h-80 overflow-y-auto custom-scrollbar"
                  variants={containerVariants}
                  initial="hidden"
                  animate="visible"
                >
                  {similarFaults.map((similar) => (
                    <SimilarFaultCard
                      key={similar.id}
                      fault={similar}
                      onClick={() => setShowSimilarFaults(false)}
                    />
                  ))}
                </motion.div>

                <div className="mt-4 flex justify-end">
                  <motion.button
                    onClick={() => setShowSimilarFaults(false)}
                    className="btn-secondary btn-sm"
                    whileHover={{ scale: 1.05 }}
                    whileTap={{ scale: 0.95 }}
                  >
                    {t('common.close') || 'Close'}
                  </motion.button>
                </div>
              </motion.div>
            </motion.div>
          )}
        </AnimatePresence>
      </motion.div>
    </div>
  );
}

export default DiagnosisPanel;
