import { render, screen, waitFor } from "@testing-library/react";
import { vi, describe, it, expect, beforeEach } from "vitest";
import { BrowserRouter } from "react-router-dom";
import React from "react";

vi.mock("framer-motion", () => ({
  motion: {
    div: ({ children, ...props }: { children?: React.ReactNode; [key: string]: unknown }) => {
      const { variants, initial, animate, exit, whileHover, whileTap, layout, custom, ...validProps } = props;
      return <div {...validProps}>{children}</div>;
    },
    span: ({ children, ...props }: { children?: React.ReactNode; [key: string]: unknown }) => {
      const { variants, initial, animate, exit, ...validProps } = props;
      return <span {...validProps}>{children}</span>;
    },
    tr: ({ children, ...props }: { children?: React.ReactNode; [key: string]: unknown }) => {
      const { variants, initial, animate, exit, layout, custom, ...validProps } = props;
      return <tr {...validProps}>{children}</tr>;
    },
    tbody: ({ children, ...props }: { children?: React.ReactNode; [key: string]: unknown }) => {
      const { variants, initial, animate, exit, ...validProps } = props;
      return <tbody {...validProps}>{children}</tbody>;
    },
    button: ({ children, ...props }: { children?: React.ReactNode; [key: string]: unknown }) => {
      const { variants, initial, animate, exit, whileHover, whileTap, custom, ...validProps } = props;
      return <button {...validProps}>{children}</button>;
    },
    input: ({ children, ...props }: { children?: React.ReactNode; [key: string]: unknown }) => {
      const { variants, initial, animate, exit, whileFocus, ...validProps } = props;
      return <input {...validProps}>{children}</input>;
    },
  },
  AnimatePresence: ({ children }: { children: React.ReactNode }) => <>{children}</>,
}));

// Mock AnimatedGrid component
vi.mock("../../../components/effects", () => ({
  AnimatedGrid: ({ className }: { className?: string }) => (
    <div data-testid="animated-grid" className={className} />
  ),
}));

// Mock PageHeader component
vi.mock("../../../components/ui/PageHeader", () => ({
  PageHeader: ({ title, subtitle, actions, badge }: {
    title: string;
    subtitle?: string;
    actions?: React.ReactNode;
    badge?: { text: string; variant?: string };
  }) => (
    <div data-testid="page-header">
      <h1>{title}</h1>
      {subtitle && <p>{subtitle}</p>}
      {badge && <span>{badge.text}</span>}
      {actions}
    </div>
  ),
}));

// Mock StatCard and StatGrid components
vi.mock("../../../components/ui/StatCard", () => ({
  StatCard: ({ label, value }: { label: string; value: string | number }) => (
    <div data-testid="stat-card">
      <span>{label}</span>
      <span>{value}</span>
    </div>
  ),
  StatGrid: ({ children }: { children: React.ReactNode }) => (
    <div data-testid="stat-grid">{children}</div>
  ),
}));

const mockAlarmState = {
  alarms: [],
  activeAlarms: [],
  severityFilter: [] as string[],
  searchQuery: "",
  wsConnected: false,
  isAlarmStorm: false,
  stormAlarmCount: 0,
  cepMatches: [],
  fetchAlarms: vi.fn(),
  fetchActiveAlarms: vi.fn(),
  acknowledgeAlarm: vi.fn(),
  acknowledgeMultiple: vi.fn(),
  setSeverityFilter: vi.fn(),
  setSearchQuery: vi.fn(),
};

vi.mock("../../stores", () => ({
  useAlarmStore: (selector?: (state: typeof mockAlarmState) => unknown) => {
    return selector ? selector(mockAlarmState) : mockAlarmState;
  },
  selectFilteredAlarms: () => [],
  selectAlarmCountBySeverity: () => ({
    critical: 0,
    major: 0,
    minor: 0,
    warning: 0,
    info: 0,
  }),
  selectUnacknowledgedCount: () => 0,
  useAppStore: () => ({ language: "en" }),
}));

import { AlarmCenter } from "../AlarmCenter";

const renderWithRouter = (component: React.ReactNode) => {
  return render(<BrowserRouter>{component}</BrowserRouter>);
};

describe("AlarmCenter", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("renders the page title", async () => {
    renderWithRouter(<AlarmCenter />);

    await waitFor(() => {
      expect(screen.getByText("Alarm Center")).toBeInTheDocument();
    });
  });

  it("renders the subtitle", async () => {
    renderWithRouter(<AlarmCenter />);

    await waitFor(() => {
      expect(screen.getByText(/Real-time alarms/)).toBeInTheDocument();
    });
  });

  it("renders search input", async () => {
    renderWithRouter(<AlarmCenter />);

    await waitFor(() => {
      expect(screen.getByPlaceholderText(/Search alarms/)).toBeInTheDocument();
    });
  });

  it("renders severity statistics cards", async () => {
    renderWithRouter(<AlarmCenter />);

    await waitFor(() => {
      expect(screen.getByText("Critical")).toBeInTheDocument();
    });

    expect(screen.getByText("Warning")).toBeInTheDocument();
    expect(screen.getByText("Major")).toBeInTheDocument();
    expect(screen.getByText("Minor")).toBeInTheDocument();
    expect(screen.getByText("Info")).toBeInTheDocument();
  });

  it("renders empty state when no alarms", async () => {
    renderWithRouter(<AlarmCenter />);

    await waitFor(() => {
      expect(screen.getByText("No alarms")).toBeInTheDocument();
    });
  });

  it("renders CEP Matches section", async () => {
    renderWithRouter(<AlarmCenter />);

    await waitFor(() => {
      expect(screen.getByText("CEP Matches")).toBeInTheDocument();
    });
  });

  it("renders table headers", async () => {
    renderWithRouter(<AlarmCenter />);

    await waitFor(() => {
      expect(screen.getByText("Severity")).toBeInTheDocument();
    });

    expect(screen.getByText("Device")).toBeInTheDocument();
    expect(screen.getByText("Description")).toBeInTheDocument();
    expect(screen.getByText("Time")).toBeInTheDocument();
    expect(screen.getByText("Status")).toBeInTheDocument();
    expect(screen.getByText("Actions")).toBeInTheDocument();
  });

  it("renders animated grid background", async () => {
    renderWithRouter(<AlarmCenter />);

    await waitFor(() => {
      expect(screen.getByTestId("animated-grid")).toBeInTheDocument();
    });
  });

  it("renders page header component", async () => {
    renderWithRouter(<AlarmCenter />);

    await waitFor(() => {
      expect(screen.getByTestId("page-header")).toBeInTheDocument();
    });
  });
});
