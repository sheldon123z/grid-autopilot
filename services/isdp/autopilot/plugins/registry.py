"""Plugin registry for skill management.

This module implements the SkillPluginRegistry for registering,
discovering, and managing skill plugins.
"""

import logging
from typing import Any, Optional

from .base import SkillContext, SkillPlugin, SkillResult, SkillStatus

logger = logging.getLogger(__name__)


class SkillPluginRegistry:
    """Registry for managing skill plugins.

    Provides central management for skill plugin registration,
    discovery, configuration, and invocation.

    Attributes:
        plugins: Dictionary of registered plugins.
    """

    def __init__(self) -> None:
        """Initialize the plugin registry."""
        self._plugins: dict[str, SkillPlugin] = {}

    def register(self, plugin: SkillPlugin) -> None:
        """Register a skill plugin.

        Args:
            plugin: Plugin instance to register.

        Raises:
            ValueError: If plugin with same name already registered.
        """
        if plugin.name in self._plugins:
            raise ValueError(f"Plugin '{plugin.name}' is already registered")
        self._plugins[plugin.name] = plugin
        logger.info(f"Registered skill plugin: {plugin.name} v{plugin.version}")

    def unregister(self, name: str) -> bool:
        """Unregister a skill plugin.

        Args:
            name: Name of plugin to unregister.

        Returns:
            True if unregistered, False if not found.
        """
        if name in self._plugins:
            del self._plugins[name]
            logger.info(f"Unregistered skill plugin: {name}")
            return True
        return False

    def get(self, name: str) -> Optional[SkillPlugin]:
        """Get a plugin by name.

        Args:
            name: Plugin name.

        Returns:
            Plugin instance if found, None otherwise.
        """
        return self._plugins.get(name)

    def list_plugins(self) -> list[str]:
        """List all registered plugin names.

        Returns:
            List of plugin names.
        """
        return list(self._plugins.keys())

    def get_all_info(self) -> list[dict[str, Any]]:
        """Get info for all registered plugins.

        Returns:
            List of plugin information dictionaries.
        """
        return [plugin.get_info() for plugin in self._plugins.values()]

    def get_enabled_plugins(self) -> list[SkillPlugin]:
        """Get all enabled plugins.

        Returns:
            List of enabled plugin instances.
        """
        return [
            plugin
            for plugin in self._plugins.values()
            if plugin.get_config().enabled
        ]

    def configure_plugin(self, name: str, config: dict[str, Any]) -> bool:
        """Configure a plugin.

        Args:
            name: Plugin name.
            config: Configuration dictionary.

        Returns:
            True if configured, False if plugin not found.
        """
        plugin = self._plugins.get(name)
        if plugin:
            plugin.configure(config)
            logger.info(f"Configured plugin: {name}")
            return True
        return False

    def configure_all(self, configs: dict[str, dict[str, Any]]) -> None:
        """Configure multiple plugins at once.

        Args:
            configs: Dictionary mapping plugin names to configurations.
        """
        for name, config in configs.items():
            self.configure_plugin(name, config)

    async def execute(
        self,
        name: str,
        context: SkillContext,
    ) -> SkillResult:
        """Execute a skill plugin.

        Args:
            name: Plugin name.
            context: Execution context.

        Returns:
            SkillResult from execution.
        """
        plugin = self._plugins.get(name)
        if not plugin:
            return SkillResult(
                status=SkillStatus.FAILURE,
                error=f"Plugin not found: {name}",
            )

        if not plugin.get_config().enabled:
            return SkillResult(
                status=SkillStatus.FAILURE,
                error=f"Plugin is disabled: {name}",
            )

        # Validate input
        validation_error = plugin.validate_input(context)
        if validation_error:
            return SkillResult(
                status=SkillStatus.FAILURE,
                error=f"Validation failed: {validation_error}",
            )

        logger.info(f"Executing plugin: {name}")
        return await plugin(context)

    async def execute_chain(
        self,
        names: list[str],
        context: SkillContext,
        stop_on_failure: bool = True,
    ) -> list[SkillResult]:
        """Execute multiple plugins in sequence.

        Args:
            names: List of plugin names to execute.
            context: Execution context.
            stop_on_failure: Whether to stop on first failure.

        Returns:
            List of SkillResults from each execution.
        """
        results = []
        accumulated_data = dict(context.input_data)

        for name in names:
            # Update context with accumulated data
            ctx = SkillContext(
                session_id=context.session_id,
                task_id=context.task_id,
                user_id=context.user_id,
                input_data=accumulated_data,
                config=context.config,
                memory=context.memory,
                metadata=context.metadata,
            )

            result = await self.execute(name, ctx)
            results.append(result)

            # Accumulate successful results
            if result.is_success:
                accumulated_data.update(result.data)
            elif stop_on_failure:
                logger.warning(f"Plugin chain stopped at {name}: {result.error}")
                break

        return results

    def discover_plugins(self, package_path: str) -> list[str]:
        """Discover and register plugins from a package.

        This is a placeholder for dynamic plugin discovery.
        In production, this would scan a directory for plugin modules.

        Args:
            package_path: Path to plugin package.

        Returns:
            List of discovered plugin names.
        """
        # Placeholder - would implement dynamic discovery
        logger.info(f"Plugin discovery from {package_path} not implemented")
        return []


# Global registry instance
_default_registry: Optional[SkillPluginRegistry] = None


def get_default_registry() -> SkillPluginRegistry:
    """Get the default plugin registry.

    Creates a new registry if one doesn't exist.

    Returns:
        Default SkillPluginRegistry instance.
    """
    global _default_registry
    if _default_registry is None:
        _default_registry = SkillPluginRegistry()
    return _default_registry


def register_default_plugins(registry: Optional[SkillPluginRegistry] = None) -> None:
    """Register the default set of plugins.

    Args:
        registry: Registry to populate. Uses default if not provided.
    """
    from .cruise import CruiseOrchestrationSkill
    from .diagnosis import DiagnosisSkill
    from .disposal import DisposalSkill
    from .knowledge import KnowledgeSkill
    from .review import ReviewSkill

    reg = registry or get_default_registry()

    plugins = [
        CruiseOrchestrationSkill(),
        DiagnosisSkill(),
        DisposalSkill(),
        KnowledgeSkill(),
        ReviewSkill(),
    ]

    for plugin in plugins:
        try:
            reg.register(plugin)
        except ValueError:
            # Already registered
            pass
