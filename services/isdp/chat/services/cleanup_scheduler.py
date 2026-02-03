"""Background cleanup scheduler for execution records.

This module provides a simple asyncio-based scheduler for periodic cleanup
of expired execution records. It runs as a background task during the
application lifecycle.
"""

import asyncio
import logging
from datetime import datetime, time, timezone
from typing import Callable, Optional

logger = logging.getLogger(__name__)


class CleanupScheduler:
    """Background scheduler for execution cleanup tasks.

    This scheduler runs cleanup jobs at a specified interval (default: daily).
    It's designed to be lightweight and doesn't require external dependencies
    like APScheduler or Celery.

    Usage:
        scheduler = CleanupScheduler(
            cleanup_func=execution_store.cleanup_expired_executions,
            interval_hours=24,
        )
        await scheduler.start()
        # ... application runs ...
        await scheduler.stop()
    """

    DEFAULT_INTERVAL_HOURS = 24
    DEFAULT_RUN_AT_HOUR = 3  # 3 AM local time

    def __init__(
        self,
        cleanup_func: Callable[[], int],
        interval_hours: int = DEFAULT_INTERVAL_HOURS,
        run_at_hour: Optional[int] = DEFAULT_RUN_AT_HOUR,
        run_immediately: bool = False,
    ) -> None:
        """Initialize the cleanup scheduler.

        Args:
            cleanup_func: Async function to call for cleanup, returns count deleted
            interval_hours: Hours between cleanup runs (default 24)
            run_at_hour: Specific hour to run at (0-23), or None for interval-based
            run_immediately: Run cleanup immediately on startup
        """
        self._cleanup_func = cleanup_func
        self._interval_hours = interval_hours
        self._run_at_hour = run_at_hour
        self._run_immediately = run_immediately
        self._task: Optional[asyncio.Task] = None
        self._running = False
        self._last_run: Optional[datetime] = None
        self._total_cleaned: int = 0

    async def start(self) -> None:
        """Start the background cleanup scheduler."""
        if self._running:
            return

        self._running = True
        self._task = asyncio.create_task(self._run_loop())
        logger.info(
            f"Cleanup scheduler started (interval={self._interval_hours}h, "
            f"run_at_hour={self._run_at_hour})"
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
            Dict with last_run, total_cleaned, next_run_in_seconds
        """
        next_run_seconds = None
        if self._running and self._last_run:
            elapsed = (datetime.now(timezone.utc) - self._last_run).total_seconds()
            next_run_seconds = max(0, self._interval_hours * 3600 - elapsed)

        return {
            "running": self._running,
            "last_run": self._last_run.isoformat() if self._last_run else None,
            "total_cleaned": self._total_cleaned,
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
                # Calculate sleep duration
                sleep_seconds = self._calculate_sleep_duration()
                logger.debug(f"Cleanup scheduler sleeping for {sleep_seconds}s")

                await asyncio.sleep(sleep_seconds)

                if self._running:
                    await self._do_cleanup()

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Cleanup scheduler error: {e}")
                # Sleep a bit before retrying on error
                await asyncio.sleep(60)

    async def _do_cleanup(self) -> int:
        """Execute the cleanup function.

        Returns:
            Number of records cleaned up
        """
        try:
            logger.info("Starting scheduled cleanup...")
            start_time = datetime.now(timezone.utc)

            # Call the cleanup function
            if asyncio.iscoroutinefunction(self._cleanup_func):
                count = await self._cleanup_func()
            else:
                count = self._cleanup_func()

            self._last_run = datetime.now(timezone.utc)
            self._total_cleaned += count

            elapsed = (self._last_run - start_time).total_seconds()
            logger.info(
                f"Cleanup completed: {count} records deleted in {elapsed:.2f}s "
                f"(total: {self._total_cleaned})"
            )

            return count

        except Exception as e:
            logger.error(f"Cleanup failed: {e}")
            self._last_run = datetime.now(timezone.utc)
            return 0

    def _calculate_sleep_duration(self) -> float:
        """Calculate seconds to sleep until next run.

        Returns:
            Seconds until next scheduled run
        """
        if self._run_at_hour is None:
            # Simple interval-based scheduling
            return self._interval_hours * 3600

        # Time-based scheduling (run at specific hour)
        now = datetime.now(timezone.utc)
        target_time = time(hour=self._run_at_hour, minute=0)

        # Calculate next run datetime
        next_run = datetime.combine(now.date(), target_time, tzinfo=timezone.utc)
        if next_run <= now:
            # Already passed today, schedule for tomorrow
            # Use timedelta(days=1) instead of replace(day=...) to avoid
            # month boundary overflow (e.g., day 31 + 1 in a 30-day month)
            from datetime import timedelta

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
