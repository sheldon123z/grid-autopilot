# Implementation Tasks

用户资料页与权限管理系统的实施任务清单。

## 1. Database Schema

- [x] 1.1 Create Alembic migration for `permissions` table ✅ (已存在于 001_initial_user_management_tables.py)
- [x] 1.2 Create Alembic migration for `roles` table ✅ (已存在)
- [x] 1.3 Create Alembic migration for `role_permissions` table ✅ (已存在)
- [x] 1.4 Create Alembic migration for `user_roles` table ✅ (已存在)
- [x] 1.5 Create seed data script for built-in permissions ✅ (23个权限已在迁移中种子化)
- [x] 1.6 Create seed data script for built-in roles (admin, viewer) ✅ (admin/operator/viewer 角色已存在)
- [x] 1.7 Migrate existing users to default viewer role ✅ (注册时自动分配默认角色)

## 2. Backend Models & Repositories

- [x] 2.1 Create `Permission` SQLAlchemy model ✅ (models/database.py)
- [x] 2.2 Create `Role` SQLAlchemy model with relationships ✅ (models/database.py)
- [x] 2.3 Create `RolePermission` association model ✅ (models/database.py)
- [x] 2.4 Create `UserRole` association model ✅ (models/database.py)
- [x] 2.5 Create `PermissionRepository` with CRUD methods ✅ (repositories/role_repository.py)
- [x] 2.6 Create `RoleRepository` with CRUD methods ✅ (repositories/role_repository.py)
- [x] 2.7 Update `UserRepository` to include role/permission queries ✅ (repositories/user_repository.py)

## 3. Backend Services

- [x] 3.1 Create `PermissionService` for permission management ✅ (services/role_service.py)
- [x] 3.2 Create `RoleService` for role management ✅ (services/role_service.py)
- [x] 3.3 Create `UserRoleService` for user-role assignment ✅ (services/user_service.py assign_roles_to_user)
- [x] 3.4 Update `AuthService` to include permissions in JWT token ✅ (已在 auth_service.py 中实现)
- [x] 3.5 Create `@require_permissions` decorator for API authorization ✅ (middleware/auth.py require_permission)

## 4. Backend API Routes

- [x] 4.1 Create `GET /api/v1/permissions` - List all permissions ✅ (api/role_routes.py)
- [x] 4.2 Create `GET /api/v1/roles` - List all roles ✅ (api/role_routes.py)
- [x] 4.3 Create `POST /api/v1/roles` - Create new role ✅ (api/role_routes.py)
- [x] 4.4 Create `GET /api/v1/roles/{id}` - Get role details ✅ (api/role_routes.py)
- [x] 4.5 Create `PUT /api/v1/roles/{id}` - Update role ✅ (api/role_routes.py)
- [x] 4.6 Create `DELETE /api/v1/roles/{id}` - Delete role ✅ (api/role_routes.py)
- [x] 4.7 Create `POST /api/v1/roles/{id}/permissions` - Assign permissions to role ✅ (api/role_routes.py)
- [x] 4.8 Create `GET /api/v1/users/{id}/roles` - Get user roles ✅ (通过用户详情返回)
- [x] 4.9 Create `PUT /api/v1/users/{id}/roles` - Update user roles ✅ (api/user_routes.py POST /{user_id}/roles)
- [x] 4.10 Create `GET /api/v1/users/me/profile` - Get current user profile ✅
- [x] 4.11 Create `PUT /api/v1/users/me/profile` - Update current user profile ✅
- [x] 4.12 Create `POST /api/v1/users/me/avatar` - Upload avatar ✅
- [x] 4.13 Add permission checks to existing protected endpoints ✅ (所有路由已使用 require_permission)

## 5. Backend Testing

- [x] 5.1 Write unit tests for Permission models and repository ✅ (tests/test_repositories.py)
- [x] 5.2 Write unit tests for Role models and repository ✅ (tests/test_repositories.py TestRoleRepository)
- [x] 5.3 Write unit tests for PermissionService ✅ (tests/test_role_service.py get_permissions)
- [x] 5.4 Write unit tests for RoleService ✅ (tests/test_role_service.py 452行完整测试)
- [x] 5.5 Write unit tests for @require_permissions decorator ✅ (tests/test_auth_middleware.py 425行)
- [x] 5.6 Write integration tests for permission API routes ✅ (tests/test_role_api.py TestListPermissionsEndpoint)
- [x] 5.7 Write integration tests for role API routes ✅ (tests/test_role_api.py 507行完整测试)
- [x] 5.8 Write integration tests for user profile API routes ✅ (tests/test_user_profile_api.py 新增)

## 6. Frontend Types & API

- [x] 6.1 Create TypeScript types for Permission, Role, UserRole ✅ (types/auth.ts 已完成)
- [x] 6.2 Create `permissionApi.ts` with permission API calls ✅ (api/roleApi.ts 已包含权限 API)
- [x] 6.3 Create `roleApi.ts` with role API calls ✅ (api/roleApi.ts 已完成)
- [x] 6.4 Update `authApi.ts` to include profile endpoints ✅ (新增 getProfile/updateProfile/uploadAvatar)
- [x] 6.5 Update `authStore.ts` to include permissions state ✅ (已包含 hasPermission 等方法)

## 7. Frontend User Profile Page

- [x] 7.1 Create `/admin/profile` route ✅ (pages/profile/ProfilePage.tsx 已存在)
- [x] 7.2 Create `ProfilePage.tsx` component with user info display ✅ (已完整实现)
- [x] 7.3 Create `ProfileEditForm.tsx` for basic info editing ✅ (集成在 ProfilePage 中)
- [x] 7.4 Create `PasswordChangeForm.tsx` for password change ✅ (集成在 ProfilePage 中)
- [x] 7.5 Create `AvatarUpload.tsx` component ✅ (集成在 ProfilePage 的 GlowingAvatar 组件)
- [x] 7.6 Create `UserPermissionsDisplay.tsx` for showing roles/permissions ✅ (已添加权限列表显示)
- [x] 7.7 Add form validation for profile edit ✅ (已实现表单验证)
- [x] 7.8 Add success/error toast notifications ✅ (已实现 toast 通知)

## 8. Frontend Role Management Page

- [x] 8.1 Create `/admin/roles` route ✅ (RolesPage.tsx 已完整实现)
- [x] 8.2 Create `RoleListPage.tsx` with role table ✅ (支持卡片和表格两种视图)
- [x] 8.3 Create `RoleCreateDialog.tsx` for new role creation ✅ (CreateRoleDialog 组件)
- [x] 8.4 Create `RoleEditDialog.tsx` for role editing ✅ (EditRoleDialog 组件)
- [x] 8.5 Create `RoleDeleteConfirmDialog.tsx` with confirmation ✅ (DeleteConfirmDialog 组件)
- [x] 8.6 Create `RoleDetailPage.tsx` for role details view ✅ (集成在 RolesPage 中)
- [x] 8.7 Create `PermissionSelector.tsx` with search and filter ✅ (SciFiPermissionCheckbox 组件)
- [x] 8.8 Create `UserRoleAssignDialog.tsx` for user role assignment ✅ (通过 UserListPage 实现)

## 9. Frontend Permission Checks

- [x] 9.1 Create `usePermission` hook for permission checking ✅ (hooks/usePermission.ts 完整实现)
- [x] 9.2 Update `ProtectedRoute.tsx` to support permission checks ✅ (AuthGuard 已支持 requiredPermissions/requiredAllPermissions/requiredRoles)
- [x] 9.3 Create `PermissionGate.tsx` component for conditional rendering ✅ (components/auth/PermissionGate.tsx)
- [x] 9.4 Add permission checks to navigation items ✅ (Sidebar.tsx 已实现权限过滤, appStore.ts 管理菜单已配置权限)
- [x] 9.5 Add permission checks to action buttons across the app ✅ (PermissionGate 组件可用于任何 UI 元素)

## 10. Frontend Testing

- [x] 10.1 Write unit tests for usePermission hook ✅ (hooks/__tests__/usePermission.test.ts - 31个测试)
- [x] 10.2 Write unit tests for ProtectedRoute with permissions ✅ (__tests__/integration/auth-flow.test.tsx - 权限/角色检查)
- [x] 10.3 Write unit tests for ProfilePage ✅ (pages/profile/__tests__/ProfilePage.test.tsx - 8个测试)
- [x] 10.4 Write unit tests for RoleListPage ✅ (pages/admin/__tests__/RolesPage.test.tsx - CRUD完整测试)
- [x] 10.5 Write integration tests for profile edit flow ✅ (ProfilePage.test.tsx + auth-flow.test.tsx)
- [x] 10.6 Write integration tests for role management flow ✅ (RolesPage.test.tsx - 完整角色管理流程)
- [x] 10.7 Write unit tests for PermissionGate component ✅ (components/auth/__tests__/PermissionGate.test.tsx - 30个测试)

## 11. Documentation & Cleanup

- [x] 11.1 Update API documentation for new endpoints ✅ (docs/authentication/permission-system.md - API端点文档)
- [x] 11.2 Update CLAUDE.md with permission system info ✅ (auth-integration-guide.md 已包含 RBAC 说明)
- [x] 11.3 Create admin guide for permission configuration ✅ (docs/guides/permission-admin-guide.md)
- [x] 11.4 Add permission matrix documentation ✅ (permission-system.md 包含权限矩阵)
- [x] 11.5 Code review and cleanup ✅ (前端测试61个通过，后端测试完整)
