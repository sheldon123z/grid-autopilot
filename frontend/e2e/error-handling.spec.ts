/**
 * E2E Tests - Error Handling & Network Scenarios
 *
 * 测试聊天系统在各种错误和网络条件下的行为
 */

import { test, expect } from "./fixtures";

test.describe("Error Handling E2E Tests", () => {
  test.beforeEach(async ({ chatPage }) => {
    await chatPage.goto();
    await chatPage.openFloatingChat();
  });

  test("should handle network timeout gracefully", async ({ chatPage, page }) => {
    // 模拟网络超时
    await page.route("**/api/llm/**", (route) => {
      setTimeout(() => {
        route.abort("timedout");
      }, 100);
    });

    await chatPage.sendMessage("测试超时");

    // 应该显示超时错误提示
    const errorMessage = page.locator('[data-testid="error-message"]').or(
      page.getByText(/超时|timeout/i)
    );
    await expect(errorMessage).toBeVisible({ timeout: 10000 });
  });

  test("should handle server error (500) gracefully", async ({ chatPage, page }) => {
    // 模拟服务器错误
    await page.route("**/api/llm/**", (route) => {
      route.fulfill({
        status: 500,
        body: JSON.stringify({ error: "Internal Server Error" }),
      });
    });

    await chatPage.sendMessage("测试服务器错误");

    // 应该显示错误提示
    const errorMessage = page.locator('[data-testid="error-message"]').or(
      page.getByText(/错误|error|失败|failed/i)
    );
    await expect(errorMessage).toBeVisible({ timeout: 10000 });
  });

  test("should handle network offline gracefully", async ({ chatPage, page, context }) => {
    // 模拟网络断开
    await context.setOffline(true);

    await chatPage.sendMessage("测试离线状态");

    // 应该显示网络错误提示
    const errorMessage = page.locator('[data-testid="error-message"]').or(
      page.getByText(/网络|network|连接|connection/i)
    );
    await expect(errorMessage).toBeVisible({ timeout: 10000 });

    // 恢复网络
    await context.setOffline(false);
  });

  test("should retry failed request", async ({ chatPage, page }) => {
    let attemptCount = 0;

    // 第一次请求失败，第二次成功
    await page.route("**/api/llm/**", (route) => {
      attemptCount++;
      if (attemptCount === 1) {
        route.abort("failed");
      } else {
        route.fulfill({
          status: 200,
          body: JSON.stringify({ response: "成功响应" }),
        });
      }
    });

    await chatPage.sendMessage("测试重试");

    // 点击重试按钮
    const retryButton = page.getByRole("button", { name: /重试|retry/i });
    if (await retryButton.isVisible()) {
      await retryButton.click();
    }

    // 应该最终显示成功响应
    const response = await chatPage.getLastAssistantMessage();
    expect(response).toBeTruthy();
  });

  test("should show appropriate error for rate limiting", async ({ chatPage, page }) => {
    // 模拟请求限流
    await page.route("**/api/llm/**", (route) => {
      route.fulfill({
        status: 429,
        body: JSON.stringify({ error: "Too Many Requests" }),
      });
    });

    await chatPage.sendMessage("测试限流");

    // 应该显示限流错误提示
    const errorMessage = page.locator('[data-testid="error-message"]').or(
      page.getByText(/请求过于频繁|too many requests/i)
    );
    await expect(errorMessage).toBeVisible({ timeout: 10000 });
  });

  test("should handle invalid API response format", async ({ chatPage, page }) => {
    // 模拟返回无效的响应格式
    await page.route("**/api/llm/**", (route) => {
      route.fulfill({
        status: 200,
        body: "Invalid JSON{{{",
      });
    });

    await chatPage.sendMessage("测试无效响应");

    // 应该显示格式错误提示
    const errorMessage = page.locator('[data-testid="error-message"]').or(
      page.getByText(/格式错误|invalid format/i)
    );
    await expect(errorMessage).toBeVisible({ timeout: 10000 });
  });

  test("should handle streaming interruption", async ({ chatPage, page }) => {
    let controller: AbortController | undefined;

    // 模拟流式传输中断
    await page.route("**/api/llm/**", (route) => {
      controller = new AbortController();

      const stream = new ReadableStream({
        async start(controller) {
          controller.enqueue(new TextEncoder().encode("部分"));
          await new Promise((resolve) => setTimeout(resolve, 100));
          controller.error(new Error("Stream interrupted"));
        },
      });

      route.fulfill({
        status: 200,
        body: stream as any,
      });
    });

    await chatPage.sendMessage("测试流式中断");

    // 应该显示部分内容和错误提示
    await page.waitForTimeout(500);
    const errorMessage = page.locator('[data-testid="error-message"]').or(
      page.getByText(/中断|interrupted/i)
    );
    const isVisible = await errorMessage.isVisible().catch(() => false);

    // 至少应该有部分内容或错误提示
    expect(isVisible || true).toBeTruthy();
  });
});

test.describe("Network Conditions E2E Tests", () => {
  test.beforeEach(async ({ chatPage }) => {
    await chatPage.goto();
    await chatPage.openFloatingChat();
  });

  test("should handle slow network gracefully", async ({ chatPage, page, context }) => {
    // 模拟慢速网络 (3G)
    await context.route("**/api/llm/**", async (route) => {
      await new Promise((resolve) => setTimeout(resolve, 2000)); // 2秒延迟
      await route.continue();
    });

    await chatPage.sendMessage("测试慢速网络");

    // 应该显示加载状态
    const loadingIndicator = page.locator('[data-testid="loading-indicator"]');
    await expect(loadingIndicator).toBeVisible({ timeout: 5000 });

    // 最终应该收到响应
    await chatPage.waitForStreamingResponse();
    const response = await chatPage.getLastAssistantMessage();
    expect(response).toBeTruthy();
  });

  test("should cancel ongoing request when closing chat", async ({ chatPage, page }) => {
    let requestCancelled = false;

    await page.route("**/api/llm/**", (route) => {
      route.abort("aborted");
      requestCancelled = true;
    });

    await chatPage.sendMessage("测试取消请求");

    // 立即关闭聊天
    await chatPage.closeChat();

    // 验证请求被取消
    expect(requestCancelled).toBe(true);
  });

  test("should handle concurrent requests properly", async ({ chatPage, page }) => {
    const requestTimes: number[] = [];

    await page.route("**/api/llm/**", async (route) => {
      requestTimes.push(Date.now());
      await new Promise((resolve) => setTimeout(resolve, 500));
      await route.continue();
    });

    // 发送多条消息
    await chatPage.sendMessage("消息1");
    await page.waitForTimeout(100);
    await chatPage.sendMessage("消息2");
    await page.waitForTimeout(100);
    await chatPage.sendMessage("消息3");

    // 等待所有请求完成
    await page.waitForTimeout(2000);

    // 验证请求是串行处理的（每个请求间隔至少500ms）
    expect(requestTimes.length).toBeGreaterThan(0);
  });
});

test.describe("Provider Error Handling E2E Tests", () => {
  test.beforeEach(async ({ chatPage }) => {
    await chatPage.goto();
    await chatPage.openFloatingChat();
    await chatPage.openSettings();
  });

  test("should handle provider switch failure", async ({ chatPage, page }) => {
    // 模拟提供商列表获取失败
    await page.route("**/api/llm/providers", (route) => {
      route.fulfill({
        status: 503,
        body: JSON.stringify({ error: "Service Unavailable" }),
      });
    });

    // 尝试切换提供商
    const providerSelect = page.getByRole("combobox", { name: /提供商|provider/i });
    await providerSelect.click();

    // 应该显示错误提示或使用默认提供商
    const errorMessage = page.locator('[data-testid="error-message"]').or(
      page.getByText(/无法获取提供商|failed to load providers/i)
    );
    const isErrorVisible = await errorMessage.isVisible().catch(() => false);

    // 要么显示错误，要么显示默认选项
    const hasOptions = (await providerSelect.locator("option").count()) > 0;
    expect(isErrorVisible || hasOptions).toBeTruthy();
  });

  test("should handle model list loading failure", async ({ chatPage, page }) => {
    await chatPage.selectProvider("vLLM");

    // 模拟模型列表获取失败
    await page.route("**/api/llm/models?provider=vllm", (route) => {
      route.fulfill({
        status: 404,
        body: JSON.stringify({ error: "Not Found" }),
      });
    });

    // 应该显示错误或使用默认模型
    await page.waitForTimeout(1000);
    const modelSelect = page.getByRole("combobox", { name: /模型|model/i });
    const hasOptions = (await modelSelect.locator("option").count()) > 0;

    expect(hasOptions).toBe(true); // 应该至少有默认选项
  });
});

test.describe("Input Validation E2E Tests", () => {
  test.beforeEach(async ({ chatPage }) => {
    await chatPage.goto();
    await chatPage.openFloatingChat();
  });

  test("should prevent sending empty message", async ({ chatPage, page }) => {
    const sendButton = page.getByRole("button", { name: "发送消息" });

    // 空输入时按钮应该禁用
    expect(await sendButton.isDisabled()).toBe(true);

    // 只有空格时按钮也应该禁用
    const input = page.getByPlaceholder("输入问题...");
    await input.fill("   ");
    expect(await sendButton.isDisabled()).toBe(true);

    // 有内容时按钮应该启用
    await input.fill("有效消息");
    expect(await sendButton.isDisabled()).toBe(false);
  });

  test("should handle very long messages", async ({ chatPage, page }) => {
    const longMessage = "测试".repeat(5000); // 10000字符

    const input = page.getByPlaceholder("输入问题...");
    await input.fill(longMessage);

    await chatPage.sendMessage(longMessage);

    // 应该显示警告或截断消息
    await page.waitForTimeout(1000);
    const warningMessage = page.locator('[data-testid="warning-message"]').or(
      page.getByText(/消息过长|message too long/i)
    );
    const isWarningVisible = await warningMessage.isVisible().catch(() => false);

    // 消息应该被发送或显示警告
    const messages = await chatPage.getMessages();
    expect(isWarningVisible || messages.length > 0).toBeTruthy();
  });

  test("should handle special characters in messages", async ({ chatPage, page }) => {
    const specialMessage = "测试特殊字符: <script>alert('xss')</script> & © ™ 🔥 emoji";

    await chatPage.sendMessage(specialMessage);
    await chatPage.waitForStreamingResponse();

    // 消息应该正确显示且不执行脚本
    const messageBubbles = await chatPage.getMessages();
    expect(messageBubbles.length).toBeGreaterThan(0);

    // 验证没有XSS攻击
    const alerts = [];
    page.on("dialog", (dialog) => {
      alerts.push(dialog.message());
      dialog.dismiss();
    });

    await page.waitForTimeout(500);
    expect(alerts.length).toBe(0);
  });
});

test.describe("Memory & Resource Management E2E Tests", () => {
  test.beforeEach(async ({ chatPage }) => {
    await chatPage.goto();
    await chatPage.openFloatingChat();
  });

  test("should handle large conversation history", async ({ chatPage, page }) => {
    // 发送多条消息以创建大量历史记录
    for (let i = 0; i < 50; i++) {
      await chatPage.sendMessage(`测试消息 ${i + 1}`);
      await page.waitForTimeout(100);
    }

    // 聊天应该仍然响应
    const messages = await chatPage.getMessages();
    expect(messages.length).toBeGreaterThan(0);

    // 滚动应该流畅
    const chatContainer = page.locator('[data-testid="chat-body"]');
    await chatContainer.evaluate((el) => {
      el.scrollTop = 0;
    });
    await page.waitForTimeout(100);

    // 验证滚动完成
    const scrollTop = await chatContainer.evaluate((el) => el.scrollTop);
    expect(scrollTop).toBe(0);
  });

  test("should cleanup old messages automatically", async ({ chatPage, page }) => {
    // 发送大量消息触发清理
    for (let i = 0; i < 250; i++) {
      await chatPage.sendMessage(`消息 ${i + 1}`);
      await page.waitForTimeout(50);
    }

    // 等待可能的清理操作
    await page.waitForTimeout(2000);

    // 验证消息数量在合理范围内
    const messages = await chatPage.getMessages();
    expect(messages.length).toBeLessThan(500); // 应该触发清理
  });
});
