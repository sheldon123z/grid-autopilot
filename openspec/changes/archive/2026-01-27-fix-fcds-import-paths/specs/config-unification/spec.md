# 规格: 配置模式统一

## MODIFIED Requirements

### Requirement: 配置类命名一致性

所有服务必须使用统一的配置类命名：`ServiceConfig` + `get_config()`

#### Scenario: GMCP knowledge 服务配置重命名

- **WHEN** 检查 `services/gmcp/knowledge/config.py`
- **THEN** 使用 `ServiceConfig` 类名（而非 `ServiceSettings`）
- **AND** 提供 `get_config()` 函数

#### Scenario: GMCP data-ingestion 服务配置重命名

- **WHEN** 检查 `services/gmcp/data-ingestion/config.py`
- **THEN** 使用 `ServiceConfig` 类名
- **AND** 提供 `get_config()` 函数

### Requirement: 依赖声明完整性

每个服务目录必须包含 requirements.txt 文件。

#### Scenario: ISDP 服务依赖补充

- **WHEN** 检查 `services/isdp/llm-engine/`, `retrieval/`, `risk-check/`, `ticket-gen/`
- **THEN** 每个目录包含 requirements.txt
- **AND** 列出服务运行所需的所有 Python 依赖

### Requirement: Pydantic 配置标准化

所有服务配置必须使用 pydantic BaseSettings。

#### Scenario: ISDP task-graph 配置迁移

- **WHEN** 检查 `services/isdp/task-graph/config.py`
- **THEN** 使用 `pydantic_settings.BaseSettings` 而非 `@dataclass`
- **AND** 支持环境变量自动加载
