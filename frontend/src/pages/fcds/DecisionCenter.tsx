/**
 * Grid AutoPilot - FCDS Decision Center
 * Uses shared animations and ThemedModal components
 */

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
  XCircle,
  Zap,
} from "lucide-react";
import { DecisionExplainer } from "../../components/DecisionExplainer";
import { useDecisionStore } from "../../stores";
import { useLocale } from "../../hooks/useLocale";
import { PageHeader } from "../../components/ui/PageHeader";
import { StatCard, StatGrid } from "../../components/ui/StatCard";
import { AnimatedGrid } from "../../components/effects";
import { ThemedModal, ThemedButton } from "../../components/ui/ThemedModal";
import {
  PLATFORM_COLORS,
  containerFastVariants,
  itemVariants,
  cardVariants,
} from "../../utils/animations";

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

const colors = PLATFORM_COLORS.fcds;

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
  pending: { bg: "bg-gray-500/20", text: "text-gray-400", glow: "shadow-gray-500/20" },
  running: { bg: `bg-[${colors.primary}]/20`, text: `text-[${colors.primary}]`, glow: `shadow-[${colors.primary}]/30` },
  completed: { bg: "bg-emerald-500/20", text: "text-emerald-400", glow: "shadow-emerald-500/30" },
  blocked: { bg: "bg-red-500/20", text: "text-red-400", glow: "shadow-red-500/30" },
};

const riskColors: Record<string, { bg: string; text: string; border: string }> = {
  low: { bg: "bg-emerald-500/10", text: "text-emerald-400", border: "border-emerald-500/30" },
  medium: { bg: "bg-amber-500/10", text: "text-amber-400", border: "border-amber-500/30" },
  high: { bg: "bg-red-500/10", text: "text-red-400", border: "border-red-500/30" },
};

// ============================================
// Timeline Node Component
// ============================================

interface TimelineNodeProps {
  action: DecisionActionView;
  isLast: boolean;
  t: (key: string) => string;
}

function TimelineNode({ action, isLast, t }: TimelineNodeProps): JSX.Element {
  const status = statusStyles[action.status];
  const risk = action.riskLevel ? riskColors[action.riskLevel] : null;
  const isActive = action.status === "running";

  const Icon =
    action.status === "completed" ? CheckCircle2 :
    action.status === "running" ? Loader2 :
    action.status === "blocked" ? XCircle : Clock;

  return (
    <motion.div variants={itemVariants} className="relative group">
      {!isLast && (
        <div className="absolute left-[18px] top-12 w-0.5 h-[calc(100%-24px)] overflow-hidden">
          <motion.div
            className={`w-full h-full ${action.status === "completed" ? "bg-emerald-500/50" : "bg-grid-border"}`}
            initial={{ scaleY: 0 }}
            animate={{ scaleY: 1 }}
            transition={{ duration: 0.5, delay: 0.2 }}
          />
          {isActive && (
            <motion.div
              className={`absolute inset-0 w-full bg-gradient-to-b from-[${colors.primary}] to-transparent`}
              animate={{ y: ["-100%", "100%"] }}
              transition={{ duration: 1.5, repeat: Infinity, ease: "linear" }}
            />
          )}
        </div>
      )}

      <div className="flex items-start gap-4">
        <div className="relative z-10">
          {isActive && (
            <motion.div
              className={`absolute -inset-2 rounded-full bg-[${colors.primary}]/20`}
              animate={{ scale: [1, 1.4, 1], opacity: [0.5, 0.2, 0.5] }}
              transition={{ duration: 2, repeat: Infinity, ease: "easeInOut" }}
            />
          )}
          <motion.div
            className={`relative w-9 h-9 rounded-xl flex items-center justify-center border-2 transition-all duration-300 ${status.bg} ${status.glow} ${isActive ? `border-[${colors.primary}]` : "border-grid-border"}`}
            animate={isActive ? {
              boxShadow: [`0 0 10px rgba(${colors.primaryRgb}, 0.3)`, `0 0 25px rgba(${colors.primaryRgb}, 0.5)`, `0 0 10px rgba(${colors.primaryRgb}, 0.3)`],
            } : undefined}
            transition={{ duration: 2, repeat: Infinity, ease: "easeInOut" }}
          >
            <Icon className={`w-4 h-4 ${status.text} ${action.status === "running" ? "animate-spin" : ""}`} />
          </motion.div>
        </div>

        <div className="flex-1 min-w-0 pb-6">
          <motion.div
            className={`panel p-4 rounded-xl border transition-all duration-300 ${isActive ? `border-[${colors.primary}]/50 bg-[${colors.primary}]/5` : "border-grid-border hover:border-grid-border/80"} group-hover:shadow-lg group-hover:shadow-black/20`}
            whileHover={{ x: 4 }}
          >
            <div className="flex items-start justify-between gap-3">
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2 mb-1">
                  <span className="text-sm font-semibold text-grid-text">{t(action.titleKey)}</span>
                  <span className={`px-2 py-0.5 rounded-full text-2xs font-medium ${status.bg} ${status.text}`}>
                    {t(statusKeys[action.status])}
                  </span>
                </div>
                <div className="flex items-center gap-3 text-xs text-grid-muted">
                  <span className="flex items-center gap-1"><Target className="w-3 h-3" />{action.target}</span>
                  {action.estimatedTime && <span className="flex items-center gap-1"><Timer className="w-3 h-3" />{action.estimatedTime}</span>}
                </div>
              </div>
              {risk && (
                <div className={`px-2 py-1 rounded-lg text-2xs font-medium border ${risk.bg} ${risk.text} ${risk.border}`}>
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
  alternative: { id: string; description: string; score: number; pros: string[]; cons: string[] };
  index: number;
  isRecommended: boolean;
  t: (key: string) => string;
}

function DecisionCard({ alternative, index, isRecommended, t }: DecisionCardProps): JSX.Element {
  return (
    <motion.div
      variants={cardVariants}
      initial="hidden"
      animate="visible"
      whileHover={{ scale: 1.02, transition: { duration: 0.2 } }}
      className={`relative panel p-5 rounded-xl border-2 transition-all duration-300 overflow-hidden ${isRecommended ? `border-[${colors.primary}]/60 bg-gradient-to-br from-[${colors.primary}]/10 via-transparent to-transparent` : "border-grid-border bg-grid-bg/40 hover:border-grid-border/80"}`}
    >
      {isRecommended && (
        <>
          <div className={`absolute top-0 right-0 w-32 h-32 bg-[${colors.primary}]/10 blur-3xl rounded-full -translate-y-1/2 translate-x-1/2`} />
          <motion.div
            className="absolute inset-0 pointer-events-none"
            style={{ background: `linear-gradient(135deg, rgba(${colors.primaryRgb}, 0.1) 0%, transparent 50%)` }}
            animate={{ opacity: [0.3, 0.6, 0.3] }}
            transition={{ duration: 3, repeat: Infinity, ease: "easeInOut" }}
          />
        </>
      )}

      <div className="relative flex items-center justify-between mb-4">
        <span className="text-lg text-grid-text font-display font-bold">{t("decisionCenter.plan") || "Plan"} {index + 1}</span>
        {isRecommended && (
          <motion.span
            className={`px-3 py-1 rounded-lg bg-[${colors.primary}]/20 text-[${colors.primary}] text-xs font-bold border border-[${colors.primary}]/30`}
            animate={{ boxShadow: [`0 0 10px rgba(${colors.primaryRgb}, 0.2)`, `0 0 20px rgba(${colors.primaryRgb}, 0.4)`, `0 0 10px rgba(${colors.primaryRgb}, 0.2)`] }}
            transition={{ duration: 2, repeat: Infinity, ease: "easeInOut" }}
          >
            {t("decisionCenter.recommended") || "RECOMMENDED"}
          </motion.span>
        )}
      </div>

      <p className="relative text-sm text-grid-text mb-4">{alternative.description}</p>

      <div className="relative flex items-center gap-3 mb-5">
        <div className="flex-1 h-2.5 rounded-full bg-grid-panel overflow-hidden">
          <motion.div
            className={`h-full rounded-full ${alternative.score >= 80 ? "bg-gradient-to-r from-emerald-500 to-emerald-400" : alternative.score >= 60 ? "bg-gradient-to-r from-amber-500 to-amber-400" : "bg-gradient-to-r from-red-500 to-red-400"}`}
            initial={{ width: 0 }}
            animate={{ width: `${alternative.score}%` }}
            transition={{ duration: 1, delay: 0.2, ease: "easeOut" }}
          />
        </div>
        <span className="text-sm font-mono font-bold text-grid-text w-16 text-right">{alternative.score}/100</span>
      </div>

      <div className="relative space-y-4">
        <div>
          <div className="text-xs font-semibold text-emerald-400 mb-2 flex items-center gap-1.5">
            <CheckCircle2 className="w-3.5 h-3.5" />{t("decisionCenter.pros")}
          </div>
          <ul className="space-y-1.5">
            {alternative.pros.map((pro, i) => (
              <motion.li key={i} initial={{ opacity: 0, x: -10 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: 0.3 + i * 0.1 }} className="flex items-start gap-2 text-sm text-grid-text">
                <ChevronRight className="w-3.5 h-3.5 text-emerald-400 mt-0.5 flex-shrink-0" /><span>{pro}</span>
              </motion.li>
            ))}
          </ul>
        </div>
        <div>
          <div className="text-xs font-semibold text-red-400 mb-2 flex items-center gap-1.5">
            <XCircle className="w-3.5 h-3.5" />{t("decisionCenter.cons")}
          </div>
          <ul className="space-y-1.5">
            {alternative.cons.map((con, i) => (
              <motion.li key={i} initial={{ opacity: 0, x: -10 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: 0.5 + i * 0.1 }} className="flex items-start gap-2 text-sm text-grid-text">
                <ChevronRight className="w-3.5 h-3.5 text-red-400 mt-0.5 flex-shrink-0" /><span>{con}</span>
              </motion.li>
            ))}
          </ul>
        </div>
      </div>
    </motion.div>
  );
}

// ============================================
// Execution Countdown Component
// ============================================

interface ExecutionCountdownProps {
  countdown: number;
  onCancel: () => void;
  t: (key: string) => string;
}

function ExecutionCountdown({ countdown, onCancel, t }: ExecutionCountdownProps): JSX.Element {
  return (
    <div className="text-center py-4">
      <motion.div className="relative w-24 h-24 mx-auto mb-4" animate={{ rotate: 360 }} transition={{ duration: 2, repeat: Infinity, ease: "linear" }}>
        <svg className="w-full h-full -rotate-90">
          <circle cx="48" cy="48" r="44" fill="none" stroke={`rgba(${colors.primaryRgb}, 0.2)`} strokeWidth="4" />
          <motion.circle
            cx="48" cy="48" r="44" fill="none" stroke={colors.primary} strokeWidth="4" strokeLinecap="round"
            initial={{ pathLength: 1 }}
            animate={{ pathLength: countdown / 5 }}
            transition={{ duration: 1, ease: "linear" }}
            style={{ strokeDasharray: "276.46", filter: `drop-shadow(0 0 10px rgba(${colors.primaryRgb}, 0.5))` }}
          />
        </svg>
        <div className="absolute inset-0 flex items-center justify-center">
          <motion.span key={countdown} initial={{ scale: 1.5, opacity: 0 }} animate={{ scale: 1, opacity: 1 }} className={`text-3xl font-display font-bold text-[${colors.primary}]`}>
            {countdown}
          </motion.span>
        </div>
      </motion.div>
      <p className="text-sm text-grid-muted">{t("decisionCenter.executingIn") || "Executing in"} {countdown}s...</p>
      <button onClick={onCancel} className="mt-4 px-6 py-2 rounded-lg border border-grid-border text-grid-muted hover:text-grid-text hover:bg-grid-panel transition-colors">
        {t("common.cancel")}
      </button>
    </div>
  );
}

// ============================================
// Decision Center Page
// ============================================

export function DecisionCenter(): JSX.Element {
  const { t } = useLocale();
  const { explanation, isEvaluating, error, useMockData, evaluateSituation, setUseMockData } = useDecisionStore();

  const [showCounterfactual, setShowCounterfactual] = useState(false);
  const [counterfactualInput, setCounterfactualInput] = useState("");
  const [counterfactualResult, setCounterfactualResult] = useState<string | null>(null);
  const [showComparison, setShowComparison] = useState(false);
  const [showExplanation, setShowExplanation] = useState(true);
  const [showExecutionModal, setShowExecutionModal] = useState(false);
  const [countdown, setCountdown] = useState(5);
  const [isExecuting, setIsExecuting] = useState(false);

  useEffect(() => {
    setUseMockData(true);
    evaluateSituation();
  }, [evaluateSituation, setUseMockData]);

  useEffect(() => {
    if (!showExecutionModal) {
      setCountdown(5);
      setIsExecuting(false);
    }
  }, [showExecutionModal]);

  const actions = useMemo(() => mockActions, []);
  const alternatives = explanation?.alternatives ?? [];

  const handleCounterfactual = useCallback(() => {
    if (!counterfactualInput.trim()) return;
    setCounterfactualResult(`If we execute: "${counterfactualInput}", predicted risk reduces by ~12% but extends recovery time by 8 minutes.`);
  }, [counterfactualInput]);

  const handleStartExecution = useCallback(() => {
    setIsExecuting(true);
    const timer = setInterval(() => {
      setCountdown((prev) => {
        if (prev <= 1) {
          clearInterval(timer);
          setShowExecutionModal(false);
          return 0;
        }
        return prev - 1;
      });
    }, 1000);
  }, []);

  const decisionSteps = useMemo(() => [
    { key: "decisionCenter.detectFault", icon: AlertTriangle, color: "orange" },
    { key: "decisionCenter.assessStability", icon: Activity, color: "cyan" },
    { key: "decisionCenter.optimizeSwitching", icon: SplitSquareVertical, color: "purple" },
    { key: "decisionCenter.validateConstraints", icon: ShieldCheck, color: "emerald" },
    { key: "decisionCenter.dispatchExecution", icon: PlayCircle, color: "pink" },
  ], []);

  const colorClasses: Record<string, { bg: string; border: string; text: string }> = {
    orange: { bg: "bg-orange-500/20", border: "border-orange-500/60", text: "text-orange-400" },
    cyan: { bg: "bg-cyan-500/20", border: "border-cyan-500/60", text: "text-cyan-400" },
    purple: { bg: "bg-purple-500/20", border: "border-purple-500/60", text: "text-purple-400" },
    emerald: { bg: "bg-emerald-500/20", border: "border-emerald-500/60", text: "text-emerald-400" },
    pink: { bg: `bg-[${colors.primary}]/20`, border: `border-[${colors.primary}]/60`, text: `text-[${colors.primary}]` },
  };

  return (
    <motion.div variants={containerFastVariants} initial="hidden" animate="visible" className="relative space-y-6 min-h-screen">
      <AnimatedGrid opacity={0.015} color={`rgba(${colors.primaryRgb}, VAR)`} animate={true} />
      <div className="fixed inset-0 pointer-events-none" style={{ background: `radial-gradient(ellipse at top right, rgba(${colors.primaryRgb}, 0.05) 0%, transparent 50%), radial-gradient(ellipse at bottom left, rgba(${colors.primaryRgb}, 0.03) 0%, transparent 50%)` }} />

      <div className="relative z-10">
        <PageHeader
          icon={<Brain className="w-6 h-6" />}
          title={t("decisionCenter.title")}
          subtitle={t("decisionCenter.subtitle")}
          platform="fcds"
          badge={useMockData ? { text: t("decisionCenter.mockData"), variant: "warning" } : undefined}
          actions={
            <div className="flex items-center gap-2">
              <motion.button onClick={() => setShowComparison(true)} className="btn-secondary btn-sm flex items-center gap-2" whileHover={{ scale: 1.02 }} whileTap={{ scale: 0.98 }}>
                <GitBranch className="w-4 h-4" />{t("decisionCenter.compare") || "Compare"}
              </motion.button>
              <motion.button onClick={() => evaluateSituation()} className="btn-secondary btn-sm" whileHover={{ scale: 1.05 }} whileTap={{ scale: 0.95 }}>
                <RefreshCw className={`w-4 h-4 ${isEvaluating ? "animate-spin" : ""}`} />
              </motion.button>
            </div>
          }
        />
      </div>

      <AnimatePresence>
        {error && !explanation && (
          <motion.div initial={{ opacity: 0, y: -10 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -10 }} className="relative z-10 panel p-4 border border-orange-500/30 bg-orange-500/10">
            <div className="flex items-center gap-2 text-orange-400 text-sm"><XCircle className="w-4 h-4" />{error}</div>
          </motion.div>
        )}
      </AnimatePresence>

      {explanation && (
        <motion.div variants={itemVariants} className="relative z-10">
          <StatGrid columns={4}>
            <StatCard icon={<Brain className="w-5 h-5" />} label={t("decisionCenter.confidence") || "Confidence"} value={`${(explanation.confidence * 100).toFixed(0)}%`} variant="accent" />
            <StatCard icon={<GitBranch className="w-5 h-5" />} label={t("decisionCenter.alternatives") || "Alternatives"} value={alternatives.length} variant="info" />
            <StatCard icon={<ClipboardCheck className="w-5 h-5" />} label={t("decisionCenter.actions") || "Actions"} value={actions.length} variant="warning" />
            <StatCard icon={<ShieldCheck className="w-5 h-5" />} label={t("decisionCenter.status") || "Status"} value={explanation.situationLevel} variant="success" />
          </StatGrid>
        </motion.div>
      )}

      <div className="relative z-10 grid grid-cols-1 xl:grid-cols-4 gap-6">
        <div className="xl:col-span-3 space-y-6">
          <motion.div variants={itemVariants} className={`panel-elevated p-6 rounded-2xl border-2 border-[${colors.primary}]/30 bg-gradient-to-br from-[${colors.primary}]/5 via-transparent to-transparent relative overflow-hidden`}>
            <div className={`absolute top-0 right-0 w-64 h-64 bg-[${colors.primary}]/5 blur-3xl rounded-full -translate-y-1/2 translate-x-1/2 pointer-events-none`} />
            <div className="relative flex items-center justify-between mb-6">
              <h3 className="text-lg font-display font-bold text-grid-text flex items-center gap-2">
                <SplitSquareVertical className={`w-5 h-5 text-[${colors.primary}]`} />{t("decisionCenter.decisionTree")}
              </h3>
              <motion.button onClick={() => setShowCounterfactual(true)} className="btn-secondary btn-sm flex items-center gap-2" whileHover={{ scale: 1.02 }} whileTap={{ scale: 0.98 }}>
                <Wand2 className="w-4 h-4" />{t("decisionCenter.whatIf") || "What If"}
              </motion.button>
            </div>

            <div className="relative space-y-4">
              {decisionSteps.map((step, index) => {
                const Icon = step.icon;
                const isCompleted = index < 3;
                const isActive = index === 3;
                const stepColors = colorClasses[step.color] || colorClasses.pink;

                return (
                  <motion.div key={step.key} variants={itemVariants} className="flex items-start gap-4">
                    <div className="flex flex-col items-center">
                      <motion.div
                        className={`relative h-12 w-12 rounded-xl flex items-center justify-center border-2 transition-all ${isCompleted || isActive ? `${stepColors.bg} ${stepColors.border} ${stepColors.text}` : "bg-grid-bg/40 border-grid-border text-grid-muted"}`}
                        animate={isActive ? { boxShadow: [`0 0 0px rgba(${colors.primaryRgb}, 0)`, `0 0 20px rgba(${colors.primaryRgb}, 0.4)`, `0 0 0px rgba(${colors.primaryRgb}, 0)`] } : undefined}
                        transition={{ duration: 2, repeat: Infinity }}
                      >
                        {isActive && (
                          <motion.div className="absolute -inset-1 rounded-xl" style={{ border: `2px solid rgba(${colors.primaryRgb}, 0.3)` }} animate={{ scale: [1, 1.15, 1], opacity: [0.5, 0, 0.5] }} transition={{ duration: 2, repeat: Infinity }} />
                        )}
                        {isCompleted ? <CheckCircle2 className="w-6 h-6" /> : <Icon className={`w-6 h-6 ${isActive ? "animate-pulse" : ""}`} />}
                      </motion.div>
                      {index < decisionSteps.length - 1 && <div className={`w-0.5 h-8 ${isCompleted ? stepColors.bg.replace("/20", "/40") : "bg-grid-border"}`} />}
                    </div>
                    <div className="flex-1 pt-2">
                      <div className="text-base text-grid-text font-medium">{t(step.key)}</div>
                      <div className="text-xs text-grid-muted mt-1">{isCompleted ? t("decisionCenter.completed") : isActive ? t("decisionCenter.inProgress") || "In Progress" : t("decisionCenter.pending")}</div>
                    </div>
                    <div className="text-xs text-grid-muted pt-2 font-mono">{t("decisionCenter.step")} {index + 1}</div>
                  </motion.div>
                );
              })}
            </div>
          </motion.div>

          <motion.div variants={itemVariants} className="panel p-5 relative overflow-hidden">
            <button onClick={() => setShowExplanation(!showExplanation)} className="w-full flex items-center justify-between mb-4">
              <h3 className="text-sm font-semibold text-grid-text flex items-center gap-2">
                <Brain className={`w-4 h-4 text-[${colors.primary}]`} />{t("decisionCenter.detailedExplanation") || "Detailed Explanation"}
              </h3>
              <motion.div animate={{ rotate: showExplanation ? 180 : 0 }} transition={{ duration: 0.2 }}><ChevronDown className="w-4 h-4 text-grid-muted" /></motion.div>
            </button>
            <AnimatePresence>
              {showExplanation && (
                <motion.div initial={{ height: 0, opacity: 0 }} animate={{ height: "auto", opacity: 1 }} exit={{ height: 0, opacity: 0 }} transition={{ duration: 0.3 }}>
                  <DecisionExplainer />
                </motion.div>
              )}
            </AnimatePresence>
          </motion.div>
        </div>

        <motion.div variants={itemVariants} className="space-y-6">
          <div className="panel p-5 relative overflow-hidden">
            <div className="absolute inset-0 pointer-events-none" style={{ background: `linear-gradient(135deg, rgba(${colors.primaryRgb}, 0.03) 0%, transparent 100%)` }} />
            <div className="relative">
              <h3 className="text-sm font-semibold text-grid-text flex items-center gap-2 mb-5">
                <Clock className={`w-4 h-4 text-[${colors.primary}]`} />{t("decisionCenter.executionTimeline") || "Execution Timeline"}
              </h3>
              <motion.div variants={containerFastVariants} initial="hidden" animate="visible">
                {actions.map((action, index) => <TimelineNode key={action.id} action={action} isLast={index === actions.length - 1} t={t} />)}
              </motion.div>
            </div>
          </div>
        </motion.div>
      </div>

      <motion.div variants={itemVariants} className="relative z-10 panel p-4 flex items-center justify-between">
        <div className="flex items-center gap-3 text-sm text-grid-muted">
          <div className="flex items-center gap-1.5"><ShieldCheck className="w-4 h-4 text-emerald-400" />{t("decisionCenter.policyVersion")} 3.4.2</div>
          <span className="text-grid-border">|</span>
          <div className="flex items-center gap-1.5"><CheckCircle2 className="w-4 h-4 text-emerald-400" />{t("decisionCenter.decisionLogUpdated")}</div>
        </div>
        <div className="flex items-center gap-2">
          <motion.button className="btn-secondary btn-sm" whileHover={{ scale: 1.02 }} whileTap={{ scale: 0.98 }}>{t("decisionCenter.validate")}</motion.button>
          <ThemedButton onClick={() => setShowExecutionModal(true)} platform="fcds" icon={<CheckCircle2 className="w-4 h-4" />}>
            {t("decisionCenter.approvePlan")}
          </ThemedButton>
        </div>
      </motion.div>

      {/* Comparison Modal */}
      <ThemedModal isOpen={showComparison} onClose={() => setShowComparison(false)} title={t("decisionCenter.planComparison")} icon={<GitBranch className="w-5 h-5" />} platform="fcds" size="xl">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {alternatives.length === 0 ? (
            <div className="col-span-2 text-center text-grid-muted py-12">
              <GitBranch className="w-12 h-12 mx-auto mb-4 opacity-30" />{t("decisionCenter.noAlternatives")}
            </div>
          ) : alternatives.map((alt, index) => <DecisionCard key={alt.id} alternative={alt} index={index} isRecommended={index === 0} t={t} />)}
        </div>
      </ThemedModal>

      {/* Counterfactual Modal */}
      <ThemedModal isOpen={showCounterfactual} onClose={() => setShowCounterfactual(false)} title={t("decisionCenter.counterfactualAnalysis")} icon={<Wand2 className="w-5 h-5" />} platform="fcds" size="md">
        <p className="text-sm text-grid-muted mb-4">{t("decisionCenter.counterfactualPrompt")}</p>
        <input
          value={counterfactualInput}
          onChange={(e) => setCounterfactualInput(e.target.value)}
          className={`w-full bg-grid-bg/60 border border-grid-border rounded-xl px-4 py-3 text-sm text-grid-text focus:outline-none focus:ring-2 focus:ring-[${colors.primary}]/40 focus:border-[${colors.primary}]/50 transition-all`}
          placeholder={t("decisionCenter.alternativeAction")}
          onKeyDown={(e) => e.key === "Enter" && handleCounterfactual()}
        />
        <AnimatePresence>
          {counterfactualResult && (
            <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: 10 }} className={`mt-4 p-4 rounded-xl bg-[${colors.primary}]/10 border border-[${colors.primary}]/20 text-sm text-grid-text`}>
              <div className="flex items-start gap-2"><TrendingUp className={`w-4 h-4 text-[${colors.primary}] mt-0.5 flex-shrink-0`} /><span>{counterfactualResult}</span></div>
            </motion.div>
          )}
        </AnimatePresence>
        <div className="mt-6 flex items-center justify-between">
          <ThemedButton onClick={() => setShowCounterfactual(false)} variant="secondary" platform="fcds">{t("common.cancel")}</ThemedButton>
          <ThemedButton onClick={handleCounterfactual} platform="fcds" icon={<Zap className="w-4 h-4" />}>{t("decisionCenter.analyze") || "Analyze"}</ThemedButton>
        </div>
      </ThemedModal>

      {/* Execution Modal */}
      <ThemedModal isOpen={showExecutionModal} onClose={() => setShowExecutionModal(false)} title={t("decisionCenter.confirmExecution") || "Confirm Execution"} icon={<Shield className="w-5 h-5" />} platform="fcds" size="sm">
        <div className="mb-6 p-4 rounded-xl bg-amber-500/10 border border-amber-500/30">
          <div className="flex items-start gap-3">
            <AlertTriangle className="w-5 h-5 text-amber-400 flex-shrink-0 mt-0.5" />
            <div>
              <p className="text-sm text-amber-200 font-medium mb-1">{t("decisionCenter.irreversibleAction") || "This action may be irreversible"}</p>
              <p className="text-xs text-amber-200/70">{t("decisionCenter.verifyBeforeProceeding") || "Please verify all parameters before proceeding."}</p>
            </div>
          </div>
        </div>
        {isExecuting ? (
          <ExecutionCountdown countdown={countdown} onCancel={() => setShowExecutionModal(false)} t={t} />
        ) : (
          <div className="flex items-center gap-3">
            <ThemedButton onClick={() => setShowExecutionModal(false)} variant="secondary" platform="fcds" className="flex-1">{t("common.cancel")}</ThemedButton>
            <ThemedButton onClick={handleStartExecution} platform="fcds" icon={<PlayCircle className="w-4 h-4" />} className="flex-1">{t("decisionCenter.execute") || "Execute"}</ThemedButton>
          </div>
        )}
      </ThemedModal>
    </motion.div>
  );
}

export default DecisionCenter;
