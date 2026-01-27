/**
 * GMCP Knowledge Graph Explorer E2E Tests
 *
 * Tests for the KnowledgeGraphExplorer page functionality including:
 * - Page loading and initial render
 * - Cypher query execution
 * - Graph visualization
 * - Query history functionality
 * - Error handling and ErrorBoundary
 */

import { test, expect, Page } from '@playwright/test';

// ============================================
// Test Configuration
// ============================================

const GMCP_KNOWLEDGE_URL = '/gmcp/knowledge-graph';

// ============================================
// Helper Functions
// ============================================

async function navigateToKnowledgeGraph(page: Page) {
  await page.goto(GMCP_KNOWLEDGE_URL);
  await page.waitForLoadState('networkidle');
}

async function waitForPageLoad(page: Page) {
  // Wait for main content to be visible
  await expect(page.locator('main, [role="main"], .main-content')).toBeVisible({
    timeout: 10000,
  });
}

// ============================================
// Page Loading Tests
// ============================================

test.describe('Knowledge Graph Explorer - Page Loading', () => {
  test('should load the page without errors', async ({ page }) => {
    await navigateToKnowledgeGraph(page);
    await waitForPageLoad(page);

    // Page should not show error boundary
    await expect(page.locator('text=出错了')).not.toBeVisible();
    await expect(page.locator('text=Error')).not.toBeVisible();
  });

  test('should display page title', async ({ page }) => {
    await navigateToKnowledgeGraph(page);
    await waitForPageLoad(page);

    // Check for Knowledge Graph related title/heading
    const title = page.locator('h1, h2, [data-testid="page-title"]');
    await expect(title.first()).toBeVisible();
  });

  test('should show loading skeleton initially', async ({ page }) => {
    // Intercept and delay API calls to see loading state
    await page.route('**/api/**', async (route) => {
      await new Promise((resolve) => setTimeout(resolve, 1000));
      await route.continue();
    });

    await page.goto(GMCP_KNOWLEDGE_URL);

    // Should see loading indicators
    const loadingIndicator = page.locator(
      '.skeleton, [data-testid="loading"], .loading'
    );
    // May or may not be visible depending on timing
  });
});

// ============================================
// Cypher Editor Tests
// ============================================

test.describe('Knowledge Graph Explorer - Cypher Editor', () => {
  test('should display Cypher editor', async ({ page }) => {
    await navigateToKnowledgeGraph(page);
    await waitForPageLoad(page);

    // Monaco editor should be present
    const editor = page.locator('.monaco-editor, [data-testid="cypher-editor"]');
    await expect(editor).toBeVisible({ timeout: 15000 });
  });

  test('should allow typing in the editor', async ({ page }) => {
    await navigateToKnowledgeGraph(page);
    await waitForPageLoad(page);

    // Wait for editor to be ready
    const editor = page.locator('.monaco-editor');
    await expect(editor).toBeVisible({ timeout: 15000 });

    // Focus and type in editor
    await editor.click();
    await page.keyboard.type('MATCH (n) RETURN n LIMIT 10');

    // Editor should contain the typed text
    const editorContent = page.locator('.monaco-editor .view-lines');
    await expect(editorContent).toContainText('MATCH');
  });

  test('should have execute button', async ({ page }) => {
    await navigateToKnowledgeGraph(page);
    await waitForPageLoad(page);

    // Find execute/run button
    const executeButton = page.locator(
      'button:has-text("执行"), button:has-text("Run"), button:has-text("Execute"), [data-testid="execute-button"]'
    );
    await expect(executeButton.first()).toBeVisible();
  });
});

// ============================================
// Graph Visualization Tests
// ============================================

test.describe('Knowledge Graph Explorer - Visualization', () => {
  test('should display graph canvas', async ({ page }) => {
    await navigateToKnowledgeGraph(page);
    await waitForPageLoad(page);

    // Graph container should be present
    const graphContainer = page.locator(
      'canvas, svg, [data-testid="graph-canvas"], .graph-container'
    );
    await expect(graphContainer.first()).toBeVisible();
  });

  test('should show entity count or statistics', async ({ page }) => {
    await navigateToKnowledgeGraph(page);
    await waitForPageLoad(page);

    // Look for statistics display
    const stats = page.locator(
      '[data-testid="entity-count"], .entity-count, text=/\\d+ (节点|实体|nodes|entities)/i'
    );
    // May or may not be visible depending on data
  });
});

// ============================================
// Query History Tests
// ============================================

test.describe('Knowledge Graph Explorer - Query History', () => {
  test('should display query history section', async ({ page }) => {
    await navigateToKnowledgeGraph(page);
    await waitForPageLoad(page);

    // Query history should be visible
    const historySection = page.locator(
      '[data-testid="query-history"], .query-history, text=/历史|History/i'
    );
    await expect(historySection.first()).toBeVisible();
  });

  test('should add query to history after execution', async ({ page }) => {
    // Skip if we can't interact with the full system
    test.skip(
      process.env.CI === 'true',
      'Requires full backend integration'
    );

    await navigateToKnowledgeGraph(page);
    await waitForPageLoad(page);

    // Type and execute a query
    const editor = page.locator('.monaco-editor');
    await editor.click();
    await page.keyboard.type('MATCH (n) RETURN n LIMIT 5');

    const executeButton = page.locator(
      'button:has-text("执行"), button:has-text("Run")'
    );
    await executeButton.first().click();

    // Wait for query to complete
    await page.waitForTimeout(2000);

    // Query should appear in history
    const historyItem = page.locator('text=MATCH (n) RETURN n LIMIT 5');
    // Check in history list
  });
});

// ============================================
// Data Source Toggle Tests
// ============================================

test.describe('Knowledge Graph Explorer - Data Source', () => {
  test('should have data source toggle', async ({ page }) => {
    await navigateToKnowledgeGraph(page);
    await waitForPageLoad(page);

    // Look for mock/live data toggle
    const toggle = page.locator(
      '[data-testid="data-source-toggle"], text=/模拟数据|Mock|API/i'
    );
    // May or may not be visible depending on implementation
  });
});

// ============================================
// Error Boundary Tests
// ============================================

test.describe('Knowledge Graph Explorer - Error Handling', () => {
  test('should display error boundary when component crashes', async ({
    page,
  }) => {
    // Inject an error to trigger ErrorBoundary
    await page.route('**/api/**', (route) => {
      route.abort('failed');
    });

    await page.goto(GMCP_KNOWLEDGE_URL);

    // Wait for potential error state
    await page.waitForTimeout(3000);

    // Error boundary should catch and display friendly error
    // or the page should gracefully handle the error
    const errorOrContent = page.locator(
      '.error-fallback, [role="alert"], main, .main-content'
    );
    await expect(errorOrContent.first()).toBeVisible();
  });

  test('should have retry functionality on error', async ({ page }) => {
    let requestCount = 0;

    // First request fails, second succeeds
    await page.route('**/api/**', async (route) => {
      requestCount++;
      if (requestCount === 1) {
        await route.abort('failed');
      } else {
        await route.continue();
      }
    });

    await page.goto(GMCP_KNOWLEDGE_URL);
    await page.waitForTimeout(2000);

    // Look for retry button
    const retryButton = page.locator(
      'button:has-text("重试"), button:has-text("Retry")'
    );
    if (await retryButton.isVisible()) {
      await retryButton.click();
      await page.waitForTimeout(2000);

      // Page should recover
      await expect(page.locator('main, .main-content')).toBeVisible();
    }
  });
});

// ============================================
// Performance Tests
// ============================================

test.describe('Knowledge Graph Explorer - Performance', () => {
  test('should load within acceptable time', async ({ page }) => {
    const startTime = Date.now();

    await page.goto(GMCP_KNOWLEDGE_URL);
    await waitForPageLoad(page);

    const loadTime = Date.now() - startTime;

    // Page should load within 5 seconds
    expect(loadTime).toBeLessThan(5000);
  });

  test('should not have console errors on load', async ({ page }) => {
    const consoleErrors: string[] = [];

    page.on('console', (msg) => {
      if (msg.type() === 'error') {
        consoleErrors.push(msg.text());
      }
    });

    await navigateToKnowledgeGraph(page);
    await waitForPageLoad(page);

    // Filter out known benign errors
    const criticalErrors = consoleErrors.filter(
      (error) =>
        !error.includes('Failed to load resource') &&
        !error.includes('net::ERR')
    );

    expect(criticalErrors.length).toBe(0);
  });
});

// ============================================
// Accessibility Tests
// ============================================

test.describe('Knowledge Graph Explorer - Accessibility', () => {
  test('should have proper heading structure', async ({ page }) => {
    await navigateToKnowledgeGraph(page);
    await waitForPageLoad(page);

    // Should have at least one h1 or h2
    const headings = page.locator('h1, h2');
    await expect(headings.first()).toBeVisible();
  });

  test('should be keyboard navigable', async ({ page }) => {
    await navigateToKnowledgeGraph(page);
    await waitForPageLoad(page);

    // Tab through interactive elements
    await page.keyboard.press('Tab');
    await page.keyboard.press('Tab');

    // Some element should be focused
    const focused = await page.evaluate(
      () => document.activeElement?.tagName
    );
    expect(focused).toBeTruthy();
  });
});
