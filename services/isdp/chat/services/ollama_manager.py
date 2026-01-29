"""
Ollama Manager Service.

Provides automatic Ollama server management including:
- Health checking
- Auto-starting Ollama service
- Model availability checking and pulling
- Graceful startup with retry logic
"""

import asyncio
import logging
import os
import platform
import shutil
import subprocess
from dataclasses import dataclass
from enum import Enum
from typing import Optional

import httpx

logger = logging.getLogger(__name__)


class OllamaStatus(str, Enum):
    """Ollama service status."""
    RUNNING = "running"
    STARTING = "starting"
    STOPPED = "stopped"
    ERROR = "error"
    NOT_INSTALLED = "not_installed"


class ModelStatus(str, Enum):
    """Model availability status."""
    READY = "ready"
    PULLING = "pulling"
    NOT_FOUND = "not_found"
    ERROR = "error"


@dataclass
class OllamaState:
    """Current state of Ollama service."""
    service_status: OllamaStatus
    model_status: ModelStatus
    current_model: Optional[str] = None
    installed_models: list[str] = None
    running_models: list[str] = None
    message: Optional[str] = None
    progress: Optional[float] = None  # For model pulling progress

    def __post_init__(self):
        if self.installed_models is None:
            self.installed_models = []
        if self.running_models is None:
            self.running_models = []

    def to_dict(self) -> dict:
        return {
            "service_status": self.service_status.value,
            "model_status": self.model_status.value,
            "current_model": self.current_model,
            "installed_models": self.installed_models,
            "running_models": self.running_models,
            "message": self.message,
            "progress": self.progress,
        }


class OllamaManager:
    """
    Manages Ollama service lifecycle and model availability.

    Features:
    - Check if Ollama is installed and running
    - Start Ollama service automatically
    - Pull models if not available
    - Health monitoring with retry logic
    """

    def __init__(
        self,
        base_url: str = "http://localhost:11434",
        default_model: str = "gpt-oss",
        startup_timeout: float = 30.0,
        pull_timeout: float = 600.0,  # 10 minutes for large models
    ):
        self.base_url = base_url
        self.default_model = default_model
        self.startup_timeout = startup_timeout
        self.pull_timeout = pull_timeout
        self._ollama_process: Optional[subprocess.Popen] = None
        self._is_starting = False
        self._pull_progress: dict[str, float] = {}

    async def get_status(self) -> OllamaState:
        """Get current Ollama service and model status."""
        # Check if Ollama is installed
        if not self._is_ollama_installed():
            return OllamaState(
                service_status=OllamaStatus.NOT_INSTALLED,
                model_status=ModelStatus.NOT_FOUND,
                message="Ollama is not installed. Please install from https://ollama.ai",
            )

        # Check if service is running
        is_running = await self._is_service_running()

        if not is_running:
            if self._is_starting:
                return OllamaState(
                    service_status=OllamaStatus.STARTING,
                    model_status=ModelStatus.NOT_FOUND,
                    message="Ollama service is starting...",
                )
            return OllamaState(
                service_status=OllamaStatus.STOPPED,
                model_status=ModelStatus.NOT_FOUND,
                message="Ollama service is not running",
            )

        # Get installed and running models
        installed_models, running_models = await self._get_models_info()

        # Check if default model is available
        model_status = ModelStatus.NOT_FOUND
        if self.default_model in installed_models:
            model_status = ModelStatus.READY
        elif self.default_model in self._pull_progress:
            model_status = ModelStatus.PULLING

        return OllamaState(
            service_status=OllamaStatus.RUNNING,
            model_status=model_status,
            current_model=self.default_model,
            installed_models=installed_models,
            running_models=running_models,
            progress=self._pull_progress.get(self.default_model),
        )

    async def ensure_ready(self, model: Optional[str] = None) -> OllamaState:
        """
        Ensure Ollama is running and model is available.

        This method will:
        1. Start Ollama if not running
        2. Pull the model if not available
        3. Wait for everything to be ready

        Args:
            model: Model to ensure availability for. Uses default_model if not specified.

        Returns:
            OllamaState with current status
        """
        target_model = model or self.default_model

        # Step 1: Check installation
        if not self._is_ollama_installed():
            return OllamaState(
                service_status=OllamaStatus.NOT_INSTALLED,
                model_status=ModelStatus.NOT_FOUND,
                message="Ollama is not installed. Please install from https://ollama.ai",
            )

        # Step 2: Start service if not running
        is_running = await self._is_service_running()
        if not is_running:
            logger.info("Ollama not running, attempting to start...")
            started = await self._start_service()
            if not started:
                return OllamaState(
                    service_status=OllamaStatus.ERROR,
                    model_status=ModelStatus.NOT_FOUND,
                    message="Failed to start Ollama service",
                )

        # Step 3: Check if model is available
        installed_models, running_models = await self._get_models_info()

        # Normalize model name for comparison (handle :latest suffix)
        target_normalized = self._normalize_model_name(target_model)
        model_available = any(
            self._normalize_model_name(m) == target_normalized
            for m in installed_models
        )

        if not model_available:
            logger.info(f"Model {target_model} not found, pulling...")
            pulled = await self._pull_model(target_model)
            if not pulled:
                return OllamaState(
                    service_status=OllamaStatus.RUNNING,
                    model_status=ModelStatus.ERROR,
                    current_model=target_model,
                    installed_models=installed_models,
                    running_models=running_models,
                    message=f"Failed to pull model {target_model}",
                )
            # Refresh model list
            installed_models, running_models = await self._get_models_info()

        return OllamaState(
            service_status=OllamaStatus.RUNNING,
            model_status=ModelStatus.READY,
            current_model=target_model,
            installed_models=installed_models,
            running_models=running_models,
            message="Ollama is ready",
        )

    def _is_ollama_installed(self) -> bool:
        """Check if Ollama is installed on the system."""
        ollama_path = shutil.which("ollama")
        if ollama_path:
            return True

        # Check common installation paths
        common_paths = []
        system = platform.system()

        if system == "Linux":
            common_paths = [
                "/usr/local/bin/ollama",
                "/usr/bin/ollama",
                os.path.expanduser("~/.local/bin/ollama"),
            ]
        elif system == "Darwin":  # macOS
            common_paths = [
                "/usr/local/bin/ollama",
                "/opt/homebrew/bin/ollama",
            ]
        elif system == "Windows":
            common_paths = [
                os.path.expandvars(r"%LOCALAPPDATA%\Programs\Ollama\ollama.exe"),
                os.path.expandvars(r"%PROGRAMFILES%\Ollama\ollama.exe"),
            ]

        for path in common_paths:
            if os.path.isfile(path):
                return True

        return False

    async def _is_service_running(self) -> bool:
        """Check if Ollama service is responding."""
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(f"{self.base_url}/api/tags")
                return response.status_code == 200
        except Exception:
            return False

    async def _get_models_info(self) -> tuple[list[str], list[str]]:
        """Get lists of installed and running models."""
        installed = []
        running = []

        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                # Get installed models
                response = await client.get(f"{self.base_url}/api/tags")
                if response.status_code == 200:
                    data = response.json()
                    installed = [m.get("name", "") for m in data.get("models", [])]

                # Get running models
                try:
                    ps_response = await client.get(f"{self.base_url}/api/ps")
                    if ps_response.status_code == 200:
                        running = [
                            m.get("name", "")
                            for m in ps_response.json().get("models", [])
                        ]
                except Exception:
                    pass
        except Exception as e:
            logger.warning(f"Failed to get models info: {e}")

        return installed, running

    async def _start_service(self) -> bool:
        """Start Ollama service."""
        if self._is_starting:
            # Wait for existing startup
            return await self._wait_for_startup()

        self._is_starting = True
        try:
            # Start ollama serve in background
            system = platform.system()

            if system == "Windows":
                # On Windows, use CREATE_NEW_PROCESS_GROUP
                self._ollama_process = subprocess.Popen(
                    ["ollama", "serve"],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    creationflags=subprocess.CREATE_NEW_PROCESS_GROUP,
                )
            else:
                # On Unix, start as daemon
                self._ollama_process = subprocess.Popen(
                    ["ollama", "serve"],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    start_new_session=True,
                )

            logger.info("Started Ollama service process")

            # Wait for service to be ready
            return await self._wait_for_startup()

        except Exception as e:
            logger.error(f"Failed to start Ollama service: {e}")
            return False
        finally:
            self._is_starting = False

    async def _wait_for_startup(self) -> bool:
        """Wait for Ollama service to become ready."""
        start_time = asyncio.get_event_loop().time()

        while asyncio.get_event_loop().time() - start_time < self.startup_timeout:
            if await self._is_service_running():
                logger.info("Ollama service is now ready")
                return True
            await asyncio.sleep(0.5)

        logger.warning("Timeout waiting for Ollama service to start")
        return False

    async def _pull_model(self, model: str) -> bool:
        """Pull a model from Ollama registry."""
        try:
            self._pull_progress[model] = 0.0

            async with httpx.AsyncClient(timeout=self.pull_timeout) as client:
                async with client.stream(
                    "POST",
                    f"{self.base_url}/api/pull",
                    json={"name": model, "stream": True},
                ) as response:
                    if response.status_code != 200:
                        logger.error(f"Failed to pull model: {response.status_code}")
                        return False

                    async for line in response.aiter_lines():
                        if not line:
                            continue
                        try:
                            import json
                            data = json.loads(line)

                            # Update progress
                            if "total" in data and "completed" in data:
                                total = data["total"]
                                completed = data["completed"]
                                if total > 0:
                                    self._pull_progress[model] = completed / total

                            # Check for completion
                            if data.get("status") == "success":
                                logger.info(f"Successfully pulled model {model}")
                                self._pull_progress.pop(model, None)
                                return True

                            # Check for error
                            if "error" in data:
                                logger.error(f"Error pulling model: {data['error']}")
                                self._pull_progress.pop(model, None)
                                return False

                        except Exception:
                            continue

            # If we get here without explicit success, check if model is now available
            installed, _ = await self._get_models_info()
            target_normalized = self._normalize_model_name(model)
            model_available = any(
                self._normalize_model_name(m) == target_normalized
                for m in installed
            )
            self._pull_progress.pop(model, None)
            return model_available

        except Exception as e:
            logger.error(f"Failed to pull model {model}: {e}")
            self._pull_progress.pop(model, None)
            return False

    def _normalize_model_name(self, name: str) -> str:
        """Normalize model name for comparison (removes :latest suffix)."""
        if name.endswith(":latest"):
            return name[:-7]
        return name.split(":")[0] if ":" in name else name

    def get_pull_progress(self, model: str) -> Optional[float]:
        """Get current pull progress for a model (0.0 to 1.0)."""
        return self._pull_progress.get(model)


# Global manager instance
_ollama_manager: Optional[OllamaManager] = None


def get_ollama_manager(
    base_url: str = "http://localhost:11434",
    default_model: str = "gpt-oss",
) -> OllamaManager:
    """Get or create the global OllamaManager instance."""
    global _ollama_manager
    if _ollama_manager is None:
        _ollama_manager = OllamaManager(
            base_url=base_url,
            default_model=default_model,
        )
    return _ollama_manager


def set_ollama_manager(manager: OllamaManager) -> None:
    """Set a custom OllamaManager instance (for testing)."""
    global _ollama_manager
    _ollama_manager = manager
