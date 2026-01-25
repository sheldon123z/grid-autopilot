# AI 增强 CI/CD 工作流设置指南

本文档介绍如何配置 GitHub Copilot 和 Claude Code 来增强项目的自动化工作流。

## 概述

```
┌─────────────────────────────────────────────────────────────────────┐
│                      AI 增强自动化架构                               │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  定时任务                                                           │
│  ├── 文档自动化 (每月1/15日)                                        │
│  │   └── 生成文档 → 创建PR → Copilot审查 → 自动合并                 │
│  │                                                                   │
│  ├── 技术债务 (每周日)                                              │
│  │   └── 扫描分析 → Claude规划 → Claude实施 → PR → Copilot审查      │
│  │                                                                   │
│  └── 自动合并检查 (每6小时)                                         │
│      └── 检查已审查的自动PR → 合并 → 清理分支                       │
│                                                                     │
│  交互式                                                             │
│  ├── @claude 在 PR/Issue 中提问                                     │
│  └── @copilot 请求代码审查                                          │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

## 前置要求

### 1. GitHub Copilot

- 需要 GitHub Copilot Business 或 Enterprise 订阅
- 或组织启用了 Copilot Code Review 功能

### 2. Claude Code (通过 GitHub App)

- 运行 `claude /install-github-app` 自动配置
- 自动设置 `CLAUDE_CODE_OAUTH_TOKEN` Secret

### 3. 仓库设置

- 启用 GitHub Actions
- 配置 Branch Protection Rules (可选但推荐)

## 配置步骤

### 步骤 1: 安装 Claude Code GitHub App (推荐方式)

```bash
# 在 Claude Code 终端中运行
claude /install-github-app
```

这会自动完成:
- ✅ 安装 GitHub App
- ✅ 配置 `CLAUDE_CODE_OAUTH_TOKEN` Secret
- ✅ 设置必要的权限

### 步骤 1b: 手动配置 (可选)

如果需要使用直接 API Key 而非 OAuth:

```bash
# 在仓库 Settings → Secrets and variables → Actions 中添加:
ANTHROPIC_API_KEY=sk-ant-api03-xxxx...
```

### 步骤 2: 启用 Copilot 自动代码审查

1. 进入仓库 **Settings → Rules → Rulesets**
2. 创建新的 Ruleset:
   - **Name**: `AI-Auto-Review`
   - **Enforcement status**: `Active`
   - **Target branches**: 选择 `develop` 和 `main`
3. 在 **Branch rules** 中启用:
   - ☑️ **Automatically request Copilot code review**
   - ☑️ **Review new pushes** (可选)
   - ☐ **Review draft pull requests** (可选)

### 步骤 3: 配置 Branch Protection (可选但推荐)

1. 进入 **Settings → Branches**
2. 添加 Branch protection rule for `develop`:
   - ☑️ Require a pull request before merging
   - ☑️ Require status checks to pass before merging
   - ☑️ Allow auto-merge
   - ☐ Require approvals (设为0，让自动PR可以合并)

### 步骤 4: 验证配置

```bash
# 手动触发文档自动化工作流
gh workflow run docs-automation.yml

# 手动触发 AI 技术债务修复
gh workflow run ai-tech-debt.yml --field fix_mode=analyze-only

# 查看工作流运行状态
gh run list --workflow=docs-automation.yml
```

## 工作流说明

### 1. 文档自动化 (`docs-automation.yml`)

**触发条件**:
- 定时: 每月1日和15日 9:00 UTC
- 手动: workflow_dispatch

**流程**:
1. 运行文档生成脚本
2. 检测变更并创建分支
3. 提交变更并创建 PR
4. 请求 Copilot 审查
5. 启用自动合并

**新增参数**:
```yaml
inputs:
  auto_merge:    # 是否在审查后自动合并
  use_claude:    # 是否使用 Claude 增强审查
```

### 2. AI 技术债务修复 (`ai-tech-debt.yml`)

**触发条件**:
- 定时: 每周日 2:00 UTC
- 手动: workflow_dispatch
- Issue 分配给 claude

**流程**:
1. 全面扫描代码质量
2. Claude 分析并制定修复计划
3. Claude 实施安全修复
4. Ruff/Black/isort 兜底修复
5. 创建 PR 并请求审查

**参数**:
```yaml
inputs:
  scan_scope:    # full / services-only / shared-only
  fix_mode:      # analyze-only / safe-fixes / aggressive
  target_path:   # 指定扫描路径
```

### 3. Claude 助手 (`claude-assistant.yml`)

**触发条件**:
- PR/Issue 评论中 @claude
- Issue/PR 分配给 claude-code[bot]

**功能**:
- 代码审查
- 问题解答
- 实现建议
- Bug 修复指导

### 4. 自动合并机器人 (`auto-merge-bot.yml`)

**触发条件**:
- PR Review 提交
- Check Suite 完成
- 定时: 每6小时

**功能**:
- 检查带 `automated` 标签的 PR
- 验证所有检查通过
- 自动合并符合条件的 PR
- 清理已合并的分支
- 通知超时未处理的 PR

## 使用示例

### 在 PR 中使用 Copilot

```markdown
@copilot 请审查这个PR的代码变更，特别关注：
1. 性能影响
2. 错误处理
3. 类型安全
```

### 在 PR 中使用 Claude

```markdown
@claude 这个函数的复杂度太高，请帮我重构：
- 拆分为更小的函数
- 保持相同的行为
- 添加适当的类型注解
```

### 手动触发技术债务修复

```bash
# 只分析不修改
gh workflow run ai-tech-debt.yml \
  --field scan_scope=services-only \
  --field fix_mode=analyze-only

# 执行安全修复
gh workflow run ai-tech-debt.yml \
  --field fix_mode=safe-fixes

# 针对特定目录
gh workflow run ai-tech-debt.yml \
  --field target_path=services/isdp/autopilot \
  --field fix_mode=aggressive
```

## 自定义配置

### Copilot 审查指令

编辑 `.github/copilot-instructions.md` 自定义审查规则。

### Claude 项目上下文

编辑 `CLAUDE.md` 提供项目背景信息。

## 故障排除

### Copilot 不自动审查

1. 确认 Ruleset 已激活
2. 检查 PR 目标分支是否在规则范围内
3. 确认组织有 Copilot 订阅

### Claude Action 失败

1. 检查 `ANTHROPIC_API_KEY` Secret 是否配置
2. 确认 API Key 有效且有余额
3. 查看 Action 日志获取详细错误

### 自动合并不工作

1. 确认 Branch Protection 允许 auto-merge
2. 检查 PR 是否有 `automated` 标签
3. 确认所有必需的状态检查已通过

## 安全注意事项

1. **API Key 保护**: 只在 GitHub Secrets 中存储 API Key
2. **代码审查**: AI 修改的代码仍需人工审核重要变更
3. **权限控制**: 限制谁可以触发 workflow_dispatch
4. **自动合并**: 仅对低风险的自动化 PR 启用

## 相关文件

- `.github/workflows/docs-automation.yml` - 文档自动化
- `.github/workflows/ai-tech-debt.yml` - AI 技术债务修复
- `.github/workflows/claude-assistant.yml` - Claude 助手
- `.github/workflows/auto-merge-bot.yml` - 自动合并机器人
- `.github/copilot-instructions.md` - Copilot 审查指令
