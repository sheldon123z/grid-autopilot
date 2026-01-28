# 技术债务追踪规范

> **版本**: 1.0.0
> **更新日期**: 2026-01-28

---

## 债务项文件规范

### 文件命名

```
TD-{序号}-{简短描述}.md

示例:
TD-001-http-method-mismatch.md
TD-015-missing-csrf-protection.md
```

### 文件模板

```markdown
---
id: TD-XXX
title: <债务标题>
status: pending
priority: P0|P1|P2|P3
category: security|performance|architecture|quality|compatibility
created: YYYY-MM-DD
updated: YYYY-MM-DD
assignee: <负责人>
estimate: <预估工时>
location: <文件路径:行号>
related: []
tags: []
source: <来源文档或审查报告>
---

# TD-XXX: <债务标题>

## 问题描述

<详细描述问题及其影响>

## 影响范围

- **功能影响**: <是否影响功能>
- **安全影响**: <安全风险评估>
- **性能影响**: <性能影响评估>

## 修复方案

### 方案描述

<修复方案的详细描述>

### 修改文件

- `path/to/file.ts`: <修改说明>
- `path/to/another.py`: <修改说明>

### 代码示例

```language
// 修复后的代码示例
```

## 验证步骤

1. [ ] <验证步骤1>
2. [ ] <验证步骤2>
3. [ ] <验证步骤3>

## 进度日志

| 日期 | 状态 | 说明 | 提交 |
|------|------|------|------|
| YYYY-MM-DD | created | 创建债务项 | - |

---

## 参考资料

- [相关文档链接]
```

---

## 操作流程

### 1. 创建新债务项

**步骤:**

1. 确定序号：查看 `items/` 目录中最大序号 +1
2. 创建文件：`docs/tech-debt/items/TD-{序号}-{描述}.md`
3. 填写模板：所有必填字段
4. 更新索引：在 `index.md` 添加条目
5. 提交代码：`git commit -m "docs(tech-debt): 添加 TD-XXX <标题>"`

**必填字段:**
- `id`: 唯一标识符
- `title`: 简洁标题
- `status`: 初始为 `pending`
- `priority`: P0-P3
- `category`: 分类
- `created`: 创建日期
- `location`: 代码位置
- `source`: 来源（审查报告、Issue等）

### 2. 开始处理债务

**步骤:**

1. 更新状态：`status: in_progress`
2. 更新日期：`updated: <今天>`
3. 设置负责人：`assignee: <姓名>`
4. 添加日志：进度日志表格新增行
5. 提交更新：`git commit -m "docs(tech-debt): 开始处理 TD-XXX"`

### 3. 完成债务修复

**步骤:**

1. 提交代码修复
2. 更新债务文件：
   - `status: completed`
   - `updated: <今天>`
   - 验证步骤打勾
   - 添加最终日志（包含提交 hash）
3. 移动到归档：
   ```bash
   mv docs/tech-debt/items/TD-XXX-*.md \
      docs/tech-debt/archive/$(date +%Y-%m-%d)-TD-XXX-*.md
   ```
4. 更新索引：移至已完成区域
5. 提交：`git commit -m "docs(tech-debt): 完成 TD-XXX <标题>"`

### 4. 关闭债务项（不修复）

**场景:**
- 需求变更，不再需要
- 被其他方案取代
- 评估后认为不是问题

**步骤:**

1. 更新状态：`status: closed`
2. 添加关闭原因到日志
3. 移动到归档
4. 更新索引

---

## 优先级评估矩阵

### P0 - Critical

满足以下任一条件：
- 生产环境安全漏洞
- 数据丢失风险
- 服务不可用
- 法规合规问题

### P1 - High

满足以下任一条件：
- 影响核心功能
- 安全加固需求
- 严重性能问题
- 阻塞其他开发

### P2 - Medium

满足以下任一条件：
- 技术架构改进
- 中等性能问题
- 代码可维护性
- 非阻塞型技术改进

### P3 - Low

满足以下任一条件：
- 代码风格优化
- 文档补充
- 测试覆盖提升
- 未来可扩展性

---

## 分类定义

| 分类 | 说明 | 示例 |
|------|------|------|
| `security` | 安全相关 | Token 存储、CSRF、XSS |
| `performance` | 性能相关 | 查询优化、缓存、并发 |
| `architecture` | 架构相关 | 服务拆分、模式改进 |
| `quality` | 代码质量 | 重复代码、类型安全 |
| `compatibility` | 兼容性 | API 版本、数据格式 |
| `reliability` | 可靠性 | 错误处理、重试、回滚 |
| `observability` | 可观测性 | 日志、监控、追踪 |

---

## 报告生成

### 周报模板

```markdown
## 技术债务周报 - Week XX

### 本周完成
- TD-XXX: <标题> (P1)
- TD-XXX: <标题> (P2)

### 进行中
- TD-XXX: <标题> - 预计完成日期

### 新增
- TD-XXX: <标题> (P2)

### 统计
- 总计: XX 项
- 待处理: XX 项
- 进行中: XX 项
- 本周完成: XX 项
```

### 统计脚本

```bash
#!/bin/bash
# 生成技术债务统计

echo "=== 技术债务统计 $(date +%Y-%m-%d) ==="

echo -e "\n## 按状态统计"
grep -rh "^status:" docs/tech-debt/items/ 2>/dev/null | sort | uniq -c

echo -e "\n## 按优先级统计"
grep -rh "^priority:" docs/tech-debt/items/ 2>/dev/null | sort | uniq -c

echo -e "\n## 按分类统计"
grep -rh "^category:" docs/tech-debt/items/ 2>/dev/null | sort | uniq -c

echo -e "\n## 待处理 P0/P1 项"
grep -l "status: pending" docs/tech-debt/items/*.md 2>/dev/null | \
while read f; do
  if grep -q "priority: P[01]" "$f"; then
    echo "  - $(basename $f)"
  fi
done
```

---

## 与 Git 工作流集成

### Commit 规范

```
docs(tech-debt): <动作> TD-XXX <标题>

动作:
- 添加 / add
- 开始处理 / start
- 完成 / complete
- 关闭 / close
- 更新 / update
```

### PR 关联

在 PR 描述中引用：

```markdown
## 技术债务

修复: TD-XXX

或

相关: TD-XXX, TD-YYY
```

### 自动化检查 (可选)

可在 CI 中添加检查：

```yaml
# .github/workflows/tech-debt-check.yml
- name: Check tech debt format
  run: |
    for f in docs/tech-debt/items/*.md; do
      grep -q "^id:" "$f" || echo "Missing id in $f"
      grep -q "^status:" "$f" || echo "Missing status in $f"
    done
```
