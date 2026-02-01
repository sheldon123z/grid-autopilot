# Performance Benchmarks

This directory contains performance benchmarks for the Grid AutoPilot frontend application.

## Purpose

Benchmarks are used to:
- Establish performance baselines
- Detect performance regressions
- Track performance improvements over time
- Validate optimization efforts

## Running Benchmarks

### Run all benchmarks
```bash
npm run benchmark
```

### Save new baseline
```bash
npm run benchmark:save
```

### Check for performance regression
```bash
npm run benchmark:check
```

## Benchmark Categories

### Message Rendering
- **Message List Rendering - 100 items**: Measures render time for 100 messages
- **Message List Rendering - 500 items**: Measures render time for 500 messages
- **Message List Rendering - 1000 items**: Measures render time for 1000 messages

### Virtual Scrolling
- **Virtual Scroll - Initial Render 100 items**: Initial virtual scroll render
- **Virtual Scroll - Scroll to Position 50**: Scroll performance to middle
- **Virtual Scroll - Scroll to Position 500**: Scroll performance to bottom

### State Updates
- **State Update - Single Message**: Performance of adding one message
- **State Update - Batch 10 Messages**: Performance of batch adding 10 messages

### Card Rendering
- **Card Rendering - Simple Card**: Render simple task card
- **Card Rendering - Complex Card**: Render complex execution log card

### Settings Management
- **Settings Update - Temperature**: Single setting update performance
- **Settings Update - All Settings**: Full settings update performance

### Data Operations
- **JSON Serialization - 100 Messages**: Serialization/deserialization performance

## Performance Targets

Based on the OpenSpec proposal:

| Metric | Target | Current | Status |
|--------|--------|---------|--------|
| First paint (FCP) | < 1.8s | 2.1s | 🟡 |
| Time to interactive (TTI) | < 3.5s | 3.8s | 🟡 |
| Message list render (100 items) | < 15ms | 12.5ms | ✅ |
| Message list render (500 items) | < 50ms | 45.2ms | ✅ |
| Virtual scroll update | < 5ms | 3.5ms | ✅ |
| Memory usage | < 60MB | 52MB | ✅ |

## Interpreting Results

### Status Indicators

- ✅ **PASS**: Within 10% of baseline
- ⚠️ **WARNING**: 10-25% deviation from baseline
- ❌ **FAIL**: > 25% deviation from baseline

### What to do on failures

1. **Investigate the change**: What code changed that could affect this benchmark?
2. **Profile the code**: Use Chrome DevTools Performance tab
3. **Optimize**: Apply standard optimization techniques
4. **Re-benchmark**: Verify improvement
5. **Update baseline**: If change is intentional and acceptable

### What to do on warnings

1. **Review the change**: Is the performance impact acceptable?
2. **Consider optimization**: If the trend continues, it may become a problem
3. **Monitor**: Keep track of the metric over time

## Baseline Management

### When to update baseline

- After major architectural changes
- After intentional performance improvements
- When switching testing environment
- After significant dependency updates

### How to update baseline

```bash
npm run benchmark:save
```

This will create/overwrite `.benchmark-baseline.json` with current results.

### Committing baselines

Baselines should be committed to the repository to ensure:
- Consistent comparison across environments
- Historical tracking
- Team-wide standards

Add to git:
```bash
git add .benchmark-baseline.json
git commit -m "Update performance baseline"
```

## CI Integration

Benchmarks run automatically in CI:

```yaml
# .github/workflows/frontend-ci.yml
- name: Run performance benchmarks
  run: npm run benchmark:check

# Update baseline on main branch
- name: Update performance baseline
  if: github.ref == 'refs/heads/main'
  run: npm run benchmark:save
```

## Writing New Benchmarks

1. Create a new benchmark file in `benchmarks/`:
```typescript
// benchmarks/my-feature.bench.ts
import { BenchmarkRunner } from "../scripts/benchmark.js";

export async function runMyFeatureBenchmarks() {
  const runner = new BenchmarkRunner();
  const reports = [];

  reports.push(
    await runner.benchmark("My Feature - Operation", async () => {
      // Your benchmark logic here
      return result;
    })
  );

  runner.printReport(reports);
  return reports;
}
```

2. Add to main benchmark runner in `scripts/run-benchmarks.ts`

3. Update baseline by running `npm run benchmark:save`

## Best Practices

1. **Warm up**: Run a few iterations before measuring
2. **Average multiple runs**: Don't rely on a single measurement
3. **Test realistic scenarios**: Use realistic data sizes
4. **Measure what matters**: Focus on user-perceivable performance
5. **Keep tests stable**: Avoid non-deterministic code
6. **Document findings**: Add comments explaining interesting results

## Troubleshooting

### Inconsistent results
- Ensure no other processes are consuming resources
- Close unnecessary browser tabs
- Run multiple times and average
- Check for garbage collection interference

### Baseline not found
- Run `npm run benchmark:save` to create baseline
- Ensure `.benchmark-baseline.json` is committed to repo

### Tests failing in CI but not locally
- Check CI environment specs (CPU, memory)
- Consider adding CI-specific tolerances
- Ensure consistent Node.js version

## Resources

- [Node.js Performance API](https://nodejs.org/api/perf_hooks.html)
- [Vite Performance Guide](https://vitejs.dev/guide/performance.html)
- [React Performance](https://react.dev/learn/render-and-commit)
- [Web Performance APIs](https://developer.mozilla.org/en-US/docs/Web/API/Performance)
