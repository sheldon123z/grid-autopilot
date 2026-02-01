import { test, expect } from "./fixtures";

test.describe("Card Interactions E2E Tests", () => {
  test.beforeEach(async ({ chatPage }) => {
    await chatPage.goto();
    await chatPage.openFloatingChat();
  });

  test("should display structured card in assistant message", async ({ chatPage, page }) => {
    await chatPage.sendMessage("请生成一个任务卡片");

    await chatPage.waitForStreamingResponse();

    const card = page.locator('[data-testid="chat-card"]');
    await expect(card).toBeVisible({ timeout: 10000 });
  });

  test("should show card title and content", async ({ chatPage, page }) => {
    await chatPage.sendMessage("请生成一个任务卡片");

    await chatPage.waitForStreamingResponse();

    const cardTitle = page.locator('[data-testid="chat-card-title"]');
    await expect(cardTitle).toBeVisible();
  });

  test("should click card action button", async ({ chatPage, page }) => {
    await chatPage.sendMessage("请生成一个任务卡片");

    await chatPage.waitForStreamingResponse();

    await chatPage.clickCardAction("确认");

    await chatPage.waitForCardActionComplete();

    const successMessage = page.locator('[data-testid="action-success"]');
    await expect(successMessage).toBeVisible();
  });

  test("should show confirmation dialog for high-risk actions", async ({ chatPage, page }) => {
    await chatPage.sendMessage("请生成一个诊断卡片");

    await chatPage.waitForStreamingResponse();

    const executeButton = page.getByRole("button", { name: "执行" });
    await executeButton.click();

    const confirmDialog = page.locator('[data-testid="confirm-dialog"]');
    await expect(confirmDialog).toBeVisible();
  });

  test("should confirm high-risk action", async ({ chatPage, page }) => {
    await chatPage.sendMessage("请生成一个诊断卡片");

    await chatPage.waitForStreamingResponse();

    const executeButton = page.getByRole("button", { name: "执行" });
    await executeButton.click();

    const confirmButton = page.getByRole("button", { name: "确认" });
    await confirmButton.click();

    await chatPage.waitForCardActionComplete();

    const successMessage = page.locator('[data-testid="action-success"]');
    await expect(successMessage).toBeVisible();
  });

  test("should cancel high-risk action", async ({ chatPage, page }) => {
    await chatPage.sendMessage("请生成一个诊断卡片");

    await chatPage.waitForStreamingResponse();

    const executeButton = page.getByRole("button", { name: "执行" });
    await executeButton.click();

    const cancelButton = page.getByRole("button", { name: "取消" });
    await cancelButton.click();

    const confirmDialog = page.locator('[data-testid="confirm-dialog"]');
    await expect(confirmDialog).not.toBeVisible();
  });

  test("should display card with multiple actions", async ({ chatPage, page }) => {
    await chatPage.sendMessage("请生成一个计划卡片");

    await chatPage.waitForStreamingResponse();

    const actionButtons = page.locator('[data-testid="card-action-button"]');
    const count = await actionButtons.count();
    expect(count).toBeGreaterThan(1);
  });

  test("should copy card content", async ({ chatPage, page }) => {
    await chatPage.sendMessage("请生成一个任务卡片");

    await chatPage.waitForStreamingResponse();

    const copyButton = page.getByRole("button", { name: "复制" });
    await copyButton.click();

    const toast = page.locator('[data-testid="toast-message"]');
    await expect(toast).toBeVisible();
    await expect(toast).toContainText("已复制");
  });

  test("should download card data", async ({ chatPage, page }) => {
    await chatPage.sendMessage("请生成一个执行日志卡片");

    await chatPage.waitForStreamingResponse();

    const downloadButton = page.getByRole("button", { name: "下载" });
    const downloadPromise = page.waitForEvent("download");

    await downloadButton.click();
    const download = await downloadPromise;

    expect(download.suggestedFilename()).toBeTruthy();
  });

  test("should navigate to page from card", async ({ chatPage, page }) => {
    await chatPage.sendMessage("请生成一个故障卡片");

    await chatPage.waitForStreamingResponse();

    const navigateButton = page.getByRole("button", { name: "查看详情" });
    await navigateButton.click();

    await page.waitForURL("**/isdp/ticket-manager");
    expect(page.url()).toContain("/isdp/ticket-manager");
  });

  test("should display loading state during card action", async ({ chatPage, page }) => {
    await chatPage.sendMessage("请生成一个任务卡片");

    await chatPage.waitForStreamingResponse();

    const actionButton = page.getByRole("button", { name: "处理" });
    await actionButton.click();

    const loadingIndicator = page.locator('[data-testid="card-action-loading"]');
    await expect(loadingIndicator).toBeVisible();
  });

  test("should show error message for failed card action", async ({ chatPage, page }) => {
    await chatPage.sendMessage("请生成一个测试卡片");

    await chatPage.waitForStreamingResponse();

    const failButton = page.getByRole("button", { name: "失败操作" });
    await failButton.click();

    const errorMessage = page.locator('[data-testid="card-action-error"]');
    await expect(errorMessage).toBeVisible();
  });

  test("should refresh card content", async ({ chatPage, page }) => {
    await chatPage.sendMessage("请生成一个执行日志卡片");

    await chatPage.waitForStreamingResponse();

    const refreshButton = page.getByRole("button", { name: "刷新" });
    await refreshButton.click();

    const loadingIndicator = page.locator('[data-testid="card-loading"]');
    await expect(loadingIndicator).toBeVisible();
    await expect(loadingIndicator).not.toBeVisible();
  });

  test("should expand/collapse card sections", async ({ chatPage, page }) => {
    await chatPage.sendMessage("请生成一个计划卡片");

    await chatPage.waitForStreamingResponse();

    const expandButton = page.getByRole("button", { name: "展开详情" });
    await expandButton.click();

    const detailsSection = page.locator('[data-testid="card-details"]');
    await expect(detailsSection).toBeVisible();

    const collapseButton = page.getByRole("button", { name: "收起详情" });
    await collapseButton.click();

    await expect(detailsSection).not.toBeVisible();
  });

  test("should display feedback widget for assistant cards", async ({ chatPage, page }) => {
    await chatPage.sendMessage("请生成一个任务卡片");

    await chatPage.waitForStreamingResponse();

    const feedbackWidget = page.locator('[data-testid="feedback-widget"]');
    await expect(feedbackWidget).toBeVisible();
  });

  test("should submit feedback for card", async ({ chatPage, page }) => {
    await chatPage.sendMessage("请生成一个任务卡片");

    await chatPage.waitForStreamingResponse();

    const thumbsUpButton = page.getByRole("button", { name: "👍" });
    await thumbsUpButton.click();

    const feedbackToast = page.locator('[data-testid="feedback-toast"]');
    await expect(feedbackToast).toBeVisible();
  });
});
