# User Management System - Frontend Implementation Guide

## Overview

This document describes the complete frontend implementation for the user management and authentication system.

## Implemented Files

### 1. Core Types and State Management

#### ✅ Types (`src/types/auth.ts`)
- User, Role, Permission, Organization types
- Request/Response DTOs
- AuthState interface
- Form validation types
- Password strength types

#### ✅ Auth Store (`src/stores/authStore.ts`)
- Zustand store with persist middleware
- Login/logout actions
- Token refresh mechanism (auto-refresh 5 min before expiration)
- Organization switching
- Permission checking utilities (hasPermission, hasRole, etc.)

### 2. API Clients

#### ✅ API Clients Created
- `src/api/authApi.ts` - Authentication (login, logout, refresh, changePassword)
- `src/api/userApi.ts` - User management (CRUD, activate/deactivate, assignRoles)
- `src/api/roleApi.ts` - Role management (CRUD, assignPermissions, getPermissions)
- `src/api/orgApi.ts` - Organization management (CRUD, activate/deactivate)
- `src/api/auditApi.ts` - Audit logs (get, export)

### 3. Shared UI Components

#### ✅ Components Created
- `src/components/ui/Modal.tsx` - Reusable modal dialog with Radix UI
- `src/components/ui/FormInput.tsx` - Text, Password, Textarea, Select, Checkbox inputs
- `src/components/ui/MultiSelect.tsx` - Multi-select dropdown with checkboxes
- `src/components/auth/PermissionCheckbox.tsx` - Permission selector grouped by resource
- `src/components/auth/PasswordStrength.tsx` - Password strength indicator
- `src/components/auth/AuthGuard.tsx` - Route protection component
- `src/utils/passwordStrength.ts` - Password validation utilities

### 4. Auth Pages

#### ✅ Pages Created
- `src/pages/auth/LoginPage.tsx` - Login form with error handling

### 5. Enhanced Auth Interceptor

#### ✅ Updated Interceptor (`src/core/http/interceptors/authInterceptor.ts`)
- Adds Authorization header with Bearer token
- Adds X-Organization-ID header for multi-tenancy
- Response interceptor for automatic 401 handling
- Automatic token refresh on 401 errors
- Logout and redirect on refresh failure

---

## Remaining Implementation Tasks

### Pages to Create

#### 1. User Management (`src/pages/admin/UsersPage.tsx`)

**Components needed:**
- Main UsersPage component
- UserTable (using existing DataTable)
- UserForm modal (create/edit)
- Confirmation dialogs

**Features:**
```typescript
- Paginated user list with search/filter
- Create user (username, email, password, roles, organization)
- Edit user (email, full_name, roles)
- Delete user (with confirmation)
- Activate/deactivate toggle
- Role assignment multi-select
```

**Example structure:**
```tsx
export function UsersPage() {
  const [users, setUsers] = useState<User[]>([]);
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [selectedUser, setSelectedUser] = useState<User | null>(null);

  // Fetch users with pagination
  useEffect(() => {
    userApi.getUsers({ page: 1, size: 20 }).then(setUsers);
  }, []);

  // Table columns
  const columns: ColumnDef<User>[] = [
    { id: 'username', header: 'Username', accessor: 'username' },
    { id: 'email', header: 'Email', accessor: 'email' },
    { id: 'roles', header: 'Roles', cell: (_, row) => row.roles.join(', ') },
    { id: 'is_active', header: 'Status', cell: (_, row) => <StatusBadge active={row.is_active} /> },
    { id: 'actions', header: 'Actions', cell: (_, row) => <UserActions user={row} /> },
  ];

  return (
    <div className="p-6">
      <PageHeader title="User Management" action={<CreateUserButton />} />
      <DataTable data={users} columns={columns} />
      {showCreateModal && <UserFormModal onClose={() => setShowCreateModal(false)} />}
    </div>
  );
}
```

#### 2. Role Management (`src/pages/admin/RolesPage.tsx`)

**Components needed:**
- RolesPage component
- RoleTable
- RoleForm modal
- PermissionSelector (already created)

**Features:**
- List roles with user counts
- Create/edit roles
- Assign permissions (grouped by resource)
- Delete roles (system roles protected)

#### 3. Organization Management (`src/pages/admin/OrganizationsPage.tsx`)

**Components:**
- OrganizationsPage
- OrgTable
- OrgForm modal
- OrgSwitcher dropdown (for header)

**Features:**
- List organizations
- Create/edit organizations
- Activate/deactivate
- Switch current organization (in header)

#### 4. Profile Page (`src/pages/profile/ProfilePage.tsx`)

**Features:**
- View/edit personal info (email, full_name, avatar)
- Change password form with validation
- Display assigned roles (read-only)
- Display organization membership

#### 5. Audit Logs (`src/pages/admin/AuditLogsPage.tsx`)

**Features:**
- Paginated audit log table
- Advanced filters (user, action, resource, date range, status)
- Color-coded action types
- Export to CSV
- Expandable rows for details (old_values, new_values)

---

## Router Configuration

### Update `src/App.tsx` or router config:

```typescript
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { AuthGuard, PublicRoute } from './components/auth/AuthGuard';
import { LoginPage } from './pages/auth/LoginPage';
import { UsersPage } from './pages/admin/UsersPage';
import { RolesPage } from './pages/admin/RolesPage';
import { OrganizationsPage } from './pages/admin/OrganizationsPage';
import { ProfilePage } from './pages/profile/ProfilePage';
import { AuditLogsPage } from './pages/admin/AuditLogsPage';
import { useAuthStore } from './stores/authStore';

function App() {
  return (
    <BrowserRouter>
      <Routes>
        {/* Public routes */}
        <Route path="/login" element={
          <PublicRoute>
            <LoginPage />
          </PublicRoute>
        } />

        {/* Protected routes */}
        <Route path="/" element={
          <AuthGuard>
            <Navigate to="/dashboard" replace />
          </AuthGuard>
        } />

        <Route path="/profile" element={
          <AuthGuard>
            <ProfilePage />
          </AuthGuard>
        } />

        {/* Admin routes */}
        <Route path="/admin/users" element={
          <AuthGuard requiredPermissions={['users:read']}>
            <UsersPage />
          </AuthGuard>
        } />

        <Route path="/admin/roles" element={
          <AuthGuard requiredPermissions={['roles:read']}>
            <RolesPage />
          </AuthGuard>
        } />

        <Route path="/admin/organizations" element={
          <AuthGuard requiredRoles={['admin']}>
            <OrganizationsPage />
          </AuthGuard>
        } />

        <Route path="/admin/audit-logs" element={
          <AuthGuard requiredPermissions={['audit:read']}>
            <AuditLogsPage />
          </AuthGuard>
        } />
      </Routes>
    </BrowserRouter>
  );
}
```

---

## Key Implementation Patterns

### 1. Form Handling Pattern

```typescript
// State
const [formData, setFormData] = useState<UserCreate>({
  username: '',
  email: '',
  password: '',
  organization_id: 1,
  role_ids: [],
});
const [formErrors, setFormErrors] = useState<Record<string, string>>({});

// Validation
const validate = () => {
  const errors: Record<string, string> = {};
  if (!formData.username) errors.username = 'Username is required';
  if (!formData.email) errors.email = 'Email is required';
  // ...
  setFormErrors(errors);
  return Object.keys(errors).length === 0;
};

// Submit
const handleSubmit = async () => {
  if (!validate()) return;
  try {
    await userApi.createUser(formData);
    // Success handling
  } catch (error) {
    // Error handling
  }
};
```

### 2. Table with Actions Pattern

```typescript
const columns: ColumnDef<User>[] = [
  {
    id: 'actions',
    header: 'Actions',
    cell: (_, row) => (
      <div className="flex gap-2">
        <button onClick={() => handleEdit(row)}>Edit</button>
        <button onClick={() => handleDelete(row)}>Delete</button>
        <Switch checked={row.is_active} onChange={() => handleToggleStatus(row)} />
      </div>
    ),
  },
];
```

### 3. Permission Checking Pattern

```typescript
const { hasPermission } = useAuthStore();

// Conditional rendering
{hasPermission('users:create') && (
  <button onClick={handleCreate}>Create User</button>
)}

// Route protection
<AuthGuard requiredPermissions={['users:read', 'users:create']}>
  <UsersPage />
</AuthGuard>
```

---

## Testing Requirements

### Unit Tests

1. **authStore tests** (`src/stores/__tests__/authStore.test.ts`)
   - Login/logout
   - Token refresh
   - Permission checking
   - Organization switching

2. **API client tests** (`src/api/__tests__/*.test.ts`)
   - Mock responses
   - Error handling
   - Request formatting

3. **Component tests**
   - LoginPage: form validation, submission
   - AuthGuard: redirect logic
   - UserForm: field validation

### E2E Tests (Playwright)

```typescript
test('user login flow', async ({ page }) => {
  await page.goto('/login');
  await page.fill('[name="username"]', 'admin');
  await page.fill('[name="password"]', 'password123');
  await page.click('button[type="submit"]');
  await expect(page).toHaveURL('/dashboard');
});

test('create user flow', async ({ page }) => {
  // Login first
  await loginAsAdmin(page);

  // Navigate to users page
  await page.goto('/admin/users');
  await page.click('text=Create User');

  // Fill form
  await page.fill('[name="username"]', 'newuser');
  await page.fill('[name="email"]', 'newuser@example.com');
  await page.fill('[name="password"]', 'SecurePass123!');

  // Submit
  await page.click('text=Create');
  await expect(page.locator('text=User created successfully')).toBeVisible();
});
```

---

## Security Considerations

### 1. Token Management
- Access tokens expire in 30 minutes
- Refresh tokens expire in 7 days
- Auto-refresh 5 minutes before expiration
- Tokens stored in localStorage (consider httpOnly cookies for production)

### 2. CSRF Protection
- Add CSRF token to all state-changing requests
- Read token from meta tag or cookie

### 3. XSS Protection
- React's default escaping
- Validate all user inputs
- Sanitize rich text content

### 4. Permission Checking
- Client-side checks for UX (hide/show UI)
- Server-side enforcement (critical)
- Never trust client-side permission checks alone

---

## Performance Optimizations

### 1. Code Splitting
```typescript
// Lazy load admin pages
const UsersPage = lazy(() => import('./pages/admin/UsersPage'));
const RolesPage = lazy(() => import('./pages/admin/RolesPage'));
```

### 2. Memoization
```typescript
// Memoize expensive computations
const permissionGroups = useMemo(() => {
  return groupPermissionsByResource(permissions);
}, [permissions]);
```

### 3. Debouncing
```typescript
// Debounce search input
const debouncedSearch = useDebouncedCallback(
  (query: string) => {
    userApi.getUsers({ search: query }).then(setUsers);
  },
  500
);
```

---

## Deployment Checklist

- [ ] Update environment variables (API_BASE_URL)
- [ ] Configure auth interceptor with production API
- [ ] Test token refresh in production
- [ ] Verify CORS settings
- [ ] Test all permission combinations
- [ ] Test organization switching
- [ ] Verify audit logging works
- [ ] Load test with concurrent users
- [ ] Security audit (XSS, CSRF, token leakage)
- [ ] Browser compatibility testing (Chrome, Firefox, Safari, Edge)
- [ ] Mobile responsiveness testing

---

## Next Steps

1. **Create remaining pages** (UsersPage, RolesPage, OrganizationsPage, ProfilePage, AuditLogsPage)
2. **Update router** with AuthGuard-wrapped routes
3. **Add OrgSwitcher** to main layout header
4. **Write tests** (unit + E2E)
5. **Integration testing** with backend
6. **Performance optimization** (code splitting, lazy loading)
7. **Documentation** (user guide, API docs)

---

## File Structure Summary

```
frontend/src/
├── types/
│   └── auth.ts                    ✅ Complete
├── stores/
│   └── authStore.ts               ✅ Complete
├── api/
│   ├── authApi.ts                 ✅ Complete
│   ├── userApi.ts                 ✅ Complete
│   ├── roleApi.ts                 ✅ Complete
│   ├── orgApi.ts                  ✅ Complete
│   └── auditApi.ts                ✅ Complete
├── components/
│   ├── ui/
│   │   ├── Modal.tsx              ✅ Complete
│   │   ├── FormInput.tsx          ✅ Complete
│   │   ├── MultiSelect.tsx        ✅ Complete
│   │   └── DataTable.tsx          ✅ Existing
│   └── auth/
│       ├── AuthGuard.tsx          ✅ Complete
│       ├── PermissionCheckbox.tsx ✅ Complete
│       └── PasswordStrength.tsx   ✅ Complete
├── pages/
│   ├── auth/
│   │   └── LoginPage.tsx          ✅ Complete
│   ├── admin/
│   │   ├── UsersPage.tsx          ⏳ To implement
│   │   ├── RolesPage.tsx          ⏳ To implement
│   │   ├── OrganizationsPage.tsx ⏳ To implement
│   │   └── AuditLogsPage.tsx      ⏳ To implement
│   └── profile/
│       └── ProfilePage.tsx        ⏳ To implement
├── utils/
│   └── passwordStrength.ts        ✅ Complete
└── core/http/interceptors/
    └── authInterceptor.ts         ✅ Updated
```

---

## Example Component Templates

See the examples above for patterns to follow when creating the remaining pages. Each page should:
1. Use the shared UI components (Modal, FormInput, DataTable, etc.)
2. Call the appropriate API clients
3. Handle loading/error states
4. Validate form inputs
5. Show success/error notifications
6. Be responsive (mobile-first design with Tailwind)

---

## Support

For questions or issues:
1. Check the backend API documentation (Swagger UI at `/docs`)
2. Review the design document (`openspec/changes/add-user-management-system/design.md`)
3. Test API endpoints with curl or Postman before implementing frontend
4. Use browser DevTools Network tab to debug API calls

---

**Status**: Core infrastructure complete. Pages implementation in progress.
**Last Updated**: 2026-01-17
