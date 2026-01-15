import { render, screen, fireEvent, act } from "@testing-library/react";
import { vi, beforeEach, afterEach } from "vitest";
import { TimeSeriesAnalyzer } from "../TimeSeriesAnalyzer";

// Mock echarts-for-react
vi.mock("echarts-for-react", () => ({
  default: () => <div data-testid="echarts-mock">ECharts Mock</div>,
}));

describe("TimeSeriesAnalyzer", () => {
  beforeEach(() => {
    vi.useFakeTimers();
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it("renders the page with header and controls", async () => {
    render(<TimeSeriesAnalyzer />);

    // Wait for initial load
    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    expect(screen.getByText("Signal Intelligence Monitor")).toBeInTheDocument();
    expect(screen.getByText(/Real-time waveform analysis/)).toBeInTheDocument();
  });

  it("renders time range selector buttons", async () => {
    render(<TimeSeriesAnalyzer />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    expect(screen.getByRole("button", { name: "15m" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "1h" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "6h" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "24h" })).toBeInTheDocument();
  });

  it("can toggle live mode", async () => {
    render(<TimeSeriesAnalyzer />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    // Initially should show PAUSED
    const liveButton = screen.getByText("PAUSED").closest("button");
    expect(liveButton).toBeInTheDocument();

    // Click to enable live mode
    fireEvent.click(liveButton!);

    expect(screen.getByText("LIVE")).toBeInTheDocument();

    // Click again to disable
    const liveButtonActive = screen.getByText("LIVE").closest("button");
    fireEvent.click(liveButtonActive!);

    expect(screen.getByText("PAUSED")).toBeInTheDocument();
  });

  it("changes time range on button click", async () => {
    render(<TimeSeriesAnalyzer />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    const button6h = screen.getByRole("button", { name: "6h" });
    fireEvent.click(button6h);

    // The button should now have active styling (bg-grid-accent class)
    expect(button6h.className).toContain("bg-grid-accent");
  });

  it("displays metrics cards after data loads", async () => {
    render(<TimeSeriesAnalyzer />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(500);
    });

    // Check for metric labels
    expect(screen.getByText("Live Metrics")).toBeInTheDocument();
    expect(screen.getByText("Anomalies")).toBeInTheDocument();
    expect(screen.getByText("Statistical Features")).toBeInTheDocument();
  });

  it("renders FFT spectrum section", async () => {
    render(<TimeSeriesAnalyzer />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    // FFT Spectrum title is in chart options, checking for ECharts mock
    const charts = screen.getAllByTestId("echarts-mock");
    expect(charts.length).toBeGreaterThan(0);
  });
});
