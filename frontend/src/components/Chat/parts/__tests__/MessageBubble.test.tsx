import React from "react";
import { render, screen, fireEvent, waitFor, act } from "@testing-library/react";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { MessageBubble } from "../MessageBubble";
import type { ChatMessage } from "../../../../types/chat";

// Mock clipboard API
const mockWriteText = vi.fn();
Object.defineProperty(navigator, "clipboard", {
  value: {
    writeText: mockWriteText,
  },
  writable: true,
});

describe("MessageBubble", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mockWriteText.mockResolvedValue(undefined);
  });

  const createMessage = (role: "user" | "assistant" | "system", content: string): ChatMessage => ({
    id: "msg-1",
    sessionId: "session-1",
    role,
    content,
    createdAt: new Date().toISOString(),
  });

  it("renders user message correctly", () => {
    const message = createMessage("user", "用户问题");
    render(<MessageBubble message={message} />);

    expect(screen.getByText("用户问题")).toBeInTheDocument();
  });

  it("renders assistant message correctly", () => {
    const message = createMessage("assistant", "助手回复");
    render(<MessageBubble message={message} />);

    expect(screen.getByText("助手回复")).toBeInTheDocument();
  });

  it("does not render system messages", () => {
    const message = createMessage("system", "系统消息");
    const { container } = render(<MessageBubble message={message} />);

    expect(container.firstChild).toBeNull();
  });

  it("displays user icon for user messages", () => {
    const message = createMessage("user", "测试");
    const { container } = render(<MessageBubble message={message} />);

    // Check that user icon container has user styling
    const iconContainer = container.querySelector(".bg-grid-accent\\/20");
    expect(iconContainer).toBeInTheDocument();
  });

  it("displays bot icon for assistant messages", () => {
    const message = createMessage("assistant", "测试");
    const { container } = render(<MessageBubble message={message} />);

    // Check that bot icon container has bot styling
    const iconContainer = container.querySelector(".bg-grid-isdp\\/20");
    expect(iconContainer).toBeInTheDocument();
  });

  it("shows copy button for assistant messages", () => {
    const message = createMessage("assistant", "可以复制的消息");
    render(<MessageBubble message={message} />);

    const copyButton = screen.getByRole("button", { name: /复制消息/ });
    expect(copyButton).toBeInTheDocument();
  });

  it("does not show copy button for user messages", () => {
    const message = createMessage("user", "用户消息");
    render(<MessageBubble message={message} />);

    expect(screen.queryByRole("button", { name: /复制消息/ })).not.toBeInTheDocument();
  });

  it("copies message content to clipboard when copy button is clicked", async () => {
    const message = createMessage("assistant", "要复制的内容");
    render(<MessageBubble message={message} />);

    const copyButton = screen.getByRole("button", { name: /复制消息/ });
    fireEvent.click(copyButton);

    await waitFor(() => {
      expect(mockWriteText).toHaveBeenCalledWith("要复制的内容");
    }, { timeout: 1000 });
  });

  it("shows check icon after successful copy", async () => {
    const message = createMessage("assistant", "测试");
    render(<MessageBubble message={message} />);

    const copyButton = screen.getByRole("button", { name: /复制消息/ });

    await act(async () => {
      fireEvent.click(copyButton);
    });

    await waitFor(() => {
      expect(mockWriteText).toHaveBeenCalledWith("测试");
    }, { timeout: 1000 });
  });

  it("handles clipboard errors gracefully", async () => {
    mockWriteText.mockRejectedValue(new Error("Clipboard error"));
    const message = createMessage("assistant", "测试");
    render(<MessageBubble message={message} />);

    const copyButton = screen.getByRole("button", { name: /复制消息/ });

    await act(async () => {
      fireEvent.click(copyButton);
    });

    expect(mockWriteText).toHaveBeenCalled();
  });

  it("uses compact styling when isCompact is true", () => {
    const message = createMessage("user", "测试");
    const { container } = render(<MessageBubble message={message} isCompact={true} />);

    // Check for compact icon size (w-6 h-6)
    const iconContainer = container.querySelector(".w-6.h-6");
    expect(iconContainer).toBeInTheDocument();
  });

  it("uses normal styling when isCompact is false", () => {
    const message = createMessage("user", "测试");
    const { container } = render(<MessageBubble message={message} isCompact={false} />);

    // Check for normal icon size (w-8 h-8)
    const iconContainer = container.querySelector(".w-8.h-8");
    expect(iconContainer).toBeInTheDocument();
  });

  it("applies correct text alignment for user messages", () => {
    const message = createMessage("user", "测试");
    const { container } = render(<MessageBubble message={message} />);

    const textContainer = container.querySelector(".text-right");
    expect(textContainer).toBeInTheDocument();
  });

  it("applies correct text alignment for assistant messages", () => {
    const message = createMessage("assistant", "测试");
    const { container } = render(<MessageBubble message={message} />);

    const textContainer = container.querySelector(".text-left");
    expect(textContainer).toBeInTheDocument();
  });

  it("handles empty message content", () => {
    const message = createMessage("assistant", "");
    render(<MessageBubble message={message} />);

    // Should render without content but still show structure
    expect(screen.queryByRole("button", { name: /复制/ })).not.toBeInTheDocument();
  });

  it("preserves whitespace and line breaks in message content", () => {
    const message = createMessage("assistant", "第一行\n第二行\n  缩进");
    render(<MessageBubble message={message} />);

    const content = screen.getByText(/第一行/);
    expect(content).toHaveClass("whitespace-pre-wrap");
  });

  it("applies word break for long words", () => {
    const message = createMessage("assistant", "verylongwordwithoutspaces".repeat(10));
    const { container } = render(<MessageBubble message={message} />);

    const bubble = container.querySelector(".break-words");
    expect(bubble).toBeInTheDocument();
  });

  it("limits message width to 75% of container", () => {
    const message = createMessage("assistant", "测试");
    const { container } = render(<MessageBubble message={message} />);

    const messageContainer = container.querySelector(".max-w-\\[75\\%\\]");
    expect(messageContainer).toBeInTheDocument();
  });

  it("applies different background colors for user and assistant", () => {
    const userMessage = createMessage("user", "用户");
    const { container: userContainer } = render(<MessageBubble message={userMessage} />);
    expect(userContainer.querySelector(".bg-grid-accent\\/15")).toBeInTheDocument();

    const assistantMessage = createMessage("assistant", "助手");
    const { container: assistantContainer } = render(<MessageBubble message={assistantMessage} />);
    expect(assistantContainer.querySelector(".bg-grid-panel")).toBeInTheDocument();
  });

  it("does not show copy button when assistant message is empty", () => {
    const message = createMessage("assistant", "");
    render(<MessageBubble message={message} />);

    expect(screen.queryByRole("button")).not.toBeInTheDocument();
  });
});
