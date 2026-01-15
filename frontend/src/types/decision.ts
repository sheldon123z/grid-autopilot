// ============================================
// Decision & Situation Types
// Matching backend models from FCDS Situation Service
// ============================================

/**
 * Situation severity levels
 * Maps to Python: SituationLevel(str, Enum)
 */
export type SituationLevel = "normal" | "attention" | "warning" | "critical" | "emergency";

/**
 * Prediction time horizon
 * Maps to Python: TimeHorizon(str, Enum)
 */
export type TimeHorizon = "immediate" | "short_term" | "long_term";

/**
 * Risk trend direction
 * Maps to Python: RiskTrend(str, Enum)
 */
export type RiskTrend = "decreasing" | "stable" | "increasing" | "volatile";

/**
 * Device type enumeration
 * Maps to Python: DeviceType(str, Enum)
 */
export type DeviceType = "transformer" | "breaker" | "bus" | "line" | "generator" | "load";

// ============================================
// Situation Encoder Types
// ============================================

/**
 * Grid topology state
 * Maps to Python: TopologyState(BaseModel)
 */
export interface TopologyState {
  node_states: Record<string, number>; // 0=offline, 1=online
  edge_states: Record<string, number>; // 0=open, 1=closed
  device_types: Record<string, DeviceType>;
}

/**
 * Grid measurement state
 * Maps to Python: MeasurementState(BaseModel)
 */
export interface MeasurementState {
  voltages: Record<string, number>; // Voltage measurements (p.u.)
  currents: Record<string, number>; // Current measurements (A)
  active_powers: Record<string, number>; // Active power (MW)
  reactive_powers: Record<string, number>; // Reactive power (MVar)
  frequencies: Record<string, number>; // Frequency (Hz)
}

/**
 * Grid alarm state
 * Maps to Python: AlarmState(BaseModel)
 */
export interface AlarmState {
  active_alarms: string[]; // Active alarm IDs
  alarm_counts: Record<string, number>; // Alarm counts per device
  alarm_severities: Record<string, number>; // Alarm severity scores (0-1)
}

/**
 * Complete grid situation snapshot
 * Maps to Python: GridSituation(BaseModel)
 */
export interface GridSituation {
  timestamp: string;
  topology_state: TopologyState;
  measurement_state: MeasurementState;
  alarm_state: AlarmState;
  historical_measurements?: MeasurementState[];
}

// ============================================
// Situation Evaluator Types
// ============================================

/**
 * Score for individual factor
 * Maps to Python: FactorScore(BaseModel)
 */
export interface FactorScore {
  factor_name: string;
  score: number; // 0-1
  weight: number; // 0-1
  weighted_score: number;
  details: Record<string, unknown>;
}

/**
 * Overall situation assessment score
 * Maps to Python: SituationScore(BaseModel)
 */
export interface SituationScore {
  timestamp: string;
  overall_score: number; // 0-1
  situation_level: SituationLevel;
  confidence: number; // 0-1
  factor_scores: FactorScore[];
  node_risks: Record<string, number>;
  high_risk_nodes: string[];
  recommendations: string[];
}

// ============================================
// Risk Predictor Types
// ============================================

/**
 * Risk prediction for individual node
 * Maps to Python: NodeRiskPrediction(BaseModel)
 */
export interface NodeRiskPrediction {
  node_id: string;
  current_risk: number; // 0-1
  predicted_risk: number; // 0-1
  risk_change: number;
  confidence: number; // 0-1
}

/**
 * Future risk prediction
 * Maps to Python: RiskPrediction(BaseModel)
 */
export interface RiskPrediction {
  timestamp: string;
  prediction_time: string;
  time_horizon: TimeHorizon;
  current_risk: number; // 0-1
  predicted_risk: number; // 0-1
  risk_trend: RiskTrend;
  predicted_level: SituationLevel;
  prediction_confidence: number; // 0-1
  uncertainty: number;
  node_predictions: NodeRiskPrediction[];
  risk_factors: Record<string, number>;
  warnings: string[];
}

// ============================================
// API Request/Response Types
// ============================================

/**
 * Request for situation evaluation
 * Maps to Python: EvaluateRequest(BaseModel)
 */
export interface EvaluateRequest {
  situation: GridSituation;
  include_predictions?: boolean;
}

/**
 * Response for situation evaluation
 * Maps to Python: EvaluateResponse(BaseModel)
 */
export interface EvaluateResponse {
  score: SituationScore;
  predictions?: Record<TimeHorizon, RiskPrediction>;
}

/**
 * Grid situation status response
 * Maps to Python: StatusResponse(BaseModel)
 */
export interface StatusResponse {
  timestamp: string;
  situation_level: SituationLevel;
  overall_score: number;
  confidence: number;
  high_risk_nodes: string[];
  recommendations: string[];
  active_alarms?: number;
}

/**
 * Request for risk prediction
 * Maps to Python: PredictRequest(BaseModel)
 */
export interface PredictRequest {
  situation: GridSituation;
  time_horizon?: TimeHorizon;
  all_horizons?: boolean;
}

/**
 * Response for risk prediction
 * Maps to Python: PredictResponse(BaseModel)
 */
export interface PredictResponse {
  predictions: Record<TimeHorizon, RiskPrediction>;
}

/**
 * Health check response
 * Maps to Python: HealthResponse(BaseModel)
 */
export interface HealthResponse {
  status: string;
  timestamp: string;
  version: string;
  model_info: {
    hidden_dim: number;
    num_layers: number;
    temporal_window: number;
  };
}

// ============================================
// Frontend-specific Types
// ============================================

/**
 * Decision feedback type
 */
export type FeedbackType = "approved" | "rejected" | "needs_review";

/**
 * Decision feedback record
 */
export interface DecisionFeedback {
  id: string;
  decisionId: string;
  feedbackType: FeedbackType;
  comment?: string;
  userId?: string;
  timestamp: string;
}

/**
 * Mapped reasoning step for display
 * Converts backend recommendations to reasoning format
 */
export interface DisplayReasoningStep {
  step: number;
  description: string;
  evidence: string[];
  confidence: number;
}

/**
 * Mapped decision factor for display
 */
export interface DisplayDecisionFactor {
  name: string;
  impact: "positive" | "negative" | "neutral";
  weight: number;
  description: string;
}

/**
 * Alternative decision option for display
 */
export interface DisplayAlternative {
  id: string;
  description: string;
  pros: string[];
  cons: string[];
  score: number;
}

/**
 * Complete decision explanation for display
 * Combines situation score and predictions into displayable format
 */
export interface DisplayDecisionExplanation {
  id: string;
  decisionId: string;
  summary: string;
  confidence: number;
  reasoning: DisplayReasoningStep[];
  factors: DisplayDecisionFactor[];
  alternatives: DisplayAlternative[];
  situationLevel: SituationLevel;
  predictions?: Record<TimeHorizon, RiskPrediction>;
}

// ============================================
// Helper Functions
// ============================================

/**
 * Get display color class for situation level
 */
export function getSituationLevelColor(level: SituationLevel): string {
  switch (level) {
    case "normal":
      return "text-grid-success";
    case "attention":
      return "text-grid-info";
    case "warning":
      return "text-grid-warning";
    case "critical":
    case "emergency":
      return "text-grid-danger";
    default:
      return "text-grid-muted";
  }
}

/**
 * Get display background color class for situation level
 */
export function getSituationLevelBg(level: SituationLevel): string {
  switch (level) {
    case "normal":
      return "bg-grid-success/20";
    case "attention":
      return "bg-grid-info/20";
    case "warning":
      return "bg-grid-warning/20";
    case "critical":
    case "emergency":
      return "bg-grid-danger/20";
    default:
      return "bg-grid-muted/20";
  }
}

/**
 * Get display label for situation level (Chinese)
 */
export function getSituationLevelLabel(level: SituationLevel): string {
  switch (level) {
    case "normal":
      return "正常";
    case "attention":
      return "关注";
    case "warning":
      return "预警";
    case "critical":
      return "严重";
    case "emergency":
      return "紧急";
    default:
      return "未知";
  }
}

/**
 * Get display label for time horizon (Chinese)
 */
export function getTimeHorizonLabel(horizon: TimeHorizon): string {
  switch (horizon) {
    case "immediate":
      return "即时 (5分钟)";
    case "short_term":
      return "短期 (15分钟)";
    case "long_term":
      return "长期 (60分钟)";
    default:
      return "未知";
  }
}

/**
 * Get display label for risk trend (Chinese)
 */
export function getRiskTrendLabel(trend: RiskTrend): string {
  switch (trend) {
    case "decreasing":
      return "下降";
    case "stable":
      return "稳定";
    case "increasing":
      return "上升";
    case "volatile":
      return "波动";
    default:
      return "未知";
  }
}
