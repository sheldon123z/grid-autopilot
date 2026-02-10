# E2E Test Guide - Grid AutoPilot

## Overview

This guide documents the End-to-End (E2E) testing infrastructure for the Grid AutoPilot frontend, using Playwright as the test framework. E2E tests validate complete user workflows from the UI through to the backend services.

## Test Infrastructure

### Technology Stack

- **Test Framework**: Playwright
- **Language**: TypeScript
- **Test Runner**: Playwright Test
- **Browsers**: Chromium, Firefox, WebKit

### Configuration File

Location: `/frontend/playwright.config.ts`

```typescript
{
  testDir: "./e2e",
  fullyParallel: true,
  retries: process.env.CI ? 2 : 0,
  workers: process.env.CI ? 1 : undefined,
  baseURL: "http://localhost:5173"
}
```

## Test Categories

### 1. Core Functionality Tests

| Test File | Description | Test Count |
|-----------|-------------|------------|
| `chat-flows.spec.ts` | Chat interactions, message sending, streaming | 25+ |
| `card-interactions.spec.ts` | Structured cards, actions, confirmations | 20+ |
| `settings-persistence.spec.ts` | Settings storage and retrieval | 15+ |
| `error-handling.spec.ts` | Network errors, timeouts, validation | 20+ |
| `window-management.spec.ts` | Drag, resize, minimize, accessibility | 30+ |

### 2. Authentication Tests

| Test File | Description | Test Count |
|-----------|-------------|------------|
| `auth-flows.spec.ts` | Login, logout, token refresh, account locking | 13+ |
| `user-management-flows.spec.ts` | CRUD operations, role assignment | 14+ |
| `multi-tenant-flows.spec.ts` | Organization isolation, cross-tenant access | 10+ |

## Running E2E Tests

### Prerequisites

1. **Install Playwright browsers**:
```bash
cd frontend
npm run test:e2e:install
# or
npx playwright install
```

2. **Ensure services are running**:
```bash
# Backend services
cd services/user_management
python main.py  # Runs on port 8001

# Frontend dev server (auto-started by Playwright if configured)
cd frontend
npm run dev  # Runs on port 5173
```

### Test Execution Commands

```bash
# Navigate to frontend directory
cd frontend

# Run all E2E tests
npm run test:e2e

# Run in UI mode (interactive debugging)
npm run test:e2e:ui

# Run in debug mode (step-through debugging)
npm run test:e2e:debug

# Run specific test file
npx playwright test auth-flows.spec.ts

# Run tests matching a pattern
npx playwright test -g "should successfully login"

# Run in specific browser
npx playwright test --project=chromium
npx playwright test --project=firefox
npx playwright test --project=webkit

# Run with headed browser (visible)
npx playwright test --headed

# Generate HTML report
npx playwright test --reporter=html
npx playwright show-report
```

### CI/CD Integration

Tests run automatically in CI pipelines:

```yaml
# .github/workflows/e2e.yml example
- name: Run E2E Tests
  run: |
    cd frontend
    npm ci
    npx playwright install --with-deps
    npm run test:e2e
```

**CI-specific settings**:
- Headless mode enabled
- 2 retries on failure
- Single worker for stability
- Video recording on failure

## Test Architecture

### Page Object Pattern

Tests use Page Object Model (POM) via fixtures:

```
e2e/
  fixtures.ts          # ChatPage helper
  auth-fixtures.ts     # AuthPage, ApiHelper, UserManagementPage
  *.spec.ts            # Test files
```

### Key Fixtures

```typescript
// auth-fixtures.ts exports
export { AuthPage }           // Authentication page interactions
export { ApiHelper }          // API call utilities
export { UserManagementPage } // User management UI interactions
export { TEST_USERS }         // Test user credentials
export { TEST_CONFIG }        // Test configuration
export { API_ENDPOINTS }      // API endpoint constants
```

### Writing New Tests

```typescript
import { test, expect, TEST_USERS, TEST_CONFIG } from "./auth-fixtures";

test.describe("My Feature", () => {
  test.beforeEach(async ({ authPage, apiHelper }) => {
    await apiHelper.clearAuthTokens();
    await authPage.login(TEST_USERS.admin.username, TEST_USERS.admin.password);
  });

  test("should do something", async ({ page, userManagementPage }) => {
    await userManagementPage.goto();

    // Perform actions
    await page.click('[data-testid="my-button"]');

    // Assert results
    await expect(page.locator('.result')).toBeVisible();
  });
});
```

## Test Data Management

### Test Users

Defined in `auth-fixtures.ts`:

```typescript
export const TEST_USERS = {
  admin: {
    username: "admin",
    password: "Admin@123456",
  },
  regularUser: {
    username: "user",
    password: "User@123456",
  },
  lockTestUser: {
    username: "locktest",
    password: "LockTest@123456",
  },
};
```

### API Endpoints

```typescript
export const API_ENDPOINTS = {
  login: "/api/v1/auth/login",
  logout: "/api/v1/auth/logout",
  refresh: "/api/v1/auth/refresh",
  currentUser: "/api/v1/users/me",
  users: "/api/v1/users",
  roles: "/api/v1/roles",
};
```

## Debugging Failed Tests

### View Test Traces

```bash
# After test failure, open trace viewer
npx playwright show-trace test-results/<test-folder>/trace.zip
```

### Take Screenshots

```typescript
// Manual screenshot in test
await page.screenshot({ path: 'debug-screenshot.png' });

// Screenshots are automatically taken on failure
```

### Pause Execution

```typescript
// Stop test for manual inspection
await page.pause();
```

### Console Logs

```typescript
// Listen to browser console
page.on('console', msg => console.log(msg.text()));
```

## Common Issues and Solutions

### 1. Tests Timeout

**Symptoms**: Tests hang or exceed timeout limits

**Solutions**:
- Increase timeout in `playwright.config.ts`
- Ensure dev server is running: `npm run dev`
- Check network requests aren't blocked
- Verify API endpoints are accessible

### 2. Flaky Tests

**Symptoms**: Tests pass/fail inconsistently

**Solutions**:
- Add explicit waits: `await page.waitForSelector()`
- Use `waitForLoadState('networkidle')`
- Increase retry count in CI
- Check for race conditions in API calls

### 3. Element Not Found

**Symptoms**: `locator.click: Error: Element not found`

**Solutions**:
- Verify selector is correct
- Wait for element visibility: `await locator.waitFor()`
- Check if element is in iframe
- Use `data-testid` attributes for stability

### 4. Authentication Issues

**Symptoms**: 401 errors in tests

**Solutions**:
- Ensure test users exist in database
- Clear tokens before each test: `apiHelper.clearAuthTokens()`
- Verify JWT configuration matches between frontend/backend

## Test Coverage Requirements

Per project quality standards:

| Test Type | Coverage Target |
|-----------|-----------------|
| Unit Tests | >= 80% |
| Integration Tests | >= 60% |
| E2E Tests | 100% critical paths |

### Critical Paths for E2E

1. **Authentication Flow**: Login -> Use App -> Logout
2. **User Management**: Create -> Read -> Update -> Delete
3. **Role Assignment**: Assign roles -> Verify permissions
4. **Multi-tenant Isolation**: Verify org separation

## Security Testing Considerations

E2E tests should validate security controls:

- [ ] Unauthorized access redirects to login
- [ ] Invalid tokens are rejected
- [ ] Account lockout after failed attempts
- [ ] Password strength validation
- [ ] CORS restrictions work correctly
- [ ] XSS payloads are sanitized
- [ ] CSRF tokens are validated

## Performance Metrics

Monitor E2E test performance:

```bash
# Run with trace collection
npx playwright test --trace on

# Generate performance report
npx playwright test --reporter=json
```

Target metrics:
- Login flow: < 3 seconds
- Page navigation: < 2 seconds
- API responses: < 500ms

## Related Documentation

- [E2E Implementation Report](/frontend/e2e/IMPLEMENTATION_REPORT.md)
- [Auth E2E Summary](/frontend/e2e/AUTH_E2E_SUMMARY.md)
- [Quick Start Guide](/frontend/e2e/QUICK_START.md)
- [Test Summary](/frontend/e2e/TEST_SUMMARY.md)
