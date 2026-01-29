import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";
import * as path from "path";

export default defineConfig({
  plugins: [react()],
  resolve: {
    alias: {
      "@": path.resolve(__dirname, "./src"),
    },
  },
  test: {
    environment: "jsdom",
    globals: true,
    setupFiles: ["./src/__tests__/setup.ts"],
    include: ["src/**/*.{test,spec}.{ts,tsx}"],
    // Exclude benchmark files from regular test runs
    exclude: ["src/**/*.bench.{ts,tsx}", "node_modules/**"],
    coverage: {
      provider: "v8",
      reporter: ["text", "json", "html", "lcov"],
      include: ["src/**/*.{ts,tsx}"],
      exclude: [
        "src/__tests__/**",
        "src/types/**",
        "src/main.tsx",
        "**/*.d.ts",
        "**/*.config.*",
        "**/mockData/**",
      ],
      // Coverage thresholds for quality gate
      thresholds: {
        lines: 80,
        functions: 80,
        branches: 75,
        statements: 80,
      },
    },
    mockReset: true,
    // Performance settings
    poolOptions: {
      threads: {
        singleThread: false,
      },
    },
    // Fail fast on first test failure in CI
    bail: process.env.CI ? 1 : 0,
  },
  // Benchmark configuration
  // Run with: npx vitest bench
  // Or: npm run bench
});
