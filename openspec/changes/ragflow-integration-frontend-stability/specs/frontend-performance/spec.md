## ADDED Requirements

### Requirement: 消息列表虚拟滚动
系统 SHALL 对聊天消息列表实施虚拟滚动，仅渲染可视区域内的消息。

#### Scenario: 渲染可视区域消息
- **WHEN** 消息列表包含 1000+ 条消息
- **THEN** 仅渲染可视窗口内的消息（约 10-20 条），DOM 节点数保持稳定

#### Scenario: 滚动时动态加载
- **WHEN** 用户滚动消息列表
- **THEN** 平滑加载新进入可视区的消息，移除离开可视区的消息

#### Scenario: 跳转到特定消息
- **WHEN** 用户点击"跳转到最新"按钮
- **THEN** 列表滚动到底部，虚拟滚动正确定位

#### Scenario: 动态高度消息
- **WHEN** 消息包含 Markdown、代码块等动态高度内容
- **THEN** 系统测量实际高度并缓存，确保滚动位置准确

### Requirement: 组件懒加载
系统 SHALL 对非首屏组件实施懒加载，减少初始 bundle 大小。

#### Scenario: 知识库面板懒加载
- **WHEN** 应用初始加载
- **THEN** 知识库面板组件不包含在初始 bundle 中

#### Scenario: 按需加载组件
- **WHEN** 用户首次打开知识库面板
- **THEN** 动态加载知识库相关组件，显示加载指示器

#### Scenario: 预加载优化
- **WHEN** 鼠标悬停在知识库图标上
- **THEN** 预加载知识库组件（预取策略）

### Requirement: Markdown 渲染优化
系统 SHALL 优化 Markdown 内容的渲染性能。

#### Scenario: 增量渲染
- **WHEN** 流式消息持续接收新内容
- **THEN** 仅重新渲染变化的部分，避免全量重渲染

#### Scenario: 代码高亮延迟
- **WHEN** 消息包含大量代码块
- **THEN** 代码高亮在空闲时异步执行（requestIdleCallback）

#### Scenario: 长消息截断
- **WHEN** 单条消息超过 5000 字符
- **THEN** 初始显示截断版本，提供"展开全部"按钮

### Requirement: 图片懒加载
系统 SHALL 对消息中的图片实施懒加载。

#### Scenario: 视口外图片延迟加载
- **WHEN** 图片不在可视区域内
- **THEN** 显示占位符，不加载实际图片

#### Scenario: 进入视口加载图片
- **WHEN** 图片进入可视区域
- **THEN** 开始加载实际图片，渐显效果

#### Scenario: 图片加载失败
- **WHEN** 图片加载失败
- **THEN** 显示错误占位符和重试按钮

### Requirement: 请求去重与缓存
系统 SHALL 对相同请求进行去重，并缓存响应数据。

#### Scenario: 并发请求去重
- **WHEN** 同一 API 请求在短时间内被多次调用
- **THEN** 仅发送一次实际请求，所有调用者共享响应

#### Scenario: 响应数据缓存
- **WHEN** 请求成功返回
- **THEN** 缓存响应数据（TTL 可配置，默认 5 分钟）

#### Scenario: 缓存命中
- **WHEN** 相同请求在缓存有效期内再次发起
- **THEN** 直接返回缓存数据，不发送网络请求

### Requirement: 性能指标采集
系统 SHALL 采集前端核心性能指标。

#### Scenario: 采集 Core Web Vitals
- **WHEN** 页面加载完成
- **THEN** 采集 LCP、FID、CLS 指标

#### Scenario: 采集自定义指标
- **WHEN** 用户发送消息
- **THEN** 记录消息发送到收到首个响应的耗时

#### Scenario: 批量上报指标
- **WHEN** 采集到 10 条指标或超过 60 秒
- **THEN** 批量上报到后端指标收集端点
