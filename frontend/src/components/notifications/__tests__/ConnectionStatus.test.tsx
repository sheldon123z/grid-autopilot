/**
 * Tests for ConnectionStatus component.
 *
 * Tests cover:
 * - Rendering with different connection states
 * - Compact mode
 * - Label display
 * - Click to sync behavior
 * - DegradedModeBanner component
 */

import { render, screen, fireEvent } from "@testing-library/react";
import { vi, describe, it, expect, beforeEach } from "vitest";
import React from "react";

// Mock the notification context
const mockSyncNow = vi.fn().mockResolvedValue(undefined);
const mockClearError = vi.fn();
let mockContextValue: {
  connectionState: string;
  isPolling: boolean;
  isDegraded: boolean;
  syncNow: () => Promise<void>;
  lastError: string | null;
  clearError: () => void;
} | null = {
  connectionState: "connected",
  isPolling: false,
  isDegraded: false,
  syncNow: mockSyncNow,
  lastError: null,
  clearError: mockClearError,
};

vi.mock("../NotificationProvider", () => ({
  useNotificationContextSafe: () => mockContextValue,
}));

import { ConnectionStatus, DegradedModeBanner } from "../ConnectionStatus";

describe("ConnectionStatus", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mockContextValue = {
      connectionState: "connected",
      isPolling: false,
      isDegraded: false,
      syncNow: mockSyncNow,
      lastError: null,
      clearError: mockClearError,
    };
  });

  describe("Rendering", () => {
    it("renders nothing when context is not available", () => {
      mockContextValue = null;
      const { container } = render(<ConnectionStatus />);
      expect(container.firstChild).toBeNull();
    });

    it("renders status indicator when context available", () => {
      render(<ConnectionStatus />);
      expect(screen.getByLabelText(/Connection status/)).toBeInTheDocument();
    });
  });

  describe("Connection States", () => {
    it("shows green dot for connected state", () => {
      mockContextValue = {
        ...mockContextValue!,
        connectionState: "connected",
      };

      render(<ConnectionStatus />);

      const button = screen.getByLabelText(/Connection status: Connected/);
      expect(button.querySelector(".bg-green-500")).toBeInTheDocument();
    });

    it("shows yellow pulsing dot for connecting state", () => {
      mockContextValue = {
        ...mockContextValue!,
        connectionState: "connecting",
      };

      render(<ConnectionStatus />);

      const button = screen.getByLabelText(/Connection status: Connecting/);
      const dot = button.querySelector(".animate-pulse");
      expect(dot).toBeInTheDocument();
    });

    it("shows gray dot for disconnected state", () => {
      mockContextValue = {
        ...mockContextValue!,
        connectionState: "disconnected",
      };

      render(<ConnectionStatus />);

      const button = screen.getByLabelText(/Connection status: Disconnected/);
      expect(button.querySelector(".bg-gray-400")).toBeInTheDocument();
    });

    it("shows orange dot for degraded state", () => {
      mockContextValue = {
        ...mockContextValue!,
        connectionState: "degraded",
      };

      render(<ConnectionStatus />);

      const button = screen.getByLabelText(/Connection status: Degraded/);
      expect(button.querySelector(".bg-orange-500")).toBeInTheDocument();
    });
  });

  describe("Compact Mode", () => {
    it("renders compact version with small button", () => {
      render(<ConnectionStatus compact />);

      const button = screen.getByRole("button");
      expect(button.className).toContain("w-6");
      expect(button.className).toContain("h-6");
    });

    it("compact mode shows title on hover", () => {
      render(<ConnectionStatus compact />);

      const button = screen.getByRole("button");
      expect(button.getAttribute("title")).toContain("Connected");
    });
  });

  describe("Label Display", () => {
    it("shows label when showLabel is true", () => {
      render(<ConnectionStatus showLabel />);

      expect(screen.getByText("Connected")).toBeInTheDocument();
    });

    it("does not show label by default", () => {
      render(<ConnectionStatus />);

      expect(screen.queryByText("Connected")).not.toBeInTheDocument();
    });
  });

  describe("Polling Indicator", () => {
    it("shows polling indicator when isPolling is true", () => {
      mockContextValue = {
        ...mockContextValue!,
        isPolling: true,
      };

      render(<ConnectionStatus showLabel />);

      expect(screen.getByText("(Polling)")).toBeInTheDocument();
    });

    it("does not show polling indicator when not polling", () => {
      render(<ConnectionStatus showLabel />);

      expect(screen.queryByText("(Polling)")).not.toBeInTheDocument();
    });
  });

  describe("Click Behavior", () => {
    it("calls syncNow on click by default", () => {
      render(<ConnectionStatus />);

      const button = screen.getByRole("button");
      fireEvent.click(button);

      expect(mockSyncNow).toHaveBeenCalled();
    });

    it("calls custom onClick when provided", () => {
      const customClick = vi.fn();
      render(<ConnectionStatus onClick={customClick} />);

      const button = screen.getByRole("button");
      fireEvent.click(button);

      expect(customClick).toHaveBeenCalled();
      expect(mockSyncNow).not.toHaveBeenCalled();
    });
  });

  describe("CSS Classes", () => {
    it("applies custom className", () => {
      render(<ConnectionStatus className="custom-class" />);

      const button = screen.getByRole("button");
      expect(button.className).toContain("custom-class");
    });
  });
});

describe("DegradedModeBanner", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mockContextValue = {
      connectionState: "degraded",
      isPolling: true,
      isDegraded: true,
      syncNow: mockSyncNow,
      lastError: null,
      clearError: mockClearError,
    };
  });

  describe("Rendering", () => {
    it("renders nothing when context is not available", () => {
      mockContextValue = null;
      const { container } = render(<DegradedModeBanner />);
      expect(container.firstChild).toBeNull();
    });

    it("renders nothing when not degraded", () => {
      mockContextValue = {
        ...mockContextValue!,
        isDegraded: false,
      };

      const { container } = render(<DegradedModeBanner />);
      expect(container.firstChild).toBeNull();
    });

    it("renders banner when degraded", () => {
      render(<DegradedModeBanner />);

      expect(screen.getByRole("alert")).toBeInTheDocument();
      expect(screen.getByText(/Real-time updates unavailable/)).toBeInTheDocument();
    });
  });

  describe("Sync Button", () => {
    it("renders Sync Now button", () => {
      render(<DegradedModeBanner />);

      expect(screen.getByText("Sync Now")).toBeInTheDocument();
    });

    it("calls syncNow when clicked", () => {
      render(<DegradedModeBanner />);

      const syncButton = screen.getByText("Sync Now");
      fireEvent.click(syncButton);

      expect(mockSyncNow).toHaveBeenCalled();
    });
  });

  describe("Error Display", () => {
    it("shows error message when lastError is set", () => {
      mockContextValue = {
        ...mockContextValue!,
        lastError: "Connection refused",
      };

      render(<DegradedModeBanner />);

      expect(screen.getByText("(Connection refused)")).toBeInTheDocument();
    });

    it("does not show error message when no error", () => {
      render(<DegradedModeBanner />);

      expect(screen.queryByText(/Connection refused/)).not.toBeInTheDocument();
    });

    it("shows dismiss error button when error exists", () => {
      mockContextValue = {
        ...mockContextValue!,
        lastError: "Connection refused",
      };

      render(<DegradedModeBanner />);

      const dismissButton = screen.getByLabelText("Dismiss error");
      expect(dismissButton).toBeInTheDocument();
    });

    it("calls clearError when dismiss clicked", () => {
      mockContextValue = {
        ...mockContextValue!,
        lastError: "Connection refused",
      };

      render(<DegradedModeBanner />);

      const dismissButton = screen.getByLabelText("Dismiss error");
      fireEvent.click(dismissButton);

      expect(mockClearError).toHaveBeenCalled();
    });
  });

  describe("Styling", () => {
    it("has warning color scheme", () => {
      render(<DegradedModeBanner />);

      const banner = screen.getByRole("alert");
      expect(banner.className).toContain("bg-orange");
    });
  });
});
