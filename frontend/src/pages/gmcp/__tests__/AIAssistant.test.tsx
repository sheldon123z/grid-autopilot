import { render, screen, act } from "@testing-library/react";
import { vi, describe, it, expect, beforeEach, afterEach } from "vitest";
import { BrowserRouter } from "react-router-dom";
import { GMCPAIAssistant } from "../AIAssistant";

vi.mock("../../../api/client", () => ({
  llmApi: {
    listProviders: vi.fn().mockResolvedValue({ providers: [] }),
    chatStream: vi.fn(),
  },
}));

vi.mock("../../../stores", () => ({
  useAppStore: () => ({ language: "en" }),
}));

vi.mock("../../../components/Chat", () => ({
  VirtualChatMessageList: vi.fn().mockImplementation(({ messages, isLoading }) => (
    <div data-testid="virtual-chat-list">
      {messages?.map((m: { id: string; content: string }, i: number) => (
        <div key={m.id || i} data-testid="chat-message">{m.content}</div>
      ))}
      {isLoading && <div data-testid="loading">Loading...</div>}
    </div>
  )),
}));

vi.mock("framer-motion", () => ({
  motion: {
    div: ({ children, ...props }: { children: React.ReactNode }) => <div {...props}>{children}</div>,
  },
  AnimatePresence: ({ children }: { children: React.ReactNode }) => <>{children}</>,
}));

vi.mock("use-debounce", () => ({
  useDebouncedCallback: (fn: (...args: unknown[]) => unknown) => fn,
}));

const localStorageMock = {
  getItem: vi.fn(),
  setItem: vi.fn(),
  removeItem: vi.fn(),
  clear: vi.fn(),
};
Object.defineProperty(window, "localStorage", { value: localStorageMock });

Element.prototype.scrollIntoView = vi.fn();

const renderWithRouter = (component: React.ReactNode) => {
  return render(<BrowserRouter>{component}</BrowserRouter>);
};

describe("GMCPAIAssistant", () => {
  beforeEach(() => {
    vi.useFakeTimers();
    localStorageMock.getItem.mockReturnValue(null);
  });

  afterEach(() => {
    vi.useRealTimers();
    vi.clearAllMocks();
  });

  it("renders the assistant header", async () => {
    renderWithRouter(<GMCPAIAssistant />);
    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });
    expect(screen.getByText("GMCP Data Cognition Assistant")).toBeInTheDocument();
  });

  it("renders quick prompt templates", async () => {
    renderWithRouter(<GMCPAIAssistant />);
    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });
    expect(screen.getByText("Quick prompts:")).toBeInTheDocument();
    expect(screen.getByText("Data Query")).toBeInTheDocument();
    expect(screen.getByText("Topology Analysis")).toBeInTheDocument();
    expect(screen.getByText("Knowledge Graph")).toBeInTheDocument();
    expect(screen.getByText("Digital Twin")).toBeInTheDocument();
  });

  it("renders the chat history sidebar", async () => {
    renderWithRouter(<GMCPAIAssistant />);
    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });
    expect(screen.getByText("Chat History")).toBeInTheDocument();
    // "New Chat" appears in both button and history list
    expect(screen.getAllByText("New Chat").length).toBeGreaterThan(0);
  });

  it("renders the input textarea", async () => {
    renderWithRouter(<GMCPAIAssistant />);
    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });
    expect(screen.getByPlaceholderText("Ask about data cognition...")).toBeInTheDocument();
  });

  it("renders keyboard shortcut hint", async () => {
    renderWithRouter(<GMCPAIAssistant />);
    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });
    expect(screen.getByText("Press Enter to send, Shift+Enter for new line")).toBeInTheDocument();
  });

});

