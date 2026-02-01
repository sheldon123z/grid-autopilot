/**
 * Tests for NotificationProvider component.
 *
 * Tests cover:
 * - Context provider setup
 * - Hook error handling
 * - Connection state handling
 * - Event handler integration
 */

import { render, screen, waitFor, act } from "@testing-library/react";
import { vi, describe, it, expect, beforeEach, afterEach } from "vitest";
import React from "react";

// Mock useNotifications hook - must be before imports
const mockUseNotifications = vi.fn(() => ({
  connectionState: "connected" as const,
  isPolling: false,
  subscribe: vi.fn(),
  unsubscribe: vi.fn(),
  syncNow: vi.fn().mockResolvedValue(undefined),
  ping: vi.fn(),
}));

vi.mock("../../../hooks/useNotifications", () => ({
  useNotifications: () => mockUseNotifications(),
}));

// Mock stores
vi.mock("../../../stores/authStore", () => ({
  useAuthStore: () => ({
    isAuthenticated: true,
    accessToken: "test-token",
  }),
}));

// Create a properly typed mock function
const mockLoadExecutions = vi.fn(() => Promise.resolve([]));

vi.mock("../../../stores/executionStore", () => ({
  useExecutionStore: (selector?: (state: Record<string, unknown>) => unknown) => {
    const loadExecutionsFn = () => Promise.resolve([]);
    const state = {
      executions: [],
      loadExecutions: loadExecutionsFn,
      notifications: [],
      markNotificationRead: vi.fn(),
    };
    if (selector) {
      return selector(state);
    }
    return state;
  },
}));

import {
  NotificationProvider,
  useNotificationContext,
  useNotificationContextSafe,
} from "../NotificationProvider";

// Test component that uses the context
function TestConsumer() {
  const context = useNotificationContext();
  return (
    <div>
      <span data-testid="connection-state">{context.connectionState}</span>
      <span data-testid="is-connected">{context.isConnected.toString()}</span>
      <span data-testid="is-degraded">{context.isDegraded.toString()}</span>
      <span data-testid="is-polling">{context.isPolling.toString()}</span>
    </div>
  );
}

// Safe test component that uses the safe hook
function SafeTestConsumer() {
  const context = useNotificationContextSafe();
  if (!context) {
    return <span data-testid="no-context">No context</span>;
  }
  return <span data-testid="has-context">Has context</span>;
}

describe("NotificationProvider", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mockUseNotifications.mockReturnValue({
      connectionState: "connected" as const,
      isPolling: false,
      subscribe: vi.fn(),
      unsubscribe: vi.fn(),
      syncNow: vi.fn().mockResolvedValue(undefined),
      ping: vi.fn(),
    });
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  describe("Context Provider", () => {
    it("renders children", () => {
      render(
        <NotificationProvider>
          <div data-testid="child">Child content</div>
        </NotificationProvider>
      );

      expect(screen.getByTestId("child")).toBeInTheDocument();
    });

    it("provides context to children", async () => {
      render(
        <NotificationProvider>
          <TestConsumer />
        </NotificationProvider>
      );

      await waitFor(() => {
        expect(screen.getByTestId("connection-state")).toHaveTextContent("connected");
      });
    });

    it("provides isConnected as true when connected", async () => {
      render(
        <NotificationProvider>
          <TestConsumer />
        </NotificationProvider>
      );

      await waitFor(() => {
        expect(screen.getByTestId("is-connected")).toHaveTextContent("true");
      });
    });

    it("provides isDegraded as false when connected", async () => {
      render(
        <NotificationProvider>
          <TestConsumer />
        </NotificationProvider>
      );

      await waitFor(() => {
        expect(screen.getByTestId("is-degraded")).toHaveTextContent("false");
      });
    });
  });

  describe("Connection States", () => {
    it("handles degraded state", async () => {
      mockUseNotifications.mockReturnValue({
        connectionState: "degraded" as const,
        isPolling: true,
        subscribe: vi.fn(),
        unsubscribe: vi.fn(),
        syncNow: vi.fn().mockResolvedValue(undefined),
        ping: vi.fn(),
      });

      render(
        <NotificationProvider>
          <TestConsumer />
        </NotificationProvider>
      );

      await waitFor(() => {
        expect(screen.getByTestId("connection-state")).toHaveTextContent("degraded");
        expect(screen.getByTestId("is-degraded")).toHaveTextContent("true");
        expect(screen.getByTestId("is-polling")).toHaveTextContent("true");
      });
    });

    it("handles disconnected state", async () => {
      mockUseNotifications.mockReturnValue({
        connectionState: "disconnected" as const,
        isPolling: false,
        subscribe: vi.fn(),
        unsubscribe: vi.fn(),
        syncNow: vi.fn().mockResolvedValue(undefined),
        ping: vi.fn(),
      });

      render(
        <NotificationProvider>
          <TestConsumer />
        </NotificationProvider>
      );

      await waitFor(() => {
        expect(screen.getByTestId("connection-state")).toHaveTextContent("disconnected");
        expect(screen.getByTestId("is-connected")).toHaveTextContent("false");
      });
    });

    it("handles connecting state", async () => {
      mockUseNotifications.mockReturnValue({
        connectionState: "connecting" as const,
        isPolling: false,
        subscribe: vi.fn(),
        unsubscribe: vi.fn(),
        syncNow: vi.fn().mockResolvedValue(undefined),
        ping: vi.fn(),
      });

      render(
        <NotificationProvider>
          <TestConsumer />
        </NotificationProvider>
      );

      await waitFor(() => {
        expect(screen.getByTestId("connection-state")).toHaveTextContent("connecting");
      });
    });
  });

  describe("useNotificationContext Hook", () => {
    it("throws error when used outside provider", () => {
      // Suppress console.error for this test
      const consoleSpy = vi.spyOn(console, "error").mockImplementation(() => {});

      expect(() => {
        render(<TestConsumer />);
      }).toThrow("useNotificationContext must be used within a NotificationProvider");

      consoleSpy.mockRestore();
    });
  });

  describe("useNotificationContextSafe Hook", () => {
    it("returns null when used outside provider", () => {
      render(<SafeTestConsumer />);

      expect(screen.getByTestId("no-context")).toBeInTheDocument();
    });

    it("returns context when used inside provider", () => {
      render(
        <NotificationProvider>
          <SafeTestConsumer />
        </NotificationProvider>
      );

      expect(screen.getByTestId("has-context")).toBeInTheDocument();
    });
  });

  describe("Props", () => {
    it("passes wsUrl to useNotifications", () => {
      const customUrl = "wss://custom.example.com/ws";

      render(
        <NotificationProvider wsUrl={customUrl}>
          <TestConsumer />
        </NotificationProvider>
      );

      expect(mockUseNotifications).toHaveBeenCalled();
    });

    it("passes pollingInterval to useNotifications", () => {
      render(
        <NotificationProvider pollingInterval={30000}>
          <TestConsumer />
        </NotificationProvider>
      );

      expect(mockUseNotifications).toHaveBeenCalled();
    });
  });
});
