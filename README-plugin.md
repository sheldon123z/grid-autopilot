# Grid AutoPilot 文档同步插件

一键检测代码变化并更新项目文档的 Claude Code 插件。

## 功能特性

- **自动检测变化**: 扫描代码中的端口配置、启动命令、API路由
- **智能对比**: 自动对比文档与代码的一致性
- **预览模式**: 先展示变更再执行，确保安全
- **分类更新**: 支持按类型（端口/命令/API）聚焦更新

## 安装

插件已内置在项目 `.claude-plugin/` 目录中，启动 Claude Code 时自动加载。

## 使用方法

### 基本用法

```bash
# 检测并更新所有相关文档
/update-docs

# 仅预览变更，不执行更新
/update-docs --preview

# 仅更新端口相关文档
/update-docs --focus ports

# 仅更新启动命令相关文档
/update-docs --focus startup

# 仅更新 API 相关文档
/update-docs --focus api
```

### 工作流程

1. **检测阶段**: 扫描 `services/*/config.py` 等文件提取配置
2. **对比阶段**: 与文档中的记录对比，识别差异
3. **预览阶段**: 展示将要进行的变更
4. **确认阶段**: 等待用户确认
5. **更新阶段**: 执行文档更新
6. **验证阶段**: 重新检测确认一致性

## 涉及的文档

| 文档 | 内容 | 更新场景 |
|------|------|---------|
| `docs/reference/service-ports.md` | 服务端口参考 | 端口变更 |
| `docs/operations/operations-manual.md` | 运维手册 | 端口/命令变更 |
| `docs/guides/quickstart.md` | 快速开始 | 命令/配置变更 |
| `CLAUDE.md` | 项目概述 | 服务增删/端口 |
| `docs/api/api-specification.md` | API 文档 | 路由变更 |

## 插件结构

```
.claude-plugin/
├── plugin.json          # 插件清单
commands/
├── update-docs.md       # /update-docs 命令
agents/
├── docs-analyzer.md     # 文档分析 Agent
skills/
└── docs-sync/
    ├── SKILL.md         # 同步技能核心
    ├── references/
    │   ├── mapping-rules.md  # 映射规则
    │   └── templates.md      # 更新模板
    └── scripts/
        └── detect-changes.sh # 检测脚本
```

## 组件说明

### `/update-docs` Command

用户入口命令，提供完整的文档同步工作流。

### `docs-analyzer` Agent

智能分析代理，负责:
- 从代码提取配置
- 解析文档内容
- 识别差异并生成报告

### `docs-sync` Skill

提供文档同步的领域知识:
- 代码-文档映射规则
- 更新模板
- 最佳实践

## 手动运行检测脚本

```bash
# 运行全量检测
./skills/docs-sync/scripts/detect-changes.sh --all

# 仅检测端口
./skills/docs-sync/scripts/detect-changes.sh --ports
```

## 注意事项

1. **预览优先**: 默认会先展示变更预览，需确认后才执行
2. **原子更新**: 建议将相关文档更新放在同一个 commit
3. **验证结果**: 更新后运行 `git diff` 检查变更
4. **冲突处理**: 如无法自动更新，会提示手动处理

## 贡献

欢迎提交 Issue 和 PR 改进此插件。

## 许可

MIT License
