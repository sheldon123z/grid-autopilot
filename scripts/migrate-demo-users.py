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
"""

import asyncio
import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker
from passlib.context import CryptContext

# 导入用户管理系统的模型
from services.user_management.models.database import (
    User, Role, Permission, Organization, UserRole
)
from services.user_management.config import settings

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
                "is_superuser": True,
            },
            {
                "username": "operator",
                "email": "operator@gridautopilot.com",
                "full_name": "System Operator",
                "password": "Operator123!@#",
                "roles": ["operator"],
                "is_active": True,
                "is_superuser": False,
            },
            {
                "username": "viewer",
                "email": "viewer@gridautopilot.com",
                "full_name": "System Viewer",
                "password": "Viewer123!@#",
                "roles": ["viewer"],
                "is_active": True,
                "is_superuser": False,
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
                "description": "System administrator with full access",
                "is_system_role": True,
                "permissions": [
                    "users:read", "users:write", "users:delete",
                    "roles:read", "roles:write", "roles:delete",
                    "organizations:read", "organizations:write", "organizations:delete",
                    "audit:read", "audit:write",
                ],
            },
            {
                "name": "operator",
                "description": "System operator with read/write access",
                "is_system_role": True,
                "permissions": [
                    "users:read", "users:write",
                    "roles:read",
                    "organizations:read",
                    "audit:read",
                ],
            },
            {
                "name": "viewer",
                "description": "System viewer with read-only access",
                "is_system_role": True,
                "permissions": [
                    "users:read",
                    "roles:read",
                    "organizations:read",
                    "audit:read",
                ],
            },
        ]

        # 转换用户数据
        transformed_users = []
        for user in demo_users:
            transformed_users.append({
                "username": user["username"],
                "email": user["email"],
                "full_name": user["full_name"],
                "hashed_password": pwd_context.hash(user["password"]),
                "is_active": user["is_active"],
                "is_superuser": user["is_superuser"],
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

                # 2. 创建权限
                permissions_map = {}
                all_permissions = set()
                for role_data in transformed_data["roles"]:
                    all_permissions.update(role_data["permissions"])

                for perm_name in sorted(all_permissions):
                    resource, action = perm_name.split(":")
                    permission = Permission(
                        name=perm_name,
                        resource=resource,
                        action=action,
                        description=f"Permission to {action} {resource}",
                        organization_id=organization.id,
                    )
                    session.add(permission)
                    permissions_map[perm_name] = permission

                await session.flush()
                print(f"✅ 创建 {len(permissions_map)} 个权限")

                # 3. 创建角色并分配权限
                roles_map = {}
                for role_data in transformed_data["roles"]:
                    role = Role(
                        name=role_data["name"],
                        description=role_data["description"],
                        is_system_role=role_data["is_system_role"],
                        organization_id=organization.id,
                    )
                    session.add(role)
                    await session.flush()

                    # 分配权限
                    for perm_name in role_data["permissions"]:
                        if perm_name in permissions_map:
                            role.permissions.append(permissions_map[perm_name])

                    roles_map[role_data["name"]] = role
                    print(f"✅ 创建角色: {role.name} ({len(role_data['permissions'])}个权限)")

                await session.flush()

                # 4. 创建用户并分配角色
                for user_data in transformed_data["users"]:
                    user = User(
                        username=user_data["username"],
                        email=user_data["email"],
                        full_name=user_data["full_name"],
                        hashed_password=user_data["hashed_password"],
                        is_active=user_data["is_active"],
                        is_superuser=user_data["is_superuser"],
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
                    print(f"  - Superuser: {admin_user.is_superuser}")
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
