# LESSONS.md - 项目经验教训知识库

> **用途**: 记录项目开发过程中的重大变更、踩过的坑、架构决策及其原因。
> **使用方式**: 选择性引用（`@LESSONS.md`），不自动加载到每次会话。
> **更新规则**: 每次重大更新或重要变更后，在对应章节追加记录。

---

## 目录

- [架构决策](#架构决策)
- [目录与命名](#目录与命名)
- [数据库与存储](#数据库与存储)
- [Python 导入与包管理](#python-导入与包管理)
- [安全模块](#安全模块)
- [测试经验](#测试经验)
- [前端集成](#前端集成)
- [部署与运维](#部署与运维)
- [团队协作与 Agent 编排](#团队协作与-agent-编排)
- [变更日志](#变更日志)

---

## 架构决策

### 共享基础设施统一化 (2026-02-07)

**背景**: 各微服务独立维护数据库连接、HTTP 客户端、可观测性代码，导致大量重复和不一致。

**决策**: 将公共基础设施统一到 `shared/` 目录：
- `shared/db/` — asyncpg 连接池（双检锁单例 + JSON codec）
- `shared/utils/circuit_breaker.py` — 零依赖断路器 + 通用重试（仅 stdlib）
- `shared/utils/service_client.py` — HTTP 客户端基类（httpx + retry/breaker）
- `shared/observability/` — Prometheus 指标 + Jaeger 追踪 + 审计日志

**结果**: 消除了跨服务的代码重复，新服务只需导入 shared 模块即可获得完整的基础设施能力。

**教训**: `shared/utils/__init__.py` 使用了 eager import，httpx 相关模块必须 lazy-load，否则没有安装 httpx 的环境会 import 失败。

### PostgreSQL LISTEN/NOTIFY 替代轮询 (2026-01-30)

**背景**: 人工干预事件最初用 HTTP 轮询检测，延迟高且浪费资源。

**决策**: 使用 PostgreSQL 原生的 `LISTEN/NOTIFY` 机制，数据库触发器在 execution 状态变更时自动 NOTIFY。

**结果**: 实时性从秒级轮询提升到毫秒级推送，减少了不必要的 DB 查询。

**教训**: NOTIFY payload 有 8KB 限制，只传 ID，客户端收到后再查询完整数据。

### WebSocket 降级机制 (2026-01-30)

**背景**: 生产环境中 WebSocket 连接可能因网络抖动断开。

**决策**: 三级降级策略：
1. WebSocket 断开 → 指数退避重试（最多 5 次）
2. 重试耗尽 → HTTP 轮询（60 秒间隔）
3. 每 5 分钟尝试重建 WebSocket

**教训**: Starlette WebSocket 必须先 `accept()` 再 `close()`，否则会抛异常。

---

## 目录与命名

### 服务目录全面改用下划线 (2026-02-08)

**背景**: Python 包名不允许连字符（`-` 是减法运算符），但项目最初使用了 `data-ingestion`、`time-series` 等目录名。

**决策**: 全部重命名为下划线格式：`data_ingestion`、`time_series`、`digital_twin` 等。

**影响范围**:
- 所有 `services/gmcp/`、`services/isdp/`、`services/fcds/` 下的目录
- Docker 配置、CI 脚本、文档引用
- 部分测试文件中的 `importlib` hack 已废弃

**教训**:
- 项目初期就应该统一命名规范，后期批量重命名的影响面非常大
- 重命名后需要全局搜索所有引用（包括字符串、配置文件、文档），不能遗漏

### 端口规范 (项目初期)

**规范**:
- Base: 8000（用户管理）
- GMCP: 8001-8008（8 个感知认知服务）
- ISDP: 8101-8112（8 个决策服务，chat=8110）
- FCDS: 8201-8204 + 8113-8114（6 个故障处置服务）

**教训**: FCDS 端口不连续（8201-8204 跳到 8113-8114），是因为后期新增了 explanation 和 execution 服务。建议新项目预留端口范围。

---

## 数据库与存储

### asyncpg 连接池单例模式

**模式**: 双检锁（double-checked locking）确保全局只有一个连接池实例。

**位置**: `shared/db/async_pool.py`

**教训**:
- 必须注册 JSON codec，否则 PostgreSQL 的 `jsonb` 类型无法正确序列化
- 连接池大小需要根据服务并发量调整，默认 10 对高并发服务不够

### Path 路径计算陷阱

**问题**: `Path(__file__).parents[N]` 计算项目根目录时，N 值取决于文件所在深度。

**具体案例**:
- 从 `services/isdp/chat/services/` 到项目根：`parents[4]` ✅
- 错误使用 `parents[5]` 会跳到项目根的上级目录 ❌

**教训**: 优先使用环境变量或配置文件指定项目根目录，避免硬编码 `parents[N]`。

### InMemoryExecutionStore 时间处理

**问题**: `_now()` 使用 naive datetime（无时区），测试中用 `datetime.now(timezone.utc)` 会导致比较失败。

**修复**: 测试中统一使用 `datetime.now()`（naive），与 store 内部一致。

**教训**: 项目应该在最初就统一时间处理策略（UTC-aware 或 naive），混用会导致大量隐蔽 bug。

---

## Python 导入与包管理

### 相对导入规则

```python
# ✅ 正确: 在 tools/ 目录内导入同级模块
from .base import BaseTool

# ❌ 错误: 在 tools/ 目录内使用自引用路径
from .tools.base import BaseTool  # 会查找 tools/tools/base.py

# ✅ 正确: 从子目录导入父目录模块
from ..executions import ExecutionStore
```

### shared/utils lazy-load 模式

**背景**: `shared/utils/__init__.py` 使用 eager import，但 `service_client.py` 依赖 httpx。

**解决**: httpx 相关模块使用 lazy-load，在 `__init__.py` 中不直接导入，使用者需要显式 `from shared.utils.service_client import ServiceClient`。

---

## 安全模块

### EncryptedStr 类型设计 (2026-02-07)

**决策**: `EncryptedStr` 是 `str` 的子类，不是类型别名。

**原因**: 作为子类可以自定义 Pydantic 的序列化/反序列化逻辑，在模型 dump 时自动加密，load 时自动解密。

**教训**: 使用类型别名（`EncryptedStr = str`）无法挂载自定义验证器。

### WebSocket 认证流程

**必须**: 先 `await websocket.accept()`，再验证 token。验证失败后发送错误消息，最后 `await websocket.close()`。

**原因**: Starlette 要求 WebSocket 必须先 accept 才能 close，否则抛 RuntimeError。

**错误写法**:
```python
# ❌ 会抛异常
if not valid_token:
    await websocket.close(code=4001)
```

**正确写法**:
```python
# ✅ 先 accept 再 close
await websocket.accept()
if not valid_token:
    await websocket.send_json({"error": "unauthorized"})
    await websocket.close(code=4001)
```

### 前端认证存储 key

**事实**: Zustand persist 使用的 key 是 `'auth-storage'`，不是 `'auth_token'`。

**教训**: 前端存储 key 的命名必须在文档中明确记录，后端和前端开发需要对齐。

---

## 测试经验

### Pydantic 模型测试

- `LLMConfig` 的 `model_validator` 会自动为 VLLM/OLLAMA 创建默认配置对象
- Pydantic 在构造时验证 enum → 捕获 `pydantic.ValidationError`，不是业务异常
- `ExecutionConfig.retention_hours` 有 `ge=1` 约束
- `InMemoryExecutionStore.create()` 强制 per-session 限制 → 批量测试需要唯一 session_id

### React/Vitest Mock 陷阱

**useToast 无限循环**:
- 原因: `useToast()` 每次返回新对象 → `useCallback` 依赖 `toast` → 无限重渲染
- 修复: 模块级别定义 `const mockToast = {...}`，mock 中返回稳定引用

**假定时器死锁**:
- 原因: `vi.useFakeTimers()` + `setInterval(asyncFn)` 中的 `Promise.allSettled` 会死锁
- 修复: 使用真实定时器，放弃自动刷新测试

**framer-motion mock**:
- `motion.div` / `motion.button` → `React.forwardRef` 包装的普通 HTML 元素
- `whileHover` / `whileTap` 透传为 DOM 属性（会有 warning，但无害）

### pytest-asyncio + pytest-benchmark 冲突

**问题**: `asyncio: mode=auto` 下事件循环已运行，同步 benchmark 回调中不能用 `run_until_complete()`。

**修复**: 使用 `asyncio.run()`（创建独立事件循环）或将测试改为纯同步。

### 性能阈值校准

- `Path.resolve()` 涉及 OS 系统调用，约 80μs/次 → 期望 10K/s 而非 100K/s
- `logging.warning()` 在紧密循环中有开销 → 允许 0.5ms 而非 0.1ms

---

## 前端集成

### Chat 组件统一化 (2026-02-08)

**背景**: Chat 相关组件散布在 `components/Chat/`、`components/llm-chat/` 和 `features/chat/components/` 三个位置。

**决策**: 统一到 `features/chat/components/`（76 个文件，12 个子目录），原位置保留 re-export 兼容层。

**子目录**: agent/, cards/, floating/, knowledge/, mobile/, providers/, renderers/, sidebar/

### chatStore 拆分 (2026-02-08)

**背景**: chatStore.ts 单文件过大，难以维护。

**决策**: 拆分为 6 个 slice，通过 `chat/index.ts` 聚合，保留原路径的 backward-compat re-export。

### SSE 流式响应双重 data: 前缀 (2026-02-09)

**问题**: SSE 响应出现 `data: data: {...}` 双重前缀。

**原因**: 后端在格式化 SSE 时已添加 `data:` 前缀，但发送层又添加了一次。

**修复**: 确保 SSE 格式化只在一个层级处理。

---

## 部署与运维

### Railway 部署经验 (2026-01-26)

**关键发现**:
- 环境变量 `CORS_ORIGINS` 和 `DATABASE_URL` 需要预处理（Railway 注入的格式可能不匹配）
- 必须使用 asyncpg 驱动（`postgresql+asyncpg://`），Railway 默认给的是同步 URL
- Docker 多阶段构建显著减小镜像体积

### Docker Compose profiles (2026-02-09)

**决策**: 为 docker-compose.yml 添加 profiles 支持：
- `core`: 基础服务（postgres, redis）
- `timeseries`: 时序数据库
- `messaging`: Kafka + Zookeeper
- `graph`: Neo4j
- `vector`: Milvus + etcd
- `all`: 全部服务

**好处**: 开发时只启动需要的服务组，减少资源占用。

---

## 团队协作与 Agent 编排

### 6-Agent 并行开发冲刺 (2026-02-07)

**配置**: 6 个并行 Agent，按领域分工：
- backend-arch (12 tasks), security (9+3), devops (9+2)
- frontend-state (10), frontend-perf (10), tester (10)

**成果**: 单会话完成 60 个任务。

**关键经验**:

1. **文件所有权隔离**: 每个 Agent 负责不同的文件集，避免合并冲突
2. **域锚定效应**: deployment-engineer Agent 无法切换到前端测试任务（"domain anchoring"）
   - 修复: 关闭卡住的 Agent，重新分配给领域匹配的 Agent 类型
3. **跨域任务分配**: 需要非常详细的 step-by-step TaskUpdate 指令
4. **早完成者重分配**: security→testing, devops→frontend testing

### TSLib 自定义模型管理系统 (2026-02-09)

**背景**: 时序分析模块使用虚拟数据和 mock 模型，需要支持加载 [Time-Series-Library](https://github.com/thuml/Time-Series-Library) 训练的真实模型进行推理预测。

**核心挑战**: TSLib 的 `.pth` checkpoint 只保存 `model.state_dict()`（纯权重），不保存超参数、归一化参数等恢复推理所需的元数据。

**决策**:
1. **Companion JSON 配置**: 用户上传 `.pth` 时必须附带 `model_config.json`，包含模型类名、超参数、scaler 参数、训练指标等
2. **动态模型导入**: 通过 `importlib.import_module(f"models.{class_name}").Model` 从本地 TSLib 安装动态加载任意模型类（支持 40+ 种）
3. **独立管理**: 自定义模型通过 `ModelIndex` 单例独立管理，不修改现有 `ModelRegistry`
4. **桥接路由**: 现有 `/forecast` 端点通过 `custom:` 前缀路由到自定义模型系统

**架构**:
```
models_store/
├── schemas.py    — Pydantic 配置验证（HyperparametersSchema extra="allow" 兼容所有 TSLib 模型）
├── storage.py    — 本地文件存储（data/models/custom/{model_id}/checkpoint.pth + model_config.json）
├── loader.py     — TSLib 动态导入 + argparse.Namespace 构建 + scaler 重建
├── index.py      — 单例内存索引（懒加载模型 + 端到端预测）
└── __init__.py   — 模块导出
```

**关键实现细节**:
- TSLib 模型接收 `argparse.Namespace` 而非 dict，必须用 `argparse.Namespace(**config)` 构建
- `HyperparametersSchema` 使用 `extra="allow"` 因为不同模型需要不同的超参数集
- Scaler 重建：从 JSON 中的 mean/std 数组直接赋值到 sklearn scaler 的内部属性（`mean_`, `scale_`, `var_`）
- 存储上限 500MB per checkpoint

**4-Agent 团队编排经验**:
- backend-core (5 tasks) + frontend-dev (7 tasks) 可并行启动（无依赖）
- backend-api (3 tasks) + tester (2 tasks) 等 Phase 1 完成后启动
- Agent 会自行创建重复任务 → 需要手动清理保持任务列表干净
- 文件所有权隔离有效防止冲突

**产出**: 后端 6 新文件 + 2 修改文件，前端 6 新文件 + 2 修改文件，4 个测试文件（~60 个测试用例）

---

## 变更日志

> 按时间倒序记录重大变更，格式: `[日期] 类型(范围): 简述`

- `[2026-02-09]` feat(time-series): TSLib 自定义模型管理系统 (上传/加载/预测/验证/删除 + 前端管理页)
- `[2026-02-09]` fix(chat): 修复 SSE 流式响应双重 data: 前缀问题
- `[2026-02-09]` chore(docker): Docker 开发配置优化，添加 profiles 支持
- `[2026-02-08]` refactor(services): 所有服务目录从连字符重命名为下划线
- `[2026-02-08]` refactor(frontend): Chat 组件统一到 features/chat/components/
- `[2026-02-08]` refactor(frontend): chatStore 拆分为 6 个 slice
- `[2026-02-07]` feat(shared): 统一可观测性模块 (metrics + tracing + audit)
- `[2026-02-07]` feat(shared): 零依赖断路器 + HTTP 客户端基类
- `[2026-02-07]` feat(security): 输入验证、速率限制、安全头中间件
- `[2026-02-07]` test: 添加 440+ 后端测试 (安全、基准、契约、集成)
- `[2026-01-30]` feat(chat): 异步任务执行系统 (PostgreSQL + WebSocket + 降级轮询)
- `[2026-01-30]` feat(chat): Agent 系统优化 (路由单例、编排去冗余、工具注册)
- `[2026-01-26]` deploy: Railway 生产环境部署 (user-management 服务)
