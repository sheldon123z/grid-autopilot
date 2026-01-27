# Grid AutoPilot 开发指南

本指南面向希望深入了解 Grid AutoPilot 项目并贡献代码的开发者。您将学习项目架构、开发流程、代码规范和最佳实践。

## 学习目标

完成本指南后,您将能够:

- 理解 Grid AutoPilot 的整体架构和各模块职责
- 配置开发环境并进行高效开发
- 遵循项目代码规范编写高质量代码
- 编写完善的单元测试和集成测试
- 使用调试工具排查问题
- 提交符合规范的代码变更

## 预计时间

- 快速浏览: 30 分钟
- 深入学习: 2-3 小时
- 实践开发: 根据具体任务

## 项目架构

### 架构总览

Grid AutoPilot 采用**微服务架构**,包含三大核心子系统:

```
┌─────────────────────────────────────────────────────────┐
│                    Grid AutoPilot                       │
├─────────────────────────────────────────────────────────┤
│                                                         │
│  ┌─────────────┐  ┌──────────────┐  ┌──────────────┐  │
│  │    GMCP     │  │     ISDP     │  │     FCDS     │  │
│  │  多模态认知  │  │  智能调度决策 │  │  故障协同处置 │  │
│  └─────────────┘  └──────────────┘  └──────────────┘  │
│         │                 │                 │          │
│         └─────────────────┴─────────────────┘          │
│                           │                            │
│                   ┌───────┴────────┐                   │
│                   │  Shared Modules │                   │
│                   │   (公共组件)     │                   │
│                   └────────────────┘                   │
└─────────────────────────────────────────────────────────┘
```

### 目录结构详解

```
grid-autopilot/
├── services/                    # 微服务目录
│   ├── gmcp/                   # 电网多模态认知平台 (GMCP)
│   │   ├── data-ingestion/     # 数据接入服务
│   │   │   ├── adapters/       # 协议适配器 (IEC104, MQTT, CDC)
│   │   │   ├── processors/     # 数据处理器
│   │   │   ├── quality/        # 数据质量管理
│   │   │   ├── publishers/     # 数据发布器
│   │   │   ├── api/            # REST API
│   │   │   ├── main.py         # 服务入口
│   │   │   └── config.py       # 配置管理
│   │   ├── time-series/        # 时序分析服务
│   │   ├── vision/             # 视觉识别服务
│   │   ├── nlp/                # 文本理解服务
│   │   ├── topology/           # 拓扑建模服务 (GNN)
│   │   ├── consistency/        # 图实校验服务
│   │   ├── knowledge/          # 知识图谱服务 (Neo4j)
│   │   └── digital-twin/       # 数字孪生服务
│   ├── isdp/                   # 智能调度决策平台 (ISDP)
│   │   ├── llm-engine/         # 调度大模型服务 (Qwen2.5)
│   │   ├── retrieval/          # 知识检索服务 (RAG)
│   │   ├── scheduling/         # 计划编排服务 (LangGraph)
│   │   ├── risk-check/         # 风险校核服务
│   │   ├── ticket-gen/         # 票据生成服务
│   │   ├── task-graph/         # 任务图谱服务
│   │   ├── autopilot/          # 自主巡航服务
│   │   └── human-ai/           # 人机协同服务
│   └── fcds/                   # 故障协同处置系统 (FCDS)
│       ├── alarm-fusion/       # 告警汇聚服务 (CEP)
│       ├── situation/          # 态势感知服务 (ST-GNN)
│       ├── diagnosis/          # 故障诊断服务
│       ├── decision/           # 处置决策服务 (MAPPO)
│       ├── evaluation/         # 方案评估服务
│       ├── explanation/        # 方案解释服务
│       └── execution/          # 执行监控服务
│
├── shared/                      # 共享代码库
│   ├── models/                 # 数据模型 (Pydantic)
│   │   ├── base.py             # 基础模型类
│   │   ├── equipment.py        # 设备模型
│   │   ├── measurement.py      # 量测数据模型
│   │   ├── topology.py         # 拓扑模型
│   │   └── event.py            # 事件模型
│   ├── schemas/                # 数据Schema (Avro)
│   │   ├── scada_raw.avsc      # SCADA原始数据
│   │   ├── pmu_raw.avsc        # PMU同步相量
│   │   └── ...
│   ├── proto/                  # gRPC 协议定义
│   │   ├── common/             # 公共类型
│   │   ├── data_ingestion/     # 数据接入协议
│   │   ├── time_series/        # 时序分析协议
│   │   └── ...
│   ├── utils/                  # 工具函数
│   │   ├── kafka.py            # Kafka 客户端
│   │   ├── logging.py          # 日志配置
│   │   ├── metrics.py          # Prometheus 指标
│   │   └── config.py           # 配置加载器
│   ├── llm/                    # LLM Provider 统一接口
│   │   ├── provider.py         # 抽象基类
│   │   ├── config.py           # 配置管理
│   │   ├── factory.py          # Provider工厂
│   │   └── providers/          # 具体实现
│   │       ├── vllm_provider.py    # 本地vLLM
│   │       └── api_provider.py     # OpenAI/Anthropic API
│   └── agent/                  # Agent 框架
│       ├── base.py             # Agent基类
│       ├── tools/              # Tool系统
│       ├── memory/             # Memory系统
│       └── executor.py         # ReAct执行引擎
│
├── infrastructure/              # 基础设施配置
│   ├── k8s/                    # Kubernetes YAML
│   │   ├── base/               # 基础配置
│   │   └── overlays/           # 环境覆盖 (dev/prod)
│   ├── docker/                 # Docker配置
│   │   └── docker-compose.dev.yml
│   └── helm/                   # Helm Charts
│
├── tests/                       # 测试代码
│   ├── unit/                   # 单元测试
│   ├── integration/            # 集成测试
│   └── e2e/                    # 端到端测试
│
├── configs/                     # 配置文件
│   ├── dev/                    # 开发环境配置
│   ├── staging/                # 预发布环境配置
│   └── prod/                   # 生产环境配置
│
├── scripts/                     # 工具脚本
│   ├── generate_sample_data.py # 生成测试数据
│   ├── setup_databases.py      # 初始化数据库
│   └── deploy.sh               # 部署脚本
│
├── docs/                        # 文档
│   ├── guides/                 # 教程指南
│   ├── api/                    # API文档
│   └── architecture/           # 架构文档
│
├── pyproject.toml              # Python项目配置
├── Makefile                    # Make命令
├── CLAUDE.md                   # Claude 指令文档
└── TODO.md                     # 任务清单
```

### 服务依赖关系

```
数据流向:

SCADA/PMU/台账
      ↓
data-ingestion ──┬──▶ time-series ──┐
                 │                   │
                 ├──▶ vision ────────┼──▶ topology (GNN)
                 │                   │         │
                 └──▶ nlp ───────────┘         │
                                               ↓
                                         consistency
                                               │
                                         ┌─────┴─────┐
                                         ↓           ↓
                                     knowledge   digital-twin
                                         │           │
                      ┌──────────────────┴───────────┤
                      ↓                              ↓
                  llm-engine ◀──▶ retrieval      situation
                      ↓                              ↓
                  scheduling                     diagnosis
                      ↓                              ↓
                  risk-check                     decision
                      ↓                              ↓
                  ticket-gen                    execution
```

**关键依赖说明**:

1. **数据接入层** - `data-ingestion` 是所有服务的数据源
2. **感知层** - `time-series`, `vision`, `nlp` 并行处理多模态数据
3. **认知层** - `topology` (GNN) 融合多模态特征构建电网图
4. **知识层** - `knowledge` (Neo4j) 存储领域知识,`digital-twin` 维护数字孪生模型
5. **决策层** - `llm-engine` + `retrieval` 实现智能调度
6. **故障处置** - `situation` → `diagnosis` → `decision` → `execution` 闭环

## 开发环境配置

### 虚拟环境管理

推荐使用 `venv` 或 `conda`:

```bash
# 方式1: venv (推荐)
python -m venv .venv
source .venv/bin/activate  # macOS/Linux
.venv\Scripts\activate     # Windows

# 方式2: conda
conda create -n grid-autopilot python=3.11
conda activate grid-autopilot
```

### 依赖安装策略

根据您的开发需求选择安装范围:

```bash
# 完整安装(推荐,包含所有功能)
pip install -e ".[all]"

# 最小安装(仅核心依赖)
pip install -e .

# 按需安装
pip install -e ".[dev]"     # 开发工具
pip install -e ".[ml]"      # 机器学习库
pip install -e ".[llm]"     # LLM相关
pip install -e ".[db]"      # 数据库客户端

# 组合安装
pip install -e ".[dev,db]"  # 开发 + 数据库
```

### IDE 配置

#### VS Code 配置

创建 `.vscode/settings.json`:

```json
{
  "python.defaultInterpreterPath": ".venv/bin/python",
  "python.linting.enabled": true,
  "python.linting.ruffEnabled": true,
  "python.linting.mypyEnabled": true,
  "python.formatting.provider": "black",
  "editor.formatOnSave": true,
  "editor.codeActionsOnSave": {
    "source.organizeImports": true
  },
  "files.exclude": {
    "**/__pycache__": true,
    "**/*.pyc": true,
    ".pytest_cache": true,
    ".mypy_cache": true
  },
  "[python]": {
    "editor.rulers": [100],
    "editor.tabSize": 4
  }
}
```

#### PyCharm 配置

1. **解释器设置**: Settings → Project → Python Interpreter → 选择 `.venv`
2. **代码风格**: Settings → Editor → Code Style → Python → Line length: 100
3. **工具集成**:
   - Tools → Black → Enable on save
   - Tools → External Tools → 配置 Ruff, MyPy

### Pre-commit Hooks

项目使用 pre-commit 确保代码质量:

```bash
# 安装 hooks
pre-commit install

# 手动运行检查
pre-commit run --all-files

# 跳过 hooks (不推荐)
git commit --no-verify
```

`.pre-commit-config.yaml` 配置的检查项:

- **black** - 代码格式化
- **isort** - import 排序
- **ruff** - Linting 检查
- **mypy** - 类型检查
- **trailing-whitespace** - 删除尾随空格
- **end-of-file-fixer** - 文件末尾换行

## 代码规范

### Python 代码风格

遵循 **PEP 8** 标准,使用 **Black** 格式化:

```python
# 示例:良好的代码风格

from typing import Optional
import logging

from pydantic import BaseModel, Field

from shared.models.base import TimestampedModel
from shared.utils.kafka import KafkaProducer


logger = logging.getLogger(__name__)


class MeasurementData(TimestampedModel):
    """量测数据模型

    表示从SCADA系统接收的遥测数据点。

    Attributes:
        point_id: 测点ID
        value: 测量值
        quality: 数据质量 (0-100)
        timestamp: 采集时间戳
    """

    point_id: str = Field(..., description="测点唯一标识")
    value: float = Field(..., description="测量值")
    quality: int = Field(ge=0, le=100, description="数据质量")

    class Config:
        json_schema_extra = {
            "example": {
                "point_id": "STA001_U_A",
                "value": 220.5,
                "quality": 98,
                "timestamp": "2026-01-04T10:30:00Z"
            }
        }


async def process_measurement(
    data: MeasurementData,
    producer: KafkaProducer,
    topic: str = "measurements.processed"
) -> bool:
    """处理量测数据并发送到Kafka

    Args:
        data: 量测数据对象
        producer: Kafka生产者实例
        topic: 目标topic名称

    Returns:
        处理成功返回True,否则返回False

    Raises:
        ValueError: 数据质量不达标时抛出
    """
    if data.quality < 80:
        raise ValueError(f"Data quality too low: {data.quality}")

    try:
        await producer.send(topic, data.model_dump())
        logger.info(f"Processed measurement: {data.point_id}")
        return True
    except Exception as e:
        logger.error(f"Failed to send measurement: {e}")
        return False
```

**关键规范**:

- **行长度**: 最多 100 字符
- **Docstring**: 使用 Google 风格
- **类型注解**: 所有函数参数和返回值
- **命名规范**:
  - 类名: `PascalCase`
  - 函数/变量: `snake_case`
  - 常量: `UPPER_SNAKE_CASE`
  - 私有成员: `_leading_underscore`

### Git 提交规范

使用 **Conventional Commits** 规范:

```bash
# 格式
<type>(<scope>): <subject>

<body>

<footer>
```

**Type 类型**:

| Type | 用途 | 示例 |
|------|------|------|
| `feat` | 新功能 | `feat(gmcp): add IEC 61850 adapter` |
| `fix` | Bug修复 | `fix(isdp): resolve null pointer in scheduling` |
| `docs` | 文档更新 | `docs(api): update data ingestion API spec` |
| `style` | 代码格式 | `style: format with black` |
| `refactor` | 重构 | `refactor(topology): optimize GNN model structure` |
| `perf` | 性能优化 | `perf(llm): reduce inference latency by 30%` |
| `test` | 测试相关 | `test(fcds): add unit tests for alarm fusion` |
| `chore` | 构建/工具 | `chore: update dependencies` |

**完整示例**:

```bash
git commit -m "feat(gmcp): implement PMU data adapter

Add support for IEEE C37.118 protocol to ingest PMU synchrophasor data.

- Implement PMU protocol parser
- Add data validation and alignment
- Support both configuration and data frames
- Add unit tests with 85% coverage

Closes #123"
```

### API 设计规范

使用 **RESTful** 风格:

```python
# services/gmcp/data_ingestion/api/v1/routes.py

from fastapi import APIRouter, HTTPException, status
from typing import List

from shared.models.measurement import MeasurementData
from ..service import DataIngestionService


router = APIRouter(prefix="/api/v1", tags=["ingestion"])


@router.post(
    "/ingest/scada",
    response_model=dict,
    status_code=status.HTTP_201_CREATED,
    summary="接收SCADA数据",
    description="接收并处理来自SCADA系统的遥测数据"
)
async def ingest_scada_data(
    data: List[MeasurementData],
    service: DataIngestionService = Depends(get_service)
):
    """接收SCADA数据

    接收一批遥测数据点,进行质量检查和标准化处理后发送到消息队列。

    Request Body:
        data: 测点数据列表

    Returns:
        {
            "accepted": 950,
            "rejected": 50,
            "quality_avg": 0.96
        }

    Raises:
        400: 数据格式错误
        500: 服务内部错误
    """
    try:
        result = await service.process_scada_data(data)
        return result
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
```

**REST API 规范**:

- **URL 命名**: 小写,使用连字符 `/api/v1/data-ingestion`
- **HTTP 方法**: GET (查询), POST (创建), PUT (更新), DELETE (删除)
- **状态码**: 200 (成功), 201 (创建), 400 (客户端错误), 500 (服务端错误)
- **版本管理**: URL 路径中包含版本 `/api/v1/`

## 测试指南

### 测试策略

Grid AutoPilot 采用**测试金字塔**策略:

```
       /\
      /  \     E2E Tests (10%)
     /────\    关键用户场景
    /      \
   /────────\  Integration Tests (30%)
  /          \ 服务间集成
 /────────────\
/  Unit Tests  \ Unit Tests (60%)
\   (60%)      / 函数和类级别
 \────────────/
```

### 单元测试

测试单个函数或类的行为:

```python
# tests/unit/gmcp/test_data_quality.py

import pytest
from datetime import datetime

from services.gmcp.data_ingestion.quality.checker import QualityChecker
from shared.models.measurement import MeasurementData


@pytest.fixture
def quality_checker():
    """创建质量检查器实例"""
    return QualityChecker(min_quality=80, outlier_threshold=3.0)


@pytest.fixture
def valid_measurement():
    """创建有效的测量数据"""
    return MeasurementData(
        point_id="TEST_001",
        value=220.5,
        quality=95,
        timestamp=datetime.now()
    )


@pytest.fixture
def invalid_measurement():
    """创建无效的测量数据(质量过低)"""
    return MeasurementData(
        point_id="TEST_002",
        value=220.5,
        quality=60,
        timestamp=datetime.now()
    )


class TestQualityChecker:
    """数据质量检查器测试套件"""

    def test_validate_quality_pass(self, quality_checker, valid_measurement):
        """测试质量检查通过的情况"""
        result = quality_checker.validate(valid_measurement)
        assert result.is_valid is True
        assert result.quality_score >= 0.8

    def test_validate_quality_fail(self, quality_checker, invalid_measurement):
        """测试质量检查失败的情况"""
        result = quality_checker.validate(invalid_measurement)
        assert result.is_valid is False
        assert "quality too low" in result.reason.lower()

    def test_detect_outlier(self, quality_checker):
        """测试异常值检测"""
        # 创建正常数据和一个异常值
        normal_data = [
            MeasurementData(point_id=f"TEST_{i}", value=220.0 + i*0.1, quality=95)
            for i in range(10)
        ]
        outlier = MeasurementData(point_id="TEST_OUTLIER", value=500.0, quality=95)

        # 检测异常
        result = quality_checker.detect_outliers(normal_data + [outlier])

        assert len(result.outliers) == 1
        assert result.outliers[0].point_id == "TEST_OUTLIER"

    @pytest.mark.parametrize("quality,expected", [
        (100, True),
        (80, True),
        (79, False),
        (0, False),
    ])
    def test_quality_threshold(self, quality_checker, quality, expected):
        """参数化测试不同质量阈值"""
        data = MeasurementData(
            point_id="TEST", value=220.0, quality=quality
        )
        result = quality_checker.validate(data)
        assert result.is_valid == expected
```

**运行单元测试**:

```bash
# 运行所有单元测试
make test

# 运行特定文件
pytest tests/unit/gmcp/test_data_quality.py -v

# 运行特定测试
pytest tests/unit/gmcp/test_data_quality.py::TestQualityChecker::test_validate_quality_pass -v

# 查看覆盖率
make test-cov
```

### 集成测试

测试多个组件协同工作:

```python
# tests/integration/gmcp/test_data_ingestion_flow.py

import pytest
import asyncio
from testcontainers.kafka import KafkaContainer

from services.gmcp.data_ingestion.main import create_app
from shared.utils.kafka import KafkaProducer, KafkaConsumer


@pytest.fixture(scope="module")
def kafka_container():
    """启动Kafka容器用于测试"""
    with KafkaContainer() as kafka:
        yield kafka


@pytest.fixture
async def app(kafka_container):
    """创建测试应用"""
    app = create_app(
        kafka_bootstrap_servers=kafka_container.get_bootstrap_server()
    )
    yield app


@pytest.mark.integration
async def test_scada_data_flow_e2e(app, kafka_container):
    """端到端测试:SCADA数据从接入到发送Kafka"""
    # 1. 准备测试数据
    test_data = [
        {
            "point_id": f"TEST_{i}",
            "value": 220.0 + i,
            "quality": 95,
            "timestamp": "2026-01-04T10:30:00Z"
        }
        for i in range(10)
    ]

    # 2. 创建Kafka消费者监听输出
    consumer = KafkaConsumer(
        topics=["scada.processed"],
        bootstrap_servers=kafka_container.get_bootstrap_server()
    )

    # 3. 调用API发送数据
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.post("/api/v1/ingest/scada", json=test_data)
        assert response.status_code == 201
        result = response.json()
        assert result["accepted"] == 10

    # 4. 验证Kafka中收到消息
    messages = []
    async for msg in consumer:
        messages.append(msg)
        if len(messages) >= 10:
            break

    assert len(messages) == 10
    assert all(msg["quality"] >= 80 for msg in messages)
```

**运行集成测试**:

```bash
# 运行集成测试
make test-integration

# 或手动运行
pytest tests/integration -v
```

### 覆盖率要求

| 测试类型 | 覆盖率要求 | 检查命令 |
|---------|----------|---------|
| 单元测试 | >= 80% | `make test-cov` |
| 集成测试 | >= 60% | `pytest tests/integration --cov` |
| E2E测试 | 关键路径100% | `make test-e2e` |

## 调试技巧

### 日志调试

使用统一的日志系统:

```python
import logging

# 获取logger
logger = logging.getLogger(__name__)

# 不同级别的日志
logger.debug("详细调试信息")
logger.info("正常运行信息")
logger.warning("警告信息")
logger.error("错误信息")
logger.exception("异常信息(包含堆栈)")

# 结构化日志
logger.info(
    "Processing measurement",
    extra={
        "point_id": "STA001_U_A",
        "value": 220.5,
        "quality": 95
    }
)
```

**查看日志**:

```bash
# 实时查看服务日志
tail -f logs/gmcp-data-ingestion.log

# 查看Docker容器日志
docker logs -f grid-autopilot-postgres

# 搜索错误日志
grep -i error logs/*.log
```

### 远程调试

使用 `debugpy` 进行远程调试:

```python
# 在代码中添加断点
import debugpy

debugpy.listen(("0.0.0.0", 5678))
print("Waiting for debugger attach...")
debugpy.wait_for_client()
debugpy.breakpoint()

# 正常代码
```

VS Code 配置 `.vscode/launch.json`:

```json
{
  "version": "0.2.0",
  "configurations": [
    {
      "name": "Python: Remote Attach",
      "type": "python",
      "request": "attach",
      "connect": {
        "host": "localhost",
        "port": 5678
      },
      "pathMappings": [
        {
          "localRoot": "${workspaceFolder}",
          "remoteRoot": "."
        }
      ]
    }
  ]
}
```

### 性能分析

使用 `py-spy` 进行性能分析:

```bash
# 安装 py-spy
pip install py-spy

# 采样分析运行中的程序
py-spy top --pid <PID>

# 生成火焰图
py-spy record -o profile.svg --pid <PID>

# 分析特定脚本
py-spy record -o profile.svg -- python -m services.gmcp.topology.train
```

## 常见开发任务

### 添加新的API端点

1. **定义数据模型** (`shared/models/`)
2. **实现业务逻辑** (`services/.../service.py`)
3. **添加API路由** (`services/.../api/v1/routes.py`)
4. **编写测试** (`tests/unit/`, `tests/integration/`)
5. **更新文档** (`docs/api/`)

### 添加新的微服务

1. **创建服务目录** (`services/gmcp/new-service/`)
2. **实现服务逻辑**
3. **配置依赖** (`requirements.txt`)
4. **编写 Dockerfile**
5. **添加 K8s 配置** (`infrastructure/k8s/`)
6. **更新 Makefile**

### 更新数据库Schema

1. **修改模型** (`shared/models/`)
2. **生成迁移** (`make migrate-new`)
3. **审查迁移脚本** (`alembic/versions/`)
4. **执行迁移** (`make migrate`)
5. **更新测试数据**

## 获取帮助

- 查看 [TODO.md](/Users/zhengxiaodong/exps/grid-autopilot/TODO.md) 了解任务清单
- 查看 [CLAUDE.md](/Users/zhengxiaodong/exps/grid-autopilot/CLAUDE.md) 了解项目指令
- 搜索 GitHub Issues
- 在团队 Slack 频道提问

祝开发顺利!
