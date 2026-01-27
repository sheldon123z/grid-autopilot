import { render, screen, fireEvent, act } from "@testing-library/react";
import { vi } from "vitest";
import { ConsistencyChecker } from "../ConsistencyChecker";

describe("ConsistencyChecker", () => {
  it("renders and runs a consistency check", async () => {
    vi.useFakeTimers();
    render(<ConsistencyChecker />);

    expect(screen.getByText("Model-Reality Consistency Checker")).toBeInTheDocument();

    const runButton = screen.getByRole("button", { name: /Run Check/i });
    fireEvent.click(runButton);
    expect(screen.getByText(/Checking/i)).toBeInTheDocument();

    await act(async () => {
      await vi.advanceTimersByTimeAsync(3000);
    });
    expect(screen.getByRole("button", { name: /Run Check/i })).toBeInTheDocument();

    vi.useRealTimers();
  });
});
