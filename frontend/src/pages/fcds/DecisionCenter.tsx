import { useEffect, useMemo, useState } from "react";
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
  ShieldCheck,
  SplitSquareVertical,
  Wand2,
  X,
  XCircle,
} from "lucide-react";
import { DecisionExplainer } from "../../components/DecisionExplainer";
import { useDecisionStore } from "../../stores";
import { useLocale } from "../../hooks/useLocale";
import { PageHeader } from "../../components/ui/PageHeader";
import { StatCard, StatGrid } from "../../components/ui/StatCard";

interface DecisionActionView {
  id: string;
  order: number;
  titleKey: string;
  target: string;
  status: "pending" | "running" | "completed" | "blocked";
}

const mockActions: DecisionActionView[] = [
  {
    id: "act-1",
    order: 1,
    titleKey: "decisionCenter.openBreaker",
    target: "CB-110-09",
    status: "completed",
  },
  {
    id: "act-2",
    order: 2,
    titleKey: "decisionCenter.transferLoad",
    target: "Feeder F-07",
    status: "running",
  },
  {
    id: "act-3",
    order: 3,
    titleKey: "decisionCenter.startGenerator",
    target: "GEN-02",
    status: "pending",
  },
  {
    id: "act-4",
    order: 4,
    titleKey: "decisionCenter.dispatchInspection",
    target: "Substation A",
    status: "blocked",
  },
];

const statusKeys: Record<DecisionActionView["status"], string> = {
  pending: "decisionCenter.pending",
  running: "decisionCenter.running",
  completed: "decisionCenter.completed",
  blocked: "decisionCenter.blocked",
};

const statusStyles: Record<DecisionActionView["status"], string> = {
  pending: "bg-grid-border text-grid-muted",
  running: "bg-grid-info/30 text-grid-info",
  completed: "bg-grid-success/30 text-grid-success",
  blocked: "bg-grid-danger/30 text-grid-danger",
};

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

  useEffect(() => {
    setUseMockData(true);
    evaluateSituation();
  }, [evaluateSituation, setUseMockData]);

  const actions = useMemo(() => mockActions, []);

  const alternatives = explanation?.alternatives ?? [];

  const handleCounterfactual = () => {
    if (!counterfactualInput.trim()) return;
    setCounterfactualResult(
      `If we execute: "${counterfactualInput}", predicted risk reduces by ~12% but extends recovery time by 8 minutes.`
    );
  };

  return (
    <div className="space-y-6 animate-[fadeIn_0.5s_ease-out]">
      <PageHeader
        icon={<Brain className="w-6 h-6" />}
        title={t('decisionCenter.title')}
        subtitle={t('decisionCenter.subtitle')}
        platform="fcds"
        badge={useMockData ? { text: t('decisionCenter.mockData'), variant: 'warning' } : undefined}
        actions={
          <div className="flex items-center gap-2">
            <button
              onClick={() => setShowComparison(true)}
              className="btn-secondary btn-sm flex items-center gap-2"
            >
              <GitBranch className="w-4 h-4" />
              {t('decisionCenter.compare') || 'Compare'}
            </button>
            <button onClick={() => evaluateSituation()} className="btn-secondary btn-sm">
              <RefreshCw className={`w-4 h-4 ${isEvaluating ? "animate-spin" : ""}`} />
            </button>
          </div>
        }
      />

      {error && !explanation && (
        <div className="panel p-4 border border-orange-500/30 bg-orange-500/10">
          <div className="flex items-center gap-2 text-orange-400 text-sm">
            <XCircle className="w-4 h-4" />
            {error}
          </div>
        </div>
      )}

      {/* Decision Stats */}
      {explanation && (
        <StatGrid columns={4}>
          <StatCard
            icon={<Brain className="w-5 h-5" />}
            label={t('decisionCenter.confidence') || 'Confidence'}
            value={`${(explanation.confidence * 100).toFixed(0)}%`}
            variant="accent"
          />
          <StatCard
            icon={<GitBranch className="w-5 h-5" />}
            label={t('decisionCenter.alternatives') || 'Alternatives'}
            value={alternatives.length}
            variant="info"
          />
          <StatCard
            icon={<ClipboardCheck className="w-5 h-5" />}
            label={t('decisionCenter.actions') || 'Actions'}
            value={actions.length}
            variant="warning"
          />
          <StatCard
            icon={<ShieldCheck className="w-5 h-5" />}
            label={t('decisionCenter.status') || 'Status'}
            value={explanation.situationLevel}
            variant="success"
          />
        </StatGrid>
      )}

      <div className="grid grid-cols-1 xl:grid-cols-4 gap-6">
        {/* Main Decision Tree Visualization (Center - Takes 3 columns) */}
        <div className="xl:col-span-3 space-y-6">
          {/* Decision Tree */}
          <div className="panel-elevated p-6 rounded-2xl border-2 border-pink-500/30 bg-gradient-to-br from-pink-500/10 to-transparent">
            <div className="flex items-center justify-between mb-6">
              <h3 className="text-lg font-display font-bold text-grid-text flex items-center gap-2">
                <SplitSquareVertical className="w-5 h-5 text-pink-400" />
                {t('decisionCenter.decisionTree')}
              </h3>
              <div className="flex items-center gap-2">
                <button
                  onClick={() => setShowCounterfactual(true)}
                  className="btn-secondary btn-sm flex items-center gap-2"
                >
                  <Wand2 className="w-4 h-4" />
                  {t('decisionCenter.whatIf') || 'What If'}
                </button>
              </div>
            </div>

            {/* Tree Visualization */}
            <div className="space-y-4">
              {[
                { key: 'decisionCenter.detectFault', icon: AlertTriangle, color: 'orange' },
                { key: 'decisionCenter.assessStability', icon: Activity, color: 'cyan' },
                { key: 'decisionCenter.optimizeSwitching', icon: SplitSquareVertical, color: 'purple' },
                { key: 'decisionCenter.validateConstraints', icon: ShieldCheck, color: 'green' },
                { key: 'decisionCenter.dispatchExecution', icon: PlayCircle, color: 'pink' },
              ].map((step, index) => {
                const Icon = step.icon;
                const isCompleted = index < 3;
                const isActive = index === 3;
                return (
                  <div key={step.key} className="flex items-start gap-4">
                    <div className="flex flex-col items-center">
                      <div
                        className={`h-12 w-12 rounded-xl flex items-center justify-center border-2 transition-all ${
                          isCompleted
                            ? `bg-${step.color}-500/20 border-${step.color}-500/60 text-${step.color}-400`
                            : isActive
                            ? `bg-${step.color}-500/10 border-${step.color}-500/40 text-${step.color}-400 animate-pulse`
                            : "bg-grid-bg/40 border-grid-border text-grid-muted"
                        }`}
                      >
                        {isCompleted ? (
                          <CheckCircle2 className="w-6 h-6" />
                        ) : (
                          <Icon className="w-6 h-6" />
                        )}
                      </div>
                      {index < 4 && (
                        <div className={`w-0.5 h-8 ${isCompleted ? `bg-${step.color}-500/40` : "bg-grid-border"}`} />
                      )}
                    </div>
                    <div className="flex-1 pt-2">
                      <div className="text-base text-grid-text font-medium">{t(step.key)}</div>
                      <div className="text-xs text-grid-muted mt-1">
                        {isCompleted
                          ? t('decisionCenter.completed')
                          : isActive
                          ? t('decisionCenter.inProgress') || 'In Progress'
                          : t('decisionCenter.pending')}
                      </div>
                    </div>
                    <div className="text-xs text-grid-muted pt-2">
                      {t('decisionCenter.step')} {index + 1}
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Explanation Panel (Collapsible) */}
          <div className="panel p-5">
            <button
              onClick={() => setShowExplanation(!showExplanation)}
              className="w-full flex items-center justify-between mb-4"
            >
              <h3 className="text-sm font-semibold text-grid-text flex items-center gap-2">
                <Brain className="w-4 h-4 text-pink-400" />
                {t('decisionCenter.detailedExplanation') || 'Detailed Explanation'}
              </h3>
              <ChevronDown
                className={`w-4 h-4 text-grid-muted transition-transform ${
                  showExplanation ? "rotate-180" : ""
                }`}
              />
            </button>
            {showExplanation && <DecisionExplainer />}
          </div>
        </div>

        {/* Sidebar - Execution Timeline */}
        <div className="space-y-6">
          <div className="panel p-5">
            <h3 className="text-sm font-semibold text-grid-text flex items-center gap-2 mb-4">
              <Clock className="w-4 h-4 text-pink-400" />
              {t('decisionCenter.executionTimeline') || 'Execution Timeline'}
            </h3>
            <div className="space-y-3">
              {actions.map((action, index) => {
                const Icon =
                  action.status === "completed"
                    ? CheckCircle2
                    : action.status === "running"
                    ? Loader2
                    : action.status === "blocked"
                    ? XCircle
                    : Clock;
                return (
                  <div key={action.id} className="relative">
                    {index < actions.length - 1 && (
                      <div className="absolute left-3 top-8 w-0.5 h-[calc(100%-16px)] bg-grid-border" />
                    )}
                    <div className="flex items-start gap-3">
                      <div className="relative z-10 p-1.5 rounded-lg bg-grid-bg border border-grid-border">
                        <Icon
                          className={`w-4 h-4 ${
                            action.status === "completed"
                              ? "text-green-400"
                              : action.status === "running"
                              ? "text-pink-400 animate-spin"
                              : action.status === "blocked"
                              ? "text-red-400"
                              : "text-grid-muted"
                          }`}
                        />
                      </div>
                      <div className="flex-1 pt-0.5">
                        <div className="text-sm text-grid-text font-medium mb-1">
                          {t(action.titleKey)}
                        </div>
                        <div className="text-xs text-grid-muted mb-1">{action.target}</div>
                        <span
                          className={`inline-block text-xs px-2 py-0.5 rounded-full ${statusStyles[action.status]}`}
                        >
                          {t(statusKeys[action.status])}
                        </span>
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        </div>
      </div>

      {/* Bottom Action Bar */}
      <div className="panel p-4 flex items-center justify-between">
        <div className="flex items-center gap-3 text-sm text-grid-muted">
          <ShieldCheck className="w-4 h-4 text-green-400" />
          {t('decisionCenter.policyVersion')} 3.4.2
          <span>•</span>
          <CheckCircle2 className="w-4 h-4 text-green-400" />
          {t('decisionCenter.decisionLogUpdated')}
        </div>
        <div className="flex items-center gap-2">
          <button className="btn-secondary btn-sm">{t('decisionCenter.validate')}</button>
          <button className="btn-primary btn-sm flex items-center gap-2">
            <CheckCircle2 className="w-4 h-4" />
            {t('decisionCenter.approvePlan')}
          </button>
        </div>
      </div>

      {/* Comparison Modal */}
      {showComparison && (
        <div className="fixed inset-0 bg-black/70 flex items-center justify-center z-50 p-6">
          <div className="panel w-full max-w-4xl max-h-[90vh] overflow-y-auto p-6 rounded-2xl">
            <div className="flex items-center justify-between mb-6">
              <h3 className="text-xl font-display font-bold text-grid-text flex items-center gap-2">
                <GitBranch className="w-6 h-6 text-pink-400" />
                {t('decisionCenter.planComparison')}
              </h3>
              <button
                onClick={() => setShowComparison(false)}
                className="p-2 rounded-lg hover:bg-grid-panel transition-colors"
              >
                <X className="w-5 h-5 text-grid-muted" />
              </button>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {alternatives.length === 0 && (
                <div className="col-span-2 text-center text-grid-muted py-8">
                  {t('decisionCenter.noAlternatives')}
                </div>
              )}
              {alternatives.map((alt, index) => (
                <div
                  key={alt.id}
                  className={`p-5 rounded-xl border-2 transition-all ${
                    index === 0
                      ? "border-pink-500/60 bg-pink-500/10"
                      : "border-grid-border bg-grid-bg/40"
                  }`}
                >
                  <div className="flex items-center justify-between mb-3">
                    <span className="text-lg text-grid-text font-display font-bold">
                      {t('decisionCenter.plan') || 'Plan'} {index + 1}
                    </span>
                    {index === 0 && (
                      <span className="px-2 py-1 rounded-lg bg-pink-500/20 text-pink-400 text-xs font-semibold">
                        {t('decisionCenter.recommended') || 'Recommended'}
                      </span>
                    )}
                  </div>
                  <p className="text-sm text-grid-text mb-4">{alt.description}</p>
                  <div className="flex items-center gap-2 mb-4">
                    <div className="flex-1 h-2 rounded-full bg-grid-panel overflow-hidden">
                      <div
                        className={`h-full rounded-full ${
                          alt.score >= 80
                            ? "bg-green-500"
                            : alt.score >= 60
                            ? "bg-yellow-500"
                            : "bg-red-500"
                        }`}
                        style={{ width: `${alt.score}%` }}
                      />
                    </div>
                    <span className="text-sm font-mono text-grid-text">{alt.score}/100</span>
                  </div>
                  <div className="space-y-3 text-sm">
                    <div>
                      <div className="text-xs text-green-400 font-semibold mb-1">
                        {t('decisionCenter.pros')}:
                      </div>
                      <ul className="space-y-1">
                        {alt.pros.map((pro, i) => (
                          <li key={i} className="flex items-start gap-2 text-grid-text">
                            <CheckCircle2 className="w-3.5 h-3.5 text-green-400 mt-0.5 flex-shrink-0" />
                            <span>{pro}</span>
                          </li>
                        ))}
                      </ul>
                    </div>
                    <div>
                      <div className="text-xs text-red-400 font-semibold mb-1">
                        {t('decisionCenter.cons')}:
                      </div>
                      <ul className="space-y-1">
                        {alt.cons.map((con, i) => (
                          <li key={i} className="flex items-start gap-2 text-grid-text">
                            <XCircle className="w-3.5 h-3.5 text-red-400 mt-0.5 flex-shrink-0" />
                            <span>{con}</span>
                          </li>
                        ))}
                      </ul>
                    </div>
                  </div>
                </div>
              ))}
            </div>

            <div className="mt-6 flex justify-end">
              <button onClick={() => setShowComparison(false)} className="btn-primary">
                {t('common.close')}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Counterfactual Modal */}
      {showCounterfactual && (
        <div className="fixed inset-0 bg-black/70 flex items-center justify-center z-50 p-6">
          <div className="panel p-6 w-full max-w-lg rounded-2xl">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-lg font-display font-bold text-grid-text flex items-center gap-2">
                <Wand2 className="w-5 h-5 text-pink-400" />
                {t('decisionCenter.counterfactualAnalysis')}
              </h3>
              <button
                onClick={() => setShowCounterfactual(false)}
                className="p-2 rounded-lg hover:bg-grid-panel transition-colors"
              >
                <X className="w-5 h-5 text-grid-muted" />
              </button>
            </div>
            <p className="text-sm text-grid-muted mb-4">
              {t('decisionCenter.counterfactualPrompt')}
            </p>
            <input
              value={counterfactualInput}
              onChange={(event) => setCounterfactualInput(event.target.value)}
              className="w-full bg-grid-bg/60 border border-grid-border rounded-lg px-4 py-3 text-sm text-grid-text focus:outline-none focus:ring-2 focus:ring-pink-500/40"
              placeholder={t('decisionCenter.alternativeAction')}
            />
            {counterfactualResult && (
              <div className="mt-4 p-4 rounded-lg bg-pink-500/10 border border-pink-500/20 text-sm text-grid-text">
                {counterfactualResult}
              </div>
            )}
            <div className="mt-6 flex items-center justify-between">
              <button onClick={() => setShowCounterfactual(false)} className="btn-ghost btn-sm">
                {t('common.cancel')}
              </button>
              <button onClick={handleCounterfactual} className="btn-primary flex items-center gap-2">
                <PlayCircle className="w-4 h-4" />
                {t('decisionCenter.analyze') || 'Analyze'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default DecisionCenter;
