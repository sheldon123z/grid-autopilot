# User Management System - Usage Guide

## Overview

The User Management System provides comprehensive authentication, role-based access control (RBAC), and multi-tenant organization management for the Grid AutoPilot platform.

**Key Features:**
- User authentication with JWT tokens
- Role-based access control (RBAC)
- Permission-based authorization
- Multi-tenant organization support
- Audit logging for compliance
- User activation/deactivation
- Password management

---

## Table of Contents

1. [Getting Started](#getting-started)
2. [User Management](#user-management)
3. [Role Management](#role-management)
4. [Organization Management](#organization-management)
5. [Authentication](#authentication)
6. [Permissions](#permissions)
7. [Audit Logs](#audit-logs)
8. [Common Workflows](#common-workflows)
9. [API Examples](#api-examples)

---

## Getting Started

### First Login

**Default Admin Credentials:**
```
Username: admin
Password: (set during deployment)
Organization: default-org
```

**Login Steps:**
1. Navigate to `http://your-domain.com/login`
2. Enter username and password
3. Select organization (if multiple)
4. Click "Sign In"
5. You'll be redirected to the dashboard

### Dashboard Overview

**After login, you'll see:**
- **User Management**: Create, edit, and manage users
- **Role Management**: Define roles and assign permissions
- **Organization Management**: Manage tenant organizations
- **Audit Logs**: View all system activities

---

## User Management

### Creating a New User

**Via Frontend:**
1. Navigate to **Users** page
2. Click **"Create User"** button
3. Fill in user details:
   - Username (required, unique)
   - Email (required, unique)
   - Full Name
   - Phone Number
   - Password (must meet complexity requirements)
   - Organization (select from dropdown)
   - Roles (select one or more)
4. Click **"Create"**

**Via API:**
```bash
curl -X POST "http://localhost:8000/api/v1/users" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "username": "john.doe",
    "email": "john@example.com",
    "full_name": "John Doe",
    "phone": "+1234567890",
    "password": "SecurePass123!",
    "organization_id": 1,
    "role_ids": [2, 3]
  }'
```

**Password Requirements:**
- Minimum 8 characters
- At least one uppercase letter
- At least one lowercase letter
- At least one number
- At least one special character

### Viewing Users

**Frontend:**
- Navigate to **Users** page
- Use search bar to filter by username, email, or name
- Use filters to narrow by organization or role
- Click pagination controls to browse pages

**API:**
```bash
# List all users (paginated)
curl -X GET "http://localhost:8000/api/v1/users?page=1&size=20" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"

# Search users
curl -X GET "http://localhost:8000/api/v1/users?search=john" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"

# Filter by organization
curl -X GET "http://localhost:8000/api/v1/users?organization_id=1" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

### Updating User Information

**Frontend:**
1. Click **Edit** button on user row
2. Modify fields (username cannot be changed)
3. Click **"Save"**

**API:**
```bash
curl -X PUT "http://localhost:8000/api/v1/users/123" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "newemail@example.com",
    "full_name": "John Doe Updated",
    "phone": "+9876543210"
  }'
```

### Activating/Deactivating Users

**Frontend:**
1. Find user in list
2. Toggle **Active** switch
3. Confirm action

**API:**
```bash
# Deactivate user
curl -X PATCH "http://localhost:8000/api/v1/users/123/deactivate" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"

# Activate user
curl -X PATCH "http://localhost:8000/api/v1/users/123/activate" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

**Effect:**
- Deactivated users cannot log in
- Existing tokens are invalidated
- User data is preserved

### Deleting Users

**Frontend:**
1. Click **Delete** button on user row
2. Confirm deletion in modal dialog
3. User is soft-deleted (data preserved for audit)

**API:**
```bash
curl -X DELETE "http://localhost:8000/api/v1/users/123" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

**Note:** Users are soft-deleted by default (marked as deleted but data retained). Hard delete requires direct database access.

---

## Role Management

### Understanding Roles

**Roles** are collections of permissions that can be assigned to users. The system includes default roles:

- **Admin**: Full system access
- **Manager**: User and role management
- **Operator**: Read-write access to operational features
- **Viewer**: Read-only access

### Creating a Role

**Frontend:**
1. Navigate to **Roles** page
2. Click **"Create Role"** button
3. Fill in:
   - Name (display name)
   - Slug (unique identifier, auto-generated)
   - Description
   - Permissions (select from list)
4. Click **"Create"**

**API:**
```bash
curl -X POST "http://localhost:8000/api/v1/roles" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Data Analyst",
    "slug": "data-analyst",
    "description": "Can read and analyze data",
    "organization_id": 1,
    "permissions": ["data:read", "reports:read"]
  }'
```

### Assigning Roles to Users

**Frontend:**
1. Go to **Users** page
2. Click **Edit** on user
3. Select roles from dropdown (multiple allowed)
4. Click **"Save"**

**API:**
```bash
curl -X POST "http://localhost:8000/api/v1/users/123/roles" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "role_ids": [2, 3, 5]
  }'
```

### Managing Role Permissions

**Frontend:**
1. Go to **Roles** page
2. Click **Edit** on role
3. Check/uncheck permissions
4. Click **"Save"**

**API:**
```bash
# Add permissions to role
curl -X POST "http://localhost:8000/api/v1/roles/5/permissions" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "permission_ids": [10, 11, 12]
  }'

# Remove permission from role
curl -X DELETE "http://localhost:8000/api/v1/roles/5/permissions/10" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

---

## Organization Management

### Creating an Organization

**Frontend:**
1. Navigate to **Organizations** page
2. Click **"Create Organization"** button
3. Fill in:
   - Name
   - Slug (unique identifier)
   - Description
   - Logo URL (optional)
4. Click **"Create"**

**API:**
```bash
curl -X POST "http://localhost:8000/api/v1/organizations" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "ACME Corporation",
    "slug": "acme-corp",
    "description": "ACME Corporation tenant",
    "logo_url": "https://example.com/logo.png"
  }'
```

### Multi-Tenant Data Isolation

**How it works:**
- Each user belongs to one primary organization
- Data is automatically filtered by organization_id
- Users can only see data from their organization
- Cross-organization access is prevented by default

**Organization Switching:**
If a user belongs to multiple organizations, they can switch:

**Frontend:**
1. Click user menu (top right)
2. Select **"Switch Organization"**
3. Choose from list of available organizations
4. Page reloads with new organization context

**API:**
```bash
curl -X POST "http://localhost:8000/api/v1/auth/switch-organization" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "organization_id": 2
  }'
```

---

## Authentication

### Login Process

**Frontend Login:**
1. Navigate to `/login`
2. Enter credentials
3. Optionally check "Remember me"
4. Click "Sign In"

**API Login:**
```bash
curl -X POST "http://localhost:8000/api/v1/auth/login" \
  -H "Content-Type: application/json" \
  -d '{
    "username": "john.doe",
    "password": "SecurePass123!",
    "organization_slug": "acme-corp"
  }'
```

**Response:**
```json
{
  "access_token": "eyJ0eXAiOiJKV1QiLCJhbGc...",
  "refresh_token": "eyJ0eXAiOiJKV1QiLCJhbGc...",
  "token_type": "bearer",
  "expires_in": 1800,
  "user": {
    "id": "123",
    "username": "john.doe",
    "email": "john@example.com",
    "roles": ["operator"],
    "permissions": ["data:read", "data:write"],
    "current_organization": {
      "id": 1,
      "name": "ACME Corporation",
      "slug": "acme-corp"
    }
  }
}
```

### Token Usage

**Access Token:**
- Short-lived (default: 30 minutes)
- Used for API authentication
- Include in Authorization header:
  ```
  Authorization: Bearer YOUR_ACCESS_TOKEN
  ```

**Refresh Token:**
- Long-lived (default: 7 days)
- Used to obtain new access tokens
- Stored securely (httpOnly cookie or secure storage)

### Refreshing Tokens

**API:**
```bash
curl -X POST "http://localhost:8000/api/v1/auth/refresh" \
  -H "Content-Type: application/json" \
  -d '{
    "refresh_token": "YOUR_REFRESH_TOKEN"
  }'
```

**Response:**
```json
{
  "access_token": "NEW_ACCESS_TOKEN",
  "refresh_token": "NEW_REFRESH_TOKEN",
  "token_type": "bearer",
  "expires_in": 1800
}
```

### Logout

**Frontend:**
1. Click user menu (top right)
2. Select **"Logout"**
3. Redirected to login page

**API:**
```bash
curl -X POST "http://localhost:8000/api/v1/auth/logout" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

**Effect:**
- Current tokens are invalidated
- Refresh token is blacklisted
- User must login again

### Changing Password

**Frontend:**
1. Click user menu → **"Change Password"**
2. Enter current password
3. Enter new password (must meet requirements)
4. Confirm new password
5. Click **"Change Password"**

**API:**
```bash
curl -X POST "http://localhost:8000/api/v1/auth/change-password" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "old_password": "CurrentPass123!",
    "new_password": "NewSecurePass456!"
  }'
```

### Account Lockout

**Security Feature:**
- After 5 failed login attempts, account is locked for 30 minutes
- Automatic unlock after timeout
- Admin can manually unlock via user management

**Unlock Account:**
```bash
curl -X PATCH "http://localhost:8000/api/v1/users/123/unlock" \
  -H "Authorization: Bearer ADMIN_ACCESS_TOKEN"
```

---

## Permissions

### Permission Format

Permissions use the format: `resource:action`

**Examples:**
- `users:read` - View users
- `users:write` - Create/update users
- `users:delete` - Delete users
- `roles:manage` - Manage roles
- `organizations:admin` - Administer organizations
- `audit:view` - View audit logs

### Available Permissions

**User Management:**
- `users:read`
- `users:write`
- `users:delete`
- `users:activate`

**Role Management:**
- `roles:read`
- `roles:write`
- `roles:delete`
- `roles:assign`

**Organization Management:**
- `organizations:read`
- `organizations:write`
- `organizations:delete`
- `organizations:admin`

**Audit:**
- `audit:read`
- `audit:export`

**System:**
- `system:admin` - Full system access

### Checking User Permissions

**Frontend:**
Components automatically hide/disable based on permissions:
```typescript
// Example usage in React
const hasPermission = useAuthStore(state =>
  state.hasPermission('users:write')
);

{hasPermission && <CreateUserButton />}
```

**API:**
Permissions are checked automatically on protected endpoints. Response:
- `200 OK` - Authorized
- `403 Forbidden` - Insufficient permissions

---

## Audit Logs

### Viewing Audit Logs

**Frontend:**
1. Navigate to **Audit Logs** page
2. Use filters:
   - User
   - Action type
   - Resource type
   - Date range
   - Status (success/failure)
3. Click **"Search"**

**API:**
```bash
# List audit logs
curl -X GET "http://localhost:8000/api/v1/audit/logs?page=1&size=50" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"

# Filter by action
curl -X GET "http://localhost:8000/api/v1/audit/logs?action=user.login" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"

# Filter by user
curl -X GET "http://localhost:8000/api/v1/audit/logs?user_id=123" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"

# Filter by date range
curl -X GET "http://localhost:8000/api/v1/audit/logs?start_date=2026-01-01&end_date=2026-01-31" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

### Audit Log Information

Each log entry contains:
- **User**: Who performed the action
- **Organization**: Which organization
- **Action**: What was done (e.g., "user.login", "role.created")
- **Resource**: What was affected
- **IP Address**: Where request came from
- **User Agent**: Browser/client info
- **Status**: success/failure
- **Error Message**: If failed
- **Old/New Values**: Changes made
- **Timestamp**: When it occurred

### Exporting Audit Logs

**Frontend:**
1. Apply filters
2. Click **"Export"** button
3. Choose format (CSV or JSON)
4. Download file

**API:**
```bash
# Export as CSV
curl -X GET "http://localhost:8000/api/v1/audit/logs/export?format=csv" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -o audit_logs.csv

# Export as JSON
curl -X GET "http://localhost:8000/api/v1/audit/logs/export?format=json" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -o audit_logs.json
```

---

## Common Workflows

### Onboarding a New Employee

1. **Create User Account**
   - Go to Users → Create User
   - Fill in employee details
   - Assign appropriate roles
   - Send credentials securely

2. **Initial Login**
   - Employee logs in with provided credentials
   - Must change password on first login (if configured)

3. **Access Verification**
   - Verify employee can access required features
   - Check permissions are correct

### Offboarding an Employee

1. **Deactivate Account**
   - Go to Users → Find user
   - Toggle Active switch to OFF
   - Confirm deactivation

2. **Verify Access Revoked**
   - User cannot log in
   - Existing sessions are invalidated

3. **Review Audit Logs**
   - Check user's recent activities
   - Document any concerns

4. **Optional: Delete Account**
   - If required by policy
   - Soft delete preserves audit trail

### Creating a New Department/Team

1. **Create Organization** (if multi-tenant)
   - Organizations → Create
   - Name, slug, description

2. **Create Roles**
   - Roles → Create
   - Define department-specific roles
   - Assign relevant permissions

3. **Add Users**
   - Users → Create
   - Assign to organization
   - Assign department roles

### Investigating Security Incident

1. **Access Audit Logs**
   - Navigate to Audit Logs
   - Filter by time range

2. **Search for Suspicious Activity**
   - Failed login attempts
   - Unusual access patterns
   - Permission changes

3. **Identify Affected Users**
   - Note user IDs and actions
   - Check IP addresses

4. **Take Action**
   - Deactivate compromised accounts
   - Force password resets
   - Revoke permissions if needed

5. **Export Evidence**
   - Export relevant logs as CSV/JSON
   - Include in incident report

---

## API Examples

### Complete User Creation Flow

```bash
# 1. Create organization
ORG_RESPONSE=$(curl -s -X POST "http://localhost:8000/api/v1/organizations" \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Engineering Department",
    "slug": "engineering"
  }')

ORG_ID=$(echo $ORG_RESPONSE | jq -r '.id')

# 2. Create role
ROLE_RESPONSE=$(curl -s -X POST "http://localhost:8000/api/v1/roles" \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d "{
    \"name\": \"Engineer\",
    \"slug\": \"engineer\",
    \"organization_id\": $ORG_ID,
    \"permissions\": [\"data:read\", \"data:write\"]
  }")

ROLE_ID=$(echo $ROLE_RESPONSE | jq -r '.id')

# 3. Create user
curl -X POST "http://localhost:8000/api/v1/users" \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d "{
    \"username\": \"jane.engineer\",
    \"email\": \"jane@example.com\",
    \"full_name\": \"Jane Engineer\",
    \"password\": \"SecurePass123!\",
    \"organization_id\": $ORG_ID,
    \"role_ids\": [$ROLE_ID]
  }"
```

### Batch User Operations

```bash
# Get all users in organization
USERS=$(curl -s -X GET "http://localhost:8000/api/v1/users?organization_id=1&size=1000" \
  -H "Authorization: Bearer $ADMIN_TOKEN")

# Deactivate all users (e.g., for offboarding department)
echo $USERS | jq -r '.items[].id' | while read USER_ID; do
  curl -X PATCH "http://localhost:8000/api/v1/users/$USER_ID/deactivate" \
    -H "Authorization: Bearer $ADMIN_TOKEN"
done
```

---

## Best Practices

### Security
1. **Strong Passwords**: Enforce password complexity requirements
2. **Regular Audits**: Review audit logs weekly
3. **Principle of Least Privilege**: Assign minimum required permissions
4. **Inactive Accounts**: Deactivate unused accounts promptly
5. **Token Rotation**: Refresh tokens regularly

### User Management
1. **Descriptive Names**: Use clear, descriptive role names
2. **Documentation**: Document custom roles and their purposes
3. **Regular Review**: Audit user permissions quarterly
4. **Naming Conventions**: Establish consistent username formats

### Organization Management
1. **Clear Boundaries**: Define organization scope clearly
2. **Data Segregation**: Verify multi-tenant isolation
3. **Access Patterns**: Monitor cross-organization access attempts

---

## Support and Resources

- **API Documentation**: http://localhost:8000/docs
- **Deployment Guide**: `docs/deploy-user-management.md`
- **Troubleshooting**: `docs/troubleshooting-auth.md`
- **GitHub Issues**: Report bugs and request features

---

**Version**: 0.1.0
**Last Updated**: 2026-01-20
