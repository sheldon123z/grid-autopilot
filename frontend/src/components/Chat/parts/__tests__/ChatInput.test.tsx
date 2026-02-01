import { render, screen, fireEvent } from "@testing-library/react";
import { describe, it, expect, vi } from "vitest";
import { ChatInput } from "../ChatInput";

describe("ChatInput", () => {
  const defaultProps = {
    value: "",
    isLoading: false,
    isMinimized: false,
    isZh: true,
    onChange: vi.fn(),
    onSend: vi.fn(),
  };

  it("renders input with Chinese placeholder by default", () => {
    render(<ChatInput {...defaultProps} />);
    expect(screen.getByPlaceholderText("输入问题...")).toBeInTheDocument();
  });

  it("renders input with English placeholder when isZh is false", () => {
    render(<ChatInput {...defaultProps} isZh={false} />);
    expect(screen.getByPlaceholderText("Type your message...")).toBeInTheDocument();
  });

  it("does not render when minimized", () => {
    render(<ChatInput {...defaultProps} isMinimized={true} />);
    expect(screen.queryByPlaceholderText("输入问题...")).not.toBeInTheDocument();
  });

  it("calls onChange when text is entered", () => {
    const onChange = vi.fn();
    render(<ChatInput {...defaultProps} onChange={onChange} />);

    const textarea = screen.getByRole("textbox", { name: "输入消息" });
    fireEvent.change(textarea, { target: { value: "测试消息" } });

    expect(onChange).toHaveBeenCalledWith("测试消息");
  });

  it("calls onSend when send button is clicked", () => {
    const onSend = vi.fn();
    render(<ChatInput {...defaultProps} value="测试消息" onSend={onSend} />);

    const sendButton = screen.getByRole("button", { name: "发送消息" });
    fireEvent.click(sendButton);

    expect(onSend).toHaveBeenCalledTimes(1);
  });

  it("calls onSend when Enter key is pressed", () => {
    const onSend = vi.fn();
    render(<ChatInput {...defaultProps} value="测试消息" onSend={onSend} />);

    const textarea = screen.getByRole("textbox", { name: "输入消息" });
    fireEvent.keyDown(textarea, { key: "Enter", shiftKey: false });

    expect(onSend).toHaveBeenCalledTimes(1);
  });

  it("does not call onSend when Shift+Enter is pressed", () => {
    const onSend = vi.fn();
    render(<ChatInput {...defaultProps} value="测试消息" onSend={onSend} />);

    const textarea = screen.getByRole("textbox", { name: "输入消息" });
    fireEvent.keyDown(textarea, { key: "Enter", shiftKey: true });

    expect(onSend).not.toHaveBeenCalled();
  });

  it("disables send button when value is empty", () => {
    render(<ChatInput {...defaultProps} value="" />);

    const sendButton = screen.getByRole("button", { name: "发送消息" });
    expect(sendButton).toBeDisabled();
  });

  it("disables send button when value is whitespace only", () => {
    render(<ChatInput {...defaultProps} value="   " />);

    const sendButton = screen.getByRole("button", { name: "发送消息" });
    expect(sendButton).toBeDisabled();
  });

  it("disables send button when loading", () => {
    render(<ChatInput {...defaultProps} value="测试消息" isLoading={true} />);

    const sendButton = screen.getByRole("button", { name: "发送消息" });
    expect(sendButton).toBeDisabled();
  });

  it("enables send button when value has content and not loading", () => {
    render(<ChatInput {...defaultProps} value="测试消息" isLoading={false} />);

    const sendButton = screen.getByRole("button", { name: "发送消息" });
    expect(sendButton).not.toBeDisabled();
  });

  it("displays hint text about Enter to send", () => {
    render(<ChatInput {...defaultProps} />);
    expect(screen.getByText("Enter 发送，Shift+Enter 换行")).toBeInTheDocument();
  });

  it("displays hint text about AI responses", () => {
    render(<ChatInput {...defaultProps} />);
    expect(screen.getByText("AI 响应仅供参考")).toBeInTheDocument();
  });

  it("displays English hint texts when isZh is false", () => {
    render(<ChatInput {...defaultProps} isZh={false} />);
    expect(screen.getByText("Enter to send, Shift+Enter for new line")).toBeInTheDocument();
    expect(screen.getByText("AI responses for reference")).toBeInTheDocument();
  });

  it("has proper ARIA labels for accessibility", () => {
    render(<ChatInput {...defaultProps} />);

    const textarea = screen.getByLabelText("输入消息");
    expect(textarea).toBeInTheDocument();

    const sendButton = screen.getByLabelText("发送消息");
    expect(sendButton).toBeInTheDocument();
  });

  it("reflects the current value in textarea", () => {
    render(<ChatInput {...defaultProps} value="当前消息" />);

    const textarea = screen.getByRole("textbox") as HTMLTextAreaElement;
    expect(textarea.value).toBe("当前消息");
  });

  it("prevents default behavior when Enter is pressed", () => {
    const onSend = vi.fn();
    render(<ChatInput {...defaultProps} value="测试" onSend={onSend} />);

    const textarea = screen.getByRole("textbox");
    const event = new KeyboardEvent("keydown", { key: "Enter", bubbles: true });
    const preventDefaultSpy = vi.spyOn(event, "preventDefault");

    fireEvent(textarea, event);

    expect(preventDefaultSpy).toHaveBeenCalled();
  });
});
