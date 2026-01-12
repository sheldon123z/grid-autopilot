import { render, screen, fireEvent } from "@testing-library/react";
import { vi, beforeEach, afterEach } from "vitest";
import { SituationAwareness } from "../SituationAwareness";

const fetchStatus = vi.fn();
const evaluateSituation = vi.fn();
const checkApiStatus = vi.fn();
const setUseMockData = vi.fn();

vi.mock("../../../stores", () => ({
  useDecisionStore: () => ({
    currentStatus: {
      situation_level: "warning",
      overall_score: 0.72,
      confidence: 0.88,
      active_alarms: 3,
      timestamp: new Date().toISOString(),
      high_risk_nodes: ["BUS-110-A"],
      recommendations: ["Reduce load"],
    },
    currentScore: {
      timestamp: new Date().toISOString(),
      overall_score: 0.72,
      situation_level: "warning",
      confidence: 0.88,
      factor_scores: [],
      node_risks: { "BUS-110-A": 0.8 },
      high_risk_nodes: ["BUS-110-A"],
      recommendations: ["Reduce load"],
    },
    predictions: {
      immediate: {
        timestamp: new Date().toISOString(),
        prediction_time: new Date().toISOString(),
        time_horizon: "immediate",
        current_risk: 0.6,
        predicted_risk: 0.75,
        risk_trend: "increasing",
        predicted_level: "warning",
        prediction_confidence: 0.8,
        uncertainty: 0.1,
        node_predictions: [],
        risk_factors: {},
        warnings: [],
      },
      short_term: {
        timestamp: new Date().toISOString(),
        prediction_time: new Date().toISOString(),
        time_horizon: "short_term",
        current_risk: 0.6,
        predicted_risk: 0.7,
        risk_trend: "stable",
        predicted_level: "warning",
        prediction_confidence: 0.78,
        uncertainty: 0.1,
        node_predictions: [],
        risk_factors: {},
        warnings: [],
      },
      long_term: {
        timestamp: new Date().toISOString(),
        prediction_time: new Date().toISOString(),
        time_horizon: "long_term",
        current_risk: 0.6,
        predicted_risk: 0.65,
        risk_trend: "decreasing",
        predicted_level: "attention",
        prediction_confidence: 0.74,
        uncertainty: 0.12,
        node_predictions: [],
        risk_factors: {},
        warnings: [],
      },
    },
    isEvaluating: false,
    error: null,
    lastUpdated: new Date().toISOString(),
    useMockData: true,
    fetchStatus,
    evaluateSituation,
    checkApiStatus,
    setUseMockData,
  }),
}));

describe("SituationAwareness", () => {
  beforeEach(() => {
    vi.useFakeTimers();
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it("renders dashboard and toggles live updates", () => {
    render(<SituationAwareness />);

    expect(screen.getByText("Situation Awareness")).toBeInTheDocument();
    expect(screen.getByText("Risk Heatmap")).toBeInTheDocument();
    expect(screen.getByText("Alert thresholds")).toBeInTheDocument();

    const toggleButton = screen.getByRole("button", { name: /pause updates/i });
    fireEvent.click(toggleButton);
    expect(screen.getByRole("button", { name: /resume updates/i })).toBeInTheDocument();
  });
});
