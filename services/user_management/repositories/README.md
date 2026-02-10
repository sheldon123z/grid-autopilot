# User Management Repository Layer

## 概述

本目录包含用户管理系统的Repository层实现，提供数据库访问的抽象层。所有Repository类都基于`BaseRepository`，并支持多租户数据隔离。

## 架构设计

### 基础架构

```
BaseRepository (shared/db/repositories/)
    ├── 通用CRUD操作
    ├── 分页查询
    ├── 多租户过滤（organization_id）
    └── 事务管理

Repository层 (services/user_management/repositories/)
    ├── UserRepository - 用户管理
    ├── RoleRepository - 角色权限管理
    ├── OrganizationRepository - 组织管理
    └── AuditRepository - 审计日志管理
```

### 核心特性

1. **异步数据库操作** - 使用SQLAlchemy 2.0+ AsyncSession
2. **多租户支持** - 自动添加organization_id过滤
3. **密码安全** - bcrypt哈希（cost >= 12）
4. **类型安全** - 完整的类型注解
5. **错误处理** - 详细的日志记录和异常处理

## Repository类详解

### 1. BaseRepository

**位置**: `shared/db/repositories/base_repository.py`

**功能**:
- 通用CRUD操作（create, get, update, delete）
- 分页查询（paginate）
- 批量操作（create_many, delete_many）
- 事务管理（commit, rollback, flush）
- 自动多租户过滤

**核心方法**:
```python
async def get_by_id(id, organization_id=None) -> Optional[ModelType]
async def get_all(organization_id=None, skip=0, limit=100) -> List[ModelType]
async def count(organization_id=None, filters=None) -> int
async def create(data, organization_id=None) -> ModelType
async def update(id, data, organization_id=None) -> Optional[ModelType]
async def delete(id, organization_id=None, soft_delete=False) -> bool
async def paginate(page=1, size=20, organization_id=None, ...) -> tuple[List, int]
```

### 2. UserRepository

**位置**: `services/user_management/repositories/user_repository.py`

**功能**:
- 用户CRUD操作
- 密码管理（哈希、验证、修改）
- 账户状态管理（激活、禁用、锁定）
- 登录失败计数
- 用户搜索和分页

**核心方法**:
```python
# 用户创建和查询
async def create_user(username, email, password, organization_id, ...) -> User
async def get_user_by_username(username) -> Optional[User]
async def get_user_by_email(email) -> Optional[User]
async def get_user_with_roles(user_id, organization_id=None) -> Optional[User]
async def get_users_paginated(page=1, size=20, organization_id=None, search=None, ...) -> tuple[List[User], int]

# 密码管理
@staticmethod
def hash_password(password) -> str
@staticmethod
def verify_password(password, password_hash) -> bool
async def change_password(user_id, new_password, organization_id=None) -> Optional[User]

# 账户管理
async def activate_user(user_id, organization_id=None) -> Optional[User]
async def deactivate_user(user_id, organization_id=None) -> Optional[User]
async def lock_account(user_id, organization_id=None) -> Optional[User]
async def unlock_account(user_id, organization_id=None) -> Optional[User]
async def increment_failed_login(user_id) -> Optional[User]
async def reset_failed_login(user_id) -> Optional[User]
async def update_last_login(user_id) -> Optional[User]

# 更新和删除
async def update_user(user_id, email=None, full_name=None, ...) -> Optional[User]
async def delete_user(user_id, organization_id=None, soft_delete=True) -> bool
```

**密码策略**:
- 算法: bcrypt
- Cost Factor: 12
- 最小长度: 8字符
- 复杂度: 大小写字母、数字、特殊字符

**账户锁定策略**:
- 失败登录5次后自动锁定
- 锁定时间: 30分钟（需Service层实现）

### 3. RoleRepository

**位置**: `services/user_management/repositories/role_repository.py`

**功能**:
- 角色CRUD操作
- 权限分配和管理
- 用户角色关联
- 角色权限查询

**核心方法**:
```python
# 角色管理
async def create_role(name, slug, organization_id, description=None, ...) -> Role
async def get_role_by_slug(slug, organization_id) -> Optional[Role]
async def get_roles_with_permissions(organization_id, include_system=True) -> List[Role]
async def get_role_with_permissions(role_id, organization_id=None) -> Optional[Role]
async def get_default_role(organization_id) -> Optional[Role]
async def delete_role(role_id, organization_id=None) -> bool

# 权限管理
async def assign_permission_to_role(role_id, permission_id, organization_id=None) -> RolePermission
async def assign_permissions_to_role(role_id, permission_ids, organization_id=None) -> List[RolePermission]
async def remove_permission_from_role(role_id, permission_id, organization_id=None) -> bool
async def clear_role_permissions(role_id, organization_id=None) -> int

# 用户角色管理
async def get_user_roles(user_id, organization_id=None) -> List[Role]
async def assign_role_to_user(user_id, role_id, organization_id, assigned_by=None) -> UserRole
async def remove_role_from_user(user_id, role_id, organization_id) -> bool
async def get_role_user_count(role_id, organization_id=None) -> int
```

**约束**:
- 角色slug在组织内唯一
- 系统角色（is_system=True）不可删除
- 删除角色会级联删除角色权限和用户角色关联

### 4. OrganizationRepository

**位置**: `services/user_management/repositories/org_repository.py`

**功能**:
- 组织CRUD操作
- 用户组织关联
- 组织统计信息

**核心方法**:
```python
# 组织管理
async def create_organization(name, slug, description=None, ...) -> Organization
async def get_organization_by_slug(slug) -> Optional[Organization]
async def get_organization_with_user_count(organization_id) -> Optional[tuple[Organization, int]]
async def get_organizations_paginated(page=1, size=20, is_active=None, search=None, ...) -> tuple[List[Organization], int]
async def update_organization(organization_id, name=None, description=None, ...) -> Optional[Organization]
async def activate_organization(organization_id) -> Optional[Organization]
async def deactivate_organization(organization_id) -> Optional[Organization]
async def delete_organization(organization_id, soft_delete=True) -> bool

# 用户关联
async def get_user_organizations(user_id) -> List[Organization]
async def get_organization_users(organization_id, is_active=None) -> List[User]
async def get_organization_user_count(organization_id) -> int
```

**约束**:
- 组织slug全局唯一
- 删除组织会级联删除用户、角色等关联数据

### 5. AuditRepository

**位置**: `services/user_management/repositories/audit_repository.py`

**功能**:
- 审计日志创建
- 高级搜索和过滤
- 统计分析
- 日志清理

**核心方法**:
```python
# 日志创建
async def create_audit_log(action, organization_id, user_id=None, resource_type=None, ...) -> AuditLog

# 日志查询
async def get_audit_logs_paginated(page=1, size=20, organization_id=None, user_id=None, action=None, ...) -> tuple[List[AuditLog], int]
async def get_audit_logs_by_user(user_id, organization_id=None, limit=100) -> List[AuditLog]
async def get_audit_logs_by_resource(resource_type, resource_id, organization_id=None, limit=100) -> List[AuditLog]
async def get_audit_logs_by_action(action, organization_id=None, start_date=None, end_date=None, limit=100) -> List[AuditLog]
async def get_failed_operations(organization_id=None, start_date=None, end_date=None, limit=100) -> List[AuditLog]

# 统计和清理
async def get_audit_statistics(organization_id=None, start_date=None, end_date=None) -> Dict[str, Any]
async def cleanup_old_logs(days_to_keep=90, organization_id=None) -> int
```

**过滤选项**:
- 用户ID
- 操作类型（action）
- 资源类型（resource_type）
- 资源ID（resource_id）
- 状态（success/failure）
- 时间范围（start_date, end_date）
- 搜索（action, resource_type）

## 多租户支持

### 自动过滤

所有Repository方法都支持`organization_id`参数，用于多租户数据隔离：

```python
# 查询时自动添加organization_id过滤
users = await user_repo.get_all(organization_id=123)

# 创建时自动设置organization_id
user = await user_repo.create_user(
    username="john",
    email="john@example.com",
    password="SecurePass123!",
    organization_id=123  # 自动设置
)
```

### 跨组织访问防护

- 所有查询默认按organization_id过滤
- 更新和删除操作验证organization_id
- 防止跨组织数据访问

## 使用示例

### 基本使用

```python
from sqlalchemy.ext.asyncio import AsyncSession
from repositories import UserRepository, RoleRepository

async def example_usage(session: AsyncSession):
    # 创建repository
    user_repo = UserRepository(session)
    role_repo = RoleRepository(session)

    # 创建用户
    user = await user_repo.create_user(
        username="john.doe",
        email="john@example.com",
        password="SecurePass123!",
        organization_id=1,
        full_name="John Doe"
    )

    # 验证密码
    is_valid = user_repo.verify_password("SecurePass123!", user.password_hash)

    # 分配角色
    await role_repo.assign_role_to_user(
        user_id=user.id,
        role_id=1,
        organization_id=1
    )

    # 查询用户
    users, total = await user_repo.get_users_paginated(
        page=1,
        size=20,
        organization_id=1,
        search="john"
    )

    # 提交事务
    await session.commit()
```

### 分页查询

```python
# 分页查询用户
users, total = await user_repo.get_users_paginated(
    page=1,
    size=20,
    organization_id=1,
    search="john",
    is_active=True,
    order_by="created_at",
    order_desc=True
)

# 计算总页数
total_pages = (total + size - 1) // size
```

### 审计日志

```python
from repositories import AuditRepository

audit_repo = AuditRepository(session)

# 记录操作
await audit_repo.create_audit_log(
    action="create_user",
    organization_id=1,
    user_id=current_user.id,
    resource_type="user",
    resource_id=str(new_user.id),
    new_values={"username": new_user.username, "email": new_user.email},
    ip_address="192.168.1.100",
    user_agent="Mozilla/5.0...",
    status="success"
)

# 查询审计日志
logs, total = await audit_repo.get_audit_logs_paginated(
    page=1,
    size=20,
    organization_id=1,
    user_id=current_user.id,
    start_date=datetime.now() - timedelta(days=7)
)
```

## 测试

### 运行测试

```bash
# 运行所有Repository测试
cd services/user_management
pytest tests/test_repositories.py -v

# 运行特定测试类
pytest tests/test_repositories.py::TestUserRepository -v

# 运行特定测试方法
pytest tests/test_repositories.py::TestUserRepository::test_create_user -v

# 查看测试覆盖率
pytest tests/test_repositories.py --cov=repositories --cov-report=html
```

### 测试覆盖

每个Repository都有完整的测试覆盖：

- **OrganizationRepository**: 5个测试用例
- **UserRepository**: 12个测试用例
- **RoleRepository**: 8个测试用例
- **AuditRepository**: 6个测试用例

总计：31个测试用例

## 代码质量

### 静态检查

```bash
# 代码格式化
black repositories/ --line-length 100

# 代码检查
ruff check repositories/ --fix

# 类型检查
mypy repositories/
```

### 质量标准

- ✅ **PEP 8规范** - 使用Black格式化
- ✅ **类型注解** - 完整的类型标注
- ✅ **文档字符串** - 详细的docstring
- ✅ **错误处理** - try-except和日志记录
- ✅ **测试覆盖** - 预期覆盖率 > 90%

## 性能优化

### 查询优化

1. **索引使用** - 所有查询条件都有对应索引
2. **分页查询** - 使用LIMIT/OFFSET避免全表扫描
3. **关联加载** - 使用joinedload预加载关联数据
4. **查询限制** - 默认限制返回数量

### 缓存策略（预留）

Repository层专注数据访问，缓存策略在Service层实现：

- Token缓存（Redis）
- 权限缓存（Redis）
- 组织信息缓存（Redis）

## 安全考虑

### 密码安全

- bcrypt哈希（cost=12）
- 密码不以明文存储
- 验证失败时使用常量时间比较

### 多租户隔离

- 所有查询自动添加organization_id过滤
- 更新和删除操作验证organization_id
- 防止跨组织数据泄露

### SQL注入防护

- 使用参数化查询
- SQLAlchemy ORM防护
- 输入验证在Service层

## 未来扩展

### 计划功能

1. **读写分离** - 支持读库和写库分离
2. **分区支持** - 大表按organization_id分区
3. **缓存集成** - Repository层直接支持缓存
4. **批量操作优化** - 更高效的批量插入和更新
5. **软删除增强** - 统一的软删除标记和恢复

### 扩展点

- `BaseRepository` - 可扩展更多通用方法
- 自定义查询构造器 - 复杂查询的DSL
- 数据库迁移脚本 - Alembic集成

## 相关文档

- [数据库设计](../openspec/changes/add-user-management-system/design.md)
- [API设计](../openspec/changes/add-user-management-system/design.md#api-design)
- [测试指南](../tests/README.md)
- [部署指南](../../docs/deploy-user-management.md)
