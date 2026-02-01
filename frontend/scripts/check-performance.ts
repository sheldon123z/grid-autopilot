#!/usr/bin/env node
/**
 * Performance Regression Check Script
 *
 * 性能回归检测脚本
 *
 * 运行性能基准测试并与基准进行比较，检测性能回归。
 *
 * Usage:
 *   npm run perf:check              # 运行检测
 *   npm run perf:check -- --json    # JSON格式输出
 *   npm run perf:check -- --markdown # Markdown格式输出
 *   npm run perf:update-baseline    # 更新基准
 */

import { execSync } from "child_process";
import { join } from "path";
import {
  loadBaseline,
  saveBaseline,
  createBaseline,
  updateBaseline,
  compareAllMetrics,
  generateRegressionReport,
  formatReportForConsole,
  formatReportForMarkdown,
  createBaselineMetric,
  type PerformanceBaseline,
  type BaselineMetric,
} from "../src/utils/performanceRegression.js";
import { runChatBenchmarks } from "../benchmarks/chat-performance.bench.js";

// ============================================
// Configuration
// ============================================

const BASELINE_PATH = join(process.cwd(), "performance-baseline.json");
const VERSION = "1.0.0";

// ============================================
// Git Information
// ============================================

function getGitInfo(): { commit?: string; branch?: string } {
  try {
    const commit = execSync("git rev-parse --short HEAD", { encoding: "utf-8" }).trim();
    const branch = execSync("git rev-parse --abbrev-ref HEAD", { encoding: "utf-8" }).trim();
    return { commit, branch };
  } catch {
    return {};
  }
}

// ============================================
// Benchmark Runner Integration
// ============================================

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

/**
 * 将基准测试结果转换为当前指标Map
 */
function benchmarkReportsToMetricsMap(reports: BenchmarkReport[]): Map<string, number> {
  const metrics = new Map<string, number>();
  for (const report of reports) {
    metrics.set(report.name, report.mean);
  }
  return metrics;
}

/**
 * 将基准测试结果转换为基线指标数组
 */
function benchmarkReportsToBaselineMetrics(reports: BenchmarkReport[]): BaselineMetric[] {
  return reports.map(report => {
    // 根据名称推断类别
    let category: BaselineMetric["category"] = "render";
    if (report.name.includes("Memory") || report.name.includes("Serialization")) {
      category = "memory";
    } else if (report.name.includes("Settings") || report.name.includes("Interaction")) {
      category = "interaction";
    } else if (report.name.includes("Network") || report.name.includes("API")) {
      category = "network";
    }

    // 估算标准差 (如果没有原始数据，使用 (max - min) / 4 近似)
    const stdDev = (report.max - report.min) / 4;

    return {
      name: report.name,
      mean: report.mean,
      median: report.median,
      min: report.min,
      max: report.max,
      stdDev,
      p95: report.p95,
      p99: report.p99,
      unit: "ms" as const,
      category,
      sampleSize: report.iterations,
    };
  });
}

// ============================================
// Main Functions
// ============================================

/**
 * 运行性能检测
 */
async function runPerformanceCheck(options: {
  outputFormat: "console" | "markdown" | "json";
}): Promise<number> {
  console.log("\n" + "=".repeat(80));
  console.log("         RUNNING PERFORMANCE BENCHMARKS");
  console.log("=".repeat(80) + "\n");

  // 加载基线
  const baseline = loadBaseline(BASELINE_PATH);
  if (!baseline) {
    console.error("\n\u274C No baseline found at:", BASELINE_PATH);
    console.error("Run 'npm run perf:update-baseline' first to create a baseline.\n");
    return 1;
  }

  console.log(`\u2139\uFE0F  Baseline version: ${baseline.version}`);
  console.log(`   Created: ${baseline.createdAt}`);
  console.log(`   Metrics: ${baseline.metrics.length}\n`);

  // 运行基准测试
  console.log("\u23F3 Running benchmarks...\n");
  const reports = await runChatBenchmarks();

  // 转换为当前指标
  const currentMetrics = benchmarkReportsToMetricsMap(reports);

  // 获取Git信息
  const gitInfo = getGitInfo();

  // 比较并生成报告
  const results = compareAllMetrics(currentMetrics, baseline);
  const report = generateRegressionReport(results, baseline, {
    gitCommit: gitInfo.commit,
    gitBranch: gitInfo.branch,
  });

  // 输出报告
  switch (options.outputFormat) {
    case "markdown":
      console.log(formatReportForMarkdown(report));
      break;
    case "json":
      console.log(JSON.stringify(report, null, 2));
      break;
    case "console":
    default:
      console.log(formatReportForConsole(report));
      break;
  }

  // 返回退出码
  if (report.overallStatus === "fail") {
    console.error("\n\u274C Performance regression detected! CI should fail.\n");
    return 1;
  } else if (report.overallStatus === "warning") {
    console.warn("\n\u26A0\uFE0F  Performance warnings detected. Review recommended.\n");
    return 0; // 警告不导致CI失败
  } else {
    console.log("\n\u2705 All performance checks passed!\n");
    return 0;
  }
}

/**
 * 更新性能基线
 */
async function updatePerformanceBaseline(): Promise<number> {
  console.log("\n" + "=".repeat(80));
  console.log("         UPDATING PERFORMANCE BASELINE");
  console.log("=".repeat(80) + "\n");

  // 运行基准测试
  console.log("\u23F3 Running benchmarks to create baseline...\n");
  const reports = await runChatBenchmarks();

  // 转换为基线指标
  const metrics = benchmarkReportsToBaselineMetrics(reports);

  // 获取Git信息
  const gitInfo = getGitInfo();

  // 检查是否存在现有基线
  const existingBaseline = loadBaseline(BASELINE_PATH);

  let newBaseline: PerformanceBaseline;
  if (existingBaseline) {
    console.log(`\u2139\uFE0F  Updating existing baseline (version ${existingBaseline.version})`);
    newBaseline = updateBaseline(existingBaseline, metrics, {
      gitCommit: gitInfo.commit,
      gitBranch: gitInfo.branch,
    });
  } else {
    console.log("\u2139\uFE0F  Creating new baseline");
    newBaseline = createBaseline(metrics, {
      version: VERSION,
      gitCommit: gitInfo.commit,
      gitBranch: gitInfo.branch,
    });
  }

  // 保存基线
  saveBaseline(newBaseline, BASELINE_PATH);

  console.log("\n" + "=".repeat(80));
  console.log(`\u2705 Baseline saved to: ${BASELINE_PATH}`);
  console.log(`   Version: ${newBaseline.version}`);
  console.log(`   Metrics: ${newBaseline.metrics.length}`);
  console.log(`   Commit:  ${newBaseline.gitCommit || "N/A"}`);
  console.log(`   Branch:  ${newBaseline.gitBranch || "N/A"}`);
  console.log("=".repeat(80) + "\n");

  return 0;
}

// ============================================
// CLI Entry Point
// ============================================

async function main(): Promise<void> {
  const args = process.argv.slice(2);

  // 解析命令行参数
  const updateBaseline = args.includes("--save-baseline") || args.includes("--update-baseline");
  const outputFormat: "console" | "markdown" | "json" = args.includes("--json")
    ? "json"
    : args.includes("--markdown")
    ? "markdown"
    : "console";

  try {
    let exitCode: number;

    if (updateBaseline) {
      exitCode = await updatePerformanceBaseline();
    } else {
      exitCode = await runPerformanceCheck({ outputFormat });
    }

    process.exit(exitCode);
  } catch (error) {
    console.error("\n\u274C Error:", error);
    process.exit(1);
  }
}

main();
