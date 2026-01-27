import { render, screen } from "@testing-library/react";
import { vi } from "vitest";

vi.mock("framer-motion", async () => {
  const React = await import("react");

  // Create a proper mock that handles motion components
  const createMotionComponent = () => {
    return React.forwardRef((props: Record<string, unknown>, ref) => {
      // Filter out framer-motion specific props
      const {
        initial: _initial,
        animate: _animate,
        exit: _exit,
        transition: _transition,
        variants: _variants,
        whileHover: _whileHover,
        whileTap: _whileTap,
        whileFocus: _whileFocus,
        whileDrag: _whileDrag,
        whileInView: _whileInView,
        drag: _drag,
        dragConstraints: _dragConstraints,
        layout: _layout,
        layoutId: _layoutId,
        onAnimationStart: _onAnimationStart,
        onAnimationComplete: _onAnimationComplete,
        ...validProps
      } = props;
      return React.createElement("div", { ...validProps, ref });
    });
  };

  const MockMotion = new Proxy(
    {},
    {
      get: () => createMotionComponent(),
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
  beforeEach(() => {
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
  });

  it("renders decision center page with main elements", () => {
    render(<DecisionCenter />);

    // Page title
    expect(screen.getByText("Decision Center")).toBeInTheDocument();

    // Decision Tree section - using regex to match translation key or actual text
    expect(
      screen.getByText(/Decision Tree|decisionCenter\.decisionTree/i)
    ).toBeInTheDocument();
  });

  it("renders stat cards", () => {
    render(<DecisionCenter />);

    // Confidence stat (85%)
    expect(screen.getByText("85%")).toBeInTheDocument();

    // Situation level
    expect(screen.getByText("warning")).toBeInTheDocument();
  });

  it("renders decision tree steps", () => {
    render(<DecisionCenter />);

    // Check for step indicators (Step 1, Step 2, etc.) - using regex for flexibility
    expect(screen.getByText(/Step 1|decisionCenter\.step 1/)).toBeInTheDocument();
    expect(screen.getByText(/Step 2|decisionCenter\.step 2/)).toBeInTheDocument();
    expect(screen.getByText(/Step 3|decisionCenter\.step 3/)).toBeInTheDocument();
    expect(screen.getByText(/Step 4|decisionCenter\.step 4/)).toBeInTheDocument();
    expect(screen.getByText(/Step 5|decisionCenter\.step 5/)).toBeInTheDocument();
  });

  it("renders execution timeline with actions", () => {
    render(<DecisionCenter />);

    // Check for action targets
    expect(screen.getByText("CB-110-09")).toBeInTheDocument();
    expect(screen.getByText("Feeder F-07")).toBeInTheDocument();
    expect(screen.getByText("GEN-02")).toBeInTheDocument();
    expect(screen.getByText("Substation A")).toBeInTheDocument();
  });

  it("renders action bar with buttons", () => {
    render(<DecisionCenter />);

    // Look for buttons using regex for flexibility with translations
    expect(
      screen.getByText(/Approve Plan|decisionCenter\.approvePlan/i)
    ).toBeInTheDocument();

    // There are multiple "Validate" elements (button and decision tree step)
    // so use getAllByText
    const validateElements = screen.getAllByText(/Validate|decisionCenter\.validate/i);
    expect(validateElements.length).toBeGreaterThanOrEqual(1);

    // Policy version
    expect(screen.getByText(/3\.4\.2/)).toBeInTheDocument();
  });
});
