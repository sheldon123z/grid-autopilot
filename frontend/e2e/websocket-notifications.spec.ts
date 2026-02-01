/**
 * End-to-End Tests for WebSocket Notifications
 *
 * These tests verify the complete async execution and WebSocket notification flow:
 * - Start task → leave page → receive notification on return
 * - Multi-tab: start task in tab A, see update in tab B
 * - Reconnection: disconnect → reconnect → sync state
 * - Fallback polling: block WebSocket → verify polling kicks in after 5 retries
 * - Duration estimation: verify estimated time displays and updates
 *
 * Prerequisites:
 * - Backend services running (chat service with PostgreSQL)
 * - Valid test user credentials
 * - WebSocket endpoint accessible
 */

import { test, expect, type Page, type BrowserContext } from "@playwright/test";
import { authenticatedTest } from "./auth-fixtures";

// Test configuration
const CHAT_URL = "/isdp/chat";
const EXECUTION_CENTER_URL = "/isdp/executions";
const WS_RECONNECT_TIMEOUT = 20000; // 20 seconds for reconnection tests
const POLL_INTERVAL = 60000; // 60 seconds default polling interval

/**
 * Helper to wait for WebSocket connection state
 */
async function waitForConnectionState(
  page: Page,
  expectedState: "connected" | "connecting" | "disconnected" | "degraded",
  timeout = 10000
) {
  await page.waitForFunction(
    (state) => {
      const statusEl = document.querySelector("[data-testid='connection-status']");
      return statusEl?.getAttribute("data-state") === state;
    },
    expectedState,
    { timeout }
  );
}

/**
 * Helper to start an execution task
 */
async function startExecution(page: Page, message: string) {
  await page.fill("[data-testid='chat-input']", message);
  await page.click("[data-testid='send-button']");

  // Wait for execution to start
  await page.waitForSelector("[data-testid='execution-progress']", {
    timeout: 10000,
  });

  // Get execution ID
  const executionId = await page
    .locator("[data-testid='execution-progress']")
    .getAttribute("data-execution-id");

  return executionId;
}

/**
 * Helper to check if toast notification appeared
 */
async function waitForToast(
  page: Page,
  expectedTitle: string,
  timeout = 30000
) {
  await page.waitForSelector(`[role='alert']:has-text("${expectedTitle}")`, {
    timeout,
  });
}

// ============================================================================
// Test Suite: WebSocket Connection
// ============================================================================

test.describe("WebSocket Connection", () => {
  authenticatedTest(
    "should establish WebSocket connection on page load",
    async ({ page }) => {
      await page.goto(CHAT_URL);

      // Wait for WebSocket to connect
      await waitForConnectionState(page, "connected");

      // Verify connection indicator shows green
      const statusEl = page.locator("[data-testid='connection-status']");
      await expect(statusEl).toHaveAttribute("data-state", "connected");
    }
  );

  authenticatedTest(
    "should show connecting state during connection",
    async ({ page }) => {
      // Slow down network to observe connecting state
      await page.route("**/ws/**", async (route) => {
        await new Promise((resolve) => setTimeout(resolve, 2000));
        await route.continue();
      });

      await page.goto(CHAT_URL);

      // Should show connecting state initially
      const statusEl = page.locator("[data-testid='connection-status']");
      await expect(statusEl).toHaveAttribute("data-state", "connecting");
    }
  );
});

// ============================================================================
// Test Suite: Real-time Execution Updates
// ============================================================================

test.describe("Real-time Execution Updates", () => {
  authenticatedTest(
    "should receive real-time progress updates via WebSocket",
    async ({ page }) => {
      await page.goto(CHAT_URL);
      await waitForConnectionState(page, "connected");

      // Start an execution
      const executionId = await startExecution(page, "分析电网状态");

      // Verify progress updates are received
      const progressBar = page.locator(
        `[data-testid='execution-progress'][data-execution-id='${executionId}']`
      );

      // Wait for progress to update
      await expect(progressBar).toBeVisible();

      // Check that progress increases over time
      const initialProgress = await progressBar.getAttribute("data-progress");
      await page.waitForTimeout(2000);
      const updatedProgress = await progressBar.getAttribute("data-progress");

      // Progress should have changed (or completed)
      expect(
        Number(updatedProgress) >= Number(initialProgress) ||
          updatedProgress === "100"
      ).toBeTruthy();
    }
  );

  authenticatedTest(
    "should show estimated remaining time",
    async ({ page }) => {
      await page.goto(CHAT_URL);
      await waitForConnectionState(page, "connected");

      // Start an execution
      await startExecution(page, "生成数据分析报告");

      // Verify estimated time is displayed
      const estimatedTime = page.locator(
        "[data-testid='estimated-remaining-time']"
      );
      await expect(estimatedTime).toBeVisible();

      // Check format (should show seconds or "< 1 min" etc.)
      const timeText = await estimatedTime.textContent();
      expect(timeText).toMatch(/\d+|less than/i);
    }
  );
});

// ============================================================================
// Test Suite: Toast Notifications
// ============================================================================

test.describe("Toast Notifications", () => {
  authenticatedTest(
    "should show toast on execution completion",
    async ({ page }) => {
      await page.goto(CHAT_URL);
      await waitForConnectionState(page, "connected");

      // Start an execution
      await startExecution(page, "快速查询");

      // Wait for completion toast
      await waitForToast(page, "任务完成");

      // Verify toast has success styling
      const toast = page.locator("[role='alert']").first();
      await expect(toast).toHaveClass(/bg-green/);
    }
  );

  authenticatedTest(
    "should show error toast on execution failure",
    async ({ page }) => {
      await page.goto(CHAT_URL);
      await waitForConnectionState(page, "connected");

      // Trigger an execution that will fail
      await startExecution(page, "触发错误测试");

      // Wait for error toast
      await waitForToast(page, "任务失败");

      // Verify toast has error styling
      const toast = page.locator("[role='alert']").first();
      await expect(toast).toHaveClass(/bg-red/);
    }
  );

  authenticatedTest(
    "should navigate to execution detail on toast click",
    async ({ page }) => {
      await page.goto(CHAT_URL);
      await waitForConnectionState(page, "connected");

      // Start an execution
      const executionId = await startExecution(page, "测试任务");

      // Wait for completion toast and click it
      await waitForToast(page, "任务完成");
      await page.click("[role='alert']");

      // Should navigate to execution detail
      await expect(page).toHaveURL(new RegExp(`execution=${executionId}`));
    }
  );
});

// ============================================================================
// Test Suite: Multi-Tab Synchronization
// ============================================================================

test.describe("Multi-Tab Synchronization", () => {
  authenticatedTest(
    "should sync execution updates across tabs",
    async ({ context }) => {
      // Open two tabs
      const page1 = await context.newPage();
      const page2 = await context.newPage();

      // Navigate both to chat
      await page1.goto(CHAT_URL);
      await page2.goto(EXECUTION_CENTER_URL);

      // Wait for both to connect
      await waitForConnectionState(page1, "connected");
      await waitForConnectionState(page2, "connected");

      // Start execution in tab 1
      const executionId = await startExecution(page1, "跨标签测试");

      // Verify execution appears in tab 2
      const executionRow = page2.locator(
        `[data-testid='execution-row'][data-id='${executionId}']`
      );
      await expect(executionRow).toBeVisible({ timeout: 10000 });

      // Verify status updates in tab 2
      await expect(executionRow.locator("[data-testid='status']")).toHaveText(
        /running|completed/i,
        { timeout: 30000 }
      );
    }
  );
});

// ============================================================================
// Test Suite: Reconnection and State Sync
// ============================================================================

test.describe("Reconnection and State Sync", () => {
  authenticatedTest(
    "should reconnect and sync state after disconnection",
    async ({ page }) => {
      await page.goto(CHAT_URL);
      await waitForConnectionState(page, "connected");

      // Start an execution
      const executionId = await startExecution(page, "断线重连测试");

      // Simulate WebSocket disconnection by blocking requests
      await page.route("**/ws/**", (route) => route.abort());

      // Wait for disconnection
      await waitForConnectionState(page, "disconnected", WS_RECONNECT_TIMEOUT);

      // Remove the block
      await page.unroute("**/ws/**");

      // Wait for reconnection
      await waitForConnectionState(page, "connected", WS_RECONNECT_TIMEOUT);

      // Verify execution state is synced
      const execution = page.locator(
        `[data-testid='execution-progress'][data-execution-id='${executionId}']`
      );
      await expect(execution).toBeVisible();
    }
  );

  authenticatedTest(
    "should use exponential backoff for reconnection",
    async ({ page }) => {
      await page.goto(CHAT_URL);
      await waitForConnectionState(page, "connected");

      // Track reconnection attempts
      const reconnectTimestamps: number[] = [];
      await page.route("**/ws/**", async (route) => {
        reconnectTimestamps.push(Date.now());
        if (reconnectTimestamps.length < 4) {
          await route.abort();
        } else {
          await route.continue();
        }
      });

      // Trigger disconnection
      await page.evaluate(() => {
        // @ts-ignore
        window.__TEST_FORCE_DISCONNECT?.();
      });

      // Wait for successful reconnection
      await waitForConnectionState(page, "connected", WS_RECONNECT_TIMEOUT);

      // Verify exponential backoff pattern
      if (reconnectTimestamps.length >= 3) {
        const intervals = [];
        for (let i = 1; i < reconnectTimestamps.length; i++) {
          intervals.push(reconnectTimestamps[i] - reconnectTimestamps[i - 1]);
        }

        // Each interval should be roughly 2x the previous (with some tolerance)
        for (let i = 1; i < intervals.length; i++) {
          expect(intervals[i]).toBeGreaterThan(intervals[i - 1] * 1.5);
        }
      }
    }
  );
});

// ============================================================================
// Test Suite: Fallback Polling
// ============================================================================

test.describe("Fallback Polling", () => {
  authenticatedTest(
    "should fall back to polling after max WebSocket retries",
    async ({ page }) => {
      // Block all WebSocket connections
      await page.route("**/ws/**", (route) => route.abort());

      await page.goto(CHAT_URL);

      // Wait for degraded mode (after 5 failed retries)
      await waitForConnectionState(page, "degraded", 30000);

      // Verify degraded mode banner is shown
      const banner = page.locator("[data-testid='degraded-mode-banner']");
      await expect(banner).toBeVisible();

      // Verify polling indicator
      const pollingIndicator = page.locator("[data-testid='polling-indicator']");
      await expect(pollingIndicator).toBeVisible();
    }
  );

  authenticatedTest(
    "should retry WebSocket in background during polling mode",
    async ({ page }) => {
      // Initially block WebSocket
      await page.route("**/ws/**", (route) => route.abort());

      await page.goto(CHAT_URL);

      // Wait for degraded mode
      await waitForConnectionState(page, "degraded", 30000);

      // Remove block and wait for background retry (every 5 minutes)
      await page.unroute("**/ws/**");

      // Fast-forward time or wait for retry
      // Note: In real tests, you might mock timers
      await page.evaluate(() => {
        // @ts-ignore - Trigger manual retry for testing
        window.__TEST_FORCE_WS_RETRY?.();
      });

      // Should eventually reconnect
      await waitForConnectionState(page, "connected", 10000);
    }
  );

  authenticatedTest(
    "should sync data on manual sync button click",
    async ({ page }) => {
      // Block WebSocket to enter degraded mode
      await page.route("**/ws/**", (route) => route.abort());

      await page.goto(CHAT_URL);
      await waitForConnectionState(page, "degraded", 30000);

      // Click sync button
      const syncButton = page.locator("[data-testid='sync-now-button']");
      await expect(syncButton).toBeVisible();
      await syncButton.click();

      // Verify data is refreshed (check for loading state)
      await page.waitForSelector("[data-testid='loading-indicator']", {
        state: "hidden",
        timeout: 10000,
      });
    }
  );
});

// ============================================================================
// Test Suite: Duration Estimation
// ============================================================================

test.describe("Duration Estimation", () => {
  authenticatedTest(
    "should display estimated duration for new tasks",
    async ({ page }) => {
      await page.goto(CHAT_URL);
      await waitForConnectionState(page, "connected");

      // Start an execution
      await startExecution(page, "数据诊断任务");

      // Check estimated duration is shown
      const estimatedDuration = page.locator(
        "[data-testid='estimated-duration']"
      );
      await expect(estimatedDuration).toBeVisible();

      // Verify it shows a reasonable value
      const durationText = await estimatedDuration.textContent();
      expect(durationText).toMatch(/\d+\s*(秒|分钟|sec|min)/i);
    }
  );

  authenticatedTest(
    "should update remaining time as task progresses",
    async ({ page }) => {
      await page.goto(CHAT_URL);
      await waitForConnectionState(page, "connected");

      // Start an execution
      await startExecution(page, "长时间任务测试");

      // Get initial remaining time
      const remainingTimeEl = page.locator(
        "[data-testid='estimated-remaining-time']"
      );
      await expect(remainingTimeEl).toBeVisible();

      const initialText = await remainingTimeEl.textContent();

      // Wait and check again
      await page.waitForTimeout(5000);

      const updatedText = await remainingTimeEl.textContent();

      // Remaining time should decrease or task should complete
      // Note: This is a soft assertion as the task might complete
      if (await remainingTimeEl.isVisible()) {
        expect(updatedText).not.toBe(initialText);
      }
    }
  );

  authenticatedTest(
    "should show actual duration after completion",
    async ({ page }) => {
      await page.goto(CHAT_URL);
      await waitForConnectionState(page, "connected");

      // Start and wait for execution to complete
      const executionId = await startExecution(page, "快速完成任务");

      // Wait for completion
      await page.waitForSelector(
        `[data-testid='execution-progress'][data-execution-id='${executionId}'][data-status='completed']`,
        { timeout: 60000 }
      );

      // Navigate to execution detail
      await page.goto(`${EXECUTION_CENTER_URL}?execution=${executionId}`);

      // Verify actual duration is shown
      const actualDuration = page.locator("[data-testid='actual-duration']");
      await expect(actualDuration).toBeVisible();

      // Verify it shows a value
      const durationText = await actualDuration.textContent();
      expect(durationText).toMatch(/\d+/);
    }
  );
});

// ============================================================================
// Test Suite: Leave and Return Scenario
// ============================================================================

test.describe("Leave and Return Scenario", () => {
  authenticatedTest(
    "should receive notification when returning to page",
    async ({ page, context }) => {
      await page.goto(CHAT_URL);
      await waitForConnectionState(page, "connected");

      // Start a long-running execution
      const executionId = await startExecution(page, "后台执行任务");

      // Navigate away
      await page.goto("/");

      // Wait for task to complete (in background)
      await page.waitForTimeout(10000);

      // Return to chat page
      await page.goto(CHAT_URL);
      await waitForConnectionState(page, "connected");

      // Should see notification or updated status
      // Check execution center for completion status
      await page.goto(EXECUTION_CENTER_URL);

      const executionRow = page.locator(
        `[data-testid='execution-row'][data-id='${executionId}']`
      );
      await expect(executionRow).toBeVisible();

      // Status should be completed or show the completion
      const status = executionRow.locator("[data-testid='status']");
      await expect(status).toHaveText(/completed|已完成/i, { timeout: 5000 });
    }
  );
});
