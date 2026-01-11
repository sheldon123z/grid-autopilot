/**
 * Decision Store
 *
 * Zustand store for managing decision and situation awareness state.
 * Integrates with the FCDS Situation Awareness Service.
 */

import { create } from "zustand";
import { createJSONStorage, persist } from "zustand/middleware";
import {
  situationApi,
  createMockGridSituation,
  createMockStatusResponse,
  checkApiAvailability,
} from "../services/situationApi";
import type {
  DecisionFeedback,
  DisplayAlternative,
  DisplayDecisionExplanation,
  DisplayDecisionFactor,
  DisplayReasoningStep,
  EvaluateResponse,
  FeedbackType,
  GridSituation,
  RiskPrediction,
  SituationLevel,
  SituationScore,
  StatusResponse,
  TimeHorizon,
} from "../types/decision";

/**
 * Generate unique ID
 */
const createId = (): string => {
  if (typeof crypto !== "undefined" && "randomUUID" in crypto) {
    return crypto.randomUUID();
  }
  return `${Date.now()}-${Math.random().toString(16).slice(2)}`;
};

/**
 * Decision store state interface
 */
interface DecisionState {
  // Current situation data
  currentStatus: StatusResponse | null;
  currentScore: SituationScore | null;
  predictions: Record<TimeHorizon, RiskPrediction> | null;

  // Display-ready explanation
  explanation: DisplayDecisionExplanation | null;

  // Loading and error states
  isLoading: boolean;
  isEvaluating: boolean;
  error: string | null;
  lastUpdated: string | null;

  // API availability
  isApiAvailable: boolean;
  useMockData: boolean;

  // Feedback storage (local)
  feedbackHistory: DecisionFeedback[];

  // Actions
  fetchStatus: () => Promise<void>;
  evaluateSituation: (situation?: GridSituation) => Promise<void>;
  predictRisk: (situation?: GridSituation, horizon?: TimeHorizon) => Promise<void>;
  submitFeedback: (feedbackType: FeedbackType, comment?: string) => void;
  clearError: () => void;
  checkApiStatus: () => Promise<void>;
  setUseMockData: (useMock: boolean) => void;
  reset: () => void;
}

/**
 * Convert situation score to display reasoning steps
 */
function scoreToReasoningSteps(score: SituationScore): DisplayReasoningStep[] {
  const steps: DisplayReasoningStep[] = [];

  // Step 1: Situation Assessment
  steps.push({
    step: 1,
    description: "态势评估与风险识别",
    evidence: [
      `整体风险评分: ${(score.overall_score * 100).toFixed(1)}%`,
      `态势等级: ${score.situation_level}`,
      `评估置信度: ${(score.confidence * 100).toFixed(1)}%`,
    ],
    confidence: score.confidence,
  });

  // Step 2: Factor Analysis
  if (score.factor_scores.length > 0) {
    const factorEvidence = score.factor_scores.map(
      (f) => `${f.factor_name}: ${(f.score * 100).toFixed(1)}% (权重: ${(f.weight * 100).toFixed(0)}%)`
    );
    steps.push({
      step: 2,
      description: "多因素风险分析",
      evidence: factorEvidence,
      confidence: Math.min(...score.factor_scores.map((f) => 1 - f.score)) || 0.9,
    });
  }

  // Step 3: Node Risk Analysis
  if (score.high_risk_nodes.length > 0) {
    steps.push({
      step: 3,
      description: "高风险节点定位",
      evidence: [
        `发现 ${score.high_risk_nodes.length} 个高风险节点`,
        ...score.high_risk_nodes.slice(0, 3).map((node) => `节点 ${node}: 风险评分 ${((score.node_risks[node] || 0) * 100).toFixed(1)}%`),
      ],
      confidence: 0.92,
    });
  }

  // Step 4: Recommendations
  if (score.recommendations.length > 0) {
    steps.push({
      step: steps.length + 1,
      description: "处置建议生成",
      evidence: score.recommendations.slice(0, 3),
      confidence: 0.88,
    });
  }

  return steps;
}

/**
 * Convert factor scores to display factors
 */
function scoreToFactors(score: SituationScore): DisplayDecisionFactor[] {
  return score.factor_scores.map((f) => ({
    name: getFactorDisplayName(f.factor_name),
    impact: f.score > 0.5 ? "negative" : f.score > 0.3 ? "neutral" : "positive",
    weight: f.weight,
    description: getFactorDescription(f.factor_name, f.score, f.details),
  }));
}

/**
 * Get display name for factor
 */
function getFactorDisplayName(factorName: string): string {
  const names: Record<string, string> = {
    topology: "拓扑结构",
    measurement: "测量状态",
    alarm: "告警态势",
    trend: "趋势分析",
  };
  return names[factorName] || factorName;
}

/**
 * Get description for factor based on score
 */
function getFactorDescription(
  factorName: string,
  score: number,
  details: Record<string, unknown>
): string {
  const scoreLevel = score > 0.6 ? "高" : score > 0.3 ? "中" : "低";

  switch (factorName) {
    case "topology":
      return `拓扑风险${scoreLevel}，离线节点: ${details.offline_nodes ?? 0}`;
    case "measurement":
      return `测量异常${scoreLevel}，电压越限: ${details.voltage_violations ?? 0}`;
    case "alarm":
      return `告警风险${scoreLevel}，活跃告警: ${details.active_alarms ?? 0}`;
    case "trend":
      return `趋势${details.trend === "deteriorating" ? "恶化" : details.trend === "improving" ? "改善" : "稳定"}`;
    default:
      return `风险评分: ${(score * 100).toFixed(1)}%`;
  }
}

/**
 * Generate alternative recommendations based on score
 */
function generateAlternatives(score: SituationScore): DisplayAlternative[] {
  const alternatives: DisplayAlternative[] = [];

  if (score.situation_level === "normal" || score.situation_level === "attention") {
    alternatives.push({
      id: "alt-1",
      description: "方案A: 维持当前运行状态（推荐）",
      pros: ["风险可控", "无需额外操作", "系统稳定"],
      cons: ["需持续监控"],
      score: 92,
    });
    alternatives.push({
      id: "alt-2",
      description: "方案B: 增强监控频率",
      pros: ["及早发现问题", "预防性措施"],
      cons: ["增加运维负担"],
      score: 78,
    });
  } else if (score.situation_level === "warning") {
    alternatives.push({
      id: "alt-1",
      description: "方案A: 预防性负荷调整（推荐）",
      pros: ["降低风险", "预防故障", "操作可控"],
      cons: ["可能影响部分用户"],
      score: 85,
    });
    alternatives.push({
      id: "alt-2",
      description: "方案B: 紧密监控等待",
      pros: ["保持现状", "观察变化"],
      cons: ["风险可能升级", "响应滞后"],
      score: 65,
    });
  } else {
    alternatives.push({
      id: "alt-1",
      description: "方案A: 立即启动应急响应（推荐）",
      pros: ["快速响应", "最小化损失", "人员安全"],
      cons: ["影响范围较大"],
      score: 88,
    });
    alternatives.push({
      id: "alt-2",
      description: "方案B: 分步隔离处置",
      pros: ["影响可控", "逐步恢复"],
      cons: ["处置时间较长"],
      score: 72,
    });
    alternatives.push({
      id: "alt-3",
      description: "方案C: 全面检修后恢复",
      pros: ["彻底排除隐患"],
      cons: ["停电时间长", "影响用户多"],
      score: 55,
    });
  }

  return alternatives;
}

/**
 * Generate summary based on score
 */
function generateSummary(score: SituationScore): string {
  const levelDescriptions: Record<SituationLevel, string> = {
    normal: "电网运行正常，各项指标均在安全范围内，建议继续常规监控。",
    attention: "电网运行需关注，存在轻微异常，建议加强监测频率。",
    warning: "电网运行预警，存在风险隐患，建议采取预防措施并准备应急方案。",
    critical: "电网运行严重异常，存在较高风险，建议立即采取处置措施。",
    emergency: "电网紧急状态，需立即启动应急响应，采取紧急处置措施。",
  };

  return levelDescriptions[score.situation_level] || "系统评估中...";
}

/**
 * Convert API response to display explanation
 */
function responseToExplanation(
  response: EvaluateResponse,
  decisionId: string
): DisplayDecisionExplanation {
  const { score, predictions } = response;

  return {
    id: createId(),
    decisionId,
    summary: generateSummary(score),
    confidence: score.confidence,
    situationLevel: score.situation_level,
    reasoning: scoreToReasoningSteps(score),
    factors: scoreToFactors(score),
    alternatives: generateAlternatives(score),
    predictions: predictions as Record<TimeHorizon, RiskPrediction> | undefined,
  };
}

/**
 * Create the decision store
 */
export const useDecisionStore = create<DecisionState>()(
  persist(
    (set, get) => ({
      // Initial state
      currentStatus: null,
      currentScore: null,
      predictions: null,
      explanation: null,
      isLoading: false,
      isEvaluating: false,
      error: null,
      lastUpdated: null,
      isApiAvailable: false,
      useMockData: false,
      feedbackHistory: [],

      /**
       * Check API availability
       */
      checkApiStatus: async () => {
        try {
          const available = await checkApiAvailability();
          set({ isApiAvailable: available });
        } catch {
          set({ isApiAvailable: false });
        }
      },

      /**
       * Set whether to use mock data
       */
      setUseMockData: (useMock: boolean) => {
        set({ useMockData: useMock });
      },

      /**
       * Fetch current grid status
       */
      fetchStatus: async () => {
        const { useMockData } = get();

        set({ isLoading: true, error: null });

        try {
          let status: StatusResponse;

          if (useMockData) {
            // Use mock data
            status = createMockStatusResponse();
          } else {
            // Call real API
            status = await situationApi.getStatus();
          }

          set({
            currentStatus: status,
            lastUpdated: new Date().toISOString(),
            isLoading: false,
          });
        } catch (error) {
          const errorMessage = error instanceof Error ? error.message : "Failed to fetch status";
          set({
            error: errorMessage,
            isLoading: false,
          });
        }
      },

      /**
       * Evaluate situation with optional predictions
       */
      evaluateSituation: async (situation?: GridSituation) => {
        const { useMockData } = get();

        set({ isEvaluating: true, error: null });

        try {
          const gridSituation = situation || createMockGridSituation();
          const decisionId = createId();

          let response: EvaluateResponse;

          if (useMockData) {
            // Generate mock response
            response = {
              score: {
                timestamp: new Date().toISOString(),
                overall_score: 0.2,
                situation_level: "normal",
                confidence: 0.85,
                factor_scores: [
                  {
                    factor_name: "topology",
                    score: 0.15,
                    weight: 0.3,
                    weighted_score: 0.045,
                    details: { offline_nodes: 0, offline_ratio: 0 },
                  },
                  {
                    factor_name: "measurement",
                    score: 0.1,
                    weight: 0.35,
                    weighted_score: 0.035,
                    details: { voltage_violations: 0, overloads: 0 },
                  },
                  {
                    factor_name: "alarm",
                    score: 0.05,
                    weight: 0.25,
                    weighted_score: 0.0125,
                    details: { active_alarms: 0, avg_severity: 0 },
                  },
                  {
                    factor_name: "trend",
                    score: 0.1,
                    weight: 0.1,
                    weighted_score: 0.01,
                    details: { trend: "stable", deterioration_rate: 0 },
                  },
                ],
                node_risks: {},
                high_risk_nodes: [],
                recommendations: [
                  "电网运行正常",
                  "继续常规监控",
                  "无需特殊处置",
                ],
              },
              predictions: {
                immediate: {
                  timestamp: new Date().toISOString(),
                  prediction_time: new Date(Date.now() + 5 * 60000).toISOString(),
                  time_horizon: "immediate",
                  current_risk: 0.2,
                  predicted_risk: 0.18,
                  risk_trend: "stable",
                  predicted_level: "normal",
                  prediction_confidence: 0.9,
                  uncertainty: 0.05,
                  node_predictions: [],
                  risk_factors: {},
                  warnings: [],
                },
                short_term: {
                  timestamp: new Date().toISOString(),
                  prediction_time: new Date(Date.now() + 15 * 60000).toISOString(),
                  time_horizon: "short_term",
                  current_risk: 0.2,
                  predicted_risk: 0.19,
                  risk_trend: "stable",
                  predicted_level: "normal",
                  prediction_confidence: 0.85,
                  uncertainty: 0.08,
                  node_predictions: [],
                  risk_factors: {},
                  warnings: [],
                },
                long_term: {
                  timestamp: new Date().toISOString(),
                  prediction_time: new Date(Date.now() + 60 * 60000).toISOString(),
                  time_horizon: "long_term",
                  current_risk: 0.2,
                  predicted_risk: 0.22,
                  risk_trend: "stable",
                  predicted_level: "normal",
                  prediction_confidence: 0.75,
                  uncertainty: 0.12,
                  node_predictions: [],
                  risk_factors: {},
                  warnings: ["长期预测不确定性较高，仅供参考"],
                },
              },
            };
          } else {
            // Call real API with predictions
            response = await situationApi.evaluateWithPredictions(gridSituation);
          }

          const explanation = responseToExplanation(response, decisionId);

          set({
            currentScore: response.score,
            predictions: response.predictions as Record<TimeHorizon, RiskPrediction> | null,
            explanation,
            lastUpdated: new Date().toISOString(),
            isEvaluating: false,
          });
        } catch (error) {
          const errorMessage = error instanceof Error ? error.message : "Failed to evaluate situation";
          set({
            error: errorMessage,
            isEvaluating: false,
          });
        }
      },

      /**
       * Predict risk for specific time horizon
       */
      predictRisk: async (situation?: GridSituation, horizon?: TimeHorizon) => {
        const { useMockData } = get();

        set({ isLoading: true, error: null });

        try {
          const gridSituation = situation || createMockGridSituation();

          if (useMockData) {
            // Use mock predictions from evaluateSituation
            await get().evaluateSituation(gridSituation);
          } else {
            // Call real API
            const response = await situationApi.predict(gridSituation, horizon, true);
            set({
              predictions: response.predictions as Record<TimeHorizon, RiskPrediction>,
              lastUpdated: new Date().toISOString(),
              isLoading: false,
            });
          }
        } catch (error) {
          const errorMessage = error instanceof Error ? error.message : "Failed to predict risk";
          set({
            error: errorMessage,
            isLoading: false,
          });
        }
      },

      /**
       * Submit feedback for current decision
       */
      submitFeedback: (feedbackType: FeedbackType, comment?: string) => {
        const { explanation, feedbackHistory } = get();

        if (!explanation) return;

        const feedback: DecisionFeedback = {
          id: createId(),
          decisionId: explanation.decisionId,
          feedbackType,
          comment,
          timestamp: new Date().toISOString(),
        };

        set({
          feedbackHistory: [feedback, ...feedbackHistory],
        });

        // Log feedback (in production, would send to backend)
        console.log("Decision feedback submitted:", feedback);
      },

      /**
       * Clear error state
       */
      clearError: () => {
        set({ error: null });
      },

      /**
       * Reset store to initial state
       */
      reset: () => {
        set({
          currentStatus: null,
          currentScore: null,
          predictions: null,
          explanation: null,
          isLoading: false,
          isEvaluating: false,
          error: null,
          lastUpdated: null,
        });
      },
    }),
    {
      name: "grid-decision-storage",
      storage: createJSONStorage(() => localStorage),
      partialize: (state) => ({
        feedbackHistory: state.feedbackHistory.slice(0, 100), // Keep last 100 feedbacks
        useMockData: state.useMockData,
      }),
    }
  )
);

// ============================================
// Selectors
// ============================================

/**
 * Select current situation level
 */
export const selectSituationLevel = (state: DecisionState): SituationLevel | null => {
  return state.currentStatus?.situation_level || state.currentScore?.situation_level || null;
};

/**
 * Select overall risk score
 */
export const selectOverallScore = (state: DecisionState): number | null => {
  return state.currentStatus?.overall_score || state.currentScore?.overall_score || null;
};

/**
 * Select confidence level
 */
export const selectConfidence = (state: DecisionState): number | null => {
  return state.currentStatus?.confidence || state.currentScore?.confidence || null;
};

/**
 * Select predictions for specific horizon
 */
export const selectPrediction = (
  state: DecisionState,
  horizon: TimeHorizon
): RiskPrediction | null => {
  return state.predictions?.[horizon] || null;
};

/**
 * Select feedback count
 */
export const selectFeedbackCount = (state: DecisionState): number => {
  return state.feedbackHistory.length;
};

/**
 * Select recent feedback
 */
export const selectRecentFeedback = (
  state: DecisionState,
  limit = 10
): DecisionFeedback[] => {
  return state.feedbackHistory.slice(0, limit);
};

export default useDecisionStore;
