#!/usr/bin/env python3
"""
数据迁移脚本：将现有demo users迁移到用户管理系统

任务来源: tasks.md Phase 4.4.1-4.4.6

功能:
- 导出现有demo users（admin, operator, viewer）
- 转换数据为新schema格式
- 导入到用户管理系统数据库
- 验证数据完整性
- 创建初始管理员账户（如果demo users不可用）

使用方法:
1. 确保数据库已启动并配置在 .env 文件中
2. 确保已安装依赖: pip install sqlalchemy asyncpg passlib pydantic-settings
3. 运行脚本: python scripts/migrate-demo-users.py

注意事项:
- 此脚本会在目标数据库中创建组织、角色、权限和用户
- 如果数据库中已存在同名用户，可能会报错
- 建议在空数据库上运行此脚本
- 默认密码在脚本完成后会显示，请及时更改

数据库要求:
- PostgreSQL 12+ with asyncpg driver
- 已运行数据库迁移（alembic upgrade head）
"""

import asyncio
import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent.parent))
sys.path.insert(0, str(Path(__file__).parent.parent / "services" / "user-management"))

from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker
from passlib.context import CryptContext

# 导入用户管理系统的模型
from models.database import (
    User, Role, Permission, Organization, UserRole, RolePermission
)
from config import settings

# 密码加密
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


class DemoUserMigrator:
    """Demo用户迁移器"""

    def __init__(self, target_db_url: str):
        """
        初始化迁移器

        Args:
            target_db_url: 目标数据库URL
        """
        self.target_db_url = target_db_url
        self.engine = None
        self.SessionLocal = None

    async def setup(self):
        """设置数据库连接"""
        self.engine = create_async_engine(
            self.target_db_url,
            echo=True,
            pool_pre_ping=True
        )
        self.SessionLocal = sessionmaker(
            self.engine,
            class_=AsyncSession,
            expire_on_commit=False
        )

    async def close(self):
        """关闭数据库连接"""
        if self.engine:
            await self.engine.dispose()

    async def export_demo_users(self) -> List[Dict]:
        """
        导出现有demo users

        任务: 4.4.2 导出现有demo users（admin, operator, viewer）

        Returns:
            demo用户列表
        """
        print("📤 导出demo用户...")

        # Demo用户定义（来自shared/auth/fastapi_auth.py）
        demo_users = [
            {
                "username": "admin",
                "email": "admin@gridautopilot.com",
                "full_name": "System Administrator",
                "password": "Admin123!@#",
                "roles": ["admin"],
                "is_active": True,
            },
            {
                "username": "operator",
                "email": "operator@gridautopilot.com",
                "full_name": "System Operator",
                "password": "Operator123!@#",
                "roles": ["operator"],
                "is_active": True,
            },
            {
                "username": "viewer",
                "email": "viewer@gridautopilot.com",
                "full_name": "System Viewer",
                "password": "Viewer123!@#",
                "roles": ["viewer"],
                "is_active": True,
            },
        ]

        print(f"✅ 导出了 {len(demo_users)} 个demo用户")
        return demo_users

    async def transform_data(self, demo_users: List[Dict]) -> Dict:
        """
        转换数据为新schema格式

        任务: 4.4.3 转换数据为新schema格式

        Args:
            demo_users: demo用户列表

        Returns:
            转换后的数据（包含组织、角色、用户）
        """
        print("🔄 转换数据格式...")

        # 创建默认组织
        default_org = {
            "name": "Default Organization",
            "slug": "default",
            "description": "Default organization for migrated users",
            "is_active": True,
        }

        # 创建系统角色
        system_roles = [
            {
                "name": "admin",
                "slug": "admin",
                "description": "System administrator with full access",
                "is_system": True,
                "is_default": False,
                "permissions": {
                    "users": ["read", "write", "delete"],
                    "roles": ["read", "write", "delete"],
                    "organizations": ["read", "write", "delete"],
                    "audit": ["read", "write"],
                },
            },
            {
                "name": "operator",
                "slug": "operator",
                "description": "System operator with read/write access",
                "is_system": True,
                "is_default": False,
                "permissions": {
                    "users": ["read", "write"],
                    "roles": ["read"],
                    "organizations": ["read"],
                    "audit": ["read"],
                },
            },
            {
                "name": "viewer",
                "slug": "viewer",
                "description": "System viewer with read-only access",
                "is_system": True,
                "is_default": True,
                "permissions": {
                    "users": ["read"],
                    "roles": ["read"],
                    "organizations": ["read"],
                    "audit": ["read"],
                },
            },
        ]

        # 转换用户数据
        transformed_users = []
        for user in demo_users:
            transformed_users.append({
                "username": user["username"],
                "email": user["email"],
                "full_name": user["full_name"],
                "password_hash": pwd_context.hash(user["password"]),
                "is_active": user["is_active"],
                "roles": user["roles"],
            })

        print(f"✅ 转换完成: 1个组织, {len(system_roles)}个角色, {len(transformed_users)}个用户")

        return {
            "organization": default_org,
            "roles": system_roles,
            "users": transformed_users,
        }

    async def import_to_database(self, transformed_data: Dict):
        """
        导入到生产数据库

        任务: 4.4.4 导入到生产数据库

        Args:
            transformed_data: 转换后的数据
        """
        print("📥 导入数据到数据库...")

        async with self.SessionLocal() as session:
            try:
                # 1. 创建默认组织
                org_data = transformed_data["organization"]
                organization = Organization(**org_data)
                session.add(organization)
                await session.flush()  # 获取organization_id
                print(f"✅ 创建组织: {organization.name} (ID: {organization.id})")

                # 2. 创建系统权限
                permissions_map = {}
                all_permissions = set()

                # 收集所有权限
                for role_data in transformed_data["roles"]:
                    for resource, actions in role_data["permissions"].items():
                        for action in actions:
                            all_permissions.add((resource, action))

                # 创建权限
                for resource, action in sorted(all_permissions):
                    permission = Permission(
                        resource=resource,
                        action=action,
                        description=f"Permission to {action} {resource}",
                        is_system=True,
                    )
                    session.add(permission)
                    permissions_map[f"{resource}:{action}"] = permission

                await session.flush()
                print(f"✅ 创建 {len(permissions_map)} 个权限")

                # 3. 创建角色并分配权限
                roles_map = {}
                for role_data in transformed_data["roles"]:
                    role = Role(
                        name=role_data["name"],
                        slug=role_data["slug"],
                        description=role_data["description"],
                        is_system=role_data["is_system"],
                        is_default=role_data["is_default"],
                        permissions=role_data["permissions"],  # Store as JSONB
                        organization_id=organization.id,
                    )
                    session.add(role)
                    await session.flush()

                    # 创建 Role-Permission 关联
                    perm_count = 0
                    for resource, actions in role_data["permissions"].items():
                        for action in actions:
                            perm_key = f"{resource}:{action}"
                            if perm_key in permissions_map:
                                role_perm = RolePermission(
                                    role_id=role.id,
                                    permission_id=permissions_map[perm_key].id,
                                )
                                session.add(role_perm)
                                perm_count += 1

                    roles_map[role_data["name"]] = role
                    print(f"✅ 创建角色: {role.name} ({perm_count}个权限)")

                await session.flush()

                # 4. 创建用户并分配角色
                for user_data in transformed_data["users"]:
                    user = User(
                        username=user_data["username"],
                        email=user_data["email"],
                        full_name=user_data["full_name"],
                        password_hash=user_data["password_hash"],
                        is_active=user_data["is_active"],
                        organization_id=organization.id,
                    )
                    session.add(user)
                    await session.flush()

                    # 分配角色
                    for role_name in user_data["roles"]:
                        if role_name in roles_map:
                            user_role = UserRole(
                                user_id=user.id,
                                role_id=roles_map[role_name].id,
                                organization_id=organization.id,
                            )
                            session.add(user_role)

                    print(f"✅ 创建用户: {user.username} (角色: {', '.join(user_data['roles'])})")

                # 提交所有更改
                await session.commit()
                print("✅ 所有数据导入成功！")

            except Exception as e:
                await session.rollback()
                print(f"❌ 导入失败: {e}")
                raise

    async def verify_data_integrity(self) -> bool:
        """
        验证数据完整性

        任务: 4.4.5 验证数据完整性

        Returns:
            验证是否通过
        """
        print("🔍 验证数据完整性...")

        async with self.SessionLocal() as session:
            try:
                # 验证组织数量
                from sqlalchemy import select, func
                org_count = await session.scalar(select(func.count(Organization.id)))
                print(f"✓ 组织数量: {org_count}")

                # 验证角色数量
                role_count = await session.scalar(select(func.count(Role.id)))
                print(f"✓ 角色数量: {role_count}")

                # 验证用户数量
                user_count = await session.scalar(select(func.count(User.id)))
                print(f"✓ 用户数量: {user_count}")

                # 验证权限数量
                perm_count = await session.scalar(select(func.count(Permission.id)))
                print(f"✓ 权限数量: {perm_count}")

                # 验证管理员用户
                admin_user = await session.scalar(
                    select(User).where(User.username == "admin")
                )
                if admin_user:
                    print(f"✓ 管理员用户存在: {admin_user.username}")
                    print(f"  - Email: {admin_user.email}")
                    print(f"  - Active: {admin_user.is_active}")
                    print(f"  - Organization: {admin_user.organization_id}")
                else:
                    print("❌ 管理员用户不存在！")
                    return False

                # 验证数据关联
                if org_count >= 1 and role_count >= 3 and user_count >= 3 and perm_count >= 10:
                    print("✅ 数据完整性验证通过！")
                    return True
                else:
                    print("❌ 数据不完整！")
                    return False

            except Exception as e:
                print(f"❌ 验证失败: {e}")
                return False

    async def migrate(self):
        """
        执行完整迁移流程

        任务: 4.4.1-4.4.6 完整流程
        """
        print("=" * 80)
        print("开始数据迁移")
        print("=" * 80)

        try:
            # 1. 导出demo users
            demo_users = await self.export_demo_users()

            # 2. 转换数据格式
            transformed_data = await self.transform_data(demo_users)

            # 3. 导入到数据库
            await self.import_to_database(transformed_data)

            # 4. 验证数据完整性
            is_valid = await self.verify_data_integrity()

            if is_valid:
                print("\n" + "=" * 80)
                print("✅ 数据迁移成功完成！")
                print("=" * 80)
                print("\n默认登录凭证:")
                print("  管理员 - 用户名: admin, 密码: Admin123!@#")
                print("  操作员 - 用户名: operator, 密码: Operator123!@#")
                print("  查看者 - 用户名: viewer, 密码: Viewer123!@#")
                return True
            else:
                print("\n❌ 数据验证失败，迁移未完成")
                return False

        except Exception as e:
            print(f"\n❌ 迁移过程出错: {e}")
            import traceback
            traceback.print_exc()
            return False


async def main():
    """主函数"""
    print("Grid AutoPilot - 用户数据迁移工具")
    print("=" * 80)

    # 从环境变量或配置获取数据库URL
    database_url = settings.DATABASE_URL

    # 确保使用异步驱动
    if database_url.startswith("postgresql://"):
        database_url = database_url.replace("postgresql://", "postgresql+asyncpg://")

    print(f"目标数据库: {database_url.split('@')[1] if '@' in database_url else 'local'}")

    # 执行迁移
    migrator = DemoUserMigrator(database_url)
    await migrator.setup()

    try:
        success = await migrator.migrate()
        sys.exit(0 if success else 1)
    finally:
        await migrator.close()


if __name__ == "__main__":
    asyncio.run(main())
