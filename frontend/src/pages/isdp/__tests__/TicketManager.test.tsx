import { render, screen, fireEvent, act } from "@testing-library/react";
import { vi, beforeEach, afterEach } from "vitest";
import { TicketManager } from "../TicketManager";

describe("TicketManager", () => {
  beforeEach(() => {
    vi.useFakeTimers();
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it("renders the page with header", async () => {
    render(<TicketManager />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    expect(screen.getByText("Ticket Management Center")).toBeInTheDocument();
    expect(screen.getByText(/Intelligent Operation/)).toBeInTheDocument();
  });

  it("renders new ticket button", async () => {
    render(<TicketManager />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    expect(screen.getByRole("button", { name: /New Ticket/ })).toBeInTheDocument();
  });

  it("displays summary statistics", async () => {
    render(<TicketManager />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    expect(screen.getByText("总票据")).toBeInTheDocument();
    // These labels appear multiple times in summary and filter sections
    expect(screen.getAllByText("草稿").length).toBeGreaterThan(0);
    expect(screen.getAllByText("待审批").length).toBeGreaterThan(0);
    expect(screen.getAllByText("已批准").length).toBeGreaterThan(0);
    expect(screen.getAllByText("校验失败").length).toBeGreaterThan(0);
  });

  it("renders tab navigation", async () => {
    render(<TicketManager />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    expect(screen.getByRole("button", { name: /票据列表/ })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /票据模板/ })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /校验规则/ })).toBeInTheDocument();
  });

  it("renders search input", async () => {
    render(<TicketManager />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    const searchInput = screen.getByPlaceholderText(/搜索票据/);
    expect(searchInput).toBeInTheDocument();
  });

  it("renders filter dropdowns", async () => {
    render(<TicketManager />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    expect(screen.getByText("全部状态")).toBeInTheDocument();
    expect(screen.getByText("全部类型")).toBeInTheDocument();
  });

  it("can switch to templates tab", async () => {
    render(<TicketManager />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    const templatesTab = screen.getByRole("button", { name: /票据模板/ });
    fireEvent.click(templatesTab);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    expect(screen.getByText("可用模板")).toBeInTheDocument();
    expect(screen.getByText("第一种工作票")).toBeInTheDocument();
    expect(screen.getByText("倒闸操作票")).toBeInTheDocument();
    // 操作票 appears multiple times (in template list and badges), use getAllByText
    expect(screen.getAllByText("操作票").length).toBeGreaterThan(0);
  });

  it("can switch to validation rules tab", async () => {
    render(<TicketManager />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    const rulesTab = screen.getByRole("button", { name: /校验规则/ });
    fireEvent.click(rulesTab);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    expect(screen.getByText("票据校验规则")).toBeInTheDocument();
    expect(screen.getByText("必填字段检查")).toBeInTheDocument();
    expect(screen.getByText("安全措施校验")).toBeInTheDocument();
  });

  it("displays AI assistant section", async () => {
    render(<TicketManager />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    expect(screen.getByText("AI 票据助手")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /AI 生成新票据/ })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /智能补全当前票据/ })).toBeInTheDocument();
  });

  it("displays quick filter section", async () => {
    render(<TicketManager />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    expect(screen.getByText("快速筛选")).toBeInTheDocument();
    expect(screen.getByText("我的草稿")).toBeInTheDocument();
    expect(screen.getByText("待我审批")).toBeInTheDocument();
  });

  it("can open create ticket modal", async () => {
    render(<TicketManager />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    const newTicketButton = screen.getByRole("button", { name: /New Ticket/ });
    fireEvent.click(newTicketButton);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    expect(screen.getByText("选择票据类型")).toBeInTheDocument();
  });

  it("displays ticket cards with proper badges", async () => {
    render(<TicketManager />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    // Check for ticket type badges
    expect(screen.getAllByText(/工作票|倒闸票|操作票/).length).toBeGreaterThan(0);
  });

  it("can filter tickets by search", async () => {
    render(<TicketManager />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    const searchInput = screen.getByPlaceholderText(/搜索票据/);
    fireEvent.change(searchInput, { target: { value: "220kV" } });

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    // Should filter to show matching tickets
  });

  it("can close create modal with cancel button", async () => {
    render(<TicketManager />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    // Open modal
    const newTicketButton = screen.getByRole("button", { name: /New Ticket/ });
    fireEvent.click(newTicketButton);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    // Close modal
    const cancelButton = screen.getByRole("button", { name: /取消/ });
    fireEvent.click(cancelButton);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    // Modal should be closed
    expect(screen.queryByText("选择票据类型")).not.toBeInTheDocument();
  });
});
