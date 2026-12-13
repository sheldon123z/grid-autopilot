"""Tests for ISDP Risk-Check service (safety + risk evaluation)."""

from __future__ import annotations

import sys
from pathlib import Path

RISK_CHECK_DIR = Path(__file__).resolve().parents[3] / "services" / "isdp" / "risk-check"
sys.path.insert(0, str(RISK_CHECK_DIR))

from power_flow import (BusResult, ConvergenceStatus,  # noqa: E402
                        PowerFlowResult)
from risk_evaluator import RiskEvaluator  # noqa: E402
from safety_checker import SafetyChecker, SafetySeverity  # noqa: E402


def _make_pf_result(voltage_pu: float) -> PowerFlowResult:
    return PowerFlowResult(
        calculation_id="calc_1",
        convergence_status=ConvergenceStatus.CONVERGED,
        converged=True,
        bus_results=[
            BusResult(
                bus_id="B1",
                bus_name="Bus-1",
                voltage_pu=voltage_pu,
                voltage_angle_deg=0.0,
                base_kv=110.0,
            )
        ],
    )


def test_safety_checker_detects_voltage_violation():
    checker = SafetyChecker()
    pf = _make_pf_result(voltage_pu=0.84)
    report = checker.check_all(pf)

    assert report.overall_passed is False
    assert report.total_violations >= 1
    assert any(
        v.severity in {SafetySeverity.VIOLATION, SafetySeverity.CRITICAL}
        for v in report.all_violations
    )


def test_risk_evaluator_flags_low_voltage():
    evaluator = RiskEvaluator()
    pf = _make_pf_result(voltage_pu=0.90)
    assessment = evaluator.evaluate(pf)

    assert assessment.power_flow_converged is True
    assert any(f.factor_id == "voltage_low" for f in assessment.risk_factors)
