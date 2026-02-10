"""API 契约基础定义

提供服务间接口契约的定义、注册和验证框架。

Usage::

    from shared.contracts import ServiceContract, EndpointContract, ContractRegistry

    data_gateway_contract = ServiceContract(
        service_name="data_gateway",
        version="1.0.0",
        endpoints=[
            EndpointContract(
                path="/api/v1/adapters",
                method="GET",
                response_schema={"type": "array"},
            ),
        ],
    )

    registry = ContractRegistry()
    registry.register(data_gateway_contract)
"""

from __future__ import annotations

import logging
from typing import Any, Optional

from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class ContractViolationError(Exception):
    """契约违反异常"""

    def __init__(
        self,
        message: str,
        service: str = "",
        endpoint: str = "",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.service = service
        self.endpoint = endpoint
        self.details = details or {}


class EndpointContract(BaseModel):
    """单个端点契约定义"""
    path: str
    method: str = "GET"
    description: str = ""
    request_schema: Optional[dict[str, Any]] = None
    response_schema: Optional[dict[str, Any]] = None
    required_headers: list[str] = Field(default_factory=list)
    auth_required: bool = True
    rate_limit: Optional[str] = None
    deprecated: bool = False


class ServiceContract(BaseModel):
    """服务契约定义"""
    service_name: str
    version: str = "1.0.0"
    description: str = ""
    base_path: str = ""
    endpoints: list[EndpointContract] = Field(default_factory=list)
    dependencies: list[str] = Field(default_factory=list)

    def get_endpoint(self, path: str, method: str = "GET") -> Optional[EndpointContract]:
        """按路径和方法查找端点契约"""
        for ep in self.endpoints:
            if ep.path == path and ep.method.upper() == method.upper():
                return ep
        return None


class ContractRegistry:
    """契约注册中心

    管理所有服务的 API 契约定义，支持:
    - 注册/查询服务契约
    - 验证服务间依赖
    - 契约兼容性检查
    """

    def __init__(self) -> None:
        self._contracts: dict[str, ServiceContract] = {}

    def register(self, contract: ServiceContract) -> None:
        """注册服务契约"""
        self._contracts[contract.service_name] = contract
        logger.info(
            "Registered contract: %s v%s (%d endpoints)",
            contract.service_name,
            contract.version,
            len(contract.endpoints),
        )

    def get(self, service_name: str) -> Optional[ServiceContract]:
        """获取服务契约"""
        return self._contracts.get(service_name)

    def list_services(self) -> list[str]:
        """列出所有已注册服务"""
        return list(self._contracts.keys())

    def check_dependencies(self, service_name: str) -> dict[str, bool]:
        """检查服务依赖是否满足

        Returns:
            {dependency_name: is_registered}
        """
        contract = self._contracts.get(service_name)
        if contract is None:
            return {}

        return {
            dep: dep in self._contracts
            for dep in contract.dependencies
        }

    def validate_endpoint(
        self,
        service_name: str,
        path: str,
        method: str = "GET",
    ) -> EndpointContract:
        """验证端点是否在契约中定义

        Raises:
            ContractViolationError: 端点未定义
        """
        contract = self._contracts.get(service_name)
        if contract is None:
            raise ContractViolationError(
                f"Service '{service_name}' has no registered contract",
                service=service_name,
                endpoint=f"{method} {path}",
            )

        endpoint = contract.get_endpoint(path, method)
        if endpoint is None:
            raise ContractViolationError(
                f"Endpoint '{method} {path}' not found in "
                f"'{service_name}' contract",
                service=service_name,
                endpoint=f"{method} {path}",
            )

        if endpoint.deprecated:
            logger.warning(
                "Using deprecated endpoint: %s %s in %s",
                method, path, service_name,
            )

        return endpoint
