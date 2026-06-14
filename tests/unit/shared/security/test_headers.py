"""
Tests for security headers middleware.

Covers CSP generation, HSTS configuration, X-Frame-Options, cache control
for authenticated responses, and custom configuration overrides.
"""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from shared.security.headers import (_DEFAULT_CSP_DIRECTIVES,
                                     SecurityHeadersConfig,
                                     SecurityHeadersMiddleware,
                                     build_csp_header)

# ===========================================================================
# build_csp_header
# ===========================================================================


class TestBuildCspHeader:
    """Tests for build_csp_header utility."""

    def test_default_directives(self):
        csp = build_csp_header({})
        assert "default-src 'none'" in csp
        assert "frame-ancestors 'none'" in csp
        assert "base-uri 'self'" in csp
        assert "form-action 'self'" in csp

    def test_custom_directive_overrides_default(self):
        csp = build_csp_header({"default-src": "'self'"})
        assert "default-src 'self'" in csp
        assert "default-src 'none'" not in csp

    def test_custom_directive_adds_new(self):
        csp = build_csp_header({"script-src": "'self'"})
        assert "script-src 'self'" in csp
        # Default directives should still be present
        assert "default-src 'none'" in csp

    def test_multiple_custom_directives(self):
        csp = build_csp_header(
            {
                "script-src": "'self'",
                "style-src": "'self' 'unsafe-inline'",
            }
        )
        assert "script-src 'self'" in csp
        assert "style-src 'self' 'unsafe-inline'" in csp

    def test_directives_separated_by_semicolon(self):
        csp = build_csp_header({})
        parts = csp.split("; ")
        assert len(parts) == len(_DEFAULT_CSP_DIRECTIVES)


# ===========================================================================
# SecurityHeadersConfig
# ===========================================================================


class TestSecurityHeadersConfig:
    """Tests for SecurityHeadersConfig dataclass."""

    def test_defaults(self):
        cfg = SecurityHeadersConfig()
        assert cfg.enable_hsts is True
        assert cfg.hsts_max_age == 31536000
        assert cfg.hsts_include_subdomains is True
        assert cfg.frame_options == "DENY"
        assert cfg.referrer_policy == "strict-origin-when-cross-origin"
        assert cfg.cache_authenticated is True
        assert cfg.csp_directives == {}

    def test_custom_config(self):
        cfg = SecurityHeadersConfig(
            enable_hsts=False,
            frame_options="SAMEORIGIN",
            hsts_max_age=3600,
        )
        assert cfg.enable_hsts is False
        assert cfg.frame_options == "SAMEORIGIN"
        assert cfg.hsts_max_age == 3600


# ===========================================================================
# SecurityHeadersMiddleware
# ===========================================================================


def _create_app(
    config: SecurityHeadersConfig = None,
    csp_directives: dict = None,
    enable_hsts: bool = True,
) -> FastAPI:
    """Helper to create a test FastAPI app with the middleware."""
    app = FastAPI()

    kwargs = {}
    if config is not None:
        kwargs["config"] = config
    else:
        if csp_directives is not None:
            kwargs["csp_directives"] = csp_directives
        kwargs["enable_hsts"] = enable_hsts

    app.add_middleware(SecurityHeadersMiddleware, **kwargs)

    @app.get("/test")
    async def test_endpoint():
        return {"status": "ok"}

    return app


class TestSecurityHeadersMiddleware:
    """Tests for SecurityHeadersMiddleware response headers."""

    @pytest.fixture
    def client(self):
        app = _create_app()
        return TestClient(app)

    def test_x_content_type_options(self, client):
        resp = client.get("/test")
        assert resp.headers["X-Content-Type-Options"] == "nosniff"

    def test_x_frame_options_default(self, client):
        resp = client.get("/test")
        assert resp.headers["X-Frame-Options"] == "DENY"

    def test_x_xss_protection(self, client):
        resp = client.get("/test")
        assert resp.headers["X-XSS-Protection"] == "1; mode=block"

    def test_content_security_policy(self, client):
        resp = client.get("/test")
        csp = resp.headers["Content-Security-Policy"]
        assert "default-src 'none'" in csp
        assert "frame-ancestors 'none'" in csp

    def test_referrer_policy(self, client):
        resp = client.get("/test")
        assert resp.headers["Referrer-Policy"] == "strict-origin-when-cross-origin"

    def test_permissions_policy(self, client):
        resp = client.get("/test")
        pp = resp.headers["Permissions-Policy"]
        assert "camera=()" in pp
        assert "microphone=()" in pp
        assert "geolocation=()" in pp

    def test_hsts_enabled_by_default(self, client):
        resp = client.get("/test")
        hsts = resp.headers["Strict-Transport-Security"]
        assert "max-age=31536000" in hsts
        assert "includeSubDomains" in hsts

    def test_hsts_disabled(self):
        app = _create_app(enable_hsts=False)
        client = TestClient(app)
        resp = client.get("/test")
        assert "Strict-Transport-Security" not in resp.headers

    def test_cache_control_with_auth_header(self, client):
        resp = client.get("/test", headers={"Authorization": "Bearer token123"})
        assert resp.headers["Cache-Control"] == "no-store, no-cache, must-revalidate, private"

    def test_no_cache_control_without_auth(self, client):
        resp = client.get("/test")
        # Should not have the restrictive Cache-Control (may have other or none)
        cache = resp.headers.get("Cache-Control", "")
        assert "no-store" not in cache

    def test_response_body_unmodified(self, client):
        resp = client.get("/test")
        assert resp.status_code == 200
        assert resp.json() == {"status": "ok"}


class TestSecurityHeadersCustomConfig:
    """Tests for custom configuration overrides."""

    def test_custom_frame_options(self):
        cfg = SecurityHeadersConfig(frame_options="SAMEORIGIN")
        app = _create_app(config=cfg)
        client = TestClient(app)
        resp = client.get("/test")
        assert resp.headers["X-Frame-Options"] == "SAMEORIGIN"

    def test_custom_csp_directives(self):
        app = _create_app(csp_directives={"script-src": "'self'"})
        client = TestClient(app)
        resp = client.get("/test")
        csp = resp.headers["Content-Security-Policy"]
        assert "script-src 'self'" in csp
        # Default directives should merge
        assert "frame-ancestors 'none'" in csp

    def test_custom_hsts_max_age(self):
        cfg = SecurityHeadersConfig(hsts_max_age=3600, hsts_include_subdomains=False)
        app = _create_app(config=cfg)
        client = TestClient(app)
        resp = client.get("/test")
        hsts = resp.headers["Strict-Transport-Security"]
        assert "max-age=3600" in hsts
        assert "includeSubDomains" not in hsts

    def test_custom_referrer_policy(self):
        cfg = SecurityHeadersConfig(referrer_policy="no-referrer")
        app = _create_app(config=cfg)
        client = TestClient(app)
        resp = client.get("/test")
        assert resp.headers["Referrer-Policy"] == "no-referrer"

    def test_custom_permissions_policy(self):
        cfg = SecurityHeadersConfig(permissions_policy="camera=(self)")
        app = _create_app(config=cfg)
        client = TestClient(app)
        resp = client.get("/test")
        assert resp.headers["Permissions-Policy"] == "camera=(self)"

    def test_cache_authenticated_disabled(self):
        cfg = SecurityHeadersConfig(cache_authenticated=False)
        app = _create_app(config=cfg)
        client = TestClient(app)
        resp = client.get("/test", headers={"Authorization": "Bearer token123"})
        cache = resp.headers.get("Cache-Control", "")
        assert "no-store" not in cache

    def test_config_takes_precedence_over_kwargs(self):
        """When config is provided, kwargs like enable_hsts are ignored."""
        cfg = SecurityHeadersConfig(enable_hsts=False)
        app = _create_app(config=cfg)
        client = TestClient(app)
        resp = client.get("/test")
        assert "Strict-Transport-Security" not in resp.headers


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
