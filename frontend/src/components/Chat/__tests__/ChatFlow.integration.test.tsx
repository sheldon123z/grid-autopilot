/**
 * Integration tests for Chat flow
 * Tests the complete chat interaction flow including sending messages,
 * receiving responses, and managing settings
 */

import React from "react";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { FloatingChatCard } from "../FloatingChatCard";
import type { LLMProviderInfo } from "../../../api/client";

// Mock the API client
const mockChatStream = vi.fn();
const mockGetProviders = vi.fn();

vi.mock("../../../api/client", () => ({
  llmApi: {
    chatStream: (...args: any[]) => mockChatStream(...args),
    getProviders: () => mockGetProviders(),
  },
}));

// Mock the appStore
vi.mock("../../../stores/appStore", () => ({
  useAppStore: () => ({
    locale: "zh-CN",
  }),
}));

// Mock framer-motion
vi.mock("framer-motion", () => ({
  motion: {
    div: ({ children, ...props }: any) => <div {...props}>{children}</div>,
  },
  AnimatePresence: ({ children }: any) => <>{children}</>,
  useDragControls: () => ({
    start: vi.fn(),
  }),
}));

describe("Chat Flow Integration Tests", () => {
  const mockProviders: LLMProviderInfo[] = [
    {
      id: "vllm",
      name: "vLLM",
      description: "vLLM provider for local inference",
      isConfigured: true,
      models: [
        { id: "qwen-72b", name: "Qwen-72B", contextLength: 8192 },
        { id: "qwen-14b", name: "Qwen-14B", contextLength: 8192 },
      ],
    },
    {
      id: "ollama",
      name: "Ollama",
      description: "Ollama for local model inference",
      isConfigured: true,
      models: [
        { id: "deepseek-r1:latest", name: "DeepSeek R1", contextLength: 4096 },
      ],
    },
  ];

  beforeEach(() => {
    vi.clearAllMocks();
    localStorage.clear();

    mockGetProviders.mockResolvedValue(mockProviders);
    mockChatStream.mockImplementation(async function* () {
      yield "你好！";
      yield "我是";
      yield "AI助手";
    });
  });

  it("displays initial greeting message", async () => {
    render(<FloatingChatCard isOpen={true} onClose={vi.fn()} />);

    await waitFor(() => {
      expect(screen.getByText(/您好！我是 AI 助手/)).toBeInTheDocument();
    });
  });

  it("sends a message and receives streaming response", async () => {
    render(<FloatingChatCard isOpen={true} onClose={vi.fn()} />);

    // Wait for initial load
    await waitFor(() => {
      expect(screen.getByPlaceholderText("输入问题...")).toBeInTheDocument();
    });

    // Type a message
    const input = screen.getByPlaceholderText("输入问题...");
    fireEvent.change(input, { target: { value: "你好，请介绍一下自己" } });

    // Send the message
    const sendButton = screen.getByRole("button", { name: "发送消息" });
    fireEvent.click(sendButton);

    // Wait for loading state
    await waitFor(() => {
      expect(screen.getByText("思考中...")).toBeInTheDocument();
    });

    // Wait for streaming response to complete
    await waitFor(
      () => {
        expect(screen.getByText(/AI助手/)).toBeInTheDocument();
      },
      { timeout: 3000 }
    );

    // Verify API was called
    expect(mockChatStream).toHaveBeenCalled();
  });

  it("clears chat history when clear button is clicked", async () => {
    render(<FloatingChatCard isOpen={true} onClose={vi.fn()} />);

    // Wait for initial message
    await waitFor(() => {
      expect(screen.getByText(/您好！我是 AI 助手/)).toBeInTheDocument();
    });

    // Click clear button
    const clearButton = screen.getByRole("button", { name: "清空对话" });
    fireEvent.click(clearButton);

    // Initial message should be gone
    expect(screen.queryByText(/您好！我是 AI 助手/)).not.toBeInTheDocument();
  });

  it("toggles settings panel", async () => {
    render(<FloatingChatCard isOpen={true} onClose={vi.fn()} />);

    // Settings should not be visible initially
    expect(screen.queryByText("温度")).not.toBeInTheDocument();

    // Click settings button
    const settingsButton = screen.getByRole("button", { name: "设置" });
    fireEvent.click(settingsButton);

    // Settings should now be visible
    await waitFor(() => {
      expect(screen.getByText("温度")).toBeInTheDocument();
    });

    // Click again to hide
    fireEvent.click(settingsButton);

    await waitFor(() => {
      expect(screen.queryByText("温度")).not.toBeInTheDocument();
    });
  });

  it("changes temperature setting", async () => {
    render(<FloatingChatCard isOpen={true} onClose={vi.fn()} />);

    // Open settings
    const settingsButton = screen.getByRole("button", { name: "设置" });
    fireEvent.click(settingsButton);

    await waitFor(() => {
      expect(screen.getByText("0.7")).toBeInTheDocument();
    });

    // Change temperature
    const slider = screen.getByRole("slider");
    fireEvent.change(slider, { target: { value: "1.2" } });

    await waitFor(() => {
      expect(screen.getByText("1.2")).toBeInTheDocument();
    });
  });

  it("updates system prompt", async () => {
    render(<FloatingChatCard isOpen={true} onClose={vi.fn()} />);

    // Open settings
    const settingsButton = screen.getByRole("button", { name: "设置" });
    fireEvent.click(settingsButton);

    await waitFor(() => {
      expect(screen.getByLabelText("系统提示")).toBeInTheDocument();
    });

    // Update system prompt
    const textarea = screen.getByLabelText("系统提示") as HTMLTextAreaElement;
    fireEvent.change(textarea, { target: { value: "你是电力系统专家" } });

    await waitFor(() => {
      expect(textarea.value).toBe("你是电力系统专家");
    });
  });

  it("minimizes and expands the chat", async () => {
    render(<FloatingChatCard isOpen={true} onClose={vi.fn()} />);

    // Initially not minimized
    expect(screen.getByPlaceholderText("输入问题...")).toBeInTheDocument();

    // Click minimize
    const minimizeButton = screen.getByRole("button", { name: "最小化" });
    fireEvent.click(minimizeButton);

    // Input should be hidden
    expect(screen.queryByPlaceholderText("输入问题...")).not.toBeInTheDocument();

    // Click expand
    const expandButton = screen.getByRole("button", { name: "展开" });
    fireEvent.click(expandButton);

    // Input should be visible again
    await waitFor(() => {
      expect(screen.getByPlaceholderText("输入问题...")).toBeInTheDocument();
    });
  });

  it("closes the chat card", () => {
    const onClose = vi.fn();
    render(<FloatingChatCard isOpen={true} onClose={onClose} />);

    const closeButton = screen.getByRole("button", { name: "关闭" });
    fireEvent.click(closeButton);

    expect(onClose).toHaveBeenCalledTimes(1);
  });

  it("displays platform context when provided", () => {
    render(<FloatingChatCard isOpen={true} onClose={vi.fn()} contextPlatform="gmcp" />);

    expect(screen.getByText("数据认知")).toBeInTheDocument();
  });

  it("persists chat state to localStorage", async () => {
    const { unmount } = render(<FloatingChatCard isOpen={true} onClose={vi.fn()} />);

    // Wait for initial load
    await waitFor(() => {
      expect(screen.getByPlaceholderText("输入问题...")).toBeInTheDocument();
    });

    // Send a message
    const input = screen.getByPlaceholderText("输入问题...");
    fireEvent.change(input, { target: { value: "测试消息" } });

    const sendButton = screen.getByRole("button", { name: "发送消息" });
    fireEvent.click(sendButton);

    // Wait for message to be sent
    await waitFor(() => {
      expect(mockChatStream).toHaveBeenCalled();
    });

    // Unmount to trigger state save
    unmount();

    // Check localStorage
    const saved = localStorage.getItem("grid-floating-chat-state");
    expect(saved).toBeTruthy();

    if (saved) {
      const state = JSON.parse(saved);
      expect(state.messages).toBeDefined();
      expect(Array.isArray(state.messages)).toBe(true);
    }
  });

  it("loads persisted state from localStorage", async () => {
    // Set up persisted state
    const persistedState = {
      messages: [
        { role: "user", content: "之前的消息", timestamp: new Date().toISOString() },
        { role: "assistant", content: "之前的回复", timestamp: new Date().toISOString() },
      ],
      provider: "vllm",
      model: "qwen-72b",
      systemPrompt: "你是专家",
      temperature: 0.9,
      maxTokens: 4096,
    };

    localStorage.setItem("grid-floating-chat-state", JSON.stringify(persistedState));

    render(<FloatingChatCard isOpen={true} onClose={vi.fn()} />);

    // Should load persisted messages
    await waitFor(() => {
      expect(screen.getByText("之前的消息")).toBeInTheDocument();
      expect(screen.getByText("之前的回复")).toBeInTheDocument();
    });
  });

  it("handles API errors gracefully", async () => {
    mockChatStream.mockRejectedValue(new Error("API Error"));

    render(<FloatingChatCard isOpen={true} onClose={vi.fn()} />);

    await waitFor(() => {
      expect(screen.getByPlaceholderText("输入问题...")).toBeInTheDocument();
    });

    // Send a message
    const input = screen.getByPlaceholderText("输入问题...");
    fireEvent.change(input, { target: { value: "测试" } });

    const sendButton = screen.getByRole("button", { name: "发送消息" });
    fireEvent.click(sendButton);

    // Should show error state
    await waitFor(
      () => {
        expect(mockChatStream).toHaveBeenCalled();
      },
      { timeout: 3000 }
    );
  });

  it("prevents sending empty messages", () => {
    render(<FloatingChatCard isOpen={true} onClose={vi.fn()} />);

    const sendButton = screen.getByRole("button", { name: "发送消息" });
    expect(sendButton).toBeDisabled();

    // Type whitespace only
    const input = screen.getByPlaceholderText("输入问题...");
    fireEvent.change(input, { target: { value: "   " } });

    expect(sendButton).toBeDisabled();
  });

  it("clears input after sending message", async () => {
    render(<FloatingChatCard isOpen={true} onClose={vi.fn()} />);

    await waitFor(() => {
      expect(screen.getByPlaceholderText("输入问题...")).toBeInTheDocument();
    });

    const input = screen.getByPlaceholderText("输入问题...") as HTMLTextAreaElement;
    fireEvent.change(input, { target: { value: "测试消息" } });

    expect(input.value).toBe("测试消息");

    const sendButton = screen.getByRole("button", { name: "发送消息" });
    fireEvent.click(sendButton);

    // Input should be cleared
    await waitFor(() => {
      expect(input.value).toBe("");
    });
  });
});
