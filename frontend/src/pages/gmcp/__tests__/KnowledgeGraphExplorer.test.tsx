import { render, screen, fireEvent, act } from "@testing-library/react";
import { vi, beforeEach, afterEach } from "vitest";
import { KnowledgeGraphExplorer } from "../KnowledgeGraphExplorer";

// Mock Monaco editor
vi.mock("@monaco-editor/react", () => ({
  default: ({ value, onChange }: { value: string; onChange: (v: string) => void }) => (
    <textarea
      data-testid="monaco-editor-mock"
      value={value}
      onChange={(e) => onChange(e.target.value)}
    />
  ),
}));

describe("KnowledgeGraphExplorer", () => {
  beforeEach(() => {
    vi.useFakeTimers();
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it("renders the page with header", async () => {
    render(<KnowledgeGraphExplorer />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(600);
    });

    expect(screen.getByText("Knowledge Graph Explorer")).toBeInTheDocument();
    expect(screen.getByText(/Neo4j interactive browser/)).toBeInTheDocument();
  });

  it("renders Cypher query editor", async () => {
    render(<KnowledgeGraphExplorer />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(600);
    });

    expect(screen.getByText("Cypher Query")).toBeInTheDocument();
    expect(screen.getByTestId("monaco-editor-mock")).toBeInTheDocument();
  });

  it("renders execute query button", async () => {
    render(<KnowledgeGraphExplorer />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(600);
    });

    expect(screen.getByRole("button", { name: /Execute Query/ })).toBeInTheDocument();
  });

  it("renders tab navigation for views", async () => {
    render(<KnowledgeGraphExplorer />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(600);
    });

    expect(screen.getByRole("button", { name: /graph/i })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /table/i })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /json/i })).toBeInTheDocument();
  });

  it("can switch between tabs", async () => {
    render(<KnowledgeGraphExplorer />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(600);
    });

    const tableTab = screen.getByRole("button", { name: /table/i });
    fireEvent.click(tableTab);

    // Table view should show a table element
    expect(screen.getByRole("table")).toBeInTheDocument();
  });

  it("displays query history section", async () => {
    render(<KnowledgeGraphExplorer />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(600);
    });

    expect(screen.getByText("Query History")).toBeInTheDocument();
  });

  it("shows entity details prompt when no entity selected", async () => {
    render(<KnowledgeGraphExplorer />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(600);
    });

    expect(screen.getByText("Select an Entity")).toBeInTheDocument();
    expect(screen.getByText("Click an entity to view details")).toBeInTheDocument();
  });

  it("displays query statistics after execution", async () => {
    render(<KnowledgeGraphExplorer />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(600);
    });

    // After initial load, should show entity and relation counts
    expect(screen.getByText(/\d+ entities/)).toBeInTheDocument();
    expect(screen.getByText(/\d+ relations/)).toBeInTheDocument();
  });

  it("can switch to JSON view", async () => {
    render(<KnowledgeGraphExplorer />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(600);
    });

    const jsonTab = screen.getByRole("button", { name: /json/i });
    fireEvent.click(jsonTab);

    // JSON view shows pre element with JSON content
    const preElements = screen.getAllByText(/"entities"/);
    expect(preElements.length).toBeGreaterThan(0);
  });
});
