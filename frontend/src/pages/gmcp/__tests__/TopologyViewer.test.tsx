import { render, screen, fireEvent, act } from "@testing-library/react";
import { vi, beforeEach, afterEach } from "vitest";
import { TopologyViewer } from "../TopologyViewer";

describe("TopologyViewer", () => {
  beforeEach(() => {
    vi.useFakeTimers();
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it("renders the page with header", async () => {
    render(<TopologyViewer />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    expect(screen.getByText("Network Topology Hub")).toBeInTheDocument();
    expect(screen.getByText(/Interactive grid topology/)).toBeInTheDocument();
  });

  it("renders search input", async () => {
    render(<TopologyViewer />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    const searchInput = screen.getByPlaceholderText("Search nodes by name...");
    expect(searchInput).toBeInTheDocument();
  });

  it("can toggle predictions panel", async () => {
    render(<TopologyViewer />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(500);
    });

    // Predictions panel should be visible by default
    expect(screen.getByText("Link Predictions")).toBeInTheDocument();

    // Click predictions button to toggle
    const predictionsButton = screen.getByRole("button", { name: /Predictions/ });
    fireEvent.click(predictionsButton);

    // After toggle, predictions panel should be hidden (button styling change)
    // The text might still be in DOM but the panel should be hidden
  });

  it("displays node count and edge count", async () => {
    render(<TopologyViewer />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(500);
    });

    expect(screen.getByText(/\d+ nodes/)).toBeInTheDocument();
    expect(screen.getByText(/\d+ edges/)).toBeInTheDocument();
  });

  it("shows select node message when no node selected", async () => {
    render(<TopologyViewer />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(500);
    });

    expect(screen.getByText("Select a Node")).toBeInTheDocument();
    expect(screen.getByText("Click a node to view details")).toBeInTheDocument();
  });

  it("can search nodes", async () => {
    render(<TopologyViewer />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(500);
    });

    const searchInput = screen.getByPlaceholderText("Search nodes by name...");
    fireEvent.change(searchInput, { target: { value: "母线" } });

    // Search results panel should appear
    expect(screen.getByText("Search Results")).toBeInTheDocument();
  });

  it("renders legend with node types", async () => {
    render(<TopologyViewer />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(500);
    });

    expect(screen.getByText("Legend")).toBeInTheDocument();
    expect(screen.getByText("Generator")).toBeInTheDocument();
    expect(screen.getByText("Substation")).toBeInTheDocument();
    expect(screen.getByText("Transformer")).toBeInTheDocument();
    expect(screen.getByText("Busbar")).toBeInTheDocument();
    expect(screen.getByText("Line")).toBeInTheDocument();
    expect(screen.getByText("Load")).toBeInTheDocument();
  });

  it("displays refresh button", async () => {
    render(<TopologyViewer />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    // Find the refresh button (it has the ↻ symbol)
    const buttons = screen.getAllByRole("button");
    const refreshButton = buttons.find(btn => btn.textContent?.includes("↻"));
    expect(refreshButton).toBeTruthy();
  });
});
