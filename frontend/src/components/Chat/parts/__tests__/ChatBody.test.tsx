import { render, screen } from "@testing-library/react";
import { describe, it, expect, vi } from "vitest";
import { ChatBody } from "../ChatBody";
import type { ChatMessage } from "../../../../types/chat";

// Mock VirtualChatMessageList component to simplify testing
vi.mock("../../VirtualChatMessageList", () => ({
  VirtualChatMessageList: ({ messages, isLoading, streamingContent, emptyMessage, isZh }: any) => {
    if (messages.length === 0 && !isLoading) {
      return (
        <div role="status" className="empty-state">
          {emptyMessage}
        </div>
      );
    }

    return (
      <div role="log" aria-live="polite" aria-label={isZh ? "聊天消息" : "Chat messages"}>
        {messages
          .filter((m: ChatMessage) => m.role !== "system")
          .map((message: ChatMessage) => (
            <div key={message.id} data-testid={`message-${message.id}`}>
              {message.content}
            </div>
          ))}

        {isLoading && (
          <div role="status" aria-label={isZh ? "AI正在思考" : "AI thinking"}>
            {streamingContent ? (
              <div>{streamingContent}</div>
            ) : (
              <div>{isZh ? "思考中..." : "Thinking..."}</div>
            )}
          </div>
        )}
      </div>
    );
  },
}));

describe("ChatBody", () => {
  const defaultProps = {
    messages: [] as ChatMessage[],
    isMinimized: false,
    isExpanded: false,
    isLoading: false,
    streamingContent: "",
    isZh: true,
  };

  const createMessage = (id: string, role: "user" | "assistant" | "system", content: string): ChatMessage => ({
    id,
    sessionId: "session-1",
    role,
    content,
    createdAt: new Date().toISOString(),
  });

  it("renders empty message list initially", () => {
    render(<ChatBody {...defaultProps} />);
    expect(screen.getByRole("status")).toHaveTextContent("开始对话...");
  });

  it("renders empty message with English text when isZh is false", () => {
    render(<ChatBody {...defaultProps} isZh={false} />);
    expect(screen.getByRole("status")).toHaveTextContent("Start a conversation...");
  });

  it("does not render when minimized", () => {
    render(<ChatBody {...defaultProps} isMinimized={true} />);
    expect(screen.queryByRole("log")).not.toBeInTheDocument();
  });

  it("renders user and assistant messages", () => {
    const messages = [
      createMessage("msg-1", "user", "用户消息"),
      createMessage("msg-2", "assistant", "助手回复"),
    ];

    render(<ChatBody {...defaultProps} messages={messages} />);

    expect(screen.getByTestId("message-msg-1")).toHaveTextContent("用户消息");
    expect(screen.getByTestId("message-msg-2")).toHaveTextContent("助手回复");
  });

  it("filters out system messages from display", () => {
    const messages = [
      createMessage("msg-1", "user", "用户消息"),
      createMessage("msg-2", "system", "系统消息"),
      createMessage("msg-3", "assistant", "助手回复"),
    ];

    render(<ChatBody {...defaultProps} messages={messages} />);

    expect(screen.getByTestId("message-msg-1")).toBeInTheDocument();
    expect(screen.queryByTestId("message-msg-2")).not.toBeInTheDocument();
    expect(screen.getByTestId("message-msg-3")).toBeInTheDocument();
  });

  it("displays loading indicator when loading without streaming content", () => {
    render(<ChatBody {...defaultProps} isLoading={true} />);

    expect(screen.getAllByRole("status").length).toBeGreaterThan(0);
    expect(screen.getByText("思考中...")).toBeInTheDocument();
  });

  it("displays English loading text when isZh is false", () => {
    render(<ChatBody {...defaultProps} isLoading={true} isZh={false} />);

    expect(screen.getByText("Thinking...")).toBeInTheDocument();
  });

  it("displays streaming content when loading", () => {
    render(<ChatBody {...defaultProps} isLoading={true} streamingContent="正在生成回复..." />);

    expect(screen.getByText("正在生成回复...")).toBeInTheDocument();
  });

  it("has proper ARIA attributes for accessibility", () => {
    const messages = [createMessage("msg-1", "user", "测试")];
    render(<ChatBody {...defaultProps} messages={messages} />);

    const chatLog = screen.getByRole("log");
    expect(chatLog).toHaveAttribute("aria-live", "polite");
    expect(chatLog).toHaveAttribute("aria-label", "聊天消息");
  });

  it("has English ARIA label when isZh is false", () => {
    const messages = [createMessage("msg-1", "user", "test")];
    render(<ChatBody {...defaultProps} messages={messages} isZh={false} />);

    const chatLog = screen.getByRole("log");
    expect(chatLog).toHaveAttribute("aria-label", "Chat messages");
  });

  it("renders messages in correct order", () => {
    const messages = [
      createMessage("msg-1", "user", "第一条消息"),
      createMessage("msg-2", "assistant", "第二条消息"),
      createMessage("msg-3", "user", "第三条消息"),
    ];

    render(<ChatBody {...defaultProps} messages={messages} />);

    const messageElements = screen.getAllByTestId(/message-/);
    expect(messageElements).toHaveLength(3);
    expect(messageElements[0]).toHaveTextContent("第一条消息");
    expect(messageElements[1]).toHaveTextContent("第二条消息");
    expect(messageElements[2]).toHaveTextContent("第三条消息");
  });

  it("displays loading status with proper ARIA attributes", () => {
    render(<ChatBody {...defaultProps} isLoading={true} isZh={true} />);

    const statuses = screen.getAllByRole("status");
    const loadingStatus = statuses.find(el => el.getAttribute("aria-label") === "AI正在思考");
    expect(loadingStatus).toBeInTheDocument();
  });

  it("displays English loading ARIA label when isZh is false", () => {
    render(<ChatBody {...defaultProps} isLoading={true} isZh={false} />);

    const statuses = screen.getAllByRole("status");
    const loadingStatus = statuses.find(el => el.getAttribute("aria-label") === "AI thinking");
    expect(loadingStatus).toBeInTheDocument();
  });

  it("handles empty message content gracefully", () => {
    const messages = [createMessage("msg-1", "user", "")];

    render(<ChatBody {...defaultProps} messages={messages} />);

    expect(screen.getByTestId("message-msg-1")).toBeInTheDocument();
  });

  it("renders multiple messages with loading indicator", () => {
    const messages = [
      createMessage("msg-1", "user", "用户问题"),
      createMessage("msg-2", "assistant", "第一个回复"),
    ];

    render(<ChatBody {...defaultProps} messages={messages} isLoading={true} streamingContent="继续生成..." />);

    expect(screen.getByTestId("message-msg-1")).toBeInTheDocument();
    expect(screen.getByTestId("message-msg-2")).toBeInTheDocument();
    expect(screen.getByText("继续生成...")).toBeInTheDocument();
  });
});
