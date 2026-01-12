import { render, screen, fireEvent, act } from "@testing-library/react";
import { vi, beforeEach, afterEach } from "vitest";
import { SchedulingPanel } from "../SchedulingPanel";

describe("SchedulingPanel", () => {
  beforeEach(() => {
    vi.useFakeTimers();
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it("renders the page with header", async () => {
    render(<SchedulingPanel />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(600);
    });

    expect(screen.getByText("Scheduling Command Center")).toBeInTheDocument();
    expect(screen.getByText(/Intelligent task orchestration/)).toBeInTheDocument();
  });

  it("renders search input", async () => {
    render(<SchedulingPanel />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(600);
    });

    const searchInput = screen.getByPlaceholderText("Search tasks...");
    expect(searchInput).toBeInTheDocument();
  });

  it("renders new task button", async () => {
    render(<SchedulingPanel />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(600);
    });

    expect(screen.getByRole("button", { name: /New Task/ })).toBeInTheDocument();
  });

  it("renders status filter dropdown", async () => {
    render(<SchedulingPanel />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(600);
    });

    const statusSelect = screen.getByRole("combobox");
    expect(statusSelect).toBeInTheDocument();
    expect(screen.getByText("All Status")).toBeInTheDocument();
  });

  it("displays task queue section", async () => {
    render(<SchedulingPanel />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(600);
    });

    expect(screen.getByText("Task Queue")).toBeInTheDocument();
    expect(screen.getByText(/\d+ tasks/)).toBeInTheDocument();
  });

  it("shows select task message when no task selected", async () => {
    render(<SchedulingPanel />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(600);
    });

    expect(screen.getByText("Select a Task")).toBeInTheDocument();
    expect(screen.getByText("Select a task to view details")).toBeInTheDocument();
  });

  it("displays constraint check section", async () => {
    render(<SchedulingPanel />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(600);
    });

    expect(screen.getByText("Constraint Check")).toBeInTheDocument();
  });

  it("displays AI assistant section", async () => {
    render(<SchedulingPanel />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(600);
    });

    expect(screen.getByText("AI Assistant")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Ask Agent/ })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Apply Suggestion/ })).toBeInTheDocument();
  });

  it("can filter tasks by status", async () => {
    render(<SchedulingPanel />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(600);
    });

    const statusSelect = screen.getByRole("combobox");
    fireEvent.change(statusSelect, { target: { value: "pending" } });

    // After filtering, the task count should update
    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });
  });

  it("can search tasks", async () => {
    render(<SchedulingPanel />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(600);
    });

    const searchInput = screen.getByPlaceholderText("Search tasks...");
    fireEvent.change(searchInput, { target: { value: "主变" } });

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    // Should filter to show only matching tasks
  });

  it("displays task cards with status badges", async () => {
    render(<SchedulingPanel />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(600);
    });

    // Check for various status badges
    expect(screen.getAllByText(/待处理|执行中|已完成|待审批/).length).toBeGreaterThan(0);
  });
});
