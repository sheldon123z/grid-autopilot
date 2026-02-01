import { render, screen, fireEvent, act } from "@testing-library/react";
import { vi, beforeEach, afterEach, describe, it, expect } from "vitest";
import { BrowserRouter } from "react-router-dom";
import { HelpPage } from "../HelpPage";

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
  },
  AnimatePresence: ({ children }: { children: React.ReactNode }) => (
    <>{children}</>
  ),
}));

const mockAppState = {
  language: "en" as const,
};

const mockChatState = {
  messages: [],
  isLoading: false,
};

vi.mock("../../stores", () => ({
  useAppStore: () => mockAppState,
}));

vi.mock("../../stores/chatStore", () => ({
  useChatStore: () => mockChatState,
}));

const renderWithRouter = (component: React.ReactNode) => {
  return render(<BrowserRouter>{component}</BrowserRouter>);
};

describe("HelpPage", () => {
  beforeEach(() => {
    vi.useFakeTimers();
  });

  afterEach(() => {
    vi.useRealTimers();
    vi.clearAllMocks();
  });

  it("renders the help page with title", async () => {
    renderWithRouter(<HelpPage />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    expect(screen.getByText("Help & Documentation")).toBeInTheDocument();
  });

  it("renders the search input", async () => {
    renderWithRouter(<HelpPage />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    expect(screen.getByPlaceholderText("Search documentation...")).toBeInTheDocument();
  });

  it("renders documentation sections", async () => {
    renderWithRouter(<HelpPage />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    expect(screen.getByText("Quick Start")).toBeInTheDocument();
    expect(screen.getByText("GMCP Platform")).toBeInTheDocument();
    expect(screen.getByText("ISDP Platform")).toBeInTheDocument();
    expect(screen.getByText("FCDS Platform")).toBeInTheDocument();
    expect(screen.getByText("API Reference")).toBeInTheDocument();
  });

  it("renders Ask AI button", async () => {
    renderWithRouter(<HelpPage />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    expect(screen.getByText("Ask AI")).toBeInTheDocument();
  });

  it("filters documentation on search", async () => {
    renderWithRouter(<HelpPage />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    const searchInput = screen.getByPlaceholderText("Search documentation...");
    fireEvent.change(searchInput, { target: { value: "topology" } });

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    expect(screen.getByText("Topology Modeling")).toBeInTheDocument();
  });

  it("renders quick start section items", async () => {
    renderWithRouter(<HelpPage />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    expect(screen.getByText("System Introduction")).toBeInTheDocument();
    expect(screen.getByText("Getting Started")).toBeInTheDocument();
    expect(screen.getByText("Dashboard Guide")).toBeInTheDocument();
  });
});
