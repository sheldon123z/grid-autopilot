// ============================================
// Grid AutoPilot - FCDS Decision Center
// Electric Control Room v3.0 - Coral Red (#ff6b8a)
// ============================================

import { useEffect, useMemo, useState, useCallback } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  Activity,
  AlertTriangle,
  Brain,
  CheckCircle2,
  ChevronDown,
  ChevronRight,
  Clock,
  ClipboardCheck,
  GitBranch,
  Loader2,
  PlayCircle,
  RefreshCw,
  Shield,
  ShieldCheck,
  SplitSquareVertical,
  Target,
  Timer,
  TrendingUp,
  Wand2,
  X,
  XCircle,
  Zap,
} from "lucide-react";
import { DecisionExplainer } from "../../components/DecisionExplainer";
import { useDecisionStore } from "../../stores";
import { useLocale } from "../../hooks/useLocale";
import { PageHeader } from "../../components/ui/PageHeader";
import { StatCard, StatGrid } from "../../components/ui/StatCard";
import { AnimatedGrid } from "../../components/effects";
import { useMobile } from "../../hooks/useMobile";

// ============================================
// Types & Interfaces
// ============================================

interface DecisionActionView {
  id: string;
  order: number;
  titleKey: string;
  target: string;
  status: "pending" | "running" | "completed" | "blocked";
  estimatedTime?: string;
  riskLevel?: "low" | "medium" | "high";
}

// ============================================
// Constants
// ============================================

const FCDS_CORAL = "#ff6b8a";
const FCDS_CORAL_RGB = "255, 107, 138";

const mockActions: DecisionActionView[] = [
  {
    id: "act-1",
    order: 1,
    titleKey: "decisionCenter.openBreaker",
    target: "CB-110-09",
    status: "completed",
    estimatedTime: "2s",
    riskLevel: "low",
  },
  {
    id: "act-2",
    order: 2,
    titleKey: "decisionCenter.transferLoad",
    target: "Feeder F-07",
    status: "running",
    estimatedTime: "15s",
    riskLevel: "medium",
  },
  {
    id: "act-3",
    order: 3,
    titleKey: "decisionCenter.startGenerator",
    target: "GEN-02",
    status: "pending",
    estimatedTime: "30s",
    riskLevel: "high",
  },
  {
    id: "act-4",
    order: 4,
    titleKey: "decisionCenter.dispatchInspection",
    target: "Substation A",
    status: "blocked",
    estimatedTime: "5min",
    riskLevel: "low",
  },
];

const statusKeys: Record<DecisionActionView["status"], string> = {
  pending: "decisionCenter.pending",
  running: "decisionCenter.running",
  completed: "decisionCenter.completed",
  blocked: "decisionCenter.blocked",
};

const statusStyles: Record<DecisionActionView["status"], { bg: string; text: string; glow: string }> = {
  pending: {
    bg: "bg-gray-500/20",
    text: "text-gray-400",
    glow: "shadow-gray-500/20",
  },
  running: {
    bg: "bg-[#ff6b8a]/20",
    text: "text-[#ff6b8a]",
    glow: "shadow-[#ff6b8a]/30",
  },
  completed: {
    bg: "bg-emerald-500/20",
    text: "text-emerald-400",
    glow: "shadow-emerald-500/30",
  },
  blocked: {
    bg: "bg-red-500/20",
    text: "text-red-400",
    glow: "shadow-red-500/30",
  },
};

const riskColors: Record<string, { bg: string; text: string; border: string }> = {
  low: { bg: "bg-emerald-500/10", text: "text-emerald-400", border: "border-emerald-500/30" },
  medium: { bg: "bg-amber-500/10", text: "text-amber-400", border: "border-amber-500/30" },
  high: { bg: "bg-red-500/10", text: "text-red-400", border: "border-red-500/30" },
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
  visible: { opacity: 1, y: 0, transition: { duration: 0.4 } },
};

const cardVariants = {
  hidden: { opacity: 0, scale: 0.95 },
  visible: { opacity: 1, scale: 1 },
  hover: { scale: 1.02, transition: { duration: 0.2 } },
};

const pulseVariants = {
  initial: { scale: 1, opacity: 0.5 },
  animate: {
    scale: [1, 1.4, 1],
    opacity: [0.5, 0.2, 0.5],
    transition: { duration: 2, repeat: Infinity, ease: "easeInOut" },
  },
};

const glowVariants = {
  initial: { boxShadow: `0 0 0px rgba(${FCDS_CORAL_RGB}, 0)` },
  animate: {
    boxShadow: [
      `0 0 10px rgba(${FCDS_CORAL_RGB}, 0.3)`,
      `0 0 25px rgba(${FCDS_CORAL_RGB}, 0.5)`,
      `0 0 10px rgba(${FCDS_CORAL_RGB}, 0.3)`,
    ],
    transition: { duration: 2, repeat: Infinity, ease: "easeInOut" },
  },
};

// ============================================
// Timeline Node Component
// ============================================

interface TimelineNodeProps {
  action: DecisionActionView;
  isLast: boolean;
  t: (key: string) => string;
}

function TimelineNode({ action, isLast, t }: TimelineNodeProps) {
  const status = statusStyles[action.status];
  const risk = action.riskLevel ? riskColors[action.riskLevel] : null;
  const isActive = action.status === "running";

  const Icon =
    action.status === "completed"
      ? CheckCircle2
      : action.status === "running"
      ? Loader2
      : action.status === "blocked"
      ? XCircle
      : Clock;

  return (
    <motion.div
      variants={itemVariants}
      className="relative group"
    >
      {/* Connection Line */}
      {!isLast && (
        <div className="absolute left-[18px] top-12 w-0.5 h-[calc(100%-24px)] overflow-hidden">
          <motion.div
            className={`w-full h-full ${
              action.status === "completed" ? "bg-emerald-500/50" : "bg-grid-border"
            }`}
            initial={{ scaleY: 0 }}
            animate={{ scaleY: 1 }}
            transition={{ duration: 0.5, delay: 0.2 }}
          />
          {action.status === "running" && (
            <motion.div
              className="absolute inset-0 w-full bg-gradient-to-b from-[#ff6b8a] to-transparent"
              animate={{ y: ["-100%", "100%"] }}
              transition={{ duration: 1.5, repeat: Infinity, ease: "linear" }}
            />
          )}
        </div>
      )}

      <div className="flex items-start gap-4">
        {/* Node Icon */}
        <div className="relative z-10">
          {isActive && (
            <motion.div
              className="absolute -inset-2 rounded-full bg-[#ff6b8a]/20"
              variants={pulseVariants}
              initial="initial"
              animate="animate"
            />
          )}
          <motion.div
            className={`
              relative w-9 h-9 rounded-xl flex items-center justify-center
              border-2 transition-all duration-300
              ${status.bg} ${status.glow}
              ${isActive ? "border-[#ff6b8a]" : "border-grid-border"}
            `}
            variants={isActive ? glowVariants : undefined}
            initial="initial"
            animate={isActive ? "animate" : undefined}
          >
            <Icon
              className={`w-4 h-4 ${status.text} ${
                action.status === "running" ? "animate-spin" : ""
              }`}
            />
          </motion.div>
        </div>

        {/* Content */}
        <div className="flex-1 min-w-0 pb-6">
          <motion.div
            className={`
              panel p-4 rounded-xl border transition-all duration-300
              ${isActive ? "border-[#ff6b8a]/50 bg-[#ff6b8a]/5" : "border-grid-border hover:border-grid-border/80"}
              group-hover:shadow-lg group-hover:shadow-black/20
            `}
            whileHover={{ x: 4 }}
          >
            <div className="flex items-start justify-between gap-3">
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2 mb-1">
                  <span className="text-sm font-semibold text-grid-text">
                    {t(action.titleKey)}
                  </span>
                  <span
                    className={`
                      px-2 py-0.5 rounded-full text-2xs font-medium
                      ${status.bg} ${status.text}
                    `}
                  >
                    {t(statusKeys[action.status])}
                  </span>
                </div>
                <div className="flex items-center gap-3 text-xs text-grid-muted">
                  <span className="flex items-center gap-1">
                    <Target className="w-3 h-3" />
                    {action.target}
                  </span>
                  {action.estimatedTime && (
                    <span className="flex items-center gap-1">
                      <Timer className="w-3 h-3" />
                      {action.estimatedTime}
                    </span>
                  )}
                </div>
              </div>

              {/* Risk Indicator */}
              {risk && (
                <div
                  className={`
                    px-2 py-1 rounded-lg text-2xs font-medium border
                    ${risk.bg} ${risk.text} ${risk.border}
                  `}
                >
                  {action.riskLevel?.toUpperCase()}
                </div>
              )}
            </div>
          </motion.div>
        </div>
      </div>
    </motion.div>
  );
}

// ============================================
// Decision Card Component
// ============================================

interface DecisionCardProps {
  alternative: {
    id: string;
    description: string;
    score: number;
    pros: string[];
    cons: string[];
  };
  index: number;
  isRecommended: boolean;
  t: (key: string) => string;
}

function DecisionCard({ alternative, index, isRecommended, t }: DecisionCardProps) {
  return (
    <motion.div
      variants={cardVariants}
      initial="hidden"
      animate="visible"
      whileHover="hover"
      className={`
        relative panel p-5 rounded-xl border-2 transition-all duration-300 overflow-hidden
        ${isRecommended
          ? "border-[#ff6b8a]/60 bg-gradient-to-br from-[#ff6b8a]/10 via-transparent to-transparent"
          : "border-grid-border bg-grid-bg/40 hover:border-grid-border/80"
        }
      `}
    >
      {/* Recommended Glow Effect */}
      {isRecommended && (
        <>
          <div className="absolute top-0 right-0 w-32 h-32 bg-[#ff6b8a]/10 blur-3xl rounded-full -translate-y-1/2 translate-x-1/2" />
          <motion.div
            className="absolute inset-0 pointer-events-none"
            style={{
              background: `linear-gradient(135deg, rgba(${FCDS_CORAL_RGB}, 0.1) 0%, transparent 50%)`,
            }}
            animate={{
              opacity: [0.3, 0.6, 0.3],
            }}
            transition={{ duration: 3, repeat: Infinity, ease: "easeInOut" }}
          />
        </>
      )}

      {/* Header */}
      <div className="relative flex items-center justify-between mb-4">
        <span className="text-lg text-grid-text font-display font-bold">
          {t("decisionCenter.plan") || "Plan"} {index + 1}
        </span>
        {isRecommended && (
          <motion.span
            className="px-3 py-1 rounded-lg bg-[#ff6b8a]/20 text-[#ff6b8a] text-xs font-bold border border-[#ff6b8a]/30"
            animate={{
              boxShadow: [
                `0 0 10px rgba(${FCDS_CORAL_RGB}, 0.2)`,
                `0 0 20px rgba(${FCDS_CORAL_RGB}, 0.4)`,
                `0 0 10px rgba(${FCDS_CORAL_RGB}, 0.2)`,
              ],
            }}
            transition={{ duration: 2, repeat: Infinity, ease: "easeInOut" }}
          >
            {t("decisionCenter.recommended") || "RECOMMENDED"}
          </motion.span>
        )}
      </div>

      {/* Description */}
      <p className="relative text-sm text-grid-text mb-4">{alternative.description}</p>

      {/* Score Bar */}
      <div className="relative flex items-center gap-3 mb-5">
        <div className="flex-1 h-2.5 rounded-full bg-grid-panel overflow-hidden">
          <motion.div
            className={`h-full rounded-full ${
              alternative.score >= 80
                ? "bg-gradient-to-r from-emerald-500 to-emerald-400"
                : alternative.score >= 60
                ? "bg-gradient-to-r from-amber-500 to-amber-400"
                : "bg-gradient-to-r from-red-500 to-red-400"
            }`}
            initial={{ width: 0 }}
            animate={{ width: `${alternative.score}%` }}
            transition={{ duration: 1, delay: 0.2, ease: "easeOut" }}
          />
        </div>
        <span className="text-sm font-mono font-bold text-grid-text w-16 text-right">
          {alternative.score}/100
        </span>
      </div>

      {/* Pros & Cons */}
      <div className="relative space-y-4">
        <div>
          <div className="text-xs font-semibold text-emerald-400 mb-2 flex items-center gap-1.5">
            <CheckCircle2 className="w-3.5 h-3.5" />
            {t("decisionCenter.pros")}
          </div>
          <ul className="space-y-1.5">
            {alternative.pros.map((pro, i) => (
              <motion.li
                key={i}
                initial={{ opacity: 0, x: -10 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: 0.3 + i * 0.1 }}
                className="flex items-start gap-2 text-sm text-grid-text"
              >
                <ChevronRight className="w-3.5 h-3.5 text-emerald-400 mt-0.5 flex-shrink-0" />
                <span>{pro}</span>
              </motion.li>
            ))}
          </ul>
        </div>
        <div>
          <div className="text-xs font-semibold text-red-400 mb-2 flex items-center gap-1.5">
            <XCircle className="w-3.5 h-3.5" />
            {t("decisionCenter.cons")}
          </div>
          <ul className="space-y-1.5">
            {alternative.cons.map((con, i) => (
              <motion.li
                key={i}
                initial={{ opacity: 0, x: -10 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: 0.5 + i * 0.1 }}
                className="flex items-start gap-2 text-sm text-grid-text"
              >
                <ChevronRight className="w-3.5 h-3.5 text-red-400 mt-0.5 flex-shrink-0" />
                <span>{con}</span>
              </motion.li>
            ))}
          </ul>
        </div>
      </div>
    </motion.div>
  );
}

// ============================================
// Execution Confirmation Modal
// ============================================

interface ExecutionModalProps {
  isOpen: boolean;
  onClose: () => void;
  onConfirm: () => void;
  t: (key: string) => string;
}

function ExecutionModal({ isOpen, onClose, onConfirm, t }: ExecutionModalProps) {
  const [countdown, setCountdown] = useState(5);
  const [isExecuting, setIsExecuting] = useState(false);

  useEffect(() => {
    if (!isOpen) {
      setCountdown(5);
      setIsExecuting(false);
    }
  }, [isOpen]);

  const handleConfirm = () => {
    setIsExecuting(true);
    const timer = setInterval(() => {
      setCountdown((prev) => {
        if (prev <= 1) {
          clearInterval(timer);
          onConfirm();
          return 0;
        }
        return prev - 1;
      });
    }, 1000);
  };

  return (
    <AnimatePresence>
      {isOpen && (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          className="fixed inset-0 bg-black/80 backdrop-blur-sm flex items-center justify-center z-50 p-6"
          onClick={onClose}
        >
          <motion.div
            initial={{ scale: 0.9, opacity: 0, y: 20 }}
            animate={{ scale: 1, opacity: 1, y: 0 }}
            exit={{ scale: 0.9, opacity: 0, y: 20 }}
            transition={{ type: "spring", damping: 25, stiffness: 300 }}
            className="relative w-full max-w-md overflow-hidden"
            onClick={(e) => e.stopPropagation()}
          >
            {/* Glass Panel */}
            <div
              className="
                relative rounded-2xl border border-[#ff6b8a]/30
                bg-gradient-to-br from-grid-bg/95 via-grid-bg/90 to-[#ff6b8a]/5
                backdrop-blur-xl shadow-2xl shadow-black/50
              "
            >
              {/* Animated Border Glow */}
              <motion.div
                className="absolute -inset-px rounded-2xl pointer-events-none"
                style={{
                  background: `linear-gradient(135deg, rgba(${FCDS_CORAL_RGB}, 0.3), transparent, rgba(${FCDS_CORAL_RGB}, 0.3))`,
                  backgroundSize: "200% 200%",
                }}
                animate={{
                  backgroundPosition: ["0% 0%", "100% 100%", "0% 0%"],
                }}
                transition={{ duration: 4, repeat: Infinity, ease: "linear" }}
              />

              <div className="relative p-6">
                {/* Header */}
                <div className="flex items-center justify-between mb-6">
                  <div className="flex items-center gap-3">
                    <div className="p-2.5 rounded-xl bg-[#ff6b8a]/20 border border-[#ff6b8a]/30">
                      <Shield className="w-5 h-5 text-[#ff6b8a]" />
                    </div>
                    <div>
                      <h3 className="text-lg font-display font-bold text-grid-text">
                        {t("decisionCenter.confirmExecution") || "Confirm Execution"}
                      </h3>
                      <p className="text-xs text-grid-muted">
                        {t("decisionCenter.safetyVerification") || "Safety verification required"}
                      </p>
                    </div>
                  </div>
                  <button
                    onClick={onClose}
                    className="p-2 rounded-lg text-grid-muted hover:text-grid-text hover:bg-grid-panel transition-colors"
                  >
                    <X className="w-5 h-5" />
                  </button>
                </div>

                {/* Warning Message */}
                <div className="mb-6 p-4 rounded-xl bg-amber-500/10 border border-amber-500/30">
                  <div className="flex items-start gap-3">
                    <AlertTriangle className="w-5 h-5 text-amber-400 flex-shrink-0 mt-0.5" />
                    <div>
                      <p className="text-sm text-amber-200 font-medium mb-1">
                        {t("decisionCenter.irreversibleAction") || "This action may be irreversible"}
                      </p>
                      <p className="text-xs text-amber-200/70">
                        {t("decisionCenter.verifyBeforeProceeding") || "Please verify all parameters before proceeding with execution."}
                      </p>
                    </div>
                  </div>
                </div>

                {/* Countdown / Execute Button */}
                <div className="space-y-4">
                  {isExecuting ? (
                    <div className="text-center py-4">
                      <motion.div
                        className="relative w-24 h-24 mx-auto mb-4"
                        animate={{ rotate: 360 }}
                        transition={{ duration: 2, repeat: Infinity, ease: "linear" }}
                      >
                        {/* Outer Ring */}
                        <svg className="w-full h-full -rotate-90">
                          <circle
                            cx="48"
                            cy="48"
                            r="44"
                            fill="none"
                            stroke="rgba(255, 107, 138, 0.2)"
                            strokeWidth="4"
                          />
                          <motion.circle
                            cx="48"
                            cy="48"
                            r="44"
                            fill="none"
                            stroke={FCDS_CORAL}
                            strokeWidth="4"
                            strokeLinecap="round"
                            initial={{ pathLength: 1 }}
                            animate={{ pathLength: countdown / 5 }}
                            transition={{ duration: 1, ease: "linear" }}
                            style={{
                              strokeDasharray: "276.46",
                              filter: `drop-shadow(0 0 10px rgba(${FCDS_CORAL_RGB}, 0.5))`,
                            }}
                          />
                        </svg>
                        {/* Countdown Number */}
                        <div className="absolute inset-0 flex items-center justify-center">
                          <motion.span
                            key={countdown}
                            initial={{ scale: 1.5, opacity: 0 }}
                            animate={{ scale: 1, opacity: 1 }}
                            className="text-3xl font-display font-bold text-[#ff6b8a]"
                          >
                            {countdown}
                          </motion.span>
                        </div>
                      </motion.div>
                      <p className="text-sm text-grid-muted">
                        {t("decisionCenter.executingIn") || "Executing in"} {countdown}s...
                      </p>
                      <button
                        onClick={onClose}
                        className="mt-4 px-6 py-2 rounded-lg border border-grid-border text-grid-muted hover:text-grid-text hover:bg-grid-panel transition-colors"
                      >
                        {t("common.cancel")}
                      </button>
                    </div>
                  ) : (
                    <div className="flex items-center gap-3">
                      <button
                        onClick={onClose}
                        className="flex-1 px-4 py-3 rounded-xl border border-grid-border text-grid-muted hover:text-grid-text hover:bg-grid-panel transition-colors"
                      >
                        {t("common.cancel")}
                      </button>
                      <motion.button
                        onClick={handleConfirm}
                        className="
                          flex-1 px-4 py-3 rounded-xl
                          bg-gradient-to-r from-[#ff6b8a] to-[#ff8fa8]
                          text-white font-semibold
                          flex items-center justify-center gap-2
                        "
                        whileHover={{ scale: 1.02 }}
                        whileTap={{ scale: 0.98 }}
                        animate={{
                          boxShadow: [
                            `0 0 20px rgba(${FCDS_CORAL_RGB}, 0.3)`,
                            `0 0 30px rgba(${FCDS_CORAL_RGB}, 0.5)`,
                            `0 0 20px rgba(${FCDS_CORAL_RGB}, 0.3)`,
                          ],
                        }}
                        transition={{ duration: 2, repeat: Infinity, ease: "easeInOut" }}
                      >
                        <PlayCircle className="w-4 h-4" />
                        {t("decisionCenter.execute") || "Execute"}
                      </motion.button>
                    </div>
                  )}
                </div>
              </div>
            </div>
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}

// ============================================
// Decision Center Page
// ============================================

export function DecisionCenter() {
  const { t } = useLocale();
  const {
    explanation,
    isEvaluating,
    error,
    useMockData,
    evaluateSituation,
    setUseMockData,
  } = useDecisionStore();

  const [showCounterfactual, setShowCounterfactual] = useState(false);
  const [counterfactualInput, setCounterfactualInput] = useState("");
  const [counterfactualResult, setCounterfactualResult] = useState<string | null>(null);
  const [showComparison, setShowComparison] = useState(false);
  const [showExplanation, setShowExplanation] = useState(true);
  const [showExecutionModal, setShowExecutionModal] = useState(false);

  useEffect(() => {
    setUseMockData(true);
    evaluateSituation();
  }, [evaluateSituation, setUseMockData]);

  const actions = useMemo(() => mockActions, []);
  const alternatives = explanation?.alternatives ?? [];

  const handleCounterfactual = useCallback(() => {
    if (!counterfactualInput.trim()) return;
    setCounterfactualResult(
      `If we execute: "${counterfactualInput}", predicted risk reduces by ~12% but extends recovery time by 8 minutes.`
    );
  }, [counterfactualInput]);

  const handleExecute = useCallback(() => {
    setShowExecutionModal(false);
    // Trigger execution logic here
  }, []);

  // Decision tree steps with FCDS coral theming
  const decisionSteps = useMemo(() => [
    { key: "decisionCenter.detectFault", icon: AlertTriangle, color: "orange" },
    { key: "decisionCenter.assessStability", icon: Activity, color: "cyan" },
    { key: "decisionCenter.optimizeSwitching", icon: SplitSquareVertical, color: "purple" },
    { key: "decisionCenter.validateConstraints", icon: ShieldCheck, color: "emerald" },
    { key: "decisionCenter.dispatchExecution", icon: PlayCircle, color: "pink" },
  ], []);

  return (
    <motion.div
      variants={containerVariants}
      initial="hidden"
      animate="visible"
      className="relative space-y-6 min-h-screen"
    >
      {/* Background Effects */}
      <AnimatedGrid
        opacity={0.015}
        color={`rgba(${FCDS_CORAL_RGB}, VAR)`}
        animate={true}
      />

      {/* Gradient Overlay */}
      <div
        className="fixed inset-0 pointer-events-none"
        style={{
          background: `radial-gradient(ellipse at top right, rgba(${FCDS_CORAL_RGB}, 0.05) 0%, transparent 50%),
                       radial-gradient(ellipse at bottom left, rgba(${FCDS_CORAL_RGB}, 0.03) 0%, transparent 50%)`,
        }}
      />

      {/* Page Header */}
      <div className="relative z-10">
        <PageHeader
          icon={<Brain className="w-6 h-6" />}
          title={t("decisionCenter.title")}
          subtitle={t("decisionCenter.subtitle")}
          platform="fcds"
          badge={useMockData ? { text: t("decisionCenter.mockData"), variant: "warning" } : undefined}
          actions={
            <div className="flex items-center gap-2">
              <motion.button
                onClick={() => setShowComparison(true)}
                className="btn-secondary btn-sm flex items-center gap-2"
                whileHover={{ scale: 1.02 }}
                whileTap={{ scale: 0.98 }}
              >
                <GitBranch className="w-4 h-4" />
                {t("decisionCenter.compare") || "Compare"}
              </motion.button>
              <motion.button
                onClick={() => evaluateSituation()}
                className="btn-secondary btn-sm"
                whileHover={{ scale: 1.05 }}
                whileTap={{ scale: 0.95 }}
              >
                <RefreshCw className={`w-4 h-4 ${isEvaluating ? "animate-spin" : ""}`} />
              </motion.button>
            </div>
          }
        />
      </div>

      {/* Error Display */}
      <AnimatePresence>
        {error && !explanation && (
          <motion.div
            initial={{ opacity: 0, y: -10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -10 }}
            className="relative z-10 panel p-4 border border-orange-500/30 bg-orange-500/10"
          >
            <div className="flex items-center gap-2 text-orange-400 text-sm">
              <XCircle className="w-4 h-4" />
              {error}
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Decision Stats */}
      {explanation && (
        <motion.div variants={itemVariants} className="relative z-10">
          <StatGrid columns={4}>
            <StatCard
              icon={<Brain className="w-5 h-5" />}
              label={t("decisionCenter.confidence") || "Confidence"}
              value={`${(explanation.confidence * 100).toFixed(0)}%`}
              variant="accent"
            />
            <StatCard
              icon={<GitBranch className="w-5 h-5" />}
              label={t("decisionCenter.alternatives") || "Alternatives"}
              value={alternatives.length}
              variant="info"
            />
            <StatCard
              icon={<ClipboardCheck className="w-5 h-5" />}
              label={t("decisionCenter.actions") || "Actions"}
              value={actions.length}
              variant="warning"
            />
            <StatCard
              icon={<ShieldCheck className="w-5 h-5" />}
              label={t("decisionCenter.status") || "Status"}
              value={explanation.situationLevel}
              variant="success"
            />
          </StatGrid>
        </motion.div>
      )}

      {/* Main Content */}
      <div className="relative z-10 grid grid-cols-1 xl:grid-cols-4 gap-6">
        {/* Main Decision Tree (3 columns) */}
        <div className="xl:col-span-3 space-y-6">
          {/* Decision Tree Panel */}
          <motion.div
            variants={itemVariants}
            className="
              panel-elevated p-6 rounded-2xl
              border-2 border-[#ff6b8a]/30
              bg-gradient-to-br from-[#ff6b8a]/5 via-transparent to-transparent
              relative overflow-hidden
            "
          >
            {/* Corner Glow */}
            <div className="absolute top-0 right-0 w-64 h-64 bg-[#ff6b8a]/5 blur-3xl rounded-full -translate-y-1/2 translate-x-1/2 pointer-events-none" />

            <div className="relative flex items-center justify-between mb-6">
              <h3 className="text-lg font-display font-bold text-grid-text flex items-center gap-2">
                <SplitSquareVertical className="w-5 h-5 text-[#ff6b8a]" />
                {t("decisionCenter.decisionTree")}
              </h3>
              <motion.button
                onClick={() => setShowCounterfactual(true)}
                className="btn-secondary btn-sm flex items-center gap-2"
                whileHover={{ scale: 1.02 }}
                whileTap={{ scale: 0.98 }}
              >
                <Wand2 className="w-4 h-4" />
                {t("decisionCenter.whatIf") || "What If"}
              </motion.button>
            </div>

            {/* Tree Visualization */}
            <div className="relative space-y-4">
              {decisionSteps.map((step, index) => {
                const Icon = step.icon;
                const isCompleted = index < 3;
                const isActive = index === 3;

                const colorClasses: Record<string, { bg: string; border: string; text: string }> = {
                  orange: { bg: "bg-orange-500/20", border: "border-orange-500/60", text: "text-orange-400" },
                  cyan: { bg: "bg-cyan-500/20", border: "border-cyan-500/60", text: "text-cyan-400" },
                  purple: { bg: "bg-purple-500/20", border: "border-purple-500/60", text: "text-purple-400" },
                  emerald: { bg: "bg-emerald-500/20", border: "border-emerald-500/60", text: "text-emerald-400" },
                  pink: { bg: "bg-[#ff6b8a]/20", border: "border-[#ff6b8a]/60", text: "text-[#ff6b8a]" },
                };

                const colors = colorClasses[step.color] || colorClasses.pink;

                return (
                  <motion.div
                    key={step.key}
                    variants={itemVariants}
                    className="flex items-start gap-4"
                  >
                    <div className="flex flex-col items-center">
                      {/* Step Node */}
                      <motion.div
                        className={`
                          relative h-12 w-12 rounded-xl flex items-center justify-center border-2 transition-all
                          ${isCompleted ? `${colors.bg} ${colors.border} ${colors.text}` :
                            isActive ? `${colors.bg} ${colors.border} ${colors.text}` :
                            "bg-grid-bg/40 border-grid-border text-grid-muted"
                          }
                        `}
                        animate={isActive ? {
                          boxShadow: [
                            `0 0 0px rgba(${FCDS_CORAL_RGB}, 0)`,
                            `0 0 20px rgba(${FCDS_CORAL_RGB}, 0.4)`,
                            `0 0 0px rgba(${FCDS_CORAL_RGB}, 0)`,
                          ],
                        } : undefined}
                        transition={{ duration: 2, repeat: Infinity }}
                      >
                        {isActive && (
                          <motion.div
                            className="absolute -inset-1 rounded-xl"
                            style={{ border: `2px solid rgba(${FCDS_CORAL_RGB}, 0.3)` }}
                            animate={{ scale: [1, 1.15, 1], opacity: [0.5, 0, 0.5] }}
                            transition={{ duration: 2, repeat: Infinity }}
                          />
                        )}
                        {isCompleted ? (
                          <CheckCircle2 className="w-6 h-6" />
                        ) : (
                          <Icon className={`w-6 h-6 ${isActive ? "animate-pulse" : ""}`} />
                        )}
                      </motion.div>
                      {/* Connector Line */}
                      {index < decisionSteps.length - 1 && (
                        <div
                          className={`w-0.5 h-8 ${
                            isCompleted ? colors.bg.replace("/20", "/40") : "bg-grid-border"
                          }`}
                        />
                      )}
                    </div>
                    <div className="flex-1 pt-2">
                      <div className="text-base text-grid-text font-medium">
                        {t(step.key)}
                      </div>
                      <div className="text-xs text-grid-muted mt-1">
                        {isCompleted
                          ? t("decisionCenter.completed")
                          : isActive
                          ? t("decisionCenter.inProgress") || "In Progress"
                          : t("decisionCenter.pending")}
                      </div>
                    </div>
                    <div className="text-xs text-grid-muted pt-2 font-mono">
                      {t("decisionCenter.step")} {index + 1}
                    </div>
                  </motion.div>
                );
              })}
            </div>
          </motion.div>

          {/* Explanation Panel */}
          <motion.div variants={itemVariants} className="panel p-5 relative overflow-hidden">
            <button
              onClick={() => setShowExplanation(!showExplanation)}
              className="w-full flex items-center justify-between mb-4"
            >
              <h3 className="text-sm font-semibold text-grid-text flex items-center gap-2">
                <Brain className="w-4 h-4 text-[#ff6b8a]" />
                {t("decisionCenter.detailedExplanation") || "Detailed Explanation"}
              </h3>
              <motion.div
                animate={{ rotate: showExplanation ? 180 : 0 }}
                transition={{ duration: 0.2 }}
              >
                <ChevronDown className="w-4 h-4 text-grid-muted" />
              </motion.div>
            </button>
            <AnimatePresence>
              {showExplanation && (
                <motion.div
                  initial={{ height: 0, opacity: 0 }}
                  animate={{ height: "auto", opacity: 1 }}
                  exit={{ height: 0, opacity: 0 }}
                  transition={{ duration: 0.3 }}
                >
                  <DecisionExplainer />
                </motion.div>
              )}
            </AnimatePresence>
          </motion.div>
        </div>

        {/* Sidebar - Execution Timeline */}
        <motion.div variants={itemVariants} className="space-y-6">
          <div className="panel p-5 relative overflow-hidden">
            {/* Subtle gradient */}
            <div
              className="absolute inset-0 pointer-events-none"
              style={{
                background: `linear-gradient(135deg, rgba(${FCDS_CORAL_RGB}, 0.03) 0%, transparent 100%)`,
              }}
            />

            <div className="relative">
              <h3 className="text-sm font-semibold text-grid-text flex items-center gap-2 mb-5">
                <Clock className="w-4 h-4 text-[#ff6b8a]" />
                {t("decisionCenter.executionTimeline") || "Execution Timeline"}
              </h3>

              <motion.div
                variants={containerVariants}
                initial="hidden"
                animate="visible"
              >
                {actions.map((action, index) => (
                  <TimelineNode
                    key={action.id}
                    action={action}
                    isLast={index === actions.length - 1}
                    t={t}
                  />
                ))}
              </motion.div>
            </div>
          </div>
        </motion.div>
      </div>

      {/* Bottom Action Bar */}
      <motion.div
        variants={itemVariants}
        className="relative z-10 panel p-4 flex items-center justify-between"
      >
        <div className="flex items-center gap-3 text-sm text-grid-muted">
          <div className="flex items-center gap-1.5">
            <ShieldCheck className="w-4 h-4 text-emerald-400" />
            {t("decisionCenter.policyVersion")} 3.4.2
          </div>
          <span className="text-grid-border">|</span>
          <div className="flex items-center gap-1.5">
            <CheckCircle2 className="w-4 h-4 text-emerald-400" />
            {t("decisionCenter.decisionLogUpdated")}
          </div>
        </div>
        <div className="flex items-center gap-2">
          <motion.button
            className="btn-secondary btn-sm"
            whileHover={{ scale: 1.02 }}
            whileTap={{ scale: 0.98 }}
          >
            {t("decisionCenter.validate")}
          </motion.button>
          <motion.button
            onClick={() => setShowExecutionModal(true)}
            className="
              btn-sm flex items-center gap-2 px-4 py-2 rounded-lg
              bg-gradient-to-r from-[#ff6b8a] to-[#ff8fa8]
              text-white font-semibold
            "
            whileHover={{ scale: 1.02 }}
            whileTap={{ scale: 0.98 }}
            animate={{
              boxShadow: [
                `0 0 15px rgba(${FCDS_CORAL_RGB}, 0.2)`,
                `0 0 25px rgba(${FCDS_CORAL_RGB}, 0.4)`,
                `0 0 15px rgba(${FCDS_CORAL_RGB}, 0.2)`,
              ],
            }}
            transition={{ duration: 2, repeat: Infinity, ease: "easeInOut" }}
          >
            <CheckCircle2 className="w-4 h-4" />
            {t("decisionCenter.approvePlan")}
          </motion.button>
        </div>
      </motion.div>

      {/* Comparison Modal */}
      <AnimatePresence>
        {showComparison && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 bg-black/80 backdrop-blur-sm flex items-center justify-center z-50 p-6"
            onClick={() => setShowComparison(false)}
          >
            <motion.div
              initial={{ scale: 0.9, opacity: 0, y: 20 }}
              animate={{ scale: 1, opacity: 1, y: 0 }}
              exit={{ scale: 0.9, opacity: 0, y: 20 }}
              transition={{ type: "spring", damping: 25, stiffness: 300 }}
              className="
                relative w-full max-w-4xl max-h-[90vh] overflow-hidden rounded-2xl
                border border-[#ff6b8a]/30
                bg-gradient-to-br from-grid-bg/95 via-grid-bg/90 to-[#ff6b8a]/5
                backdrop-blur-xl
              "
              onClick={(e) => e.stopPropagation()}
            >
              {/* Animated border */}
              <motion.div
                className="absolute -inset-px rounded-2xl pointer-events-none"
                style={{
                  background: `linear-gradient(135deg, rgba(${FCDS_CORAL_RGB}, 0.3), transparent, rgba(${FCDS_CORAL_RGB}, 0.3))`,
                  backgroundSize: "200% 200%",
                }}
                animate={{
                  backgroundPosition: ["0% 0%", "100% 100%", "0% 0%"],
                }}
                transition={{ duration: 4, repeat: Infinity, ease: "linear" }}
              />

              <div className="relative p-6 overflow-y-auto max-h-[90vh]">
                <div className="flex items-center justify-between mb-6">
                  <h3 className="text-xl font-display font-bold text-grid-text flex items-center gap-2">
                    <GitBranch className="w-6 h-6 text-[#ff6b8a]" />
                    {t("decisionCenter.planComparison")}
                  </h3>
                  <button
                    onClick={() => setShowComparison(false)}
                    className="p-2 rounded-lg hover:bg-grid-panel transition-colors"
                  >
                    <X className="w-5 h-5 text-grid-muted" />
                  </button>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  {alternatives.length === 0 ? (
                    <div className="col-span-2 text-center text-grid-muted py-12">
                      <GitBranch className="w-12 h-12 mx-auto mb-4 opacity-30" />
                      {t("decisionCenter.noAlternatives")}
                    </div>
                  ) : (
                    alternatives.map((alt, index) => (
                      <DecisionCard
                        key={alt.id}
                        alternative={alt}
                        index={index}
                        isRecommended={index === 0}
                        t={t}
                      />
                    ))
                  )}
                </div>

                <div className="mt-6 flex justify-end">
                  <motion.button
                    onClick={() => setShowComparison(false)}
                    className="btn-primary"
                    whileHover={{ scale: 1.02 }}
                    whileTap={{ scale: 0.98 }}
                  >
                    {t("common.close")}
                  </motion.button>
                </div>
              </div>
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Counterfactual Modal */}
      <AnimatePresence>
        {showCounterfactual && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 bg-black/80 backdrop-blur-sm flex items-center justify-center z-50 p-6"
            onClick={() => setShowCounterfactual(false)}
          >
            <motion.div
              initial={{ scale: 0.9, opacity: 0, y: 20 }}
              animate={{ scale: 1, opacity: 1, y: 0 }}
              exit={{ scale: 0.9, opacity: 0, y: 20 }}
              transition={{ type: "spring", damping: 25, stiffness: 300 }}
              className="
                relative w-full max-w-lg overflow-hidden rounded-2xl
                border border-[#ff6b8a]/30
                bg-gradient-to-br from-grid-bg/95 via-grid-bg/90 to-[#ff6b8a]/5
                backdrop-blur-xl
              "
              onClick={(e) => e.stopPropagation()}
            >
              {/* Animated border */}
              <motion.div
                className="absolute -inset-px rounded-2xl pointer-events-none"
                style={{
                  background: `linear-gradient(135deg, rgba(${FCDS_CORAL_RGB}, 0.3), transparent, rgba(${FCDS_CORAL_RGB}, 0.3))`,
                  backgroundSize: "200% 200%",
                }}
                animate={{
                  backgroundPosition: ["0% 0%", "100% 100%", "0% 0%"],
                }}
                transition={{ duration: 4, repeat: Infinity, ease: "linear" }}
              />

              <div className="relative p-6">
                <div className="flex items-center justify-between mb-4">
                  <h3 className="text-lg font-display font-bold text-grid-text flex items-center gap-2">
                    <Wand2 className="w-5 h-5 text-[#ff6b8a]" />
                    {t("decisionCenter.counterfactualAnalysis")}
                  </h3>
                  <button
                    onClick={() => setShowCounterfactual(false)}
                    className="p-2 rounded-lg hover:bg-grid-panel transition-colors"
                  >
                    <X className="w-5 h-5 text-grid-muted" />
                  </button>
                </div>

                <p className="text-sm text-grid-muted mb-4">
                  {t("decisionCenter.counterfactualPrompt")}
                </p>

                <input
                  value={counterfactualInput}
                  onChange={(event) => setCounterfactualInput(event.target.value)}
                  className="
                    w-full bg-grid-bg/60 border border-grid-border rounded-xl px-4 py-3
                    text-sm text-grid-text
                    focus:outline-none focus:ring-2 focus:ring-[#ff6b8a]/40 focus:border-[#ff6b8a]/50
                    transition-all
                  "
                  placeholder={t("decisionCenter.alternativeAction")}
                  onKeyDown={(e) => e.key === "Enter" && handleCounterfactual()}
                />

                <AnimatePresence>
                  {counterfactualResult && (
                    <motion.div
                      initial={{ opacity: 0, y: 10 }}
                      animate={{ opacity: 1, y: 0 }}
                      exit={{ opacity: 0, y: 10 }}
                      className="mt-4 p-4 rounded-xl bg-[#ff6b8a]/10 border border-[#ff6b8a]/20 text-sm text-grid-text"
                    >
                      <div className="flex items-start gap-2">
                        <TrendingUp className="w-4 h-4 text-[#ff6b8a] mt-0.5 flex-shrink-0" />
                        <span>{counterfactualResult}</span>
                      </div>
                    </motion.div>
                  )}
                </AnimatePresence>

                <div className="mt-6 flex items-center justify-between">
                  <button
                    onClick={() => setShowCounterfactual(false)}
                    className="btn-ghost btn-sm"
                  >
                    {t("common.cancel")}
                  </button>
                  <motion.button
                    onClick={handleCounterfactual}
                    className="
                      btn-sm flex items-center gap-2 px-4 py-2 rounded-lg
                      bg-gradient-to-r from-[#ff6b8a] to-[#ff8fa8]
                      text-white font-semibold
                    "
                    whileHover={{ scale: 1.02 }}
                    whileTap={{ scale: 0.98 }}
                  >
                    <Zap className="w-4 h-4" />
                    {t("decisionCenter.analyze") || "Analyze"}
                  </motion.button>
                </div>
              </div>
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Execution Confirmation Modal */}
      <ExecutionModal
        isOpen={showExecutionModal}
        onClose={() => setShowExecutionModal(false)}
        onConfirm={handleExecute}
        t={t}
      />
    </motion.div>
  );
}

export default DecisionCenter;
