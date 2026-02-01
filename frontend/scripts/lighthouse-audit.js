#!/usr/bin/env node
/**
 * Lighthouse Performance Audit Script
 *
 * Runs Lighthouse audits on specified URLs and generates reports.
 * Used for Task 4.2: Performance benchmark testing
 *
 * Usage:
 *   node scripts/lighthouse-audit.js [--url=URL] [--output=DIR]
 *
 * Environment:
 *   LIGHTHOUSE_URL - Base URL to test (default: http://localhost:5173)
 *
 * Performance Targets (from tasks.md):
 *   - FCP < 1.5s
 *   - LCP < 2.5s
 *   - TTI < 3s (3G network)
 */

const lighthouse = require('lighthouse');
const chromeLauncher = require('chrome-launcher');
const fs = require('fs');
const path = require('path');

// ============================================
// Configuration
// ============================================

const DEFAULT_BASE_URL = process.env.LIGHTHOUSE_URL || 'http://localhost:5173';
const OUTPUT_DIR = process.argv.find((arg) => arg.startsWith('--output='))?.split('=')[1] || './lighthouse-reports';

// Pages to test
const PAGES = [
  { name: 'gmcp-knowledge-graph', path: '/gmcp/knowledge-graph' },
  { name: 'gmcp-time-series', path: '/gmcp/time-series' },
  { name: 'gmcp-topology', path: '/gmcp/topology' },
  { name: 'home', path: '/' },
];

// Performance thresholds from requirements
const THRESHOLDS = {
  firstContentfulPaint: 1500, // 1.5s
  largestContentfulPaint: 2500, // 2.5s
  interactive: 3000, // 3s (simulated 3G)
  speedIndex: 3000,
  totalBlockingTime: 300, // 300ms
};

// Lighthouse config for 3G simulation
const LIGHTHOUSE_CONFIG = {
  extends: 'lighthouse:default',
  settings: {
    // Simulated 3G network
    throttlingMethod: 'simulate',
    throttling: {
      rttMs: 150,
      throughputKbps: 1638.4,
      cpuSlowdownMultiplier: 4,
    },
    // Mobile viewport
    screenEmulation: {
      mobile: true,
      width: 375,
      height: 667,
      deviceScaleFactor: 2,
    },
    formFactor: 'mobile',
    onlyCategories: ['performance'],
  },
};

// ============================================
// Utility Functions
// ============================================

function formatMs(ms) {
  if (ms < 1000) return `${Math.round(ms)}ms`;
  return `${(ms / 1000).toFixed(2)}s`;
}

function getStatus(value, threshold) {
  const ratio = value / threshold;
  if (ratio <= 1) return '✅ PASS';
  if (ratio <= 1.5) return '⚠️  WARN';
  return '❌ FAIL';
}

function createSummaryTable(results) {
  const headers = ['Page', 'FCP', 'LCP', 'TTI', 'SI', 'TBT', 'Score'];
  const rows = results.map((r) => [
    r.name,
    `${formatMs(r.fcp)} ${getStatus(r.fcp, THRESHOLDS.firstContentfulPaint)}`,
    `${formatMs(r.lcp)} ${getStatus(r.lcp, THRESHOLDS.largestContentfulPaint)}`,
    `${formatMs(r.tti)} ${getStatus(r.tti, THRESHOLDS.interactive)}`,
    `${formatMs(r.si)} ${getStatus(r.si, THRESHOLDS.speedIndex)}`,
    `${formatMs(r.tbt)} ${getStatus(r.tbt, THRESHOLDS.totalBlockingTime)}`,
    `${r.score}%`,
  ]);

  return { headers, rows };
}

// ============================================
// Lighthouse Runner
// ============================================

async function runLighthouse(url, config) {
  const chrome = await chromeLauncher.launch({
    chromeFlags: ['--headless', '--no-sandbox', '--disable-gpu'],
  });

  const options = {
    logLevel: 'error',
    output: 'json',
    onlyCategories: ['performance'],
    port: chrome.port,
  };

  try {
    const runnerResult = await lighthouse(url, options, config);
    return runnerResult;
  } finally {
    await chrome.kill();
  }
}

async function auditPage(baseUrl, page) {
  const url = `${baseUrl}${page.path}`;
  console.log(`\n🔍 Auditing: ${page.name} (${url})`);

  try {
    const result = await runLighthouse(url, LIGHTHOUSE_CONFIG);
    const lhr = result.lhr;

    const metrics = {
      name: page.name,
      url: url,
      score: Math.round(lhr.categories.performance.score * 100),
      fcp: lhr.audits['first-contentful-paint'].numericValue,
      lcp: lhr.audits['largest-contentful-paint'].numericValue,
      tti: lhr.audits['interactive'].numericValue,
      si: lhr.audits['speed-index'].numericValue,
      tbt: lhr.audits['total-blocking-time'].numericValue,
      cls: lhr.audits['cumulative-layout-shift'].numericValue,
    };

    // Save full report
    const reportPath = path.join(OUTPUT_DIR, `${page.name}-report.json`);
    fs.writeFileSync(reportPath, JSON.stringify(lhr, null, 2));

    console.log(`   Score: ${metrics.score}%`);
    console.log(`   FCP: ${formatMs(metrics.fcp)} ${getStatus(metrics.fcp, THRESHOLDS.firstContentfulPaint)}`);
    console.log(`   LCP: ${formatMs(metrics.lcp)} ${getStatus(metrics.lcp, THRESHOLDS.largestContentfulPaint)}`);
    console.log(`   TTI: ${formatMs(metrics.tti)} ${getStatus(metrics.tti, THRESHOLDS.interactive)}`);

    return metrics;
  } catch (error) {
    console.error(`   ❌ Error: ${error.message}`);
    return {
      name: page.name,
      url: url,
      error: error.message,
      score: 0,
      fcp: 0,
      lcp: 0,
      tti: 0,
      si: 0,
      tbt: 0,
    };
  }
}

// ============================================
// Main
// ============================================

async function main() {
  const baseUrl = process.argv.find((arg) => arg.startsWith('--url='))?.split('=')[1] || DEFAULT_BASE_URL;

  console.log('═══════════════════════════════════════════════════════');
  console.log('  Lighthouse Performance Audit');
  console.log('═══════════════════════════════════════════════════════');
  console.log(`  Base URL: ${baseUrl}`);
  console.log(`  Output: ${OUTPUT_DIR}`);
  console.log(`  Pages: ${PAGES.map((p) => p.name).join(', ')}`);
  console.log('───────────────────────────────────────────────────────');
  console.log('  Thresholds (3G Network):');
  console.log(`    FCP < ${formatMs(THRESHOLDS.firstContentfulPaint)}`);
  console.log(`    LCP < ${formatMs(THRESHOLDS.largestContentfulPaint)}`);
  console.log(`    TTI < ${formatMs(THRESHOLDS.interactive)}`);
  console.log('═══════════════════════════════════════════════════════');

  // Ensure output directory exists
  if (!fs.existsSync(OUTPUT_DIR)) {
    fs.mkdirSync(OUTPUT_DIR, { recursive: true });
  }

  // Run audits
  const results = [];
  for (const page of PAGES) {
    const metrics = await auditPage(baseUrl, page);
    results.push(metrics);
  }

  // Generate summary
  console.log('\n═══════════════════════════════════════════════════════');
  console.log('  Summary');
  console.log('═══════════════════════════════════════════════════════');

  const { headers, rows } = createSummaryTable(results);

  // Print table
  console.log('\n' + headers.join(' | '));
  console.log('─'.repeat(80));
  rows.forEach((row) => console.log(row.join(' | ')));

  // Save summary
  const summaryPath = path.join(OUTPUT_DIR, 'summary.json');
  fs.writeFileSync(
    summaryPath,
    JSON.stringify(
      {
        timestamp: new Date().toISOString(),
        baseUrl,
        thresholds: THRESHOLDS,
        results,
      },
      null,
      2
    )
  );

  console.log(`\n📊 Summary saved to: ${summaryPath}`);

  // Check if all thresholds pass
  const allPass = results.every(
    (r) =>
      r.fcp <= THRESHOLDS.firstContentfulPaint &&
      r.lcp <= THRESHOLDS.largestContentfulPaint &&
      r.tti <= THRESHOLDS.interactive
  );

  if (allPass) {
    console.log('\n✅ All performance thresholds met!');
    process.exit(0);
  } else {
    console.log('\n⚠️  Some performance thresholds not met.');
    process.exit(1);
  }
}

main().catch((error) => {
  console.error('Fatal error:', error);
  process.exit(1);
});
