import { render, screen, fireEvent, act } from "@testing-library/react";
import { vi } from "vitest";
import { RetrievalSearch } from "../RetrievalSearch";


describe("RetrievalSearch", () => {
  it("runs a search and shows results", async () => {
    vi.useFakeTimers();
    render(<RetrievalSearch />);

    const input = screen.getByPlaceholderText("输入搜索关键词，支持自然语言查询...");
    fireEvent.change(input, { target: { value: "继电保护" } });

    const searchButton = screen.getByRole("button", { name: "搜索" });
    await act(async () => {
      fireEvent.click(searchButton);
      await vi.advanceTimersByTimeAsync(800);
    });

    expect(screen.getByText(/找到/)).toBeInTheDocument();
    expect(screen.getByText(/继电保护整定计算手册/)).toBeInTheDocument();

    vi.useRealTimers();
  });
});
