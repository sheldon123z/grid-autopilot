"""
Client for procedure verification service.

Provides optional integration with ISDP verification APIs.
"""

from typing import Any, Optional

import httpx


class VerificationClient:
    """HTTP client for verification service."""

    def __init__(self, base_url: str, timeout_seconds: float = 5.0):
        self._client = httpx.AsyncClient(base_url=base_url, timeout=timeout_seconds)

    async def validate_ticket(
        self,
        ticket: dict[str, Any],
        ticket_type: str,
        context: Optional[dict[str, Any]] = None,
    ) -> dict[str, Any]:
        payload = {
            "ticket": ticket,
            "ticket_type": ticket_type,
            "context": context or {},
        }
        response = await self._client.post("/api/v1/verification/validate-ticket", json=payload)
        response.raise_for_status()
        return response.json()

    async def auto_complete_ticket(
        self,
        ticket: dict[str, Any],
        ticket_type: str,
        context: Optional[dict[str, Any]] = None,
    ) -> dict[str, Any]:
        payload = {
            "ticket": ticket,
            "ticket_type": ticket_type,
            "context": context or {},
        }
        response = await self._client.post("/api/v1/verification/auto-complete", json=payload)
        response.raise_for_status()
        return response.json()

    async def close(self) -> None:
        await self._client.aclose()
