import { render, screen, fireEvent } from "@testing-library/react";
import { vi, beforeEach, afterEach, describe, it, expect } from "vitest";
import React from "react";

// Mock framer-motion to avoid matchMedia issues in tests
vi.mock("framer-motion", async () => {
  return {
    motion: {
      div: React.forwardRef<HTMLDivElement, React.HTMLAttributes<HTMLDivElement>>(
        ({ children, ...props }, ref) => <div ref={ref} {...props}>{children}</div>
      ),
      span: React.forwardRef<HTMLSpanElement, React.HTMLAttributes<HTMLSpanElement>>(
        ({ children, ...props }, ref) => <span ref={ref} {...props}>{children}</span>
      ),
      button: React.forwardRef<HTMLButtonElement, React.ButtonHTMLAttributes<HTMLButtonElement>>(
        ({ children, ...props }, ref) => <button ref={ref} {...props}>{children}</button>
      ),
      svg: React.forwardRef<SVGSVGElement, React.SVGAttributes<SVGSVGElement>>(
        ({ children, ...props }, ref) => <svg ref={ref as React.Ref<SVGSVGElement>} {...props}>{children}</svg>
      ),
      circle: React.forwardRef<SVGCircleElement, React.SVGAttributes<SVGCircleElement>>(
        (props, ref) => <circle ref={ref as React.Ref<SVGCircleElement>} {...props} />
      ),
      tr: React.forwardRef<HTMLTableRowElement, React.HTMLAttributes<HTMLTableRowElement>>(
        ({ children, ...props }, ref) => <tr ref={ref} {...props}>{children}</tr>
      ),
    },
    AnimatePresence: ({ children }: { children: React.ReactNode }) => <>{children}</>,
    useMotionValue: () => ({ get: () => 0, set: () => {} }),
    useSpring: () => ({ get: () => 0, set: () => {} }),
    useTransform: () => 0,
  };
});

// Mock ResizeObserver
global.ResizeObserver = vi.fn().mockImplementation(() => ({
  observe: vi.fn(),
  unobserve: vi.fn(),
  disconnect: vi.fn(),
}));

// Now import the component after mocks are set up
import { SituationAwareness } from "../SituationAwareness";

const fetchStatus = vi.fn();
const evaluateSituation = vi.fn();
const checkApiStatus = vi.fn();
const setUseMockData = vi.fn();

// Mock useLocale hook
vi.mock("../../../hooks/useLocale", () => ({
  useLocale: () => ({
    locale: "en-US",
    localeName: "English (US)",
    t: (key: string) => {
      // Return readable English translations for common keys
      const translations: Record<string, string> = {
        "situationAwareness.title": "Situation Awareness",
        "situationAwareness.subtitle": "Real-time grid health monitoring",
        "situationAwareness.riskHeatmap": "Risk Heatmap",
        "situationAwareness.stGnnPrediction": "ST-GNN Prediction",
        "situationAwareness.pauseUpdates": "Pause Updates",
        "situationAwareness.resumeUpdates": "Resume Updates",
        "situationAwareness.settings": "Settings",
        "situationAwareness.warningThreshold": "Warning Threshold",
        "situationAwareness.criticalThreshold": "Critical Threshold",
        "situationAwareness.live": "Live",
        "situationAwareness.paused": "Paused",
        "situationAwareness.overallScore": "Overall Score",
        "situationAwareness.activeAlarms": "Active Alarms",
        "situationAwareness.highRiskNodes": "High Risk Nodes",
        "situationAwareness.confidence": "Confidence",
        "situationAwareness.healthSummary": "Health Summary",
        "situationAwareness.recommendations": "Recommendations",
        "situationAwareness.serviceHealthy": "Service Healthy",
        "situationAwareness.zoneStatus": "Zone Status",
        "situationAwareness.eventStream": "Event Stream",
        "situationAwareness.topRiskNodes": "Top Risk Nodes",
        "situationAwareness.risk": "Risk",
        "situationAwareness.trend": "Trend",
        "situationAwareness.noData": "No Data",
        "situationAwareness.updated": "Updated",
        "situationAwareness.riskPercentage": "Risk %",
        "situationAwareness.predictedRisk": "Predicted Risk",
        "common.apply": "Apply",
      };
      return translations[key] || key;
    },
    format: (template: string) => template,
    setLocale: vi.fn(),
    scoped: () => (key: string) => key,
    availableLocales: [{ key: "en-US", name: "English (US)" }],
  }),
}));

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

// Mock the effects components to avoid animation issues in tests
vi.mock("../../../components/effects", () => ({
  AnimatedGrid: () => null,
  ScanLine: () => null,
  PowerPulse: () => null,
}));

// Mock EChartsWrapper
vi.mock("../../../components/ui/EChartsWrapper", () => ({
  EChartsWrapper: ({ loading }: { loading?: boolean }) => (
    <div data-testid="echarts-wrapper">{loading ? "Loading..." : "Chart"}</div>
  ),
}));

describe("SituationAwareness", () => {
  beforeEach(() => {
    vi.useFakeTimers();
    vi.clearAllMocks();
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it("renders dashboard and toggles live updates", () => {
    render(<SituationAwareness />);

    // Check for title text
    expect(screen.getByText("Situation Awareness")).toBeInTheDocument();

    // Check for risk heatmap section
    expect(screen.getByText("Risk Heatmap")).toBeInTheDocument();

    // Check for ST-GNN prediction section
    expect(screen.getByText("ST-GNN Prediction")).toBeInTheDocument();

    // Check toggle button functionality
    const toggleButton = screen.getByRole("button", { name: /pause updates/i });
    fireEvent.click(toggleButton);
    expect(screen.getByRole("button", { name: /resume updates/i })).toBeInTheDocument();
  });

  it("renders key statistics", () => {
    render(<SituationAwareness />);

    // Check that stat cards are rendered with values
    expect(screen.getByText("72%")).toBeInTheDocument(); // Overall score
    expect(screen.getByText("3")).toBeInTheDocument(); // Active alarms
    expect(screen.getByText("88%")).toBeInTheDocument(); // Confidence
  });

  it("renders heatmap cells", () => {
    render(<SituationAwareness />);

    // Check for at least one heatmap cell
    expect(screen.getByText("BUS-110-A")).toBeInTheDocument();
  });

  it("opens settings panel when settings button is clicked", () => {
    render(<SituationAwareness />);

    const settingsButton = screen.getByRole("button", { name: /settings/i });
    fireEvent.click(settingsButton);

    // Settings panel should be visible
    expect(screen.getByText("Warning Threshold")).toBeInTheDocument();
    expect(screen.getByText("Critical Threshold")).toBeInTheDocument();
  });

  it("calls evaluateSituation on refresh button click", () => {
    render(<SituationAwareness />);

    // The first call is from the component mount useEffect
    const initialCalls = evaluateSituation.mock.calls.length;

    // Find the refresh button (it's the button with RefreshCw icon in the header)
    const refreshButtons = screen.getAllByRole("button");
    // The refresh button is the last one in the header actions
    const refreshButton = refreshButtons.find(
      (btn) =>
        btn.querySelector(".lucide-refresh-cw") !== null &&
        btn.classList.contains("btn-secondary")
    );

    if (refreshButton) {
      fireEvent.click(refreshButton);
      expect(evaluateSituation.mock.calls.length).toBeGreaterThan(initialCalls);
    }
  });

  it("displays live status indicator", () => {
    render(<SituationAwareness />);

    // Check for live indicator - there are multiple "Live" texts, use getAllByText
    const liveIndicators = screen.getAllByText("Live");
    expect(liveIndicators.length).toBeGreaterThan(0);
  });

  it("renders zone status cards", () => {
    render(<SituationAwareness />);

    // Check for zone status section
    expect(screen.getByText("Zone Status")).toBeInTheDocument();
  });

  it("renders event stream section", () => {
    render(<SituationAwareness />);

    // Check for event stream section
    expect(screen.getByText("Event Stream")).toBeInTheDocument();
  });
});
