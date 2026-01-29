## ADDED Requirements

### Requirement: JavaScript 错误捕获
系统 SHALL 捕获前端 JavaScript 运行时错误并上报。

#### Scenario: 捕获同步错误
- **WHEN** JavaScript 代码抛出未捕获异常
- **THEN** 通过 window.onerror 捕获错误，记录错误信息、堆栈、发生位置

#### Scenario: 捕获异步错误
- **WHEN** Promise rejection 未被处理
- **THEN** 通过 unhandledrejection 事件捕获，记录错误详情

#### Scenario: 捕获 React 组件错误
- **WHEN** React 组件渲染过程中抛出错误
- **THEN** 通过 ErrorBoundary 捕获，显示降级 UI，记录组件堆栈

#### Scenario: 错误去重
- **WHEN** 同一错误短时间内多次发生
- **THEN** 合并为一条记录，附加发生次数

### Requirement: API 错误监控
系统 SHALL 监控 API 请求的错误情况。

#### Scenario: 记录 API 错误
- **WHEN** API 请求返回 4xx/5xx 状态码
- **THEN** 记录请求 URL、方法、状态码、响应时间、错误信息

#### Scenario: 计算错误率
- **WHEN** 统计周期结束（每分钟）
- **THEN** 计算该周期内的 API 错误率（错误数/总请求数）

#### Scenario: 错误率告警
- **WHEN** API 错误率超过 5%
- **THEN** 在控制台输出告警日志，可选推送到监控平台

### Requirement: 性能指标采集
系统 SHALL 采集前端核心性能指标（Core Web Vitals）。

#### Scenario: 采集 LCP
- **WHEN** 页面最大内容绘制完成
- **THEN** 记录 LCP（Largest Contentful Paint）值

#### Scenario: 采集 FID
- **WHEN** 用户首次交互
- **THEN** 记录 FID（First Input Delay）值

#### Scenario: 采集 CLS
- **WHEN** 页面布局发生偏移
- **THEN** 累计 CLS（Cumulative Layout Shift）值

#### Scenario: 采集 TTFB
- **WHEN** 收到服务器首字节响应
- **THEN** 记录 TTFB（Time to First Byte）值

### Requirement: 用户行为分析
系统 SHALL 采集关键用户行为数据用于分析。

#### Scenario: 追踪页面访问
- **WHEN** 用户访问页面
- **THEN** 记录页面路径、来源、停留时间

#### Scenario: 追踪功能使用
- **WHEN** 用户使用关键功能（发送消息、上传文档、检索知识库）
- **THEN** 记录功能名称、耗时、结果（成功/失败）

#### Scenario: 追踪会话时长
- **WHEN** 用户会话结束（关闭页面或空闲超时）
- **THEN** 记录会话总时长、交互次数

### Requirement: 指标批量上报
系统 SHALL 批量上报采集的指标，减少网络请求。

#### Scenario: 缓冲区批量发送
- **WHEN** 缓冲区达到 10 条指标
- **THEN** 批量发送到指标收集端点

#### Scenario: 定时刷新缓冲区
- **WHEN** 缓冲区未满但超过 60 秒
- **THEN** 发送当前缓冲区中的所有指标

#### Scenario: 页面卸载前发送
- **WHEN** 用户关闭或离开页面
- **THEN** 使用 sendBeacon 发送剩余指标

#### Scenario: 上报失败重试
- **WHEN** 指标上报失败
- **THEN** 将指标存入本地队列，下次上报时重试

### Requirement: 错误上报端点
系统 SHALL 提供后端端点接收前端错误和指标数据。

#### Scenario: 接收错误数据
- **WHEN** 前端发送错误上报请求到 /api/v1/metrics/errors
- **THEN** 后端存储错误数据，返回确认

#### Scenario: 接收性能指标
- **WHEN** 前端发送指标上报请求到 /api/v1/metrics/performance
- **THEN** 后端存储指标数据，返回确认

#### Scenario: 接收行为数据
- **WHEN** 前端发送行为数据请求到 /api/v1/metrics/events
- **THEN** 后端存储事件数据，返回确认

### Requirement: 可选 Sentry 集成
系统 SHALL 支持可选集成 Sentry 错误监控服务。

#### Scenario: Sentry 配置启用
- **WHEN** 环境变量 SENTRY_DSN 已配置
- **THEN** 初始化 Sentry SDK，自动捕获错误

#### Scenario: Sentry 未配置
- **WHEN** 环境变量 SENTRY_DSN 未配置
- **THEN** 使用自建错误上报端点

#### Scenario: 错误上下文增强
- **WHEN** 错误发送到 Sentry
- **THEN** 附加用户 ID、会话 ID、当前路由等上下文信息
