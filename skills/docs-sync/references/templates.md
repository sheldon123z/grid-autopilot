# Documentation Update Templates

Templates for updating various documentation sections consistently.

## Port Table Row Templates

### service-ports.md Format

```markdown
| Port | Service | API Path | Description |
|------|---------|----------|-------------|
| {port} | {service-name} | {api-path} | {description} |
```

Example:
```markdown
| 8102 | isdp-chat | `/api/v1/chat` | Chat/dialogue service (SSE) |
```

### CLAUDE.md Service List Format

```markdown
| 平台 | 服务名称 | 端口 | 状态 | 核心功能 |
|------|---------|------|------|---------|
| **{platform}** | {service} | {port} | {status} | {function} |
```

Example:
```markdown
| **ISDP** | chat | 8110 | OK | 对话驱动 Agent 引擎 |
```

## Command Example Templates

### Quickstart Service Startup

```markdown
# Start individual service
cd services/{platform}/{service} && uvicorn main:app --port {port} --reload
```

Example:
```markdown
cd services/isdp/chat && uvicorn main:app --port 8102 --reload
```

### Docker Compose Format

```yaml
{service-name}:
  build: ./services/{platform}/{service}
  ports:
    - "{port}:{port}"
  environment:
    - PORT={port}
```

## Section Headers

### Service Sections in service-ports.md

```markdown
## ISDP Services (Intelligent Scheduling Decision Platform)

| Port | Service | API Path | Description |
|------|---------|----------|-------------|
{isdp-rows}

## FCDS Services (Fault Collaborative Decision System)

| Port | Service | API Path | Description |
|------|---------|----------|-------------|
{fcds-rows}

## GMCP Services (Grid Multimodal Cognition Platform)

| Port | Service | API Path | Description |
|------|---------|----------|-------------|
{gmcp-rows}
```

## Change Report Templates

### Summary Section

```markdown
# 文档一致性分析报告

**生成时间**: {timestamp}
**扫描范围**: {scope}

## 概要

| 类别 | 总数 | 一致 | 需更新 |
|------|------|------|--------|
| 端口配置 | {total} | {ok} | {update} |
| 启动命令 | {total} | {ok} | {update} |
| API 路由 | {total} | {ok} | {update} |
```

### Discrepancy Table

```markdown
## 端口配置差异

| 服务 | 代码端口 | 文档端口 | 状态 | 涉及文档 |
|------|---------|---------|------|---------|
| {service} | {code_port} | {doc_port} | {status} | {affected_docs} |
```

Status values:
- `OK` - 一致
- `MISMATCH` - 端口不匹配
- `MISSING_IN_DOCS` - 代码有但文档缺失
- `DEPRECATED` - 文档有但代码已删除

### Action Items

```markdown
## 建议操作

### 高优先级
1. [ ] 更新 `{file}` 第 {line} 行: {old_value} → {new_value}

### 中优先级
2. [ ] 在 `{file}` 添加新服务 {service} 的文档

### 低优先级
3. [ ] 清理 `{file}` 中已废弃的 {service} 条目
```

## Commit Message Templates

### Port Update Commit

```
docs: sync service ports with code configuration

Updated ports in documentation to match current config:
- {service1}: {old_port} → {new_port}
- {service2}: {old_port} → {new_port}

Files updated:
- docs/reference/service-ports.md
- CLAUDE.md
```

### New Service Documentation

```
docs: add documentation for {service-name}

Added {service-name} to service documentation:
- Port: {port}
- API Path: {api-path}
- Description: {description}

Files updated:
- docs/reference/service-ports.md
- CLAUDE.md
- docs/guides/quickstart.md
```

### Command Update

```
docs: update startup commands in quickstart guide

Synchronized startup commands with current Makefile targets:
- Updated service startup examples
- Added new make targets documentation

Files updated:
- docs/guides/quickstart.md
- docs/reference/service-ports.md
```
