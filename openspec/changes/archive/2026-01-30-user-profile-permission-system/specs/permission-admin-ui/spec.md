# Permission Admin UI Specification

权限管理前端界面，支持可视化配置角色和权限。

## ADDED Requirements

### Requirement: Admin can access permission management page
系统 SHALL 提供权限管理页面入口，仅限拥有 `roles:read` 权限的用户访问。

#### Scenario: Successful access
- **WHEN** 拥有 `roles:read` 权限的用户访问 `/admin/roles`
- **THEN** 系统显示角色管理页面

#### Scenario: Unauthorized access
- **WHEN** 没有 `roles:read` 权限的用户访问 `/admin/roles`
- **THEN** 系统显示 403 权限不足页面

---

### Requirement: Admin can view all roles
系统 SHALL 在角色管理页面显示所有角色列表，包括名称、描述、用户数量、权限数量。

#### Scenario: Display role list
- **WHEN** 管理员访问角色管理页面
- **THEN** 系统显示角色表格，包含列：角色名称、显示名称、描述、用户数、权限数、系统角色标记、操作按钮

#### Scenario: System role indicator
- **WHEN** 角色列表中包含系统内置角色
- **THEN** 系统角色显示特殊标记（如徽章或图标），且删除按钮禁用

---

### Requirement: Admin can create new role
系统 SHALL 允许拥有 `roles:write` 权限的管理员创建新角色。

#### Scenario: Open create role dialog
- **WHEN** 管理员点击"新建角色"按钮
- **THEN** 系统显示创建角色对话框，包含：名称、显示名称、描述、权限选择

#### Scenario: Successful role creation
- **WHEN** 管理员填写角色信息并选择权限后点击确认
- **THEN** 系统创建角色，关闭对话框，刷新角色列表，显示成功提示

#### Scenario: Duplicate role name
- **WHEN** 管理员创建与已有角色同名的角色
- **THEN** 系统显示错误提示 "角色名称已存在"

---

### Requirement: Admin can edit existing role
系统 SHALL 允许管理员编辑非系统角色的信息和权限。

#### Scenario: Edit role information
- **WHEN** 管理员点击角色的编辑按钮
- **THEN** 系统显示编辑对话框，预填充当前角色信息

#### Scenario: Modify role permissions
- **WHEN** 管理员在编辑对话框中添加或移除权限后保存
- **THEN** 系统更新角色权限，拥有该角色的用户权限立即生效（下次 Token 刷新时）

#### Scenario: Cannot edit system role permissions
- **WHEN** 管理员尝试编辑系统角色的权限
- **THEN** 权限选择器禁用，显示提示 "系统角色权限不可修改"

---

### Requirement: Admin can delete custom role
系统 SHALL 允许管理员删除非系统角色，需要二次确认。

#### Scenario: Delete confirmation
- **WHEN** 管理员点击删除按钮
- **THEN** 系统显示确认对话框 "确定要删除角色 'xxx' 吗？该角色下的 N 个用户将失去相关权限。"

#### Scenario: Successful deletion
- **WHEN** 管理员确认删除
- **THEN** 系统删除角色及其关联的权限和用户关系，刷新列表

#### Scenario: Cannot delete system role
- **WHEN** 管理员尝试删除系统角色
- **THEN** 删除按钮禁用或隐藏

---

### Requirement: Admin can view role details
系统 SHALL 提供角色详情页面，显示完整的权限列表和用户列表。

#### Scenario: View role permissions
- **WHEN** 管理员点击角色名称进入详情页
- **THEN** 系统显示该角色拥有的所有权限，按资源分组展示

#### Scenario: View role users
- **WHEN** 管理员查看角色详情的用户标签页
- **THEN** 系统显示拥有该角色的所有用户列表

---

### Requirement: Admin can assign roles to users
系统 SHALL 提供用户角色分配界面，支持批量操作。

#### Scenario: View user roles
- **WHEN** 管理员在用户列表点击"管理角色"
- **THEN** 系统显示该用户当前拥有的角色，以及可分配的角色列表

#### Scenario: Assign role to user
- **WHEN** 管理员勾选一个角色并确认
- **THEN** 系统将角色分配给用户，用户下次 Token 刷新时获得新权限

#### Scenario: Remove role from user
- **WHEN** 管理员取消勾选一个角色并确认
- **THEN** 系统移除用户的该角色，用户下次 Token 刷新时失去相关权限

#### Scenario: Prevent removing last admin
- **WHEN** 管理员尝试移除系统中最后一个拥有 admin 角色的用户的 admin 角色
- **THEN** 系统拒绝操作并显示错误 "系统必须保留至少一个管理员"

---

### Requirement: Permission selector supports search and filter
系统 SHALL 在权限选择器中提供搜索和按资源分组筛选功能。

#### Scenario: Search permissions
- **WHEN** 管理员在权限选择器中输入 "user"
- **THEN** 系统过滤显示包含 "user" 的权限（如 users:read, users:write）

#### Scenario: Filter by resource
- **WHEN** 管理员选择资源筛选器中的 "reports"
- **THEN** 系统只显示 reports 相关的权限

#### Scenario: Select all permissions for resource
- **WHEN** 管理员点击资源分组的"全选"按钮
- **THEN** 系统勾选该资源下的所有权限

---

### Requirement: UI shows permission inheritance preview
系统 SHALL 在分配角色时预览用户最终拥有的权限集合。

#### Scenario: Preview combined permissions
- **WHEN** 管理员为用户添加新角色时
- **THEN** 系统显示预览："添加此角色后，用户将拥有以下权限：[权限列表]"

#### Scenario: Highlight new permissions
- **WHEN** 预览显示最终权限时
- **THEN** 新增的权限以高亮或特殊样式标记，区分于已有权限
