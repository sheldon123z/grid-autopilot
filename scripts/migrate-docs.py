#!/usr/bin/env python3
"""
文档迁移工具
根据新的目录结构和命名规范自动重组文档
"""

import os
import re
import shutil
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Tuple


class DocMigrator:
    def __init__(self, docs_root: str = "docs", dry_run: bool = True):
        self.docs_root = Path(docs_root)
        self.dry_run = dry_run
        self.operations: list[dict] = []

    def migrate_all(self):
        """执行完整迁移"""
        print("🚀 开始文档迁移...\n")

        if self.dry_run:
            print("⚠️  DRY RUN 模式 - 不会实际移动文件\n")

        # 1. 创建新目录结构
        self._create_directory_structure()

        # 2. 迁移根目录文档
        self._migrate_root_docs()

        # 3. 合并认证集成文档
        self._merge_auth_integration_guides()

        # 4. 归档临时文档
        self._archive_temporary_docs()

        # 5. 重命名文件（转换为 kebab-case）
        self._rename_files_to_kebab_case()

        # 6. 生成迁移报告
        self._print_migration_report()

    def _create_directory_structure(self):
        """创建新的目录结构"""
        print("📁 创建目录结构...")

        new_dirs = [
            "architecture",
            "deployment",
            "operations",
            "guides",
            "api",
            "authentication",
            "authentication/user-management",
            "authentication/service-integrations",
            "performance",
            "testing",
            "security",
            "reference",
            "archive",
            "archive/deployments",
            "archive/status-reports",
        ]

        for dir_name in new_dirs:
            dir_path = self.docs_root / dir_name
            if not dir_path.exists():
                if not self.dry_run:
                    dir_path.mkdir(parents=True, exist_ok=True)
                print(f"  ✅ 创建目录: {dir_name}")
            else:
                print(f"  ⏭️  已存在: {dir_name}")

    def _migrate_root_docs(self):
        """迁移根目录文档到合适的子目录"""
        print("\n📦 迁移根目录文档...")

        # 定义迁移映射
        migrations = {
            # 架构文档
            "ARCHITECTURE.md": ("architecture/system-overview.md", "架构概览"),
            "PROJECT_OVERVIEW.md": ("reference/project-overview.md", "项目概览"),
            "TECHNOLOGY_STACK.md": ("reference/technology-stack.md", "技术栈"),
            "SERVICE_PORTS.md": ("reference/service-ports.md", "服务端口"),
            # 部署文档
            "deployment-summary.md": ("deployment/deployment-guide.md", "部署指南"),
            "DEPLOYMENT_SUMMARY_2026-01-26.md": (
                "archive/deployments/2026-01-26-deployment.md",
                "历史部署记录",
            ),
            "deployment-checklist.md": ("deployment/deployment-checklist.md", "部署检查清单"),
            "ROLLBACK_PROCEDURES.md": ("deployment/rollback-procedures.md", "回滚流程"),
            "CONFIG_HOT_RELOAD_GUIDE.md": ("deployment/config-hot-reload.md", "配置热更新"),
            "deploy-user-management.md": (
                "authentication/user-management/deployment.md",
                "用户管理部署",
            ),
            # 运维文档
            "OPERATIONS_MANUAL.md": ("operations/operations-manual.md", "运维手册"),
            "INFRASTRUCTURE_INTEGRATION_GUIDE.md": (
                "operations/infrastructure-integration.md",
                "基础设施集成",
            ),
            # 认证文档
            "AUTHENTICATION_INTEGRATION_SUMMARY.md": (
                "authentication/auth-integration-guide.md",
                "认证集成指南",
            ),
            "QUICK_START_AUTH_INTEGRATION.md": ("authentication/quick-start.md", "认证快速开始"),
            "troubleshooting-auth.md": ("authentication/troubleshooting.md", "认证故障排查"),
            "initial-admin-setup-guide.md": (
                "authentication/user-management/initial-setup.md",
                "初始管理员设置",
            ),
            "user-management-guide.md": (
                "authentication/user-management/user-guide.md",
                "用户管理指南",
            ),
            "user-management-quickstart.md": (
                "authentication/user-management/quickstart.md",
                "用户管理快速开始",
            ),
            "user-management-performance-report.md": (
                "authentication/user-management/performance-report.md",
                "性能报告",
            ),
            # 性能文档
            "PERFORMANCE_REPORT.md": ("performance/performance-report.md", "性能报告"),
            "PERFORMANCE_OPTIMIZATION_3D.md": ("performance/optimization-3d.md", "3D性能优化"),
            "performance-test-results.md": ("performance/test-results.md", "测试结果"),
            # 测试文档
            "e2e-test-guide.md": ("testing/e2e-testing.md", "E2E测试"),
            "quality-scanning.md": ("testing/quality-scanning.md", "质量扫描"),
            # 安全文档
            "security-fixes-recommendations.md": ("security/security-fixes.md", "安全修复建议"),
            # 归档文档
            "SERVICE_COMPLETION_STATUS.md": (
                "archive/status-reports/2026-01-25-service-completion.md",
                "服务完成状态",
            ),
            "DOCUMENTATION_UPDATE_2026-01-25.md": (
                "archive/status-reports/2026-01-25-documentation-update.md",
                "文档更新记录",
            ),
        }

        for old_path, (new_path, description) in migrations.items():
            old_file = self.docs_root / old_path
            new_file = self.docs_root / new_path

            if old_file.exists():
                self.operations.append(
                    {
                        "type": "move",
                        "from": str(old_file.relative_to(self.docs_root)),
                        "to": str(new_file.relative_to(self.docs_root)),
                        "description": description,
                    }
                )

                if not self.dry_run:
                    new_file.parent.mkdir(parents=True, exist_ok=True)
                    shutil.move(str(old_file), str(new_file))
                    print(f"  ✅ 迁移: {old_path} → {new_path}")
                else:
                    print(f"  🔄 [DRY RUN] {old_path} → {new_path}")
            else:
                print(f"  ⏭️  跳过 (不存在): {old_path}")

    def _merge_auth_integration_guides(self):
        """合并认证集成指南"""
        print("\n🔗 合并认证集成指南...")

        auth_guides_dir = self.docs_root / "auth_integration_guides"
        if not auth_guides_dir.exists():
            print("  ⏭️  auth_integration_guides/ 目录不存在")
            return

        # 按服务类型分组
        gmcp_files = list(auth_guides_dir.glob("gmcp_*.md"))
        isdp_files = list(auth_guides_dir.glob("isdp_*.md"))
        fcds_files = list(auth_guides_dir.glob("fcds_*.md"))

        # 合并 GMCP 服务
        if gmcp_files:
            merged_file = self.docs_root / "authentication/service-integrations/gmcp-services.md"
            self._merge_files(gmcp_files, merged_file, "GMCP 服务认证集成")

        # 合并 ISDP 服务
        if isdp_files:
            merged_file = self.docs_root / "authentication/service-integrations/isdp-services.md"
            self._merge_files(isdp_files, merged_file, "ISDP 服务认证集成")

        # 合并 FCDS 服务
        if fcds_files:
            merged_file = self.docs_root / "authentication/service-integrations/fcds-services.md"
            self._merge_files(fcds_files, merged_file, "FCDS 服务认证集成")

    def _merge_files(self, files: list[Path], output: Path, title: str):
        """合并多个文件为一个"""
        if not files:
            return

        self.operations.append(
            {
                "type": "merge",
                "from": [str(f.relative_to(self.docs_root)) for f in files],
                "to": str(output.relative_to(self.docs_root)),
                "description": f"合并 {len(files)} 个文件",
            }
        )

        if self.dry_run:
            print(f"  🔄 [DRY RUN] 合并 {len(files)} 个文件 → {output.relative_to(self.docs_root)}")
            return

        # 创建合并后的文档
        output.parent.mkdir(parents=True, exist_ok=True)

        with open(output, "w", encoding="utf-8") as f:
            # 写入元数据
            f.write(f"""---
title: {title}
category: authentication
tags: [authentication, service-integration]
last_updated: {datetime.now().strftime('%Y-%m-%d')}
status: current
review_cycle: quarterly
---

# {title}

> **说明**：本文档整合了所有服务的认证集成指南

## 目录

""")

            # 生成目录
            for file in files:
                service_name = file.stem.replace("_auth_integration", "").replace("_", "-")
                f.write(f"- [{service_name}](#{service_name})\n")

            f.write("\n---\n\n")

            # 合并内容
            for file in files:
                service_name = file.stem.replace("_auth_integration", "").replace("_", "-")
                content = file.read_text(encoding="utf-8")

                # 提取主要内容（跳过元数据）
                content = re.sub(r"^---.*?---\s*\n", "", content, flags=re.DOTALL)

                f.write(f"## {service_name}\n\n")
                f.write(content)
                f.write("\n\n---\n\n")

        print(f"  ✅ 合并完成: {output.relative_to(self.docs_root)}")

    def _archive_temporary_docs(self):
        """归档临时文档"""
        print("\n📦 归档临时文档...")

        # 识别临时文档（包含日期、状态、完成等关键词）
        temporary_patterns = [
            r".*STATUS.*\.md$",
            r".*COMPLETION.*\.md$",
            r".*UPDATE.*\d{4}-\d{2}-\d{2}.*\.md$",
            r".*SUMMARY.*\d{4}-\d{2}-\d{2}.*\.md$",
        ]

        for pattern in temporary_patterns:
            for md_file in self.docs_root.glob("*.md"):
                if re.match(pattern, md_file.name, re.IGNORECASE):
                    # 提取日期
                    date_match = re.search(r"(\d{4}-\d{2}-\d{2})", md_file.name)
                    if date_match:
                        date_str = date_match.group(1)
                        archive_name = f"{date_str}-{self._to_kebab_case(md_file.stem.replace(date_str, '').strip('-'))}.md"
                    else:
                        archive_name = f"{datetime.now().strftime('%Y-%m-%d')}-{self._to_kebab_case(md_file.stem)}.md"

                    archive_path = self.docs_root / "archive/status-reports" / archive_name

                    self.operations.append(
                        {
                            "type": "archive",
                            "from": str(md_file.relative_to(self.docs_root)),
                            "to": str(archive_path.relative_to(self.docs_root)),
                            "description": "临时文档归档",
                        }
                    )

                    if not self.dry_run:
                        archive_path.parent.mkdir(parents=True, exist_ok=True)
                        shutil.move(str(md_file), str(archive_path))
                        print(
                            f"  ✅ 归档: {md_file.name} → {archive_path.relative_to(self.docs_root)}"
                        )
                    else:
                        print(f"  🔄 [DRY RUN] 归档: {md_file.name}")

    def _rename_files_to_kebab_case(self):
        """重命名文件为 kebab-case"""
        print("\n📝 重命名文件为 kebab-case...")

        for md_file in self.docs_root.rglob("*.md"):
            if md_file.parent.name == "archive":
                continue

            if md_file.name == "README.md":
                continue

            old_name = md_file.stem
            new_name = self._to_kebab_case(old_name)

            if old_name != new_name:
                new_file = md_file.parent / f"{new_name}.md"

                self.operations.append(
                    {
                        "type": "rename",
                        "from": str(md_file.relative_to(self.docs_root)),
                        "to": str(new_file.relative_to(self.docs_root)),
                        "description": "统一命名规范",
                    }
                )

                if not self.dry_run:
                    md_file.rename(new_file)
                    print(f"  ✅ 重命名: {md_file.name} → {new_file.name}")
                else:
                    print(f"  🔄 [DRY RUN] {md_file.name} → {new_file.name}")

    def _to_kebab_case(self, text: str) -> str:
        """转换为 kebab-case"""
        # 移除特殊字符
        text = re.sub(r"[^\w\s-]", "", text)
        # 替换空格和下划线为连字符
        text = re.sub(r"[\s_]+", "-", text)
        # 转换为小写
        text = text.lower()
        # 移除多余连字符
        text = re.sub(r"-+", "-", text)
        # 移除首尾连字符
        return text.strip("-")

    def _print_migration_report(self):
        """打印迁移报告"""
        print("\n" + "=" * 60)
        print("📊 文档迁移报告")
        print("=" * 60 + "\n")

        # 统计操作类型
        move_ops = [op for op in self.operations if op["type"] == "move"]
        merge_ops = [op for op in self.operations if op["type"] == "merge"]
        archive_ops = [op for op in self.operations if op["type"] == "archive"]
        rename_ops = [op for op in self.operations if op["type"] == "rename"]

        print(f"📦 移动: {len(move_ops)} 个文件")
        print(f"🔗 合并: {len(merge_ops)} 组文件")
        print(f"📁 归档: {len(archive_ops)} 个文件")
        print(f"📝 重命名: {len(rename_ops)} 个文件")
        print(f"\n总操作数: {len(self.operations)}")

        print("\n" + "=" * 60)

        if self.dry_run:
            print("\n⚠️  DRY RUN 模式 - 未实际执行操作")
            print("\n运行以下命令执行实际迁移:")
            print(f"  python {__file__} --execute")
        else:
            print("\n✅ 迁移完成！")
            print("\n建议后续步骤:")
            print("  1. 运行 check-docs-health.py 验证文档健康度")
            print("  2. 更新项目根目录的 CLAUDE.md 中的文档路径")
            print("  3. 提交变更到 Git")

        print("=" * 60)


if __name__ == "__main__":
    import sys

    dry_run = "--execute" not in sys.argv
    docs_root = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "docs"

    migrator = DocMigrator(docs_root, dry_run=dry_run)
    migrator.migrate_all()
