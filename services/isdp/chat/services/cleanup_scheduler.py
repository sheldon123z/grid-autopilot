"""Background cleanup scheduler for execution records.

This module provides a simple asyncio-based scheduler for periodic cleanup
of expired execution records. It runs as a background task during the
application lifecycle.

On startup it can also run a one-shot *recovery* pass that marks orphaned
(stale-running) executions as failed — useful after an unclean service
restart.
"""

import asyncio
import logging
import random
from datetime import datetime, time, timedelta, timezone
from typing import Callable, Optional

logger = logging.getLogger(__name__)


class CleanupScheduler:
    """Background scheduler for execution cleanup tasks.

    This scheduler runs cleanup jobs at a specified interval (default: daily).
    It's designed to be lightweight and doesn't require external dependencies
    like APScheduler or Celery.

    Usage::

        scheduler = CleanupScheduler(
            cleanup_func=execution_store.cleanup_expired_executions,
            interval_hours=24,
            startup_recovery_func=execution_store.recover_stale_executions,
        )
        await scheduler.start()
        # ... application runs ...
        await scheduler.stop()
    """

    DEFAULT_INTERVAL_HOURS = 24
    DEFAULT_RUN_AT_HOUR = 3  # 3 AM local time
    MAX_RETRIES = 3

    def __init__(
        self,
        cleanup_func: Callable[[], int],
        interval_hours: int = DEFAULT_INTERVAL_HOURS,
        run_at_hour: Optional[int] = DEFAULT_RUN_AT_HOUR,
        run_immediately: bool = False,
        startup_recovery_func: Optional[Callable[..., int]] = None,
        stale_threshold_minutes: int = 10,
    ) -> None:
        """Initialize the cleanup scheduler.

        Args:
            cleanup_func: Async function to call for cleanup, returns count deleted
            interval_hours: Hours between cleanup runs (default 24)
            run_at_hour: Specific hour to run at (0-23), or None for interval-based
            run_immediately: Run cleanup immediately on startup
            startup_recovery_func: Async function to recover stale executions
                                   on startup (e.g. ``store.recover_stale_executions``).
                                   Called once in :meth:`start` before the periodic loop.
            stale_threshold_minutes: Passed to *startup_recovery_func* to define
                                     how old an execution must be to be considered stale.
        """
        self._cleanup_func = cleanup_func
        self._interval_hours = interval_hours
        self._run_at_hour = run_at_hour
        self._run_immediately = run_immediately
        self._startup_recovery_func = startup_recovery_func
        self._stale_threshold_minutes = stale_threshold_minutes
        self._task: Optional[asyncio.Task] = None
        self._running = False
        self._last_run: Optional[datetime] = None
        self._total_cleaned: int = 0
        self._total_recovered: int = 0
        self._consecutive_failures: int = 0

    async def start(self) -> None:
        """Start the background cleanup scheduler.

        If *startup_recovery_func* was provided, it is called first to
        recover any stale executions left over from a previous crash.
        """
        if self._running:
            return

        self._running = True

        # One-shot startup recovery
        if self._startup_recovery_func is not None:
            recovered = await self._run_recovery()
            self._total_recovered += recovered

        self._task = asyncio.create_task(self._run_loop())
        logger.info(
            "Cleanup scheduler started (interval=%dh, run_at_hour=%s)",
            self._interval_hours,
            self._run_at_hour,
        )

    async def stop(self) -> None:
        """Stop the background cleanup scheduler."""
        self._running = False

        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
            self._task = None

        logger.info(
            f"Cleanup scheduler stopped (total cleaned: {self._total_cleaned})"
        )

    async def run_now(self) -> int:
        """Run cleanup immediately (manual trigger).

        Returns:
            Number of records cleaned up
        """
        return await self._do_cleanup()

    def get_stats(self) -> dict:
        """Get scheduler statistics.

        Returns:
            Dict with last_run, total_cleaned, total_recovered, etc.
        """
        next_run_seconds = None
        if self._running and self._last_run:
            elapsed = (datetime.now(timezone.utc) - self._last_run).total_seconds()
            next_run_seconds = max(0, self._interval_hours * 3600 - elapsed)

        return {
            "running": self._running,
            "last_run": self._last_run.isoformat() if self._last_run else None,
            "total_cleaned": self._total_cleaned,
            "total_recovered": self._total_recovered,
            "consecutive_failures": self._consecutive_failures,
            "next_run_in_seconds": next_run_seconds,
            "interval_hours": self._interval_hours,
        }

    async def _run_loop(self) -> None:
        """Main scheduler loop."""
        # Run immediately if configured
        if self._run_immediately:
            await self._do_cleanup()

        while self._running:
            try:
                # Calculate sleep duration with jitter to avoid thundering herd
                sleep_seconds = self._calculate_sleep_duration()
                jitter = random.uniform(0, min(60, sleep_seconds * 0.01))
                sleep_seconds += jitter
                logger.debug("Cleanup scheduler sleeping for %.0fs", sleep_seconds)

                await asyncio.sleep(sleep_seconds)

                if self._running:
                    await self._do_cleanup()

            except asyncio.CancelledError:
                break
            except Exception as e:
                self._consecutive_failures += 1
                backoff = min(300, 60 * (2 ** (self._consecutive_failures - 1)))
                logger.error(
                    "Cleanup scheduler error (failure #%d, backoff %ds): %s",
                    self._consecutive_failures,
                    backoff,
                    e,
                )
                await asyncio.sleep(backoff)

    async def _run_recovery(self) -> int:
        """Execute the startup recovery function with retries.

        Returns:
            Number of stale executions recovered.
        """
        if self._startup_recovery_func is None:
            return 0

        for attempt in range(1, self.MAX_RETRIES + 1):
            try:
                logger.info(
                    "Running startup recovery (attempt %d/%d, threshold=%dm)...",
                    attempt,
                    self.MAX_RETRIES,
                    self._stale_threshold_minutes,
                )
                if asyncio.iscoroutinefunction(self._startup_recovery_func):
                    count = await self._startup_recovery_func(
                        self._stale_threshold_minutes
                    )
                else:
                    count = self._startup_recovery_func(
                        self._stale_threshold_minutes
                    )
                if count > 0:
                    logger.info("Startup recovery: %d stale executions recovered", count)
                else:
                    logger.info("Startup recovery: no stale executions found")
                return count
            except Exception as e:
                logger.error(
                    "Startup recovery attempt %d/%d failed: %s",
                    attempt,
                    self.MAX_RETRIES,
                    e,
                )
                if attempt < self.MAX_RETRIES:
                    await asyncio.sleep(2 ** attempt)
        logger.warning("Startup recovery exhausted all retries")
        return 0

    async def _do_cleanup(self) -> int:
        """Execute the cleanup function with retry.

        Returns:
            Number of records cleaned up
        """
        for attempt in range(1, self.MAX_RETRIES + 1):
            try:
                logger.info("Starting scheduled cleanup (attempt %d)...", attempt)
                start_time = datetime.now(timezone.utc)

                if asyncio.iscoroutinefunction(self._cleanup_func):
                    count = await self._cleanup_func()
                else:
                    count = self._cleanup_func()

                self._last_run = datetime.now(timezone.utc)
                self._total_cleaned += count
                self._consecutive_failures = 0

                elapsed = (self._last_run - start_time).total_seconds()
                logger.info(
                    "Cleanup completed: %d records deleted in %.2fs (total: %d)",
                    count,
                    elapsed,
                    self._total_cleaned,
                )
                return count

            except Exception as e:
                logger.error(
                    "Cleanup attempt %d/%d failed: %s",
                    attempt,
                    self.MAX_RETRIES,
                    e,
                )
                if attempt < self.MAX_RETRIES:
                    await asyncio.sleep(2 ** attempt)

        # All retries exhausted
        self._last_run = datetime.now(timezone.utc)
        self._consecutive_failures += 1
        return 0

    def _calculate_sleep_duration(self) -> float:
        """Calculate seconds to sleep until next run.

        Returns:
            Seconds until next scheduled run
        """
        if self._run_at_hour is None:
            return self._interval_hours * 3600

        now = datetime.now(timezone.utc)
        target_time = time(hour=self._run_at_hour, minute=0)

        next_run = datetime.combine(now.date(), target_time, tzinfo=timezone.utc)
        if next_run <= now:
            next_run = next_run + timedelta(days=1)

        return (next_run - now).total_seconds()


# Global scheduler instance
_cleanup_scheduler: Optional[CleanupScheduler] = None


def get_cleanup_scheduler() -> Optional[CleanupScheduler]:
    """Get the global cleanup scheduler instance."""
    return _cleanup_scheduler


def set_cleanup_scheduler(scheduler: CleanupScheduler) -> None:
    """Set the global cleanup scheduler instance."""
    global _cleanup_scheduler
    _cleanup_scheduler = scheduler
