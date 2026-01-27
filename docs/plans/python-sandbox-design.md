# Python 代码沙盒执行方案设计

## 1. 需求背景

Chat Agent 需要支持执行用户提供的 Python 代码，用于数据分析、可视化等场景。需要在保证安全性的前提下提供代码执行能力。

## 2. 方案评估

### 2.1 Pyodide 浏览器端方案

**原理**: 在浏览器中运行 Python 解释器 (WebAssembly 编译的 CPython)

**优势**:
- 完全在客户端运行，无服务器资源消耗
- 天然隔离，无法访问服务器资源
- 延迟低，无网络往返
- 支持常用数据科学库：numpy, pandas, matplotlib, scipy

**劣势**:
- 首次加载较慢 (~10MB WASM 文件)
- 部分库不支持 (依赖 C 扩展的库)
- 内存受浏览器限制
- 不支持文件系统访问
- matplotlib 输出需要特殊处理

**适用场景**:
- 简单数据处理和可视化
- 教学演示
- 代码片段测试

### 2.2 后端 Docker 沙盒方案

**原理**: 在隔离的 Docker 容器中执行代码

**优势**:
- 支持所有 Python 库
- 可以访问服务器文件（受控）
- 支持 GPU 加速
- 资源限制灵活

**劣势**:
- 需要服务器资源
- 有网络延迟
- 安全配置复杂
- 需要维护容器镜像

**适用场景**:
- 复杂计算任务
- 需要访问数据库/文件
- 需要 GPU 的机器学习任务

### 2.3 混合方案 (推荐)

结合两种方案的优势：

```
┌─────────────────────────────────────────────────────┐
│                    前端判断                          │
├─────────────────────────────────────────────────────┤
│  简单代码 (无特殊依赖)  │  复杂代码 (特殊库/大数据) │
│         ↓              │           ↓              │
│   Pyodide 执行         │   后端沙盒执行            │
│   (快速, 本地)         │   (完整, 安全)            │
└─────────────────────────────────────────────────────┘
```

## 3. 推荐方案

### 3.1 第一阶段: Pyodide (已选择)

- **理由**: 实现简单，无需后端改动，适合 MVP
- **范围**: 支持 numpy, pandas, matplotlib 的基础代码
- **限制**: 单次执行时间 < 30s，内存 < 512MB

### 3.2 第二阶段: 后端沙盒 (后续规划)

- **触发条件**: 代码包含不支持的库、需要大内存、需要文件访问
- **技术栈**: Docker + gVisor + 资源限制
- **安全措施**:
  - 网络隔离 (无外网访问)
  - 文件系统只读 (除输出目录)
  - CPU/内存/时间限制
  - 用户隔离 (每个会话独立容器)

## 4. Pyodide 实现设计

### 4.1 组件结构

```
frontend/src/components/ArtifactPane/renderers/
├── PythonRenderer.tsx     # 主组件
├── PyodideWorker.ts       # Web Worker (隔离执行)
└── pythonUtils.ts         # 工具函数
```

### 4.2 执行流程

```mermaid
sequenceDiagram
    participant User
    participant PythonRenderer
    participant WebWorker
    participant Pyodide

    User->>PythonRenderer: 点击"运行"
    PythonRenderer->>WebWorker: postMessage(code)
    WebWorker->>Pyodide: runPython(code)
    Pyodide-->>WebWorker: result/error
    WebWorker-->>PythonRenderer: output
    PythonRenderer-->>User: 显示结果
```

### 4.3 输出处理

| 输出类型 | 处理方式 |
|---------|---------|
| print() | 捕获 stdout，显示在控制台区域 |
| 返回值 | JSON 序列化显示 |
| matplotlib | 转换为 base64 PNG 显示 |
| pandas DataFrame | 渲染为表格 |

### 4.4 安全措施

1. **Web Worker 隔离**: 代码在独立线程运行
2. **执行超时**: 30 秒自动终止
3. **内存限制**: Worker 内存限制
4. **禁用危险 API**: 禁用 `eval`, `exec` 等

## 5. API 设计

### 5.1 PythonRenderer Props

```typescript
interface PythonRendererProps {
  code: string;
  language?: 'python' | 'python3';
  autoRun?: boolean;
  showOutput?: boolean;
  onOutput?: (output: PythonOutput) => void;
  onError?: (error: Error) => void;
}

interface PythonOutput {
  type: 'text' | 'image' | 'table' | 'error';
  content: string | object;
  timestamp: number;
}
```

### 5.2 后端沙盒 API (第二阶段)

```
POST /api/v1/sandbox/execute
{
  "code": "import pandas as pd\n...",
  "timeout": 30,
  "memory_limit": "512m",
  "files": ["file-id-1", "file-id-2"]
}

Response:
{
  "success": true,
  "outputs": [...],
  "execution_time": 1.23,
  "memory_used": "128m"
}
```

## 6. 实现计划

### Phase 5.1: Pyodide 基础集成 (2-3天)

- [ ] 安装 pyodide 依赖
- [ ] 创建 PythonRenderer 组件
- [ ] 实现 Web Worker 执行环境
- [ ] 支持基础输出 (print, 返回值)

### Phase 5.2: 可视化支持 (2天)

- [ ] matplotlib 输出捕获
- [ ] pandas DataFrame 表格渲染
- [ ] 图表缩放/下载功能

### Phase 5.3: 用户体验优化 (1天)

- [ ] 代码编辑器增强 (语法高亮, 自动补全)
- [ ] 执行状态指示
- [ ] 错误信息友好显示

### Phase 5.4: 后端沙盒 (后续)

- [ ] Docker 沙盒服务
- [ ] 安全配置
- [ ] 前后端切换逻辑

## 7. 风险与缓解

| 风险 | 缓解措施 |
|-----|---------|
| Pyodide 加载慢 | 预加载, Service Worker 缓存 |
| 库支持有限 | 清晰提示支持的库列表 |
| 内存溢出 | 限制数据大小, 超限提示 |
| 安全漏洞 | Web Worker 隔离, CSP 配置 |

## 8. 结论

推荐采用**混合方案**，第一阶段使用 Pyodide 实现浏览器端执行，满足大部分简单场景需求；后续根据用户反馈决定是否实现后端沙盒方案。

---

**创建日期**: 2026-01-27
**状态**: 设计完成，待实现
**负责人**: AI 助手
