# 📝 Commit Message Quick Reference

快速查询正确的commit格式。详细指南见 [.copilot-commit-message-instructions.md](.copilot-commit-message-instructions.md)

## 基本格式（50字内）

```
<type>(<scope>): <subject>
```

## Type速查

| Type | 说明 | 触发CI | 触发Docker |
|------|------|--------|-----------|
| `feat` | 新功能 | ✅ | ✅ |
| `fix` | Bug修复 | ✅ | ✅ |
| `refactor` | 重构 | ✅ | ✅ |
| `perf` | 性能优化 | ✅ | ✅ |
| `test` | 测试 | ✅ | ❌ |
| `docs` | 文档 | ❌ | ❌ |
| `style` | 代码风格 | ✅ | ❌ |
| `ci` | CI/CD配置 | ✅ | ❌ |
| `chore` | 工具/依赖 | ✅ | ❌ |

## Scope速查

### GMCP服务
```
gmcp/data-ingestion, gmcp/time-series, gmcp/vision, gmcp/nlp
gmcp/topology, gmcp/consistency, gmcp/knowledge
```

### ISDP服务
```
isdp/llm-engine, isdp/retrieval, isdp/scheduling
isdp/risk-check, isdp/ticket-gen, isdp/autopilot
isdp/human-ai, isdp/task-graph
```

### FCDS服务
```
fcds/alarm-fusion, fcds/situation, fcds/diagnosis
fcds/decision, fcds/evaluation, fcds/explanation, fcds/execution
```

### 其他
```
shared, test, ci, build
```

## 一句话示例

### ✅ 做得好
```bash
feat(isdp/autopilot): add intent parsing v2 module
fix(fcds/diagnosis): handle null values in time-series data
refactor(shared): migrate to async-await pattern
test(gmcp/topology): add validation tests
docs: update deployment guide
```

### ❌ 不要这样
```bash
fixed bug                          # 缺少type和scope
feat: 添加新功能                    # 不要用中文主题
feat(isdp/autopilot): add intent parsing v2 module for better performance and accuracy improvements
                                   # 主题太长，应该用body说明
```

## 需要详情时加body

```bash
git commit -m "feat(isdp/autopilot): add intent parsing v2

- Implement transformer-based parser
- Add multi-language support
- Improve accuracy from 92% to 96%

Closes #234"
```

## Breaking Changes

```bash
git commit -m "refactor(shared): upgrade config schema

BREAKING CHANGE: Old schema no longer supported. See migration guide.

Closes #123"
```

## 发布版本标签

```bash
git tag -a v1.2.0 -m "Release version 1.2.0"
git push origin v1.2.0
# 自动触发Release工作流 → Changelog + Docker镜像 + Staging部署
```

## 提交前检查

- [ ] type正确（feat/fix/docs等）
- [ ] scope准确（如有）
- [ ] 主题< 50字
- [ ] 命令式语态（add不是added）
- [ ] 本地测试通过
- [ ] 关联issue？（Closes #xxx）

## 快速命令

```bash
# 修复bug
git commit -m "fix(service-name): brief description"

# 新功能
git commit -m "feat(service-name): brief description"

# 重构
git commit -m "refactor(service-name): brief description"

# 文档
git commit -m "docs: brief description"

# 依赖更新
git commit -m "chore: update dependencies"

# 创建版本标签（触发发布）
git tag -a v1.2.3 -m "Release 1.2.3"
git push origin v1.2.3
```

## 工作流速查

| 操作 | 触发 | 说明 |
|------|------|------|
| 修改 `services/` | 完整CI + Docker构建 | 最常见 |
| 修改 `shared/` | 完整CI | 影响所有服务 |
| 修改 `tests/` | 完整CI | 单元+集成测试 |
| 修改 `pyproject.toml` | 完整CI | 依赖变更 |
| 修改 `README.md` | 无 | 文档不触发CI |
| 推送 `v*` 标签 | Release工作流 | 自动发布 |

---

**更多细节** → [.copilot-commit-message-instructions.md](.copilot-commit-message-instructions.md)
