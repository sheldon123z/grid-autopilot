# Quick Start Guide - User Auth E2E Tests

## 1. Prerequisites Setup (5 minutes)

### Start Backend
```bash
# Terminal 1: Start backend API
cd /path/to/backend
uvicorn main:app --host 0.0.0.0 --port 8001 --reload

# Verify it's running
curl http://localhost:8001/health
# Should return: {"status":"healthy"}
```

### Start Frontend
```bash
# Terminal 2: Start frontend dev server
cd /Users/xiaodongzheng/exps/grid-autopilot/frontend
npm run dev

# Verify it's running
curl http://localhost:5173
# Should return HTML content
```

### Install Playwright (First Time Only)
```bash
cd /Users/xiaodongzheng/exps/grid-autopilot/frontend
npm run test:e2e:install
```

## 2. Create Test Data (One-Time Setup)

You need to create test users in your database. Run this SQL or use your backend's user creation endpoint:

```sql
-- Admin user (system organization)
INSERT INTO users (username, email, password_hash, organization_id, is_active)
VALUES ('admin', 'admin@grid-autopilot.com', '<hashed_password>', 1, true);

-- Regular user (test organization)
INSERT INTO users (username, email, password_hash, organization_id, is_active)
VALUES ('test_user', 'test@grid-autopilot.com', '<hashed_password>', 2, true);

-- Org admin (test organization)
INSERT INTO users (username, email, password_hash, organization_id, is_active)
VALUES ('org_admin', 'orgadmin@grid-autopilot.com', '<hashed_password>', 2, true);

-- Lock test user (for account lock testing)
INSERT INTO users (username, email, password_hash, organization_id, is_active)
VALUES ('lock_test', 'locktest@grid-autopilot.com', '<hashed_password>', 2, true);
```

**Passwords:**
- admin: `Admin@123456`
- test_user: `Test@123456`
- org_admin: `OrgAdmin@123456`
- lock_test: `LockTest@123456`

**Organizations:**
- ID 1: System Organization (slug: system)
- ID 2: Test Organization (slug: test-org)
- ID 3: Another Organization (slug: another-org)

## 3. Run Tests (1 minute)

### Option A: Using Shell Script (Recommended)
```bash
cd /Users/xiaodongzheng/exps/grid-autopilot/frontend

# Run all auth tests
./e2e/run-auth-tests.sh

# Run specific test suite
./e2e/run-auth-tests.sh --auth      # Auth flows only
./e2e/run-auth-tests.sh --user      # User management only
./e2e/run-auth-tests.sh --tenant    # Multi-tenant only

# Run with UI (interactive)
./e2e/run-auth-tests.sh --ui

# Run specific test
./e2e/run-auth-tests.sh --filter "should login"
```

### Option B: Using npm Scripts
```bash
cd /Users/xiaodongzheng/exps/grid-autopilot/frontend

# Run all E2E tests
npm run test:e2e

# Run specific test files
npx playwright test auth-flows.spec.ts
npx playwright test user-management-flows.spec.ts
npx playwright test multi-tenant-flows.spec.ts

# Run in UI mode
npm run test:e2e:ui

# Run specific test by name
npx playwright test -g "should successfully login"
```

## 4. View Results

### HTML Report
```bash
npx playwright show-report
```

### Failed Test Details
```bash
# View screenshots
ls test-results/*/test-failed-*.png

# View trace (interactive debugging)
npx playwright show-trace test-results/*/trace.zip
```

## Common Issues and Solutions

### Issue: "Backend not running"
**Solution:**
```bash
# Check if port 8001 is in use
lsof -i :8001

# Start backend
cd backend && uvicorn main:app --host 0.0.0.0 --port 8001
```

### Issue: "Frontend not running"
**Solution:**
```bash
# Check if port 5173 is in use
lsof -i :5173

# Start frontend
cd frontend && npm run dev
```

### Issue: "Test users not found"
**Solution:**
- Create test users as shown in section 2
- Verify by trying manual login:
```bash
curl -X POST http://localhost:8001/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"Admin@123456"}'
```

### Issue: "Timeout waiting for selector"
**Solution:**
- Test data-testid attributes exist in UI
- Frontend has loaded completely
- Check browser console for errors

### Issue: Tests are flaky
**Solution:**
```bash
# Run tests serially (slower but more reliable)
npx playwright test --workers=1

# Increase timeout
npx playwright test --timeout=60000
```

## Test Structure Overview

```
e2e/
├── auth-fixtures.ts              ← Page objects and helpers
├── auth-flows.spec.ts            ← 13 authentication tests
├── user-management-flows.spec.ts ← 14 user management tests
├── multi-tenant-flows.spec.ts    ← 13 multi-tenant tests
├── run-auth-tests.sh             ← Test runner script
├── README_AUTH_E2E.md            ← Full documentation
└── QUICK_START.md                ← This file
```

## Expected Test Results

When all tests pass, you should see:

```
Running 40 tests using 1 worker

  ✓ auth-flows.spec.ts
    ✓ should successfully login with valid credentials
    ✓ should show error message for invalid password
    ✓ should lock account after 5 failed attempts
    ... (10 more tests)

  ✓ user-management-flows.spec.ts
    ✓ should create a new user
    ✓ should edit user information
    ✓ should delete a user
    ... (11 more tests)

  ✓ multi-tenant-flows.spec.ts
    ✓ should switch organizations
    ✓ should isolate data by organization
    ✓ should deny cross-org access
    ... (10 more tests)

40 passed (8.5s)
```

## Next Steps

1. **Run tests before commits**
   ```bash
   git add .
   ./e2e/run-auth-tests.sh && git commit -m "Your message"
   ```

2. **Add to CI/CD**
   - Tests run automatically on PR
   - See README_AUTH_E2E.md for GitHub Actions example

3. **Debug failing tests**
   ```bash
   # Run in headed mode to see browser
   npx playwright test --headed --debug
   ```

4. **Write more tests**
   - Copy existing test patterns
   - Use page objects from auth-fixtures.ts

## Help and Documentation

- **Quick Start**: This file
- **Full Documentation**: `README_AUTH_E2E.md`
- **Test Summary**: `AUTH_E2E_SUMMARY.md`
- **Playwright Docs**: https://playwright.dev/

## Time Estimates

- First time setup: 5-10 minutes
- Running all tests: 8-12 minutes
- Running specific suite: 2-4 minutes
- Debugging single test: 1-2 minutes

---

**Ready to test?**

```bash
cd /Users/xiaodongzheng/exps/grid-autopilot/frontend
./e2e/run-auth-tests.sh --ui
```

Good luck! 🚀
