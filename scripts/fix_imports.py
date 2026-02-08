#!/usr/bin/env python3
"""
批量修复服务导入问题的脚本。

主要问题：服务的 main.py 使用 `from config import ...` 会找到 shared/config
而不是本地的 config.py。

解决方案：在添加 shared 路径之前，先将服务目录添加到 sys.path
"""

import os
import re
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent

# 需要修复的服务列表
SERVICES_TO_FIX = [
    # GMCP
    "services/gmcp/data-ingestion",
    "services/gmcp/time-series",
    "services/gmcp/vision",
    "services/gmcp/nlp",
    "services/gmcp/topology",
    "services/gmcp/consistency",
    "services/gmcp/knowledge",
    "services/gmcp/digital-twin",
    # ISDP
    "services/isdp/llm-engine",
    "services/isdp/retrieval",
    "services/isdp/scheduling",
    "services/isdp/risk-check",
    "services/isdp/ticket-gen",
    "services/isdp/task-graph",
    # FCDS
    "services/fcds/alarm-fusion",
    "services/fcds/situation",
    "services/fcds/diagnosis",
    "services/fcds/decision",
    "services/fcds/explanation",
    "services/fcds/execution",
]


def fix_main_py(service_path: Path) -> bool:
    """修复服务的 main.py 文件"""
    main_py = service_path / "main.py"
    if not main_py.exists():
        print(f"  ⚠️  {service_path.name}: main.py 不存在")
        return False

    content = main_py.read_text()

    # 检查是否已经修复
    if "# Fix: Add local path before shared" in content:
        print(f"  ✓ {service_path.name}: 已修复")
        return True

    # 查找 sys.path.insert 语句
    pattern = r'(# Add shared module paths\n)?sys\.path\.insert\(0, str\(\(Path\(__file__\)\.parents\[\d+\] / "shared"\)\.resolve\(\)\)\)'

    if not re.search(pattern, content):
        print(f"  ⚠️  {service_path.name}: 未找到标准的 sys.path.insert 模式")
        return False

    # 构建新的导入代码
    new_import_code = """# Fix: Add local path before shared to ensure local config.py is found first
sys.path.insert(0, str(Path(__file__).parent.resolve()))
# Add shared module paths
sys.path.insert(0, str((Path(__file__).parents[3] / "shared").resolve()))"""

    # 替换
    new_content = re.sub(pattern, new_import_code, content)

    # 修复相对导入问题：将 from .xxx import 改为 from xxx import
    # 但保留真正需要相对导入的情况
    relative_imports = [
        (r"from \.config import", "from config import"),
        (r"from \.(\w+) import", r"from \1 import"),
    ]

    for old_pattern, replacement in relative_imports:
        new_content = re.sub(old_pattern, replacement, new_content)

    main_py.write_text(new_content)
    print(f"  ✓ {service_path.name}: 已修复")
    return True


def main():
    print("=" * 60)
    print("       修复服务导入问题")
    print("=" * 60)
    print()

    fixed = 0
    failed = 0

    for service_rel_path in SERVICES_TO_FIX:
        service_path = PROJECT_ROOT / service_rel_path
        if service_path.exists():
            if fix_main_py(service_path):
                fixed += 1
            else:
                failed += 1
        else:
            print(f"  ❌ {service_rel_path}: 目录不存在")
            failed += 1

    print()
    print(f"完成: {fixed} 个服务已修复, {failed} 个服务需要手动处理")


if __name__ == "__main__":
    main()
