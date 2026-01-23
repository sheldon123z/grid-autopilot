#!/usr/bin/env node
/**
 * Frontend API endpoints analyzer
 * Extracts all API calls from frontend code
 */
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const rootDir = path.dirname(__dirname);

/**
 * Extract API endpoint patterns from TypeScript/JavaScript files
 */
function extractFromContent(content, filePath) {
  const results = {
    endpoints: [],
    patterns: []
  };

  // Match API_CONFIG patterns like API_ENDPOINTS.chat.sessions
  const configPattern = /API_ENDPOINTS\.\w+(?:\.\w+)?\s*=\s*['"`]([^'"`]+)['"`]/g;
  let match;
  while ((match = configPattern.exec(content)) !== null) {
    results.patterns.push({
      path: match[1],
      file: filePath,
      type: 'config'
    });
  }

  // Match fetch/axios/HttpClient calls with URLs
  const apiCallPatterns = [
    // fetch('/api/...')
    /(?:fetch|axios|apiClient|httpClient)\s*\(\s*['"`](\/api\/[^'"`]+)['"`]/g,
    // get('/api/...'), post('/api/...')
    /(?:get|post|put|delete|patch)\s*\(\s*['"`](\/api\/[^'"`]+)['"`]/g,
    // api.something.get('/api/...')
    /\w+\.\w+\s*\.\s*(?:get|post|put|delete|patch)\s*\(\s*['"`](\/api\/[^'"`]+)['"`]/g,
    // .api/v1/... in string literals
    /['"`]\/(?:api|isdp|gmcp|fcds)\/[^'"`]+['"`]/g
  ];

  for (const pattern of apiCallPatterns) {
    let apiMatch;
    pattern.lastIndex = 0; // Reset regex
    while ((apiMatch = pattern.exec(content)) !== null) {
      const endpointPath = apiMatch[1] || apiMatch[0].replace(/['"`]/g, '');
      // Extract HTTP method if available
      const methodMatch = endpointPath.match(/get|post|put|delete|patch/i);
      const method = methodMatch ? methodMatch[0].toUpperCase() : 'GET';
      results.endpoints.push({
        method: method,
        path: endpointPath,
        file: filePath,
        type: 'call'
      });
    }
  }

  return results;
}

/**
 * Analyze frontend API usage
 */
function analyzeFrontendApi(rootDir) {
  const frontendDir = path.join(rootDir, 'frontend');
  const apiDir = path.join(frontendDir, 'src', 'api');
  const servicesDir = path.join(frontendDir, 'src', 'services');
  const configDir = path.join(frontendDir, 'src', 'config');

  const results = {
    apiFiles: [],
    endpointCalls: [],
    endpointConfigs: [],
    totalFiles: 0
  };

  // Helper to process files recursively
  const processDirectory = (dirPath, filePattern) => {
    if (!fs.existsSync(dirPath)) return [];

    const files = [];
    const entries = fs.readdirSync(dirPath, { withFileTypes: true });

    for (const entry of entries) {
      const fullPath = path.join(dirPath, entry.name);

      if (entry.isDirectory() && !entry.name.startsWith('.') && entry.name !== 'node_modules') {
        files.push(...processDirectory(fullPath, filePattern));
      } else if (entry.isFile() && (entry.name.endsWith('.ts') || entry.name.endsWith('.tsx'))) {
        if (!filePattern || entry.name.match(filePattern)) {
          try {
            const content = fs.readFileSync(fullPath, 'utf-8');
            const relativePath = path.relative(rootDir, fullPath);
            const extracted = extractFromContent(content, relativePath);

            if (extracted.endpoints.length > 0 || extracted.patterns.length > 0) {
              results.totalFiles++;
              results.apiFiles.push(relativePath);
              results.endpointCalls.push(...extracted.endpoints);
              results.endpointConfigs.push(...extracted.patterns);
            }
          } catch (error) {
            console.error(`Error reading ${fullPath}:`, error.message);
          }
        }
      }
    }
    return files;
  };

  // Analyze API directory
  processDirectory(apiDir);

  // Analyze services directory
  processDirectory(servicesDir);

  // Analyze config directory
  processDirectory(configDir);

  return results;
}

// Run analysis
const results = analyzeFrontendApi(rootDir);

// Save results
const outputFile = path.join(__dirname, 'frontend_api_analysis.json');
fs.writeFileSync(outputFile, JSON.stringify(results, null, 2));

// Print summary
console.log('\n=== Frontend API Analysis ===');
console.log(`Total files analyzed: ${results.totalFiles}`);
console.log(`Total endpoint calls: ${results.endpointCalls.length}`);
console.log(`Total endpoint configs: ${results.endpointConfigs.length}`);
console.log(`\nResults saved to: ${outputFile}`);

// Show sample endpoints
console.log('\nSample endpoint calls:');
results.endpointCalls.slice(0, 5).forEach(ep => {
  console.log(`  - ${ep.method} ${ep.path} (${path.basename(ep.file)})`);
});

if (results.endpointCalls.length > 5) {
  console.log(`  ... and ${results.endpointCalls.length - 5} more`);
}
