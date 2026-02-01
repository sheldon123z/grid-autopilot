/**
 * Vitest Benchmark Configuration
 *
 * 性能基准测试配置
 *
 * 运行命令:
 * - npm run bench          : 运行所有基准测试
 * - npm run bench:ui       : 在浏览器中查看结果
 * - npm run bench:json     : 输出 JSON 格式结果
 */

import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

export default defineConfig({
  plugins: [react()],
  test: {
    environment: "jsdom",
    globals: true,
    setupFiles: ["./src/__tests__/setup.ts"],
    // Only include benchmark files from src directory
    include: ["src/**/*.bench.{ts,tsx}"],
    // Exclude old benchmarks directory
    exclude: ["benchmarks/**", "node_modules/**"],
    // Benchmark specific settings
    benchmark: {
      // Output reporters
      reporters: ["default"],
      // Output file for CI integration
      outputFile: {
        json: "./benchmark-results.json",
      },
    },
  },
});
