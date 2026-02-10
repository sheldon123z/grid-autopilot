"""华云 REST API 客户端适配器

基于 httpx AsyncClient 实现，支持 OAuth2 认证。
框架实现: 不做实际网络请求，返回模拟数据。
"""

from __future__ import annotations

import logging
import time
from datetime import datetime
from typing import Any, Optional

from ...base import (
    AdapterStatus,
    DataBatch,
    DataQuery,
    ExternalSystemAdapter,
    HealthStatus,
)
from .models import HuayunOAuth2Token

logger = logging.getLogger(__name__)


class HuayunRESTAdapter(ExternalSystemAdapter):
    """华云 REST API 适配器

    通过 OAuth2 认证访问华云配电自动化系统的 RESTful API。

    Config keys:
        base_url: API 基础地址
        client_id: OAuth2 客户端 ID
        client_secret: OAuth2 客户端密钥
        token_url: OAuth2 令牌端点
        timeout: 请求超时 (秒, 默认 30)
    """

    def __init__(self, name: str, config: dict[str, Any] | None = None) -> None:
        super().__init__(name=name, config=config)
        self._base_url = self.config.get("base_url", "")
        self._client_id = self.config.get("client_id", "")
        self._timeout = self.config.get("timeout", 30)
        self._token: Optional[HuayunOAuth2Token] = None
        self._connected_since: Optional[datetime] = None

    async def connect(self) -> None:
        """建立连接并获取 OAuth2 令牌 (模拟)"""
        self._status = AdapterStatus.CONNECTING
        logger.info(
            "[%s] Connecting to Huayun REST API at %s",
            self.name, self._base_url or "(mock)",
        )

        # 模拟 OAuth2 令牌获取
        self._token = HuayunOAuth2Token(
            access_token="mock_access_token",
            refresh_token="mock_refresh_token",
            expires_in=3600,
        )
        self._status = AdapterStatus.CONNECTED
        self._connected_since = datetime.utcnow()
        logger.info("[%s] Connected to Huayun REST API", self.name)

    async def disconnect(self) -> None:
        """断开连接"""
        self._token = None
        self._status = AdapterStatus.DISCONNECTED
        self._connected_since = None
        logger.info("[%s] Disconnected from Huayun REST API", self.name)

    async def _ensure_token(self) -> str:
        """确保令牌有效，必要时刷新"""
        if self._token is None:
            raise ConnectionError(f"[{self.name}] Not authenticated")

        if self._token.is_expired:
            logger.info("[%s] Refreshing OAuth2 token", self.name)
            self._token = HuayunOAuth2Token(
                access_token="mock_refreshed_token",
                refresh_token="mock_refresh_token",
                expires_in=3600,
            )

        return self._token.access_token

    async def read_data(self, query: DataQuery) -> DataBatch:
        """从华云 REST API 读取数据

        Supported query_types:
            - "devices": 查询设备列表
            - "alarms": 查询告警记录
            - "measurements": 查询量测数据
            - "feeders": 查询馈线信息
            - "districts": 查询配变台区
        """
        if self._status != AdapterStatus.CONNECTED:
            raise ConnectionError(f"[{self.name}] Not connected")

        await self._ensure_token()
        logger.info(
            "[%s] REST GET %s params=%s",
            self.name, query.query_type, query.parameters,
        )

        # 框架实现: 返回空数据
        return DataBatch(
            source=f"huayun_rest:{self.name}",
            records=[],
            timestamp=datetime.utcnow().isoformat(),
            metadata={
                "query_type": query.query_type,
                "api": "REST",
            },
        )

    async def write_data(self, data: DataBatch) -> dict[str, Any]:
        """向华云 REST API 写入数据"""
        if self._status != AdapterStatus.CONNECTED:
            raise ConnectionError(f"[{self.name}] Not connected")

        await self._ensure_token()
        logger.info(
            "[%s] REST POST: %d records",
            self.name, data.count,
        )
        return {"written": data.count, "api": "REST", "status": "ok"}

    async def health_check(self) -> HealthStatus:
        """REST API 健康检查"""
        start = time.monotonic()
        healthy = self._status == AdapterStatus.CONNECTED
        latency = (time.monotonic() - start) * 1000

        return HealthStatus(
            healthy=healthy,
            latency_ms=latency,
            adapter_status=self._status,
            details={
                "base_url": self._base_url or "(mock)",
                "token_valid": (
                    self._token is not None and not self._token.is_expired
                ),
                "connected_since": (
                    self._connected_since.isoformat()
                    if self._connected_since else None
                ),
            },
        )
