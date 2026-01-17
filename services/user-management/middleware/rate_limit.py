"""
Rate limiting middleware.
"""
from fastapi import HTTPException, Request, status

from ..utils.rate_limit import rate_limiter


async def rate_limit_login(request: Request):
    """
    Rate limit login endpoint.

    Args:
        request: FastAPI request

    Raises:
        HTTPException: If rate limit exceeded
    """
    # Get client IP
    client_ip = request.client.host if request.client else "unknown"

    # Check rate limit (5 requests per minute)
    is_allowed, remaining = rate_limiter.is_allowed(
        key=f"login:{client_ip}",
        max_requests=5,
        window_minutes=1,
    )

    if not is_allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many login attempts. Please try again later.",
            headers={"Retry-After": "60"},
        )

    return {"remaining": remaining}


async def rate_limit_api(request: Request):
    """
    Rate limit general API endpoints.

    Args:
        request: FastAPI request

    Raises:
        HTTPException: If rate limit exceeded
    """
    # Get client IP
    client_ip = request.client.host if request.client else "unknown"

    # Check rate limit (100 requests per minute)
    is_allowed, remaining = rate_limiter.is_allowed(
        key=f"api:{client_ip}",
        max_requests=100,
        window_minutes=1,
    )

    if not is_allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded. Please try again later.",
            headers={"Retry-After": "60"},
        )

    return {"remaining": remaining}
