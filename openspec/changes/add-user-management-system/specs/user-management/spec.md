# Spec: User Management System

## ADDED Requirements

### Requirement: User Registration and Authentication
The system SHALL provide secure user registration and authentication functionality with JWT token-based session management, password complexity validation, bcrypt hashing, and comprehensive audit logging for all authentication events.

#### Scenario: User registers a new account
**GIVEN** a new user wants to create an account on the platform
**WHEN** the user fills in the registration form with valid username, email, and password
**THEN** the system should:
- Validate that username is unique and meets requirements (3-100 chars, alphanumeric)
- Validate that email is unique and has valid format
- Validate that password meets complexity requirements (min 8 chars, includes uppercase, lowercase, number, special char)
- Hash the password using bcrypt (cost >= 12)
- Create a new user record in the database
- Assign default "viewer" role to the new user
- Assign the user to the specified organization
- Generate and return JWT access token and refresh token
- Log the registration event in audit logs
- Return user profile information (excluding password hash)

**Acceptance Criteria**:
- Registration succeeds with 201 status code
- User can immediately log in with provided credentials
- User is assigned default viewer role with read-only permissions
- Audit log records registration event with IP address and timestamp

#### Scenario: User logs in with valid credentials
**GIVEN** a registered user wants to log in
**WHEN** the user submits username and password
**THEN** the system should:
- Verify user exists and is active
- Verify password hash matches stored hash using bcrypt
- Check if account is locked due to failed login attempts
- If valid:
  - Reset failed login attempts counter
  - Update last_login_at timestamp
  - Generate JWT access token (expires in 30 mins) containing: user_id, username, roles, permissions, organization_id
  - Generate JWT refresh token (expires in 7 days)
  - Return both tokens and user profile information
  - Log successful login in audit logs
- If invalid:
  - Increment failed login attempts counter
  - Lock account after 5 failed attempts for 30 minutes
  - Return 401 Unauthorized with generic error message
  - Log failed login attempt in audit logs

**Acceptance Criteria**:
- Valid credentials return 200 status with tokens and user profile
- Invalid credentials return 401 status with error message
- Account locked after 5 failed attempts
- Login attempt recorded in audit logs with IP address and user agent
- Response time < 500ms for successful login

#### Scenario: User logs out
**GIVEN** a logged-in user wants to log out
**WHEN** the user clicks logout
**THEN** the system should:
- Receive JWT access token from Authorization header
- Validate token and extract user information
- Clear token from client-side storage
- Log logout event in audit logs with timestamp
- Return success message
- Optionally invalidate refresh token (if using token blacklist)

**Acceptance Criteria**:
- Logout request returns 200 status with success message
- Client tokens are cleared
- Audit log records logout event
- Subsequent requests with old tokens are rejected

#### Scenario: User refreshes access token
**GIVEN** a user's access token is about to expire
**WHEN** the client sends refresh token
**THEN** the system should:
- Validate refresh token signature and expiration
- Extract user_id from refresh token
- Fetch current user roles and permissions from database
- Generate new access token and new refresh token
- Return new token pair
- Invalidate old refresh token (token rotation for security)

**Acceptance Criteria**:
- Valid refresh token returns 200 with new token pair
- Invalid/expired refresh token returns 401
- Old refresh token cannot be used again (token rotation)
- New access token includes up-to-date roles and permissions

#### Scenario: User changes password
**GIVEN** a logged-in user wants to change password
**WHEN** the user submits old password and new password
**THEN** the system should:
- Verify current JWT token is valid
- Verify old password matches stored hash
- Validate new password meets complexity requirements
- Ensure new password is not same as any of last 5 passwords
- Hash new password with bcrypt
- Update password_hash in database
- Update updated_at timestamp
- Log password change event in audit logs (excluding actual passwords)
- Return success message

**Acceptance Criteria**:
- Valid old password returns 200 with success message
- Invalid old password returns 401 with error message
- New password saved securely (bcrypt hash)
- Audit log records password change without exposing passwords
- User can log in with new password immediately

### Requirement: User Management (CRUD)
The system SHALL provide complete user lifecycle management capabilities including creation, retrieval, update, activation/deactivation, and deletion of user accounts with role-based access control, pagination, filtering, and comprehensive audit logging of all operations.

#### Scenario: Administrator creates a new user
**GIVEN** an administrator wants to create a new user account
**WHEN** the administrator submits user creation form with valid data
**THEN** the system should:
- Verify current user has admin role or user:create permission
- Validate username uniqueness across all organizations
- Validate email uniqueness
- Validate password meets complexity requirements
- Create user record in specified organization
- Assign specified roles to the user
- Set user as active by default
- Log user creation in audit logs (who created, when, IP address)
- Return created user profile

**Acceptance Criteria**:
- Only users with admin permission can create users
- User created with 201 status code
- User immediately available in user list
- Assigned roles grant appropriate permissions
- Audit log records who created the user and when

#### Scenario: Administrator views user list with pagination
**GIVEN** an administrator wants to view all users
**WHEN** the administrator navigates to user management page
**THEN** the system should:
- Verify current user has admin role or user:read permission
- Return paginated list of users (default 20 per page)
- Support filtering by: username, email, role, status (active/inactive), organization_id
- Support sorting by: created_at, last_login_at, username
- Include user statistics: total_count, active_count, inactive_count
- Filter results to show only users from current user's organization (unless super-admin)
- Execute query efficiently (< 200ms for 1000 users)

**Acceptance Criteria**:
- Only users with appropriate permissions can view user list
- Pagination works correctly (page, size, total, total_pages)
- Filters (username, email, role, status) work correctly
- Sorting works correctly
- Query performance meets requirements (< 200ms)
- Users from other organizations are not visible (unless super-admin)

#### Scenario: Administrator updates user information
**GIVEN** an administrator wants to modify user details
**WHEN** the administrator submits updated user information
**THEN** the system should:
- Verify current user has admin role or user:update permission
- Validate username is still unique (if changed)
- Validate email is still unique (if changed)
- Update user fields: email, full_name, avatar_url, organization_id, is_active
- If roles are updated, update user_roles table
- Record old values before update (for audit)
- Update user in database
- Log update event in audit logs with old_values and new_values
- Return updated user profile

**Acceptance Criteria**:
- Only users with appropriate permissions can update users
- User information updated successfully (200 status)
- Changes reflected immediately in user list
- Cannot change user's password through update endpoint (must use change-password)
- Audit log tracks all changes with old and new values
- Self-service: users can update their own profile (email, full_name, avatar_url)

#### Scenario: Administrator activates or deactivates a user
**GIVEN** an administrator wants to enable or disable a user account
**WHEN** the administrator toggles user status
**THEN** the system should:
- Verify current user has admin role or user:update permission
- Prevent deactivating self (cannot disable your own account)
- Update user's is_active field
- Log activation/deactivation in audit logs
- If deactivating, optionally invalidate all user tokens (force re-login)

**Acceptance Criteria**:
- User status toggled successfully (200 status)
- Deactivated users cannot log in
- Activated users can log in immediately
- Self-deactivation is prevented (403 Forbidden)
- Audit log records who changed the status and when

#### Scenario: Administrator deletes a user
**GIVEN** an administrator wants to permanently remove a user account
**WHEN** the administrator submits user deletion request (with confirmation)
**THEN** the system should:
- Verify current user has admin role or user:delete permission
- Prevent deleting self (cannot delete your own account)
- Show confirmation dialog (frontend)
- On confirmation:
  - Soft delete user (set is_active=false, add deleted_at timestamp) OR hard delete based on policy
  - Delete user_roles associations
  - Delete user_sessions (if exists)
  - Log deletion in audit logs with all user data (excluding password)
  - Return success message

**Acceptance Criteria**:
- Only users with admin permission can delete users
- User deletion requires confirmation dialog
- User removed from user list
- Deleted user cannot log in
- Self-deletion is prevented (403 Forbidden)
- Audit log records who deleted the user and full user details

### Requirement: Role Management
The system SHALL provide role-based access control (RBAC) functionality allowing administrators to create, view, update, and delete roles with configurable permissions, supporting both system-defined and user-defined roles with organization-level isolation.

#### Scenario: Administrator creates a new role
**GIVEN** an administrator wants to define a new role with specific permissions
**WHEN** the administrator submits role creation form
**THEN** the system should:
- Verify current user has admin role or role:create permission
- Validate role name is unique within organization
- Validate role slug is unique within organization
- Assign permissions to role (from provided permission_ids)
- Set is_system=false (user-defined role)
- Set is_default=false (not a default role for new users)
- Create role record
- Log role creation in audit logs
- Return created role with permissions

**Acceptance Criteria**:
- Only users with appropriate permissions can create roles
- Role created successfully (201 status)
- Role has correct permissions assigned
- Role immediately available in role list
- Role is organization-scoped (not visible to other organizations)

#### Scenario: Administrator views role list
**GIVEN** an administrator wants to view all roles
**WHEN** the administrator navigates to role management page
**THEN** the system should:
- Verify current user has admin role or role:read permission
- Return list of roles for current organization
- Include role details: id, name, slug, description, permissions, is_system, is_default, user_count
- Sort roles: system roles first, then user roles alphabetically
- Filter out roles from other organizations (unless super-admin)

**Acceptance Criteria**:
- Only users with appropriate permissions can view roles
- All roles for current organization displayed
- System roles marked and cannot be deleted
- Roles from other organizations not visible

#### Scenario: Administrator assigns permissions to role
**GIVEN** an administrator wants to modify role permissions
**WHEN** the administrator selects/deselects permissions and saves
**THEN** the system should:
- Verify current user has admin role or role:update permission
- Prevent modifying system roles (is_system=true)
- Clear existing role_permissions for the role
- Add new permission associations from provided permission_ids
- Log permission changes in audit logs (old_permissions, new_permissions)
- Return updated role with new permissions

**Acceptance Criteria**:
- Only users with appropriate permissions can modify roles
- System roles cannot be modified
- Permissions successfully updated
- Users with the role immediately get new/updated permissions (on next token refresh)
- Audit log tracks permission changes

#### Scenario: Administrator deletes a role
**GIVEN** an administrator wants to remove a role
**WHEN** the administrator submits role deletion request (with confirmation)
**THEN** the system should:
- Verify current user has admin role or role:delete permission
- Check if any users currently have the role assigned
- If users have the role:
  - Show warning: "X users are currently assigned this role"
  - Require confirmation to proceed
- On confirmation:
  - Delete role_permissions associations
  - Delete user_roles associations (users lose the role)
  - Delete role record
  - Log deletion in audit logs
  - Return success message

**Acceptance Criteria**:
- Only users with admin permission can delete roles
- System roles cannot be deleted
- Warning shown if role is in use
- Confirmation required
- Role removed from role list
- Affected users no longer have that role
- Audit log records role deletion

### Requirement: Permission Management
The system SHALL provide a predefined permission system organized by resource and action, allowing administrators to view all available permissions grouped hierarchically for assignment to roles, with clear distinction between system and custom permissions.

#### Scenario: Administrator views available permissions
**GIVEN** an administrator wants to see all system permissions
**WHEN** the administrator navigates to permission management page
**THEN** the system should:
- Return list of all permissions defined in the system
- Group permissions by resource (data, users, roles, reports, etc.)
- Include permission details: id, resource, action, description, is_system
- Mark system permissions (cannot be deleted)
- Display permissions in tree structure for easy navigation

**Acceptance Criteria**:
- Only users with appropriate permissions can view permissions
- All permissions grouped by resource
- Permission list is read-only (permissions are predefined in system)
- Clear distinction between system and custom permissions (if implemented)

### Requirement: Organization Management (Multi-Tenancy)
The system SHALL provide multi-tenant organization management with complete data isolation, allowing super-administrators to create and manage organizations, users to switch between organizations, and automatic filtering of all data queries by organization context with cross-tenant access prevention.

#### Scenario: Super-administrator creates a new organization (tenant)
**GIVEN** a super-administrator wants to onboard a new organization
**WHEN** the administrator submits organization creation form
**THEN** the system should:
- Verify current user has super-admin role
- Validate organization name uniqueness
- Validate organization slug uniqueness (used for subdomain or routing)
- Create organization record
- Create default roles for the new organization (admin, operator, viewer) if not exists
- Return created organization with generated default roles
- Log organization creation in audit logs

**Acceptance Criteria**:
- Only super-admin can create organizations
- Organization created successfully (201 status)
- Organization slug is URL-safe and unique
- Default roles created automatically
- Organization immediately available in organization list

#### Scenario: User switches organization
**GIVEN** a user belongs to multiple organizations
**WHEN** the user selects a different organization from organization switcher
**THEN** the system should:
- Get JWT token from current user context
- Validate token and extract user_id
- Fetch user's roles and permissions in the new organization
- Generate new JWT access token with new organization_id
- Update client-side token in localStorage and authStore
- Update currentOrganization in authStore
- Reload application data (or redirect to home page)
- Log organization switch in audit logs

**Acceptance Criteria**:
- User can switch between organizations they belong to
- Token updated with new organization_id
- All subsequent API requests use new organization context
- Data filtered to show only new organization's data
- Audit log records organization switch

#### Scenario: Administrator manages organization settings
**GIVEN** an administrator wants to update organization details
**WHEN** the administrator submits organization update form
**THEN** the system should:
- Verify current user has organization admin role
- Validate organization name (if changed)
- Validate organization slug (if changed)
- Update organization fields: name, description, logo_url, settings
- Log update in audit logs
- Return updated organization

**Acceptance Criteria**:
- Only organization admins can update organization
- Organization details updated successfully
- Logo uploaded and stored (if provided)
- Organization settings (JSON) validated and saved

#### Scenario: System enforces organization data isolation
**GIVEN** a user performs any data operation
**WHEN** the API request is made
**THEN** the system should:
- Extract organization_id from JWT token
- Automatically add `WHERE organization_id = ?` to all database queries
- Prevent cross-organization data access
- Return 403 Forbidden if user tries to access data from another organization without special permission
- Log any attempted cross-organization access attempts in audit logs

**Acceptance Criteria**:
- All database queries automatically filtered by organization_id
- Users cannot see or modify data from other organizations
- Cross-organization access attempts logged and blocked
- Super-admins can optionally view all organizations data (with explicit permission)

### Requirement: Audit Logging
The system SHALL provide comprehensive immutable audit logging for all sensitive operations, capturing detailed event information including user context, resource changes, network metadata, and operation status, with administrator capabilities to view, filter, sort, and export logs with organization-level access control.

#### Scenario: System logs all sensitive operations
**GIVEN** any sensitive operation is performed
**WHEN** the operation is executed
**THEN** the system should:
- Extract user information from JWT token (if authenticated)
- Extract organization_id from JWT token
- Log the following fields:
  - user_id (or NULL for anonymous operations)
  - organization_id
  - action (login, logout, create_user, update_user, delete_user, etc.)
  - resource_type (user, role, permission, organization, etc.)
  - resource_id (the ID of the affected resource)
  - old_values (previous state, if applicable)
  - new_values (new state, if applicable)
  - ip_address (from request headers)
  - user_agent (from request headers)
  - status (success, failure, pending)
  - error_message (if failed)
  - timestamp (auto-generated)
- Store log in audit_logs table
- Ensure audit logs are immutable (no updates, only inserts)

**Acceptance Criteria**:
- All sensitive operations logged
- Audit log entries are complete and accurate
- Logs include sufficient detail for forensic analysis
- Logs are tamper-proof (immutable)
- Log retention: 90 days minimum

#### Scenario: Administrator views audit logs
**GIVEN** an administrator wants to review system activity
**WHEN** the administrator navigates to audit logs page
**THEN** the system should:
- Verify current user has admin role or audit:read permission
- Return paginated list of audit logs
- Support filtering by: user_id, action, resource_type, resource_id, start_date, end_date, status
- Support sorting by: created_at DESC (default), action, user_id
- Include human-readable user_name and organization_name (join with users and organizations tables)
- Execute queries efficiently (< 500ms for 10000 logs)
- Limit to logs from current user's organization (unless super-admin)

**Acceptance Criteria**:
- Only users with appropriate permissions can view audit logs
- Pagination works correctly
- Filters work correctly (can narrow down to specific events)
- Query performance acceptable
- Audit logs from other organizations not visible (unless super-admin)

#### Scenario: Administrator exports audit logs
**GIVEN** an administrator wants to download audit logs for offline analysis
**WHEN** the administrator applies filters and clicks export
**THEN** the system should:
- Verify current user has admin role or audit:export permission
- Query audit logs based on applied filters
- Generate CSV or Excel file
- Include all relevant fields (timestamp, user_name, action, resource_type, resource_id, old_values, new_values, ip_address, status)
- Return file with appropriate Content-Type and Content-Disposition headers
- Log export event in audit logs

**Acceptance Criteria**:
- Export generates CSV/Excel file
- File contains all filtered audit logs
- File is properly formatted and readable in spreadsheet software
- Large exports (> 10000 records) use streaming to avoid memory issues
- Export operation logged in audit logs

### Requirement: Security and Compliance
The system SHALL implement comprehensive security controls including brute force attack prevention through rate limiting and account locking, password complexity validation with clear requirements, and protection against XSS and CSRF attacks through input sanitization, output encoding, CSRF tokens, and security headers.

#### Scenario: System prevents brute force attacks
**GIVEN** an attacker tries to guess login credentials
**WHEN** multiple failed login attempts occur from the same IP
**THEN** the system should:
- Track failed login attempts per IP address
- Rate limit to 5 attempts per minute per IP
- After 5 failed attempts:
  - Lock the user account for 30 minutes
  - Return 429 Too Many Requests with retry-after header
  - Log account lock event in audit logs
- Show remaining lock time in error message
- Reset failed attempt counter after successful login

**Acceptance Criteria**:
- Brute force attempts effectively blocked
- Legitimate users temporarily locked after 5 failures
- IP-based rate limiting prevents distributed attacks
- Account locks logged for security monitoring
- Automatic unlock after 30 minutes

#### Scenario: System validates password complexity
**GIVEN** a user creates or changes password
**WHEN** the password is submitted
**THEN** the system should:
- Enforce minimum length: 8 characters
- Require at least one uppercase letter (A-Z)
- Require at least one lowercase letter (a-z)
- Require at least one number (0-9)
- Require at least one special character (!@#$%^&*)
- Prevent common passwords (e.g., "password123", "admin123")
- Prevent using username in password
- Prevent using user's email in password
- Provide clear error message for each validation failure

**Acceptance Criteria**:
- Weak passwords rejected with specific error messages
- Strong passwords accepted
- Validation messages guide user to meet requirements
- Password complexity requirements documented

#### Scenario: System protects against XSS and CSRF
**GIVEN** an attacker tries to inject malicious scripts or forge requests
**WHEN** malicious input or requests are submitted
**THEN** the system should:
- Sanitize all user input (username, email, full_name, etc.)
- Escape HTML entities in responses
- Validate and sanitize request headers
- Require CSRF token for state-changing requests (POST, PUT, DELETE, PATCH)
- Validate CSRF token on the server
- Implement Content-Security-Policy headers
- Set X-XSS-Protection header
- Log any XSS or CSRF attempts in audit logs

**Acceptance Criteria**:
- XSS attacks prevented (input sanitization, output encoding)
- CSRF attacks prevented (CSRF tokens, SameSite cookies)
- Security headers properly configured
- Attack attempts logged for security monitoring
