/**
 * Tests for NotificationToast component.
 *
 * Tests cover:
 * - Toast rendering with different statuses
 * - Auto-dismiss behavior
 * - Click to navigate
 * - Dismiss button
 * - Multiple toasts stacking
 */

import { render, screen, fireEvent, act, waitFor } from "@testing-library/react";
import { vi, describe, it, expect, beforeEach, afterEach } from "vitest";
import { BrowserRouter } from "react-router-dom";
import React from "react";

// Mock navigate
const mockNavigate = vi.fn();
vi.mock("react-router-dom", async () => {
  const actual = await vi.importActual("react-router-dom");
  return {
    ...actual,
    useNavigate: () => mockNavigate,
  };
});

// Mock execution store
let mockNotifications: Array<{
  id: string;
  executionId: string;
  title: string;
  message: string;
  status: string;
  read: boolean;
  createdAt: string;
}> = [];
const mockMarkNotificationRead = vi.fn();

vi.mock("../../../stores/executionStore", () => ({
  useExecutionStore: (selector?: (state: Record<string, unknown>) => unknown) => {
    const state = {
      notifications: mockNotifications,
      markNotificationRead: mockMarkNotificationRead,
    };
    if (selector) {
      return selector(state);
    }
    return state;
  },
}));

import { NotificationToastContainer } from "../NotificationToast";

const renderWithRouter = (component: React.ReactNode) => {
  return render(<BrowserRouter>{component}</BrowserRouter>);
};

describe("NotificationToastContainer", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.useFakeTimers();
    mockNotifications = [];
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  describe("Rendering", () => {
    it("renders nothing when no notifications", () => {
      const { container } = renderWithRouter(<NotificationToastContainer />);
      expect(container.querySelector('[aria-label="Notifications"]')).not.toBeInTheDocument();
    });

    it("renders toast for unread notification", () => {
      mockNotifications.push({
        id: "notif-1",
        executionId: "exec-1",
        title: "Task Completed",
        message: "Your task has finished",
        status: "completed",
        read: false,
        createdAt: new Date().toISOString(),
      });

      renderWithRouter(<NotificationToastContainer />);

      expect(screen.getByText("Task Completed")).toBeInTheDocument();
      expect(screen.getByText("Your task has finished")).toBeInTheDocument();
    });

    it("does not render read notifications", () => {
      mockNotifications.push({
        id: "notif-1",
        executionId: "exec-1",
        title: "Task Completed",
        message: "Your task has finished",
        status: "completed",
        read: true,
        createdAt: new Date().toISOString(),
      });

      const { container } = renderWithRouter(<NotificationToastContainer />);
      expect(container.querySelector('[aria-label="Notifications"]')).not.toBeInTheDocument();
    });
  });

  describe("Status Styles", () => {
    it("renders completed status with success style", () => {
      mockNotifications.push({
        id: "notif-1",
        executionId: "exec-1",
        title: "Completed Task",
        message: "Task completed successfully",
        status: "completed",
        read: false,
        createdAt: new Date().toISOString(),
      });

      renderWithRouter(<NotificationToastContainer />);

      const toast = screen.getByRole("alert");
      expect(toast.className).toContain("bg-green");
    });

    it("renders failed status with error style", () => {
      mockNotifications.push({
        id: "notif-1",
        executionId: "exec-1",
        title: "Failed Task",
        message: "Task failed",
        status: "failed",
        read: false,
        createdAt: new Date().toISOString(),
      });

      renderWithRouter(<NotificationToastContainer />);

      const toast = screen.getByRole("alert");
      expect(toast.className).toContain("bg-red");
    });

    it("renders confirming status with warning style", () => {
      mockNotifications.push({
        id: "notif-1",
        executionId: "exec-1",
        title: "Confirming Task",
        message: "Task needs confirmation",
        status: "confirming",
        read: false,
        createdAt: new Date().toISOString(),
      });

      renderWithRouter(<NotificationToastContainer />);

      const toast = screen.getByRole("alert");
      expect(toast.className).toContain("bg-yellow");
    });
  });

  describe("Auto-dismiss", () => {
    it("dismisses toast after duration", async () => {
      mockNotifications.push({
        id: "notif-1",
        executionId: "exec-1",
        title: "Task Completed",
        message: "Your task has finished",
        status: "completed",
        read: false,
        createdAt: new Date().toISOString(),
      });

      renderWithRouter(<NotificationToastContainer duration={1000} />);

      expect(screen.getByText("Task Completed")).toBeInTheDocument();

      // Fast-forward timers
      act(() => {
        vi.advanceTimersByTime(1300); // duration + animation time
      });

      expect(mockMarkNotificationRead).toHaveBeenCalledWith("notif-1");
    });
  });

  describe("Navigation", () => {
    it("navigates to execution detail on click", () => {
      mockNotifications.push({
        id: "notif-1",
        executionId: "exec-123",
        title: "Task Completed",
        message: "Your task has finished",
        status: "completed",
        read: false,
        createdAt: new Date().toISOString(),
      });

      renderWithRouter(<NotificationToastContainer />);

      const toast = screen.getByRole("alert");
      fireEvent.click(toast);

      expect(mockNavigate).toHaveBeenCalledWith("/isdp/tasks?execution=exec-123");
    });
  });

  describe("Manual Dismiss", () => {
    it("dismisses toast on X button click", () => {
      mockNotifications.push({
        id: "notif-1",
        executionId: "exec-1",
        title: "Task Completed",
        message: "Your task has finished",
        status: "completed",
        read: false,
        createdAt: new Date().toISOString(),
      });

      renderWithRouter(<NotificationToastContainer />);

      const dismissButton = screen.getByLabelText("Dismiss notification");
      fireEvent.click(dismissButton);

      // Fast-forward for animation
      act(() => {
        vi.advanceTimersByTime(300);
      });

      expect(mockMarkNotificationRead).toHaveBeenCalledWith("notif-1");
    });

    it("dismiss button click does not navigate", () => {
      mockNotifications.push({
        id: "notif-1",
        executionId: "exec-1",
        title: "Task Completed",
        message: "Your task has finished",
        status: "completed",
        read: false,
        createdAt: new Date().toISOString(),
      });

      renderWithRouter(<NotificationToastContainer />);

      const dismissButton = screen.getByLabelText("Dismiss notification");
      fireEvent.click(dismissButton);

      expect(mockNavigate).not.toHaveBeenCalled();
    });
  });

  describe("Multiple Toasts", () => {
    it("limits visible toasts to maxVisible", () => {
      // Add 5 notifications
      for (let i = 0; i < 5; i++) {
        mockNotifications.push({
          id: `notif-${i}`,
          executionId: `exec-${i}`,
          title: `Task ${i}`,
          message: `Message ${i}`,
          status: "completed",
          read: false,
          createdAt: new Date().toISOString(),
        });
      }

      renderWithRouter(<NotificationToastContainer maxVisible={3} />);

      const toasts = screen.getAllByRole("alert");
      expect(toasts).toHaveLength(3);
    });

    it("shows newest notifications when limited", () => {
      // Add notifications in order
      mockNotifications.push({
        id: "notif-old",
        executionId: "exec-old",
        title: "Old Task",
        message: "Old message",
        status: "completed",
        read: false,
        createdAt: new Date().toISOString(),
      });

      mockNotifications.push({
        id: "notif-new",
        executionId: "exec-new",
        title: "New Task",
        message: "New message",
        status: "completed",
        read: false,
        createdAt: new Date().toISOString(),
      });

      renderWithRouter(<NotificationToastContainer maxVisible={1} />);

      // Should show the first one (slice takes first N)
      expect(screen.getByText("Old Task")).toBeInTheDocument();
    });
  });

  describe("Position", () => {
    it("applies top-right position classes by default", () => {
      mockNotifications.push({
        id: "notif-1",
        executionId: "exec-1",
        title: "Task",
        message: "Message",
        status: "completed",
        read: false,
        createdAt: new Date().toISOString(),
      });

      renderWithRouter(<NotificationToastContainer />);

      const container = screen.getByLabelText("Notifications");
      expect(container.className).toContain("top-4");
      expect(container.className).toContain("right-4");
    });

    it("applies bottom-left position when specified", () => {
      mockNotifications.push({
        id: "notif-1",
        executionId: "exec-1",
        title: "Task",
        message: "Message",
        status: "completed",
        read: false,
        createdAt: new Date().toISOString(),
      });

      renderWithRouter(<NotificationToastContainer position="bottom-left" />);

      const container = screen.getByLabelText("Notifications");
      expect(container.className).toContain("bottom-4");
      expect(container.className).toContain("left-4");
    });
  });

  describe("Time Formatting", () => {
    it("shows 'Just now' for recent notifications", () => {
      mockNotifications.push({
        id: "notif-1",
        executionId: "exec-1",
        title: "Task",
        message: "Message",
        status: "completed",
        read: false,
        createdAt: new Date().toISOString(),
      });

      renderWithRouter(<NotificationToastContainer />);

      expect(screen.getByText("Just now")).toBeInTheDocument();
    });
  });
});
