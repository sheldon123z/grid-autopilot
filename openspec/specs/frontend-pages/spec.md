# frontend-pages Specification

## Purpose
TBD - created by archiving change implement-frontend-placeholder-pages. Update Purpose after archive.
## Requirements
### Requirement: Shared UI Components
The system SHALL provide reusable UI components for consistent page layouts across all modules.

#### Scenario: PageHeader renders with title and actions
- **WHEN** PageHeader is rendered with title, subtitle, and action buttons
- **THEN** it displays a consistent header layout with proper spacing and styling

#### Scenario: StatCard displays metric data
- **WHEN** StatCard is rendered with value, label, and trend information
- **THEN** it displays a styled card with the metric data and optional trend indicator

#### Scenario: FilterBar provides search and filter controls
- **WHEN** FilterBar is rendered with filter options
- **THEN** it displays a search input and filter chips/dropdowns

#### Scenario: EmptyState shows placeholder content
- **WHEN** EmptyState is rendered for a list or table with no data
- **THEN** it displays a friendly message with optional action button

#### Scenario: LoadingState shows loading skeleton
- **WHEN** LoadingState is rendered while data is loading
- **THEN** it displays appropriate skeleton animations

### Requirement: GMCP Pages Layout
The system SHALL provide improved layouts for GMCP module pages with better visual hierarchy.

#### Scenario: TimeSeriesAnalyzer displays full-width chart
- **WHEN** TimeSeriesAnalyzer page is loaded
- **THEN** the chart takes full width with collapsible side panel and floating controls

#### Scenario: TopologyViewer maximizes graph canvas
- **WHEN** TopologyViewer page is loaded
- **THEN** the graph canvas takes 80% width with slide-out detail panel

#### Scenario: KnowledgeGraphExplorer has collapsible sidebar
- **WHEN** KnowledgeGraphExplorer page is loaded
- **THEN** the query panel is a collapsible left sidebar with modal detail panel

#### Scenario: ConsistencyChecker shows summary cards
- **WHEN** ConsistencyChecker page is loaded
- **THEN** summary cards show key metrics with tabbed interface below

### Requirement: ISDP Pages Layout
The system SHALL provide improved layouts for ISDP module pages with master-detail patterns.

#### Scenario: SchedulingPanel uses master-detail layout
- **WHEN** SchedulingPanel page is loaded
- **THEN** tasks show in master list with expandable detail and full-width Gantt option

#### Scenario: RetrievalSearch has centered search
- **WHEN** RetrievalSearch page is loaded with empty state
- **THEN** search bar is centered with results in card grid

#### Scenario: RiskAssessment has consistent chart sizing
- **WHEN** RiskAssessment page is loaded
- **THEN** all tabs have consistent chart sizes with risk summary always visible

#### Scenario: TicketManager supports view toggle
- **WHEN** TicketManager page is loaded
- **THEN** user can toggle between list and grid view with quick filters

### Requirement: FCDS Pages Layout
The system SHALL provide improved layouts for FCDS module pages with focus-based hierarchy.

#### Scenario: DiagnosisPanel has hero card
- **WHEN** DiagnosisPanel page is loaded
- **THEN** primary diagnosis is displayed prominently with horizontal timeline

#### Scenario: SituationAwareness shows prediction chart prominently
- **WHEN** SituationAwareness page is loaded
- **THEN** status banner at top with large prediction chart as main focus

#### Scenario: DecisionCenter centers decision tree
- **WHEN** DecisionCenter page is loaded
- **THEN** decision tree visualization is centered with modal comparison

### Requirement: Internationalization Support
The system SHALL support complete internationalization for all frontend pages.

#### Scenario: Pages display in Chinese locale
- **WHEN** user sets locale to zh-CN
- **THEN** all page text, labels, and messages display in Chinese

#### Scenario: Pages display in English locale
- **WHEN** user sets locale to en-US
- **THEN** all page text, labels, and messages display in English

#### Scenario: Language toggle updates all text
- **WHEN** user toggles language in settings
- **THEN** all visible text updates immediately without page refresh

### Requirement: Frontend Authentication Flow
The frontend SHALL implement a complete authentication flow including login redirection, credential submission, token storage, and logout with proper state management across the entire application lifecycle.

#### Scenario: User is redirected to login page when not authenticated
**GIVEN** a user accesses the application without a valid token
**WHEN** the application loads or user navigates to a protected route
**THEN** the frontend should:
- Check localStorage for auth_token
- If token is missing or invalid, redirect to /login
- Store the intended destination URL (for redirect after login)
- Clear any stale authentication state from authStore
- Show login page with organization selector (if user has multiple organizations)

**Acceptance Criteria**:
- Unauthenticated users always redirected to /login
- Intended destination is preserved and used after successful login
- Login page loads without errors
- Organization selector displays user's organizations if multiple

#### Scenario: User successfully logs in and is redirected
**GIVEN** a user is on the login page and has valid credentials
**WHEN** user submits login form
**THEN** the frontend should:
- Call authApi.login(username, password, organization_slug)
- Store access_token and refresh_token in localStorage
- Store user profile and permissions in authStore
- Set isAuthenticated to true
- Redirect user to intended destination or home page (/)
- Update header to display user avatar and name
- Show organization switcher if user belongs to multiple organizations

**Acceptance Criteria**:
- Login API called with correct parameters
- Tokens stored in localStorage
- authStore updated with user information
- Successful redirect after login
- User information visible in header
- No console errors
- Network request completes in < 2s

#### Scenario: User logs out and authentication state is cleared
**GIVEN** a user is logged in and wants to log out
**WHEN** user clicks logout button in header
**THEN** the frontend should:
- Call authApi.logout()
- Clear access_token and refresh_token from localStorage
- Clear all authentication state from authStore (isAuthenticated, user, token, permissions)
- Clear currentOrganization from authStore
- Clear any cached data from other stores that may be organization-specific
- Redirect to /login page
- Show success message (optional)

**Acceptance Criteria**:
- Logout API called
- All tokens cleared from storage
- authStore reset to initial state
- User redirected to login page
- No cached user data remains
- Success message displayed (if configured)

### Requirement: Protected Routes with Authentication Guard
The frontend SHALL implement route protection mechanisms that verify both authentication status and user permissions before allowing access to restricted pages, redirecting unauthorized users appropriately.

#### Scenario: Accessing protected route without authentication
**GIVEN** a user tries to access a protected route (e.g., /admin/users)
**WHEN** user is not authenticated (no valid token)
**THEN** the frontend should:
- Route component checks authStore.isAuthenticated
- If not authenticated, redirect to /login
- Store intended route in state (for redirect after login)
- Show 403 Forbidden page or redirect message

**Acceptance Criteria**:
- Unauthenticated access to protected routes always blocked
- User redirected to /login
- Intended route preserved for post-login redirect
- No sensitive data exposed before redirect

#### Scenario: Accessing protected route without required permissions
**GIVEN** a user is authenticated but lacks required permissions
**WHEN** user navigates to /admin/users but only has viewer role
**THEN** the frontend should:
- Check authStore.permissions
- If user lacks required permissions (e.g., user:read, user:create)
- Show 403 Forbidden page with message
- Explain what permissions are required
- Provide link to contact administrator
- Log permission denied event (optional, if frontend logging enabled)

**Acceptance Criteria**:
- Users without required permissions cannot access route
- Clear error message displayed
- Required permissions mentioned
- Contact administrator link provided
- No partial data leakage (user sees nothing of the restricted page)

### Requirement: User Management UI
The frontend SHALL provide a comprehensive user management interface that allows administrators to view, create, edit, delete, and manage user accounts with appropriate validation, error handling, and permission checks.

#### Scenario: Administrator views user list
**GIVEN** an administrator navigates to /admin/users
**WHEN** user management page loads
**THEN** the frontend should:
- Call userApi.getUsers(page, size, search, filters)
- Display paginated table of users
- Show columns: username, email, full_name, roles (comma-separated), status (active/inactive), last_login_at, actions
- Implement sorting by any column
- Implement search/filter by username and email
- Implement status filter (active/inactive)
- Show pagination controls (page size selector, prev/next, page numbers)
- Show "Create User" button (if user has user:create permission)
- Show row actions: Edit, Delete, Activate/Deactivate (based on permissions)

**Acceptance Criteria**:
- User list loads and displays correctly
- Pagination works (page 1, 2, 3, etc.)
- Sorting works on all columns
- Search returns matching users
- Status filter works correctly
- Actions only shown for users with appropriate permissions
- Table displays loading state during API call
- Error messages shown if API call fails
- Performance: list renders in < 500ms for 1000 users

#### Scenario: Administrator creates a new user
**GIVEN** an administrator wants to create a new user
**WHEN** administrator clicks "Create User" button
**THEN** the frontend should:
- Open UserForm modal/dialog
- Display form fields: username (required), email (required, email format), full_name (optional), password (required), confirm_password (required), organization (dropdown), roles (multi-select, with default role)
- Implement client-side validation:
  - Username: 3-100 chars, alphanumeric
  - Email: valid email format
  - Password: min 8 chars, complexity indicator (uppercase, lowercase, number, special char)
  - Confirm password: must match password
  - Password history check (if implemented)
- Show password strength meter
- On submit:
  - Call userApi.createUser(form data)
  - Show loading state
  - On success: close dialog, refresh user list, show success toast
  - On error: display error message, keep dialog open

**Acceptance Criteria**:
- UserForm modal opens correctly
- All form fields display with appropriate labels
- Validation prevents invalid submissions
- Password strength meter provides visual feedback
- Loading state shown during API call
- Success: user added to list, success message displayed, modal closes
- Error: error message displayed, modal remains open
- Form can be cancelled without submission

#### Scenario: Administrator edits an existing user
**GIVEN** an administrator wants to modify user information
**WHEN** administrator clicks "Edit" on a user row
**THEN** the frontend should:
- Open UserForm modal/dialog in edit mode
- Pre-populate form with current user data (excluding password fields)
- Allow editing: email, full_name, roles, organization, status (active/inactive)
- Optionally allow changing password (separate action: "Change Password")
- Implement client-side validation
- On submit:
  - Call userApi.updateUser(userId, form data)
  - Show loading state
  - On success: close dialog, refresh user list, show success toast
  - On error: display error message, keep dialog open

**Acceptance Criteria**:
- UserForm pre-populated with correct data
- Username field disabled in edit mode (cannot change username)
- Password fields not shown (password changed separately)
- Loading state shown during API call
- Success: user updated in list, success message displayed
- Error: error message displayed
- User roles updated immediately in UI

#### Scenario: Administrator deletes a user
**GIVEN** an administrator wants to remove a user account
**WHEN** administrator clicks "Delete" on a user row
**THEN** the frontend should:
- Show confirmation dialog with message: "Are you sure you want to delete user {username}? This action cannot be undone."
- Show user's details being deleted (username, email, roles)
- On confirmation:
  - Call userApi.deleteUser(userId)
  - Show loading state
  - On success: close dialog, refresh user list, show success toast
  - On error: display error message
- Prevent deleting self (show error: "Cannot delete your own account")

**Acceptance Criteria**:
- Confirmation dialog displayed with warning message
- User details shown in confirmation
- Cannot delete self
- Loading state shown during API call
- Success: user removed from list, success message displayed
- Error: error message displayed
- Dialog does not close on error

#### Scenario: Administrator activates or deactivates a user
**GIVEN** an administrator wants to enable or disable a user account
**WHEN** administrator toggles the status switch on a user row
**THEN** the frontend should:
- Call userApi.activateUser(userId, is_active)
- Show loading state
- Update UI to show status as "updating..."
- On success: refresh user list, show success toast
- On error: display error message, revert status toggle

**Acceptance Criteria**:
- Status switch visual (active/inactive)
- Loading state shown during API call
- Success: user status updated, success message displayed
- Error: error message displayed, status reverted
- Deactivated users cannot log in (backend enforcement)

### Requirement: Role Management UI
The frontend SHALL provide a role management interface that allows administrators to view, create, and configure roles with associated permissions, distinguishing between system roles and custom roles.

#### Scenario: Administrator views role list
**GIVEN** an administrator navigates to /admin/roles
**WHEN** role management page loads
**THEN** the frontend should:
- Call roleApi.getRoles(organization_id)
- Display list of roles in table
- Show columns: name, slug, description, is_system (icon), user_count, permissions (count), actions
- Mark system roles with lock icon (cannot delete)
- Show "Create Role" button (if user has role:create permission)
- Show row actions: Edit Permissions, Delete (if not system role)

**Acceptance Criteria**:
- Role list loads and displays correctly
- System roles clearly marked and cannot be deleted
- User counts displayed accurately
- Permission counts displayed accurately
- Actions only shown for appropriate roles
- Table displays loading state during API call

#### Scenario: Administrator creates a new role
**GIVEN** an administrator wants to define a new role
**WHEN** administrator clicks "Create Role" button
**THEN** the frontend should:
- Open RoleForm modal/dialog
- Display form fields: name (required), slug (auto-generated from name), description (optional), permissions (tree or grouped selector)
- Implement client-side validation (name uniqueness, slug format)
- On submit:
  - Call roleApi.createRole(form data)
  - Show loading state
  - On success: close dialog, refresh role list, show success toast
  - On error: display error message, keep dialog open

**Acceptance Criteria**:
- RoleForm modal opens correctly
- Permission selector displays all available permissions grouped by resource
- Loading state shown during API call
- Success: role added to list, success message displayed
- Error: error message displayed
- Role immediately available for assignment

#### Scenario: Administrator assigns permissions to role
**GIVEN** an administrator wants to modify role permissions
**WHEN** administrator clicks "Edit Permissions" on a role
**THEN** the frontend should:
- Open PermissionSelector modal/dialog
- Display current role's assigned permissions (pre-selected)
- Show all available permissions organized by resource (data, users, roles, reports, etc.)
- Allow selecting/deselecting permissions with checkboxes or tree
- Show permission descriptions on hover or click
- On submit:
  - Call roleApi.assignPermissions(roleId, permission_ids)
  - Show loading state
  - On success: close dialog, refresh role list, show success toast
  - On error: display error message

**Acceptance Criteria**:
- Permission selector modal opens correctly
- Current permissions pre-selected
- Permissions grouped by resource
- Permission descriptions available
- Loading state shown during API call
- Success: permissions updated, success message displayed
- Error: error message displayed
- Changes take effect after next token refresh

### Requirement: Organization Management UI
The frontend SHALL provide organization management interfaces that allow super-administrators to manage organizations and enable users to switch between multiple organizations with proper data isolation and permission updates.

#### Scenario: Super-administrator views organization list
**GIVEN** a super-administrator navigates to /admin/organizations
**WHEN** organization management page loads
**THEN** the frontend should:
- Call orgApi.getOrganizations()
- Display list of organizations in table
- Show columns: name, slug, description, is_active, user_count, created_at, actions
- Show "Create Organization" button
- Show row actions: Edit, Delete
- Implement search/filter by name or slug

**Acceptance Criteria**:
- Organization list loads and displays correctly
- Only super-administrators can access this page
- Pagination works (if > 50 organizations)
- Search works correctly
- Loading state shown during API call
- User counts displayed accurately

#### Scenario: User switches organization
**GIVEN** a user belongs to multiple organizations
**WHEN** user selects a different organization from OrgSwitcher dropdown in header
**THEN** the frontend should:
- Get selected organization_id from OrgSwitcher
- Call orgApi.switchOrganization(organization_id) or update authStore directly
- Update authStore.currentOrganization to selected organization
- Update authStore.permissions to new organization's roles
- Clear organization-specific data from other stores
- Trigger data reload for all pages
- Show loading indicator during switch
- On success: show success toast "Switched to {organization_name}"
- On error: show error message, keep previous organization selected

**Acceptance Criteria**:
- Organization switcher displays all user's organizations
- Current organization highlighted
- Switch completes in < 1s
- All data refreshed for new organization
- Previous organization data cleared
- User cannot switch to organization they don't belong to

### Requirement: Profile Management
The frontend SHALL provide a user profile interface that allows authenticated users to view and update their personal information, including avatar, email, and full name, while displaying read-only role and organization information.

#### Scenario: User views and edits their profile
**GIVEN** a user is logged in and navigates to /profile
**WHEN** profile page loads
**THEN** the frontend should:
- Call userApi.getCurrentUser() or use data from authStore
- Display user profile information:
  - Avatar (uploadable or initials)
  - Username (read-only)
  - Email (editable)
  - Full name (editable)
  - Roles (read-only list with descriptions)
  - Current organization (read-only)
  - User organizations (read-only list)
- Implement "Edit Profile" form mode
- Implement "Change Password" separate action
- Allow updating: email, full_name, avatar_url
- On save:
  - Call userApi.updateProfile(form data)
  - Show loading state
  - On success: show success toast, update authStore
  - On error: display error message

**Acceptance Criteria**:
- Profile information displayed correctly
- User can edit email and full name
- User can upload/change avatar
- Roles displayed but not editable
- Organizations displayed but not editable
- Loading state shown during save
- Success: profile updated, authStore updated, success message displayed
- Error: error message displayed
- Change password is separate action with proper validation

### Requirement: Audit Logs UI
The frontend SHALL provide an audit log viewer that allows administrators to search, filter, and export audit records with advanced filtering capabilities and visual indicators for different action types and statuses.

#### Scenario: Administrator views audit logs
**GIVEN** an administrator navigates to /admin/audit-logs
**WHEN** audit logs page loads
**THEN** the frontend should:
- Call auditApi.getAuditLogs(filters)
- Display paginated table of audit logs
- Show columns: timestamp, user_name, organization_name, action, resource_type, resource_id, ip_address, status
- Color-code actions (success=green, failure=red, pending=yellow)
- Implement advanced filters:
  - User dropdown (search)
  - Action dropdown (login, create_user, delete_user, etc.)
  - Resource type dropdown (user, role, permission, etc.)
  - Date range picker (start_date, end_date)
  - Status dropdown (success, failure)
- Implement sorting by timestamp DESC (default)
- Show pagination controls
- Show "Export" button (CSV)

**Acceptance Criteria**:
- Audit logs load and display correctly
- Filters work independently and in combination
- Date range filter works (inclusive)
- Pagination works correctly
- Export button generates CSV with all filtered data
- Loading state shown during API call
- Performance: renders < 1s for 10000 logs

#### Scenario: Administrator exports audit logs
**GIVEN** an administrator wants to download audit logs for offline analysis
**WHEN** administrator applies filters and clicks "Export"
**THEN** the frontend should:
- Call auditApi.exportAuditLogs(filters)
- Show loading state with progress indicator
- On success:
  - Download CSV/Excel file
  - Filename: audit-logs-{YYYY-MM-DD}.csv
  - Include all filtered records
  - Show success toast "Exported X records"
- On error: display error message

**Acceptance Criteria**:
- Export generates file with correct format
- File includes all filtered audit log entries
- Filename includes date
- Large exports (>10000 records) show progress
- Success message shows record count
- Browser downloads file automatically

### Requirement: Frontend Security
The frontend SHALL implement security mechanisms including automatic token refresh before expiration, optional concurrent session detection, and CSRF protection for all state-changing requests to ensure secure client-side operations.

#### Scenario: Client enforces token refresh before expiration
**GIVEN** a user's access token is about to expire (< 5 minutes remaining)
**WHEN** user performs any API request
**THEN** the frontend should:
- Check token expiration time from JWT decode
- If token expires in < 5 minutes:
  - Call authApi.refreshToken(refresh_token)
  - Wait for new token pair
  - Update localStorage with new tokens
  - Retry original API request with new token
  - Show "Session refreshed" toast (subtle, no interruption)
- If refresh fails:
  - Clear tokens
  - Redirect to /login
  - Show "Session expired, please login again" message

**Acceptance Criteria**:
- Tokens refreshed automatically before expiration
- User experiences no interruption (smooth refresh)
- Refresh failure results in logout
- Clear messaging about session status

#### Scenario: Client prevents concurrent login sessions (optional, Phase 2)
**GIVEN** a user logs in from a new browser/tab
**WHEN** login API succeeds
**THEN** the frontend should:
- Optionally check if user already has active session
- Show warning: "You're already logged in on another device"
- Option to "Continue" (invalidate other session) or "Cancel" this login
- If "Continue": invalidate other session, establish new one

**Acceptance Criteria**:
- Warning displayed if concurrent login detected
- User can choose to invalidate or cancel
- Previous session logged out if "Continue" selected
- Concurrent session management is transparent to user

#### Scenario: Client implements CSRF protection
**GIVEN** a user submits a state-changing request (POST/PUT/DELETE/PATCH)
**WHEN** request is prepared
**THEN** the frontend should:
- Read CSRF token from meta tag or cookie
- Include CSRF token in request body or headers
- Validate token on server-side (backend responsibility)

**Acceptance Criteria**:
- CSRF token included in all state-changing requests
- Token obtained securely (meta tag or HttpOnly cookie)
- Server validates token (not implemented in frontend)
- Requests without valid token rejected (403)

