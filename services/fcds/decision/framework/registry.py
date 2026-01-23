"""
Policy Registry for Decision Framework.

Provides:
- Registration mechanism for policy backends
- Configuration-driven policy instantiation
- Automatic fallback to mock when dependencies unavailable
"""

import logging
from typing import Any, Callable, Dict, Optional, Type

from .base import DecisionPolicy, PolicyConfig, PolicyType

logger = logging.getLogger(__name__)


class PolicyRegistry:
    """
    Registry for swappable decision policy implementations.

    Usage:
        # Register a new backend
        PolicyRegistry.register("my-policy", MyPolicyClass)

        # Get a policy instance
        policy = PolicyRegistry.get("rule-based", config={"num_agents": 4})

        # List available backends
        backends = PolicyRegistry.list_backends()
    """

    _backends: Dict[str, Type[DecisionPolicy]] = {}
    _factories: Dict[str, Callable[..., DecisionPolicy]] = {}

    @classmethod
    def register(
        cls,
        name: str,
        policy_class: Optional[Type[DecisionPolicy]] = None,
        factory: Optional[Callable[..., DecisionPolicy]] = None,
    ) -> None:
        """
        Register a policy backend.

        Args:
            name: Unique backend identifier
            policy_class: Class implementing DecisionPolicy
            factory: Optional factory function for complex instantiation
        """
        if policy_class is not None:
            cls._backends[name] = policy_class
            logger.info(f"Registered policy backend: {name}")
        if factory is not None:
            cls._factories[name] = factory
            logger.info(f"Registered policy factory: {name}")

    @classmethod
    def get(
        cls,
        name: str,
        config: Optional[Dict[str, Any]] = None,
        fallback_to_mock: bool = True,
    ) -> DecisionPolicy:
        """
        Get a policy instance by backend name.

        Args:
            name: Backend identifier
            config: Configuration dict passed to constructor
            fallback_to_mock: If True, return mock on failure

        Returns:
            Policy instance implementing DecisionPolicy
        """
        config = config or {}

        # Try factory first
        if name in cls._factories:
            try:
                return cls._factories[name](**config)
            except Exception as e:
                logger.warning(f"Factory for {name} failed: {e}")
                if fallback_to_mock:
                    return cls._get_mock(config)
                raise

        # Try class instantiation
        if name in cls._backends:
            try:
                policy_config = PolicyConfig(**config) if config else PolicyConfig()
                return cls._backends[name](config=policy_config)
            except Exception as e:
                logger.warning(f"Backend {name} initialization failed: {e}")
                if fallback_to_mock:
                    return cls._get_mock(config)
                raise

        # Backend not found
        if fallback_to_mock:
            logger.warning(f"Backend '{name}' not found, using mock")
            return cls._get_mock(config)

        raise ValueError(
            f"Backend '{name}' not registered. "
            f"Available: {cls.list_backends()}"
        )

    @classmethod
    def _get_mock(cls, config: Dict[str, Any]) -> DecisionPolicy:
        """Get mock implementation as fallback."""
        if "mock" in cls._factories:
            return cls._factories["mock"](**config)
        if "mock" in cls._backends:
            policy_config = PolicyConfig(**config) if config else PolicyConfig()
            return cls._backends["mock"](config=policy_config)

        # Create inline mock
        return MockPolicy(PolicyConfig(**config) if config else PolicyConfig())

    @classmethod
    def list_backends(cls) -> list[str]:
        """List all registered backend names."""
        return list(set(cls._backends.keys()) | set(cls._factories.keys()))

    @classmethod
    def is_registered(cls, name: str) -> bool:
        """Check if a backend is registered."""
        return name in cls._backends or name in cls._factories

    @classmethod
    def clear(cls) -> None:
        """Clear all registered backends (for testing)."""
        cls._backends.clear()
        cls._factories.clear()


# =============================================================================
# Mock Policy Implementation
# =============================================================================

class MockPolicy(DecisionPolicy):
    """
    Mock policy for testing and fallback.

    Generates random actions within valid bounds.
    """

    def __init__(self, config: Optional[PolicyConfig] = None):
        self._config = config or PolicyConfig()

    @property
    def name(self) -> str:
        return "mock-policy"

    @property
    def policy_type(self) -> PolicyType:
        return PolicyType.MOCK

    @property
    def requires_training(self) -> bool:
        return False

    @property
    def is_mock(self) -> bool:
        return True

    def select_actions(self, observations, deterministic=False, **kwargs):
        import numpy as np

        from .base import ActionResult

        actions = []
        for i, obs in enumerate(observations):
            # Generate mock action
            action = {
                "agent_id": i,
                "operation_type": np.random.choice([
                    "OPEN_BREAKER", "CLOSE_BREAKER", "TRANSFER_LOAD", "NO_OP"
                ]),
                "target_element": f"Element_{np.random.randint(1, 20)}",
                "parameters": {},
            }
            actions.append(action)

        return ActionResult(
            actions=actions,
            metadata={"policy": "mock", "deterministic": deterministic},
        )

    def update(self, trajectories):
        from .base import TrainingMetrics
        return TrainingMetrics()  # No-op


# =============================================================================
# Convenience function
# =============================================================================

def get_policy(
    backend: str = "mock",
    config: Optional[Dict[str, Any]] = None,
    fallback_to_mock: bool = True,
) -> DecisionPolicy:
    """
    Get a decision policy by backend name.

    Args:
        backend: Backend identifier (e.g., "mock", "rule-based", "ppo")
        config: Configuration dict
        fallback_to_mock: If True, return mock on failure

    Returns:
        Policy implementing DecisionPolicy
    """
    return PolicyRegistry.get(backend, config, fallback_to_mock)


# =============================================================================
# Auto-registration of known backends
# =============================================================================

def _register_default_backends():
    """Register default backends on module import."""

    # Register mock
    PolicyRegistry.register("mock", MockPolicy)

    # Try to register rule-based policy
    try:
        from ..policies.rule_based import RuleBasedPolicy
        PolicyRegistry.register(
            "rule-based",
            factory=lambda **config: RuleBasedPolicy(
                config=PolicyConfig(**config) if config else None
            ),
        )
        logger.info("Registered rule-based policy backend")
    except ImportError as e:
        logger.debug(f"Rule-based policy not available: {e}")

    # Try to register SB3 policies if available
    try:
        import stable_baselines3
        logger.info("Stable-Baselines3 available for policy backends")
        # Would register PPO, etc. here
    except ImportError:
        logger.debug("Stable-Baselines3 not available")


# Run auto-registration
_register_default_backends()
