import { render, screen, act } from "@testing-library/react";
import { vi, describe, it, expect, beforeEach, afterEach } from "vitest";
import { BrowserRouter } from "react-router-dom";
import { FCDSAIAssistant } from "../AIAssistant";

vi.mock("../../../api/client", () => ({
  llmApi: {
    listProviders: vi.fn().mockResolvedValue({ providers: [] }),
    chatStream: vi.fn(),
  },
}));

vi.mock("../../../stores", () => ({
  useAppStore: () => ({ language: "en" }),
}));

vi.mock("../../../hooks/useLocale", () => ({
  useLocale: () => ({
    t: (key: string) => {
      const translations: Record<string, string> = {
        "faultAssistant.title": "FCDS Fault Handling Assistant",
        "faultAssistant.subtitle": "Alarm Analysis · Fault Diagnosis · Situation Awareness · Decision Support",
        "faultAssistant.welcomeMessage": "Hello! I am the FCDS fault handling assistant.",
        "faultAssistant.newChat": "New Chat",
        "faultAssistant.chatHistory": "Chat History",
        "faultAssistant.newSession": "New Session",
        "faultAssistant.templates": "Quick prompts",
        "faultAssistant.inputPlaceholder": "Describe the fault situation...",
        "faultAssistant.sendHint": "Press Enter to send, Shift+Enter for new line",
        "faultAssistant.diagnosing": "Analyzing...",
        "faultAssistant.alarmanalysis": "Alarm Analysis",
        "faultAssistant.faultdiagnosis": "Fault Diagnosis",
        "faultAssistant.situationawareness": "Situation Awareness",
        "faultAssistant.decisionsupport": "Decision Support",
      };
      return translations[key] || key;
    },
  }),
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

describe("FCDSAIAssistant", () => {
  beforeEach(() => {
    vi.useFakeTimers();
    localStorageMock.getItem.mockReturnValue(null);
  });

  afterEach(() => {
    vi.useRealTimers();
    vi.clearAllMocks();
  });

  it("renders the assistant header", async () => {
    renderWithRouter(<FCDSAIAssistant />);
    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });
    expect(screen.getByText("FCDS Fault Handling Assistant")).toBeInTheDocument();
  });

  it("renders quick prompt templates", async () => {
    renderWithRouter(<FCDSAIAssistant />);
    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });
    expect(screen.getByText("Quick prompts:")).toBeInTheDocument();
    expect(screen.getByText("Alarm Analysis")).toBeInTheDocument();
    expect(screen.getByText("Fault Diagnosis")).toBeInTheDocument();
    expect(screen.getByText("Situation Awareness")).toBeInTheDocument();
    expect(screen.getByText("Decision Support")).toBeInTheDocument();
  });

  it("renders the chat history sidebar", async () => {
    renderWithRouter(<FCDSAIAssistant />);
    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });
    expect(screen.getByText("Chat History")).toBeInTheDocument();
    expect(screen.getByText("New Session")).toBeInTheDocument();
  });

  it("renders the input textarea", async () => {
    renderWithRouter(<FCDSAIAssistant />);
    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });
    expect(screen.getByPlaceholderText("Describe the fault situation...")).toBeInTheDocument();
  });

  it("renders keyboard shortcut hint", async () => {
    renderWithRouter(<FCDSAIAssistant />);
    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });
    expect(screen.getByText("Press Enter to send, Shift+Enter for new line")).toBeInTheDocument();
  });

  it("renders the subtitle with features", async () => {
    renderWithRouter(<FCDSAIAssistant />);
    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });
    expect(screen.getByText("Alarm Analysis · Fault Diagnosis · Situation Awareness · Decision Support")).toBeInTheDocument();
  });
});
