/**
 * Authentication Test Fixtures and Helpers
 *
 * Provides reusable page objects and helper functions for E2E authentication tests
 */

import { test as base, expect, type Page, type BrowserContext } from "@playwright/test";

// Test configuration
export const TEST_CONFIG = {
  // Backend API base URL
  apiBaseURL: process.env.API_BASE_URL || "http://localhost:8001",
  // Frontend base URL
  baseURL: process.env.BASE_URL || "http://localhost:3000",
  // Test timeout
  timeout: 30000,
  // Default wait time
  waitTime: 2000,
};

// Test users for E2E tests
export const TEST_USERS = {
  admin: {
    username: "admin",
    password: "Admin@123456",
    email: "admin@grid-autopilot.com",
    organization_slug: "system",
  },
  regularUser: {
    username: "test_user",
    password: "Test@123456",
    email: "test@grid-autopilot.com",
    organization_slug: "test-org",
  },
  orgAdmin: {
    username: "org_admin",
    password: "OrgAdmin@123456",
    email: "orgadmin@grid-autopilot.com",
    organization_slug: "test-org",
  },
  // User for lock testing
  lockTestUser: {
    username: "lock_test",
    password: "LockTest@123456",
    email: "locktest@grid-autopilot.com",
    organization_slug: "test-org",
  },
};

// Test organizations
export const TEST_ORGANIZATIONS = {
  system: {
    id: 1,
    name: "System Organization",
    slug: "system",
  },
  testOrg: {
    id: 2,
    name: "Test Organization",
    slug: "test-org",
  },
  anotherOrg: {
    id: 3,
    name: "Another Organization",
    slug: "another-org",
  },
};

// API endpoints
export const API_ENDPOINTS = {
  login: "/api/v1/auth/login",
  logout: "/api/v1/auth/logout",
  refresh: "/api/v1/auth/refresh",
  currentUser: "/api/v1/users/me",
  users: "/api/v1/users",
  organizations: "/api/v1/organizations",
  roles: "/api/v1/roles",
  auditLogs: "/api/v1/audit-logs",
};

/**
 * Authentication Page Object
 * Encapsulates all authentication-related interactions
 */
export class AuthPage {
  constructor(private page: Page) {}

  // Navigation
  async goto() {
    await this.page.goto("/");
  }

  async gotoLogin() {
    await this.page.goto("/login");
  }

  // Login form interactions
  async fillUsername(username: string) {
    const input = this.page.locator('input[name="username"], input[type="text"][placeholder*="用户名"], input[placeholder*="Username"]');
    await input.waitFor({ state: "visible", timeout: 5000 });
    await input.fill(username);
  }

  async fillPassword(password: string) {
    const input = this.page.locator('input[name="password"], input[type="password"]');
    await input.waitFor({ state: "visible", timeout: 5000 });
    await input.fill(password);
  }

  async clickLoginButton() {
    const button = this.page.locator('button[type="submit"], button:has-text("登录"), button:has-text("Login")');
    await button.waitFor({ state: "visible", timeout: 5000 });
    await button.click();
  }

  async clickLogoutButton() {
    const button = this.page.locator('button:has-text("退出"), button:has-text("Logout"), [data-testid="logout-button"]');
    await button.waitFor({ state: "visible", timeout: 5000 });
    await button.click();
  }

  // Combined login action
  async login(username: string, password: string) {
    await this.gotoLogin();
    await this.fillUsername(username);
    await this.fillPassword(password);
    await this.clickLoginButton();
  }

  // Wait for login success (redirect to dashboard or home page)
  async waitForLoginSuccess() {
    // After login, the page redirects to the intended page (default: '/')
    // Wait for navigation to complete and not be on login/register page
    await this.page.waitForFunction(
      () => !window.location.pathname.includes('/login') && !window.location.pathname.includes('/register'),
      { timeout: TEST_CONFIG.timeout }
    );
  }

  // Check if logged in
  async isLoggedIn(): Promise<boolean> {
    try {
      // Check if we are NOT on login/register page and dashboard elements are visible
      const isNotLoginPage = !this.page.url().includes('/login') && !this.page.url().includes('/register');
      if (!isNotLoginPage) return false;

      // Check for dashboard-specific elements or navigation items
      const dashboardContent = this.page.locator('.sidebar, nav, [class*="Dashboard"], [class*="sidebar"]');
      await dashboardContent.first().waitFor({ state: "visible", timeout: 3000 });
      return true;
    } catch {
      return false;
    }
  }

  // Get error message
  async getErrorMessage(): Promise<string | null> {
    try {
      // Match the actual error display in LoginPage.tsx - the error container has bg-red-500/10 class
      const errorContainer = this.page.locator('div:has(> .text-red-500), [class*="bg-red"]');
      await errorContainer.first().waitFor({ state: "visible", timeout: 5000 });
      const text = await errorContainer.first().textContent();
      return text?.trim() || null;
    } catch {
      return null;
    }
  }

  // Get account locked message
  async getAccountLockedMessage(): Promise<string | null> {
    try {
      const lockMsg = this.page.locator('[data-testid="account-locked"], :has-text("账号已锁定"), :has-text("Account locked")');
      await lockMsg.waitFor({ state: "visible", timeout: 3000 });
      return await lockMsg.textContent();
    } catch {
      return null;
    }
  }

  // Logout
  async logout() {
    await this.clickLogoutButton();
    await this.page.waitForURL(/\/login/, { timeout: TEST_CONFIG.timeout });
  }
}

/**
 * User Management Page Object
 */
export class UserManagementPage {
  constructor(private page: Page) {}

  async goto() {
    await this.page.goto("/users");
  }

  // Create user
  async clickCreateUser() {
    const button = this.page.locator('button:has-text("创建用户"), button:has-text("Create User"), [data-testid="create-user-button"]');
    await button.click();
  }

  async fillUserForm(userData: {
    username: string;
    email: string;
    full_name?: string;
    password: string;
    organization_id?: number;
  }) {
    await this.page.locator('input[name="username"]').fill(userData.username);
    await this.page.locator('input[name="email"]').fill(userData.email);
    if (userData.full_name) {
      await this.page.locator('input[name="full_name"]').fill(userData.full_name);
    }
    await this.page.locator('input[name="password"]').fill(userData.password);
  }

  async submitUserForm() {
    const button = this.page.locator('button[type="submit"]:has-text("确定"), button[type="submit"]:has-text("Submit")');
    await button.click();
  }

  // Edit user
  async clickEditUser(username: string) {
    const row = this.page.locator(`tr:has-text("${username}")`);
    const editButton = row.locator('button:has-text("编辑"), button:has-text("Edit"), [data-testid="edit-button"]');
    await editButton.click();
  }

  async updateUserField(fieldName: string, value: string) {
    const input = this.page.locator(`input[name="${fieldName}"]`);
    await input.clear();
    await input.fill(value);
  }

  // Delete user
  async clickDeleteUser(username: string) {
    const row = this.page.locator(`tr:has-text("${username}")`);
    const deleteButton = row.locator('button:has-text("删除"), button:has-text("Delete"), [data-testid="delete-button"]');
    await deleteButton.click();
  }

  async confirmDelete() {
    const confirmButton = this.page.locator('button:has-text("确认"), button:has-text("Confirm")');
    await confirmButton.click();
  }

  // Assign role
  async clickAssignRole(username: string) {
    const row = this.page.locator(`tr:has-text("${username}")`);
    const roleButton = row.locator('button:has-text("分配角色"), button:has-text("Assign Role"), [data-testid="assign-role-button"]');
    await roleButton.click();
  }

  async selectRole(roleName: string) {
    const checkbox = this.page.locator(`input[type="checkbox"][value="${roleName}"], label:has-text("${roleName}") input[type="checkbox"]`);
    await checkbox.check();
  }

  async saveRoleAssignment() {
    const button = this.page.locator('button[type="submit"]:has-text("保存"), button[type="submit"]:has-text("Save")');
    await button.click();
  }

  // Verify user in list
  async hasUser(username: string): Promise<boolean> {
    try {
      await this.page.locator(`tr:has-text("${username}")`).waitFor({
        state: "visible",
        timeout: 3000,
      });
      return true;
    } catch {
      return false;
    }
  }

  // Get success message
  async getSuccessMessage(): Promise<string | null> {
    try {
      const msg = this.page.locator('[data-testid="success-message"], .success-message, [role="status"]');
      await msg.waitFor({ state: "visible", timeout: 3000 });
      return await msg.textContent();
    } catch {
      return null;
    }
  }
}

/**
 * Organization Page Object
 */
export class OrganizationPage {
  constructor(private page: Page) {}

  async goto() {
    await this.page.goto("/organizations");
  }

  // Switch organization
  async switchOrganization(orgName: string) {
    // Open organization switcher
    const switcher = this.page.locator('[data-testid="org-switcher"], button:has-text("切换组织"), button:has-text("Switch Organization")');
    await switcher.click();

    // Select organization
    const orgOption = this.page.locator(`[data-testid="org-option-${orgName}"], li:has-text("${orgName}")`);
    await orgOption.click();

    // Wait for switch to complete
    await this.page.waitForTimeout(1000);
  }

  // Get current organization name
  async getCurrentOrganization(): Promise<string | null> {
    try {
      const orgDisplay = this.page.locator('[data-testid="current-org"], [data-testid="org-name"]');
      return await orgDisplay.textContent();
    } catch {
      return null;
    }
  }

  // Verify data isolation
  async getVisibleDataCount(): Promise<number> {
    try {
      const rows = this.page.locator('table tbody tr');
      return await rows.count();
    } catch {
      return 0;
    }
  }
}

/**
 * API Helper Functions
 */
export class ApiHelper {
  constructor(private page: Page) {}

  /**
   * Setup API request interceptor
   */
  async setupApiInterceptor() {
    await this.page.route(`${TEST_CONFIG.apiBaseURL}/**`, (route) => {
      console.log(`API Request: ${route.request().method()} ${route.request().url()}`);
      route.continue();
    });
  }

  /**
   * Wait for API call
   */
  async waitForApiCall(endpoint: string, method: string = "GET") {
    return await this.page.waitForResponse(
      (response) =>
        response.url().includes(endpoint) &&
        response.request().method() === method,
      { timeout: TEST_CONFIG.timeout }
    );
  }

  /**
   * Get access token from localStorage
   */
  async getAccessToken(): Promise<string | null> {
    return await this.page.evaluate(() => {
      return localStorage.getItem("auth_token");
    });
  }

  /**
   * Get refresh token from localStorage
   */
  async getRefreshToken(): Promise<string | null> {
    return await this.page.evaluate(() => {
      return localStorage.getItem("refresh_token");
    });
  }

  /**
   * Set access token in localStorage
   */
  async setAccessToken(token: string) {
    await this.page.evaluate((t) => {
      localStorage.setItem("auth_token", t);
    }, token);
  }

  /**
   * Clear all auth tokens
   */
  async clearAuthTokens() {
    await this.page.evaluate(() => {
      localStorage.removeItem("auth_token");
      localStorage.removeItem("refresh_token");
      sessionStorage.clear();
    });
  }

  /**
   * Make authenticated API call
   */
  async makeAuthenticatedRequest(
    endpoint: string,
    method: string = "GET",
    body?: any
  ) {
    const token = await this.getAccessToken();
    const url = `${TEST_CONFIG.apiBaseURL}${endpoint}`;

    const response = await this.page.evaluate(
      async ({ url, method, token, body }) => {
        const options: RequestInit = {
          method,
          headers: {
            "Content-Type": "application/json",
            Authorization: `Bearer ${token}`,
          },
        };

        if (body) {
          options.body = JSON.stringify(body);
        }

        const res = await fetch(url, options);
        return {
          status: res.status,
          data: await res.json(),
        };
      },
      { url, method, token, body }
    );

    return response;
  }
}

// Extended test with fixtures
export type AuthFixtures = {
  authPage: AuthPage;
  userManagementPage: UserManagementPage;
  organizationPage: OrganizationPage;
  apiHelper: ApiHelper;
};

export const test = base.extend<AuthFixtures>({
  authPage: async ({ page }, use) => {
    const authPage = new AuthPage(page);
    await use(authPage);
  },
  userManagementPage: async ({ page }, use) => {
    const userManagementPage = new UserManagementPage(page);
    await use(userManagementPage);
  },
  organizationPage: async ({ page }, use) => {
    const organizationPage = new OrganizationPage(page);
    await use(organizationPage);
  },
  apiHelper: async ({ page }, use) => {
    const apiHelper = new ApiHelper(page);
    await use(apiHelper);
  },
});

export { expect };
