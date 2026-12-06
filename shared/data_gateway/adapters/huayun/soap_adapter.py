"""华云 SOAP 客户端适配器

基于 httpx + XML 实现 IEC 61968 消息交换。
框架实现: 不做实际网络请求，提供 SOAP 信封构造和响应解析。
"""

from __future__ import annotations

import logging
import time
import xml.etree.ElementTree as ET
from datetime import datetime
from typing import Any

from ...base import (
    AdapterStatus,
    CIMExchangeAdapter,
    DataBatch,
    DataQuery,
    HealthStatus,
)

logger = logging.getLogger(__name__)

# SOAP Namespaces
SOAP_NS = "http://schemas.xmlsoap.org/soap/envelope/"
IEC61968_NS = "http://iec.ch/TC57/2011/schema/message"
CIM_NS = "http://iec.ch/TC57/CIM100#"


def build_soap_envelope(body_xml: str, action: str = "") -> str:
    """构造 SOAP 信封"""
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<soap:Envelope xmlns:soap="{SOAP_NS}">
  <soap:Header>
    <Action>{action}</Action>
  </soap:Header>
  <soap:Body>
    {body_xml}
  </soap:Body>
</soap:Envelope>"""


def parse_soap_response(xml_str: str) -> ET.Element | None:
    """解析 SOAP 响应，提取 Body 内容"""
    try:
        root = ET.fromstring(xml_str)
        body = root.find(f"{{{SOAP_NS}}}Body")
        return body
    except ET.ParseError:
        logger.error("Failed to parse SOAP response")
        return None


class HuayunSOAPAdapter(CIMExchangeAdapter):
    """华云 SOAP/IEC 61968 适配器

    通过 SOAP 协议与华云系统交换 IEC 61968 CIM 配电模型。

    Config keys:
        wsdl_url: WSDL 端点
        username: WS-Security 用户名
        timeout: 请求超时 (秒)
    """

    def __init__(self, name: str, config: dict[str, Any] | None = None) -> None:
        super().__init__(name=name, config=config)
        self._wsdl_url = self.config.get("wsdl_url", "")
        self._connected_since: datetime | None = None

    async def connect(self) -> None:
        """建立与华云 SOAP 服务的连接 (模拟)"""
        self._status = AdapterStatus.CONNECTING
        logger.info(
            "[%s] Connecting to Huayun SOAP service at %s",
            self.name,
            self._wsdl_url or "(mock)",
        )
        self._status = AdapterStatus.CONNECTED
        self._connected_since = datetime.utcnow()
        logger.info("[%s] Connected to Huayun SOAP service", self.name)

    async def disconnect(self) -> None:
        """断开连接"""
        self._status = AdapterStatus.DISCONNECTED
        self._connected_since = None
        logger.info("[%s] Disconnected from Huayun SOAP service", self.name)

    async def read_data(self, query: DataQuery) -> DataBatch:
        """通过 SOAP 读取数据"""
        if self._status != AdapterStatus.CONNECTED:
            raise ConnectionError(f"[{self.name}] Not connected")

        logger.info(
            "[%s] SOAP request: %s",
            self.name,
            query.query_type,
        )

        return DataBatch(
            source=f"huayun_soap:{self.name}",
            records=[],
            timestamp=datetime.utcnow().isoformat(),
            metadata={"query_type": query.query_type, "api": "SOAP"},
        )

    async def write_data(self, data: DataBatch) -> dict[str, Any]:
        """通过 SOAP 写入数据"""
        if self._status != AdapterStatus.CONNECTED:
            raise ConnectionError(f"[{self.name}] Not connected")

        logger.info(
            "[%s] SOAP write: %d records",
            self.name,
            data.count,
        )
        return {"written": data.count, "api": "SOAP", "status": "ok"}

    async def health_check(self) -> HealthStatus:
        """SOAP 服务健康检查"""
        start = time.monotonic()
        healthy = self._status == AdapterStatus.CONNECTED
        latency = (time.monotonic() - start) * 1000

        return HealthStatus(
            healthy=healthy,
            latency_ms=latency,
            adapter_status=self._status,
            details={
                "wsdl_url": self._wsdl_url or "(mock)",
                "connected_since": (
                    self._connected_since.isoformat() if self._connected_since else None
                ),
            },
        )

    async def import_cim(self, document: Any) -> dict[str, Any]:
        """通过 SOAP 导入 IEC 61968 CIM 配电模型

        Args:
            document: CIM XML 字符串或 SOAP 信封

        Returns:
            导入结果统计
        """
        if self._status != AdapterStatus.CONNECTED:
            raise ConnectionError(f"[{self.name}] Not connected")

        if isinstance(document, str):
            # 如果是原始 CIM XML，包装成 SOAP 信封
            envelope = build_soap_envelope(
                body_xml=document,
                action="ImportCIMDocument",
            )
        else:
            envelope = str(document)

        logger.info(
            "[%s] SOAP import CIM document (size=%d bytes)",
            self.name,
            len(envelope),
        )
        return {"imported": True, "api": "SOAP", "size_bytes": len(envelope)}

    async def export_cim(self, scope: dict[str, Any]) -> Any:
        """通过 SOAP 导出 IEC 61968 CIM 配电模型

        Args:
            scope: 导出范围

        Returns:
            SOAP 响应 XML 字符串
        """
        if self._status != AdapterStatus.CONNECTED:
            raise ConnectionError(f"[{self.name}] Not connected")

        # 构造导出请求
        request_xml = f"""<GetCIMDocument xmlns="{IEC61968_NS}">
  <Scope>
    <SubstationID>{scope.get('substation_id', '')}</SubstationID>
    <FeederID>{scope.get('feeder_id', '')}</FeederID>
  </Scope>
</GetCIMDocument>"""

        envelope = build_soap_envelope(
            body_xml=request_xml,
            action="GetCIMDocument",
        )

        logger.info("[%s] SOAP export CIM (scope=%s)", self.name, scope)
        # 框架实现: 返回空 SOAP 响应
        return build_soap_envelope(
            body_xml="<CIMDocument />",
            action="GetCIMDocumentResponse",
        )
