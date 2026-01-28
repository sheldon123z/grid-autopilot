# Grid AutoPilot 技术债务追踪系统

> **版本**: 1.0.0
> **创建日期**: 2026-01-28
> **维护者**: 开发团队

---

## 系统概述

本系统用于追踪和管理 Grid AutoPilot 项目的技术债务。每个债务项都有独立的文件、唯一 ID、状态追踪和完整的生命周期管理。

## 目录结构

```
docs/tech-debt/
├── README.md           # 本文件 - 系统说明
├── index.md            # 债务仪表板和索引
├── TRACKING_GUIDE.md   # 追踪规范和流程
├── items/              # 活跃债务项
│   ├── TD-001-*.md
│   ├── TD-002-*.md
│   └── ...
└── archive/            # 已完成债务归档
    └── YYYY-MM-DD-TD-XXX-*.md
```

## 快速入门

### 查看当前债务状态

```bash
# 查看仪表板
cat docs/tech-debt/index.md

# 统计各状态数量
grep -r "^status:" docs/tech-debt/items/ | sort | uniq -c
```

### 创建新债务项

1. 复制模板：`docs/tech-debt/TRACKING_GUIDE.md` 中的模板
2. 创建文件：`docs/tech-debt/items/TD-XXX-<简短描述>.md`
3. 更新索引：`docs/tech-debt/index.md`

### 更新债务状态

1. 编辑对应的 `items/TD-XXX-*.md` 文件
2. 更新 `status` 和 `updated` 字段
3. 添加进度日志条目

### 完成债务项

1. 将状态改为 `completed`
2. 添加最终日志和提交 hash
3. 移动到 `archive/` 目录
4. 更新索引

## 优先级定义

| 级别 | 名称 | 说明 | SLA |
|------|------|------|-----|
| **P0** | Critical | 生产环境前必须修复 | 立即 |
| **P1** | High | 影响功能或安全 | 1周内 |
| **P2** | Medium | 技术改进 | 1个月内 |
| **P3** | Low | 代码质量优化 | 季度规划 |

## 状态流转

```
┌──────────┐     ┌─────────────┐     ┌───────────┐
│  待处理  │ ──▶ │   进行中    │ ──▶ │   已完成  │
│ pending  │     │ in_progress │     │ completed │
└──────────┘     └─────────────┘     └───────────┘
      │                                    │
      │                                    ▼
      │                            ┌───────────┐
      └───────────────────────────▶│  已关闭   │
                                   │  closed   │
                                   └───────────┘
```

- **pending**: 已识别，等待处理
- **in_progress**: 正在修复中
- **completed**: 已修复并验证
- **closed**: 不再需要（需求变更、已被取代等）

## 相关文档

- [技术债务索引](./index.md) - 当前状态仪表板
- [追踪规范](./TRACKING_GUIDE.md) - 详细操作指南
- [综合审查报告](../reviews/COMPREHENSIVE_REVIEW_2026-01-27.md) - 债务来源

---

## 统计命令

```bash
# 按优先级统计
grep -rh "^priority:" docs/tech-debt/items/ | sort | uniq -c

# 按状态统计
grep -rh "^status:" docs/tech-debt/items/ | sort | uniq -c

# 查找所有待处理项
grep -l "^status: pending" docs/tech-debt/items/*.md

# 查找高优先级项
grep -l "^priority: P0\|^priority: P1" docs/tech-debt/items/*.md
```
