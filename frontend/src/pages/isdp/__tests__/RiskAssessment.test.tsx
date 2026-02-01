import { render, screen, fireEvent, act } from "@testing-library/react";
import { vi, beforeEach, afterEach } from "vitest";
import { RiskAssessment } from "../RiskAssessment";

// Mock echarts-for-react
vi.mock("echarts-for-react", () => ({
  default: () => <div data-testid="echarts-mock">ECharts Mock</div>,
}));

describe("RiskAssessment", () => {
  beforeEach(() => {
    vi.useFakeTimers();
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it("renders the page with header", async () => {
    render(<RiskAssessment />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    expect(screen.getByText("Risk Assessment Center")).toBeInTheDocument();
    expect(screen.getByText(/N-1 Security Analysis/)).toBeInTheDocument();
  });

  it("renders power flow calculation button", async () => {
    render(<RiskAssessment />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    expect(screen.getByRole("button", { name: /Run Analysis/ })).toBeInTheDocument();
  });

  it("displays summary metrics", async () => {
    render(<RiskAssessment />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    expect(screen.getByText("严重风险事件")).toBeInTheDocument();
    expect(screen.getByText("高风险事件")).toBeInTheDocument();
    expect(screen.getByText("越限告警")).toBeInTheDocument();
    expect(screen.getByText("平均负载率")).toBeInTheDocument();
    expect(screen.getByText("最大负载率")).toBeInTheDocument();
    expect(screen.getByText("综合风险评分")).toBeInTheDocument();
  });

  it("renders tab navigation", async () => {
    render(<RiskAssessment />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    expect(screen.getByRole("button", { name: /潮流结果/ })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /N-1分析/ })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /风险热力图/ })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /安全规则/ })).toBeInTheDocument();
  });

  it("can switch tabs", async () => {
    render(<RiskAssessment />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    const contingencyTab = screen.getByRole("button", { name: /N-1分析/ });
    fireEvent.click(contingencyTab);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    expect(screen.getByText("N-1 预想事故分析")).toBeInTheDocument();
  });

  it("displays risk factors analysis panel", async () => {
    render(<RiskAssessment />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    expect(screen.getByText("风险因素分析")).toBeInTheDocument();
  });

  it("displays branch loading ranking", async () => {
    render(<RiskAssessment />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    expect(screen.getByText("支路负载率排名")).toBeInTheDocument();
  });

  it("can run power flow calculation", async () => {
    render(<RiskAssessment />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    const runButton = screen.getByRole("button", { name: /Run Analysis/ });
    fireEvent.click(runButton);

    // Button should show calculating state
    expect(screen.getByText(/Analyzing/)).toBeInTheDocument();

    // Wait for calculation to complete
    await act(async () => {
      await vi.advanceTimersByTimeAsync(2500);
    });

    // Should return to normal state
    expect(screen.getByRole("button", { name: /Run Analysis/ })).toBeInTheDocument();
  });

  it("can switch to safety rules tab", async () => {
    render(<RiskAssessment />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    const rulesTab = screen.getByRole("button", { name: /安全规则/ });
    fireEvent.click(rulesTab);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    expect(screen.getByText("安全校验规则")).toBeInTheDocument();
  });

  it("renders charts for power flow tab", async () => {
    render(<RiskAssessment />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    // Should render echarts components
    const charts = screen.getAllByTestId("echarts-mock");
    expect(charts.length).toBeGreaterThan(0);
  });
});
