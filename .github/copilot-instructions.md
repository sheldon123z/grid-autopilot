# Copilot Code Review Instructions

## Project Context

This is the Grid AutoPilot project - an intelligent power grid dispatching system built with Python (FastAPI) and TypeScript (React).

## Review Focus Areas

### Code Quality
- Check for proper error handling in async functions
- Verify type hints are complete and accurate
- Ensure logging is used instead of print statements
- Check for potential memory leaks in long-running services

### Security
- No hardcoded credentials or API keys
- Proper input validation on API endpoints
- SQL injection prevention in database queries
- XSS prevention in frontend components

### Architecture
- Services should follow the dependency injection pattern
- Use Pydantic models for data validation
- Follow the project's import conventions (relative imports within packages)

### Testing
- New features should have corresponding unit tests
- Mock external dependencies properly
- Use fixtures for common test data

## Auto-Approve Criteria

For automated PRs (docs/auto-update-*, auto-debt-fix-*), approve if:
- No security issues detected
- No breaking changes to public APIs
- All existing tests pass
- Code follows project conventions

## Language

Provide all review comments in Chinese (中文).
