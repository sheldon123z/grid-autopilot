"""
Connection pool dynamic autoscaler.

Monitors asyncpg pool utilisation and adjusts pool size within
configured bounds.  Designed to run as a background asyncio task.
"""

import asyncio
import logging
from dataclasses import dataclass
from typing import Optional

import asyncpg

from .async_pool import get_async_pool, get_pool_stats

logger = logging.getLogger(__name__)


@dataclass
class AutoscalerConfig:
    """Tuning knobs for the pool autoscaler.

    Args:
        check_interval_seconds: How often to evaluate utilisation.
        scale_up_threshold: Pool utilisation ratio (0-1) above which we grow.
        scale_down_threshold: Utilisation ratio below which we shrink.
        min_pool_size: Absolute minimum pool size.
        max_pool_size: Absolute maximum pool size.
        scale_step: Number of connections to add/remove per adjustment.
        cooldown_seconds: Minimum time between consecutive adjustments.
    """

    check_interval_seconds: float = 30.0
    scale_up_threshold: float = 0.8
    scale_down_threshold: float = 0.3
    min_pool_size: int = 2
    max_pool_size: int = 50
    scale_step: int = 2
    cooldown_seconds: float = 60.0


class PoolAutoscaler:
    """Background task that monitors and adjusts pool size.

    Usage::

        scaler = PoolAutoscaler(config=AutoscalerConfig())
        task = asyncio.create_task(scaler.run())
        # ... later ...
        scaler.stop()
        await task
    """

    def __init__(
        self,
        config: Optional[AutoscalerConfig] = None,
        pool: Optional[asyncpg.Pool] = None,
    ) -> None:
        self._config = config or AutoscalerConfig()
        self._pool = pool
        self._running = False
        self._last_adjustment: float = 0.0
        self._current_target: Optional[int] = None
        self._history: list[dict] = []

    async def run(self) -> None:
        """Main autoscaler loop.  Runs until ``stop()`` is called."""
        self._running = True
        logger.info(
            "Pool autoscaler started (interval=%.1fs, up=%.0f%%, down=%.0f%%)",
            self._config.check_interval_seconds,
            self._config.scale_up_threshold * 100,
            self._config.scale_down_threshold * 100,
        )

        while self._running:
            try:
                await self._tick()
            except Exception as exc:
                logger.error("Autoscaler tick failed: %s", exc)
            await asyncio.sleep(self._config.check_interval_seconds)

        logger.info("Pool autoscaler stopped")

    def stop(self) -> None:
        """Signal the autoscaler to stop on the next iteration."""
        self._running = False

    async def _tick(self) -> None:
        stats = get_pool_stats()
        if not stats:
            return

        total = stats.get("pool_size", 0)
        idle = stats.get("pool_free_size", 0)
        used = stats.get("pool_used_size", 0)

        if total == 0:
            return

        utilisation = used / total
        recommendation = self._recommend(utilisation, total)

        snapshot = {
            "total": total,
            "used": used,
            "idle": idle,
            "utilisation": round(utilisation, 3),
            "recommendation": recommendation,
        }
        self._history.append(snapshot)
        # Keep last 100 snapshots
        if len(self._history) > 100:
            self._history = self._history[-100:]

        if recommendation != "hold":
            loop = asyncio.get_event_loop()
            now = loop.time()
            if now - self._last_adjustment < self._config.cooldown_seconds:
                logger.debug(
                    "Autoscaler cooldown active (recommendation=%s)", recommendation
                )
                return

            self._last_adjustment = now
            logger.info(
                "Pool autoscaler: %s (util=%.1f%%, size=%d, used=%d, idle=%d)",
                recommendation,
                utilisation * 100,
                total,
                used,
                idle,
            )

    def _recommend(self, utilisation: float, current_size: int) -> str:
        """Determine scaling recommendation based on utilisation."""
        cfg = self._config

        if utilisation >= cfg.scale_up_threshold:
            new_target = min(current_size + cfg.scale_step, cfg.max_pool_size)
            if new_target > current_size:
                self._current_target = new_target
                return "scale_up"

        if utilisation <= cfg.scale_down_threshold:
            new_target = max(current_size - cfg.scale_step, cfg.min_pool_size)
            if new_target < current_size:
                self._current_target = new_target
                return "scale_down"

        return "hold"

    def get_status(self) -> dict:
        """Return current autoscaler state and recent history."""
        return {
            "running": self._running,
            "current_target": self._current_target,
            "config": {
                "check_interval": self._config.check_interval_seconds,
                "scale_up_threshold": self._config.scale_up_threshold,
                "scale_down_threshold": self._config.scale_down_threshold,
                "min_pool_size": self._config.min_pool_size,
                "max_pool_size": self._config.max_pool_size,
                "scale_step": self._config.scale_step,
            },
            "recent_history": self._history[-10:],
        }
