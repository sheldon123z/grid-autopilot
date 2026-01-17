import { test, expect } from "./fixtures";

test.describe("Settings Persistence E2E Tests", () => {
  test.beforeEach(async ({ chatPage }) => {
    await chatPage.goto();
    await chatPage.openFloatingChat();
  });

  test("should persist temperature setting", async ({ chatPage, page }) => {
    await chatPage.openSettings();
    await chatPage.setTemperature("1.5");

    const settingsPanel = page.locator('[data-testid="chat-settings"]');
    await settingsPanel.click();

    await page.reload();
    await chatPage.openFloatingChat();
    await chatPage.openSettings();

    const temperatureDisplay = page.getByText("1.5");
    await expect(temperatureDisplay).toBeVisible();
  });

  test("should persist provider selection", async ({ chatPage, page }) => {
    await chatPage.openSettings();
    await chatPage.selectProvider("Ollama");

    const settingsPanel = page.locator('[data-testid="chat-settings"]');
    await settingsPanel.click();

    await page.reload();
    await chatPage.openFloatingChat();
    await chatPage.openSettings();

    const selectedProvider = page.getByRole("combobox", { name: /提供商|provider/i });
    const value = await selectedProvider.inputValue();
    expect(value).toContain("ollama");
  });

  test("should persist model selection", async ({ chatPage, page }) => {
    await chatPage.openSettings();
    await chatPage.selectModel("DeepSeek R1");

    const settingsPanel = page.locator('[data-testid="chat-settings"]');
    await settingsPanel.click();

    await page.reload();
    await chatPage.openFloatingChat();
    await chatPage.openSettings();

    const selectedModel = page.getByRole("combobox", { name: /模型|model/i });
    const value = await selectedModel.inputValue();
    expect(value).toContain("deepseek-r1");
  });

  test("should persist system prompt", async ({ chatPage, page }) => {
    const customPrompt = "你是专业的电力系统分析专家，擅长故障诊断和优化建议。";

    await chatPage.openSettings();
    await chatPage.setSystemPrompt(customPrompt);

    const settingsPanel = page.locator('[data-testid="chat-settings"]');
    await settingsPanel.click();

    await page.reload();
    await chatPage.openFloatingChat();
    await chatPage.openSettings();

    const currentPrompt = await chatPage.getSystemPrompt();
    expect(currentPrompt).toBe(customPrompt);
  });

  test("should persist max tokens setting", async ({ chatPage, page }) => {
    await chatPage.openSettings();

    const maxTokensInput = page.getByLabel("最大Token数");
    await maxTokensInput.fill("8192");

    const settingsPanel = page.locator('[data-testid="chat-settings"]');
    await settingsPanel.click();

    await page.reload();
    await chatPage.openFloatingChat();
    await chatPage.openSettings();

    await expect(maxTokensInput).toHaveValue("8192");
  });

  test("should persist all settings together", async ({ chatPage, page }) => {
    const settings = {
      temperature: "1.2",
      provider: "vLLM",
      model: "Qwen-72B",
      systemPrompt: "你是电力系统专家",
      maxTokens: "4096",
    };

    await chatPage.openSettings();
    await chatPage.setTemperature(settings.temperature);
    await chatPage.selectProvider(settings.provider);
    await chatPage.selectModel(settings.model);
    await chatPage.setSystemPrompt(settings.systemPrompt);

    const maxTokensInput = page.getByLabel("最大Token数");
    await maxTokensInput.fill(settings.maxTokens);

    const settingsPanel = page.locator('[data-testid="chat-settings"]');
    await settingsPanel.click();

    await page.reload();
    await chatPage.openFloatingChat();
    await chatPage.openSettings();

    await expect(page.getByText(settings.temperature)).toBeVisible();

    const selectedProvider = page.getByRole("combobox", { name: /提供商|provider/i });
    const providerValue = await selectedProvider.inputValue();
    expect(providerValue).toContain("vllm");

    const selectedModel = page.getByRole("combobox", { name: /模型|model/i });
    const modelValue = await selectedModel.inputValue();
    expect(modelValue).toContain("qwen-72b");

    const currentPrompt = await chatPage.getSystemPrompt();
    expect(currentPrompt).toBe(settings.systemPrompt);

    await expect(maxTokensInput).toHaveValue(settings.maxTokens);
  });

  test("should reset settings to defaults", async ({ chatPage, page }) => {
    await chatPage.openSettings();
    await chatPage.setTemperature("2.0");
    await chatPage.setSystemPrompt("自定义提示词");

    const resetButton = page.getByRole("button", { name: "重置" });
    await resetButton.click();

    const temperatureDisplay = page.getByText("0.7");
    await expect(temperatureDisplay).toBeVisible();

    const currentPrompt = await chatPage.getSystemPrompt();
    expect(currentPrompt).not.toBe("自定义提示词");
  });

  test("should persist settings across different browser sessions", async ({
    chatPage,
    page,
  }) => {
    await chatPage.openSettings();
    await chatPage.setTemperature("1.8");
    await chatPage.setSystemPrompt("跨会话测试");

    await page.close();

    const newContext = await page.context().browser()?.newContext();
    const newPage = await newContext?.newPage();

    if (!newPage) throw new Error("Failed to create new page");

    await newPage.goto("/");
    await newPage.waitForTimeout(1000);

    const newChatPage = new (chatPage.constructor as any)(newPage);
    await newChatPage.openFloatingChat();
    await newChatPage.openSettings();

    await expect(newPage.getByText("1.8")).toBeVisible();

    const currentPrompt = await newChatPage.getSystemPrompt();
    expect(currentPrompt).toBe("跨会话测试");

    await newContext?.close();
  });

  test("should validate temperature range", async ({ chatPage, page }) => {
    await chatPage.openSettings();

    const slider = page.getByRole("slider");
    await slider.fill("3.0");

    const errorMessage = page.locator('[data-testid="temperature-error"]');
    await expect(errorMessage).toBeVisible();
  });

  test("should validate max tokens input", async ({ chatPage, page }) => {
    await chatPage.openSettings();

    const maxTokensInput = page.getByLabel("最大Token数");
    await maxTokensInput.fill("999999");

    const errorMessage = page.locator('[data-testid="max-tokens-error"]');
    await expect(errorMessage).toBeVisible();
  });
});
