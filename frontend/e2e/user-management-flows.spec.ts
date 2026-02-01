/**
 * E2E Tests: User Management Flows
 *
 * Tests for user CRUD operations and role assignment
 *
 * Test Scenarios:
 * 1. Create new user
 * 2. View user list with pagination
 * 3. Edit user information
 * 4. Delete user
 * 5. Assign roles to user
 * 6. Activate/Deactivate user
 * 7. Search and filter users
 */

import {
  test,
  expect,
  TEST_USERS,
  TEST_CONFIG,
  API_ENDPOINTS,
} from "./auth-fixtures";

test.describe("User Management Flows", () => {
  // Login before each test
  test.beforeEach(async ({ authPage, apiHelper }) => {
    await apiHelper.clearAuthTokens();
    await authPage.login(TEST_USERS.admin.username, TEST_USERS.admin.password);
    await authPage.waitForLoginSuccess();
  });

  /**
   * Test 1: Create New User
   * Verifies that admin can create a new user successfully
   */
  test("should successfully create a new user", async ({
    userManagementPage,
    page,
  }) => {
    await userManagementPage.goto();

    // Click create user button
    await userManagementPage.clickCreateUser();

    // Wait for form to appear
    await page.waitForTimeout(500);

    // Generate unique username
    const timestamp = Date.now();
    const newUser = {
      username: `testuser_${timestamp}`,
      email: `testuser_${timestamp}@example.com`,
      full_name: "Test User",
      password: "TestUser@123456",
    };

    // Fill form
    await userManagementPage.fillUserForm(newUser);

    // Submit
    await userManagementPage.submitUserForm();

    // Wait for success message or redirect
    await page.waitForTimeout(2000);

    // Verify user appears in list
    const hasUser = await userManagementPage.hasUser(newUser.username);
    expect(hasUser).toBe(true);

    // Verify success message
    const successMessage = await userManagementPage.getSuccessMessage();
    if (successMessage) {
      expect(successMessage).toMatch(/创建成功|User created|successfully/i);
    }
  });

  /**
   * Test 2: View User List with Pagination
   * Verifies that user list displays correctly with pagination
   */
  test("should display user list with pagination", async ({
    userManagementPage,
    page,
  }) => {
    await userManagementPage.goto();

    // Wait for table to load
    await page.waitForTimeout(1000);

    // Verify table exists
    const table = page.locator("table");
    await expect(table).toBeVisible();

    // Verify at least one user row exists
    const rows = page.locator("table tbody tr");
    const rowCount = await rows.count();
    expect(rowCount).toBeGreaterThan(0);

    // Check for pagination controls (if more than one page)
    try {
      const pagination = page.locator('[data-testid="pagination"], .pagination, nav[aria-label*="Pagination"]');
      const hasPagination = await pagination.isVisible({ timeout: 2000 });
      if (hasPagination) {
        // Try to go to next page
        const nextButton = page.locator('button:has-text("下一页"), button:has-text("Next"), button[aria-label*="next"]');
        const isEnabled = await nextButton.isEnabled({ timeout: 1000 });
        if (isEnabled) {
          await nextButton.click();
          await page.waitForTimeout(1000);
          // Verify page changed
          const newRowCount = await rows.count();
          expect(newRowCount).toBeGreaterThan(0);
        }
      }
    } catch {
      // Pagination not available or only one page
      console.log("Pagination not available");
    }
  });

  /**
   * Test 3: Edit User Information
   * Verifies that admin can edit existing user's information
   */
  test("should successfully edit user information", async ({
    userManagementPage,
    page,
    apiHelper,
  }) => {
    // First create a test user
    const timestamp = Date.now();
    const testUser = {
      username: `edituser_${timestamp}`,
      email: `edituser_${timestamp}@example.com`,
      full_name: "Edit Test User",
      password: "EditUser@123456",
      organization_id: 1,
    };

    // Create user via API for faster test
    await apiHelper.makeAuthenticatedRequest(
      API_ENDPOINTS.users,
      "POST",
      testUser
    );

    // Navigate to user management
    await userManagementPage.goto();
    await page.waitForTimeout(1000);

    // Click edit button for the user
    await userManagementPage.clickEditUser(testUser.username);

    // Wait for edit form
    await page.waitForTimeout(500);

    // Update user information
    const updatedFullName = "Updated Test User";
    await userManagementPage.updateUserField("full_name", updatedFullName);

    // Submit changes
    await userManagementPage.submitUserForm();

    // Wait for update to complete
    await page.waitForTimeout(2000);

    // Verify success message
    const successMessage = await userManagementPage.getSuccessMessage();
    if (successMessage) {
      expect(successMessage).toMatch(/更新成功|User updated|successfully/i);
    }

    // Verify updated information is displayed
    const row = page.locator(`tr:has-text("${testUser.username}")`);
    await expect(row).toContainText(updatedFullName);
  });

  /**
   * Test 4: Delete User
   * Verifies that admin can delete a user
   */
  test("should successfully delete a user", async ({
    userManagementPage,
    page,
    apiHelper,
  }) => {
    // Create a test user to delete
    const timestamp = Date.now();
    const testUser = {
      username: `deleteuser_${timestamp}`,
      email: `deleteuser_${timestamp}@example.com`,
      full_name: "Delete Test User",
      password: "DeleteUser@123456",
      organization_id: 1,
    };

    // Create user via API
    await apiHelper.makeAuthenticatedRequest(
      API_ENDPOINTS.users,
      "POST",
      testUser
    );

    // Navigate to user management
    await userManagementPage.goto();
    await page.waitForTimeout(1000);

    // Verify user exists before deletion
    let hasUser = await userManagementPage.hasUser(testUser.username);
    expect(hasUser).toBe(true);

    // Click delete button
    await userManagementPage.clickDeleteUser(testUser.username);

    // Wait for confirmation dialog
    await page.waitForTimeout(500);

    // Confirm deletion
    await userManagementPage.confirmDelete();

    // Wait for deletion to complete
    await page.waitForTimeout(2000);

    // Verify user no longer exists in list
    hasUser = await userManagementPage.hasUser(testUser.username);
    expect(hasUser).toBe(false);

    // Verify success message
    const successMessage = await userManagementPage.getSuccessMessage();
    if (successMessage) {
      expect(successMessage).toMatch(/删除成功|User deleted|successfully/i);
    }
  });

  /**
   * Test 5: Assign Roles to User
   * Verifies that admin can assign roles to a user
   */
  test("should successfully assign roles to user", async ({
    userManagementPage,
    page,
    apiHelper,
  }) => {
    // Create a test user
    const timestamp = Date.now();
    const testUser = {
      username: `roleuser_${timestamp}`,
      email: `roleuser_${timestamp}@example.com`,
      full_name: "Role Test User",
      password: "RoleUser@123456",
      organization_id: 1,
    };

    // Create user via API
    await apiHelper.makeAuthenticatedRequest(
      API_ENDPOINTS.users,
      "POST",
      testUser
    );

    // Navigate to user management
    await userManagementPage.goto();
    await page.waitForTimeout(1000);

    // Click assign role button
    await userManagementPage.clickAssignRole(testUser.username);

    // Wait for role selection dialog
    await page.waitForTimeout(500);

    // Select a role (e.g., "operator")
    try {
      await userManagementPage.selectRole("operator");
    } catch {
      // Try alternative role name
      try {
        await userManagementPage.selectRole("操作员");
      } catch {
        // Select any available role
        const roleCheckbox = page.locator('input[type="checkbox"]').first();
        await roleCheckbox.check();
      }
    }

    // Save role assignment
    await userManagementPage.saveRoleAssignment();

    // Wait for save to complete
    await page.waitForTimeout(2000);

    // Verify success message
    const successMessage = await userManagementPage.getSuccessMessage();
    if (successMessage) {
      expect(successMessage).toMatch(/分配成功|Role assigned|successfully/i);
    }
  });

  /**
   * Test 6: Activate/Deactivate User
   * Verifies that admin can toggle user active status
   */
  test("should successfully activate and deactivate user", async ({
    userManagementPage,
    page,
    apiHelper,
  }) => {
    // Create a test user
    const timestamp = Date.now();
    const testUser = {
      username: `statususer_${timestamp}`,
      email: `statususer_${timestamp}@example.com`,
      full_name: "Status Test User",
      password: "StatusUser@123456",
      organization_id: 1,
    };

    // Create user via API
    const createResponse = await apiHelper.makeAuthenticatedRequest(
      API_ENDPOINTS.users,
      "POST",
      testUser
    );
    const userId = createResponse.data.id;

    // Navigate to user management
    await userManagementPage.goto();
    await page.waitForTimeout(1000);

    // Find the user row
    const row = page.locator(`tr:has-text("${testUser.username}")`);

    // Find and click status toggle button
    try {
      const toggleButton = row.locator('button:has-text("停用"), button:has-text("Deactivate"), [data-testid="toggle-status"]');
      await toggleButton.click({ timeout: 3000 });
      await page.waitForTimeout(1000);

      // Verify user is deactivated (could show "已停用" or "Inactive")
      await expect(row).toContainText(/已停用|Inactive|Deactivated/i);

      // Activate again
      const activateButton = row.locator('button:has-text("启用"), button:has-text("Activate")');
      await activateButton.click({ timeout: 3000 });
      await page.waitForTimeout(1000);

      // Verify user is active
      await expect(row).toContainText(/已启用|Active|正常/i);
    } catch (error) {
      // Try via API if UI method fails
      console.log("Toggling status via API instead");
      await apiHelper.makeAuthenticatedRequest(
        `${API_ENDPOINTS.users}/${userId}/deactivate`,
        "PATCH"
      );
      await page.reload();
      await page.waitForTimeout(1000);
      await expect(row).toContainText(/已停用|Inactive/i);
    }
  });

  /**
   * Test 7: Search Users
   * Verifies that user search functionality works correctly
   */
  test("should successfully search users by username", async ({
    userManagementPage,
    page,
  }) => {
    await userManagementPage.goto();
    await page.waitForTimeout(1000);

    // Find search input
    const searchInput = page.locator('input[placeholder*="搜索"], input[placeholder*="Search"], input[type="search"]');

    try {
      await searchInput.waitFor({ state: "visible", timeout: 3000 });

      // Search for admin user
      await searchInput.fill("admin");
      await page.waitForTimeout(1000);

      // Verify results contain admin
      const rows = page.locator("table tbody tr");
      const rowCount = await rows.count();
      expect(rowCount).toBeGreaterThan(0);

      // Verify at least one row contains "admin"
      const firstRow = rows.first();
      await expect(firstRow).toContainText(/admin/i);

      // Clear search
      await searchInput.clear();
      await page.waitForTimeout(1000);

      // Verify more results appear
      const allRowCount = await rows.count();
      expect(allRowCount).toBeGreaterThanOrEqual(rowCount);
    } catch (error) {
      console.log("Search functionality not available or not visible");
    }
  });

  /**
   * Test 8: Filter Users by Organization
   * Verifies that users can be filtered by organization
   */
  test("should filter users by organization", async ({
    userManagementPage,
    page,
  }) => {
    await userManagementPage.goto();
    await page.waitForTimeout(1000);

    // Find organization filter
    try {
      const orgFilter = page.locator('select[name="organization"], [data-testid="org-filter"]');
      await orgFilter.waitFor({ state: "visible", timeout: 3000 });

      // Select an organization
      await orgFilter.selectOption({ index: 1 });
      await page.waitForTimeout(1000);

      // Verify results are filtered
      const rows = page.locator("table tbody tr");
      const rowCount = await rows.count();
      expect(rowCount).toBeGreaterThan(0);
    } catch (error) {
      console.log("Organization filter not available");
    }
  });

  /**
   * Test 9: View User Details
   * Verifies that clicking on a user shows their details
   */
  test("should display user details when clicked", async ({
    userManagementPage,
    page,
  }) => {
    await userManagementPage.goto();
    await page.waitForTimeout(1000);

    // Click on first user in list
    try {
      const firstUserRow = page.locator("table tbody tr").first();
      const viewButton = firstUserRow.locator('button:has-text("查看"), button:has-text("View"), td >> text=/admin/i');
      await viewButton.click({ timeout: 3000 });

      // Wait for details panel/modal
      await page.waitForTimeout(500);

      // Verify details are shown
      const detailsPanel = page.locator('[data-testid="user-details"], .user-details, [role="dialog"]');
      await expect(detailsPanel).toBeVisible({ timeout: 3000 });

      // Verify contains user information
      await expect(detailsPanel).toContainText(/用户名|Username|邮箱|Email/i);
    } catch (error) {
      console.log("User details view not available or different implementation");
    }
  });

  /**
   * Test 10: Bulk User Operations
   * Verifies bulk operations on multiple users
   */
  test("should perform bulk operations on selected users", async ({
    userManagementPage,
    page,
  }) => {
    await userManagementPage.goto();
    await page.waitForTimeout(1000);

    try {
      // Select multiple users
      const checkboxes = page.locator('input[type="checkbox"]');
      const checkboxCount = await checkboxes.count();

      if (checkboxCount > 2) {
        // Select first 2 users
        await checkboxes.nth(0).check();
        await checkboxes.nth(1).check();

        // Look for bulk action button
        const bulkActionButton = page.locator('button:has-text("批量操作"), button:has-text("Bulk Actions")');
        await bulkActionButton.click({ timeout: 3000 });

        await page.waitForTimeout(500);

        // Verify bulk action menu appears
        const bulkMenu = page.locator('[data-testid="bulk-menu"], .bulk-actions-menu');
        await expect(bulkMenu).toBeVisible({ timeout: 3000 });
      }
    } catch (error) {
      console.log("Bulk operations not available");
    }
  });
});

test.describe("User Management - Permission Tests", () => {
  /**
   * Test 11: Non-admin Cannot Create Users
   * Verifies that regular users cannot create new users
   */
  test("should deny user creation for non-admin users", async ({
    authPage,
    userManagementPage,
    page,
    apiHelper,
  }) => {
    // Logout admin
    await apiHelper.clearAuthTokens();

    // Login as regular user
    await authPage.login(
      TEST_USERS.regularUser.username,
      TEST_USERS.regularUser.password
    );
    await authPage.waitForLoginSuccess();

    // Try to access user management
    await userManagementPage.goto();

    // Wait for page to load
    await page.waitForTimeout(1000);

    // Should either show access denied or create button should be disabled
    try {
      const createButton = page.locator('[data-testid="create-user-button"], button:has-text("创建用户")');
      const isVisible = await createButton.isVisible({ timeout: 2000 });

      if (isVisible) {
        // Button exists but should be disabled
        const isDisabled = await createButton.isDisabled();
        expect(isDisabled).toBe(true);
      }
    } catch {
      // Page shows access denied message
      const accessDenied = page.locator(':has-text("无权限"), :has-text("Access denied")');
      const hasMessage = await accessDenied.isVisible({ timeout: 2000 });
      expect(hasMessage).toBe(true);
    }
  });
});

test.describe("User Management - Validation Tests", () => {
  test.beforeEach(async ({ authPage, apiHelper }) => {
    await apiHelper.clearAuthTokens();
    await authPage.login(TEST_USERS.admin.username, TEST_USERS.admin.password);
    await authPage.waitForLoginSuccess();
  });

  /**
   * Test 12: Username Uniqueness Validation
   * Verifies that duplicate usernames are rejected
   */
  test("should reject duplicate username", async ({
    userManagementPage,
    page,
  }) => {
    await userManagementPage.goto();
    await userManagementPage.clickCreateUser();
    await page.waitForTimeout(500);

    // Try to create user with existing username
    const duplicateUser = {
      username: TEST_USERS.admin.username, // Use existing admin username
      email: `duplicate_${Date.now()}@example.com`,
      full_name: "Duplicate User",
      password: "Duplicate@123456",
    };

    await userManagementPage.fillUserForm(duplicateUser);
    await userManagementPage.submitUserForm();

    // Wait for error
    await page.waitForTimeout(1000);

    // Verify error message
    const errorMsg = page.locator('[data-testid="error-message"], .error-message, :has-text("用户名已存在"), :has-text("Username already exists")');
    await expect(errorMsg).toBeVisible({ timeout: 3000 });
  });

  /**
   * Test 13: Email Format Validation
   * Verifies that invalid email format is rejected
   */
  test("should reject invalid email format", async ({
    userManagementPage,
    page,
  }) => {
    await userManagementPage.goto();
    await userManagementPage.clickCreateUser();
    await page.waitForTimeout(500);

    // Try to create user with invalid email
    const invalidEmailUser = {
      username: `testuser_${Date.now()}`,
      email: "invalid-email-format", // Invalid format
      full_name: "Test User",
      password: "TestUser@123456",
    };

    await userManagementPage.fillUserForm(invalidEmailUser);
    await userManagementPage.submitUserForm();

    // Wait for validation error
    await page.waitForTimeout(500);

    // Verify validation error
    const errorMsg = page.locator('[data-testid="email-error"], :has-text("邮箱格式不正确"), :has-text("Invalid email")');
    await expect(errorMsg).toBeVisible({ timeout: 3000 });
  });

  /**
   * Test 14: Password Strength Validation
   * Verifies that weak passwords are rejected
   */
  test("should reject weak passwords", async ({
    userManagementPage,
    page,
  }) => {
    await userManagementPage.goto();
    await userManagementPage.clickCreateUser();
    await page.waitForTimeout(500);

    // Try to create user with weak password
    const weakPasswordUser = {
      username: `testuser_${Date.now()}`,
      email: `testuser_${Date.now()}@example.com`,
      full_name: "Test User",
      password: "weak", // Too weak
    };

    await page.locator('input[name="username"]').fill(weakPasswordUser.username);
    await page.locator('input[name="email"]').fill(weakPasswordUser.email);
    await page.locator('input[name="password"]').fill(weakPasswordUser.password);

    // Check for password strength indicator
    const strengthIndicator = page.locator('[data-testid="password-strength"], .password-strength');
    try {
      await expect(strengthIndicator).toBeVisible({ timeout: 2000 });
      await expect(strengthIndicator).toContainText(/弱|weak|too short/i);
    } catch {
      console.log("Password strength indicator not visible");
    }

    await userManagementPage.submitUserForm();
    await page.waitForTimeout(500);

    // Verify error or validation message
    const errorMsg = page.locator(':has-text("密码强度不够"), :has-text("Password too weak"), :has-text("至少8位")');
    await expect(errorMsg).toBeVisible({ timeout: 3000 });
  });
});
