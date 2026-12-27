"""
Rate limiting middleware.

P0 SECURITY FIX: Rate limits are now configurable via environment variables.
OWASP Reference: A05:2021 - Security Misconfiguration

Configuration options in config.py:
- RATE_LIMIT_LOGIN_MAX: Max login attempts per window (default: 5)
- RATE_LIMIT_LOGIN_WINDOW: Window in seconds (default: 60)
- RATE_LIMIT_API_MAX: Max API requests per window (default: 100)
- RATE_LIMIT_API_WINDOW: Window in seconds (default: 60)
- RATE_LIMIT_TRUSTED_IPS: List of IPs exempt from rate limiting
"""

import logging

from config import settings
from fastapi import HTTPException, Request, status
from utils.rate_limit import rate_limiter

logger = logging.getLogger(__name__)


def _get_client_ip(request: Request) -> str:
    """
    Extract client IP, considering proxy headers.

    Args:
        request: FastAPI request

    Returns:
        Client IP address string
    """
    # Check X-Forwarded-For header (for clients behind proxies/load balancers)
    forwarded_for = request.headers.get("X-Forwarded-For")
    if forwarded_for:
        # X-Forwarded-For can contain multiple IPs; first one is the client
        return forwarded_for.split(",")[0].strip()

    # Check X-Real-IP header
    real_ip = request.headers.get("X-Real-IP")
    if real_ip:
        return real_ip.strip()

    # Fall back to direct client IP
    return request.client.host if request.client else "unknown"


def _is_trusted_ip(ip: str) -> bool:
    """
    Check if IP is in the trusted IPs list.

    Args:
        ip: Client IP address

    Returns:
        True if IP is trusted and should bypass rate limiting
    """
    return ip in settings.RATE_LIMIT_TRUSTED_IPS


async def rate_limit_login(request: Request):
    """
    Rate limit login endpoint.

    Uses configurable limits from settings:
    - RATE_LIMIT_LOGIN_MAX requests per RATE_LIMIT_LOGIN_WINDOW seconds

    Args:
        request: FastAPI request

    Raises:
        HTTPException: If rate limit exceeded

    Returns:
        Dict with remaining requests count
    """
    client_ip = _get_client_ip(request)

    # Skip rate limiting for trusted IPs (e.g., internal services)
    if _is_trusted_ip(client_ip):
        logger.debug(f"Trusted IP {client_ip} bypassing login rate limit")
        return {"remaining": -1, "trusted": True}

    # Convert window from seconds to minutes for rate_limiter compatibility
    window_minutes = max(1, settings.RATE_LIMIT_LOGIN_WINDOW // 60)

    is_allowed, remaining = rate_limiter.is_allowed(
        key=f"login:{client_ip}",
        max_requests=settings.RATE_LIMIT_LOGIN_MAX,
        window_minutes=window_minutes,
    )

    if not is_allowed:
        logger.warning(
            f"Rate limit exceeded for login from IP: {client_ip}",
            extra={"client_ip": client_ip, "endpoint": "login"},
        )
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many login attempts. Please try again later.",
            headers={"Retry-After": str(settings.RATE_LIMIT_LOGIN_WINDOW)},
        )

    return {"remaining": remaining}


async def rate_limit_api(request: Request):
    """
    Rate limit general API endpoints.

    Uses configurable limits from settings:
    - RATE_LIMIT_API_MAX requests per RATE_LIMIT_API_WINDOW seconds

    Args:
        request: FastAPI request

    Raises:
        HTTPException: If rate limit exceeded

    Returns:
        Dict with remaining requests count
    """
    client_ip = _get_client_ip(request)

    # Skip rate limiting for trusted IPs (e.g., internal services)
    if _is_trusted_ip(client_ip):
        logger.debug(f"Trusted IP {client_ip} bypassing API rate limit")
        return {"remaining": -1, "trusted": True}

    # Convert window from seconds to minutes for rate_limiter compatibility
    window_minutes = max(1, settings.RATE_LIMIT_API_WINDOW // 60)

    is_allowed, remaining = rate_limiter.is_allowed(
        key=f"api:{client_ip}",
        max_requests=settings.RATE_LIMIT_API_MAX,
        window_minutes=window_minutes,
    )

    if not is_allowed:
        logger.warning(
            f"Rate limit exceeded for API from IP: {client_ip}",
            extra={"client_ip": client_ip, "endpoint": request.url.path},
        )
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded. Please try again later.",
            headers={"Retry-After": str(settings.RATE_LIMIT_API_WINDOW)},
        )

    return {"remaining": remaining}
