# Commit Message Setup & Configuration

## 概述

本项目根据实际CI/CD工作流完善了Commit Message规范。通过标准化的commit消息，可以：

1. ✅ **自动触发正确的CI/CD流程** - 特定路径变更自动执行对应检查
2. ✅ **自动生成Changelog** - Release时基于commit类型分类
3. ✅ **提高代码可读性** - 清晰的历史记录便于查阅
4. ✅ **团队协作高效** - 统一规范减少沟通成本

## 文件结构

```
grid-autopilot/
├── .copilot-commit-message-instructions.md     # 详细指南
├── .github/
│   ├── COMMIT_QUICK_REFERENCE.md               # 快速参考
│   └── changelog-config.json                    # Changelog配置
```

## 快速开始

### 1️⃣ 查看规范

新开发者建议按顺序查看：

```bash
# 首次了解（3分钟）
cat .github/COMMIT_QUICK_REFERENCE.md

# 详细学习（10分钟）
cat .copilot-commit-message-instructions.md
```

### 2️⃣ 配置编辑器（可选）

#### VSCode配置

编辑 `.vscode/settings.json`：

```json
{
  "conventionalCommits.showEditor": true,
  "conventionalCommits.lineBreak": "\\n\\n"
}
```

#### Git hooks自动检查（可选）

创建 `.git/hooks/commit-msg`：

```bash
#!/bin/bash
# 简单的commit message校验

msg=$(cat "$1")
if ! [[ $msg =~ ^(feat|fix|docs|style|refactor|perf|test|ci|chore)(\(.+\))?:.{1,50} ]]; then
  echo "❌ Invalid commit message format"
  echo "✅ Use: feat(scope): description"
  exit 1
fi
```

### 3️⃣ 执行Commit

#### 最常见的情况

```bash
# 修复某个服务的bug
git commit -m "fix(isdp/autopilot): handle timeout errors correctly"

# 添加新功能
git commit -m "feat(gmcp/topology): add constraint validation"

# 更新文档
git commit -m "docs: update API documentation"
```

#### 复杂变更（带body）

```bash
git commit -m "refactor(shared): upgrade to async/await

- Remove callback patterns
- Add retry mechanism
- Improve error handling

BREAKING CHANGE: Await all async functions now
Closes #456"
```

## CI/CD工作流集成

### 触发规则速查

| 变更位置 | 触发CI | 触发Docker | 说明 |
|---------|--------|-----------|------|
| `services/gmcp/*` | ✅ | ✅ | GMCP服务代码 |
| `services/isdp/*` | ✅ | ✅ | ISDP服务代码 |
| `services/fcds/*` | ✅ | ✅ | FCDS服务代码 |
| `shared/` | ✅ | ✅ | 共享代码库 |
| `tests/` | ✅ | ❌ | 测试代码 |
| `pyproject.toml` | ✅ | ❌ | 依赖定义 |
| `.github/workflows/` | ✅/⚠️ | ❌/⚠️ | CI配置变更 |
| `docs/` | ❌ | ❌ | 文档 |
| `README.md` | ❌ | ❌ | 项目说明 |

### 工作流详情

#### CI工作流 (main/develop push)

```
push to services/
   ↓
Lint (Ruff + Black)
   ↓
Unit Tests
   ↓
Full Test Suite (main only)
   ↓
Integration Tests (develop only)
   ↓
Security Scan (PR only)
```

#### Docker Build (main push + tags)

```
push to services/
   ↓
Check Dockerfile exists
   ↓
Build multi-arch images (amd64, arm64)
   ↓
Push to ghcr.io
```

#### Release (tag push)

```
push tag v*.*.*
   ↓
Generate Changelog (from commits)
   ↓
Create GitHub Release
   ↓
Build all service images
   ↓
Deploy to Staging
   ↓
Notify
```

## Commit Message最佳实践

### ✅ 什么时候写简单commit

```bash
# 当只改一个地方时，只需一行
git commit -m "fix(isdp/autopilot): handle empty responses"
```

### ✅ 什么时候写详细commit

```bash
# 当涉及多个文件、需要说明原因、或有breaking change时
git commit -m "feat(gmcp/vision): implement multi-modal classification

Changes:
- Add Vision Transformer backbone
- Integrate text detection module
- Support batch processing

Performance:
- 2.5x faster on GPU
- 40% memory reduction

Testing:
- Unit tests: 95% coverage
- Integration tests: all passing

Closes #123, Closes #456
Relates-To: #789"
```

### ❌ 常见错误

```bash
# ❌ 缺少type
git commit -m "add new feature"

# ❌ 缺少scope（当有specific service时）
git commit -m "feat: add new parsing module"

# ❌ 主题太长
git commit -m "feat(isdp/autopilot): add advanced intent parsing with transformer models and multi-language support"

# ❌ 中文主题
git commit -m "feat: 添加新功能"

# ❌ 过去式
git commit -m "feat: added new parser"

# ✅ 改正
git commit -m "feat(isdp/autopilot): add intent parsing v2"
```

## Release工作流

### 创建版本发布

```bash
# 1. 确保main分支最新
git checkout main
git pull origin main

# 2. 创建版本标签
git tag -a v1.2.0 -m "Release version 1.2.0"

# 3. 推送标签（自动触发Release工作流）
git push origin v1.2.0
```

### Release工作流会自动执行

1. ✅ 生成Changelog（基于所有commits）
2. ✅ 创建GitHub Release
3. ✅ 构建所有服务镜像
4. ✅ 部署到Staging环境
5. ✅ 发送通知

### Changelog生成规则

根据 `.github/changelog-config.json` 配置，commits被分类为：

- 🚀 Features (feat)
- 🐛 Bug Fixes (fix)
- ♻️ Refactoring (refactor)
- ⚡ Performance (perf)
- 📚 Documentation (docs)
- 🧪 Testing (test)
- 🔧 Configuration (ci, chore, build)
- ⚠️ Breaking Changes

## 团队协作指南

### 代码审查时检查Commit

```bash
# 查看PR中的commits
git log origin/main..origin/feature-branch --oneline

# 检查是否遵循规范
git log --oneline | head -20  # 格式检查
```

### 合并到main前

```bash
# 确保commit message规范
git log main..HEAD --oneline

# 如需修改，使用interactive rebase
git rebase -i origin/main

# 推送到PR
git push origin feature-branch
```

## 常见问题

### Q: 我已经commit了，现在想改message怎么办？

```bash
# 修改最后一个commit
git commit --amend -m "correct message"

# 强制推送（仅限还未merge的分支）
git push origin feature-branch --force-with-lease
```

### Q: 如何规范化历史commits？

```bash
# Interactive rebase（仅在push前）
git rebase -i HEAD~5  # 修改最后5个commits
```

### Q: Changelog没有包含我的commits怎么办？

检查以下几点：

1. ✅ Commit类型是否正确（feat, fix, docs等）
2. ✅ Commit message格式是否遵循规范
3. ✅ Commit是否被标记为ignore（如 "skip-changelog" label）

### Q: 可以不按规范提交吗？

❌ 不推荐。原因：

- 破坏Changelog自动生成
- 难以追踪问题根源
- 降低代码可读性
- CI/CD流程可能无法正确触发

## 工具和扩展

### 推荐VSCode扩展

```json
{
  "recommendations": [
    "vivaxy.vscode-conventional-commits",
    "amodio.gitblame",
    "eamodio.gitlens"
  ]
}
```

### Git配置优化

```bash
# 默认编辑器设为nano或vim
git config --global core.editor "nano"

# 配置commit模板
git config --global commit.template ~/.gitmessage
```

## 相关文件

| 文件 | 用途 |
|------|------|
| `.copilot-commit-message-instructions.md` | 详细规范 |
| `.github/COMMIT_QUICK_REFERENCE.md` | 快速查询 |
| `.github/changelog-config.json` | Release Changelog配置 |
| `.github/workflows/ci.yml` | CI工作流 |
| `.github/workflows/docker-build.yml` | Docker构建 |
| `.github/workflows/release.yml` | Release工作流 |

## 快速命令速查

```bash
# 查看规范
cat .github/COMMIT_QUICK_REFERENCE.md

# 查看详细指南
cat .copilot-commit-message-instructions.md

# 查看工作流配置
cat .github/changelog-config.json

# 查看最近的commits
git log --oneline -10

# 验证commit格式
git log --oneline -5 | grep -E '^[a-f0-9]+ (feat|fix|docs|style|refactor|perf|test|ci|chore)(\(.+\))?:'
```

## 支持和反馈

如有问题或改进建议：

1. 查阅 `.github/COMMIT_QUICK_REFERENCE.md`
2. 参考 `.copilot-commit-message-instructions.md` 详细指南
3. 向项目团队反馈

---

**记住**：好的commit message是项目长期可维护的基础！ 🎯
