# 贡献指南

感谢您对 Grid AutoPilot 项目的关注！我们欢迎任何形式的贡献。

## 行为准则

参与本项目，请遵守我们的行为准则：
- 尊重所有贡献者
- 保持专业的交流态度
- 接受建设性的批评

## 如何贡献

### 报告问题

1. 检查 [Issues](https://github.com/your-org/grid-autopilot/issues) 确认问题未被报告
2. 使用 Issue 模板创建新问题
3. 提供详细的问题描述和复现步骤

### 提交代码

#### 1. Fork 仓库

```bash
# Fork 后克隆到本地
git clone https://github.com/YOUR_USERNAME/grid-autopilot.git
cd grid-autopilot

# 添加上游仓库
git remote add upstream https://github.com/your-org/grid-autopilot.git
```

#### 2. 创建分支

```bash
# 同步上游代码
git fetch upstream
git checkout main
git merge upstream/main

# 创建功能分支
git checkout -b feature/your-feature-name
```

分支命名规范：
- `feature/*` - 新功能
- `fix/*` - Bug 修复
- `docs/*` - 文档更新
- `refactor/*` - 代码重构
- `test/*` - 测试相关

#### 3. 开发

```bash
# 安装开发依赖
pip install -e ".[dev]"

# 安装 pre-commit hooks
pre-commit install
```

#### 4. 提交代码

提交信息遵循 [Conventional Commits](https://www.conventionalcommits.org/) 规范：

```bash
# 格式
<type>(<scope>): <description>

# 示例
feat(gmcp): add topology visualization component
fix(isdp): resolve ticket generation error
docs(readme): update installation guide
test(fcds): add alarm fusion unit tests
refactor(shared): optimize database connection pool
```

类型说明：
| 类型 | 说明 |
|------|------|
| `feat` | 新功能 |
| `fix` | Bug 修复 |
| `docs` | 文档更新 |
| `style` | 代码格式（不影响功能） |
| `refactor` | 代码重构 |
| `perf` | 性能优化 |
| `test` | 测试相关 |
| `chore` | 构建/工具链相关 |

#### 5. 推送并创建 PR

```bash
git push origin feature/your-feature-name
```

在 GitHub 上创建 Pull Request，填写 PR 模板。

## 开发规范

### 代码风格

#### Python
- 遵循 PEP 8 规范
- 使用 Black 格式化（100字符行宽）
- 使用 Ruff 进行代码检查
- 使用类型注解

```python
# 示例
from typing import Optional

def process_topology(
    region: str,
    voltage_level: Optional[str] = None,
) -> dict:
    """处理电网拓扑数据。

    Args:
        region: 区域名称
        voltage_level: 电压等级（可选）

    Returns:
        处理后的拓扑数据
    """
    ...
```

#### 文档字符串
使用 Google 风格的 docstring：

```python
def example_function(param1: str, param2: int) -> bool:
    """简短描述。

    详细描述（可选）。

    Args:
        param1: 参数1说明
        param2: 参数2说明

    Returns:
        返回值说明

    Raises:
        ValueError: 错误情况说明
    """
```

### 测试要求

- 单元测试覆盖率 >= 80%
- 所有新功能需附带测试
- 测试文件命名：`test_*.py`

```bash
# 运行测试
make test

# 带覆盖率报告
make test-cov
```

### 代码审查

所有 PR 需要：
1. 通过所有 CI 检查
2. 至少 1 人 Code Review
3. 关联相关 Issue

## 目录结构

新增服务时，请遵循以下结构：

```
services/<platform>/<service-name>/
├── __init__.py
├── main.py              # 服务入口
├── api/                 # API 路由
│   ├── __init__.py
│   └── v1/
├── core/                # 核心业务逻辑
│   ├── __init__.py
│   └── service.py
├── models/              # 数据模型
│   └── __init__.py
├── schemas/             # Pydantic Schema
│   └── __init__.py
├── tests/               # 测试
│   ├── __init__.py
│   └── test_service.py
├── Dockerfile
└── README.md
```

## 发布流程

1. 版本号遵循 [Semantic Versioning](https://semver.org/)
2. 更新 CHANGELOG.md
3. 创建 Release Tag

## 获取帮助

- 查阅 [文档](docs/)
- 在 Issues 中提问
- 联系维护者

感谢您的贡献！
