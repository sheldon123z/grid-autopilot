# 规格: 导入路径标准化

## MODIFIED Requirements

### Requirement: Python 模块导入一致性

所有微服务的 Python 模块导入必须遵循统一模式，确保在任何环境下都能正确解析模块路径。

#### Scenario: FCDS execution 服务导入修复

- **WHEN** 在 `services/fcds/execution/` 目录下运行 `python -c "from main import app"`
- **THEN** 导入成功，无 ModuleNotFoundError
- **AND** `monitor.py`, `rollback.py`, `executor.py` 使用绝对导入 `from models import ...`

#### Scenario: FCDS explanation 服务导入修复

- **WHEN** 在 `services/fcds/explanation/` 目录下运行 `python -c "from main import app"`
- **THEN** 导入成功，无 ModuleNotFoundError
- **AND** `explainer.py`, `reasoning_chain.py` 使用绝对导入

#### Scenario: ISDP risk-check 服务导入修复

- **WHEN** 在 `services/isdp/risk-check/` 目录下运行 `python -c "from main import app"`
- **THEN** 导入成功，无 ModuleNotFoundError
- **AND** `__init__.py` 使用相对导入 `from .module import ...`

#### Scenario: FCDS situation 服务路径标准化

- **WHEN** 检查 `services/fcds/situation/main.py` 的 sys.path 处理
- **THEN** 使用 `sys.path.insert(0, ...)` 而非 `sys.path.append(...)`
- **AND** 本地路径优先于 shared 路径

### Requirement: 标准导入模式

每个服务的 main.py 必须在文件开头包含以下模式：

```python
import sys
from pathlib import Path

# 确保本地模块路径在 shared 之前
sys.path.insert(0, str(Path(__file__).parent.resolve()))
sys.path.insert(0, str((Path(__file__).parents[3] / "shared").resolve()))
```

子模块（非 main.py）如果需要导入同级模块，必须使用绝对导入（依赖 main.py 的 sys.path 设置）。
