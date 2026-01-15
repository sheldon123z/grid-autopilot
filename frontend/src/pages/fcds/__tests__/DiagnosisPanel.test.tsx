import { render, screen, fireEvent } from "@testing-library/react";
import { vi } from "vitest";
import { DiagnosisPanel } from "../DiagnosisPanel";

const mockFault = {
  id: "FD-1",
  faultType: "Transformer fault",
  location: "Substation A",
  severity: "critical",
  detectedAt: new Date().toISOString(),
  affectedArea: ["BUS-110-A"],
  rootCause: "Overheat",
  confidence: 0.92,
  suggestedActions: ["Isolate T1"],
  status: "diagnosed",
  diagnosticChain: [
    {
      step: 1,
      analysis: "Relay signature matched",
      evidence: ["87T operated"],
      confidence: 0.9,
      timestamp: new Date().toISOString(),
    },
  ],
};

const fetchDiagnosisHistory = vi.fn();
const selectFault = vi.fn();

vi.mock("../../../stores", () => ({
  useFaultStore: () => ({
    faultViews: [mockFault],
    selectedFault: mockFault,
    selectFault,
    isLoadingDiagnosis: false,
    error: null,
    fetchDiagnosisHistory,
  }),
}));

describe("DiagnosisPanel", () => {
  it("renders diagnosis summary and detail", () => {
    render(<DiagnosisPanel />);

    expect(screen.getByText("Diagnosis Panel")).toBeInTheDocument();
    expect(screen.getByText("Diagnosis Detail")).toBeInTheDocument();
    expect(screen.getAllByText("Transformer fault").length).toBeGreaterThan(0);
    expect(screen.getByText("Isolate T1")).toBeInTheDocument();
  });

  it("triggers refresh", () => {
    render(<DiagnosisPanel />);

    fireEvent.click(screen.getByText("Refresh"));
    expect(fetchDiagnosisHistory).toHaveBeenCalledWith(12);
  });
});
