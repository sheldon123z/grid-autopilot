#!/usr/bin/env node

import { runChatBenchmarks } from "../benchmarks/chat-performance.bench.js";

console.log("🚀 Starting Chat Performance Benchmarks\n");
console.log("=".repeat(80));

try {
  await runChatBenchmarks();

  console.log("\n✅ All benchmarks completed successfully");
  process.exit(0);
} catch (error) {
  console.error("\n❌ Benchmark execution failed:", error);
  process.exit(1);
}
