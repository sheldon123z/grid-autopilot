"""
FCDS Explanation Service

方案解释服务的FastAPI应用程序。
"""

import logging
import os
import sys
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Optional

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

# ==============================================================================
# Path Configuration (Backward Compatibility Shim)
# ==============================================================================
# In production (Docker), PYTHONPATH is set via environment variable.
# This shim provides backward compatibility for local development without Docker.
if not os.environ.get("PYTHONPATH"):
    _service_dir = Path(__file__).parent.resolve()
    _shared_dir = _service_dir.parents[2] / "shared"
    if str(_shared_dir) not in sys.path:
        sys.path.append(str(_shared_dir))
    if str(_service_dir) not in sys.path:
        sys.path.insert(0, str(_service_dir))
# ==============================================================================

from auth import TokenData, get_current_user_with_org
from auth.integration_template import setup_service_auth
from config import check_security_config, config
from errors import ServiceUnavailableError, setup_fastapi_error_handlers
from explainer import DecisionExplainer
from health import HealthChecker
from models import (ComparisonRequest, ComparisonResponse, ExplanationRequest,
                    ExplanationResponse, ReasoningChainRequest,
                    ReasoningChainResponse, RiskAnalysisRequest,
                    RiskAnalysisResponse, SeverityLevel)
from telemetry import add_span_attribute, setup_fastapi_tracing, setup_tracing

# 配置日志
logging.basicConfig(
    level=getattr(logging, config.service.log_level),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


# 全局状态
class AppState:
    """应用状态"""

    explainer: DecisionExplainer | None = None
    health_checker: HealthChecker | None = None


app_state = AppState()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    logger.info("Starting FCDS Explanation Service...")

    # Security: Validate configuration at startup
    # OWASP A05:2021 - Security Misconfiguration
    if not check_security_config():
        logger.warning(
            "Security configuration issues detected. "
            "Review warnings above before deploying to production."
        )

    # Initialize authentication
    setup_service_auth(
        app,
        jwt_secret_key=config.service.jwt_secret_key,
        service_name="fcds-explanation",
    )

    # Initialize distributed tracing
    setup_tracing(
        service_name="fcds-explanation",
        console_export=True,
        sampling_rate=1.0,  # 100% sampling in development
    )

    # 初始化解释器
    app_state.explainer = DecisionExplainer(config=config.explanation)
    logger.info("Decision explainer initialized")

    # Initialize health checker
    app_state.health_checker = HealthChecker(
        service_name="fcds-explanation",
        version="1.0.0",
    )

    # Register health checks
    async def check_explainer() -> tuple[bool, str]:
        """Check if explainer is initialized."""
        if app_state.explainer is None:
            return False, "Explainer not initialized"
        return True, "Explainer ready"

    app_state.health_checker.add_check(
        "explainer",
        check_explainer,
        timeout=2.0,
        required_for_readiness=True,
    )

    logger.info("FCDS Explanation Service started successfully")

    yield

    logger.info("Shutting down FCDS Explanation Service...")


# 创建FastAPI应用
app = FastAPI(
    title="FCDS Explanation Service",
    description="方案解释服务 - 为AI决策生成人类可读的解释",
    version="1.0.0",
    lifespan=lifespan,
)


# 配置CORS - 安全性修复
# OWASP A05:2021 - Security Misconfiguration
# Note: allow_origins=["*"] with allow_credentials=True is insecure and
# rejected by browsers. Use explicit origins in production.
if config.service.enable_cors:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=config.service.cors_allowed_origins,
        allow_credentials=config.service.cors_allow_credentials,
        allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
    )

# Setup global error handlers
setup_fastapi_error_handlers(app)

# Setup FastAPI tracing
setup_fastapi_tracing(app, service_name="fcds-explanation")


# ============================================================================
# API Endpoints
# ============================================================================


@app.get("/health")
async def health_check() -> dict:
    """Detailed health check with all component statuses."""
    if app_state.health_checker is None:
        raise ServiceUnavailableError("fcds-explanation", "Health checker not initialized")
    return app_state.health_checker.health()


@app.get("/health/live")
async def liveness_check() -> dict:
    """Kubernetes liveness probe - is service running?"""
    if app_state.health_checker is None:
        raise ServiceUnavailableError("fcds-explanation", "Health checker not initialized")
    return app_state.health_checker.liveness()


@app.get("/health/ready")
async def readiness_check() -> dict:
    """Kubernetes readiness probe - is service ready for traffic?"""
    if app_state.health_checker is None:
        raise ServiceUnavailableError("fcds-explanation", "Health checker not initialized")
    return app_state.health_checker.readiness()


@app.post("/v1/explain", response_model=ExplanationResponse, status_code=status.HTTP_200_OK)
async def generate_explanation(
    request: ExplanationRequest,
    current_user: TokenData = Depends(get_current_user_with_org),
) -> ExplanationResponse:
    """
    生成决策解释

    根据请求类型生成相应的解释，包括摘要、推理链、风险分析或方案对比。

    Args:
        request: 解释请求

    Returns:
        ExplanationResponse: 解释响应
    """
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))
    add_span_attribute("explanation_type", request.explanation_type)

    if app_state.explainer is None:
        raise ServiceUnavailableError("fcds-explanation", "Explainer not initialized")

    try:
        logger.info(
            f"Generating {request.explanation_type} explanation for decision {request.decision_id}"
        )

        # 生成解释
        response = app_state.explainer.explain(request)

        logger.info(f"Explanation generated for decision {request.decision_id}")

        return response

    except Exception as e:
        logger.error(f"Failed to generate explanation: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate explanation: {str(e)}",
        )


@app.post(
    "/v1/explain/reasoning-chain",
    response_model=ReasoningChainResponse,
    status_code=status.HTTP_200_OK,
)
async def get_reasoning_chain(
    request: ReasoningChainRequest,
    current_user: TokenData = Depends(get_current_user_with_org),
) -> ReasoningChainResponse:
    """
    获取推理链

    构建并返回决策的完整推理链，包括可视化数据。

    Args:
        request: 推理链请求

    Returns:
        ReasoningChainResponse: 推理链响应
    """
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    if app_state.explainer is None:
        raise ServiceUnavailableError("fcds-explanation", "Explainer not initialized")

    try:
        logger.info(f"Building reasoning chain for decision {request.decision_id}")

        # 构建推理链
        from reasoning_chain import ReasoningChainBuilder

        reasoning_chain = app_state.explainer.build_reasoning_chain(request.decision_data, {})

        # 生成可视化数据
        chain_graph = {}
        summary = "Reasoning chain built successfully"

        if request.include_visualization:
            builder = ReasoningChainBuilder()
            for step in reasoning_chain:
                builder.steps.append(step)
                builder.step_map[step.step_id] = step
            builder.step_counter = len(reasoning_chain)

            chain_graph = builder.to_graph()
            summary = builder.get_chain_summary()

        response = ReasoningChainResponse(
            decision_id=request.decision_id,
            reasoning_chain=reasoning_chain,
            chain_graph=chain_graph,
            summary=summary,
        )

        logger.info(
            f"Reasoning chain built for {request.decision_id}: {len(reasoning_chain)} steps"
        )

        return response

    except Exception as e:
        logger.error(f"Failed to build reasoning chain: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to build reasoning chain: {str(e)}",
        )


@app.post("/v1/explain/risks", response_model=RiskAnalysisResponse, status_code=status.HTTP_200_OK)
async def analyze_risks(
    request: RiskAnalysisRequest,
    current_user: TokenData = Depends(get_current_user_with_org),
) -> RiskAnalysisResponse:
    """
    风险分析

    分析决策涉及的风险因素，提供风险评估和缓解建议。

    Args:
        request: 风险分析请求

    Returns:
        RiskAnalysisResponse: 风险分析响应
    """
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    if app_state.explainer is None:
        raise ServiceUnavailableError("fcds-explanation", "Explainer not initialized")

    try:
        logger.info(f"Analyzing risks for decision {request.decision_id}")

        # 分析风险
        risk_factors = app_state.explainer.analyze_risks(request.decision_data, {})

        # 计算总体风险
        overall_risk = request.decision_data.get("risk_score", 0.0)
        if not overall_risk and risk_factors:
            # 如果没有提供总体风险，基于风险因素计算
            overall_risk = sum(
                r.probability * (0.25 * (list(SeverityLevel).index(r.severity) + 1))
                for r in risk_factors
            ) / len(risk_factors)

        risk_level = app_state.explainer._determine_risk_level(overall_risk)

        # 生成缓解措施摘要
        mitigation_summary = "Key mitigation measures:\n"
        for idx, risk in enumerate(risk_factors[:3], 1):
            mitigation_summary += f"{idx}. {risk.mitigation}\n"

        # 生成建议
        recommendations = []
        if overall_risk > request.risk_threshold:
            recommendations.append(
                f"Overall risk ({overall_risk:.2f}) exceeds threshold ({request.risk_threshold:.2f})"
            )
            recommendations.append("Consider manual review before execution")

        for risk in risk_factors:
            if risk.severity.value in ["high", "critical"]:
                recommendations.append(f"Address {risk.severity.value} severity risk: {risk.name}")

        if not recommendations:
            recommendations.append("Risk level acceptable, proceed with standard protocols")

        response = RiskAnalysisResponse(
            decision_id=request.decision_id,
            overall_risk_score=overall_risk,
            risk_level=risk_level,
            risk_factors=risk_factors,
            mitigation_summary=mitigation_summary.strip(),
            recommendations=recommendations,
        )

        logger.info(
            f"Risk analysis completed for {request.decision_id}: "
            f"{len(risk_factors)} factors, risk_level={risk_level.value}"
        )

        return response

    except Exception as e:
        logger.error(f"Failed to analyze risks: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to analyze risks: {str(e)}",
        )


@app.post("/v1/explain/compare", response_model=ComparisonResponse, status_code=status.HTTP_200_OK)
async def compare_alternatives(
    request: ComparisonRequest,
    current_user: TokenData = Depends(get_current_user_with_org),
) -> ComparisonResponse:
    """
    方案对比

    比较主要决策方案与备选方案，提供详细对比和推荐。

    Args:
        request: 方案对比请求

    Returns:
        ComparisonResponse: 方案对比响应
    """
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    if app_state.explainer is None:
        raise ServiceUnavailableError("fcds-explanation", "Explainer not initialized")

    try:
        logger.info(f"Comparing alternatives for decision {request.decision_id}")

        # 生成备选方案
        max_alternatives = len(request.alternative_decisions) + 1
        alternatives = app_state.explainer.compare_alternatives(
            request.primary_decision, {}, max_alternatives
        )

        # 主要方案
        primary_option = alternatives[0]
        alternative_options = alternatives[1:]

        # 构建对比矩阵
        comparison_matrix = {}
        for criterion in request.comparison_criteria:
            comparison_matrix[criterion] = {}
            for alt in alternatives:
                if criterion == "confidence":
                    comparison_matrix[criterion][alt.option_id] = alt.confidence_score
                elif criterion == "risk":
                    comparison_matrix[criterion][alt.option_id] = alt.risk_score
                elif criterion == "duration":
                    comparison_matrix[criterion][alt.option_id] = alt.estimated_duration
                elif criterion == "cost":
                    comparison_matrix[criterion][alt.option_id] = alt.estimated_cost

        # 方案排名（简化版本：基于综合评分）
        def calculate_score(alt):
            score = 0.0
            score += alt.confidence_score * 0.3
            score += (1.0 - alt.risk_score) * 0.4
            score += (1.0 / (1.0 + alt.estimated_duration / 100)) * 0.15
            score += (1.0 / (1.0 + alt.estimated_cost / 1000)) * 0.15
            return score

        ranked_alternatives = sorted(alternatives, key=calculate_score, reverse=True)
        ranking = [alt.option_id for alt in ranked_alternatives]

        # 生成推荐
        best_option = ranked_alternatives[0]
        recommendation = (
            f"Recommended option: {best_option.name} "
            f"(confidence: {best_option.confidence_score:.0%}, "
            f"risk: {best_option.risk_score:.0%})"
        )

        response = ComparisonResponse(
            decision_id=request.decision_id,
            primary_option=primary_option,
            alternatives=alternative_options,
            comparison_matrix=comparison_matrix,
            recommendation=recommendation,
            ranking=ranking,
        )

        logger.info(
            f"Comparison completed for {request.decision_id}: "
            f"{len(alternatives)} alternatives, recommended: {best_option.name}"
        )

        return response

    except Exception as e:
        logger.error(f"Failed to compare alternatives: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to compare alternatives: {str(e)}",
        )


# ============================================================================
# Main
# ============================================================================


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        app,
        host=config.service.host,
        port=config.service.port,
        log_level=config.service.log_level.lower(),
    )
