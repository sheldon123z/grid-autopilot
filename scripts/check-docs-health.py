#!/usr/bin/env python3
"""
文档健康检查工具
用于检测文档过时、缺失元数据、命名不规范等问题
"""

import os
import re
import subprocess
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Tuple

import yaml


class DocHealthChecker:
    def __init__(self, docs_root: str = "docs"):
        self.docs_root = Path(docs_root)
        self.issues: list[dict] = []
        self.warnings: list[dict] = []
        self.suggestions: list[dict] = []

    def check_all(self):
        """运行所有检查"""
        print("🔍 开始文档健康检查...\n")

        self.check_naming_conventions()
        self.check_metadata()
        self.check_outdated_docs()
        self.check_related_code_changes()
        self.check_duplicates()
        self.check_root_directory_clutter()

        self.print_report()

    def check_naming_conventions(self):
        """检查命名规范"""
        print("📝 检查命名规范...")

        for md_file in self.docs_root.rglob("*.md"):
            if md_file.parent.name == "archive":
                continue  # 跳过归档文件

            filename = md_file.name

            # 检查是否符合 kebab-case
            if not self._is_kebab_case(filename) and filename != "README.md":
                self.issues.append(
                    {
                        "type": "naming",
                        "severity": "error",
                        "file": str(md_file.relative_to(self.docs_root)),
                        "message": f"文件名不符合 kebab-case 规范: {filename}",
                    }
                )

            # 检查是否使用了日期前缀（非归档文件）
            if re.match(r"\d{4}-\d{2}-\d{2}", filename):
                self.warnings.append(
                    {
                        "type": "naming",
                        "severity": "warning",
                        "file": str(md_file.relative_to(self.docs_root)),
                        "message": f"常规文档不应使用日期前缀，考虑归档: {filename}",
                    }
                )

    def check_metadata(self):
        """检查文档元数据"""
        print("🏷️  检查文档元数据...")

        required_fields = ["title", "category", "tags", "last_updated", "status", "review_cycle"]

        for md_file in self.docs_root.rglob("*.md"):
            if md_file.parent.name == "archive":
                continue

            content = md_file.read_text(encoding="utf-8")

            # 提取 Front Matter
            front_matter = self._extract_front_matter(content)

            if not front_matter:
                self.issues.append(
                    {
                        "type": "metadata",
                        "severity": "error",
                        "file": str(md_file.relative_to(self.docs_root)),
                        "message": "缺少 YAML Front Matter",
                    }
                )
                continue

            # 检查必填字段
            for field in required_fields:
                if field not in front_matter:
                    self.issues.append(
                        {
                            "type": "metadata",
                            "severity": "error",
                            "file": str(md_file.relative_to(self.docs_root)),
                            "message": f"缺少必填字段: {field}",
                        }
                    )

            # 检查日期格式
            if "last_updated" in front_matter:
                try:
                    datetime.strptime(str(front_matter["last_updated"]), "%Y-%m-%d")
                except ValueError:
                    self.issues.append(
                        {
                            "type": "metadata",
                            "severity": "error",
                            "file": str(md_file.relative_to(self.docs_root)),
                            "message": f"日期格式错误: {front_matter['last_updated']} (应为 YYYY-MM-DD)",
                        }
                    )

    def check_outdated_docs(self):
        """检查过时文档"""
        print("📅 检查过时文档...")

        for md_file in self.docs_root.rglob("*.md"):
            if md_file.parent.name == "archive":
                continue

            content = md_file.read_text(encoding="utf-8")
            front_matter = self._extract_front_matter(content)

            if not front_matter or "last_updated" not in front_matter:
                continue

            last_updated = datetime.strptime(str(front_matter["last_updated"]), "%Y-%m-%d")
            review_cycle = front_matter.get("review_cycle", "quarterly")

            # 计算复审截止日期
            if review_cycle == "monthly":
                deadline = timedelta(days=30)
            elif review_cycle == "quarterly":
                deadline = timedelta(days=90)
            elif review_cycle == "yearly":
                deadline = timedelta(days=365)
            else:
                deadline = timedelta(days=90)  # 默认季度

            if datetime.now() - last_updated > deadline:
                self.warnings.append(
                    {
                        "type": "outdated",
                        "severity": "warning",
                        "file": str(md_file.relative_to(self.docs_root)),
                        "message": f"文档可能过时 (上次更新: {front_matter['last_updated']}, 复审周期: {review_cycle})",
                    }
                )

    def check_related_code_changes(self):
        """检查关联代码是否有变更"""
        print("🔗 检查关联代码变更...")

        for md_file in self.docs_root.rglob("*.md"):
            if md_file.parent.name == "archive":
                continue

            content = md_file.read_text(encoding="utf-8")
            front_matter = self._extract_front_matter(content)

            if not front_matter or "related_code" not in front_matter:
                continue

            last_updated = front_matter.get("last_updated")
            if not last_updated:
                continue

            related_code = front_matter["related_code"]
            if isinstance(related_code, str):
                related_code = [related_code]

            # 检查代码是否在文档更新后发生变更
            for code_path in related_code:
                code_changes = self._get_git_changes_since(code_path, last_updated)
                if code_changes:
                    self.warnings.append(
                        {
                            "type": "code_change",
                            "severity": "warning",
                            "file": str(md_file.relative_to(self.docs_root)),
                            "message": f"关联代码 '{code_path}' 在 {last_updated} 后有 {code_changes} 次变更，文档可能需要更新",
                        }
                    )

    def check_duplicates(self):
        """检查重复文档"""
        print("🔄 检查重复文档...")

        # 检查文件名相似度
        all_files = list(self.docs_root.rglob("*.md"))

        for i, file1 in enumerate(all_files):
            if file1.parent.name == "archive":
                continue

            name1 = file1.stem.lower()

            for file2 in all_files[i + 1 :]:
                if file2.parent.name == "archive":
                    continue

                name2 = file2.stem.lower()

                # 检查名称相似度
                similarity = self._calculate_similarity(name1, name2)
                if similarity > 0.8:  # 80% 相似度
                    self.warnings.append(
                        {
                            "type": "duplicate",
                            "severity": "warning",
                            "file": f"{file1.relative_to(self.docs_root)} <-> {file2.relative_to(self.docs_root)}",
                            "message": f"文件名高度相似 (相似度: {similarity:.0%})，可能是重复文档",
                        }
                    )

    def check_root_directory_clutter(self):
        """检查根目录文档堆积"""
        print("📂 检查根目录整洁度...")

        root_files = list(self.docs_root.glob("*.md"))

        if len(root_files) > 10:
            self.warnings.append(
                {
                    "type": "clutter",
                    "severity": "warning",
                    "file": "docs/",
                    "message": f"根目录有 {len(root_files)} 个文档，建议整理到子目录（推荐 < 10 个）",
                }
            )

        # 列出根目录文档
        for md_file in root_files:
            if md_file.name == "README.md":
                continue
            self.suggestions.append(
                {"type": "organization", "file": md_file.name, "message": "考虑移动到合适的子目录"}
            )

    def print_report(self):
        """打印检查报告"""
        print("\n" + "=" * 60)
        print("📊 文档健康检查报告")
        print("=" * 60 + "\n")

        # 统计
        print(f"🔴 错误: {len(self.issues)}")
        print(f"🟡 警告: {len(self.warnings)}")
        print(f"💡 建议: {len(self.suggestions)}")
        print()

        # 错误详情
        if self.issues:
            print("🔴 错误详情:")
            print("-" * 60)
            for issue in self.issues:
                print(f"  [{issue['type'].upper()}] {issue['file']}")
                print(f"    {issue['message']}")
                print()

        # 警告详情
        if self.warnings:
            print("🟡 警告详情:")
            print("-" * 60)
            for warning in self.warnings:
                print(f"  [{warning['type'].upper()}] {warning['file']}")
                print(f"    {warning['message']}")
                print()

        # 建议详情（仅显示前10条）
        if self.suggestions:
            print("💡 整理建议 (显示前10条):")
            print("-" * 60)
            for suggestion in self.suggestions[:10]:
                print(f"  {suggestion['file']}: {suggestion['message']}")
            if len(self.suggestions) > 10:
                print(f"  ... 还有 {len(self.suggestions) - 10} 条建议")
            print()

        # 总结
        print("=" * 60)
        if not self.issues and not self.warnings:
            print("✅ 文档健康状况良好！")
        elif not self.issues:
            print("⚠️  有一些警告需要关注，但没有严重错误")
        else:
            print("❌ 发现严重错误，建议立即修复")
        print("=" * 60)

    # ============= 辅助方法 =============

    def _is_kebab_case(self, filename: str) -> bool:
        """检查是否符合 kebab-case"""
        name = Path(filename).stem
        return bool(re.match(r"^[a-z0-9]+(-[a-z0-9]+)*$", name))

    def _extract_front_matter(self, content: str) -> dict:
        """提取 YAML Front Matter"""
        match = re.match(r"^---\s*\n(.*?)\n---\s*\n", content, re.DOTALL)
        if match:
            try:
                return yaml.safe_load(match.group(1))
            except yaml.YAMLError:
                return {}
        return {}

    def _get_git_changes_since(self, path: str, since_date: str) -> int:
        """获取指定路径自指定日期以来的 Git 变更次数"""
        try:
            # 检查路径是否存在
            full_path = Path(path)
            if not full_path.exists():
                return 0

            # 运行 git log 命令
            result = subprocess.run(
                ["git", "log", "--since", since_date, "--oneline", "--", path],
                capture_output=True,
                text=True,
                cwd=self.docs_root.parent,
            )

            if result.returncode == 0:
                return len(result.stdout.strip().split("\n")) if result.stdout.strip() else 0
            return 0
        except Exception:
            return 0

    def _calculate_similarity(self, str1: str, str2: str) -> float:
        """计算两个字符串的相似度（Levenshtein 距离）"""
        if str1 == str2:
            return 1.0

        len1, len2 = len(str1), len(str2)
        if len1 == 0 or len2 == 0:
            return 0.0

        # 动态规划计算编辑距离
        dp = [[0] * (len2 + 1) for _ in range(len1 + 1)]

        for i in range(len1 + 1):
            dp[i][0] = i
        for j in range(len2 + 1):
            dp[0][j] = j

        for i in range(1, len1 + 1):
            for j in range(1, len2 + 1):
                cost = 0 if str1[i - 1] == str2[j - 1] else 1
                dp[i][j] = min(
                    dp[i - 1][j] + 1,  # 删除
                    dp[i][j - 1] + 1,  # 插入
                    dp[i - 1][j - 1] + cost,  # 替换
                )

        max_len = max(len1, len2)
        return 1.0 - (dp[len1][len2] / max_len)


if __name__ == "__main__":
    import sys

    docs_root = sys.argv[1] if len(sys.argv) > 1 else "docs"

    checker = DocHealthChecker(docs_root)
    checker.check_all()
