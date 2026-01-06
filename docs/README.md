# Grid AutoPilot 文档中心

欢迎来到 Grid AutoPilot 文档中心！这里包含系统的所有技术文档。

## 文档导航

### 入门指南

| 文档 | 说明 | 适合读者 |
|------|------|---------|
| [快速开始](guides/QUICKSTART.md) | 10分钟搭建开发环境 | 新用户 |
| [开发指南](guides/DEVELOPMENT.md) | 开发规范与流程 | 开发者 |
| [部署指南](guides/DEPLOYMENT.md) | 生产环境部署 | 运维人员 |

### 架构文档

| 文档 | 说明 |
|------|------|
| [项目概述](PROJECT_OVERVIEW.md) | 项目背景与目标 |
| [系统架构](ARCHITECTURE.md) | 系统架构设计 |
| [技术栈说明](TECHNOLOGY_STACK.md) | 技术选型与说明 |
| [架构详解](architecture/) | 各子系统架构详情 |

### API 文档

| 文档 | 说明 |
|------|------|
| [API 索引](api/README.md) | API 概览与快速入门 |
| [API 规范](api/API_SPECIFICATION.md) | 完整 API 规范 |

### 技术规范

详细技术规范请参阅 [specs/](../specs/) 目录:

| 平台 | 规范文档 |
|------|---------|
| GMCP | [specs/gmcp/](../specs/gmcp/) |
| ISDP | [specs/isdp/](../specs/isdp/) (规划中) |
| FCDS | [specs/fcds/](../specs/fcds/) (规划中) |

## 文档结构

```
docs/
├── README.md                    # 本文件 - 文档索引
├── PROJECT_OVERVIEW.md          # 项目概述
├── ARCHITECTURE.md              # 系统架构
├── TECHNOLOGY_STACK.md          # 技术栈说明
├── DEVELOPMENT_PLAN.md          # 开发计划
│
├── guides/                      # 使用指南
│   ├── QUICKSTART.md           # 快速开始
│   ├── DEVELOPMENT.md          # 开发指南
│   └── DEPLOYMENT.md           # 部署指南
│
├── architecture/                # 架构文档
│   ├── SYSTEM_ARCHITECTURE.md  # 系统架构详解
│   └── SERVICE_DETAILS.md      # 服务详细设计
│
├── api/                         # API 文档
│   ├── README.md               # API 索引
│   └── API_SPECIFICATION.md    # API 规范
│
└── generated/                   # 自动生成文档
    └── ...
```

## 阅读建议

### 新手入门

1. 阅读 [项目概述](PROJECT_OVERVIEW.md) 了解项目背景
2. 按照 [快速开始](guides/QUICKSTART.md) 搭建环境
3. 浏览 [系统架构](ARCHITECTURE.md) 理解整体设计

### 开发者

1. 熟悉 [开发指南](guides/DEVELOPMENT.md) 中的规范
2. 查阅 [API 文档](api/) 了解接口
3. 参考 [技术规范](../specs/) 进行开发

### 运维人员

1. 阅读 [系统架构](ARCHITECTURE.md) 理解系统组成
2. 按照 [部署指南](guides/DEPLOYMENT.md) 进行部署
3. 参考 [技术规范](../specs/) 中的运维章节

## 文档贡献

我们欢迎对文档的贡献！如果您发现错误或想改进文档:

1. Fork 仓库
2. 修改文档
3. 提交 Pull Request

文档编写规范:
- 使用中文撰写，技术术语保留英文
- 使用 Markdown 格式
- 保持简洁清晰的表述
- 提供实际可运行的代码示例

## 获取帮助

- **GitHub Issues**: 报告文档问题
- **GitHub Discussions**: 提问与讨论
- **技术支持**: support@example.com

---

最后更新: 2025-01-04
