import { render, screen, act } from "@testing-library/react";
import { vi, describe, it, expect, beforeEach, afterEach } from "vitest";
import { BrowserRouter } from "react-router-dom";
import { LLMAssistant } from "../LLMAssistant";

vi.mock("../../../api/client", () => ({
  llmApi: {
    listProviders: vi.fn().mockResolvedValue({ providers: [] }),
    listTemplates: vi.fn().mockResolvedValue([]),
    chatStream: vi.fn(),
    ollamaStatus: vi.fn().mockResolvedValue({ status: "online" }),
  },
  chatSessionApi: {},
}));

vi.mock("../../../stores", () => ({
  useAppStore: () => ({ language: "en" }),
  useLLMConfigStore: () => ({
    activeProvider: "ollama",
    activeModel: "deepseek-r1:latest",
    availableProviders: [],
    defaultSettings: { systemPrompt: "", temperature: 0.7, maxTokens: 4096 },
    setActiveProvider: vi.fn(),
    setActiveModel: vi.fn(),
    fetchProviders: vi.fn().mockResolvedValue([]),
  }),
}));

vi.mock("../../../types/llm", () => ({
  PROVIDER_DISPLAY_CONFIG: {
    ollama: { name: "Ollama", nameZh: "Ollama", category: "local", color: "text-grid-isdp" },
    openai: { name: "OpenAI", nameZh: "OpenAI", category: "cloud", color: "text-green-500" },
  },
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

describe("LLMAssistant", () => {
  beforeEach(() => {
    vi.useFakeTimers();
    localStorageMock.getItem.mockReturnValue(null);
  });

  afterEach(() => {
    vi.useRealTimers();
    vi.clearAllMocks();
  });

  it("renders the assistant header", async () => {
    renderWithRouter(<LLMAssistant />);
    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });
    expect(screen.getByText("AI Scheduling Assistant")).toBeInTheDocument();
  });

  it("renders the chat history sidebar", async () => {
    renderWithRouter(<LLMAssistant />);
    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });
    expect(screen.getByText("Chat History")).toBeInTheDocument();
    // "New Chat" appears in both button and history list, use getAllByText
    expect(screen.getAllByText("New Chat").length).toBeGreaterThan(0);
  });

  it("renders the input textarea", async () => {
    renderWithRouter(<LLMAssistant />);
    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });
    expect(screen.getByPlaceholderText("Type your message...")).toBeInTheDocument();
  });

  it("renders AI disclaimer text", async () => {
    renderWithRouter(<LLMAssistant />);
    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });
    expect(screen.getByText("AI responses are for reference only")).toBeInTheDocument();
  });

  it("renders settings button", async () => {
    renderWithRouter(<LLMAssistant />);
    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });
    const settingsButtons = screen.getAllByRole("button");
    expect(settingsButtons.length).toBeGreaterThan(0);
  });
});
