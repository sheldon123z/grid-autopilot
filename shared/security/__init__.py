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
"""

from .permissions import (
    Permission,
    Role,
    PermissionChecker,
    require_permission,
)
from .audit import (
    AuditAction,
    AuditLog,
    AuditLogger,
)
from .fallback import (
    FallbackStrategy,
    FallbackHandler,
    ToolHealthChecker,
)
from .risk import (
    RiskLevel,
    RiskOperation,
    RiskController,
)

# Encryption and secret management
from .encryption import (
    EncryptionManager,
    EncryptionConfig,
    EncryptionError,
    DecryptionError,
    KeyManagementError,
    get_encryption_manager,
    init_encryption,
    encrypt,
    decrypt,
)

from .field_encryption import (
    EncryptedStr,
    EncryptedField,
    EncryptedModelMixin,
    encrypt_fields,
    mask_sensitive_data,
    SecureLogger,
)

from .secret_manager import (
    SecretManager,
    SecretNotFoundError,
    get_secret_manager,
    init_secret_manager,
    get_secret,
    require_secret,
)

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
    # Secret Management
    "SecretManager",
    "SecretNotFoundError",
    "get_secret_manager",
    "init_secret_manager",
    "get_secret",
    "require_secret",
]
