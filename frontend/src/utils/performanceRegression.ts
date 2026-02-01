/**
 * Performance Regression Detection Utilities
 *
 * 性能回归检测工具
 *
 * 提供基准比较、回归检测和报告生成功能。
 * 使用统计方法处理性能测量的固有变异性。
 */

import { readFileSync, writeFileSync, existsSync } from 'fs';
import { join } from 'path';

// ============================================
// Types & Interfaces
// ============================================

/**
 * 单个性能指标
 */
export interface PerformanceMetric {
  name: string;
  value: number;
  unit: 'ms' | 'MB' | 'count' | 'fps';
  category: 'render' | 'memory' | 'network' | 'interaction';
  timestamp?: number;
}

/**
 * 基准性能结果
 */
export interface BaselineMetric {
  name: string;
  mean: number;
  median: number;
  min: number;
  max: number;
  stdDev: number;
  p95: number;
  p99: number;
  unit: 'ms' | 'MB' | 'count' | 'fps';
  category: 'render' | 'memory' | 'network' | 'interaction';
  sampleSize: number;
}

/**
 * 性能基准文件格式
 */
export interface PerformanceBaseline {
  version: string;
  createdAt: string;
  updatedAt: string;
  gitCommit?: string;
  gitBranch?: string;
  environment: {
    nodeVersion: string;
    platform: string;
    arch: string;
  };
  thresholds: RegressionThresholds;
  metrics: BaselineMetric[];
}

/**
 * 回归检测阈值配置
 */
export interface RegressionThresholds {
  /** 警告阈值百分比 (默认 10%) */
  warningPercent: number;
  /** 失败阈值百分比 (默认 25%) */
  failurePercent: number;
  /** 允许的标准差倍数 (用于处理变异) */
  allowedStdDevMultiplier: number;
  /** 最小样本数量 */
  minSampleSize: number;
}

/**
 * 回归比较结果
 */
export interface RegressionResult {
  metric: string;
  baseline: number;
  current: number;
  difference: number;
  differencePercent: number;
  status: 'pass' | 'warning' | 'fail' | 'improved';
  message: string;
  withinVariance: boolean;
}

/**
 * 回归检测报告
 */
export interface RegressionReport {
  timestamp: string;
  gitCommit?: string;
  gitBranch?: string;
  baselineVersion: string;
  summary: {
    total: number;
    passed: number;
    warnings: number;
    failed: number;
    improved: number;
  };
  results: RegressionResult[];
  overallStatus: 'pass' | 'warning' | 'fail';
  recommendations: string[];
}

// ============================================
// Default Configuration
// ============================================

export const DEFAULT_THRESHOLDS: RegressionThresholds = {
  warningPercent: 10,
  failurePercent: 25,
  allowedStdDevMultiplier: 2,
  minSampleSize: 5,
};

// ============================================
// Statistical Utilities
// ============================================

/**
 * 计算均值
 */
export function calculateMean(values: number[]): number {
  if (values.length === 0) return 0;
  return values.reduce((sum, v) => sum + v, 0) / values.length;
}

/**
 * 计算中位数
 */
export function calculateMedian(values: number[]): number {
  if (values.length === 0) return 0;
  const sorted = [...values].sort((a, b) => a - b);
  const mid = Math.floor(sorted.length / 2);
  return sorted.length % 2 === 0
    ? (sorted[mid - 1] + sorted[mid]) / 2
    : sorted[mid];
}

/**
 * 计算标准差
 */
export function calculateStdDev(values: number[]): number {
  if (values.length < 2) return 0;
  const mean = calculateMean(values);
  const squaredDiffs = values.map(v => Math.pow(v - mean, 2));
  return Math.sqrt(squaredDiffs.reduce((sum, v) => sum + v, 0) / (values.length - 1));
}

/**
 * 计算百分位数
 */
export function calculatePercentile(values: number[], percentile: number): number {
  if (values.length === 0) return 0;
  const sorted = [...values].sort((a, b) => a - b);
  const index = Math.ceil((percentile / 100) * sorted.length) - 1;
  return sorted[Math.max(0, index)];
}

/**
 * 从样本数据创建基准指标
 */
export function createBaselineMetric(
  name: string,
  values: number[],
  unit: BaselineMetric['unit'],
  category: BaselineMetric['category']
): BaselineMetric {
  return {
    name,
    mean: calculateMean(values),
    median: calculateMedian(values),
    min: Math.min(...values),
    max: Math.max(...values),
    stdDev: calculateStdDev(values),
    p95: calculatePercentile(values, 95),
    p99: calculatePercentile(values, 99),
    unit,
    category,
    sampleSize: values.length,
  };
}

// ============================================
// Regression Detection
// ============================================

/**
 * 比较当前指标与基准，检测回归
 */
export function compareMetrics(
  current: number,
  baseline: BaselineMetric,
  thresholds: RegressionThresholds = DEFAULT_THRESHOLDS
): RegressionResult {
  const difference = current - baseline.mean;
  const differencePercent = (difference / baseline.mean) * 100;

  // 考虑标准差的变异容差
  const varianceTolerance = baseline.stdDev * thresholds.allowedStdDevMultiplier;
  const withinVariance = Math.abs(difference) <= varianceTolerance;

  let status: RegressionResult['status'];
  let message: string;

  // 判断状态 (对于时间/内存，值越小越好)
  const isImprovementMetric = ['ms', 'MB'].includes(baseline.unit);

  if (isImprovementMetric) {
    // 值越小越好的指标
    if (differencePercent <= -thresholds.warningPercent) {
      status = 'improved';
      message = `性能改善 ${Math.abs(differencePercent).toFixed(1)}%`;
    } else if (differencePercent >= thresholds.failurePercent && !withinVariance) {
      status = 'fail';
      message = `严重回归: 性能下降 ${differencePercent.toFixed(1)}% (超出阈值 ${thresholds.failurePercent}%)`;
    } else if (differencePercent >= thresholds.warningPercent && !withinVariance) {
      status = 'warning';
      message = `性能警告: 下降 ${differencePercent.toFixed(1)}% (接近阈值)`;
    } else {
      status = 'pass';
      message = withinVariance
        ? `在正常变异范围内 (${differencePercent.toFixed(1)}%)`
        : `通过: 变化 ${differencePercent.toFixed(1)}%`;
    }
  } else {
    // 值越大越好的指标 (如 fps, count)
    if (differencePercent >= thresholds.warningPercent) {
      status = 'improved';
      message = `性能改善 ${differencePercent.toFixed(1)}%`;
    } else if (differencePercent <= -thresholds.failurePercent && !withinVariance) {
      status = 'fail';
      message = `严重回归: 性能下降 ${Math.abs(differencePercent).toFixed(1)}%`;
    } else if (differencePercent <= -thresholds.warningPercent && !withinVariance) {
      status = 'warning';
      message = `性能警告: 下降 ${Math.abs(differencePercent).toFixed(1)}%`;
    } else {
      status = 'pass';
      message = withinVariance
        ? `在正常变异范围内 (${differencePercent.toFixed(1)}%)`
        : `通过: 变化 ${differencePercent.toFixed(1)}%`;
    }
  }

  return {
    metric: baseline.name,
    baseline: baseline.mean,
    current,
    difference,
    differencePercent,
    status,
    message,
    withinVariance,
  };
}

/**
 * 批量比较多个指标
 */
export function compareAllMetrics(
  currentMetrics: Map<string, number>,
  baseline: PerformanceBaseline
): RegressionResult[] {
  const results: RegressionResult[] = [];

  for (const baselineMetric of baseline.metrics) {
    const current = currentMetrics.get(baselineMetric.name);

    if (current === undefined) {
      results.push({
        metric: baselineMetric.name,
        baseline: baselineMetric.mean,
        current: 0,
        difference: 0,
        differencePercent: 0,
        status: 'warning',
        message: `指标缺失: 当前测试未包含此指标`,
        withinVariance: false,
      });
      continue;
    }

    results.push(compareMetrics(current, baselineMetric, baseline.thresholds));
  }

  return results;
}

// ============================================
// Report Generation
// ============================================

/**
 * 生成回归检测报告
 */
export function generateRegressionReport(
  results: RegressionResult[],
  baseline: PerformanceBaseline,
  options: { gitCommit?: string; gitBranch?: string } = {}
): RegressionReport {
  const summary = {
    total: results.length,
    passed: results.filter(r => r.status === 'pass').length,
    warnings: results.filter(r => r.status === 'warning').length,
    failed: results.filter(r => r.status === 'fail').length,
    improved: results.filter(r => r.status === 'improved').length,
  };

  // 确定整体状态
  let overallStatus: RegressionReport['overallStatus'];
  if (summary.failed > 0) {
    overallStatus = 'fail';
  } else if (summary.warnings > 0) {
    overallStatus = 'warning';
  } else {
    overallStatus = 'pass';
  }

  // 生成建议
  const recommendations: string[] = [];

  if (summary.failed > 0) {
    recommendations.push('存在严重性能回归，请在合并前修复');

    const failedMetrics = results.filter(r => r.status === 'fail');
    failedMetrics.forEach(metric => {
      if (metric.metric.includes('Rendering')) {
        recommendations.push(`检查 ${metric.metric} 相关组件的渲染逻辑，考虑使用 React.memo 或 useMemo`);
      }
      if (metric.metric.includes('Memory')) {
        recommendations.push(`检查内存使用，可能存在内存泄漏或大量未清理的引用`);
      }
      if (metric.metric.includes('Virtual')) {
        recommendations.push(`检查虚拟滚动实现，确保正确复用 DOM 元素`);
      }
    });
  }

  if (summary.warnings > 0) {
    recommendations.push('存在性能警告，建议在合并前审查相关变更');
  }

  if (summary.improved > 0) {
    recommendations.push(`检测到 ${summary.improved} 项性能改善，考虑更新基准`);
  }

  return {
    timestamp: new Date().toISOString(),
    gitCommit: options.gitCommit,
    gitBranch: options.gitBranch,
    baselineVersion: baseline.version,
    summary,
    results,
    overallStatus,
    recommendations,
  };
}

/**
 * 格式化报告为控制台输出
 */
export function formatReportForConsole(report: RegressionReport): string {
  const lines: string[] = [];
  const separator = '='.repeat(80);

  lines.push('');
  lines.push(separator);
  lines.push('               PERFORMANCE REGRESSION REPORT');
  lines.push(separator);
  lines.push('');
  lines.push(`Timestamp:     ${report.timestamp}`);
  lines.push(`Baseline:      ${report.baselineVersion}`);
  if (report.gitCommit) {
    lines.push(`Git Commit:    ${report.gitCommit}`);
  }
  if (report.gitBranch) {
    lines.push(`Git Branch:    ${report.gitBranch}`);
  }
  lines.push('');
  lines.push('-'.repeat(80));
  lines.push('SUMMARY');
  lines.push('-'.repeat(80));
  lines.push(`Total:         ${report.summary.total}`);
  lines.push(`Passed:        ${report.summary.passed}`);
  lines.push(`Warnings:      ${report.summary.warnings}`);
  lines.push(`Failed:        ${report.summary.failed}`);
  lines.push(`Improved:      ${report.summary.improved}`);
  lines.push('');
  lines.push('-'.repeat(80));
  lines.push('DETAILED RESULTS');
  lines.push('-'.repeat(80));

  for (const result of report.results) {
    const icon = getStatusIcon(result.status);
    const colorStart = getStatusColor(result.status);
    const colorEnd = '\x1b[0m';

    lines.push('');
    lines.push(`${colorStart}${icon} ${result.metric}${colorEnd}`);
    lines.push(`   Baseline:   ${result.baseline.toFixed(2)}`);
    lines.push(`   Current:    ${result.current.toFixed(2)}`);
    lines.push(`   Difference: ${result.difference >= 0 ? '+' : ''}${result.difference.toFixed(2)} (${result.differencePercent >= 0 ? '+' : ''}${result.differencePercent.toFixed(1)}%)`);
    lines.push(`   ${colorStart}${result.message}${colorEnd}`);
  }

  lines.push('');
  lines.push('-'.repeat(80));
  lines.push('RECOMMENDATIONS');
  lines.push('-'.repeat(80));

  if (report.recommendations.length === 0) {
    lines.push('No recommendations - all checks passed!');
  } else {
    report.recommendations.forEach((rec, i) => {
      lines.push(`${i + 1}. ${rec}`);
    });
  }

  lines.push('');
  lines.push(separator);

  const overallIcon = getStatusIcon(report.overallStatus === 'pass' ? 'pass' : report.overallStatus === 'warning' ? 'warning' : 'fail');
  const overallColor = getStatusColor(report.overallStatus === 'pass' ? 'pass' : report.overallStatus === 'warning' ? 'warning' : 'fail');
  lines.push(`${overallColor}${overallIcon} OVERALL STATUS: ${report.overallStatus.toUpperCase()}${'\x1b[0m'}`);
  lines.push(separator);
  lines.push('');

  return lines.join('\n');
}

/**
 * 格式化报告为 Markdown (用于 GitHub PR 评论)
 */
export function formatReportForMarkdown(report: RegressionReport): string {
  const lines: string[] = [];

  lines.push('## Performance Regression Report');
  lines.push('');

  const statusEmoji = report.overallStatus === 'pass' ? ':white_check_mark:'
    : report.overallStatus === 'warning' ? ':warning:'
    : ':x:';

  lines.push(`**Overall Status:** ${statusEmoji} ${report.overallStatus.toUpperCase()}`);
  lines.push('');
  lines.push('### Summary');
  lines.push('');
  lines.push('| Metric | Count |');
  lines.push('|--------|-------|');
  lines.push(`| Total | ${report.summary.total} |`);
  lines.push(`| :white_check_mark: Passed | ${report.summary.passed} |`);
  lines.push(`| :warning: Warnings | ${report.summary.warnings} |`);
  lines.push(`| :x: Failed | ${report.summary.failed} |`);
  lines.push(`| :rocket: Improved | ${report.summary.improved} |`);
  lines.push('');

  if (report.summary.failed > 0 || report.summary.warnings > 0) {
    lines.push('### Issues Detected');
    lines.push('');
    lines.push('| Metric | Baseline | Current | Change | Status |');
    lines.push('|--------|----------|---------|--------|--------|');

    const issues = report.results.filter(r => r.status === 'fail' || r.status === 'warning');
    for (const result of issues) {
      const emoji = result.status === 'fail' ? ':x:' : ':warning:';
      const changeStr = `${result.differencePercent >= 0 ? '+' : ''}${result.differencePercent.toFixed(1)}%`;
      lines.push(`| ${result.metric} | ${result.baseline.toFixed(2)} | ${result.current.toFixed(2)} | ${changeStr} | ${emoji} |`);
    }
    lines.push('');
  }

  if (report.summary.improved > 0) {
    lines.push('### Improvements');
    lines.push('');
    lines.push('| Metric | Baseline | Current | Improvement |');
    lines.push('|--------|----------|---------|-------------|');

    const improved = report.results.filter(r => r.status === 'improved');
    for (const result of improved) {
      const changeStr = `${Math.abs(result.differencePercent).toFixed(1)}%`;
      lines.push(`| ${result.metric} | ${result.baseline.toFixed(2)} | ${result.current.toFixed(2)} | :rocket: ${changeStr} |`);
    }
    lines.push('');
  }

  if (report.recommendations.length > 0) {
    lines.push('### Recommendations');
    lines.push('');
    report.recommendations.forEach(rec => {
      lines.push(`- ${rec}`);
    });
    lines.push('');
  }

  lines.push('---');
  lines.push(`*Generated at ${report.timestamp}*`);
  if (report.gitCommit) {
    lines.push(`*Commit: ${report.gitCommit}*`);
  }

  return lines.join('\n');
}

// ============================================
// Baseline Management
// ============================================

/**
 * 获取默认基准文件路径
 */
export function getBaselinePath(baseDir?: string): string {
  const dir = baseDir || process.cwd();
  return join(dir, 'performance-baseline.json');
}

/**
 * 读取性能基准文件
 */
export function loadBaseline(baselinePath?: string): PerformanceBaseline | null {
  const path = baselinePath || getBaselinePath();

  if (!existsSync(path)) {
    return null;
  }

  try {
    const content = readFileSync(path, 'utf-8');
    return JSON.parse(content) as PerformanceBaseline;
  } catch (error) {
    console.error(`Failed to load baseline from ${path}:`, error);
    return null;
  }
}

/**
 * 保存性能基准文件
 */
export function saveBaseline(baseline: PerformanceBaseline, baselinePath?: string): void {
  const path = baselinePath || getBaselinePath();
  writeFileSync(path, JSON.stringify(baseline, null, 2), 'utf-8');
}

/**
 * 创建新的性能基准
 */
export function createBaseline(
  metrics: BaselineMetric[],
  options: {
    version: string;
    gitCommit?: string;
    gitBranch?: string;
    thresholds?: Partial<RegressionThresholds>;
  }
): PerformanceBaseline {
  const now = new Date().toISOString();

  return {
    version: options.version,
    createdAt: now,
    updatedAt: now,
    gitCommit: options.gitCommit,
    gitBranch: options.gitBranch,
    environment: {
      nodeVersion: process.version,
      platform: process.platform,
      arch: process.arch,
    },
    thresholds: {
      ...DEFAULT_THRESHOLDS,
      ...options.thresholds,
    },
    metrics,
  };
}

/**
 * 更新现有基准的指定指标
 */
export function updateBaseline(
  baseline: PerformanceBaseline,
  newMetrics: BaselineMetric[],
  options?: { gitCommit?: string; gitBranch?: string }
): PerformanceBaseline {
  const updatedMetrics = [...baseline.metrics];

  for (const newMetric of newMetrics) {
    const existingIndex = updatedMetrics.findIndex(m => m.name === newMetric.name);
    if (existingIndex >= 0) {
      updatedMetrics[existingIndex] = newMetric;
    } else {
      updatedMetrics.push(newMetric);
    }
  }

  return {
    ...baseline,
    updatedAt: new Date().toISOString(),
    gitCommit: options?.gitCommit || baseline.gitCommit,
    gitBranch: options?.gitBranch || baseline.gitBranch,
    metrics: updatedMetrics,
  };
}

// ============================================
// Helper Functions
// ============================================

function getStatusIcon(status: RegressionResult['status']): string {
  switch (status) {
    case 'pass': return '\u2705';      // Green check
    case 'warning': return '\u26A0\uFE0F';  // Warning
    case 'fail': return '\u274C';      // Red X
    case 'improved': return '\uD83D\uDE80'; // Rocket
    default: return '\u2753';          // Question mark
  }
}

function getStatusColor(status: RegressionResult['status']): string {
  switch (status) {
    case 'pass': return '\x1b[32m';     // Green
    case 'warning': return '\x1b[33m';  // Yellow
    case 'fail': return '\x1b[31m';     // Red
    case 'improved': return '\x1b[36m'; // Cyan
    default: return '\x1b[0m';          // Reset
  }
}

// ============================================
// CLI Integration
// ============================================

/**
 * 运行性能回归检测 (用于 CLI/CI)
 */
export async function runRegressionCheck(options: {
  baselinePath?: string;
  currentMetrics: Map<string, number>;
  gitCommit?: string;
  gitBranch?: string;
  outputFormat?: 'console' | 'markdown' | 'json';
  failOnRegression?: boolean;
}): Promise<{
  report: RegressionReport;
  exitCode: number;
}> {
  const baseline = loadBaseline(options.baselinePath);

  if (!baseline) {
    console.error('No baseline found. Run perf:update-baseline first to create one.');
    return {
      report: {
        timestamp: new Date().toISOString(),
        baselineVersion: 'N/A',
        summary: { total: 0, passed: 0, warnings: 0, failed: 0, improved: 0 },
        results: [],
        overallStatus: 'fail',
        recommendations: ['Create a baseline first using npm run perf:update-baseline'],
      },
      exitCode: 1,
    };
  }

  const results = compareAllMetrics(options.currentMetrics, baseline);
  const report = generateRegressionReport(results, baseline, {
    gitCommit: options.gitCommit,
    gitBranch: options.gitBranch,
  });

  // Output based on format
  switch (options.outputFormat || 'console') {
    case 'markdown':
      console.log(formatReportForMarkdown(report));
      break;
    case 'json':
      console.log(JSON.stringify(report, null, 2));
      break;
    case 'console':
    default:
      console.log(formatReportForConsole(report));
      break;
  }

  // Determine exit code
  let exitCode = 0;
  if (options.failOnRegression !== false) {
    if (report.overallStatus === 'fail') {
      exitCode = 1;
    }
  }

  return { report, exitCode };
}

export default {
  // Statistical utilities
  calculateMean,
  calculateMedian,
  calculateStdDev,
  calculatePercentile,
  createBaselineMetric,

  // Regression detection
  compareMetrics,
  compareAllMetrics,

  // Report generation
  generateRegressionReport,
  formatReportForConsole,
  formatReportForMarkdown,

  // Baseline management
  getBaselinePath,
  loadBaseline,
  saveBaseline,
  createBaseline,
  updateBaseline,

  // CLI integration
  runRegressionCheck,

  // Constants
  DEFAULT_THRESHOLDS,
};
