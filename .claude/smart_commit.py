#!/usr/bin/env python3
"""
智能自动Commit Hook

功能：
1. 检测修改的文件数量（>=5个文件触发）
2. 根据修改的文件路径自动确定scope
3. 根据修改类型（新增/修改/删除）确定commit type
4. 生成符合Conventional Commits规范的中文commit message
5. 自动执行git add和git commit

项目Commit规范：
- Type: feat, fix, refactor, perf, style, test, docs, ci, chore
- Scope: gmcp/<service>, isdp/<service>, fcds/<service>, shared, test, ci, build
- 主题 <= 50字，使用中文
"""

import json
import os
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path


def run_git(args: list[str]) -> tuple[int, str]:
    """运行git命令并返回结果"""
    try:
        result = subprocess.run(
            ["git"] + args,
            capture_output=True,
            text=True,
            cwd=os.environ.get("CLAUDE_PROJECT_ROOT", os.getcwd()),
        )
        return result.returncode, result.stdout.strip()
    except Exception as e:
        return 1, str(e)


def get_changed_files() -> dict[str, list[str]]:
    """获取所有改动的文件，按状态分类"""
    code, output = run_git(["status", "--porcelain"])
    if code != 0 or not output:
        return {}

    changes = {"added": [], "modified": [], "deleted": [], "renamed": []}

    for line in output.split("\n"):
        if not line:
            continue
        status = line[:2].strip()
        filepath = line[3:].strip()

        # 处理重命名的情况 (R path/old -> path/new)
        if " -> " in filepath:
            filepath = filepath.split(" -> ")[-1]

        if status in ("A", "??"):
            changes["added"].append(filepath)
        elif status == "M":
            changes["modified"].append(filepath)
        elif status == "D":
            changes["deleted"].append(filepath)
        elif status.startswith("R"):
            changes["renamed"].append(filepath)

    return changes


def determine_scope(files: list[str]) -> str:
    """根据文件路径确定scope"""
    scope_patterns = {
        r"services/gmcp/([^/]+)": "gmcp/{}",
        r"services/isdp/([^/]+)": "isdp/{}",
        r"services/fcds/([^/]+)": "fcds/{}",
        r"shared/": "shared",
        r"tests/": "test",
        r"\.github/workflows/": "ci",
        r"pyproject\.toml": "build",
        r"frontend/": "frontend",
    }

    scopes = []
    for filepath in files:
        for pattern, scope_template in scope_patterns.items():
            match = re.search(pattern, filepath)
            if match:
                if "{}" in scope_template:
                    scopes.append(scope_template.format(match.group(1)))
                else:
                    scopes.append(scope_template)
                break

    if not scopes:
        return ""

    # 统计最常见的scope
    scope_counts = Counter(scopes)
    most_common = scope_counts.most_common(1)[0][0]

    # 如果有多个不同的scope，使用最常见的或不写scope
    if len(scope_counts) > 2:
        return ""  # 多模块改动不写scope

    return most_common


def determine_type(changes: dict[str, list[str]]) -> str:
    """根据改动类型确定commit type"""
    all_files = []
    for files in changes.values():
        all_files.extend(files)

    # 根据文件类型判断
    for filepath in all_files:
        if "test" in filepath.lower():
            return "test"
        if filepath.endswith(".md"):
            return "docs"
        if ".github/workflows" in filepath:
            return "ci"

    # 根据改动类型判断
    if changes.get("added") and not changes.get("modified"):
        return "feat"
    if changes.get("deleted") and not changes.get("added"):
        return "refactor"
    if changes.get("modified"):
        # 检查是否是配置文件
        config_files = [f for f in changes["modified"]
                        if f.endswith((".json", ".yaml", ".yml", ".toml", ".ini"))]
        if config_files and len(config_files) == len(changes["modified"]):
            return "chore"
        return "feat"  # 默认新功能

    return "chore"


def generate_summary(changes: dict[str, list[str]], scope: str) -> str:
    """生成commit message的主题（中文）"""
    all_files = []
    for files in changes.values():
        all_files.extend(files)

    # 统计改动情况
    added_count = len(changes.get("added", []))
    modified_count = len(changes.get("modified", []))
    deleted_count = len(changes.get("deleted", []))

    parts = []
    if added_count:
        parts.append(f"新增{added_count}个文件")
    if modified_count:
        parts.append(f"修改{modified_count}个文件")
    if deleted_count:
        parts.append(f"删除{deleted_count}个文件")

    if scope:
        # 根据scope生成更具体的描述
        scope_desc = scope.replace("/", " ").replace("-", " ")
        return f"更新{scope_desc}模块，{'、'.join(parts)}"
    else:
        return "批量更新：" + "、".join(parts)


def generate_body(changes: dict[str, list[str]]) -> str:
    """生成commit message的body"""
    lines = []

    if changes.get("added"):
        lines.append("新增文件:")
        for f in changes["added"][:10]:  # 最多显示10个
            lines.append(f"  - {f}")
        if len(changes["added"]) > 10:
            lines.append(f"  - ... 等{len(changes['added'])}个文件")

    if changes.get("modified"):
        lines.append("")
        lines.append("修改文件:")
        for f in changes["modified"][:10]:
            lines.append(f"  - {f}")
        if len(changes["modified"]) > 10:
            lines.append(f"  - ... 等{len(changes['modified'])}个文件")

    if changes.get("deleted"):
        lines.append("")
        lines.append("删除文件:")
        for f in changes["deleted"][:10]:
            lines.append(f"  - {f}")
        if len(changes["deleted"]) > 10:
            lines.append(f"  - ... 等{len(changes['deleted'])}个文件")

    return "\n".join(lines)


def main():
    """主函数"""
    # 获取所有改动
    changes = get_changed_files()
    if not changes:
        # 没有改动，正常退出
        print(json.dumps({
            "decision": "allow",
            "message": "没有检测到文件改动"
        }))
        return

    # 统计总文件数
    total_files = sum(len(files) for files in changes.values())

    # 检查是否达到触发条件（>=5个文件）
    if total_files < 5:
        print(json.dumps({
            "decision": "allow",
            "message": f"文件改动数量({total_files})未达到自动提交阈值(>=5)"
        }))
        return

    # 生成commit信息
    all_files = []
    for files in changes.values():
        all_files.extend(files)

    scope = determine_scope(all_files)
    commit_type = determine_type(changes)
    summary = generate_summary(changes, scope)
    body = generate_body(changes)

    # 构建commit message
    if scope:
        commit_msg = f"{commit_type}({scope}): {summary}"
    else:
        commit_msg = f"{commit_type}: {summary}"

    # 限制主题长度
    if len(commit_msg) > 72:
        commit_msg = commit_msg[:69] + "..."

    # 添加body和footer
    full_message = f"{commit_msg}\n\n{body}\n\nCo-Authored-By: Claude Opus 4.5 <noreply@anthropic.com>"

    # 执行git add
    code, output = run_git(["add", "-A"])
    if code != 0:
        print(json.dumps({
            "decision": "block",
            "message": f"git add 失败: {output}"
        }))
        return

    # 执行git commit
    code, output = run_git(["commit", "-m", full_message])
    if code != 0:
        print(json.dumps({
            "decision": "block",
            "message": f"git commit 失败: {output}"
        }))
        return

    print(json.dumps({
        "decision": "allow",
        "message": f"✅ 自动提交成功！\n\n{commit_msg}\n\n共提交 {total_files} 个文件"
    }))


if __name__ == "__main__":
    main()
