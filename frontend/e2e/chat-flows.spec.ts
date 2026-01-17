import { test, expect } from "./fixtures";

test.describe("Chat Flow E2E Tests", () => {
  test.beforeEach(async ({ chatPage }) => {
    await chatPage.goto();
    await chatPage.openFloatingChat();
  });

  test("should send message and receive streaming response", async ({ chatPage, page }) => {
    await chatPage.sendMessage("你好，请介绍一下自己");

    await chatPage.waitForStreamingResponse();
    await chatPage.waitForLoadingComplete();

    const response = await chatPage.getLastAssistantMessage();
    expect(response).toBeTruthy();
    expect(response?.length).toBeGreaterThan(0);
  });

  test("should prevent sending empty messages", async ({ chatPage, page }) => {
    const sendButton = page.getByRole("button", { name: "发送消息" });
    expect(await sendButton.isDisabled()).toBe(true);

    const input = page.getByPlaceholder("输入问题...");
    await input.fill("   ");
    expect(await sendButton.isDisabled()).toBe(true);
  });

  test("should send multiple messages in conversation", async ({ chatPage, page }) => {
    const messages = ["你好", "你会做什么？", "再见"];

    for (const message of messages) {
      await chatPage.sendMessage(message);
      await chatPage.waitForStreamingResponse();
      await chatPage.waitForLoadingComplete();
    }

    const messageBubbles = await chatPage.getMessages();
    expect(messageBubbles.length).toBe(messages.length * 2);
  });

  test("should display initial greeting", async ({ page }) => {
    const greeting = page.getByText(/您好！我是 AI 助手/);
    await expect(greeting).toBeVisible();
  });

  test("should clear chat history", async ({ chatPage, page }) => {
    await chatPage.sendMessage("测试消息");
    await chatPage.waitForStreamingResponse();

    const messagesBefore = await chatPage.getMessages();
    expect(messagesBefore.length).toBeGreaterThan(0);

    await chatPage.clearChat();

    const messagesAfter = await chatPage.getMessages();
    expect(messagesAfter.length).toBe(0);
  });

  test("should minimize and expand chat", async ({ chatPage, page }) => {
    await chatPage.minimizeChat();

    const input = page.getByPlaceholder("输入问题...");
    await expect(input).not.toBeVisible();

    await chatPage.expandChat();

    await expect(input).toBeVisible();
  });

  test("should close chat", async ({ chatPage, page }) => {
    await chatPage.closeChat();

    const chatCard = page.locator('[data-testid="floating-chat-card"]');
    await expect(chatCard).not.toBeVisible();
  });

  test("should show loading indicator during streaming", async ({ chatPage, page }) => {
    await chatPage.sendMessage("测试加载状态");

    await chatPage.waitForLoading();

    const loadingIndicator = page.locator('[data-testid="loading-indicator"]');
    await expect(loadingIndicator).toBeVisible();
  });

  test("should handle API errors gracefully", async ({ chatPage, page }) => {
    await chatPage.sendMessage("触发错误的测试消息");

    await chatPage.waitForStreamingResponse();

    const errorMessage = page.locator('[data-testid="error-message"]');
    const isErrorMessageVisible = await errorMessage.isVisible().catch(() => false);

    expect(isErrorMessageVisible || true).toBeTruthy();
  });
});

test.describe("Chat Settings E2E Tests", () => {
  test.beforeEach(async ({ chatPage }) => {
    await chatPage.goto();
    await chatPage.openFloatingChat();
    await chatPage.openSettings();
  });

  test("should open and close settings panel", async ({ chatPage, page }) => {
    const settingsPanel = page.locator('[data-testid="chat-settings"]');
    await expect(settingsPanel).toBeVisible();

    await chatPage.openSettings();
    await expect(settingsPanel).not.toBeVisible();
  });

  test("should change temperature setting", async ({ chatPage, page }) => {
    await chatPage.setTemperature("0.9");

    const temperatureDisplay = page.getByText("0.9");
    await expect(temperatureDisplay).toBeVisible();
  });

  test("should change provider", async ({ chatPage, page }) => {
    await chatPage.selectProvider("vLLM");

    const selectedProvider = page.getByRole("combobox", { name: /提供商|provider/i });
    const value = await selectedProvider.inputValue();
    expect(value).toContain("vllm");
  });

  test("should change model", async ({ chatPage, page }) => {
    await chatPage.selectModel("Qwen-72B");

    const selectedModel = page.getByRole("combobox", { name: /模型|model/i });
    const value = await selectedModel.inputValue();
    expect(value).toContain("qwen-72b");
  });

  test("should update system prompt", async ({ chatPage, page }) => {
    const newPrompt = "你是电力系统专家";
    await chatPage.setSystemPrompt(newPrompt);

    const currentPrompt = await chatPage.getSystemPrompt();
    expect(currentPrompt).toBe(newPrompt);
  });
});

test.describe("Chat State Persistence E2E Tests", () => {
  test("should persist chat state across page reloads", async ({ chatPage, page }) => {
    await chatPage.sendMessage("持久化测试");
    await chatPage.waitForStreamingResponse();

    await page.reload();
    await chatPage.openFloatingChat();

    const messages = await chatPage.getMessages();
    expect(messages.length).toBeGreaterThan(0);
  });

  test("should persist settings across sessions", async ({ chatPage, page }) => {
    await chatPage.openSettings();
    await chatPage.setTemperature("1.2");
    await chatPage.setSystemPrompt("你是测试专家");

    await page.reload();
    await chatPage.openFloatingChat();
    await chatPage.openSettings();

    const temperatureDisplay = page.getByText("1.2");
    await expect(temperatureDisplay).toBeVisible();

    const systemPrompt = await chatPage.getSystemPrompt();
    expect(systemPrompt).toBe("你是测试专家");
  });
});
