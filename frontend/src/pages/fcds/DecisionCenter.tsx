import { useEffect, useMemo, useState } from "react";
import {
  Brain,
  CheckCircle2,
  ChevronRight,
  ClipboardCheck,
  GitBranch,
  Loader2,
  PlayCircle,
  RefreshCw,
  ShieldCheck,
  SplitSquareVertical,
  Wand2,
  XCircle,
} from "lucide-react";
import { DecisionExplainer } from "../../components/DecisionExplainer";
import { useDecisionStore } from "../../stores";
import { useLocale } from "../../hooks/useLocale";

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
      <div className="flex items-start justify-between gap-4 flex-wrap">
        <div>
          <h1 className="text-2xl font-display font-bold text-grid-text flex items-center gap-3">
            <div className="p-2 rounded-xl bg-gradient-to-br from-grid-accent/20 to-purple-500/20 border border-grid-accent/30">
              <Brain className="w-6 h-6 text-grid-accent" />
            </div>
            {t('decisionCenter.title')}
          </h1>
          <p className="text-sm text-grid-muted mt-1">
            {t('decisionCenter.subtitle')}
          </p>
        </div>
        <div className="flex items-center gap-2">
          {useMockData && (
            <span className="text-xs px-2 py-1 rounded-full bg-grid-warning/20 text-grid-warning border border-grid-warning/30">
              {t('decisionCenter.mockData')}
            </span>
          )}
          <button onClick={() => evaluateSituation()} className="btn-secondary btn-sm">
            <RefreshCw className={`w-4 h-4 ${isEvaluating ? "animate-spin" : ""}`} />
          </button>
        </div>
      </div>

      {error && !explanation && (
        <div className="panel p-4 border border-grid-danger/30">
          <div className="flex items-center gap-2 text-grid-danger text-sm">
            <XCircle className="w-4 h-4" />
            {error}
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
        <div className="xl:col-span-2 space-y-4">
          <DecisionExplainer />
        </div>

        <div className="space-y-4">
          <div className="panel p-5">
            <h3 className="text-sm font-semibold text-grid-text flex items-center gap-2">
              <SplitSquareVertical className="w-4 h-4 text-grid-accent" />
              {t('decisionCenter.decisionTree')}
            </h3>
            <div className="mt-4 space-y-3">
              {[
                'decisionCenter.detectFault',
                'decisionCenter.assessStability',
                'decisionCenter.optimizeSwitching',
                'decisionCenter.validateConstraints',
                'decisionCenter.dispatchExecution',
              ].map((stepKey, index) => (
                <div key={stepKey} className="flex items-center gap-3">
                  <div className="flex flex-col items-center">
                    <div className="h-6 w-6 rounded-full bg-grid-accent/20 text-grid-accent flex items-center justify-center text-xs">
                      {index + 1}
                    </div>
                    {index < 4 && <div className="w-px h-6 bg-grid-border" />}
                  </div>
                  <span className="text-sm text-grid-text">{t(stepKey)}</span>
                </div>
              ))}
            </div>
          </div>

          <div className="panel p-5">
            <h3 className="text-sm font-semibold text-grid-text flex items-center gap-2">
              <ClipboardCheck className="w-4 h-4 text-grid-accent" />
              {t('decisionCenter.executionMonitoring')}
            </h3>
            <div className="mt-4 space-y-3">
              {actions.map((action) => (
                <div key={action.id} className="p-3 rounded-lg border border-grid-border bg-grid-bg/40">
                  <div className="flex items-center justify-between">
                    <div>
                      <div className="text-sm text-grid-text">{t(action.titleKey)}</div>
                      <div className="text-xs text-grid-muted">{action.target}</div>
                    </div>
                    <span className={`text-xs px-2 py-0.5 rounded-full ${statusStyles[action.status]}`}>
                      {t(statusKeys[action.status])}
                    </span>
                  </div>
                  <div className="mt-2 text-xs text-grid-muted">{t('decisionCenter.step')} {action.order}</div>
                </div>
              ))}
            </div>
          </div>

          <div className="panel p-5">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-semibold text-grid-text flex items-center gap-2">
                <GitBranch className="w-4 h-4 text-grid-accent" />
                {t('decisionCenter.planComparison')}
              </h3>
              {isEvaluating && <Loader2 className="w-4 h-4 text-grid-accent animate-spin" />}
            </div>
            <div className="mt-4 space-y-3">
              {alternatives.length === 0 && (
                <div className="text-xs text-grid-muted">{t('decisionCenter.noAlternatives')}</div>
              )}
              {alternatives.map((alt) => (
                <div key={alt.id} className="p-3 rounded-lg border border-grid-border bg-grid-bg/40">
                  <div className="flex items-center justify-between">
                    <span className="text-sm text-grid-text">{alt.description}</span>
                    <span className="text-xs text-grid-muted">{t('decisionCenter.score')} {alt.score}</span>
                  </div>
                  <div className="mt-2 text-xs text-grid-muted">
                    {t('decisionCenter.pros')}: {alt.pros.slice(0, 2).join(", ")}
                  </div>
                  <div className="text-xs text-grid-muted">
                    {t('decisionCenter.cons')}: {alt.cons.slice(0, 2).join(", ")}
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="panel p-5">
            <h3 className="text-sm font-semibold text-grid-text flex items-center gap-2">
              <Wand2 className="w-4 h-4 text-grid-accent" />
              {t('decisionCenter.counterfactualReasoning')}
            </h3>
            <p className="text-xs text-grid-muted mt-2">
              {t('decisionCenter.counterfactualPrompt')}
            </p>
            <button
              onClick={() => setShowCounterfactual(true)}
              className="btn-primary btn-sm mt-4"
            >
              {t('decisionCenter.runCounterfactual')}
            </button>
          </div>
        </div>
      </div>

      {showCounterfactual && (
        <div className="fixed inset-0 bg-black/60 flex items-center justify-center z-50">
          <div className="panel p-6 w-full max-w-lg">
            <h3 className="text-lg font-display font-bold text-grid-text">
              {t('decisionCenter.counterfactualAnalysis')}
            </h3>
            <p className="text-sm text-grid-muted mt-1">
              {t('decisionCenter.counterfactualPrompt')}
            </p>
            <input
              value={counterfactualInput}
              onChange={(event) => setCounterfactualInput(event.target.value)}
              className="mt-4 w-full bg-grid-bg/60 border border-grid-border rounded-lg px-3 py-2 text-sm text-grid-text"
              placeholder={t('decisionCenter.alternativeAction')}
            />
            {counterfactualResult && (
              <div className="mt-4 p-3 rounded-lg bg-grid-bg/60 border border-grid-border text-sm text-grid-text">
                {counterfactualResult}
              </div>
            )}
            <div className="mt-4 flex items-center justify-between">
              <button onClick={() => setShowCounterfactual(false)} className="btn-ghost btn-sm">
                {t('common.close')}
              </button>
              <button onClick={handleCounterfactual} className="btn-secondary btn-sm">
                <PlayCircle className="w-4 h-4" />
              </button>
            </div>
          </div>
        </div>
      )}

      <div className="panel p-4 flex items-center justify-between">
        <div className="flex items-center gap-2 text-sm text-grid-muted">
          <ShieldCheck className="w-4 h-4 text-grid-accent" />
          {t('decisionCenter.policyVersion')} 3.4.2
        </div>
        <div className="flex items-center gap-2">
          <button className="btn-secondary btn-sm">{t('decisionCenter.validate')}</button>
          <button className="btn-primary btn-sm">{t('decisionCenter.approvePlan')}</button>
        </div>
      </div>

      <div className="panel p-4 flex items-center gap-3 text-xs text-grid-muted">
        <CheckCircle2 className="w-4 h-4 text-grid-success" />
        {t('decisionCenter.decisionLogUpdated')}
        <ChevronRight className="w-3 h-3" />
        {t('decisionCenter.nextReview')} 15 {t('decisionCenter.minutes')}
      </div>
    </div>
  );
}

export default DecisionCenter;
