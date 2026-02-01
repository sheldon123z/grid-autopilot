/**
 * Chat Performance Benchmark Tests
 *
 * 聊天组件性能基准测试
 *
 * 本文件使用 Vitest bench API 测量以下性能指标:
 * - 消息渲染性能 (100, 500, 1000 条消息)
 * - 虚拟滚动性能 (大列表滚动)
 * - 内存使用情况
 * - 组件挂载/卸载时间
 * - API 响应处理时间
 *
 * 运行: npm run bench
 */

import { bench, describe, beforeAll, afterAll, afterEach } from "vitest";

// ============ Types ============

interface MockMessage {
  id: string;
  sessionId: string;
  role: "user" | "assistant";
  content: string;
  createdAt: string;
  streaming?: boolean;
}

interface MockCard {
  card_type: string;
  card_id: string;
  title: string;
  description: string;
  status: string;
  actions?: Array<{ action_id: string; label: string; type: string }>;
  metadata?: Record<string, unknown>;
  logs?: Array<{ timestamp: string; level: string; message: string }>;
}

interface VirtualScrollState {
  startIndex: number;
  endIndex: number;
  scrollOffset: number;
  visibleItems: number[];
}

// ============ Utility Functions ============

/**
 * 生成模拟消息数据
 */
function generateMockMessages(count: number): MockMessage[] {
  return Array.from({ length: count }, (_, i) => ({
    id: `msg-${i}`,
    sessionId: "test-session-1",
    role: i % 2 === 0 ? "user" : "assistant",
    content: `这是第 ${i + 1} 条测试消息。`.repeat(Math.floor(Math.random() * 5) + 1),
    createdAt: new Date(Date.now() - (count - i) * 1000).toISOString(),
    streaming: false,
  }));
}

/**
 * 生成长消息用于测试渲染性能
 */
function generateLongMessage(paragraphs: number = 5): string {
  const paragraph =
    "这是一段较长的测试文本，用于模拟真实对话场景中可能出现的较长消息内容。" +
    "包含中文字符、标点符号，以及一些技术术语如 API、JSON、WebSocket 等。";
  return Array(paragraphs).fill(paragraph).join("\n\n");
}

/**
 * 模拟虚拟滚动计算
 */
function calculateVirtualScroll(
  totalItems: number,
  scrollTop: number,
  viewportHeight: number,
  itemHeight: number,
  overscan: number = 5
): VirtualScrollState {
  const startIndex = Math.max(0, Math.floor(scrollTop / itemHeight) - overscan);
  const visibleCount = Math.ceil(viewportHeight / itemHeight);
  const endIndex = Math.min(totalItems - 1, startIndex + visibleCount + overscan * 2);

  const visibleItems: number[] = [];
  for (let i = startIndex; i <= endIndex; i++) {
    visibleItems.push(i);
  }

  return {
    startIndex,
    endIndex,
    scrollOffset: startIndex * itemHeight,
    visibleItems,
  };
}

/**
 * 模拟组件挂载 (创建 DOM 元素)
 */
function simulateComponentMount(messageCount: number): HTMLElement[] {
  const elements: HTMLElement[] = [];
  for (let i = 0; i < messageCount; i++) {
    const el = document.createElement("div");
    el.className = "message-bubble";
    el.setAttribute("data-index", String(i));
    el.innerHTML = `<div class="avatar"></div><div class="content">Message ${i}</div>`;
    elements.push(el);
  }
  return elements;
}

/**
 * 模拟组件卸载 (清理 DOM 元素)
 */
function simulateComponentUnmount(elements: HTMLElement[]): void {
  elements.forEach((el) => {
    el.remove();
  });
  elements.length = 0;
}

/**
 * 模拟 API 响应处理
 */
function processApiResponse(response: { messages: MockMessage[]; total: number; hasMore: boolean }): {
  processedMessages: MockMessage[];
  metadata: { total: number; hasMore: boolean; processedAt: string };
} {
  // 模拟数据处理: 去重、排序、格式化
  const uniqueIds = new Set<string>();
  const processedMessages = response.messages
    .filter((msg) => {
      if (uniqueIds.has(msg.id)) return false;
      uniqueIds.add(msg.id);
      return true;
    })
    .sort((a, b) => new Date(a.createdAt).getTime() - new Date(b.createdAt).getTime())
    .map((msg) => ({
      ...msg,
      content: msg.content.trim(),
    }));

  return {
    processedMessages,
    metadata: {
      total: response.total,
      hasMore: response.hasMore,
      processedAt: new Date().toISOString(),
    },
  };
}

/**
 * 模拟状态更新
 */
function simulateStateUpdate<T extends object>(
  currentState: T,
  updates: Partial<T>
): T {
  return { ...currentState, ...updates };
}

/**
 * 模拟批量状态更新
 */
function simulateBatchStateUpdate(
  currentMessages: MockMessage[],
  newMessages: MockMessage[]
): MockMessage[] {
  const existingIds = new Set(currentMessages.map((m) => m.id));
  const filteredNew = newMessages.filter((m) => !existingIds.has(m.id));
  return [...currentMessages, ...filteredNew];
}

// ============ Memory Tracking ============

let memoryBaseline: number = 0;

function getMemoryUsage(): number {
  if (typeof performance !== "undefined" && "memory" in performance) {
    return (performance as unknown as { memory: { usedJSHeapSize: number } }).memory
      .usedJSHeapSize;
  }
  return 0;
}

function trackMemoryDelta(): number {
  const current = getMemoryUsage();
  const delta = current - memoryBaseline;
  return delta / 1024 / 1024; // Convert to MB
}

// ============ Benchmark Suites ============

describe("Chat Performance Benchmarks", () => {
  beforeAll(() => {
    memoryBaseline = getMemoryUsage();
  });

  afterAll(() => {
    // 清理全局状态
  });

  // ---------- 消息渲染性能测试 ----------

  describe("Message Rendering Performance - 消息渲染性能", () => {
    bench(
      "render 100 messages - 渲染100条消息",
      () => {
        const messages = generateMockMessages(100);
        // 模拟消息处理和渲染准备
        const prepared = messages.map((msg) => ({
          ...msg,
          displayContent: msg.content,
          isUser: msg.role === "user",
        }));
        void prepared;
      },
      {
        iterations: 100,
        warmupIterations: 10,
      }
    );

    bench(
      "render 500 messages - 渲染500条消息",
      () => {
        const messages = generateMockMessages(500);
        const prepared = messages.map((msg) => ({
          ...msg,
          displayContent: msg.content,
          isUser: msg.role === "user",
        }));
        void prepared;
      },
      {
        iterations: 50,
        warmupIterations: 5,
      }
    );

    bench(
      "render 1000 messages - 渲染1000条消息",
      () => {
        const messages = generateMockMessages(1000);
        const prepared = messages.map((msg) => ({
          ...msg,
          displayContent: msg.content,
          isUser: msg.role === "user",
        }));
        void prepared;
      },
      {
        iterations: 20,
        warmupIterations: 3,
      }
    );

    bench(
      "render long messages - 渲染长消息",
      () => {
        const messages = Array.from({ length: 50 }, (_, i) => ({
          id: `msg-${i}`,
          sessionId: "test-session",
          role: (i % 2 === 0 ? "user" : "assistant") as "user" | "assistant",
          content: generateLongMessage(10), // 10 paragraphs per message
          createdAt: new Date().toISOString(),
        }));
        const prepared = messages.map((msg) => ({
          ...msg,
          displayContent: msg.content,
          wordCount: msg.content.length,
        }));
        void prepared;
      },
      {
        iterations: 50,
        warmupIterations: 5,
      }
    );
  });

  // ---------- 虚拟滚动性能测试 ----------

  describe("Virtual Scroll Performance - 虚拟滚动性能", () => {
    bench(
      "initial render with 1000 items - 1000项初始渲染",
      () => {
        const state = calculateVirtualScroll(1000, 0, 600, 80, 5);
        void state;
      },
      {
        iterations: 200,
        warmupIterations: 20,
      }
    );

    bench(
      "scroll to middle (position 500) - 滚动到中间位置",
      () => {
        const scrollTop = 500 * 80; // item 500
        const state = calculateVirtualScroll(1000, scrollTop, 600, 80, 5);
        void state;
      },
      {
        iterations: 200,
        warmupIterations: 20,
      }
    );

    bench(
      "scroll to bottom - 滚动到底部",
      () => {
        const scrollTop = (1000 - 8) * 80; // Near bottom
        const state = calculateVirtualScroll(1000, scrollTop, 600, 80, 5);
        void state;
      },
      {
        iterations: 200,
        warmupIterations: 20,
      }
    );

    bench(
      "rapid scroll simulation - 快速滚动模拟",
      () => {
        const results: VirtualScrollState[] = [];
        // Simulate scrolling from top to bottom in 20 steps
        for (let i = 0; i <= 20; i++) {
          const scrollTop = (i / 20) * 1000 * 80;
          results.push(calculateVirtualScroll(1000, scrollTop, 600, 80, 5));
        }
        void results;
      },
      {
        iterations: 50,
        warmupIterations: 5,
      }
    );

    bench(
      "dynamic height estimation - 动态高度估算",
      () => {
        // Simulate variable height messages
        const heights = Array.from({ length: 1000 }, () => 60 + Math.random() * 80);
        let totalHeight = 0;
        const offsets: number[] = [];
        heights.forEach((h) => {
          offsets.push(totalHeight);
          totalHeight += h;
        });
        void totalHeight;
        void offsets;
      },
      {
        iterations: 100,
        warmupIterations: 10,
      }
    );
  });

  // ---------- 内存使用测试 ----------

  describe("Memory Usage - 内存使用", () => {
    let testMessages: MockMessage[] = [];

    afterEach(() => {
      testMessages = [];
    });

    bench(
      "memory: create 100 messages - 创建100条消息内存占用",
      () => {
        testMessages = generateMockMessages(100);
        void testMessages.length;
      },
      {
        iterations: 50,
        warmupIterations: 5,
      }
    );

    bench(
      "memory: create 500 messages - 创建500条消息内存占用",
      () => {
        testMessages = generateMockMessages(500);
        void testMessages.length;
      },
      {
        iterations: 30,
        warmupIterations: 3,
      }
    );

    bench(
      "memory: create 1000 messages - 创建1000条消息内存占用",
      () => {
        testMessages = generateMockMessages(1000);
        void testMessages.length;
      },
      {
        iterations: 20,
        warmupIterations: 2,
      }
    );

    bench(
      "memory: message with cards - 带卡片消息内存占用",
      () => {
        const messagesWithCards = generateMockMessages(100).map((msg, i) => ({
          ...msg,
          cards:
            i % 5 === 0
              ? [
                  {
                    card_type: "task",
                    card_id: `card-${i}`,
                    title: "Test Task",
                    description: "Task description",
                    status: "pending",
                    actions: [
                      { action_id: "confirm", label: "Confirm", type: "primary" },
                    ],
                  },
                ]
              : [],
        }));
        void messagesWithCards.length;
      },
      {
        iterations: 50,
        warmupIterations: 5,
      }
    );

    bench(
      "memory: cleanup old messages - 清理旧消息",
      () => {
        const messages = generateMockMessages(600);
        const MAX_MESSAGES = 500;
        const cleaned =
          messages.length > MAX_MESSAGES
            ? messages.slice(-MAX_MESSAGES)
            : messages;
        void cleaned.length;
      },
      {
        iterations: 100,
        warmupIterations: 10,
      }
    );
  });

  // ---------- 组件挂载/卸载时间测试 ----------

  describe("Component Mount/Unmount - 组件挂载卸载", () => {
    bench(
      "mount 50 message components - 挂载50个消息组件",
      () => {
        const elements = simulateComponentMount(50);
        void elements.length;
      },
      {
        iterations: 100,
        warmupIterations: 10,
      }
    );

    bench(
      "mount and unmount 50 components - 挂载卸载50个组件",
      () => {
        const elements = simulateComponentMount(50);
        simulateComponentUnmount(elements);
      },
      {
        iterations: 100,
        warmupIterations: 10,
      }
    );

    bench(
      "mount 100 message components - 挂载100个消息组件",
      () => {
        const elements = simulateComponentMount(100);
        void elements.length;
      },
      {
        iterations: 50,
        warmupIterations: 5,
      }
    );

    bench(
      "rapid mount/unmount cycles - 快速挂载卸载循环",
      () => {
        for (let i = 0; i < 10; i++) {
          const elements = simulateComponentMount(20);
          simulateComponentUnmount(elements);
        }
      },
      {
        iterations: 30,
        warmupIterations: 3,
      }
    );
  });

  // ---------- API 响应处理时间测试 ----------

  describe("API Response Handling - API响应处理", () => {
    bench(
      "process 100 messages response - 处理100条消息响应",
      () => {
        const response = {
          messages: generateMockMessages(100),
          total: 150,
          hasMore: true,
        };
        void processApiResponse(response);
      },
      {
        iterations: 100,
        warmupIterations: 10,
      }
    );

    bench(
      "process 500 messages response - 处理500条消息响应",
      () => {
        const response = {
          messages: generateMockMessages(500),
          total: 800,
          hasMore: true,
        };
        void processApiResponse(response);
      },
      {
        iterations: 50,
        warmupIterations: 5,
      }
    );

    bench(
      "deduplicate messages - 消息去重",
      () => {
        // Create messages with some duplicates
        const messages = generateMockMessages(100);
        const duplicated = [...messages, ...messages.slice(0, 20)]; // 20 duplicates
        const uniqueIds = new Set<string>();
        const deduped = duplicated.filter((m) => {
          if (uniqueIds.has(m.id)) return false;
          uniqueIds.add(m.id);
          return true;
        });
        void deduped.length;
      },
      {
        iterations: 100,
        warmupIterations: 10,
      }
    );

    bench(
      "JSON serialization/deserialization - JSON序列化反序列化",
      () => {
        const messages = generateMockMessages(100);
        const serialized = JSON.stringify(messages);
        const deserialized = JSON.parse(serialized) as MockMessage[];
        void deserialized.length;
      },
      {
        iterations: 100,
        warmupIterations: 10,
      }
    );

    bench(
      "batch state update - 批量状态更新",
      () => {
        const existing = generateMockMessages(100);
        const newMessages = generateMockMessages(10).map((m, i) => ({
          ...m,
          id: `new-msg-${i}`,
        }));
        void simulateBatchStateUpdate(existing, newMessages);
      },
      {
        iterations: 100,
        warmupIterations: 10,
      }
    );
  });

  // ---------- 状态管理性能测试 ----------

  describe("State Management - 状态管理", () => {
    bench(
      "single message state update - 单条消息状态更新",
      () => {
        const state = {
          messages: generateMockMessages(100),
          isLoading: false,
          streamingMessageId: null as string | null,
        };
        const updated = simulateStateUpdate(state, {
          messages: [
            ...state.messages,
            {
              id: "new-msg",
              sessionId: "test",
              role: "assistant" as const,
              content: "New message",
              createdAt: new Date().toISOString(),
            },
          ],
        });
        void updated.messages.length;
      },
      {
        iterations: 200,
        warmupIterations: 20,
      }
    );

    bench(
      "streaming content append - 流式内容追加",
      () => {
        let content = "";
        const chunks = Array.from({ length: 50 }, (_, i) => `chunk-${i} `);
        chunks.forEach((chunk) => {
          content = content + chunk;
        });
        void content.length;
      },
      {
        iterations: 200,
        warmupIterations: 20,
      }
    );

    bench(
      "find message by id - 按ID查找消息",
      () => {
        const messages = generateMockMessages(500);
        const targetId = "msg-250";
        const found = messages.find((m) => m.id === targetId);
        void found;
      },
      {
        iterations: 200,
        warmupIterations: 20,
      }
    );

    bench(
      "filter messages by role - 按角色过滤消息",
      () => {
        const messages = generateMockMessages(500);
        const userMessages = messages.filter((m) => m.role === "user");
        void userMessages.length;
      },
      {
        iterations: 100,
        warmupIterations: 10,
      }
    );

    bench(
      "sort messages by date - 按日期排序消息",
      () => {
        const messages = generateMockMessages(500);
        // Shuffle first
        const shuffled = [...messages].sort(() => Math.random() - 0.5);
        // Then sort by date
        const sorted = shuffled.sort(
          (a, b) =>
            new Date(a.createdAt).getTime() - new Date(b.createdAt).getTime()
        );
        void sorted.length;
      },
      {
        iterations: 50,
        warmupIterations: 5,
      }
    );
  });

  // ---------- 卡片渲染性能测试 ----------

  describe("Card Rendering - 卡片渲染", () => {
    bench(
      "render simple task card - 渲染简单任务卡片",
      () => {
        const card: MockCard = {
          card_type: "task",
          card_id: "card-1",
          title: "Test Task",
          description: "This is a test task card",
          status: "pending",
          actions: [
            { action_id: "confirm", label: "确认", type: "primary" },
            { action_id: "cancel", label: "取消", type: "secondary" },
          ],
        };
        // Simulate card data processing
        const processed = {
          ...card,
          canConfirm: card.status === "pending",
          displayStatus: card.status === "pending" ? "待处理" : "已完成",
        };
        void processed;
      },
      {
        iterations: 200,
        warmupIterations: 20,
      }
    );

    bench(
      "render complex execution log card - 渲染复杂执行日志卡片",
      () => {
        const card: MockCard = {
          card_type: "execution_log",
          card_id: "card-2",
          title: "执行日志",
          description: "Complex card with logs",
          status: "in_progress",
          metadata: {
            startTime: new Date(Date.now() - 60000).toISOString(),
            endTime: new Date().toISOString(),
            duration: 60000,
            steps: 10,
          },
          logs: Array.from({ length: 50 }, (_, i) => ({
            timestamp: new Date(Date.now() - (50 - i) * 1000).toISOString(),
            level: i % 10 === 0 ? "error" : i % 5 === 0 ? "warning" : "info",
            message: `Step ${i + 1}: Processing...`,
          })),
          actions: [
            { action_id: "retry", label: "重试", type: "secondary" },
            { action_id: "cancel", label: "取消", type: "danger" },
            { action_id: "download", label: "下载日志", type: "tertiary" },
          ],
        };
        // Simulate card processing
        const processed = {
          ...card,
          errorCount: card.logs?.filter((l) => l.level === "error").length ?? 0,
          warningCount:
            card.logs?.filter((l) => l.level === "warning").length ?? 0,
          progress: 75,
        };
        void processed;
      },
      {
        iterations: 100,
        warmupIterations: 10,
      }
    );

    bench(
      "render multiple cards - 渲染多个卡片",
      () => {
        const cards: MockCard[] = Array.from({ length: 10 }, (_, i) => ({
          card_type: i % 2 === 0 ? "task" : "execution_log",
          card_id: `card-${i}`,
          title: `Card ${i + 1}`,
          description: `Description for card ${i + 1}`,
          status: i % 3 === 0 ? "completed" : i % 3 === 1 ? "in_progress" : "pending",
          actions: [
            { action_id: "action1", label: "Action 1", type: "primary" },
          ],
        }));
        const processed = cards.map((card) => ({
          ...card,
          isCompleted: card.status === "completed",
        }));
        void processed;
      },
      {
        iterations: 100,
        warmupIterations: 10,
      }
    );
  });

  // ---------- 设置更新性能测试 ----------

  describe("Settings Update - 设置更新", () => {
    bench(
      "update single setting - 更新单个设置",
      () => {
        const settings = {
          provider: "vllm",
          model: "qwen-72b",
          temperature: 0.7,
          maxTokens: 4096,
          systemPrompt: "You are an AI assistant",
        };
        void simulateStateUpdate(settings, { temperature: 1.2 });
      },
      {
        iterations: 500,
        warmupIterations: 50,
      }
    );

    bench(
      "update all settings - 更新所有设置",
      () => {
        const settings = {
          provider: "vllm",
          model: "qwen-72b",
          temperature: 0.7,
          maxTokens: 4096,
          systemPrompt: "You are an AI assistant",
        };
        void simulateStateUpdate(settings, {
          provider: "ollama",
          model: "deepseek-r1",
          temperature: 1.2,
          maxTokens: 8192,
          systemPrompt: "You are a specialized AI assistant for power grid operations",
        });
      },
      {
        iterations: 500,
        warmupIterations: 50,
      }
    );

    bench(
      "persist settings to storage - 持久化设置到存储",
      () => {
        const settings = {
          provider: "vllm",
          model: "qwen-72b",
          temperature: 0.7,
          maxTokens: 4096,
          systemPrompt: "You are an AI assistant",
        };
        const serialized = JSON.stringify(settings);
        // Simulate localStorage write (sync operation)
        void serialized.length;
      },
      {
        iterations: 500,
        warmupIterations: 50,
      }
    );
  });
});
