"""
Security Module

Provides security, permission, audit, reliability, and encryption features
for the Grid Autopilot system.

Features:
- Permissions and RBAC (autopilot)
- Audit logging (autopilot)
- Fallback strategies (autopilot)
- Risk control (autopilot)
- Symmetric encryption (AES-256-GCM)
- Field-level encryption for Pydantic models
- Secret management (environment, files, cloud KMS)
- Secure logging with automatic data masking
- Security headers middleware (CSP, HSTS, X-Frame-Options)
"""

from .audit import AuditAction, AuditLog, AuditLogger
# Encryption and secret management
from .encryption import (DecryptionError, EncryptionConfig, EncryptionError,
                         EncryptionManager, KeyManagementError, decrypt,
                         encrypt, get_encryption_manager, init_encryption)
from .fallback import FallbackHandler, FallbackStrategy, ToolHealthChecker
from .field_encryption import (EncryptedField, EncryptedModelMixin,
                               EncryptedStr, SecureLogger, encrypt_fields,
                               mask_sensitive_data)
from .headers import (SecurityHeadersConfig, SecurityHeadersMiddleware,
                      build_csp_header)
from .input_validation import (sanitize_content_disposition_filename,
                               sanitize_filename, strip_html_tags,
                               validate_enum_value, validate_storage_path,
                               validate_string_input, validate_uuid_format)
from .permissions import (Permission, PermissionChecker, Role,
                          require_permission)
from .rate_limiter import (RateLimitConfig, RateLimiter, RateLimitMiddleware,
                           get_rate_limiter, init_rate_limiter, rate_limit)
from .risk import RiskController, RiskLevel, RiskOperation
from .secret_manager import (InsecureDefaultError, SecretManager,
                             SecretNotFoundError, get_secret,
                             get_secret_manager, init_secret_manager,
                             require_secret)

__all__ = [
    # Permissions
    "Permission",
    "Role",
    "PermissionChecker",
    "require_permission",
    # Audit
    "AuditAction",
    "AuditLog",
    "AuditLogger",
    # Fallback
    "FallbackStrategy",
    "FallbackHandler",
    "ToolHealthChecker",
    # Risk
    "RiskLevel",
    "RiskOperation",
    "RiskController",
    # Encryption
    "EncryptionManager",
    "EncryptionConfig",
    "EncryptionError",
    "DecryptionError",
    "KeyManagementError",
    "get_encryption_manager",
    "init_encryption",
    "encrypt",
    "decrypt",
    # Field Encryption
    "EncryptedStr",
    "EncryptedField",
    "EncryptedModelMixin",
    "encrypt_fields",
    "mask_sensitive_data",
    "SecureLogger",
    # Rate Limiting
    "RateLimiter",
    "RateLimitConfig",
    "RateLimitMiddleware",
    "get_rate_limiter",
    "init_rate_limiter",
    "rate_limit",
    # Input Validation
    "sanitize_filename",
    "sanitize_content_disposition_filename",
    "validate_storage_path",
    "validate_string_input",
    "validate_uuid_format",
    "validate_enum_value",
    "strip_html_tags",
    # Security Headers
    "SecurityHeadersMiddleware",
    "SecurityHeadersConfig",
    "build_csp_header",
    # Secret Management
    "SecretManager",
    "SecretNotFoundError",
    "InsecureDefaultError",
    "get_secret_manager",
    "init_secret_manager",
    "get_secret",
    "require_secret",
]
