import { render, screen, waitFor } from "@testing-library/react";
import { vi, describe, it, expect, beforeEach } from "vitest";
import { BrowserRouter } from "react-router-dom";

vi.mock("../../stores/executionStore", () => ({
  useExecutionStore: (selector?: (state: Record<string, unknown>) => unknown) => {
    const state = {
      executions: [],
      details: {},
      selectedExecutionKey: null,
      notifications: [],
      lastStatuses: {},
      isLoading: false,
      error: null,
      pollingId: null,
      hasLoadedOnce: false,
      loadExecutions: vi.fn(),
      loadExecutionDetail: vi.fn(),
      selectExecution: vi.fn(),
      markNotificationRead: vi.fn(),
      startPolling: vi.fn(),
      stopPolling: vi.fn(),
      reset: vi.fn(),
    };
    if (selector) {
      return selector(state);
    }
    return state;
  },
}));

import { ExecutionCenter } from "../ExecutionCenter";

const renderWithRouter = (component: React.ReactNode) => {
  return render(<BrowserRouter>{component}</BrowserRouter>);
};

describe("ExecutionCenter", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("renders the page title", async () => {
    renderWithRouter(<ExecutionCenter />);
    
    await waitFor(() => {
      expect(screen.getByText("Execution Center")).toBeInTheDocument();
    });
  });

  it("renders the subtitle", async () => {
    renderWithRouter(<ExecutionCenter />);
    
    await waitFor(() => {
      expect(screen.getByText(/Track background executions/)).toBeInTheDocument();
    });
  });

  it("renders filter tabs", async () => {
    renderWithRouter(<ExecutionCenter />);
    
    await waitFor(() => {
      expect(screen.getByText("All")).toBeInTheDocument();
    });
  });

  it("renders Running filter tab", async () => {
    renderWithRouter(<ExecutionCenter />);
    
    await waitFor(() => {
      expect(screen.getAllByText("Running").length).toBeGreaterThan(0);
    });
  });

  it("renders Completed filter tab", async () => {
    renderWithRouter(<ExecutionCenter />);
    
    await waitFor(() => {
      expect(screen.getAllByText("Completed").length).toBeGreaterThan(0);
    });
  });

  it("shows empty state message when no execution selected", async () => {
    renderWithRouter(<ExecutionCenter />);
    
    await waitFor(() => {
      expect(screen.getByText(/Select an execution to view details/)).toBeInTheDocument();
    });
  });
});
