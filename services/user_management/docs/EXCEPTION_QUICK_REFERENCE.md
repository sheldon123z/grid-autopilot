# Exception Handling Quick Reference

## Import

```python
from exceptions import (
    UserNotFoundException,
    InvalidCredentialsException,
    ValidationException,
    # ... other exceptions
)
```

## Quick Cheat Sheet

| Exception | Status | Use When |
|-----------|--------|----------|
| `InvalidCredentialsException` | 401 | Wrong username/password |
| `InvalidTokenException` | 401 | Invalid/expired JWT |
| `AccountLockedException` | 403 | Account locked (too many attempts) |
| `AccountInactiveException` | 403 | Account deactivated |
| `PermissionDeniedException` | 403 | Insufficient permissions |
| `UserNotFoundException` | 404 | User not found |
| `OrganizationNotFoundException` | 404 | Organization not found |
| `RoleNotFoundException` | 404 | Role not found |
| `PasswordValidationException` | 400 | Password doesn't meet requirements |
| `ValidationException` | 422 | General validation failure |
| `DuplicateResourceException` | 409 | Resource already exists |
| `RateLimitExceededException` | 429 | Rate limit exceeded |

## Common Patterns

### 1. Resource Not Found

```python
user = await user_repo.get_by_id(user_id)
if not user:
    raise UserNotFoundException(f"User {user_id} not found")
```

### 2. Authentication Failure

```python
if not verify_password(password, user.password_hash):
    raise InvalidCredentialsException("Invalid username or password")
```

### 3. Permission Check

```python
if not user.has_permission("users:delete"):
    raise PermissionDeniedException("Cannot delete users")
```

### 4. Validation with Details

```python
if len(username) < 3:
    raise ValidationException(
        "Username too short",
        details={"field": "username", "min": 3, "got": len(username)}
    )
```

### 5. Duplicate Resource

```python
existing = await user_repo.get_by_email(email)
if existing:
    raise DuplicateResourceException(f"User with email {email} already exists")
```

## Error Response Format

All exceptions return:

```json
{
  "error_code": "INVALID_CREDENTIALS",
  "message": "Invalid username or password",
  "details": {},
  "correlation_id": "uuid-here",
  "timestamp": "2026-01-23T12:00:00.000000"
}
```

## Correlation ID

### Send with Request
```bash
curl -H "X-Correlation-ID: my-trace-123" http://localhost:8001/api/v1/users
```

### Receive in Response
```
X-Correlation-ID: my-trace-123
```

### Find in Logs
```bash
grep "my-trace-123" app.log
```

## Migration from HTTPException

### Before
```python
from fastapi import HTTPException, status

raise HTTPException(
    status_code=status.HTTP_404_NOT_FOUND,
    detail="User not found",
)
```

### After
```python
from exceptions import UserNotFoundException

raise UserNotFoundException("User not found")
```

## Testing

```python
import pytest
from exceptions import UserNotFoundException

def test_get_user_not_found():
    with pytest.raises(UserNotFoundException) as exc_info:
        raise UserNotFoundException("User not found")

    assert exc_info.value.status_code == 404
    assert exc_info.value.error_code == "USER_NOT_FOUND"
```

## Links

- [Full Documentation](./EXCEPTION_HANDLING.md)
- [Implementation Summary](../EXCEPTION_IMPLEMENTATION_SUMMARY.md)
- [Test Suite](../tests/test_exceptions.py)
