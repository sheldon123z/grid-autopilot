import { describe, it, expect, beforeEach, vi } from "vitest";
import type { ExecutionAdapter } from "../../types/execution";
import { useExecutionStore, initialExecutionState } from "../executionStore";

const adapter: ExecutionAdapter = {
  source: "chat-agent",
  listExecutions: vi.fn(),
  getExecutionDetail: vi.fn(),
  getExecutionEvents: vi.fn(),
};

vi.mock("../../services/executionAdapters", () => ({
  executionAdapters: [adapter],
  getAdapterForSource: () => adapter,
}));

describe("executionStore", () => {
  beforeEach(() => {
    useExecutionStore.setState({ ...initialExecutionState });
    (adapter.listExecutions as ReturnType<typeof vi.fn>).mockReset();
  });

  it("creates notifications when execution completes", async () => {
    (adapter.listExecutions as ReturnType<typeof vi.fn>).mockResolvedValueOnce([
      {
        executionId: "exec-1",
        sessionId: "session-1",
        source: "chat-agent",
        status: "running",
        createdAt: new Date().toISOString(),
        updatedAt: new Date().toISOString(),
      },
    ]);

    await useExecutionStore.getState().loadExecutions();

    (adapter.listExecutions as ReturnType<typeof vi.fn>).mockResolvedValueOnce([
      {
        executionId: "exec-1",
        sessionId: "session-1",
        source: "chat-agent",
        status: "completed",
        createdAt: new Date().toISOString(),
        updatedAt: new Date().toISOString(),
      },
    ]);

    await useExecutionStore.getState().loadExecutions();

    const notifications = useExecutionStore.getState().notifications;
    expect(notifications.length).toBe(1);
    expect(notifications[0].status).toBe("completed");
  });
});
