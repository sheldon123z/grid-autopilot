"""
Client for isdp-risk-check service.

Provides power flow calculation and risk assessment for simulations.
"""

import logging
from typing import Any

import httpx
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class BusData(BaseModel):
    """Bus data for power flow calculation."""

    bus_id: str
    name: str = ""
    bus_type: str = "PQ"  # PQ, PV, Slack
    voltage_pu: float = 1.0
    angle_deg: float = 0.0
    p_mw: float = 0.0
    q_mvar: float = 0.0
    v_max_pu: float = 1.1
    v_min_pu: float = 0.9


class LineData(BaseModel):
    """Line data for power flow calculation."""

    line_id: str
    from_bus: str
    to_bus: str
    r_pu: float = 0.01
    x_pu: float = 0.1
    b_pu: float = 0.0
    rating_mva: float = 100.0
    in_service: bool = True


class PowerFlowInput(BaseModel):
    """Input for power flow calculation."""

    network_id: str = Field(..., description="Network identifier")
    buses: list[dict[str, Any]] = Field(default_factory=list)
    lines: list[dict[str, Any]] = Field(default_factory=list)
    transformers: list[dict[str, Any]] = Field(default_factory=list)
    generators: list[dict[str, Any]] = Field(default_factory=list)
    loads: list[dict[str, Any]] = Field(default_factory=list)
    use_default_data: bool = Field(default=False, description="Use default test network")


class BusResult(BaseModel):
    """Power flow result for a bus."""

    bus_id: str
    voltage_pu: float
    angle_deg: float
    p_mw: float
    q_mvar: float


class LineFlow(BaseModel):
    """Power flow result for a line."""

    line_id: str
    from_bus: str
    to_bus: str
    p_from_mw: float
    q_from_mvar: float
    p_to_mw: float
    q_to_mvar: float
    loading_percent: float
    loss_mw: float


class Violation(BaseModel):
    """Safety violation detected in power flow."""

    violation_type: str  # voltage, loading, stability
    element_id: str
    element_type: str
    severity: str
    description: str
    value: float
    limit: float


class PowerFlowResult(BaseModel):
    """Power flow calculation result."""

    converged: bool = Field(..., description="Whether solution converged")
    iterations: int = Field(default=0, description="Iterations to convergence")
    computation_time_ms: float = Field(default=0.0)
    bus_results: list[BusResult] = Field(default_factory=list)
    line_flows: list[LineFlow] = Field(default_factory=list)
    total_generation_mw: float = 0.0
    total_load_mw: float = 0.0
    total_loss_mw: float = 0.0
    violations: list[Violation] = Field(default_factory=list)


class ContingencyResult(BaseModel):
    """N-1 contingency analysis result."""

    n1_secure: bool
    total_contingencies: int
    violations_count: int
    critical_contingencies: list[str]
    computation_time_ms: float


class RiskAssessmentResult(BaseModel):
    """Full risk assessment result."""

    assessment_id: str
    risk_level: str  # low, medium, high, critical
    overall_score: float
    voltage_risk: float
    loading_risk: float
    stability_risk: float
    recommendations: list[str]


class RiskCheckClientConfig(BaseModel):
    """Risk check client configuration."""

    base_url: str = "http://isdp-risk-check:8012"
    timeout_seconds: float = 30.0  # Longer timeout for calculations


class RiskCheckClient:
    """HTTP client for risk-check service."""

    def __init__(self, config: RiskCheckClientConfig | None = None):
        self.config = config or RiskCheckClientConfig()
        self._client: httpx.AsyncClient | None = None

    async def _get_client(self) -> httpx.AsyncClient:
        """Get or create HTTP client."""
        if self._client is None:
            self._client = httpx.AsyncClient(
                base_url=self.config.base_url,
                timeout=self.config.timeout_seconds,
            )
        return self._client

    async def close(self) -> None:
        """Close HTTP client."""
        if self._client:
            await self._client.aclose()
            self._client = None

    async def health_check(self) -> bool:
        """Check if risk-check service is healthy."""
        try:
            client = await self._get_client()
            response = await client.get("/health")
            return response.status_code == 200
        except Exception as e:
            logger.warning(f"Risk-check service health check failed: {e}")
            return False

    async def calculate_power_flow(
        self,
        input_data: PowerFlowInput,
    ) -> PowerFlowResult:
        """
        Calculate power flow for given network state.

        Args:
            input_data: Network data for power flow calculation

        Returns:
            Power flow calculation results
        """
        client = await self._get_client()
        try:
            response = await client.post(
                "/v1/power-flow",
                json=input_data.model_dump(),
            )
            response.raise_for_status()
            data = response.json()

            return PowerFlowResult(
                converged=data.get("converged", False),
                iterations=data.get("iterations", 0),
                computation_time_ms=data.get("computation_time_ms", 0.0),
                bus_results=[BusResult(**b) for b in data.get("bus_results", [])],
                line_flows=[LineFlow(**lf) for lf in data.get("line_flows", [])],
                total_generation_mw=data.get("total_generation_mw", 0.0),
                total_load_mw=data.get("total_load_mw", 0.0),
                total_loss_mw=data.get("total_loss_mw", 0.0),
                violations=[Violation(**v) for v in data.get("violations", [])],
            )
        except Exception as e:
            logger.error(f"Power flow calculation failed: {e}")
            raise

    async def analyze_contingencies(
        self,
        input_data: PowerFlowInput,
        max_contingencies: int = 100,
    ) -> ContingencyResult:
        """
        Perform N-1 contingency analysis.

        Args:
            input_data: Network data
            max_contingencies: Maximum contingencies to analyze

        Returns:
            Contingency analysis results
        """
        client = await self._get_client()
        try:
            response = await client.post(
                "/v1/contingency",
                json={
                    **input_data.model_dump(),
                    "max_contingencies": max_contingencies,
                },
            )
            response.raise_for_status()
            data = response.json()

            return ContingencyResult(
                n1_secure=data.get("n1_secure", False),
                total_contingencies=data.get("total_contingencies", 0),
                violations_count=data.get("violations_count", 0),
                critical_contingencies=data.get("critical_contingencies", []),
                computation_time_ms=data.get("total_time_ms", 0.0),
            )
        except Exception as e:
            logger.error(f"Contingency analysis failed: {e}")
            raise

    async def perform_risk_assessment(
        self,
        input_data: PowerFlowInput,
        include_contingency: bool = True,
        include_safety_check: bool = True,
    ) -> RiskAssessmentResult:
        """
        Perform comprehensive risk assessment.

        Args:
            input_data: Network data
            include_contingency: Include N-1 analysis
            include_safety_check: Include safety rule verification

        Returns:
            Full risk assessment results
        """
        client = await self._get_client()
        try:
            response = await client.post(
                "/v1/risk-assessment",
                json={
                    **input_data.model_dump(),
                    "include_contingency_analysis": include_contingency,
                    "include_safety_check": include_safety_check,
                },
            )
            response.raise_for_status()
            data = response.json()
            risk_data = data.get("risk_assessment", {})

            return RiskAssessmentResult(
                assessment_id=data.get("assessment_id", ""),
                risk_level=risk_data.get("risk_level", "unknown"),
                overall_score=risk_data.get("overall_score", 0.0),
                voltage_risk=risk_data.get("voltage_risk", 0.0),
                loading_risk=risk_data.get("loading_risk", 0.0),
                stability_risk=risk_data.get("stability_risk", 0.0),
                recommendations=risk_data.get("recommendations", []),
            )
        except Exception as e:
            logger.error(f"Risk assessment failed: {e}")
            raise

    async def perform_safety_check(
        self,
        input_data: PowerFlowInput,
    ) -> dict[str, Any]:
        """
        Perform safety rule verification.

        Args:
            input_data: Network data

        Returns:
            Safety check report
        """
        client = await self._get_client()
        try:
            response = await client.post(
                "/v1/safety-check",
                json=input_data.model_dump(),
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Safety check failed: {e}")
            raise

    def build_power_flow_input_from_state(
        self,
        equipment_states: dict[str, Any],
        topology_graph: Any,
    ) -> PowerFlowInput:
        """
        Build power flow input from equipment states and topology.

        This is a helper method to convert digital twin state into
        power flow calculation input format.

        Args:
            equipment_states: Current equipment states
            topology_graph: Topology graph data

        Returns:
            PowerFlowInput ready for calculation
        """
        buses = []
        lines = []
        generators = []
        loads = []

        # Convert topology nodes to buses and equipment
        for node in getattr(topology_graph, "nodes", []):
            node_type = node.type if hasattr(node, "type") else node.get("type", "")
            node_id = node.id if hasattr(node, "id") else node.get("id", "")

            if node_type in ["busbar", "substation"]:
                state = equipment_states.get(node_id, {})
                buses.append(
                    {
                        "bus_id": node_id,
                        "name": getattr(node, "name", node.get("name", "")),
                        "voltage_pu": state.get("measurements", {}).get("voltage_pu", 1.0),
                    }
                )
            elif node_type == "generator":
                state = equipment_states.get(node_id, {})
                generators.append(
                    {
                        "gen_id": node_id,
                        "bus_id": node_id,  # Simplified
                        "p_mw": state.get("measurements", {}).get("p_mw", 0.0),
                        "q_mvar": state.get("measurements", {}).get("q_mvar", 0.0),
                    }
                )
            elif node_type == "load":
                state = equipment_states.get(node_id, {})
                loads.append(
                    {
                        "load_id": node_id,
                        "bus_id": node_id,  # Simplified
                        "p_mw": state.get("measurements", {}).get("p_mw", 0.0),
                        "q_mvar": state.get("measurements", {}).get("q_mvar", 0.0),
                    }
                )

        # Convert topology edges to lines
        for edge in getattr(topology_graph, "edges", []):
            source = edge.source if hasattr(edge, "source") else edge.get("source", "")
            target = edge.target if hasattr(edge, "target") else edge.get("target", "")
            edge_id = f"{source}_{target}"

            state = equipment_states.get(edge_id, {})
            in_service = state.get("switch_position", "closed") != "open"

            lines.append(
                {
                    "line_id": edge_id,
                    "from_bus": source,
                    "to_bus": target,
                    "in_service": in_service,
                }
            )

        return PowerFlowInput(
            network_id="digital_twin_network",
            buses=buses,
            lines=lines,
            generators=generators,
            loads=loads,
        )
