# Unified Exception Handling

## Overview

The user-management service implements a unified exception handling mechanism that provides consistent error responses across all API endpoints with request tracing support.

## Features

- Custom exception hierarchy for semantic error handling
- Unified error response format (JSON)
- Request correlation ID tracking
- Structured logging with context
- HTTP status code mapping
- Detailed error information

## Error Response Format

All errors return a standardized JSON structure:

```json
{
  "error_code": "INVALID_CREDENTIALS",
  "message": "Invalid username or password",
  "details": {},
  "correlation_id": "550e8400-e29b-41d4-a716-446655440000",
  "timestamp": "2026-01-23T12:00:00.000000"
}
```

### Fields

- `error_code` (string): Machine-readable error code in SCREAMING_SNAKE_CASE
- `message` (string): Human-readable error message
- `details` (object): Additional error details (optional)
- `correlation_id` (string): Unique request identifier for tracing
- `timestamp` (string): ISO 8601 timestamp when error occurred

## Exception Hierarchy

All custom exceptions inherit from `UserManagementException`:

```python
UserManagementException (base)
├── UserNotFoundException (404)
├── OrganizationNotFoundException (404)
├── RoleNotFoundException (404)
├── PermissionNotFoundException (404)
├── PermissionDeniedException (403)
├── ValidationException (422)
├── AuthenticationException (401)
├── DuplicateResourceException (409)
├── RateLimitExceededException (429)
├── AccountLockedException (403)
├── AccountInactiveException (403)
├── InvalidCredentialsException (401)
├── InvalidTokenException (401)
└── PasswordValidationException (400)
```

### Exception Attributes

Each exception has:
- `status_code` (int): HTTP status code
- `error_code` (str): Machine-readable error identifier
- `message` (str): Error description
- `details` (dict): Additional context (optional)

## Usage Examples

### Basic Exception

```python
from exceptions import UserNotFoundException

# Raise exception
raise UserNotFoundException("User not found")
```

### Exception with Details

```python
from exceptions import ValidationException

# Raise with additional context
raise ValidationException(
    "Validation failed",
    details={
        "field": "username",
        "constraint": "min_length",
        "required": 3,
        "provided": 2
    }
)
```

### In Service Layer

```python
from exceptions import UserNotFoundException, InvalidCredentialsException

async def get_user(user_id: UUID):
    user = await user_repo.get_by_id(user_id)
    if not user:
        raise UserNotFoundException(f"User {user_id} not found")
    return user

async def authenticate(username: str, password: str):
    user = await user_repo.get_by_username(username)
    if not user or not verify_password(password, user.password_hash):
        raise InvalidCredentialsException("Invalid username or password")
    return user
```

## Correlation ID

Every request is assigned a unique correlation ID for end-to-end tracing.

### Request Header

Clients can provide their own correlation ID:

```bash
curl -H "X-Correlation-ID: my-trace-123" \
  http://localhost:8001/api/v1/users
```

### Response Header

The correlation ID is echoed back in the response:

```
X-Correlation-ID: my-trace-123
```

### Error Response

The correlation ID is also included in error responses:

```json
{
  "error_code": "USER_NOT_FOUND",
  "message": "User not found",
  "details": {},
  "correlation_id": "my-trace-123",
  "timestamp": "2026-01-23T12:00:00.000000"
}
```

### Logging

All log entries include the correlation ID:

```python
logger.warning(
    f"User management exception: {exc.error_code} - {exc.message}",
    extra={
        "correlation_id": correlation_id_var.get(),
        "error_code": exc.error_code,
        "details": exc.details,
    },
)
```

## HTTP Status Code Mapping

| Status Code | Exception Type | Use Case |
|-------------|---------------|----------|
| 400 | PasswordValidationException | Invalid password format |
| 401 | InvalidCredentialsException | Wrong username/password |
| 401 | InvalidTokenException | Invalid/expired token |
| 401 | AuthenticationException | General auth failure |
| 403 | AccountLockedException | Account locked (too many attempts) |
| 403 | AccountInactiveException | Account deactivated |
| 403 | PermissionDeniedException | Insufficient permissions |
| 404 | UserNotFoundException | User not found |
| 404 | OrganizationNotFoundException | Organization not found |
| 404 | RoleNotFoundException | Role not found |
| 404 | PermissionNotFoundException | Permission not found |
| 409 | DuplicateResourceException | Resource already exists |
| 422 | ValidationException | Request validation failed |
| 429 | RateLimitExceededException | Rate limit exceeded |
| 500 | UserManagementException | Internal server error |

## Exception Handlers

The application registers global exception handlers:

### Custom Exception Handler

Catches all `UserManagementException` subclasses:

```python
@app.exception_handler(UserManagementException)
async def user_management_exception_handler(
    request: Request, exc: UserManagementException
):
    # Returns standardized error response
    return JSONResponse(
        status_code=exc.status_code,
        content=ErrorResponse(...).model_dump(mode="json"),
    )
```

### Validation Error Handler

Catches Pydantic validation errors:

```python
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request, exc: RequestValidationError
):
    # Transforms Pydantic errors to standard format
    return JSONResponse(
        status_code=422,
        content=ErrorResponse(
            error_code="VALIDATION_ERROR",
            message="Request validation failed",
            details={"errors": exc.errors()},
            ...
        ).model_dump(mode="json"),
    )
```

### Global Exception Handler

Catches all unhandled exceptions:

```python
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    # Logs error and returns generic response
    logger.error(f"Unhandled exception: {str(exc)}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content=ErrorResponse(
            error_code="INTERNAL_ERROR",
            message="Internal server error",
            ...
        ).model_dump(mode="json"),
    )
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

### Benefits

1. Type safety and code completion
2. Consistent error codes
3. Automatic correlation ID injection
4. Structured logging
5. Centralized error handling
6. Better testing capabilities

## Testing

### Unit Tests

Test individual exceptions:

```python
def test_user_not_found_exception():
    exc = UserNotFoundException("User not found")
    assert exc.status_code == 404
    assert exc.error_code == "USER_NOT_FOUND"
    assert exc.message == "User not found"
```

### Integration Tests

Test error response format:

```python
def test_login_with_invalid_credentials(client):
    response = client.post(
        "/api/v1/auth/login",
        json={"username": "invalid", "password": "wrong"},
    )

    assert response.status_code == 401
    data = response.json()
    assert data["error_code"] == "INVALID_CREDENTIALS"
    assert "correlation_id" in data
    assert "timestamp" in data
```

## Best Practices

### 1. Use Specific Exceptions

```python
# Good
raise UserNotFoundException(f"User {user_id} not found")

# Avoid
raise UserManagementException("User not found")
```

### 2. Provide Context in Details

```python
# Good
raise ValidationException(
    "Invalid email format",
    details={
        "field": "email",
        "value": email,
        "pattern": EMAIL_REGEX
    }
)

# Avoid
raise ValidationException("Invalid email")
```

### 3. Log Before Raising (Optional)

```python
logger.warning(f"Failed login attempt for user: {username}")
raise InvalidCredentialsException("Invalid credentials")
```

### 4. Don't Catch and Re-raise as HTTPException

```python
# Good
try:
    user = await get_user(user_id)
except UserNotFoundException:
    raise  # Let exception propagate

# Avoid
try:
    user = await get_user(user_id)
except UserNotFoundException as e:
    raise HTTPException(status_code=404, detail=str(e))
```

## Debugging

### Find Requests by Correlation ID

```bash
# Search logs
grep "550e8400-e29b-41d4-a716-446655440000" app.log

# Filter by correlation ID
cat app.log | jq 'select(.correlation_id == "550e8400-e29b-41d4-a716-446655440000")'
```

### Trace Request Flow

1. Client sends request with `X-Correlation-ID`
2. Middleware captures/generates correlation ID
3. All log entries include correlation ID
4. Error responses include correlation ID
5. Client can search logs using correlation ID

## Error Code Reference

| Error Code | HTTP Status | Description |
|-----------|-------------|-------------|
| USER_NOT_FOUND | 404 | User does not exist |
| ORGANIZATION_NOT_FOUND | 404 | Organization does not exist |
| ROLE_NOT_FOUND | 404 | Role does not exist |
| PERMISSION_NOT_FOUND | 404 | Permission does not exist |
| PERMISSION_DENIED | 403 | Insufficient permissions |
| VALIDATION_ERROR | 422 | Request validation failed |
| AUTHENTICATION_FAILED | 401 | Authentication failed |
| DUPLICATE_RESOURCE | 409 | Resource already exists |
| RATE_LIMIT_EXCEEDED | 429 | Too many requests |
| ACCOUNT_LOCKED | 403 | Account temporarily locked |
| ACCOUNT_INACTIVE | 403 | Account is inactive |
| INVALID_CREDENTIALS | 401 | Wrong username/password |
| INVALID_TOKEN | 401 | Invalid or expired token |
| PASSWORD_VALIDATION_FAILED | 400 | Password doesn't meet requirements |
| INTERNAL_ERROR | 500 | Internal server error |

## Backward Compatibility

The unified exception handling is backward compatible with existing HTTPException usage. Both will work, but new code should use custom exceptions.

### Transition Period

During migration:
- New features: Use custom exceptions
- Bug fixes: Convert HTTPException to custom exceptions when touched
- Critical paths: Leave as-is until tested

## See Also

- [API Documentation](./API.md)
- [Error Handling Tests](../tests/test_exceptions.py)
- [Logging Configuration](./LOGGING.md)
