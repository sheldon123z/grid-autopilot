## Why

Grid AutoPilot 后端存在严重的数据库管理混乱和架构不一致问题，导致本地开发环境无法正常运行（500 Internal Server Error）。当前存在 4 种不同的数据库管理方式（Alembic、SQL脚本、Docker init.sql、无迁移），配置凭据在不同文件间不一致，35% 的服务存在部署问题。这些问题阻碍了开发效率和系统可维护性，需要立即解决。

## What Changes

### 紧急修复
- 创建 user-management 服务的 `.env` 配置文件，修复数据库连接凭据不匹配问题
- **BREAKING**: 修改 `alembic.ini` 使用环境变量替代硬编码的数据库 URL
- 修改 `alembic/env.py` 支持动态读取 DATABASE_URL 环境变量
- 运行数据库迁移创建缺失的 8 张核心表

### 数据库管理统一
- 将 chat 服务从 SQL 脚本迁移到 Alembic
- 将 digital-twin 服务从 SQL 脚本迁移到 Alembic
- **BREAKING**: 统一 docker-compose.yml 和 docker-compose.dev.yml 的数据库凭据

### 服务完整性修复
- 为 gmcp/fusion 添加 main.py 和 config.py（服务化包装）
- 为 isdp/autopilot 添加 HTTP API 入口点
- 为 isdp/evaluation 添加服务入口点
- 为 isdp/retrieval、risk-check、ticket-gen 添加 requirements.txt

### 容器化补全
- 为 17 个缺失 Dockerfile 的服务添加标准化容器配置
- 统一 Dockerfile 模板（端口、健康检查、用户权限）

### 架构一致性
- 提升 telemetry 共享代码采用率（30% → 100%）
- 提升 error handling 共享代码采用率（40% → 100%）
- 清理未使用的 gRPC proto 文件或启用 gRPC 通信
- 清理未使用的 Kafka 集成代码或启用事件驱动架构

## Capabilities

### New Capabilities
- `unified-db-config`: 统一的数据库配置管理，支持环境变量、多环境切换、读写分离
- `service-containerization`: 标准化的服务容器化模板，包含健康检查、日志配置、安全最佳实践
- `alembic-migration-standard`: 全项目统一的 Alembic 数据库迁移规范和工作流

### Modified Capabilities
- `user-management`: 修改数据库连接配置方式，从硬编码改为环境变量驱动
- `docker-compose`: 统一开发和生产环境的数据库凭据配置

## Impact

### 代码变更
- **services/user_management/**: .env、alembic.ini、alembic/env.py
- **services/isdp/chat/**: 数据库连接配置重构、添加 Alembic
- **services/gmcp/digital_twin/**: 数据库迁移方式变更
- **5 个不完整服务**: 添加 main.py、config.py、requirements.txt
- **17 个服务**: 添加 Dockerfile

### 配置变更
- docker-compose.yml: 数据库凭据可能变更
- docker-compose.dev.yml: 数据库凭据统一为生产格式
- 所有服务的环境变量配置标准化

### 依赖影响
- 需要重新运行数据库迁移
- 现有数据库表结构可能需要重建（开发环境）
- Docker 镜像需要重新构建

### 风险点
- 数据库迁移可能影响现有开发数据（可通过备份缓解）
- 凭据变更需要同步更新所有相关配置
- 服务化包装可能引入 API 变更
