import { render, screen, act } from "@testing-library/react";
import { vi, beforeEach, afterEach, describe, it, expect } from "vitest";
import { BrowserRouter } from "react-router-dom";
import { Dashboard } from "../Dashboard";

// Mock recharts to avoid canvas issues in jsdom
vi.mock("recharts", () => ({
  ResponsiveContainer: ({ children }: { children: React.ReactNode }) => (
    <div data-testid="recharts-container">{children}</div>
  ),
  AreaChart: ({ children }: { children: React.ReactNode }) => (
    <div data-testid="area-chart">{children}</div>
  ),
  Area: () => null,
  XAxis: () => null,
  YAxis: () => null,
  CartesianGrid: () => null,
  Tooltip: () => null,
  PieChart: ({ children }: { children: React.ReactNode }) => (
    <div data-testid="pie-chart">{children}</div>
  ),
  Pie: () => null,
  Cell: () => null,
}));

// Mock framer-motion to avoid animation issues
vi.mock("framer-motion", () => ({
  motion: {
    div: ({ children, ...props }: React.HTMLAttributes<HTMLDivElement>) => (
      <div {...props}>{children}</div>
    ),
    h1: ({ children, ...props }: React.HTMLAttributes<HTMLHeadingElement>) => (
      <h1 {...props}>{children}</h1>
    ),
    p: ({ children, ...props }: React.HTMLAttributes<HTMLParagraphElement>) => (
      <p {...props}>{children}</p>
    ),
    span: ({ children, ...props }: React.HTMLAttributes<HTMLSpanElement>) => (
      <span {...props}>{children}</span>
    ),
  },
  AnimatePresence: ({ children }: { children: React.ReactNode }) => (
    <>{children}</>
  ),
}));

// Mock stores - factory functions for proper hoisting
const mockServiceState = {
  services: new Map([
    ["gmcp-data-ingestion", { platform: "gmcp", status: "online" }],
    ["isdp-llm-engine", { platform: "isdp", status: "online" }],
    ["fcds-alarm-fusion", { platform: "fcds", status: "online" }],
  ]),
  systemMetrics: {
    systemHealth: 98.5,
    servicesOnline: 14,
    servicesTotal: 14,
    pendingTasks: 23,
    completedToday: 156,
  },
  loading: false,
};

const mockAlarmState = {
  activeAlarms: [],
};

const mockAppState = {
  language: "en" as const,
};

const mockAlarmCountBySeverity = {
  critical: 2,
  major: 5,
  minor: 8,
  warning: 12,
  info: 3,
};

vi.mock("../../stores", () => ({
  useServiceStore: (selector?: (state: typeof mockServiceState) => unknown) => {
    return selector ? selector(mockServiceState) : mockServiceState;
  },
  serviceConfigs: [
    { id: "gmcp-data-ingestion", platform: "gmcp", name: "Data Ingestion", nameZh: "数据接入" },
    { id: "isdp-llm-engine", platform: "isdp", name: "LLM Engine", nameZh: "大模型引擎" },
    { id: "fcds-alarm-fusion", platform: "fcds", name: "Alarm Fusion", nameZh: "告警汇聚" },
  ],
  selectPlatformHealth: () => ({ gmcp: 100, isdp: 100, fcds: 100 }),
  useAlarmStore: (selector?: (state: typeof mockAlarmState) => unknown) => {
    // Handle selector being the selectAlarmCountBySeverity function
    if (selector === mockSelectAlarmCountBySeverity) {
      return mockAlarmCountBySeverity;
    }
    return selector ? selector(mockAlarmState) : mockAlarmState;
  },
  selectAlarmCountBySeverity: mockSelectAlarmCountBySeverity,
  useAppStore: () => mockAppState,
}));

// Reference for selector equality check
function mockSelectAlarmCountBySeverity() {
  return mockAlarmCountBySeverity;
}

const renderWithRouter = (component: React.ReactNode) => {
  return render(<BrowserRouter>{component}</BrowserRouter>);
};

describe("Dashboard", () => {
  beforeEach(() => {
    vi.useFakeTimers();
  });

  afterEach(() => {
    vi.useRealTimers();
    vi.clearAllMocks();
  });

  it("renders the page with title", async () => {
    renderWithRouter(<Dashboard />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    expect(screen.getByText("Dashboard")).toBeInTheDocument();
  });

  it("renders system health metrics", async () => {
    renderWithRouter(<Dashboard />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    expect(screen.getByText("System Health")).toBeInTheDocument();
    expect(screen.getByText("Active Services")).toBeInTheDocument();
    expect(screen.getByText("Pending Tasks")).toBeInTheDocument();
    expect(screen.getByText("Completed Today")).toBeInTheDocument();
  });

  it("renders platform cards for GMCP, ISDP, FCDS", async () => {
    renderWithRouter(<Dashboard />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    expect(screen.getAllByText("GMCP").length).toBeGreaterThan(0);
    expect(screen.getAllByText("ISDP").length).toBeGreaterThan(0);
    expect(screen.getAllByText("FCDS").length).toBeGreaterThan(0);
  });

  it("renders alarm statistics section", async () => {
    renderWithRouter(<Dashboard />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    expect(screen.getByText("Alarm Statistics")).toBeInTheDocument();
    expect(screen.getByText("Critical")).toBeInTheDocument();
    expect(screen.getByText("Major")).toBeInTheDocument();
    expect(screen.getByText("Minor")).toBeInTheDocument();
    expect(screen.getByText("Warning")).toBeInTheDocument();
    expect(screen.getByText("Info")).toBeInTheDocument();
  });

  it("renders service status overview", async () => {
    renderWithRouter(<Dashboard />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    expect(screen.getByText("Service Status Overview")).toBeInTheDocument();
  });

  it("renders system performance chart", async () => {
    renderWithRouter(<Dashboard />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    expect(screen.getByText("System Performance")).toBeInTheDocument();
    expect(screen.getByTestId("area-chart")).toBeInTheDocument();
  });

  it("renders recent activity section", async () => {
    renderWithRouter(<Dashboard />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    expect(screen.getByText("Recent Activity")).toBeInTheDocument();
  });

  it("shows system normal status indicator", async () => {
    renderWithRouter(<Dashboard />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    expect(screen.getByText("System Normal")).toBeInTheDocument();
  });

  it("displays platform health percentages", async () => {
    renderWithRouter(<Dashboard />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    expect(screen.getAllByText("Platform Health").length).toBeGreaterThan(0);
  });

  it("renders view all link for alarms", async () => {
    renderWithRouter(<Dashboard />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    expect(screen.getByText("View All")).toBeInTheDocument();
  });
});
