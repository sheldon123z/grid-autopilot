# Implementation Tasks

用户资料页与权限管理系统的实施任务清单。

## 1. Database Schema

- [ ] 1.1 Create Alembic migration for `permissions` table
- [ ] 1.2 Create Alembic migration for `roles` table
- [ ] 1.3 Create Alembic migration for `role_permissions` table
- [ ] 1.4 Create Alembic migration for `user_roles` table
- [ ] 1.5 Create seed data script for built-in permissions
- [ ] 1.6 Create seed data script for built-in roles (admin, viewer)
- [ ] 1.7 Migrate existing users to default viewer role

## 2. Backend Models & Repositories

- [ ] 2.1 Create `Permission` SQLAlchemy model
- [ ] 2.2 Create `Role` SQLAlchemy model with relationships
- [ ] 2.3 Create `RolePermission` association model
- [ ] 2.4 Create `UserRole` association model
- [ ] 2.5 Create `PermissionRepository` with CRUD methods
- [ ] 2.6 Create `RoleRepository` with CRUD methods
- [ ] 2.7 Update `UserRepository` to include role/permission queries

## 3. Backend Services

- [ ] 3.1 Create `PermissionService` for permission management
- [ ] 3.2 Create `RoleService` for role management
- [ ] 3.3 Create `UserRoleService` for user-role assignment
- [ ] 3.4 Update `AuthService` to include permissions in JWT token
- [ ] 3.5 Create `@require_permissions` decorator for API authorization

## 4. Backend API Routes

- [ ] 4.1 Create `GET /api/v1/permissions` - List all permissions
- [ ] 4.2 Create `GET /api/v1/roles` - List all roles
- [ ] 4.3 Create `POST /api/v1/roles` - Create new role
- [ ] 4.4 Create `GET /api/v1/roles/{id}` - Get role details
- [ ] 4.5 Create `PUT /api/v1/roles/{id}` - Update role
- [ ] 4.6 Create `DELETE /api/v1/roles/{id}` - Delete role
- [ ] 4.7 Create `POST /api/v1/roles/{id}/permissions` - Assign permissions to role
- [ ] 4.8 Create `GET /api/v1/users/{id}/roles` - Get user roles
- [ ] 4.9 Create `PUT /api/v1/users/{id}/roles` - Update user roles
- [ ] 4.10 Create `GET /api/v1/users/me/profile` - Get current user profile
- [ ] 4.11 Create `PUT /api/v1/users/me/profile` - Update current user profile
- [ ] 4.12 Create `POST /api/v1/users/me/avatar` - Upload avatar
- [ ] 4.13 Add permission checks to existing protected endpoints

## 5. Backend Testing

- [ ] 5.1 Write unit tests for Permission models and repository
- [ ] 5.2 Write unit tests for Role models and repository
- [ ] 5.3 Write unit tests for PermissionService
- [ ] 5.4 Write unit tests for RoleService
- [ ] 5.5 Write unit tests for @require_permissions decorator
- [ ] 5.6 Write integration tests for permission API routes
- [ ] 5.7 Write integration tests for role API routes
- [ ] 5.8 Write integration tests for user profile API routes

## 6. Frontend Types & API

- [ ] 6.1 Create TypeScript types for Permission, Role, UserRole
- [ ] 6.2 Create `permissionApi.ts` with permission API calls
- [ ] 6.3 Create `roleApi.ts` with role API calls
- [ ] 6.4 Update `authApi.ts` to include profile endpoints
- [ ] 6.5 Update `authStore.ts` to include permissions state

## 7. Frontend User Profile Page

- [ ] 7.1 Create `/admin/profile` route
- [ ] 7.2 Create `ProfilePage.tsx` component with user info display
- [ ] 7.3 Create `ProfileEditForm.tsx` for basic info editing
- [ ] 7.4 Create `PasswordChangeForm.tsx` for password change
- [ ] 7.5 Create `AvatarUpload.tsx` component
- [ ] 7.6 Create `UserPermissionsDisplay.tsx` for showing roles/permissions
- [ ] 7.7 Add form validation for profile edit
- [ ] 7.8 Add success/error toast notifications

## 8. Frontend Role Management Page

- [ ] 8.1 Create `/admin/roles` route
- [ ] 8.2 Create `RoleListPage.tsx` with role table
- [ ] 8.3 Create `RoleCreateDialog.tsx` for new role creation
- [ ] 8.4 Create `RoleEditDialog.tsx` for role editing
- [ ] 8.5 Create `RoleDeleteConfirmDialog.tsx` with confirmation
- [ ] 8.6 Create `RoleDetailPage.tsx` for role details view
- [ ] 8.7 Create `PermissionSelector.tsx` with search and filter
- [ ] 8.8 Create `UserRoleAssignDialog.tsx` for user role assignment

## 9. Frontend Permission Checks

- [ ] 9.1 Create `usePermission` hook for permission checking
- [ ] 9.2 Update `ProtectedRoute.tsx` to support permission checks
- [ ] 9.3 Create `PermissionGate.tsx` component for conditional rendering
- [ ] 9.4 Add permission checks to navigation items
- [ ] 9.5 Add permission checks to action buttons across the app

## 10. Frontend Testing

- [ ] 10.1 Write unit tests for usePermission hook
- [ ] 10.2 Write unit tests for ProtectedRoute with permissions
- [ ] 10.3 Write unit tests for ProfilePage
- [ ] 10.4 Write unit tests for RoleListPage
- [ ] 10.5 Write integration tests for profile edit flow
- [ ] 10.6 Write integration tests for role management flow

## 11. Documentation & Cleanup

- [ ] 11.1 Update API documentation for new endpoints
- [ ] 11.2 Update CLAUDE.md with permission system info
- [ ] 11.3 Create admin guide for permission configuration
- [ ] 11.4 Add permission matrix documentation
- [ ] 11.5 Code review and cleanup
