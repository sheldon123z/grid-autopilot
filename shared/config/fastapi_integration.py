"""
FastAPI integration for configuration hot reload.

Provides utilities to integrate hot reload into FastAPI applications.
"""

import logging
from typing import Dict, Any, Callable, Optional
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from .hot_reload import get_config_manager, ConfigChangeEvent

logger = logging.getLogger(__name__)


class FastAPIConfigIntegration:
    """
    FastAPI integration for configuration hot reload.

    Example:
        ```python
        from fastapi import FastAPI
        from shared.config.fastapi_integration import FastAPIConfigIntegration

        app = FastAPI()
        config_integration = FastAPIConfigIntegration(app)

        # Load config with hot reload
        config = config_integration.load_config("config.yaml")

        # Add validation
        def validate_config(config: dict) -> bool:
            return "port" in config and isinstance(config["port"], int)

        config_integration.add_validator("config", validate_config)

        # Define reload handler
        def on_config_reload(event):
            print(f"Config changed: {event.changed_keys}")
            # Update application state

        config_integration.subscribe(on_config_reload)

        # Start watching (automatic on startup)
        # config_integration.start_watching()

        @app.get("/config")
        def get_current_config():
            return config_integration.get_config("config")
        ```
    """

    def __init__(
        self,
        app: FastAPI,
        config_manager: Optional[Any] = None,
        auto_watch: bool = True
    ):
        """
        Initialize FastAPI config integration.

        Args:
            app: FastAPI application instance
            config_manager: ConfigManager instance (default: global instance)
            auto_watch: Automatically start watching on app startup
        """
        self.app = app
        self.config_manager = config_manager or get_config_manager()
        self.auto_watch = auto_watch

        # Register startup/shutdown handlers
        self._register_lifespan()

        # Add config reload endpoint
        self._add_reload_endpoint()

    def load_config(
        self,
        config_path: str,
        config_name: Optional[str] = None,
        watch: bool = True
    ) -> Dict[str, Any]:
        """
        Load configuration file.

        Args:
            config_path: Path to config file
            config_name: Name for config
            watch: Watch for changes

        Returns:
            Configuration dictionary
        """
        return self.config_manager.load_config(config_path, config_name, watch)

    def get_config(self, config_name: str) -> Dict[str, Any]:
        """
        Get current configuration.

        Args:
            config_name: Name of configuration

        Returns:
            Configuration dictionary
        """
        return self.config_manager.get_config(config_name)

    def subscribe(self, callback: Callable[[ConfigChangeEvent], None]):
        """
        Subscribe to configuration changes.

        Args:
            callback: Function to call on config change
        """
        self.config_manager.subscribe(callback)

    def add_validator(
        self,
        config_name: str,
        validator: Callable[[Dict[str, Any]], bool]
    ):
        """
        Add configuration validator.

        Args:
            config_name: Name of configuration
            validator: Validation function
        """
        self.config_manager.add_validator(config_name, validator)

    def start_watching(self):
        """Start watching configuration files."""
        self.config_manager.start_watching()

    def stop_watching(self):
        """Stop watching configuration files."""
        self.config_manager.stop_watching()

    def _register_lifespan(self):
        """Register startup/shutdown handlers."""

        @asynccontextmanager
        async def lifespan(app: FastAPI):
            # Startup
            logger.info("Starting configuration hot reload...")
            if self.auto_watch:
                self.config_manager.start_watching()
            yield
            # Shutdown
            logger.info("Stopping configuration hot reload...")
            self.config_manager.stop_watching()

        # Set lifespan context manager
        self.app.router.lifespan_context = lifespan

    def _add_reload_endpoint(self):
        """Add config reload endpoint to app."""

        @self.app.post("/api/admin/config/reload")
        async def reload_config(request: Request):
            """
            Manually trigger configuration reload.

            Request body (optional):
            ```json
            {
                "config_name": "service_config"
            }
            ```

            Returns status of reload operation.
            """
            try:
                body = await request.json()
                config_name = body.get("config_name")
            except Exception:
                config_name = None

            if config_name:
                # Reload specific config
                success = self.config_manager.reload_config(config_name)
                if success:
                    return JSONResponse({
                        "status": "success",
                        "message": f"Configuration '{config_name}' reloaded",
                        "config": self.config_manager.get_config(config_name)
                    })
                else:
                    return JSONResponse(
                        status_code=500,
                        content={
                            "status": "error",
                            "message": f"Failed to reload configuration '{config_name}'"
                        }
                    )
            else:
                # Reload all configs
                configs = list(self.config_manager._configs.keys())
                results = {}
                for name in configs:
                    results[name] = self.config_manager.reload_config(name)

                success_count = sum(results.values())
                return JSONResponse({
                    "status": "success" if success_count == len(configs) else "partial",
                    "message": f"Reloaded {success_count}/{len(configs)} configurations",
                    "results": results
                })

        @self.app.get("/api/admin/config/{config_name}")
        async def get_config_endpoint(config_name: str):
            """
            Get current configuration.

            Returns:
                Current configuration for specified name
            """
            try:
                config = self.config_manager.get_config(config_name)
                return JSONResponse({
                    "status": "success",
                    "config_name": config_name,
                    "config": config
                })
            except KeyError:
                return JSONResponse(
                    status_code=404,
                    content={
                        "status": "error",
                        "message": f"Configuration '{config_name}' not found"
                    }
                )

        @self.app.get("/api/admin/config")
        async def list_configs():
            """
            List all loaded configurations.

            Returns:
                List of configuration names
            """
            config_names = list(self.config_manager._configs.keys())
            watched_files = {
                name: path
                for path, name in self.config_manager._watched_files.items()
            }

            return JSONResponse({
                "status": "success",
                "configs": config_names,
                "watched_files": watched_files,
                "watching": self.config_manager._watching
            })


def create_app_with_hot_reload(
    config_path: str,
    config_name: str = "service_config",
    validator: Optional[Callable[[Dict[str, Any]], bool]] = None,
    on_reload: Optional[Callable[[ConfigChangeEvent], None]] = None,
    **fastapi_kwargs
) -> tuple[FastAPI, FastAPIConfigIntegration, Dict[str, Any]]:
    """
    Create FastAPI app with configuration hot reload enabled.

    Convenience function for quick setup.

    Args:
        config_path: Path to configuration file
        config_name: Name for configuration
        validator: Optional validation function
        on_reload: Optional reload callback
        **fastapi_kwargs: Additional FastAPI constructor arguments

    Returns:
        Tuple of (app, config_integration, initial_config)

    Example:
        ```python
        from shared.config.fastapi_integration import create_app_with_hot_reload

        def validate(config):
            return "port" in config

        def on_reload(event):
            print(f"Config reloaded: {event.changed_keys}")

        app, config_integration, config = create_app_with_hot_reload(
            "config.yaml",
            validator=validate,
            on_reload=on_reload,
            title="My Service",
            version="1.0.0"
        )

        @app.get("/")
        def root():
            return {"port": config_integration.get_config("service_config")["port"]}
        ```
    """
    # Create FastAPI app
    app = FastAPI(**fastapi_kwargs)

    # Create config integration
    config_integration = FastAPIConfigIntegration(app)

    # Load configuration
    config = config_integration.load_config(config_path, config_name)

    # Add validator if provided
    if validator:
        config_integration.add_validator(config_name, validator)

    # Subscribe to reload events if provided
    if on_reload:
        config_integration.subscribe(on_reload)

    logger.info(f"Created FastAPI app with hot reload enabled for '{config_name}'")

    return app, config_integration, config


# Example usage for services
def example_service_with_hot_reload():
    """
    Example service using configuration hot reload.

    This demonstrates best practices for integrating hot reload.
    """
    from fastapi import FastAPI
    import uvicorn

    # Define config validator
    def validate_config(config: Dict[str, Any]) -> bool:
        """Validate configuration has required fields."""
        required_fields = ["service_name", "port", "log_level"]
        return all(field in config for field in required_fields)

    # Define reload handler
    service_state = {"last_reload": None}

    def handle_config_reload(event: ConfigChangeEvent):
        """Handle configuration reload."""
        logger.info(f"Configuration reloaded at {event.timestamp}")
        logger.info(f"Changed keys: {', '.join(event.changed_keys)}")

        # Update service state based on changed config
        if "log_level" in event.changed_keys:
            new_level = event.new_config.get("log_level", "INFO")
            logging.getLogger().setLevel(new_level)
            logger.info(f"Log level changed to: {new_level}")

        service_state["last_reload"] = event.timestamp

    # Create app with hot reload
    app, config_integration, config = create_app_with_hot_reload(
        "config.yaml",
        config_name="service_config",
        validator=validate_config,
        on_reload=handle_config_reload,
        title="Example Service",
        version="1.0.0"
    )

    # Add service endpoints
    @app.get("/")
    def root():
        """Root endpoint."""
        current_config = config_integration.get_config("service_config")
        return {
            "service": current_config["service_name"],
            "status": "running",
            "last_config_reload": service_state["last_reload"].isoformat() if service_state["last_reload"] else None
        }

    @app.get("/health")
    def health():
        """Health check endpoint."""
        return {"status": "healthy"}

    # Run service
    if __name__ == "__main__":
        uvicorn.run(
            app,
            host="0.0.0.0",
            port=config["port"]
        )

    return app
