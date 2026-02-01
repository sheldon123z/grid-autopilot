# User Authentication & Management E2E Tests

Complete end-to-end test suite for user management system authentication and multi-tenant features.

## Overview

This test suite provides comprehensive coverage of:
- User authentication flows (login, logout, token refresh)
- User management operations (CRUD)
- Multi-tenant data isolation
- Role and permission management
- Security and validation

## Test Files

### 1. `auth-fixtures.ts`
Base fixtures and helper classes for all authentication tests.

**Exports:**
- `AuthPage` - Login/logout page object
- `UserManagementPage` - User CRUD operations page object
- `OrganizationPage` - Organization switching page object
- `ApiHelper` - API request helpers
- `TEST_USERS` - Test user credentials
- `TEST_ORGANIZATIONS` - Test organization data
- `TEST_CONFIG` - Test configuration

### 2. `auth-flows.spec.ts`
Tests for authentication flows.

**Test Coverage:**
- ✅ Successful login with valid credentials
- ✅ Failed login with invalid password
- ✅ Failed login with non-existent user
- ✅ Account locking after 5 failed attempts
- ✅ User logout
- ✅ Token auto-refresh mechanism
- ✅ Persistent login across page refresh
- ✅ Redirect to login for protected routes
- ✅ Remember me functionality
- ✅ Network error handling
- ✅ Manual token refresh
- ✅ Expired refresh token rejection
- ✅ Multi-session login

**Total:** 13 test cases

### 3. `user-management-flows.spec.ts`
Tests for user management operations.

**Test Coverage:**
- ✅ Create new user
- ✅ View user list with pagination
- ✅ Edit user information
- ✅ Delete user
- ✅ Assign roles to user
- ✅ Activate/Deactivate user
- ✅ Search users by username
- ✅ Filter users by organization
- ✅ View user details
- ✅ Bulk user operations
- ✅ Permission checks (non-admin)
- ✅ Username uniqueness validation
- ✅ Email format validation
- ✅ Password strength validation

**Total:** 14 test cases

### 4. `multi-tenant-flows.spec.ts`
Tests for multi-tenant data isolation.

**Test Coverage:**
- ✅ Switch between organizations
- ✅ Organization context persistence
- ✅ API calls include organization context
- ✅ Users can only see their organization's users
- ✅ Cross-organization data access denial
- ✅ Organization filter functionality
- ✅ API-level isolation enforcement
- ✅ Prevent modifying users from other organizations
- ✅ Organization-scoped audit logs
- ✅ Organization-scoped roles
- ✅ Prevent assigning cross-org roles
- ✅ Organization selector shows only accessible orgs
- ✅ Organization name display

**Total:** 13 test cases

## Prerequisites

### Backend Setup
Ensure the backend API is running:
```bash
# Backend should be running at http://localhost:8001
cd /path/to/backend
uvicorn main:app --host 0.0.0.0 --port 8001
```

### Frontend Setup
Ensure the frontend is running:
```bash
# Frontend should be running at http://localhost:5173
cd /path/to/frontend
npm run dev
```

### Test Data Setup
The tests require specific test users and organizations:

**Test Users:**
```sql
-- Admin user (system org)
username: admin
password: Admin@123456
organization: system

-- Regular user (test-org)
username: test_user
password: Test@123456
organization: test-org

-- Org admin (test-org)
username: org_admin
password: OrgAdmin@123456
organization: test-org

-- Lock test user (test-org)
username: lock_test
password: LockTest@123456
organization: test-org
```

**Test Organizations:**
```sql
1. System Organization (slug: system)
2. Test Organization (slug: test-org)
3. Another Organization (slug: another-org)
```

### Install Playwright
```bash
npm run test:e2e:install
```

## Running Tests

### Run All E2E Tests
```bash
npm run test:e2e
```

### Run Specific Test File
```bash
# Authentication flows only
npx playwright test auth-flows.spec.ts

# User management flows only
npx playwright test user-management-flows.spec.ts

# Multi-tenant flows only
npx playwright test multi-tenant-flows.spec.ts
```

### Run in UI Mode (Recommended for Development)
```bash
npm run test:e2e:ui
```

### Run in Debug Mode
```bash
npm run test:e2e:debug
```

### Run Specific Test
```bash
npx playwright test -g "should successfully login"
```

### Run on Specific Browser
```bash
# Chrome only
npx playwright test --project=chromium

# Firefox only
npx playwright test --project=firefox

# Safari only
npx playwright test --project=webkit
```

## Test Configuration

Configuration is in `playwright.config.ts`:

```typescript
{
  baseURL: "http://localhost:5173",  // Frontend URL
  timeout: 30000,                     // Test timeout
  retries: 2,                         // Retry failed tests in CI
  workers: 1,                         // Run tests serially
}
```

Override with environment variables:
```bash
# Change base URL
BASE_URL=http://localhost:3000 npm run test:e2e

# Change API URL
API_BASE_URL=http://localhost:8002 npm run test:e2e
```

## Test Reports

### HTML Report
After test run:
```bash
npx playwright show-report
```

### JSON Report
```bash
cat test-results/results.json
```

### Screenshots and Videos
Failed tests automatically capture:
- Screenshots: `test-results/*/test-failed-*.png`
- Videos: `test-results/*/video.webm`
- Traces: `test-results/*/trace.zip`

View trace:
```bash
npx playwright show-trace test-results/*/trace.zip
```

## Writing New Tests

### Example Test Structure
```typescript
import { test, expect, TEST_USERS } from "./auth-fixtures";

test.describe("My Test Suite", () => {
  test.beforeEach(async ({ authPage, apiHelper }) => {
    // Setup: login before each test
    await apiHelper.clearAuthTokens();
    await authPage.login(TEST_USERS.admin.username, TEST_USERS.admin.password);
    await authPage.waitForLoginSuccess();
  });

  test("should do something", async ({ page, userManagementPage }) => {
    // Arrange
    await userManagementPage.goto();

    // Act
    await userManagementPage.clickCreateUser();

    // Assert
    const hasUser = await userManagementPage.hasUser("newuser");
    expect(hasUser).toBe(true);
  });
});
```

### Best Practices

1. **Use Page Objects**: Always use the provided page objects instead of direct page interactions
2. **Clear State**: Clear auth state before each test with `apiHelper.clearAuthTokens()`
3. **Wait Strategically**: Use `waitForTimeout()` sparingly, prefer `waitFor()` with selectors
4. **Unique Data**: Use `Date.now()` for unique usernames/emails to avoid conflicts
5. **Error Handling**: Use try-catch for optional UI elements
6. **Descriptive Names**: Test names should clearly describe what they verify
7. **Independent Tests**: Each test should be independent and not rely on others
8. **Clean Up**: Tests should clean up created data (or use unique identifiers)

### Adding New Page Objects

```typescript
export class MyPage {
  constructor(private page: Page) {}

  async goto() {
    await this.page.goto("/my-page");
  }

  async clickButton() {
    const button = this.page.locator('button:has-text("Click Me")');
    await button.click();
  }
}

// Add to fixtures
export const test = base.extend<AuthFixtures & { myPage: MyPage }>({
  // ... existing fixtures
  myPage: async ({ page }, use) => {
    const myPage = new MyPage(page);
    await use(myPage);
  },
});
```

## Debugging Tests

### Visual Debugging
```bash
# Open Playwright Inspector
npm run test:e2e:debug

# Or with specific test
npx playwright test --debug -g "should login"
```

### Console Logs
```typescript
test("my test", async ({ page }) => {
  // Enable console logging
  page.on('console', msg => console.log('PAGE LOG:', msg.text()));

  // Your test code
});
```

### Pause Execution
```typescript
test("my test", async ({ page }) => {
  await page.pause(); // Opens Playwright Inspector
});
```

### Slow Motion
```bash
# Slow down test execution
npx playwright test --headed --slowMo=1000
```

## CI/CD Integration

Tests are designed to run in CI environments:

```yaml
# .github/workflows/e2e.yml
name: E2E Tests

on: [push, pull_request]

jobs:
  e2e:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3

      - name: Install dependencies
        run: npm ci

      - name: Install Playwright
        run: npx playwright install --with-deps

      - name: Start backend
        run: |
          cd backend
          docker-compose up -d
          # Wait for backend to be ready

      - name: Start frontend
        run: |
          npm run build
          npm run preview &
          # Wait for frontend to be ready

      - name: Run E2E tests
        run: npm run test:e2e

      - name: Upload test results
        if: always()
        uses: actions/upload-artifact@v3
        with:
          name: playwright-report
          path: playwright-report/
```

## Troubleshooting

### Tests Timing Out
- Increase timeout in `playwright.config.ts`
- Check if backend/frontend is running
- Verify network connectivity

### Authentication Failures
- Verify test users exist in database
- Check password requirements
- Ensure tokens are being stored correctly

### Element Not Found
- Use Playwright Inspector to verify selectors
- Check for dynamic loading (add waits)
- Verify page has loaded completely

### Data Isolation Issues
- Clear database between test runs
- Use unique identifiers for test data
- Check organization context is correct

### Common Errors

**Error: net::ERR_CONNECTION_REFUSED**
- Backend or frontend is not running
- Check URLs in configuration

**Error: Timeout waiting for selector**
- Element doesn't exist or is hidden
- Page hasn't finished loading
- Increase timeout or add explicit wait

**Error: Access denied / 403**
- User doesn't have required permissions
- Organization context is wrong
- Token has expired

## Test Coverage

Current E2E test coverage:

| Category | Test Cases | Status |
|----------|-----------|--------|
| Authentication | 13 | ✅ Complete |
| User Management | 14 | ✅ Complete |
| Multi-Tenant | 13 | ✅ Complete |
| **Total** | **40** | **✅ Complete** |

## Future Enhancements

Potential additions:
- [ ] Password reset flow tests
- [ ] Email verification tests
- [ ] 2FA authentication tests
- [ ] Session timeout tests
- [ ] API rate limiting tests
- [ ] Concurrent user tests
- [ ] Load testing with multiple users

## Support

For issues or questions:
1. Check this README
2. Review test output and screenshots
3. Use Playwright trace viewer
4. Check backend logs
5. Contact development team

## References

- [Playwright Documentation](https://playwright.dev/)
- [Testing Best Practices](https://playwright.dev/docs/best-practices)
- [API Reference](https://playwright.dev/docs/api/class-playwright)
