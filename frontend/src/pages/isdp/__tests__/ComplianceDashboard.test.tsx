import { render, screen, waitFor, cleanup, act, fireEvent } from "@testing-library/react";
import { vi, describe, it, expect, beforeEach, afterEach } from "vitest";
import { BrowserRouter } from "react-router-dom";
import React from "react";

const mockFeedbackApi = {
  getSummary: vi.fn().mockResolvedValue({
    total: 150,
    ratingsAvg: 4.2,
    correctionRate: 0.15,
    rejectionRate: 0.05,
  }),
  getRecent: vi.fn().mockResolvedValue([
    {
      feedback_id: "fb-001",
      feedback_type: "rating",
      session_id: "sess-123",
      task_id: "task-001",
      agent_id: "autopilot",
      rating: { stars: 4, tags: ["helpful"], comment: "Good suggestion" },
      timestamp: "2026-01-27T10:00:00Z",
    },
    {
      feedback_id: "fb-002",
      feedback_type: "correction",
      session_id: "sess-124",
      task_id: "task-002",
      agent_id: "chat-agent",
      correction: { original_suggestion: "old", user_correction: "new" },
      timestamp: "2026-01-27T09:00:00Z",
    },
    {
      feedback_id: "fb-003",
      feedback_type: "rejection",
      session_id: "sess-125",
      task_id: "task-003",
      agent_id: "autopilot",
      rejection: { reason: "Not applicable" },
      timestamp: "2026-01-27T08:00:00Z",
    },
  ]),
};

vi.mock("../../services/feedbackApi", () => ({
  feedbackApi: mockFeedbackApi,
}));

// Mock framer-motion to avoid animation issues in tests
vi.mock("framer-motion", () => ({
  motion: {
    div: ({ children, whileHover, whileTap, variants, layout, layoutId, initial, animate, exit, transition, ...props }: any) => <div {...props}>{children}</div>,
    button: ({ children, whileHover, whileTap, variants, layout, layoutId, initial, animate, exit, transition, ...props }: any) => <button {...props}>{children}</button>,
    circle: ({ initial, animate, transition, ...props }: any) => <circle {...props} />,
    span: ({ children, whileHover, whileTap, variants, layout, layoutId, initial, animate, exit, transition, ...props }: any) => <span {...props}>{children}</span>,
  },
  AnimatePresence: ({ children }: any) => <>{children}</>,
}));

import { ComplianceDashboard } from "../ComplianceDashboard";

const renderWithRouter = (component: React.ReactNode) => {
  return render(<BrowserRouter>{component}</BrowserRouter>);
};

describe("ComplianceDashboard", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mockFeedbackApi.getSummary.mockResolvedValue({
      total: 150,
      ratingsAvg: 4.2,
      correctionRate: 0.15,
      rejectionRate: 0.05,
    });
    mockFeedbackApi.getRecent.mockResolvedValue([
      {
        feedback_id: "fb-001",
        feedback_type: "rating",
        session_id: "sess-123",
        task_id: "task-001",
        agent_id: "autopilot",
        rating: { stars: 4, tags: ["helpful"], comment: "Good suggestion" },
        timestamp: "2026-01-27T10:00:00Z",
      },
    ]);
  });

  afterEach(() => {
    cleanup();
  });

  it("renders the page title", async () => {
    renderWithRouter(<ComplianceDashboard />);

    await waitFor(() => {
      expect(screen.getByText("Compliance Dashboard")).toBeInTheDocument();
    });
  });

  it("renders the subtitle", async () => {
    renderWithRouter(<ComplianceDashboard />);

    await waitFor(() => {
      expect(
        screen.getByText(/Monitor AI agent feedback quality and compliance metrics/)
      ).toBeInTheDocument();
    });
  });

  it("renders metric labels", async () => {
    renderWithRouter(<ComplianceDashboard />);

    await waitFor(() => {
      expect(screen.getByText("Total Feedback")).toBeInTheDocument();
    });

    expect(screen.getByText("Avg Rating")).toBeInTheDocument();
    expect(screen.getByText("Correction Rate")).toBeInTheDocument();
    expect(screen.getByText("Rejection Rate")).toBeInTheDocument();
  });

  it("renders recent feedback section", async () => {
    renderWithRouter(<ComplianceDashboard />);

    await waitFor(() => {
      expect(screen.getByText("Recent Feedback")).toBeInTheDocument();
    });
  });

  it("renders filter tabs with counts", async () => {
    renderWithRouter(<ComplianceDashboard />);

    await waitFor(() => {
      // Check for All filter tab which includes the count
      expect(screen.getByText(/^All \(/)).toBeInTheDocument();
    });

    // Check for type-specific filter tabs - use getAllByText for duplicates
    const ratingButtons = screen.getAllByText(/Rating/);
    expect(ratingButtons.length).toBeGreaterThan(0);

    const correctionButtons = screen.getAllByText(/Correction/);
    expect(correctionButtons.length).toBeGreaterThan(0);

    const rejectionButtons = screen.getAllByText(/Rejection/);
    expect(rejectionButtons.length).toBeGreaterThan(0);
  });

  it("renders refresh button", async () => {
    renderWithRouter(<ComplianceDashboard />);

    await waitFor(() => {
      expect(screen.getByText("Refresh")).toBeInTheDocument();
    });
  });

  it("calls API on mount", async () => {
    renderWithRouter(<ComplianceDashboard />);

    // Wait for loading to complete by checking for content
    await waitFor(() => {
      expect(screen.getByText("Recent Feedback")).toBeInTheDocument();
    }, { timeout: 3000 });

    // Verify API was called
    expect(mockFeedbackApi.getSummary).toHaveBeenCalled();
    expect(mockFeedbackApi.getRecent).toHaveBeenCalledWith(30);
  });

  it("shows last 30 days label in footer", async () => {
    renderWithRouter(<ComplianceDashboard />);

    await waitFor(() => {
      expect(screen.getByText("Last 30 days")).toBeInTheDocument();
    });
  });

  it("shows compliance rate in footer", async () => {
    renderWithRouter(<ComplianceDashboard />);

    await waitFor(() => {
      // 1 - 0.05 = 0.95 = 95.0%
      expect(screen.getByText(/Compliance Rate:/)).toBeInTheDocument();
    });
  });

  it("renders detail panel placeholder when no item selected", async () => {
    renderWithRouter(<ComplianceDashboard />);

    await waitFor(() => {
      expect(
        screen.getByText("Select a feedback item to view details")
      ).toBeInTheDocument();
    });
  });

  it("displays metric descriptions", async () => {
    renderWithRouter(<ComplianceDashboard />);

    await waitFor(() => {
      expect(
        screen.getByText("Total feedback submissions in period")
      ).toBeInTheDocument();
    });

    expect(screen.getByText("Average star rating from users")).toBeInTheDocument();
    expect(
      screen.getByText("Percentage of corrected suggestions")
    ).toBeInTheDocument();
    expect(
      screen.getByText("Percentage of rejected suggestions")
    ).toBeInTheDocument();
  });
});
