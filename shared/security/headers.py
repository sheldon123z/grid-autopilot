"""
Security Headers Middleware

Adds standard security headers to all HTTP responses to protect against
common web attacks (XSS, clickjacking, MIME sniffing, etc.).

Headers applied:
- Content-Security-Policy (CSP)
- Strict-Transport-Security (HSTS)
- X-Content-Type-Options
- X-Frame-Options
- X-XSS-Protection
- Referrer-Policy
- Permissions-Policy
- Cache-Control (for authenticated responses)

Usage with FastAPI:
    ```python
    from shared.security.headers import SecurityHeadersMiddleware

    app.add_middleware(SecurityHeadersMiddleware)

    # With custom CSP for services that serve HTML:
    app.add_middleware(
        SecurityHeadersMiddleware,
        csp_directives={"script-src": "'self'", "style-src": "'self' 'unsafe-inline'"},
    )
    ```
"""

import logging
from dataclasses import dataclass, field
from typing import Optional

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.responses import Response

logger = logging.getLogger(__name__)

# Default CSP directives for API-only services (no inline content)
_DEFAULT_CSP_DIRECTIVES: dict[str, str] = {
    "default-src": "'none'",
    "frame-ancestors": "'none'",
    "base-uri": "'self'",
    "form-action": "'self'",
}


@dataclass
class SecurityHeadersConfig:
    """Configuration for security headers.

    Attributes:
        enable_hsts: Enable HSTS header (only for HTTPS deployments)
        hsts_max_age: HSTS max-age in seconds (default: 1 year)
        hsts_include_subdomains: Include subdomains in HSTS
        frame_options: X-Frame-Options value (DENY or SAMEORIGIN)
        csp_directives: Content-Security-Policy directive overrides
        referrer_policy: Referrer-Policy header value
        permissions_policy: Permissions-Policy directives
        cache_authenticated: Add no-store for authenticated responses
    """

    enable_hsts: bool = True
    hsts_max_age: int = 31536000  # 1 year
    hsts_include_subdomains: bool = True
    frame_options: str = "DENY"
    csp_directives: dict[str, str] = field(default_factory=dict)
    referrer_policy: str = "strict-origin-when-cross-origin"
    permissions_policy: str = (
        "camera=(), microphone=(), geolocation=(), payment=()"
    )
    cache_authenticated: bool = True


def build_csp_header(directives: dict[str, str]) -> str:
    """Build a CSP header string from directive dictionary.

    Args:
        directives: Mapping of directive names to values

    Returns:
        Formatted CSP header string
    """
    merged = {**_DEFAULT_CSP_DIRECTIVES, **directives}
    return "; ".join(f"{key} {value}" for key, value in merged.items())


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Middleware that adds security headers to all HTTP responses.

    Designed for API services (FastAPI). Applies defense-in-depth headers
    even when the service primarily returns JSON, because:
    - Browsers may still interpret error pages as HTML
    - Defense-in-depth protects against misconfiguration
    - Security scanners flag missing headers

    Example:
        ```python
        app.add_middleware(SecurityHeadersMiddleware)
        ```
    """

    def __init__(
        self,
        app,
        config: Optional[SecurityHeadersConfig] = None,
        *,
        csp_directives: Optional[dict[str, str]] = None,
        enable_hsts: bool = True,
    ) -> None:
        """Initialize the middleware.

        Args:
            app: The ASGI application
            config: Full configuration object (takes precedence)
            csp_directives: Shorthand for custom CSP directives
            enable_hsts: Shorthand for enabling/disabling HSTS
        """
        super().__init__(app)

        if config is not None:
            self._config = config
        else:
            self._config = SecurityHeadersConfig(
                csp_directives=csp_directives or {},
                enable_hsts=enable_hsts,
            )

        # Pre-build the CSP header for performance
        self._csp_value = build_csp_header(self._config.csp_directives)

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        response = await call_next(request)

        # --- Core security headers ---

        # Prevent MIME-type sniffing (e.g., treating JSON as HTML)
        response.headers["X-Content-Type-Options"] = "nosniff"

        # Prevent embedding in frames (clickjacking protection)
        response.headers["X-Frame-Options"] = self._config.frame_options

        # Legacy XSS filter (for older browsers)
        response.headers["X-XSS-Protection"] = "1; mode=block"

        # Content Security Policy
        response.headers["Content-Security-Policy"] = self._csp_value

        # Referrer Policy
        response.headers["Referrer-Policy"] = self._config.referrer_policy

        # Permissions Policy (restrict browser features)
        response.headers["Permissions-Policy"] = self._config.permissions_policy

        # --- Conditional headers ---

        # HSTS (only meaningful over HTTPS)
        if self._config.enable_hsts:
            hsts_value = f"max-age={self._config.hsts_max_age}"
            if self._config.hsts_include_subdomains:
                hsts_value += "; includeSubDomains"
            response.headers["Strict-Transport-Security"] = hsts_value

        # Prevent caching of authenticated responses
        if self._config.cache_authenticated:
            auth_header = request.headers.get("authorization")
            if auth_header:
                response.headers["Cache-Control"] = (
                    "no-store, no-cache, must-revalidate, private"
                )

        return response
