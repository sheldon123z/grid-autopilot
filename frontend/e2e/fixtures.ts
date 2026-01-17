import { test as base, expect, type Page, type BrowserContext } from "@playwright/test";

export type ChatFixtures = {
  chatPage: ChatPage;
  context: BrowserContext;
};

export const test = base.extend<ChatFixtures>({
  chatPage: async ({ page }, use) => {
    const chatPage = new ChatPage(page);
    await use(chatPage);
  },
  context: async ({ context }, use) => {
    await use(context);
  },
});

export { expect };

export class ChatPage {
  constructor(private page: Page) {}

  async goto() {
    await this.page.goto("/");
  }

  async openFloatingChat() {
    const chatButton = this.page.getByRole("button", { name: /聊天|chat/i });
    await chatButton.click();
    await this.page.waitForSelector('[data-testid="floating-chat-card"]', {
      timeout: 5000,
    });
  }

  async sendMessage(message: string) {
    const input = this.page.getByPlaceholder("输入问题...");
    await input.fill(message);
    const sendButton = this.page.getByRole("button", { name: "发送消息" });
    await sendButton.click();
  }

  async waitForStreamingResponse() {
    await this.page.waitForSelector('[data-testid="message-bubble"][data-role="assistant"]', {
      timeout: 10000,
    });
  }

  async getMessages() {
    return await this.page.locator('[data-testid="message-bubble"]').all();
  }

  async openSettings() {
    const settingsButton = this.page.getByRole("button", { name: "设置" });
    await settingsButton.click();
    await this.page.waitForSelector('[data-testid="chat-settings"]', {
      timeout: 5000,
    });
  }

  async setTemperature(value: string) {
    const slider = this.page.getByRole("slider");
    await slider.fill(value);
  }

  async selectProvider(provider: string) {
    const providerSelect = this.page.getByRole("combobox", { name: /提供商|provider/i });
    await providerSelect.click();
    await this.page.getByRole("option", { name: provider }).click();
  }

  async selectModel(model: string) {
    const modelSelect = this.page.getByRole("combobox", { name: /模型|model/i });
    await modelSelect.click();
    await this.page.getByRole("option", { name: model }).click();
  }

  async clearChat() {
    const clearButton = this.page.getByRole("button", { name: "清空对话" });
    await clearButton.click();
    await this.page.waitForSelector('[data-testid="message-bubble"]', {
      state: "detached",
      timeout: 5000,
    });
  }

  async minimizeChat() {
    const minimizeButton = this.page.getByRole("button", { name: "最小化" });
    await minimizeButton.click();
    await this.page.waitForSelector('[placeholder="输入问题..."]', {
      state: "detached",
      timeout: 5000,
    });
  }

  async expandChat() {
    const expandButton = this.page.getByRole("button", { name: "展开" });
    await expandButton.click();
    await this.page.waitForSelector('[placeholder="输入问题..."]', {
      timeout: 5000,
    });
  }

  async closeChat() {
    const closeButton = this.page.getByRole("button", { name: "关闭" });
    await closeButton.click();
    await this.page.waitForSelector('[data-testid="floating-chat-card"]', {
      state: "detached",
      timeout: 5000,
    });
  }

  async getSystemPrompt() {
    const textarea = this.page.getByLabel("系统提示");
    return await textarea.inputValue();
  }

  async setSystemPrompt(text: string) {
    const textarea = this.page.getByLabel("系统提示");
    await textarea.fill(text);
  }

  async clickCardAction(actionName: string) {
    const actionButton = this.page.getByRole("button", { name: actionName });
    await actionButton.click();
  }

  async waitForCardActionComplete() {
    await this.page.waitForSelector('[data-testid="action-success"]', {
      timeout: 5000,
    });
  }

  async getLastAssistantMessage() {
    const messages = await this.page
      .locator('[data-testid="message-bubble"][data-role="assistant"]')
      .all();
    const lastMessage = messages[messages.length - 1];
    return await lastMessage.textContent();
  }

  async waitForLoading() {
    await this.page.waitForSelector('[data-testid="loading-indicator"]', {
      timeout: 5000,
    });
  }

  async waitForLoadingComplete() {
    await this.page.waitForSelector('[data-testid="loading-indicator"]', {
      state: "detached",
      timeout: 10000,
    });
  }
}
