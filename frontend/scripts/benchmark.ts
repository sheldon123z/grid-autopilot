#!/usr/bin/env node

import { performance } from "perf_hooks";
import { readFileSync, writeFileSync, existsSync } from "fs";
import { join } from "path";

interface BenchmarkResult {
  name: string;
  duration: number;
  memory: number;
  timestamp: number;
}

interface BenchmarkBaseline {
  version: string;
  timestamp: number;
  results: BenchmarkResult[];
}

interface BenchmarkReport {
  name: string;
  iterations: number;
  mean: number;
  min: number;
  max: number;
  median: number;
  p95: number;
  p99: number;
  memoryMean: number;
}

class BenchmarkRunner {
  private results: Map<string, number[]> = new Map();
  private memoryResults: Map<string, number[]> = new Map();
  private baselinePath: string;

  constructor() {
    this.baselinePath = join(process.cwd(), ".benchmark-baseline.json");
  }

  async benchmark(name: string, fn: () => Promise<void> | void, iterations = 10) {
    console.log(`\n🏃 Running benchmark: ${name}`);

    const durations: number[] = [];
    const memoryUsages: number[] = [];

    for (let i = 0; i < iterations; i++) {
      const memBefore = process.memoryUsage().heapUsed;
      const start = performance.now();

      await fn();

      const end = performance.now();
      const memAfter = process.memoryUsage().heapUsed;

      const duration = end - start;
      const memoryDelta = (memAfter - memBefore) / 1024 / 1024;

      durations.push(duration);
      memoryUsages.push(memoryDelta);

      console.log(`  Iteration ${i + 1}: ${duration.toFixed(2)}ms, ${memoryDelta.toFixed(2)}MB`);
    }

    this.results.set(name, durations);
    this.memoryResults.set(name, memoryUsages);

    return this.calculateReport(name, durations, memoryUsages);
  }

  private calculateReport(name: string, durations: number[], memoryUsages: number[]): BenchmarkReport {
    const sorted = [...durations].sort((a, b) => a - b);
    const mean = durations.reduce((a, b) => a + b, 0) / durations.length;
    const min = sorted[0];
    const max = sorted[sorted.length - 1];
    const median = sorted[Math.floor(sorted.length / 2)];
    const p95 = sorted[Math.floor(sorted.length * 0.95)];
    const p99 = sorted[Math.floor(sorted.length * 0.99)];
    const memoryMean = memoryUsages.reduce((a, b) => a + b, 0) / memoryUsages.length;

    return {
      name,
      iterations: durations.length,
      mean,
      min,
      max,
      median,
      p95,
      p99,
      memoryMean,
    };
  }

  compareWithBaseline(report: BenchmarkReport) {
    if (!existsSync(this.baselinePath)) {
      console.log("\n⚠️  No baseline found. Create baseline with --save-baseline");
      return null;
    }

    const baseline: BenchmarkBaseline = JSON.parse(readFileSync(this.baselinePath, "utf-8"));
    const baselineResult = baseline.results.find((r) => r.name === report.name);

    if (!baselineResult) {
      console.log(`\n⚠️  No baseline found for ${report.name}`);
      return null;
    }

    const diff = report.mean - baselineResult.duration;
    const diffPercent = (diff / baselineResult.duration) * 100;

    const status = diffPercent > 10 ? "🔴 REGRESSION" : diffPercent < -10 ? "🟢 IMPROVEMENT" : "⚪ STABLE";

    console.log(`\n${status}`);
    console.log(`  Baseline: ${baselineResult.duration.toFixed(2)}ms`);
    console.log(`  Current:  ${report.mean.toFixed(2)}ms`);
    console.log(`  Diff:     ${diff > 0 ? "+" : ""}${diff.toFixed(2)}ms (${diffPercent.toFixed(2)}%)`);

    return {
      baseline: baselineResult.duration,
      current: report.mean,
      diff,
      diffPercent,
      status,
    };
  }

  saveBaseline(version: string) {
    const results: BenchmarkResult[] = [];

    this.results.forEach((durations, name) => {
      const mean = durations.reduce((a, b) => a + b, 0) / durations.length;
      const memoryUsages = this.memoryResults.get(name) || [];
      const memoryMean = memoryUsages.reduce((a, b) => a + b, 0) / memoryUsages.length;

      results.push({
        name,
        duration: mean,
        memory: memoryMean,
        timestamp: Date.now(),
      });
    });

    const baseline: BenchmarkBaseline = {
      version,
      timestamp: Date.now(),
      results,
    };

    writeFileSync(this.baselinePath, JSON.stringify(baseline, null, 2));
    console.log(`\n✅ Baseline saved to ${this.baselinePath}`);
  }

  printReport(reports: BenchmarkReport[]) {
    console.log("\n" + "=".repeat(80));
    console.log("BENCHMARK RESULTS");
    console.log("=".repeat(80));

    reports.forEach((report) => {
      console.log(`\n${report.name}`);
      console.log(`  Iterations:  ${report.iterations}`);
      console.log(`  Mean:        ${report.mean.toFixed(2)}ms`);
      console.log(`  Median:      ${report.median.toFixed(2)}ms`);
      console.log(`  Min:         ${report.min.toFixed(2)}ms`);
      console.log(`  Max:         ${report.max.toFixed(2)}ms`);
      console.log(`  P95:         ${report.p95.toFixed(2)}ms`);
      console.log(`  P99:         ${report.p99.toFixed(2)}ms`);
      console.log(`  Memory:      ${report.memoryMean.toFixed(2)}MB`);

      this.compareWithBaseline(report);
    });

    console.log("\n" + "=".repeat(80));
  }

  getResults(): Map<string, number[]> {
    return this.results;
  }
}

export { BenchmarkRunner, BenchmarkReport, BenchmarkBaseline };
