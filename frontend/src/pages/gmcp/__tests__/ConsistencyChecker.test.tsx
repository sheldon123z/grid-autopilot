import { render, screen, fireEvent, act } from "@testing-library/react";
import { vi } from "vitest";
import { ConsistencyChecker } from "../ConsistencyChecker";

describe("ConsistencyChecker", () => {
  it("renders and runs a consistency check", async () => {
    vi.useFakeTimers();
    render(<ConsistencyChecker />);

    expect(screen.getByText("图实校验")).toBeInTheDocument();

    const runButton = screen.getByRole("button", { name: "运行校验" });
    fireEvent.click(runButton);
    expect(screen.getByText("校验中...")).toBeInTheDocument();

    await act(async () => {
      await vi.advanceTimersByTimeAsync(3000);
    });
    expect(screen.getByRole("button", { name: "运行校验" })).toBeInTheDocument();

    vi.useRealTimers();
  });
});
