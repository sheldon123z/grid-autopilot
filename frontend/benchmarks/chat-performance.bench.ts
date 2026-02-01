import { BenchmarkRunner } from "../scripts/benchmark.js";

export async function runChatBenchmarks() {
  const runner = new BenchmarkRunner();
  const reports = [];

  reports.push(
    await runner.benchmark("Message List Rendering - 100 items", async () => {
      const messages = Array.from({ length: 100 }, (_, i) => ({
        id: `msg-${i}`,
        role: i % 2 === 0 ? "user" : "assistant",
        content: `Message ${i}`.repeat(10),
        timestamp: new Date().toISOString(),
      }));

      return messages;
    })
  );

  reports.push(
    await runner.benchmark("Message List Rendering - 500 items", async () => {
      const messages = Array.from({ length: 500 }, (_, i) => ({
        id: `msg-${i}`,
        role: i % 2 === 0 ? "user" : "assistant",
        content: `Message ${i}`.repeat(10),
        timestamp: new Date().toISOString(),
      }));

      return messages;
    })
  );

  reports.push(
    await runner.benchmark("Message List Rendering - 1000 items", async () => {
      const messages = Array.from({ length: 1000 }, (_, i) => ({
        id: `msg-${i}`,
        role: i % 2 === 0 ? "user" : "assistant",
        content: `Message ${i}`.repeat(10),
        timestamp: new Date().toISOString(),
      }));

      return messages;
    })
  );

  reports.push(
    await runner.benchmark("Virtual Scroll - Initial Render 100 items", async () => {
      const startIndex = 0;
      const endIndex = 50;
      const itemHeight = 80;

      const virtualItems = Array.from({ length: endIndex - startIndex }, (_, i) => ({
        index: startIndex + i,
        offset: (startIndex + i) * itemHeight,
        data: {
          id: `msg-${startIndex + i}`,
          role: (startIndex + i) % 2 === 0 ? "user" : "assistant",
          content: `Message ${startIndex + i}`.repeat(10),
        },
      }));

      return virtualItems;
    })
  );

  reports.push(
    await runner.benchmark("Virtual Scroll - Scroll to Position 50", async () => {
      const scrollTop = 50 * 80;
      const viewportHeight = 600;
      const startIndex = Math.floor(scrollTop / 80);
      const endIndex = Math.min(startIndex + Math.ceil(viewportHeight / 80), 1000);

      const virtualItems = Array.from({ length: endIndex - startIndex }, (_, i) => ({
        index: startIndex + i,
        offset: (startIndex + i) * 80,
        data: {
          id: `msg-${startIndex + i}`,
          role: (startIndex + i) % 2 === 0 ? "user" : "assistant",
          content: `Message ${startIndex + i}`.repeat(10),
        },
      }));

      return virtualItems;
    })
  );

  reports.push(
    await runner.benchmark("Virtual Scroll - Scroll to Position 500", async () => {
      const scrollTop = 500 * 80;
      const viewportHeight = 600;
      const startIndex = Math.floor(scrollTop / 80);
      const endIndex = Math.min(startIndex + Math.ceil(viewportHeight / 80), 1000);

      const virtualItems = Array.from({ length: endIndex - startIndex }, (_, i) => ({
        index: startIndex + i,
        offset: (startIndex + i) * 80,
        data: {
          id: `msg-${startIndex + i}`,
          role: (startIndex + i) % 2 === 0 ? "user" : "assistant",
          content: `Message ${startIndex + i}`.repeat(10),
        },
      }));

      return virtualItems;
    })
  );

  reports.push(
    await runner.benchmark("State Update - Single Message", async () => {
      const messages = [{ id: "msg-1", role: "user", content: "Test", timestamp: new Date().toISOString() }];
      const newMessages = [...messages, { id: "msg-2", role: "assistant", content: "Response", timestamp: new Date().toISOString() }];

      return newMessages;
    })
  );

  reports.push(
    await runner.benchmark("State Update - Batch 10 Messages", async () => {
      const baseMessages = Array.from({ length: 100 }, (_, i) => ({
        id: `msg-${i}`,
        role: i % 2 === 0 ? "user" : "assistant",
        content: `Message ${i}`,
        timestamp: new Date().toISOString(),
      }));

      const newMessages = [
        ...baseMessages,
        ...Array.from({ length: 10 }, (_, i) => ({
          id: `msg-${100 + i}`,
          role: (100 + i) % 2 === 0 ? "user" : "assistant",
          content: `New Message ${i}`,
          timestamp: new Date().toISOString(),
        })),
      ];

      return newMessages;
    })
  );

  reports.push(
    await runner.benchmark("Card Rendering - Simple Card", async () => {
      const card = {
        card_type: "task",
        card_id: "card-1",
        title: "Test Task",
        description: "This is a test card",
        status: "pending",
        actions: [{ action_id: "confirm", label: "Confirm", type: "primary" }],
      };

      return card;
    })
  );

  reports.push(
    await runner.benchmark("Card Rendering - Complex Card", async () => {
      const card = {
        card_type: "execution_log",
        card_id: "card-2",
        title: "Execution Log",
        description: "Complex card with multiple sections",
        status: "in_progress",
        metadata: {
          startTime: new Date().toISOString(),
          endTime: new Date().toISOString(),
          duration: 15000,
          steps: 10,
        },
        logs: Array.from({ length: 50 }, (_, i) => ({
          timestamp: new Date().toISOString(),
          level: "info",
          message: `Log message ${i}`,
        })),
        actions: [
          { action_id: "retry", label: "Retry", type: "secondary" },
          { action_id: "cancel", label: "Cancel", type: "danger" },
          { action_id: "download", label: "Download Logs", type: "tertiary" },
        ],
      };

      return card;
    })
  );

  reports.push(
    await runner.benchmark("Settings Update - Temperature", async () => {
      const settings = { temperature: 0.7 };
      const newSettings = { ...settings, temperature: 1.2 };

      return newSettings;
    })
  );

  reports.push(
    await runner.benchmark("Settings Update - All Settings", async () => {
      const settings = {
        provider: "vllm",
        model: "qwen-72b",
        temperature: 0.7,
        maxTokens: 4096,
        systemPrompt: "You are an AI assistant",
      };

      const newSettings = {
        ...settings,
        provider: "ollama",
        model: "deepseek-r1",
        temperature: 1.2,
        maxTokens: 8192,
        systemPrompt: "You are a specialized AI assistant",
      };

      return newSettings;
    })
  );

  reports.push(
    await runner.benchmark("JSON Serialization - 100 Messages", async () => {
      const messages = Array.from({ length: 100 }, (_, i) => ({
        id: `msg-${i}`,
        role: i % 2 === 0 ? "user" : "assistant",
        content: `Message ${i}`.repeat(50),
        timestamp: new Date().toISOString(),
        cards: [],
      }));

      const serialized = JSON.stringify(messages);
      const deserialized = JSON.parse(serialized);

      return deserialized;
    })
  );

  runner.printReport(reports);

  if (process.argv.includes("--save-baseline")) {
    runner.saveBaseline("1.0.0");
  }

  return reports;
}
