# Initial Admin Account Setup Guide

## Overview

### Purpose

The initial admin account setup is a **critical first step** after deploying the User Management System. This process creates the foundational administrative accounts required to manage the Grid AutoPilot system, including:

- **System Administrator** - Full control over users, roles, and organizations
- **System Operator** - Operational access for day-to-day management
- **System Viewer** - Read-only access for monitoring and auditing

This guide covers the `migrate-demo-users.py` script, which automates the creation of these essential accounts with proper RBAC (Role-Based Access Control) configuration.

### Security Considerations

> **⚠️ CRITICAL SECURITY WARNING**
>
> - Default passwords are **ONLY for initial setup and testing**
> - **NEVER use default passwords in production environments**
> - Change all default passwords **immediately** after first login
> - Consider implementing Multi-Factor Authentication (MFA) for admin accounts
> - All admin actions are logged for audit compliance

### What Gets Created

The migration script creates:

1. **Default Organization**: "Default Organization" (slug: `default`)
2. **Three System Roles**:
   - `admin` - Full system access
   - `operator` - Read/write access to most resources
   - `viewer` - Read-only access
3. **Three System Users**:
   - `admin` user with admin role
   - `operator` user with operator role
   - `viewer` user with viewer role
4. **System Permissions**: Complete set of resource permissions (users, roles, organizations, audit)
5. **Role-Permission Mappings**: Proper RBAC configuration for each role

---

## Quick Start

### Prerequisites

```bash
# 1. Ensure PostgreSQL database is running
docker-compose up -d postgres

# 2. Verify database connection in .env file
cat services/user-management/.env | grep DATABASE_URL

# 3. Ensure database migrations are applied
cd services/user-management
alembic upgrade head
```

### Run the Migration Script

```bash
# From project root directory
python scripts/migrate-demo-users.py

# Or with explicit database URL
python scripts/migrate-demo-users.py postgresql+asyncpg://user:pass@localhost:5432/grid_autopilot
```

### Expected Output

```
================================================================================
Grid AutoPilot - 用户数据迁移工具
================================================================================
目标数据库: localhost:5432/grid_autopilot

================================================================================
开始数据迁移
================================================================================

📤 导出demo用户...
✅ 导出了 3 个demo用户

🔄 转换数据格式...
✅ 转换完成: 1个组织, 3个角色, 3个用户

📥 导入数据到数据库...
✅ 创建组织: Default Organization (ID: 1)
✅ 创建 10 个权限
✅ 创建角色: admin (10个权限)
✅ 创建角色: operator (6个权限)
✅ 创建角色: viewer (4个权限)
✅ 创建用户: admin (角色: admin)
✅ 创建用户: operator (角色: operator)
✅ 创建用户: viewer (角色: viewer)
✅ 所有数据导入成功！

🔍 验证数据完整性...
✓ 组织数量: 1
✓ 角色数量: 3
✓ 用户数量: 3
✓ 权限数量: 10
✓ 管理员用户存在: admin
  - Email: admin@gridautopilot.com
  - Active: True
  - Organization: 1
✅ 数据完整性验证通过！

================================================================================
✅ 数据迁移成功完成！
================================================================================

默认登录凭证:
  管理员 - 用户名: admin, 密码: Admin123!@#
  操作员 - 用户名: operator, 密码: Operator123!@#
  查看者 - 用户名: viewer, 密码: Viewer123!@#
```

### Verification Steps

After successful migration, verify the setup:

```bash
# 1. Check database records
psql -U grid_user -d grid_autopilot -c "SELECT username, email, is_active FROM users;"

# 2. Test admin login via API
curl -X POST http://localhost:8001/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "admin", "password": "Admin123!@#"}'

# 3. Verify RBAC permissions
curl -X GET http://localhost:8001/api/v1/users/me \
  -H "Authorization: Bearer YOUR_TOKEN_HERE"

# 4. Check audit logs (should show admin account creation)
curl -X GET http://localhost:8001/api/v1/audit/logs \
  -H "Authorization: Bearer ADMIN_TOKEN"
```

---

## Default Accounts Reference

### Admin Account

| Property | Value |
|----------|-------|
| **Username** | `admin` |
| **Email** | `admin@gridautopilot.com` |
| **Full Name** | System Administrator |
| **Default Password** | `Admin123!@#` |
| **Role** | admin |
| **Status** | Active |
| **Organization** | Default Organization |

**Permissions:**
- Users: read, write, delete
- Roles: read, write, delete
- Organizations: read, write, delete
- Audit: read, write

**Use Cases:**
- Initial system setup and configuration
- Creating additional organizations and users
- Managing roles and permissions
- System-wide administrative tasks
- Emergency access and troubleshooting

### Operator Account

| Property | Value |
|----------|-------|
| **Username** | `operator` |
| **Email** | `operator@gridautopilot.com` |
| **Full Name** | System Operator |
| **Default Password** | `Operator123!@#` |
| **Role** | operator |
| **Status** | Active |
| **Organization** | Default Organization |

**Permissions:**
- Users: read, write
- Roles: read
- Organizations: read
- Audit: read

**Use Cases:**
- Day-to-day operational management
- User account management (create, update)
- Monitoring system activity
- Generating operational reports

### Viewer Account

| Property | Value |
|----------|-------|
| **Username** | `viewer` |
| **Email** | `viewer@gridautopilot.com` |
| **Full Name** | System Viewer |
| **Default Password** | `Viewer123!@#` |
| **Role** | viewer (default role) |
| **Status** | Active |
| **Organization** | Default Organization |

**Permissions:**
- Users: read
- Roles: read
- Organizations: read
- Audit: read

**Use Cases:**
- Read-only system monitoring
- Viewing user and role configurations
- Accessing audit logs for compliance
- Training and demonstration purposes

### Default Organization

| Property | Value |
|----------|-------|
| **Name** | Default Organization |
| **Slug** | `default` |
| **Description** | Default organization for migrated users |
| **Status** | Active |

---

## Post-Setup Actions

### 1. Change Default Passwords (CRITICAL)

**Immediately** after first login, change all default passwords:

#### Via Web UI
1. Log in as each user
2. Navigate to Profile Settings → Security
3. Click "Change Password"
4. Enter new strong password
5. Confirm and save

#### Via API
```bash
# Change admin password
curl -X PUT http://localhost:8001/api/v1/users/me/password \
  -H "Authorization: Bearer ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "current_password": "Admin123!@#",
    "new_password": "YOUR_STRONG_PASSWORD_HERE"
  }'
```

#### Password Requirements
- Minimum 8 characters
- At least one uppercase letter
- At least one lowercase letter
- At least one number
- At least one special character (!@#$%^&*)
- No common dictionary words
- Not similar to username or email

### 2. Verify RBAC Permissions

Test each account to ensure proper role assignments:

```bash
# Test admin permissions (should succeed)
curl -X POST http://localhost:8001/api/v1/users \
  -H "Authorization: Bearer ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"username": "testuser", "email": "test@example.com", "password": "Test123!@#"}'

# Test operator permissions (should succeed for read/write, fail for delete)
curl -X DELETE http://localhost:8001/api/v1/users/testuser \
  -H "Authorization: Bearer OPERATOR_TOKEN"
# Expected: 403 Forbidden

# Test viewer permissions (should succeed for read, fail for write)
curl -X PUT http://localhost:8001/api/v1/users/testuser \
  -H "Authorization: Bearer VIEWER_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"full_name": "Updated Name"}'
# Expected: 403 Forbidden
```

### 3. Test Login for Each Account

Verify all accounts can authenticate successfully:

```bash
# Test admin login
curl -X POST http://localhost:8001/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "admin", "password": "YOUR_NEW_PASSWORD"}'

# Test operator login
curl -X POST http://localhost:8001/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "operator", "password": "YOUR_NEW_PASSWORD"}'

# Test viewer login
curl -X POST http://localhost:8001/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "viewer", "password": "YOUR_NEW_PASSWORD"}'
```

### 4. Configure Organization Settings

Update the default organization with your actual details:

```bash
curl -X PUT http://localhost:8001/api/v1/organizations/1 \
  -H "Authorization: Bearer ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Your Organization Name",
    "slug": "your-org-slug",
    "description": "Your organization description",
    "settings": {
      "timezone": "Asia/Shanghai",
      "language": "zh-CN"
    }
  }'
```

### 5. Enable Audit Logging

Verify audit logs are capturing admin actions:

```bash
# View recent audit logs
curl -X GET "http://localhost:8001/api/v1/audit/logs?limit=50" \
  -H "Authorization: Bearer ADMIN_TOKEN"

# Filter by user
curl -X GET "http://localhost:8001/api/v1/audit/logs?user_id=1&action=create" \
  -H "Authorization: Bearer ADMIN_TOKEN"
```

---

## Troubleshooting

### Error: "Database connection failed"

**Symptom:** Script fails with database connection error

**Solution:**
```bash
# 1. Check if PostgreSQL is running
docker-compose ps postgres

# 2. Start database if not running
docker-compose up -d postgres

# 3. Verify connection string in .env
cat services/user-management/.env | grep DATABASE_URL

# 4. Test connection manually
psql "$DATABASE_URL" -c "SELECT 1;"
```

### Error: "User already exists"

**Symptom:** Script fails with "username already exists" or "email already exists"

**Solution:**
```bash
# Option 1: Delete existing demo users
psql "$DATABASE_URL" -c "DELETE FROM users WHERE username IN ('admin', 'operator', 'viewer');"
psql "$DATABASE_URL" -c "DELETE FROM organizations WHERE slug = 'default';"

# Option 2: Run script with clean database
cd services/user-management
alembic downgrade base
alembic upgrade head
python ../../scripts/migrate-demo-users.py
```

### Error: "Migration table not found"

**Symptom:** Script fails with "relation 'alembic_version' does not exist"

**Solution:**
```bash
# Run database migrations first
cd services/user-management
alembic upgrade head

# Then run migration script
python ../../scripts/migrate-demo-users.py
```

### Error: "Permission denied"

**Symptom:** Script fails with SQLAlchemy permission errors

**Solution:**
```bash
# Check database user permissions
psql "$DATABASE_URL" -c "\\du"

# Grant necessary permissions
psql -U postgres -d grid_autopilot -c "
  GRANT ALL PRIVILEGES ON DATABASE grid_autopilot TO grid_user;
  GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO grid_user;
  GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO grid_user;
"
```

### Verification Failed

**Symptom:** Script completes but verification shows incorrect counts

**Solution:**
```bash
# Manual verification
psql "$DATABASE_URL" <<EOF
SELECT 'Organizations' as table_name, COUNT(*) FROM organizations
UNION ALL
SELECT 'Roles', COUNT(*) FROM roles
UNION ALL
SELECT 'Users', COUNT(*) FROM users
UNION ALL
SELECT 'Permissions', COUNT(*) FROM permissions;
EOF

# Check for foreign key issues
psql "$DATABASE_URL" -c "
  SELECT u.username, r.name as role_name, o.name as org_name
  FROM users u
  LEFT JOIN user_roles ur ON u.id = ur.user_id
  LEFT JOIN roles r ON ur.role_id = r.id
  LEFT JOIN organizations o ON u.organization_id = o.id
  WHERE u.username IN ('admin', 'operator', 'viewer');
"
```

### Cannot Login After Setup

**Symptom:** Login fails even with default password

**Solution:**
```bash
# 1. Verify user exists and is active
psql "$DATABASE_URL" -c "
  SELECT id, username, email, is_active, password_hash
  FROM users WHERE username = 'admin';
"

# 2. Check password hash
python3 <<EOF
from passlib.context import CryptContext
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
print(pwd_context.verify("Admin123!@#", "PASTE_HASH_FROM_DB_HERE"))
EOF

# 3. Reset password manually if needed
python3 <<EOF
from passlib.context import CryptContext
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
print(pwd_context.hash("Admin123!@#"))
EOF
# Then update in database:
psql "$DATABASE_URL" -c "
  UPDATE users SET password_hash = 'NEW_HASH_FROM_ABOVE'
  WHERE username = 'admin';
"
```

### How to Reset if Setup Fails

Complete reset procedure:

```bash
# 1. Stop all services
docker-compose down

# 2. Backup current database (if needed)
pg_dump "$DATABASE_URL" > backup_before_reset.sql

# 3. Drop and recreate database
psql -U postgres <<EOF
DROP DATABASE IF EXISTS grid_autopilot;
CREATE DATABASE grid_autopilot OWNER grid_user;
EOF

# 4. Run migrations
cd services/user-management
alembic upgrade head

# 5. Re-run migration script
python ../../scripts/migrate-demo-users.py

# 6. Verify setup
./../../scripts/user_management_cli.sh verify
```

### How to Recreate Accounts

If you need to recreate specific accounts:

```bash
# Delete specific user
psql "$DATABASE_URL" -c "DELETE FROM users WHERE username = 'admin';"

# Or delete all demo users
psql "$DATABASE_URL" -c "
  DELETE FROM user_roles WHERE user_id IN (
    SELECT id FROM users WHERE username IN ('admin', 'operator', 'viewer')
  );
  DELETE FROM users WHERE username IN ('admin', 'operator', 'viewer');
"

# Re-run migration script
python scripts/migrate-demo-users.py
```

---

## Production Considerations

### Never Use Default Passwords in Production

**Production Deployment Checklist:**

- [ ] Change all default passwords before deployment
- [ ] Use strong, randomly-generated passwords (use password manager)
- [ ] Store credentials securely (use secrets management like HashiCorp Vault)
- [ ] Document password policy in organization security guidelines
- [ ] Set password expiration policies if required by compliance

**Recommended Approach:**
```bash
# Generate strong random passwords
admin_password=$(openssl rand -base64 32)
operator_password=$(openssl rand -base64 32)
viewer_password=$(openssl rand -base64 32)

# Store in secure vault
vault kv put secret/grid-autopilot/users/admin password="$admin_password"
vault kv put secret/grid-autopilot/users/operator password="$operator_password"
vault kv put secret/grid-autopilot/users/viewer password="$viewer_password"

# Update users via API after initial setup
# (Script to be run once after migration)
```

### Password Complexity Requirements

Production systems should enforce:

- **Minimum Length**: 12+ characters
- **Complexity**: Mix of uppercase, lowercase, numbers, special chars
- **Dictionary Check**: Reject common passwords (use zxcvbn or similar)
- **History**: Prevent reuse of last 5 passwords
- **Expiration**: 90-day rotation policy (if required)
- **Lockout**: After 5 failed attempts, lock for 15 minutes

**Implementation:**
```python
# Add to user-management service configuration
PASSWORD_MIN_LENGTH = 12
PASSWORD_REQUIRE_UPPERCASE = True
PASSWORD_REQUIRE_LOWERCASE = True
PASSWORD_REQUIRE_DIGIT = True
PASSWORD_REQUIRE_SPECIAL = True
PASSWORD_EXPIRY_DAYS = 90
PASSWORD_HISTORY_COUNT = 5
FAILED_LOGIN_LOCKOUT_COUNT = 5
FAILED_LOGIN_LOCKOUT_DURATION = 900  # 15 minutes
```

### MFA Setup (if available)

If Multi-Factor Authentication is implemented:

1. **Enable MFA for Admin Accounts:**
   ```bash
   curl -X POST http://localhost:8001/api/v1/users/admin/mfa/enable \
     -H "Authorization: Bearer ADMIN_TOKEN"
   ```

2. **Require MFA for All Admins:**
   ```bash
   curl -X PUT http://localhost:8001/api/v1/organizations/1/settings \
     -H "Authorization: Bearer ADMIN_TOKEN" \
     -d '{"require_mfa_for_admins": true}'
   ```

3. **Backup Codes:** Generate and securely store backup codes for each admin

### Audit Log Verification

Ensure audit logging is working properly:

```bash
# Verify audit logs capture admin actions
curl -X GET "http://localhost:8001/api/v1/audit/logs?action_type=user.created" \
  -H "Authorization: Bearer ADMIN_TOKEN"

# Set up log retention policy
curl -X PUT http://localhost:8001/api/v1/audit/settings \
  -H "Authorization: Bearer ADMIN_TOKEN" \
  -d '{"retention_days": 365, "archive_enabled": true}'

# Export logs for compliance
curl -X GET "http://localhost:8001/api/v1/audit/export?format=json&start_date=2026-01-01" \
  -H "Authorization: Bearer ADMIN_TOKEN" \
  > audit_logs_export.json
```

### Security Hardening

Additional production security measures:

1. **Network Security:**
   - Run admin API on internal network only
   - Use VPN for external admin access
   - Implement IP whitelisting for admin endpoints

2. **Rate Limiting:**
   ```bash
   # Configure rate limits for login endpoint
   LOGIN_RATE_LIMIT = "5 per minute"
   API_RATE_LIMIT = "100 per minute"
   ```

3. **Session Management:**
   ```bash
   # Set secure session parameters
   SESSION_TIMEOUT = 3600  # 1 hour
   REFRESH_TOKEN_EXPIRY = 86400  # 24 hours
   REQUIRE_REAUTHENTICATION_FOR_SENSITIVE_OPS = True
   ```

4. **Database Encryption:**
   - Enable encryption at rest for PostgreSQL
   - Use SSL/TLS for database connections
   - Encrypt sensitive fields (if not already done)

---

## Alternative Methods

### Method 1: Creating Admin via SQL (Emergency)

If the migration script fails and you need emergency admin access:

```sql
-- Step 1: Create organization
INSERT INTO organizations (name, slug, description, is_active, created_at, updated_at)
VALUES ('Emergency Org', 'emergency', 'Emergency admin organization', true, NOW(), NOW())
RETURNING id;
-- Note the returned ID (e.g., org_id = 1)

-- Step 2: Create admin role
INSERT INTO roles (name, slug, description, is_system, is_default, permissions, organization_id, created_at, updated_at)
VALUES (
  'emergency_admin',
  'emergency-admin',
  'Emergency admin role',
  true,
  false,
  '{"users": ["read", "write", "delete"], "roles": ["read", "write", "delete"], "organizations": ["read", "write", "delete"], "audit": ["read", "write"]}'::jsonb,
  1,  -- Use org_id from step 1
  NOW(),
  NOW()
)
RETURNING id;
-- Note the returned ID (e.g., role_id = 1)

-- Step 3: Create admin user
-- First generate password hash using Python:
-- python3 -c "from passlib.context import CryptContext; print(CryptContext(schemes=['bcrypt']).hash('YourSecurePassword123!@#'))"

INSERT INTO users (username, email, full_name, password_hash, is_active, organization_id, created_at, updated_at)
VALUES (
  'emergency_admin',
  'emergency@gridautopilot.com',
  'Emergency Administrator',
  '$2b$12$YOUR_GENERATED_HASH_HERE',  -- Replace with hash from Python command
  true,
  1,  -- Use org_id from step 1
  NOW(),
  NOW()
)
RETURNING id;
-- Note the returned ID (e.g., user_id = 1)

-- Step 4: Assign role to user
INSERT INTO user_roles (user_id, role_id, organization_id, created_at)
VALUES (1, 1, 1, NOW());  -- Use IDs from previous steps
```

### Method 2: Using API to Create Admin

If database is set up but no admin exists, and service is running:

```bash
# This requires temporarily disabling authentication or using a backdoor endpoint
# DO NOT use in production without proper security review

# Option A: Temporary public registration endpoint (if enabled in dev)
curl -X POST http://localhost:8001/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "username": "newadmin",
    "email": "newadmin@gridautopilot.com",
    "password": "SecurePassword123!@#",
    "full_name": "New Administrator"
  }'

# Option B: Use service account or init token (if implemented)
curl -X POST http://localhost:8001/api/v1/internal/users/bootstrap \
  -H "X-Init-Token: YOUR_BOOTSTRAP_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "username": "admin",
    "email": "admin@gridautopilot.com",
    "password": "SecurePassword123!@#",
    "role": "admin"
  }'
```

### Method 3: Manual User Creation Process

Step-by-step manual process without migration script:

```bash
# 1. Enter PostgreSQL
psql "$DATABASE_URL"

# 2. Verify database schema exists
\dt

# 3. Follow SQL commands from Method 1 above

# 4. Verify creation
SELECT u.username, u.email, r.name as role_name, o.name as org_name
FROM users u
JOIN user_roles ur ON u.id = ur.user_id
JOIN roles r ON ur.role_id = r.id
JOIN organizations o ON u.organization_id = o.id
WHERE u.username = 'emergency_admin';

# 5. Test login
curl -X POST http://localhost:8001/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "emergency_admin", "password": "YourSecurePassword123!@#"}'
```

---

## Related Documentation

- [User Management Quick Start](./user-management-quickstart.md) - System installation and setup
- [User Management Guide](./user-management-guide.md) - Comprehensive user management guide
- [Troubleshooting Auth](./troubleshooting-auth.md) - Authentication troubleshooting
- [Deploy User Management](./deploy-user-management.md) - Production deployment guide
- [Security Audit Report](./security-audit-report.md) - Security best practices

---

## Appendix: Script Architecture

### How the Migration Script Works

The `migrate-demo-users.py` script follows a 4-phase process:

1. **Export Phase** (`export_demo_users`):
   - Defines demo user data structures
   - Returns hardcoded user definitions from original auth system
   - No external dependencies or data sources

2. **Transform Phase** (`transform_data`):
   - Converts demo users to new database schema format
   - Generates password hashes using bcrypt
   - Creates organization, roles, and permission structures
   - Maps user roles to new RBAC system

3. **Import Phase** (`import_to_database`):
   - Creates organization record
   - Creates all system permissions
   - Creates roles with permission mappings
   - Creates users with role assignments
   - All operations wrapped in database transaction

4. **Verification Phase** (`verify_data_integrity`):
   - Counts records in each table
   - Verifies admin user exists and is active
   - Checks data relationships (foreign keys)
   - Returns success/failure status

### Database Schema Dependencies

The script requires these tables to exist (created by Alembic migrations):

- `organizations` - Organization records
- `roles` - Role definitions
- `permissions` - Permission definitions
- `users` - User accounts
- `user_roles` - User-to-role mappings (many-to-many)
- `role_permissions` - Role-to-permission mappings (many-to-many)

### Transaction Safety

The script uses SQLAlchemy transactions to ensure:
- **Atomicity**: All changes succeed or all fail
- **Consistency**: Foreign key constraints are maintained
- **Rollback**: Automatic rollback on any error
- **Idempotency**: Can be safely re-run on clean database

---

## Support and Feedback

For issues or questions:

1. Check [Troubleshooting](#troubleshooting) section above
2. Review [User Management Guide](./user-management-guide.md)
3. Check audit logs for error details
4. Create an issue in the project repository
5. Contact the Grid AutoPilot development team

---

**Last Updated:** 2026-01-22
**Script Version:** migrate-demo-users.py v1.0
**Applies to:** User Management System v1.0+
