import { render, screen } from "@testing-library/react";
import { vi } from "vitest";

vi.mock("framer-motion", async () => {
  const React = await import("react");
  const MockMotion = new Proxy(
    {},
    {
      get: () => (props: Record<string, unknown>) =>
        React.createElement("div", props),
    }
  );

  return {
    motion: MockMotion,
    AnimatePresence: ({ children }: { children: React.ReactNode }) =>
      React.createElement(React.Fragment, null, children),
  };
});

import { DecisionCenter } from "../DecisionCenter";

const evaluateSituation = vi.fn();
const setUseMockData = vi.fn();
const submitFeedback = vi.fn();
const clearError = vi.fn();

const mockStoreState = {
  explanation: {
    id: "exp-1",
    decisionId: "dec-1",
    summary: "Test decision summary",
    confidence: 0.85,
    reasoning: [
      {
        step: 1,
        description: "Assess risk",
        evidence: ["Evidence A"],
        confidence: 0.8,
      },
    ],
    factors: [],
    alternatives: [
      {
        id: "alt-1",
        description: "Plan A",
        pros: ["Safe"],
        cons: ["Slow"],
        score: 85,
      },
    ],
    situationLevel: "warning",
  },
  predictions: null,
  isEvaluating: false,
  error: null,
  lastUpdated: null,
  useMockData: true,
  evaluateSituation,
  submitFeedback,
  clearError,
  setUseMockData,
};

vi.mock("../../../stores", () => ({
  useDecisionStore: () => mockStoreState,
}));

vi.mock("../../../stores/decisionStore", () => ({
  useDecisionStore: () => mockStoreState,
}));

describe("DecisionCenter", () => {
  it("renders decision overview and execution monitoring", () => {
    if (!window.matchMedia) {
      Object.defineProperty(window, "matchMedia", {
        writable: true,
        value: vi.fn().mockImplementation((query: string) => ({
          matches: false,
          media: query,
          onchange: null,
          addListener: vi.fn(),
          removeListener: vi.fn(),
          addEventListener: vi.fn(),
          removeEventListener: vi.fn(),
          dispatchEvent: vi.fn(),
        })),
      });
    }

    render(<DecisionCenter />);

    expect(screen.getByText("Decision Center")).toBeInTheDocument();
    expect(screen.getByText("Decision tree")).toBeInTheDocument();
    expect(screen.getByText("Execution monitoring")).toBeInTheDocument();
    expect(screen.getByText("Plan comparison")).toBeInTheDocument();
  });
});
