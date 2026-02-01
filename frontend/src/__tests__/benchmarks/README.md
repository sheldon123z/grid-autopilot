# Chat Performance Benchmarks

聊天组件性能基准测试

## Overview / 概述

This directory contains Vitest-based performance benchmarks for the Chat module. These benchmarks measure and track performance metrics to prevent regressions and ensure optimal user experience.

本目录包含基于 Vitest 的聊天模块性能基准测试。这些测试用于测量和跟踪性能指标，以防止性能回归并确保最佳用户体验。

## Running Benchmarks / 运行基准测试

```bash
# Run all benchmarks / 运行所有基准测试
npm run bench

# Run with UI reporter / 使用 UI 界面查看
npm run bench:ui

# Output JSON results / 输出 JSON 格式结果
npm run bench:json

# Watch mode / 监视模式
npm run bench:watch
```

## Benchmark Categories / 基准测试类别

### 1. Message Rendering Performance / 消息渲染性能

| Benchmark | Target | Warning | Critical | Description |
|-----------|--------|---------|----------|-------------|
| render 100 messages | < 15ms | > 20ms | > 30ms | 100 条消息渲染 |
| render 500 messages | < 50ms | > 70ms | > 100ms | 500 条消息渲染 |
| render 1000 messages | < 100ms | > 130ms | > 180ms | 1000 条消息渲染 |
| render long messages | < 25ms | > 35ms | > 50ms | 长消息渲染 |

### 2. Virtual Scroll Performance / 虚拟滚动性能

| Benchmark | Target | Warning | Critical | Description |
|-----------|--------|---------|----------|-------------|
| initial render 1000 items | < 10ms | > 15ms | > 25ms | 初始渲染 |
| scroll to middle | < 5ms | > 8ms | > 15ms | 滚动到中间 |
| scroll to bottom | < 5ms | > 8ms | > 15ms | 滚动到底部 |
| rapid scroll | < 20ms | > 30ms | > 50ms | 快速滚动 |
| dynamic height estimation | < 8ms | > 12ms | > 20ms | 动态高度估算 |

### 3. Memory Usage / 内存使用

| Benchmark | Target | Warning | Critical | Description |
|-----------|--------|---------|----------|-------------|
| create 100 messages | < 3MB | > 5MB | > 10MB | 100 条消息内存 |
| create 500 messages | < 12MB | > 18MB | > 30MB | 500 条消息内存 |
| create 1000 messages | < 25MB | > 35MB | > 50MB | 1000 条消息内存 |
| messages with cards | < 5MB | > 8MB | > 15MB | 带卡片消息内存 |

### 4. Component Mount/Unmount / 组件挂载卸载

| Benchmark | Target | Warning | Critical | Description |
|-----------|--------|---------|----------|-------------|
| mount 50 components | < 10ms | > 15ms | > 25ms | 挂载 50 个组件 |
| mount/unmount 50 | < 15ms | > 25ms | > 40ms | 挂载卸载 50 个 |
| mount 100 components | < 20ms | > 30ms | > 50ms | 挂载 100 个组件 |
| rapid cycles | < 30ms | > 50ms | > 80ms | 快速循环 |

### 5. API Response Handling / API 响应处理

| Benchmark | Target | Warning | Critical | Description |
|-----------|--------|---------|----------|-------------|
| process 100 messages | < 8ms | > 12ms | > 20ms | 处理 100 条响应 |
| process 500 messages | < 30ms | > 45ms | > 70ms | 处理 500 条响应 |
| deduplicate messages | < 3ms | > 5ms | > 10ms | 消息去重 |
| JSON serialize/deserialize | < 15ms | > 25ms | > 40ms | JSON 序列化 |
| batch state update | < 5ms | > 8ms | > 15ms | 批量状态更新 |

### 6. State Management / 状态管理

| Benchmark | Target | Warning | Critical | Description |
|-----------|--------|---------|----------|-------------|
| single message update | < 2ms | > 4ms | > 8ms | 单消息更新 |
| streaming content append | < 1ms | > 2ms | > 5ms | 流式内容追加 |
| find message by ID | < 1ms | > 2ms | > 5ms | 按 ID 查找 |
| filter by role | < 2ms | > 4ms | > 8ms | 按角色过滤 |
| sort by date | < 10ms | > 15ms | > 25ms | 按日期排序 |

### 7. Card Rendering / 卡片渲染

| Benchmark | Target | Warning | Critical | Description |
|-----------|--------|---------|----------|-------------|
| simple task card | < 2ms | > 4ms | > 8ms | 简单任务卡片 |
| complex execution log | < 8ms | > 12ms | > 20ms | 复杂执行日志卡片 |
| multiple cards | < 10ms | > 15ms | > 25ms | 多卡片渲染 |

### 8. Settings Update / 设置更新

| Benchmark | Target | Warning | Critical | Description |
|-----------|--------|---------|----------|-------------|
| single setting | < 1ms | > 2ms | > 5ms | 单设置更新 |
| all settings | < 2ms | > 4ms | > 8ms | 全部设置更新 |
| persist to storage | < 1ms | > 2ms | > 5ms | 持久化存储 |

## Aggregate Performance Targets / 整体性能目标

| Metric | Target | Description |
|--------|--------|-------------|
| First Contentful Paint (FCP) | < 1.8s | 首次内容绘制 |
| Time to Interactive (TTI) | < 3.5s | 可交互时间 |
| Max Memory Usage | < 60MB | 最大内存使用 |
| Scroll Frame Rate | 60fps | 滚动帧率 |
| Message Render Latency | < 16ms | 单消息渲染延迟 (60fps budget) |

## Interpreting Results / 解读结果

### Status Indicators / 状态指示

- **PASS** : Performance within target
- **WARNING** : 10-25% above target, needs attention
- **CRITICAL** : >25% above target, regression detected

### What to do on Regression / 发现回归时怎么办

1. **Identify the change**: Review recent commits affecting chat components
2. **Profile**: Use Chrome DevTools Performance tab
3. **Optimize**: Apply appropriate optimization techniques
4. **Re-benchmark**: Verify the fix improves metrics
5. **Update baseline**: If change is intentional and acceptable

## Baseline Management / 基线管理

Performance baselines are stored in `performance-baselines.json`. Update baselines when:

- Making intentional architectural changes
- After confirmed performance improvements
- When changing test environment specifications

```bash
# Run and save new baseline
npm run bench:json
# Then manually review and update performance-baselines.json
```

## CI Integration / CI 集成

Benchmarks run in CI to detect performance regressions:

```yaml
# .github/workflows/frontend-ci.yml
- name: Run performance benchmarks
  run: npm run bench

- name: Upload benchmark results
  uses: actions/upload-artifact@v3
  with:
    name: benchmark-results
    path: frontend/benchmark-results.json
```

## Writing New Benchmarks / 编写新基准测试

1. Create benchmark in `chat-performance.bench.ts`:

```typescript
bench(
  "descriptive name - 中文描述",
  () => {
    // Your benchmark code here
    return result;
  },
  {
    iterations: 100,      // Number of iterations
    warmupIterations: 10, // Warmup runs before measurement
  }
);
```

2. Add baseline to `performance-baselines.json`
3. Update this README with the new benchmark

## Best Practices / 最佳实践

1. **Warmup iterations**: Always include warmup to avoid JIT compilation affecting results
2. **Realistic data**: Use data sizes that reflect production usage
3. **Isolated measurements**: Each benchmark should measure one specific operation
4. **Deterministic**: Avoid randomness that affects reproducibility
5. **Document**: Include both English and Chinese descriptions

## File Structure / 文件结构

```
src/__tests__/benchmarks/
├── chat-performance.bench.ts    # Main benchmark file
├── performance-baselines.json   # Baseline metrics
└── README.md                    # This documentation
```

## Related Resources / 相关资源

- [Vitest Benchmarking](https://vitest.dev/guide/features.html#benchmarking)
- [Web Performance APIs](https://developer.mozilla.org/en-US/docs/Web/API/Performance)
- [React Performance](https://react.dev/learn/render-and-commit)
- [Virtual Scroll Best Practices](https://tanstack.com/virtual/latest)
