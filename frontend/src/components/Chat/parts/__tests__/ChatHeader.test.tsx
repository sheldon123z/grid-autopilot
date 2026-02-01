import { render, screen, fireEvent } from "@testing-library/react";
import { describe, it, expect, vi } from "vitest";
import { ChatHeader } from "../ChatHeader";

describe("ChatHeader", () => {
  const defaultProps = {
    isMinimized: false,
    isExpanded: false,
    showSettings: false,
    isZh: true,
    onToggleSettings: vi.fn(),
    onClear: vi.fn(),
    onToggleExpand: vi.fn(),
    onToggleMinimize: vi.fn(),
    onClose: vi.fn(),
    onDragStart: vi.fn(),
  };

  it("renders header with Chinese label by default", () => {
    render(<ChatHeader {...defaultProps} />);
    expect(screen.getByText("AI 助手")).toBeInTheDocument();
  });

  it("renders header with English label when isZh is false", () => {
    render(<ChatHeader {...defaultProps} isZh={false} />);
    expect(screen.getByText("AI Assistant")).toBeInTheDocument();
  });

  it("displays platform context when provided and not minimized", () => {
    render(<ChatHeader {...defaultProps} contextPlatform="gmcp" />);
    expect(screen.getByText("数据认知")).toBeInTheDocument();
  });

  it("hides platform context when minimized", () => {
    render(<ChatHeader {...defaultProps} contextPlatform="gmcp" isMinimized={true} />);
    expect(screen.queryByText("数据认知")).not.toBeInTheDocument();
  });

  it("shows settings button as active when settings are open", () => {
    render(<ChatHeader {...defaultProps} showSettings={true} />);
    const settingsButton = screen.getByRole("button", { name: "设置" });
    expect(settingsButton).toHaveClass("bg-grid-accent/15", "text-grid-accent");
  });

  it("calls onToggleSettings when settings button is clicked", () => {
    const onToggleSettings = vi.fn();
    render(<ChatHeader {...defaultProps} onToggleSettings={onToggleSettings} />);

    const settingsButton = screen.getByRole("button", { name: "设置" });
    fireEvent.click(settingsButton);

    expect(onToggleSettings).toHaveBeenCalledTimes(1);
  });

  it("calls onClear when clear button is clicked", () => {
    const onClear = vi.fn();
    render(<ChatHeader {...defaultProps} onClear={onClear} />);

    const clearButton = screen.getByRole("button", { name: "清空对话" });
    fireEvent.click(clearButton);

    expect(onClear).toHaveBeenCalledTimes(1);
  });

  it("calls onToggleExpand when expand button is clicked", () => {
    const onToggleExpand = vi.fn();
    render(<ChatHeader {...defaultProps} onToggleExpand={onToggleExpand} />);

    const expandButton = screen.getByRole("button", { name: "放大" });
    fireEvent.click(expandButton);

    expect(onToggleExpand).toHaveBeenCalledTimes(1);
  });

  it("shows shrink button when expanded", () => {
    render(<ChatHeader {...defaultProps} isExpanded={true} />);
    expect(screen.getByRole("button", { name: "缩小" })).toBeInTheDocument();
  });

  it("calls onToggleMinimize when minimize button is clicked", () => {
    const onToggleMinimize = vi.fn();
    render(<ChatHeader {...defaultProps} onToggleMinimize={onToggleMinimize} />);

    const minimizeButton = screen.getByRole("button", { name: "最小化" });
    fireEvent.click(minimizeButton);

    expect(onToggleMinimize).toHaveBeenCalledTimes(1);
  });

  it("calls onClose when close button is clicked", () => {
    const onClose = vi.fn();
    render(<ChatHeader {...defaultProps} onClose={onClose} />);

    const closeButton = screen.getByRole("button", { name: "关闭" });
    fireEvent.click(closeButton);

    expect(onClose).toHaveBeenCalledTimes(1);
  });

  it("calls onDragStart when header is pointer down", () => {
    const onDragStart = vi.fn();
    render(<ChatHeader {...defaultProps} onDragStart={onDragStart} />);

    const header = screen.getByText("AI 助手").parentElement?.parentElement;
    if (header) {
      fireEvent.pointerDown(header);
      expect(onDragStart).toHaveBeenCalledTimes(1);
    }
  });

  it("hides control buttons when minimized", () => {
    render(<ChatHeader {...defaultProps} isMinimized={true} />);

    expect(screen.queryByRole("button", { name: "设置" })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "清空对话" })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "放大" })).not.toBeInTheDocument();
  });

  it("always shows minimize and close buttons", () => {
    render(<ChatHeader {...defaultProps} isMinimized={true} />);

    expect(screen.getByRole("button", { name: "展开" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "关闭" })).toBeInTheDocument();
  });

  describe("platform labels", () => {
    it("displays GMCP platform correctly", () => {
      render(<ChatHeader {...defaultProps} contextPlatform="gmcp" />);
      expect(screen.getByText("数据认知")).toBeInTheDocument();
    });

    it("displays ISDP platform correctly", () => {
      render(<ChatHeader {...defaultProps} contextPlatform="isdp" />);
      expect(screen.getByText("智能调度")).toBeInTheDocument();
    });

    it("displays FCDS platform correctly", () => {
      render(<ChatHeader {...defaultProps} contextPlatform="fcds" />);
      expect(screen.getByText("故障处置")).toBeInTheDocument();
    });

    it("displays English platform labels when isZh is false", () => {
      render(<ChatHeader {...defaultProps} contextPlatform="gmcp" isZh={false} />);
      expect(screen.getByText("Data Cognition")).toBeInTheDocument();
    });
  });
});
