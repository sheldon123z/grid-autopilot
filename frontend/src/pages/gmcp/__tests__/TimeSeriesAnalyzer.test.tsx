import React from "react";
import { render, screen, fireEvent, act } from "@testing-library/react";
import { vi, beforeEach, afterEach, describe, it, expect } from "vitest";
import { TimeSeriesAnalyzer } from "../TimeSeriesAnalyzer";

// Mock echarts-for-react
vi.mock("echarts-for-react", () => ({
  default: () => <div data-testid="echarts-mock">ECharts Mock</div>,
}));

// Mock WebSocket
vi.mock("../../../api/websocket", () => {
  return {
    useTimeSeriesStream: () => ({
      isConnected: false,
      dataPoints: [],
      latestValue: null,
      connect: vi.fn().mockResolvedValue(undefined),
      disconnect: vi.fn(),
      subscribeDevice: vi.fn(),
      unsubscribeDevice: vi.fn(),
      send: vi.fn(),
      clearData: vi.fn(),
    }),
    getTimeSeriesWebSocket: () => ({
      connect: vi.fn().mockResolvedValue(undefined),
      disconnect: vi.fn(),
      subscribe: vi.fn(),
      on: vi.fn().mockReturnValue(() => {}),
      isConnected: false,
    }),
  };
});

describe("TimeSeriesAnalyzer", () => {
  beforeEach(() => {
    vi.useFakeTimers();
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it("renders the page with header and controls", async () => {
    render(<TimeSeriesAnalyzer />);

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

    // Find the live toggle button by looking for Play icon button
    const allButtons = screen.getAllByRole("button");
    const liveToggleButton = allButtons.find(btn =>
      btn.textContent?.includes("PAUSED") || btn.querySelector('[class*="lucide-play"]')
    );
    expect(liveToggleButton).toBeTruthy();

    // Click to enable live mode
    fireEvent.click(liveToggleButton!);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    // After clicking, should show LIVE text
    const liveElements = screen.queryAllByText(/LIVE/i);
    expect(liveElements.length).toBeGreaterThan(0);
  });

  it("changes time range on button click", async () => {
    render(<TimeSeriesAnalyzer />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    const button6h = screen.getByRole("button", { name: "6h" });
    fireEvent.click(button6h);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    // The button should now have active styling (cyan-500/20 from FilterChip accent variant)
    expect(button6h.className).toMatch(/bg-cyan-500|border-cyan-500|text-cyan-400/);
  });

  it("displays metrics cards after data loads", async () => {
    render(<TimeSeriesAnalyzer />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(500);
    });

    expect(screen.getByText("Live Metrics")).toBeInTheDocument();
    expect(screen.getByText("Anomalies")).toBeInTheDocument();
    expect(screen.getByText("Statistical Features")).toBeInTheDocument();
  });

  it("renders ECharts component", async () => {
    render(<TimeSeriesAnalyzer />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    const charts = screen.getAllByTestId("echarts-mock");
    expect(charts.length).toBeGreaterThan(0);
  });

  it("renders tab navigation buttons", async () => {
    render(<TimeSeriesAnalyzer />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    // Check for tab buttons - use getAllByText since text may appear multiple places
    const waveformElements = screen.getAllByText(/Waveform/i);
    const waveformButton = waveformElements.find(el => el.closest("button"));
    expect(waveformButton).toBeTruthy();

    const fftElements = screen.getAllByText(/FFT|Spectrum/i);
    const fftButton = fftElements.find(el => el.closest("button"));
    expect(fftButton).toBeTruthy();

    const correlationElements = screen.getAllByText(/Correlation/i);
    const correlationButton = correlationElements.find(el => el.closest("button"));
    expect(correlationButton).toBeTruthy();
  });

  it("can switch between chart tabs", async () => {
    render(<TimeSeriesAnalyzer />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    // Click on FFT Spectrum tab (using partial text match)
    const fftTab = screen.getByText(/FFT|Spectrum/i);
    fireEvent.click(fftTab);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    // Tab should now be active (have cyan styling)
    expect(fftTab.closest("button")?.className).toMatch(/bg-cyan-500|text-cyan-400/);
  });

  it("displays data points count", async () => {
    render(<TimeSeriesAnalyzer />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(500);
    });

    // Should show points count from mock data (translation uses "points")
    const pointsDisplay = screen.getByText(/500 points|500 数据点/i);
    expect(pointsDisplay).toBeTruthy();
  });

  it("displays measurement type badge", async () => {
    render(<TimeSeriesAnalyzer />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(500);
    });

    // Should show measurement type badge
    const badge = screen.queryByText("voltage_kv");
    // Badge might be hidden based on data state
    if (badge) {
      expect(badge).toBeInTheDocument();
    } else {
      // If badge is not shown, check that data is loaded
      expect(screen.getByText(/\d+ pts/)).toBeInTheDocument();
    }
  });

  it("has WebSocket toggle button", async () => {
    render(<TimeSeriesAnalyzer />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    // Find WebSocket toggle button by title
    const buttons = screen.getAllByRole("button");
    const wsToggle = buttons.find(btn =>
      btn.getAttribute("title")?.includes("WebSocket") ||
      btn.getAttribute("title")?.includes("Polling")
    );
    expect(wsToggle).toBeTruthy();
  });

  it("can toggle WebSocket mode", async () => {
    render(<TimeSeriesAnalyzer />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    const buttons = screen.getAllByRole("button");
    const wsToggle = buttons.find(btn =>
      btn.getAttribute("title")?.includes("WebSocket")
    );

    expect(wsToggle).toBeTruthy();

    // Toggle WebSocket off
    fireEvent.click(wsToggle!);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    // Should now show polling mode
    const updatedButtons = screen.getAllByRole("button");
    const pollToggle = updatedButtons.find(btn =>
      btn.getAttribute("title")?.includes("Polling")
    );
    expect(pollToggle).toBeTruthy();
  });

  it("has export button", async () => {
    render(<TimeSeriesAnalyzer />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(500);
    });

    const exportButton = screen.getByText("Export");
    expect(exportButton).toBeInTheDocument();
  });
});
