---
title: 文档管理快速参考
category: guides
tags: [documentation, quick-reference, automation]
last_updated: 2026-01-27
status: current
review_cycle: quarterly
---

# 文档管理快速参考

> **目标读者**: 开发者、AI 助手、文档维护者

快速参考指南，帮助你高效管理项目文档。

## 🎯 核心原则

1. **统一命名**: kebab-case（小写连字符）
2. **分类清晰**: 按功能分目录
3. **元数据完整**: 每个文档必须包含 YAML Front Matter
4. **及时更新**: 代码变更后立即更新相关文档
5. **定期复审**: 根据 `review_cycle` 字段定期检查

## 📁 目录结构速查

```
docs/
├── README.md              # 文档中心首页
├── CONTRIBUTING.md        # 文档撰写规范（必读！）
├── QUICK_REFERENCE.md     # 本文档
│
├── architecture/          # 🏗️ 架构设计
├── deployment/            # 🚀 部署运维
├── operations/            # ⚙️ 运维手册
├── guides/                # 📖 用户指南
├── api/                   # 🔌 API 文档
├── authentication/        # 🔐 认证授权
├── performance/           # ⚡ 性能优化
├── testing/               # 🧪 测试文档
├── security/              # 🛡️ 安全相关
├── reference/             # 📚 参考资料
└── archive/               # 📦 归档文档
```

## 🚀 快速开始

### 创建新文档

**步骤 1**: 确定文档分类

```bash
# 架构设计 → architecture/
# 部署运维 → deployment/
# 用户指南 → guides/
# API 文档 → api/
# ...
```

**步骤 2**: 创建文件（使用 kebab-case）

```bash
# ✅ 正确
touch docs/architecture/data-flow-design.md

# ❌ 错误
touch docs/DataFlowDesign.md
touch docs/data_flow_design.md
```

**步骤 3**: 添加元数据模板

```yaml
---
title: 数据流设计
category: architecture
tags: [architecture, data-flow, design]
last_updated: 2026-01-27
related_code:
  - services/gmcp/data-ingestion/
status: current
review_cycle: quarterly
author: AI
---
```

**步骤 4**: 撰写文档内容

参考 [CONTRIBUTING.md](CONTRIBUTING.md) 中的结构模板。

### 更新现有文档

```bash
# 1. 修改文档内容
vim docs/deployment/deployment-guide.md

# 2. 更新元数据
# - 修改 last_updated 字段
# - 在"更新历史"章节记录变更

# 3. 检查文档健康度
make docs-check

# 4. 提交变更
git add docs/deployment/deployment-guide.md
git commit -m "docs(deployment): 更新部署流程说明"
```

### 归档文档

```bash
# 1. 移动到 archive/ 目录
mv docs/deployment-summary.md docs/archive/deployments/2026-01-26-deployment.md

# 2. 更新元数据
# status: deprecated
# superseded_by: ../deployment/deployment-guide.md

# 3. 在文档开头添加归档提示
```

## 🛠️ 命令速查

### Makefile 命令

```bash
# 检查文档健康度
make docs-check

# 预览文档迁移（不实际执行）
make docs-migrate

# 执行文档迁移
make docs-migrate-execute
```

### Python 脚本

```bash
# 文档健康检查
python scripts/check-docs-health.py docs

# 文档迁移（Dry Run）
python scripts/migrate-docs.py docs

# 文档迁移（执行）
python scripts/migrate-docs.py docs --execute
```

### Git 操作

```bash
# 查看文档变更
git log --oneline -- docs/

# 查看特定文档的历史
git log --follow docs/deployment/deployment-guide.md

# 查找谁修改了文档
git blame docs/architecture/system-overview.md
```

## 📋 检查清单

### ✅ 创建新文档时

- [ ] 文件名使用 kebab-case
- [ ] 放在正确的目录下
- [ ] 包含完整的 YAML Front Matter
- [ ] 遵循对应文档类型的结构模板
- [ ] 包含目录、概述、相关文档章节
- [ ] 代码示例可执行
- [ ] 创建或更新父目录的 README.md

### ✅ 更新现有文档时

- [ ] 更新 `last_updated` 字段
- [ ] 在"更新历史"章节记录变更
- [ ] 检查是否有其他文档需要同步更新
- [ ] 验证所有链接仍然有效
- [ ] 确认代码示例仍然正确
- [ ] 运行 `make docs-check` 验证

### ✅ 归档文档时

- [ ] 移到 `archive/` 对应子目录
- [ ] 重命名为 `YYYY-MM-DD-topic.md`
- [ ] 设置 `status: deprecated`
- [ ] 添加 `superseded_by` 字段
- [ ] 在文档开头添加归档提示

### ✅ 代码变更时

- [ ] 检查 `related_code` 字段关联的文档
- [ ] 更新受影响的文档
- [ ] 更新 API 规范（如有接口变更）
- [ ] 更新配置说明（如有配置变更）
- [ ] 在 PR 中说明文档变更

## 🤖 Claude AI 指南

### 创建文档时

**优先使用现有文档**：
- 检查是否有类似文档可以更新
- 避免创建重复文档

**命名规范**：
```python
# ✅ 正确的文件名
"deployment-guide.md"
"api-specification.md"
"user-management-quickstart.md"

# ❌ 错误的文件名
"DeploymentGuide.md"      # 不要用驼峰命名
"deployment_guide.md"     # 不要用下划线
"DEPLOYMENT-GUIDE.md"     # 不要全大写
"guide.md"                # 太模糊
```

**元数据模板**：
```yaml
---
title: 文档标题
category: architecture | deployment | guides | api | authentication | performance | testing | security | reference
tags: [tag1, tag2, tag3]  # 2-5个标签
last_updated: {today}     # YYYY-MM-DD 格式
related_code:             # 可选，但强烈推荐
  - services/gmcp/
  - shared/models/
status: current           # current | deprecated | draft
review_cycle: quarterly   # monthly | quarterly | yearly
author: AI                # AI | Human | Team
---
```

**文档类型决策树**：

```
新文档 → 选择类型：
│
├─ 系统架构/设计决策
│  └─ architecture/
│
├─ 部署流程/配置管理
│  └─ deployment/
│
├─ 运维操作/故障处理
│  └─ operations/
│
├─ 快速开始/开发指南
│  └─ guides/
│
├─ 接口规范/API 参考
│  └─ api/
│
├─ 认证集成/权限管理
│  └─ authentication/
│
├─ 性能测试/优化方案
│  └─ performance/
│
├─ 测试策略/测试指南
│  └─ testing/
│
├─ 安全审计/修复建议
│  └─ security/
│
├─ 技术栈/端口列表
│  └─ reference/
│
└─ 历史记录/过时文档
   └─ archive/
```

### 更新文档时

**检测更新需求**：
```python
def should_update_docs(code_changes):
    """判断代码变更是否需要更新文档"""
    triggers = {
        "添加/删除服务": ["架构文档", "部署文档", "API 文档"],
        "API 接口变更": ["API 规范", "用户指南", "集成文档"],
        "配置项变更": ["部署文档", "配置说明"],
        "数据模型变更": ["架构文档", "API 文档"],
        "性能优化": ["性能文档", "运维手册"],
        "安全修复": ["安全文档", "部署文档"],
    }

    for change_type, affected_docs in triggers.items():
        if change_type in code_changes:
            return affected_docs

    return []
```

**更新步骤**：
1. 找到所有相关文档（检查 `related_code` 字段）
2. 更新文档内容
3. 修改 `last_updated` 字段
4. 在"更新历史"章节记录变更
5. 验证链接和代码示例

### 归档文档时

**归档标准**：
- 文档状态为 `deprecated`
- 内容已被新文档替代
- 临时性报告（部署记录、状态报告）
- 超过 6 个月未更新且不再相关

**归档步骤**：
```bash
# 1. 移动文件
mv docs/old-guide.md docs/archive/category/2026-01-27-old-guide.md

# 2. 更新元数据
status: deprecated
superseded_by: ../guides/new-guide.md

# 3. 添加归档提示
在文档开头添加：
> **注意**：本文档已归档，最新文档请参考 [新指南](../guides/new-guide.md)
```

## 📊 自动化工作流

### GitHub Actions

**自动触发**：
- **PR 包含文档变更**: 自动运行健康检查
- **每周一 09:00**: 自动检测过时文档
- **手动触发**: 在 Actions 页面运行

**检查项目**：
1. 文档命名规范
2. 元数据完整性
3. 断开的链接
4. 过时文档检测

### 本地检查

**开发流程集成**：
```bash
# 修改代码后
git add .

# 检查文档健康度
make docs-check

# 如有问题，修复后再提交
git commit -m "fix: 修复文档问题"
```

**定期维护**（每周/每月）：
```bash
# 1. 检查过时文档
make docs-check | grep "过时"

# 2. 更新必要的文档

# 3. 重新检查
make docs-check

# 4. 提交更新
git commit -m "docs: 定期更新文档"
```

## 🔧 故障排查

### 问题：文档健康检查失败

**常见原因**：
1. 文件名不符合 kebab-case
2. 缺少 YAML Front Matter
3. 元数据字段缺失或格式错误
4. 文档超过复审周期未更新

**解决方法**：
```bash
# 查看详细错误
make docs-check

# 根据错误提示修复
# - 重命名文件
# - 添加元数据
# - 更新过时文档

# 验证修复
make docs-check
```

### 问题：文档迁移失败

**常见原因**：
1. 目标文件已存在
2. 文件权限问题
3. 路径错误

**解决方法**：
```bash
# 先运行 Dry Run 预览
make docs-migrate

# 检查冲突
# 手动处理冲突文件

# 重新运行迁移
make docs-migrate-execute
```

### 问题：找不到相关文档

**解决方法**：
```bash
# 搜索关键词
grep -r "关键词" docs/

# 查看文档索引
cat docs/README.md

# 检查归档
ls docs/archive/
```

## 📚 相关资源

- **[CONTRIBUTING.md](CONTRIBUTING.md)** - 详细的文档撰写规范（必读）
- **[README.md](README.md)** - 文档中心首页
- **[check-docs-health.py](../scripts/check-docs-health.py)** - 健康检查脚本
- **[migrate-docs.py](../scripts/migrate-docs.py)** - 迁移脚本
- **[.github/workflows/docs-health-check.yml](../.github/workflows/docs-health-check.yml)** - CI/CD 配置

## 🆘 获取帮助

**遇到问题？**
1. 查看 [CONTRIBUTING.md](CONTRIBUTING.md)
2. 运行 `make docs-check` 获取诊断信息
3. 查看 GitHub Actions 的检查结果
4. 提交 Issue 寻求帮助

---

**最后更新**: 2026-01-27
**维护者**: Grid AutoPilot Team
