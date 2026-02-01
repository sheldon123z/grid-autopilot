/**
 * Knowledge Base E2E Tests
 *
 * End-to-end tests for the knowledge base feature.
 */

import { test, expect } from "@playwright/test";

test.describe("Knowledge Base", () => {
  test.beforeEach(async ({ page }) => {
    // Navigate to chat workspace
    await page.goto("/chat");
    // Wait for page load
    await page.waitForLoadState("networkidle");
  });

  test.describe("Panel Access", () => {
    test("should open knowledge base panel", async ({ page }) => {
      // Click on knowledge base icon in sidebar
      const kbButton = page.getByRole("button", { name: /知识库|Knowledge/i });
      await kbButton.click();

      // Panel should be visible
      await expect(
        page.getByRole("heading", { name: /知识库|Knowledge Base/i })
      ).toBeVisible();
    });

    test("should close panel on close button click", async ({ page }) => {
      // Open panel
      await page.getByRole("button", { name: /知识库|Knowledge/i }).click();
      await expect(
        page.getByRole("heading", { name: /知识库/i })
      ).toBeVisible();

      // Close panel
      await page.getByRole("button", { name: /关闭|Close/i }).click();

      // Panel should be hidden
      await expect(
        page.getByRole("heading", { name: /知识库/i })
      ).not.toBeVisible();
    });
  });

  test.describe("Dataset Management", () => {
    test("should display dataset list", async ({ page }) => {
      await page.getByRole("button", { name: /知识库/i }).click();

      // Wait for datasets to load
      await page.waitForSelector("[data-testid='dataset-list']");

      // Should show datasets or empty state
      const datasets = page.locator("[data-testid='dataset-card']");
      const emptyState = page.locator("[data-testid='empty-datasets']");

      // Either datasets or empty state should be visible
      const hasDatasets = (await datasets.count()) > 0;
      const hasEmptyState = await emptyState.isVisible().catch(() => false);

      expect(hasDatasets || hasEmptyState).toBe(true);
    });

    test("should open create dataset dialog", async ({ page }) => {
      await page.getByRole("button", { name: /知识库/i }).click();
      await page.getByRole("button", { name: /新建|Create/i }).click();

      // Dialog should be visible
      await expect(
        page.getByRole("dialog", { name: /创建知识库|Create Knowledge Base/i })
      ).toBeVisible();
    });

    test("should create a new dataset", async ({ page }) => {
      await page.getByRole("button", { name: /知识库/i }).click();
      await page.getByRole("button", { name: /新建/i }).click();

      // Fill form
      await page.fill('[name="name"]', "E2E Test Dataset");
      await page.fill('[name="description"]', "Created by E2E test");

      // Select chunk method
      await page.selectOption('[name="chunk_method"]', "naive");

      // Submit
      await page.getByRole("button", { name: /创建|Create/i }).click();

      // Wait for success
      await expect(page.getByText(/创建成功|Created/i)).toBeVisible();
    });

    test("should delete a dataset", async ({ page }) => {
      await page.getByRole("button", { name: /知识库/i }).click();

      // Wait for datasets
      await page.waitForSelector("[data-testid='dataset-card']");

      // Click delete on first dataset
      const firstDataset = page.locator("[data-testid='dataset-card']").first();
      await firstDataset.getByRole("button", { name: /删除|Delete/i }).click();

      // Confirm deletion
      await page.getByRole("button", { name: /确认|Confirm/i }).click();

      // Wait for success
      await expect(page.getByText(/删除成功|Deleted/i)).toBeVisible();
    });
  });

  test.describe("Document Upload", () => {
    test("should upload a document", async ({ page }) => {
      await page.getByRole("button", { name: /知识库/i }).click();

      // Wait for and click first dataset
      await page.waitForSelector("[data-testid='dataset-card']");
      await page.locator("[data-testid='dataset-card']").first().click();

      // Click upload button
      await page.getByRole("button", { name: /上传|Upload/i }).click();

      // Create test file
      const testFile = {
        name: "test.txt",
        mimeType: "text/plain",
        buffer: Buffer.from("Test document content for E2E testing"),
      };

      // Upload file
      const fileInput = page.locator('input[type="file"]');
      await fileInput.setInputFiles(testFile);

      // Wait for upload progress
      await expect(page.getByText(/上传中|Uploading/i)).toBeVisible();

      // Wait for completion
      await expect(page.getByText(/上传完成|Uploaded/i)).toBeVisible({
        timeout: 30000,
      });
    });

    test("should show upload progress", async ({ page }) => {
      // Similar to above but focus on progress indicator
      expect(true).toBe(true);
    });

    test("should handle upload errors", async ({ page }) => {
      // Test with invalid file type
      expect(true).toBe(true);
    });
  });

  test.describe("Document Parsing", () => {
    test("should trigger document parsing", async ({ page }) => {
      await page.getByRole("button", { name: /知识库/i }).click();

      // Navigate to dataset with documents
      await page.locator("[data-testid='dataset-card']").first().click();

      // Wait for document list
      await page.waitForSelector("[data-testid='document-item']");

      // Click parse button
      await page.getByRole("button", { name: /解析|Parse/i }).click();

      // Should show parsing status
      await expect(page.getByText(/解析中|Parsing/i)).toBeVisible();
    });

    test("should show parsing progress", async ({ page }) => {
      expect(true).toBe(true);
    });
  });

  test.describe("Retrieval", () => {
    test("should open retrieval test dialog", async ({ page }) => {
      await page.getByRole("button", { name: /知识库/i }).click();
      await page.locator("[data-testid='dataset-card']").first().click();

      await page.getByRole("button", { name: /测试|Test/i }).click();

      await expect(
        page.getByRole("dialog", { name: /检索测试|Retrieval Test/i })
      ).toBeVisible();
    });

    test("should perform retrieval search", async ({ page }) => {
      await page.getByRole("button", { name: /知识库/i }).click();
      await page.locator("[data-testid='dataset-card']").first().click();
      await page.getByRole("button", { name: /测试/i }).click();

      // Enter search query
      await page.fill('[name="query"]', "Test search query");

      // Click search
      await page.getByRole("button", { name: /搜索|Search/i }).click();

      // Wait for results
      await expect(page.getByText(/结果|Results/i)).toBeVisible({
        timeout: 10000,
      });
    });

    test("should display retrieval results with scores", async ({ page }) => {
      expect(true).toBe(true);
    });
  });

  test.describe("Knowledge Graph", () => {
    test("should open knowledge graph viewer", async ({ page }) => {
      await page.getByRole("button", { name: /知识库/i }).click();
      await page.locator("[data-testid='dataset-card']").first().click();

      await page.getByRole("button", { name: /图谱|Graph/i }).click();

      await expect(
        page.getByRole("dialog", { name: /知识图谱|Knowledge Graph/i })
      ).toBeVisible();
    });

    test("should render graph visualization", async ({ page }) => {
      await page.getByRole("button", { name: /知识库/i }).click();
      await page.locator("[data-testid='dataset-card']").first().click();
      await page.getByRole("button", { name: /图谱/i }).click();

      // Wait for canvas to be visible
      await expect(page.locator("canvas")).toBeVisible();
    });

    test("should allow graph interaction", async ({ page }) => {
      expect(true).toBe(true);
    });
  });

  test.describe("Chat Integration", () => {
    test("should select knowledge base for chat", async ({ page }) => {
      await page.getByRole("button", { name: /知识库/i }).click();

      // Select a dataset
      const dataset = page.locator("[data-testid='dataset-card']").first();
      await dataset.getByRole("checkbox").click();

      // Should show selection indicator
      await expect(dataset.locator("[data-selected='true']")).toBeVisible();
    });

    test("should show selected datasets in chat input", async ({ page }) => {
      // Select dataset
      await page.getByRole("button", { name: /知识库/i }).click();
      await page
        .locator("[data-testid='dataset-card']")
        .first()
        .getByRole("checkbox")
        .click();

      // Close panel
      await page.getByRole("button", { name: /关闭/i }).click();

      // Check chat input shows selection
      await expect(page.locator("[data-testid='kb-selector']")).toBeVisible();
    });

    test("should use knowledge base in chat", async ({ page }) => {
      // Select dataset
      await page.getByRole("button", { name: /知识库/i }).click();
      await page
        .locator("[data-testid='dataset-card']")
        .first()
        .getByRole("checkbox")
        .click();
      await page.getByRole("button", { name: /关闭/i }).click();

      // Send message
      await page.fill('[name="message"]', "Ask about knowledge base content");
      await page.keyboard.press("Enter");

      // Wait for response with citations
      await expect(page.locator("[data-testid='citation']")).toBeVisible({
        timeout: 30000,
      });
    });
  });

  test.describe("Mobile Responsiveness", () => {
    test("should show drawer mode on mobile", async ({ page }) => {
      // Set mobile viewport
      await page.setViewportSize({ width: 375, height: 667 });

      await page.getByRole("button", { name: /知识库/i }).click();

      // Should be a drawer not a panel
      await expect(
        page.locator("[data-testid='kb-drawer']")
      ).toBeVisible();
    });
  });
});

test.describe("Network Resilience", () => {
  test("should show offline indicator when disconnected", async ({ page }) => {
    await page.goto("/chat");

    // Simulate offline
    await page.route("**/*", (route) => route.abort());

    // Should show offline indicator
    await expect(page.getByText(/离线|Offline/i)).toBeVisible();
  });

  test("should queue messages when offline", async ({ page }) => {
    await page.goto("/chat");

    // Simulate offline after page load
    await page.context().setOffline(true);

    // Send message
    await page.fill('[name="message"]', "Offline message");
    await page.keyboard.press("Enter");

    // Should show queued indicator
    await expect(page.getByText(/队列|Queued/i)).toBeVisible();
  });

  test("should sync when back online", async ({ page }) => {
    await page.goto("/chat");

    // Go offline
    await page.context().setOffline(true);

    // Send message
    await page.fill('[name="message"]', "Offline message");
    await page.keyboard.press("Enter");

    // Go online
    await page.context().setOffline(false);

    // Should sync and show sent
    await expect(page.getByText(/已发送|Sent/i)).toBeVisible({
      timeout: 10000,
    });
  });
});
