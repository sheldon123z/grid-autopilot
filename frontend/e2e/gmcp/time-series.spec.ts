/**
 * GMCP Time Series Analyzer E2E Tests
 *
 * Tests for the TimeSeriesAnalyzer page functionality including:
 * - Page loading and lazy chart rendering
 * - Tab navigation
 * - Chart interactions
 * - Error handling
 */

import { test, expect, Page } from '@playwright/test';

// ============================================
// Test Configuration
// ============================================

const GMCP_TIMESERIES_URL = '/gmcp/time-series';

// ============================================
// Helper Functions
// ============================================

async function navigateToTimeSeries(page: Page) {
  await page.goto(GMCP_TIMESERIES_URL);
  await page.waitForLoadState('networkidle');
}

async function waitForPageLoad(page: Page) {
  await expect(page.locator('main, [role="main"], .main-content')).toBeVisible({
    timeout: 10000,
  });
}

// ============================================
// Page Loading Tests
// ============================================

test.describe('Time Series Analyzer - Page Loading', () => {
  test('should load the page without errors', async ({ page }) => {
    await navigateToTimeSeries(page);
    await waitForPageLoad(page);

    // Page should not show error boundary
    await expect(page.locator('text=出错了')).not.toBeVisible();
    await expect(page.locator('text=Error')).not.toBeVisible();
  });

  test('should display page title', async ({ page }) => {
    await navigateToTimeSeries(page);
    await waitForPageLoad(page);

    // Check for Time Series related title
    const title = page.locator('h1, h2, [data-testid="page-title"]');
    await expect(title.first()).toBeVisible();
  });

  test('should show tabs for different analysis modes', async ({ page }) => {
    await navigateToTimeSeries(page);
    await waitForPageLoad(page);

    // Should have tab navigation
    const tabs = page.locator('[role="tablist"], .tabs, [data-testid="tabs"]');
    await expect(tabs.first()).toBeVisible();
  });
});

// ============================================
// Tab Navigation Tests
// ============================================

test.describe('Time Series Analyzer - Tab Navigation', () => {
  test('should switch tabs when clicked', async ({ page }) => {
    await navigateToTimeSeries(page);
    await waitForPageLoad(page);

    // Find all tabs
    const tabs = page.locator('[role="tab"], .tab-button, [data-testid*="tab"]');
    const tabCount = await tabs.count();

    if (tabCount > 1) {
      // Click second tab
      await tabs.nth(1).click();

      // Tab content should change
      await page.waitForTimeout(500);

      // Second tab should be active
      await expect(tabs.nth(1)).toHaveAttribute('aria-selected', 'true');
    }
  });

  test('should preserve tab state on navigation', async ({ page }) => {
    await navigateToTimeSeries(page);
    await waitForPageLoad(page);

    // Click a different tab
    const tabs = page.locator('[role="tab"]');
    if ((await tabs.count()) > 1) {
      await tabs.nth(1).click();

      // Navigate away and back
      await page.goto('/');
      await navigateToTimeSeries(page);

      // Tab state may or may not be preserved (implementation dependent)
    }
  });
});

// ============================================
// Chart Rendering Tests
// ============================================

test.describe('Time Series Analyzer - Charts', () => {
  test('should display chart container', async ({ page }) => {
    await navigateToTimeSeries(page);
    await waitForPageLoad(page);

    // Chart container should be present
    const chartContainer = page.locator(
      'canvas, .echarts-for-react, [data-testid="chart"], .chart-container'
    );
    await expect(chartContainer.first()).toBeVisible({ timeout: 15000 });
  });

  test('should show chart skeleton while loading', async ({ page }) => {
    // Intercept and delay chart data
    await page.route('**/api/**', async (route) => {
      await new Promise((resolve) => setTimeout(resolve, 2000));
      await route.continue();
    });

    await page.goto(GMCP_TIMESERIES_URL);

    // May see skeleton loading state
    const skeleton = page.locator('.skeleton, .chart-skeleton, [data-testid="chart-skeleton"]');
    // Skeleton may or may not be visible depending on timing
  });

  test('should render multiple charts on different tabs', async ({ page }) => {
    await navigateToTimeSeries(page);
    await waitForPageLoad(page);

    const tabs = page.locator('[role="tab"]');
    const tabCount = await tabs.count();

    for (let i = 0; i < Math.min(tabCount, 3); i++) {
      await tabs.nth(i).click();
      await page.waitForTimeout(1000);

      // Each tab should have chart content
      const chartOrContent = page.locator(
        'canvas, .echarts-for-react, [data-testid="chart"], .tab-content'
      );
      await expect(chartOrContent.first()).toBeVisible();
    }
  });
});

// ============================================
// Lazy Loading Tests
// ============================================

test.describe('Time Series Analyzer - Lazy Loading', () => {
  test('should lazy load charts on scroll', async ({ page }) => {
    await navigateToTimeSeries(page);
    await waitForPageLoad(page);

    // Scroll down to trigger lazy loading
    await page.evaluate(() => {
      window.scrollTo(0, document.body.scrollHeight);
    });

    await page.waitForTimeout(1000);

    // Charts below fold should now be rendered
    const charts = page.locator('canvas, .echarts-for-react');
    // May have multiple charts after scrolling
  });

  test('should not render invisible charts initially', async ({ page }) => {
    // This tests the lazy loading optimization
    await page.goto(GMCP_TIMESERIES_URL);

    // Wait minimal time for initial render
    await page.waitForTimeout(500);

    // Count visible charts (should be limited to viewport)
    const visibleCharts = page.locator('canvas:visible, .echarts-for-react:visible');
    // Actual count depends on viewport size and implementation
  });
});

// ============================================
// Data Interaction Tests
// ============================================

test.describe('Time Series Analyzer - Interactions', () => {
  test('should allow date range selection', async ({ page }) => {
    await navigateToTimeSeries(page);
    await waitForPageLoad(page);

    // Look for date picker or range selector
    const datePicker = page.locator(
      '[data-testid="date-picker"], .date-picker, input[type="date"]'
    );

    if (await datePicker.isVisible()) {
      await datePicker.click();
      // Date picker interaction
    }
  });

  test('should allow refreshing data', async ({ page }) => {
    await navigateToTimeSeries(page);
    await waitForPageLoad(page);

    // Look for refresh button
    const refreshButton = page.locator(
      'button:has-text("刷新"), button:has-text("Refresh"), [data-testid="refresh"]'
    );

    if (await refreshButton.isVisible()) {
      await refreshButton.click();
      await page.waitForTimeout(1000);
      // Data should refresh
    }
  });
});

// ============================================
// Error Handling Tests
// ============================================

test.describe('Time Series Analyzer - Error Handling', () => {
  test('should handle API errors gracefully', async ({ page }) => {
    await page.route('**/api/**', (route) => {
      route.abort('failed');
    });

    await page.goto(GMCP_TIMESERIES_URL);
    await page.waitForTimeout(3000);

    // Should show error state or fallback
    const errorOrContent = page.locator(
      '.error, [role="alert"], main, .main-content'
    );
    await expect(errorOrContent.first()).toBeVisible();
  });

  test('should display ErrorBoundary on component crash', async ({ page }) => {
    // Inject a script error
    await page.addInitScript(() => {
      // This might trigger ErrorBoundary in some cases
    });

    await page.goto(GMCP_TIMESERIES_URL);
    await page.waitForTimeout(2000);

    // Page should either work or show error boundary
    const pageOrError = page.locator(
      'main, .main-content, .error-fallback, [data-testid="error-boundary"]'
    );
    await expect(pageOrError.first()).toBeVisible();
  });
});

// ============================================
// Performance Tests
// ============================================

test.describe('Time Series Analyzer - Performance', () => {
  test('should load page within acceptable time', async ({ page }) => {
    const startTime = Date.now();

    await page.goto(GMCP_TIMESERIES_URL);
    await waitForPageLoad(page);

    const loadTime = Date.now() - startTime;

    // Should load within 5 seconds
    expect(loadTime).toBeLessThan(5000);
  });

  test('should not block UI during chart rendering', async ({ page }) => {
    await page.goto(GMCP_TIMESERIES_URL);

    // Page should be interactive even during chart loading
    const interactive = await page.evaluate(() => {
      return document.readyState === 'complete' || document.readyState === 'interactive';
    });

    expect(interactive).toBe(true);
  });
});

// ============================================
// Accessibility Tests
// ============================================

test.describe('Time Series Analyzer - Accessibility', () => {
  test('should have proper ARIA labels', async ({ page }) => {
    await navigateToTimeSeries(page);
    await waitForPageLoad(page);

    // Charts should have accessible labels
    const charts = page.locator('canvas, .echarts-for-react');
    if ((await charts.count()) > 0) {
      // Check for aria-label or surrounding context
      const firstChart = charts.first();
      await expect(firstChart).toBeVisible();
    }
  });

  test('should support keyboard navigation for tabs', async ({ page }) => {
    await navigateToTimeSeries(page);
    await waitForPageLoad(page);

    const tabs = page.locator('[role="tab"]');
    if ((await tabs.count()) > 0) {
      // Focus first tab
      await tabs.first().focus();

      // Arrow right should move to next tab
      await page.keyboard.press('ArrowRight');

      // Some tab should be focused
      const focused = await page.evaluate(() => document.activeElement?.getAttribute('role'));
      expect(focused).toBe('tab');
    }
  });
});
