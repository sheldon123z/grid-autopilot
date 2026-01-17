"""
Simple in-memory rate limiter.
For production, use Redis-based rate limiting.
"""
from datetime import datetime, timedelta
from typing import Dict, Tuple


class RateLimiter:
    """
    Simple in-memory rate limiter using sliding window.
    """

    def __init__(self):
        self._requests: Dict[str, list[datetime]] = {}

    def is_allowed(self, key: str, max_requests: int, window_minutes: int) -> Tuple[bool, int]:
        """
        Check if request is allowed.

        Args:
            key: Unique key (e.g., IP address, user ID)
            max_requests: Maximum requests allowed in window
            window_minutes: Time window in minutes

        Returns:
            Tuple of (is_allowed, remaining_requests)
        """
        now = datetime.utcnow()
        window_start = now - timedelta(minutes=window_minutes)

        # Get or create request list for this key
        if key not in self._requests:
            self._requests[key] = []

        # Remove old requests outside the window
        self._requests[key] = [
            req_time for req_time in self._requests[key]
            if req_time > window_start
        ]

        # Check if limit exceeded
        current_count = len(self._requests[key])
        if current_count >= max_requests:
            return False, 0

        # Add current request
        self._requests[key].append(now)
        remaining = max_requests - current_count - 1

        return True, remaining

    def reset(self, key: str):
        """Reset rate limit for a key."""
        if key in self._requests:
            del self._requests[key]

    def cleanup_old_entries(self, max_age_minutes: int = 60):
        """
        Clean up old entries to prevent memory leak.
        Should be called periodically.
        """
        cutoff = datetime.utcnow() - timedelta(minutes=max_age_minutes)
        keys_to_delete = []

        for key, requests in self._requests.items():
            # Filter out old requests
            self._requests[key] = [req for req in requests if req > cutoff]

            # Mark empty keys for deletion
            if not self._requests[key]:
                keys_to_delete.append(key)

        # Delete empty keys
        for key in keys_to_delete:
            del self._requests[key]


# Global rate limiter instance
rate_limiter = RateLimiter()
