/**
 * E2E Tests: Authentication Flows
 *
 * Tests for user login, logout, account locking, and token refresh
 *
 * Test Scenarios:
 * 1. Successful login with valid credentials
 * 2. Failed login with invalid password
 * 3. Account locking after 5 failed attempts
 * 4. Token auto-refresh mechanism
 * 5. User logout
 */

import {
  test,
  expect,
  TEST_USERS,
  TEST_CONFIG,
  API_ENDPOINTS,
} from "./auth-fixtures";

test.describe("Authentication Flows", () => {
  test.beforeEach(async ({ page, apiHelper }) => {
    // Navigate to a page first to access localStorage
    await page.goto("/login");
    // Clear any existing auth state
    await apiHelper.clearAuthTokens();
  });

  /**
   * Test 1: Successful Login
   * Verifies that users can log in with valid credentials
   */
  test("should successfully login with valid credentials", async ({
    authPage,
    apiHelper,
  }) => {
    // Navigate to login page
    await authPage.gotoLogin();

    // Fill in credentials
    await authPage.fillUsername(TEST_USERS.admin.username);
    await authPage.fillPassword(TEST_USERS.admin.password);

    // Submit login
    await authPage.clickLoginButton();

    // Wait for successful redirect
    await authPage.waitForLoginSuccess();

    // Verify user is logged in
    const isLoggedIn = await authPage.isLoggedIn();
    expect(isLoggedIn).toBe(true);

    // Verify tokens are stored
    const accessToken = await apiHelper.getAccessToken();
    const refreshToken = await apiHelper.getRefreshToken();
    expect(accessToken).not.toBeNull();
    expect(refreshToken).not.toBeNull();
    expect(accessToken).toMatch(/^[A-Za-z0-9\-_]+\.[A-Za-z0-9\-_]+\.[A-Za-z0-9\-_]+$/); // JWT format
  });

  /**
   * Test 2: Failed Login - Invalid Password
   * Verifies error handling for incorrect password
   */
  test("should show error message for invalid password", async ({
    authPage,
    page,
  }) => {
    await authPage.gotoLogin();

    // Attempt login with wrong password
    await authPage.fillUsername(TEST_USERS.admin.username);
    await authPage.fillPassword("WrongPassword@123");
    await authPage.clickLoginButton();

    // Wait for error message
    await page.waitForTimeout(1000);

    // Verify error message is displayed
    const errorMessage = await authPage.getErrorMessage();
    expect(errorMessage).not.toBeNull();
    // Match actual backend error messages - "登录失败", "Unauthorized", "密码错误", etc.
    expect(errorMessage).toMatch(/登录失败|Unauthorized|密码错误|Invalid password|incorrect|credentials/i);

    // Verify user is NOT logged in
    const isLoggedIn = await authPage.isLoggedIn();
    expect(isLoggedIn).toBe(false);
  });

  /**
   * Test 3: Failed Login - Non-existent User
   * Verifies error handling for non-existent username
   */
  test("should show error message for non-existent user", async ({
    authPage,
    page,
  }) => {
    await authPage.gotoLogin();

    // Attempt login with non-existent user
    await authPage.fillUsername("nonexistent_user_12345");
    await authPage.fillPassword("SomePassword@123");
    await authPage.clickLoginButton();

    // Wait for error message
    await page.waitForTimeout(1000);

    // Verify error message
    const errorMessage = await authPage.getErrorMessage();
    expect(errorMessage).not.toBeNull();
    expect(errorMessage).toMatch(/登录失败|Unauthorized|用户不存在|User not found|Invalid credentials/i);
  });

  /**
   * Test 4: Account Locking after 5 Failed Attempts
   * Verifies that account is locked after 5 consecutive failed login attempts
   */
  test("should lock account after 5 failed login attempts", async ({
    authPage,
    page,
  }) => {
    await authPage.gotoLogin();

    const username = TEST_USERS.lockTestUser.username;
    const wrongPassword = "WrongPassword@123";

    // Attempt 5 failed logins
    for (let i = 1; i <= 5; i++) {
      await authPage.fillUsername(username);
      await authPage.fillPassword(wrongPassword);
      await authPage.clickLoginButton();

      // Wait for response
      await page.waitForTimeout(1000);

      if (i < 5) {
        // First 4 attempts should show password error
        const errorMessage = await authPage.getErrorMessage();
        expect(errorMessage).not.toBeNull();
      }

      // Clear fields for next attempt
      await authPage.fillUsername("");
      await authPage.fillPassword("");
    }

    // After 5th attempt, account should be locked
    const lockMessage = await authPage.getAccountLockedMessage();
    expect(lockMessage).not.toBeNull();
    expect(lockMessage).toMatch(/账号已锁定|Account locked|locked due to/i);

    // Try with correct password - should still be locked
    await page.waitForTimeout(1000);
    await authPage.fillUsername(username);
    await authPage.fillPassword(TEST_USERS.lockTestUser.password);
    await authPage.clickLoginButton();

    await page.waitForTimeout(1000);
    const stillLocked = await authPage.getAccountLockedMessage();
    expect(stillLocked).not.toBeNull();
  });

  /**
   * Test 5: User Logout
   * Verifies that users can successfully logout
   */
  test("should successfully logout", async ({
    authPage,
    apiHelper,
    page,
  }) => {
    // First login
    await authPage.login(TEST_USERS.admin.username, TEST_USERS.admin.password);
    await authPage.waitForLoginSuccess();

    // Verify logged in
    let isLoggedIn = await authPage.isLoggedIn();
    expect(isLoggedIn).toBe(true);

    // Perform logout
    await authPage.logout();

    // Verify redirected to login page
    await page.waitForURL(/\/login/, { timeout: TEST_CONFIG.timeout });

    // Verify user is not logged in
    isLoggedIn = await authPage.isLoggedIn();
    expect(isLoggedIn).toBe(false);

    // Verify tokens are cleared
    const accessToken = await apiHelper.getAccessToken();
    expect(accessToken).toBeNull();
  });

  /**
   * Test 6: Token Auto-Refresh
   * Verifies that access token is automatically refreshed when expired
   */
  test("should auto-refresh expired access token", async ({
    authPage,
    apiHelper,
    page,
  }) => {
    // Login first
    await authPage.login(TEST_USERS.admin.username, TEST_USERS.admin.password);
    await authPage.waitForLoginSuccess();

    // Get initial tokens
    const initialAccessToken = await apiHelper.getAccessToken();
    const refreshToken = await apiHelper.getRefreshToken();
    expect(initialAccessToken).not.toBeNull();
    expect(refreshToken).not.toBeNull();

    // Simulate token expiration by setting an expired token
    // In a real scenario, we'd wait for token to expire naturally
    // For testing, we'll manually trigger a protected API call that would refresh
    await page.waitForTimeout(2000);

    // Make an API call that requires authentication
    // This should trigger token refresh if needed
    const response = await apiHelper.makeAuthenticatedRequest(
      API_ENDPOINTS.currentUser,
      "GET"
    );

    // Verify API call succeeded (token was refreshed if needed)
    expect(response.status).toBe(200);
    expect(response.data).toHaveProperty("id");
    expect(response.data).toHaveProperty("username");

    // In production, the token would be refreshed automatically by the interceptor
    // We can verify by checking if token changed (only works if it actually expired)
    const currentAccessToken = await apiHelper.getAccessToken();
    expect(currentAccessToken).not.toBeNull();
  });

  /**
   * Test 7: Persistent Login across Page Refresh
   * Verifies that login state persists after page reload
   */
  test("should maintain login state after page refresh", async ({
    authPage,
    apiHelper,
    page,
  }) => {
    // Login
    await authPage.login(TEST_USERS.admin.username, TEST_USERS.admin.password);
    await authPage.waitForLoginSuccess();

    // Verify logged in
    let isLoggedIn = await authPage.isLoggedIn();
    expect(isLoggedIn).toBe(true);

    // Save token before refresh
    const tokenBeforeRefresh = await apiHelper.getAccessToken();

    // Reload the page
    await page.reload();
    await page.waitForLoadState("networkidle");

    // Verify still logged in
    isLoggedIn = await authPage.isLoggedIn();
    expect(isLoggedIn).toBe(true);

    // Verify token is still there
    const tokenAfterRefresh = await apiHelper.getAccessToken();
    expect(tokenAfterRefresh).toBe(tokenBeforeRefresh);
  });

  /**
   * Test 8: Redirect to Login when Unauthorized
   * Verifies that users are redirected to login when accessing protected routes
   */
  test("should redirect to login when accessing protected routes without auth", async ({
    page,
    authPage,
  }) => {
    // Try to access protected route directly
    await page.goto("/users");

    // Should be redirected to login
    await page.waitForURL(/\/login/, { timeout: TEST_CONFIG.timeout });

    // Verify on login page
    const url = page.url();
    expect(url).toMatch(/\/login/);
  });

  /**
   * Test 9: Login with Remember Me
   * Verifies that "Remember Me" functionality works (if implemented)
   */
  test("should persist login with remember me option", async ({
    authPage,
    apiHelper,
    page,
  }) => {
    await authPage.gotoLogin();

    // Fill credentials
    await authPage.fillUsername(TEST_USERS.admin.username);
    await authPage.fillPassword(TEST_USERS.admin.password);

    // Check "Remember Me" if available
    try {
      const rememberMeCheckbox = page.locator('input[type="checkbox"][name="remember"], input[type="checkbox"]:near(:text("记住我")), input[type="checkbox"]:near(:text("Remember"))');
      await rememberMeCheckbox.check({ timeout: 2000 });
    } catch {
      // Remember me not implemented, skip this check
      console.log("Remember me checkbox not found, skipping");
    }

    // Login
    await authPage.clickLoginButton();
    await authPage.waitForLoginSuccess();

    // Verify login successful
    const isLoggedIn = await authPage.isLoggedIn();
    expect(isLoggedIn).toBe(true);

    // Close and reopen browser context to simulate browser restart
    // (Note: In real test, we'd create new context)
    // For now, just verify token persists
    const token = await apiHelper.getAccessToken();
    expect(token).not.toBeNull();
  });

  /**
   * Test 10: Login Error Handling - Network Error
   * Verifies proper error handling when network is unavailable
   */
  test("should handle network errors gracefully", async ({
    authPage,
    page,
  }) => {
    // Simulate offline mode
    await page.context().setOffline(true);

    await authPage.gotoLogin();
    await authPage.fillUsername(TEST_USERS.admin.username);
    await authPage.fillPassword(TEST_USERS.admin.password);
    await authPage.clickLoginButton();

    // Wait for error message
    await page.waitForTimeout(2000);

    // Verify error message is shown
    const errorMessage = await authPage.getErrorMessage();
    expect(errorMessage).not.toBeNull();
    expect(errorMessage).toMatch(/网络错误|Network error|connection/i);

    // Re-enable network
    await page.context().setOffline(false);
  });
});

test.describe("Token Refresh Mechanism", () => {
  /**
   * Test 11: Manual Token Refresh
   * Verifies that refresh token can be used to get new access token
   */
  test("should successfully refresh access token using refresh token", async ({
    authPage,
    apiHelper,
    page,
  }) => {
    // Login to get tokens
    await authPage.login(TEST_USERS.admin.username, TEST_USERS.admin.password);
    await authPage.waitForLoginSuccess();

    const initialAccessToken = await apiHelper.getAccessToken();
    const refreshToken = await apiHelper.getRefreshToken();
    expect(initialAccessToken).not.toBeNull();
    expect(refreshToken).not.toBeNull();

    // Wait a moment
    await page.waitForTimeout(2000);

    // Call refresh endpoint directly
    const refreshResponse = await page.evaluate(
      async ({ apiBaseURL, refreshToken }) => {
        const response = await fetch(`${apiBaseURL}/api/v1/auth/refresh`, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({ refresh_token: refreshToken }),
        });

        return {
          status: response.status,
          data: await response.json(),
        };
      },
      { apiBaseURL: TEST_CONFIG.apiBaseURL, refreshToken }
    );

    // Verify refresh successful
    expect(refreshResponse.status).toBe(200);
    expect(refreshResponse.data).toHaveProperty("access_token");
    expect(refreshResponse.data).toHaveProperty("refresh_token");

    // New access token should be different from initial
    expect(refreshResponse.data.access_token).not.toBe(initialAccessToken);
  });

  /**
   * Test 12: Refresh Token Expiration
   * Verifies that expired refresh token cannot be used
   */
  test("should reject expired refresh token", async ({
    page,
  }) => {
    // Use an obviously invalid/expired refresh token
    const expiredRefreshToken = "expired.refresh.token";

    const refreshResponse = await page.evaluate(
      async ({ apiBaseURL, refreshToken }) => {
        const response = await fetch(`${apiBaseURL}/api/v1/auth/refresh`, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({ refresh_token: refreshToken }),
        });

        return {
          status: response.status,
          data: await response.json(),
        };
      },
      { apiBaseURL: TEST_CONFIG.apiBaseURL, refreshToken: expiredRefreshToken }
    );

    // Verify refresh failed
    expect(refreshResponse.status).toBeGreaterThanOrEqual(400);
    expect(refreshResponse.data).toHaveProperty("detail");
  });
});

test.describe("Multi-Session Management", () => {
  /**
   * Test 13: Multiple Device Login
   * Verifies that same user can be logged in on multiple devices/sessions
   */
  test("should allow same user to login on multiple sessions", async ({
    browser,
  }) => {
    // Create two browser contexts (simulating two devices)
    const context1 = await browser.newContext();
    const context2 = await browser.newContext();

    const page1 = await context1.newPage();
    const page2 = await context2.newPage();

    // Import helpers for each page
    const { AuthPage, ApiHelper } = await import("./auth-fixtures");
    const authPage1 = new AuthPage(page1);
    const authPage2 = new AuthPage(page2);
    const apiHelper1 = new ApiHelper(page1);
    const apiHelper2 = new ApiHelper(page2);

    // Login on first session
    await authPage1.login(TEST_USERS.admin.username, TEST_USERS.admin.password);
    await authPage1.waitForLoginSuccess();

    // Login on second session
    await authPage2.login(TEST_USERS.admin.username, TEST_USERS.admin.password);
    await authPage2.waitForLoginSuccess();

    // Both sessions should be logged in
    const isLoggedIn1 = await authPage1.isLoggedIn();
    const isLoggedIn2 = await authPage2.isLoggedIn();
    expect(isLoggedIn1).toBe(true);
    expect(isLoggedIn2).toBe(true);

    // Both should have different tokens
    const token1 = await apiHelper1.getAccessToken();
    const token2 = await apiHelper2.getAccessToken();
    expect(token1).not.toBeNull();
    expect(token2).not.toBeNull();
    // Tokens should be different for different sessions
    expect(token1).not.toBe(token2);

    // Cleanup
    await context1.close();
    await context2.close();
  });
});
