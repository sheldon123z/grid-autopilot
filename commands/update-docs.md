---
name: update-docs
description: 检测代码变化并同步更新项目文档。自动对比服务端口、启动命令、API路由等与文档的一致性，生成变更预览后更新。
argument-hint: "[--preview | --all | --focus <ports|startup|api>]"
allowed-tools: ["Read", "Write", "Edit", "Grep", "Glob", "Bash", "Task"]
---

# Grid AutoPilot 文档同步命令

执行文档与代码的一致性检查和同步更新。

## 执行流程

### Step 1: 检测代码中的配置信息

扫描以下代码位置获取当前配置:

**服务端口配置**:
- `services/*/config.py` - 查找 `port.*Field.*default=\d+`
- `services/*/*/config.py` - 嵌套服务配置

**启动命令**:
- `Makefile` - 查找 target 定义
- `scripts/*.sh` - 启动脚本

**API 路由**:
- `services/*/main.py` - 查找 `app.include_router` 和路由前缀
- `services/*/*/routes/*.py` - 路由定义

### Step 2: 读取文档中的信息

读取以下文档获取当前记录的配置:

| 文档 | 检查内容 |
|------|---------|
| `docs/reference/service-ports.md` | 服务端口表格 |
| `docs/operations/operations-manual.md` | 运维端口列表 |
| `docs/guides/quickstart.md` | 启动命令示例 |
| `CLAUDE.md` | 服务清单表格 |
| `docs/api/api-specification.md` | API 端点定义 |

### Step 3: 生成变更报告

对比代码与文档，识别以下差异类型:

```
## 变更报告

### 端口变更
| 服务 | 代码端口 | 文档端口 | 状态 |
|------|---------|---------|------|
| isdp-chat | 8102 | 8102 | OK |
| fcds-alarm | 8104 | 8020 | 需更新 |

### 启动命令变更
- [ ] Makefile 中新增 target: `dev-fcds`
- [ ] quickstart.md 缺少该命令说明

### API 路由变更
- [ ] /api/v1/new-endpoint 未在文档中记录
```

### Step 4: 用户确认

展示变更预览，等待用户确认:

```
检测到以下文档需要更新:
1. docs/reference/service-ports.md - 2 处端口变更
2. docs/operations/operations-manual.md - 3 处端口变更
3. CLAUDE.md - 1 处服务清单变更

是否继续更新? [Y/n]
```

### Step 5: 执行更新

确认后，使用 Edit 工具更新各文档的对应章节:

1. **端口表格更新**: 匹配表格行，更新端口列
2. **命令示例更新**: 更新代码块中的命令
3. **服务清单更新**: 更新 Markdown 表格

### Step 6: 验证和报告

更新完成后:
1. 重新扫描验证一致性
2. 输出更新摘要
3. 提示用户检查 git diff

## 参数说明

| 参数 | 说明 |
|------|------|
| `--preview` | 仅生成变更报告，不执行更新 |
| `--all` | 全量扫描所有文档类型 |
| `--focus ports` | 仅检查端口相关文档 |
| `--focus startup` | 仅检查启动命令相关文档 |
| `--focus api` | 仅检查 API 相关文档 |

## 使用示例

```bash
# 基本用法 - 检测并更新
/update-docs

# 仅预览变更
/update-docs --preview

# 仅更新端口相关文档
/update-docs --focus ports
```

## 代码-文档映射规则

参考 `skills/docs-sync/references/mapping-rules.md` 获取完整映射规则。

## 注意事项

- 更新前会创建变更预览，需用户确认后才执行
- 对于复杂的表格结构，使用精确的正则匹配避免误改
- 更新后建议运行 `git diff` 检查变更
- 如果检测到冲突或无法自动更新，会提示手动处理
