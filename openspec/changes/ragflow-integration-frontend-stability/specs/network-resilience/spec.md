## ADDED Requirements

### Requirement: HTTP 请求重试机制
系统 SHALL 对失败的 HTTP 请求实施指数退避重试策略。

#### Scenario: 可重试错误自动重试
- **WHEN** HTTP 请求返回 408、429、500、502、503、504 状态码
- **THEN** 系统自动重试，延迟时间按指数退避增长（1s → 2s → 4s），最多重试 3 次

#### Scenario: 不可重试错误直接失败
- **WHEN** HTTP 请求返回 400、401、403、404 状态码
- **THEN** 系统不重试，直接返回错误给调用方

#### Scenario: 重试成功
- **WHEN** 重试请求成功
- **THEN** 返回成功响应，重置重试计数器

#### Scenario: 重试耗尽
- **WHEN** 达到最大重试次数仍失败
- **THEN** 返回最后一次错误，记录日志

### Requirement: WebSocket 心跳检测
系统 SHALL 实现 WebSocket 连接的心跳检测机制。

#### Scenario: 发送心跳
- **WHEN** WebSocket 连接建立
- **THEN** 客户端每 30 秒发送 ping 消息

#### Scenario: 心跳响应正常
- **WHEN** 服务端返回 pong 响应
- **THEN** 重置心跳计时器，连接保持活跃

#### Scenario: 心跳超时
- **WHEN** 超过 10 秒未收到 pong 响应
- **THEN** 判定连接断开，触发自动重连

### Requirement: WebSocket 自动重连
系统 SHALL 在 WebSocket 断开后自动尝试重连。

#### Scenario: 连接断开触发重连
- **WHEN** WebSocket 连接断开（非用户主动关闭）
- **THEN** 系统立即开始自动重连流程

#### Scenario: 重连指数退避
- **WHEN** 重连失败
- **THEN** 等待时间按指数增长（1s → 2s → 4s → 8s → 16s），最大延迟 30 秒

#### Scenario: 重连成功
- **WHEN** 重连成功
- **THEN** 恢复消息订阅，同步断线期间的消息

#### Scenario: 重连耗尽降级
- **WHEN** 连续 5 次重连失败
- **THEN** 进入降级模式，切换为 HTTP 轮询（每 60 秒）

### Requirement: 离线消息队列
系统 SHALL 在网络断开时将待发送消息存入离线队列。

#### Scenario: 离线时发送消息
- **WHEN** 用户在离线状态下发送消息
- **THEN** 消息存入 IndexedDB 离线队列，UI 显示"待发送"状态

#### Scenario: 恢复在线同步队列
- **WHEN** 网络恢复在线
- **THEN** 自动按顺序发送队列中的消息

#### Scenario: 队列容量限制
- **WHEN** 离线队列达到 100 条上限
- **THEN** 拒绝新消息入队，提示用户队列已满

#### Scenario: 消息发送成功移除
- **WHEN** 队列消息发送成功
- **THEN** 从队列中移除，更新 UI 状态为"已发送"

### Requirement: 网络状态监测
系统 SHALL 实时监测网络连接状态并通知用户。

#### Scenario: 检测离线状态
- **WHEN** 浏览器 navigator.onLine 变为 false
- **THEN** 显示离线状态提示条，禁用需要网络的操作按钮

#### Scenario: 检测恢复在线
- **WHEN** 浏览器 navigator.onLine 变为 true
- **THEN** 隐藏离线提示，触发离线队列同步

#### Scenario: 弱网络检测
- **WHEN** API 响应时间连续 3 次超过 5 秒
- **THEN** 显示弱网络提示，建议检查网络连接

### Requirement: 请求超时控制
系统 SHALL 对所有 API 请求设置合理的超时时间。

#### Scenario: 普通 API 请求超时
- **WHEN** API 请求超过 30 秒无响应
- **THEN** 取消请求，返回超时错误

#### Scenario: 文件上传超时
- **WHEN** 文件上传请求超过 5 分钟无响应
- **THEN** 取消上传，提示用户重试

#### Scenario: 流式响应超时
- **WHEN** 流式响应间隔超过 60 秒无新数据
- **THEN** 判定流中断，关闭连接并提示用户
