import { motion, AnimatePresence } from "framer-motion";
import {
  AlertTriangle,
  ArrowRight,
  Brain,
  CheckCircle2,
  ChevronDown,
  FileText,
  Loader2,
  RefreshCw,
  Scale,
  ThumbsDown,
  ThumbsUp,
  TrendingDown,
  TrendingUp,
  Minus,
  Activity,
} from "lucide-react";
import { useEffect, useState } from "react";
import { useDecisionStore } from "../stores/decisionStore";
import type {
  DisplayAlternative,
  DisplayDecisionFactor,
  DisplayReasoningStep,
  RiskPrediction,
  RiskTrend,
  SituationLevel,
  TimeHorizon,
} from "../types/decision";
import {
  getSituationLevelBg,
  getSituationLevelColor,
  getSituationLevelLabel,
  getTimeHorizonLabel,
  getRiskTrendLabel,
} from "../types/decision";

export function DecisionExplainer() {
  const [expandedStep, setExpandedStep] = useState<number | null>(1);
  const [selectedHorizon, setSelectedHorizon] = useState<TimeHorizon>("short_term");
  const [feedbackGiven, setFeedbackGiven] = useState<"approved" | "rejected" | null>(null);

  const {
    explanation,
    predictions,
    isEvaluating,
    error,
    lastUpdated,
    useMockData,
    evaluateSituation,
    submitFeedback,
    clearError,
    setUseMockData,
  } = useDecisionStore();

  // Load data on mount
  useEffect(() => {
    // Enable mock data by default for development
    setUseMockData(true);
    evaluateSituation();
  }, [evaluateSituation, setUseMockData]);

  // Handle feedback submission
  const handleFeedback = (type: "approved" | "rejected") => {
    submitFeedback(type);
    setFeedbackGiven(type);
  };

  // Handle refresh
  const handleRefresh = () => {
    setFeedbackGiven(null);
    evaluateSituation();
  };

  // Loading state
  if (isEvaluating && !explanation) {
    return (
      <div className="flex flex-col items-center justify-center h-64 gap-4">
        <Loader2 className="w-8 h-8 text-grid-accent animate-spin" />
        <p className="text-grid-muted font-body">正在评估电网态势...</p>
      </div>
    );
  }

  // Error state
  if (error && !explanation) {
    return (
      <div className="flex flex-col items-center justify-center h-64 gap-4">
        <AlertTriangle className="w-8 h-8 text-grid-danger" />
        <p className="text-grid-danger font-body">{error}</p>
        <button
          onClick={() => {
            clearError();
            handleRefresh();
          }}
          className="flex items-center gap-2 px-4 py-2 rounded-lg bg-grid-accent/20 text-grid-accent hover:bg-grid-accent/30 transition-colors"
        >
          <RefreshCw className="w-4 h-4" />
          <span>重试</span>
        </button>
      </div>
    );
  }

  // No data state
  if (!explanation) {
    return (
      <div className="flex flex-col items-center justify-center h-64 gap-4">
        <Brain className="w-8 h-8 text-grid-muted" />
        <p className="text-grid-muted font-body">暂无决策数据</p>
        <button
          onClick={handleRefresh}
          className="flex items-center gap-2 px-4 py-2 rounded-lg bg-grid-accent/20 text-grid-accent hover:bg-grid-accent/30 transition-colors"
        >
          <RefreshCw className="w-4 h-4" />
          <span>加载态势评估</span>
        </button>
      </div>
    );
  }

  const currentPrediction = predictions?.[selectedHorizon];

  return (
    <div className="grid grid-cols-3 gap-6">
      {/* Main Explanation */}
      <div className="col-span-2 space-y-6">
        {/* Summary Card */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="rounded-lg border border-grid-accent/50 bg-gradient-to-r from-grid-accent/10 to-transparent p-6"
        >
          <div className="flex items-start gap-4">
            <div className="p-3 rounded-lg bg-grid-accent/20">
              <Brain className="w-6 h-6 text-grid-accent" />
            </div>
            <div className="flex-1">
              <div className="flex items-center gap-3 mb-2">
                <h2 className="font-display text-lg font-bold text-white">AI决策摘要</h2>
                <span className="px-2 py-0.5 rounded bg-grid-accent/20 font-mono text-xs text-grid-accent">
                  置信度 {(explanation.confidence * 100).toFixed(0)}%
                </span>
                <SituationLevelBadge level={explanation.situationLevel} />
                {isEvaluating && (
                  <Loader2 className="w-4 h-4 text-grid-accent animate-spin" />
                )}
              </div>
              <p className="font-body text-white leading-relaxed">{explanation.summary}</p>
              {lastUpdated && (
                <p className="font-mono text-xs text-grid-muted mt-2">
                  最后更新: {new Date(lastUpdated).toLocaleString("zh-CN")}
                  {useMockData && " (模拟数据)"}
                </p>
              )}
            </div>
            <button
              onClick={handleRefresh}
              disabled={isEvaluating}
              className="p-2 rounded-lg bg-grid-surface hover:bg-grid-panel transition-colors disabled:opacity-50"
              title="刷新评估"
            >
              <RefreshCw className={`w-4 h-4 text-grid-muted ${isEvaluating ? "animate-spin" : ""}`} />
            </button>
          </div>
        </motion.div>

        {/* Risk Predictions */}
        {predictions && (
          <div>
            <h3 className="font-display font-bold text-white mb-4 flex items-center gap-2">
              <Activity className="w-4 h-4 text-grid-accent" />
              风险预测
            </h3>
            <div className="grid grid-cols-3 gap-3 mb-4">
              {(["immediate", "short_term", "long_term"] as TimeHorizon[]).map((horizon) => (
                <button
                  key={horizon}
                  onClick={() => setSelectedHorizon(horizon)}
                  className={`p-3 rounded-lg border transition-all ${
                    selectedHorizon === horizon
                      ? "border-grid-accent bg-grid-accent/10"
                      : "border-grid-border bg-grid-surface hover:border-grid-accent/50"
                  }`}
                >
                  <p className="font-mono text-xs text-grid-muted mb-1">
                    {getTimeHorizonLabel(horizon)}
                  </p>
                  <p className="font-display font-bold text-white">
                    {predictions[horizon]
                      ? `${(predictions[horizon].predicted_risk * 100).toFixed(1)}%`
                      : "-"}
                  </p>
                </button>
              ))}
            </div>
            {currentPrediction && <PredictionCard prediction={currentPrediction} />}
          </div>
        )}

        {/* Reasoning Chain */}
        <div>
          <h3 className="font-display font-bold text-white mb-4 flex items-center gap-2">
            <FileText className="w-4 h-4 text-grid-accent" />
            推理链路
          </h3>
          <div className="space-y-3">
            {explanation.reasoning.map((step, index) => (
              <motion.div
                key={step.step}
                initial={{ opacity: 0, x: -20 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: index * 0.1 }}
              >
                <ReasoningStepCard
                  step={step}
                  isExpanded={expandedStep === step.step}
                  onToggle={() => setExpandedStep(expandedStep === step.step ? null : step.step)}
                  isLast={index === explanation.reasoning.length - 1}
                />
              </motion.div>
            ))}
          </div>
        </div>

        {/* Decision Factors */}
        <div>
          <h3 className="font-display font-bold text-white mb-4 flex items-center gap-2">
            <Scale className="w-4 h-4 text-grid-accent" />
            决策因素权重
          </h3>
          <div className="grid grid-cols-2 gap-4">
            {explanation.factors.map((factor) => (
              <FactorCard key={factor.name} factor={factor} />
            ))}
          </div>
        </div>
      </div>

      {/* Alternatives Sidebar */}
      <div className="space-y-4">
        <h3 className="font-display font-bold text-white">备选方案对比</h3>
        {explanation.alternatives.map((alt, index) => (
          <motion.div
            key={alt.id}
            initial={{ opacity: 0, x: 20 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: index * 0.1 }}
          >
            <AlternativeCard alternative={alt} isRecommended={index === 0} />
          </motion.div>
        ))}

        {/* Feedback */}
        <div className="mt-6 p-4 rounded-lg border border-grid-border bg-grid-surface">
          <p className="font-mono text-xs text-grid-muted mb-3">对此决策的反馈</p>
          <AnimatePresence mode="wait">
            {feedbackGiven ? (
              <motion.div
                initial={{ opacity: 0, scale: 0.9 }}
                animate={{ opacity: 1, scale: 1 }}
                exit={{ opacity: 0, scale: 0.9 }}
                className={`flex items-center justify-center gap-2 py-2 rounded-lg ${
                  feedbackGiven === "approved"
                    ? "bg-grid-success/20 text-grid-success"
                    : "bg-grid-danger/20 text-grid-danger"
                }`}
              >
                {feedbackGiven === "approved" ? (
                  <>
                    <ThumbsUp className="w-4 h-4" />
                    <span className="font-body text-sm">已认可</span>
                  </>
                ) : (
                  <>
                    <ThumbsDown className="w-4 h-4" />
                    <span className="font-body text-sm">已质疑</span>
                  </>
                )}
              </motion.div>
            ) : (
              <motion.div
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                exit={{ opacity: 0 }}
                className="flex gap-3"
              >
                <button
                  onClick={() => handleFeedback("approved")}
                  className="flex-1 flex items-center justify-center gap-2 py-2 rounded-lg bg-grid-success/20 text-grid-success hover:bg-grid-success/30 transition-colors border border-grid-success/50"
                >
                  <ThumbsUp className="w-4 h-4" />
                  <span className="font-body text-sm">认可</span>
                </button>
                <button
                  onClick={() => handleFeedback("rejected")}
                  className="flex-1 flex items-center justify-center gap-2 py-2 rounded-lg bg-grid-danger/20 text-grid-danger hover:bg-grid-danger/30 transition-colors border border-grid-danger/50"
                >
                  <ThumbsDown className="w-4 h-4" />
                  <span className="font-body text-sm">质疑</span>
                </button>
              </motion.div>
            )}
          </AnimatePresence>
        </div>
      </div>
    </div>
  );
}

function SituationLevelBadge({ level }: { level: SituationLevel }) {
  return (
    <span
      className={`px-2 py-0.5 rounded font-mono text-xs ${getSituationLevelBg(level)} ${getSituationLevelColor(level)}`}
    >
      {getSituationLevelLabel(level)}
    </span>
  );
}

function TrendIcon({ trend }: { trend: RiskTrend }) {
  switch (trend) {
    case "increasing":
      return <TrendingUp className="w-4 h-4 text-grid-danger" />;
    case "decreasing":
      return <TrendingDown className="w-4 h-4 text-grid-success" />;
    case "volatile":
      return <Activity className="w-4 h-4 text-grid-warning" />;
    default:
      return <Minus className="w-4 h-4 text-grid-muted" />;
  }
}

function PredictionCard({ prediction }: { prediction: RiskPrediction }) {
  return (
    <div className="rounded-lg border border-grid-border bg-grid-surface p-4">
      <div className="flex items-center justify-between mb-3">
        <div className="flex items-center gap-2">
          <TrendIcon trend={prediction.risk_trend} />
          <span className="font-body text-sm text-white">
            风险趋势: {getRiskTrendLabel(prediction.risk_trend)}
          </span>
        </div>
        <SituationLevelBadge level={prediction.predicted_level} />
      </div>

      <div className="grid grid-cols-3 gap-4 mb-3">
        <div>
          <p className="font-mono text-xs text-grid-muted">当前风险</p>
          <p className="font-display font-bold text-white">
            {(prediction.current_risk * 100).toFixed(1)}%
          </p>
        </div>
        <div>
          <p className="font-mono text-xs text-grid-muted">预测风险</p>
          <p className="font-display font-bold text-white">
            {(prediction.predicted_risk * 100).toFixed(1)}%
          </p>
        </div>
        <div>
          <p className="font-mono text-xs text-grid-muted">置信度</p>
          <p className="font-display font-bold text-white">
            {(prediction.prediction_confidence * 100).toFixed(1)}%
          </p>
        </div>
      </div>

      {prediction.warnings.length > 0 && (
        <div className="mt-3 p-2 rounded bg-grid-warning/10 border border-grid-warning/30">
          <p className="font-mono text-xs text-grid-warning">
            {prediction.warnings[0]}
          </p>
        </div>
      )}
    </div>
  );
}

function ReasoningStepCard({
  step,
  isExpanded,
  onToggle,
  isLast,
}: {
  step: DisplayReasoningStep;
  isExpanded: boolean;
  onToggle: () => void;
  isLast: boolean;
}) {
  return (
    <div className="relative">
      {/* Connection Line */}
      {!isLast && (
        <div className="absolute left-6 top-14 w-0.5 h-[calc(100%-32px)] bg-grid-border" />
      )}

      <div
        onClick={onToggle}
        className={`cursor-pointer rounded-lg border p-4 transition-all ${
          isExpanded
            ? "border-grid-accent bg-grid-accent/5"
            : "border-grid-border bg-grid-surface hover:border-grid-accent/50"
        }`}
      >
        <div className="flex items-center gap-4">
          <div className="relative z-10 flex items-center justify-center w-8 h-8 rounded-full bg-grid-accent/20 text-grid-accent font-mono text-sm font-bold">
            {step.step}
          </div>
          <div className="flex-1">
            <p className="font-display font-semibold text-white">{step.description}</p>
            <p className="font-mono text-xs text-grid-muted mt-0.5">
              置信度: {(step.confidence * 100).toFixed(0)}%
            </p>
          </div>
          <ChevronDown
            className={`w-5 h-5 text-grid-muted transition-transform ${
              isExpanded ? "rotate-180" : ""
            }`}
          />
        </div>

        {isExpanded && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: "auto" }}
            exit={{ opacity: 0, height: 0 }}
            className="mt-4 ml-12 space-y-2"
          >
            <p className="font-mono text-xs text-grid-muted">证据支撑:</p>
            {step.evidence.map((ev, i) => (
              <div key={i} className="flex items-center gap-2 text-sm text-white">
                <CheckCircle2 className="w-3.5 h-3.5 text-grid-success" />
                <span className="font-body">{ev}</span>
              </div>
            ))}
          </motion.div>
        )}
      </div>
    </div>
  );
}

function FactorCard({ factor }: { factor: DisplayDecisionFactor }) {
  const impactStyles = {
    positive: { icon: <ThumbsUp className="w-4 h-4" />, color: "text-grid-success", bg: "bg-grid-success/20" },
    negative: { icon: <ThumbsDown className="w-4 h-4" />, color: "text-grid-danger", bg: "bg-grid-danger/20" },
    neutral: { icon: <ArrowRight className="w-4 h-4" />, color: "text-grid-muted", bg: "bg-grid-muted/20" },
  };

  const style = impactStyles[factor.impact];

  return (
    <div className="rounded-lg border border-grid-border bg-grid-surface p-4">
      <div className="flex items-center justify-between mb-2">
        <span className="font-display font-semibold text-white">{factor.name}</span>
        <span className={`p-1.5 rounded ${style.bg} ${style.color}`}>{style.icon}</span>
      </div>
      <p className="font-body text-xs text-grid-muted mb-3">{factor.description}</p>
      <div className="flex items-center gap-2">
        <div className="flex-1 h-2 rounded-full bg-grid-panel overflow-hidden">
          <div
            className={`h-full rounded-full ${
              factor.impact === "positive" ? "bg-grid-success" : factor.impact === "negative" ? "bg-grid-danger" : "bg-grid-muted"
            }`}
            style={{ width: `${factor.weight * 100}%` }}
          />
        </div>
        <span className="font-mono text-xs text-grid-muted">{(factor.weight * 100).toFixed(0)}%</span>
      </div>
    </div>
  );
}

function AlternativeCard({
  alternative,
  isRecommended,
}: {
  alternative: DisplayAlternative;
  isRecommended: boolean;
}) {
  return (
    <div
      className={`rounded-lg border p-4 ${
        isRecommended
          ? "border-grid-success bg-grid-success/5"
          : "border-grid-border bg-grid-surface"
      }`}
    >
      <div className="flex items-center justify-between mb-3">
        <span className="font-body text-sm text-white">{alternative.description}</span>
        {isRecommended && (
          <span className="px-2 py-0.5 rounded bg-grid-success/20 font-mono text-xs text-grid-success">
            推荐
          </span>
        )}
      </div>

      <div className="flex items-center gap-2 mb-3">
        <div className="flex-1 h-2 rounded-full bg-grid-panel overflow-hidden">
          <div
            className={`h-full rounded-full ${
              alternative.score >= 80
                ? "bg-grid-success"
                : alternative.score >= 60
                ? "bg-grid-warning"
                : "bg-grid-danger"
            }`}
            style={{ width: `${alternative.score}%` }}
          />
        </div>
        <span className="font-mono text-xs text-grid-muted">{alternative.score}分</span>
      </div>

      <div className="grid grid-cols-2 gap-2 text-xs">
        <div>
          {alternative.pros.slice(0, 2).map((pro, i) => (
            <div key={i} className="flex items-center gap-1 text-grid-success">
              <span>+</span>
              <span className="font-body truncate">{pro}</span>
            </div>
          ))}
        </div>
        <div>
          {alternative.cons.slice(0, 2).map((con, i) => (
            <div key={i} className="flex items-center gap-1 text-grid-danger">
              <span>-</span>
              <span className="font-body truncate">{con}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
