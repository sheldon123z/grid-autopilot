"""Diagnosis Skill Plugin.

This skill handles multi-source evidence fusion, topology correlation,
and time series anomaly detection for fault diagnosis.
"""

import logging
from datetime import datetime
from typing import Any
from uuid import uuid4

from .base import (
    SkillContext,
    SkillPlugin,
    SkillResult,
    SkillStatus,
)

logger = logging.getLogger(__name__)


class DiagnosisSkill(SkillPlugin):
    """Skill for fault diagnosis and analysis.

    Handles:
    - Multi-source evidence fusion (alarms + time series + logs)
    - Topology correlation and localization
    - Time series anomaly detection
    """

    def __init__(self) -> None:
        super().__init__(
            name="diagnosis",
            description="Fault diagnosis with multi-source evidence fusion and topology correlation",
            version="1.0.0",
        )

    async def execute(self, context: SkillContext) -> SkillResult:
        """Execute diagnosis skill.

        Supported operations:
        - diagnose: Full diagnosis with evidence fusion
        - analyze_alarms: Analyze alarm patterns
        - correlate_topology: Topology correlation analysis
        - detect_anomalies: Time series anomaly detection
        - localize_fault: Fault localization

        Args:
            context: Execution context with operation and data.

        Returns:
            SkillResult with diagnosis outcome.
        """
        operation = context.input_data.get("operation", "diagnose")

        try:
            if operation == "diagnose":
                return await self._full_diagnosis(context)
            elif operation == "analyze_alarms":
                return await self._analyze_alarms(context)
            elif operation == "correlate_topology":
                return await self._correlate_topology(context)
            elif operation == "detect_anomalies":
                return await self._detect_anomalies(context)
            elif operation == "localize_fault":
                return await self._localize_fault(context)
            else:
                return SkillResult(
                    status=SkillStatus.FAILURE,
                    error=f"Unknown operation: {operation}",
                )
        except Exception as e:
            logger.error(f"Diagnosis error: {e}")
            return SkillResult(
                status=SkillStatus.FAILURE,
                error=str(e),
            )

    async def _full_diagnosis(self, context: SkillContext) -> SkillResult:
        """Perform full diagnosis with evidence fusion."""
        # Gather evidence from multiple sources
        alarms = context.input_data.get("alarms", [])
        time_series = context.input_data.get("time_series", [])
        logs = context.input_data.get("logs", [])
        topology = context.input_data.get("topology", {})

        # Fuse evidence
        evidence_summary = {
            "alarm_count": len(alarms) if isinstance(alarms, list) else 0,
            "time_series_metrics": len(time_series) if isinstance(time_series, list) else 0,
            "log_entries": len(logs) if isinstance(logs, list) else 0,
            "topology_nodes": len(topology.get("nodes", [])) if isinstance(topology, dict) else 0,
        }

        # Analyze patterns
        alarm_analysis = await self._analyze_alarm_patterns(alarms)
        anomaly_analysis = await self._analyze_time_series_anomalies(time_series)

        # Correlate with topology
        correlation = await self._perform_topology_correlation(
            alarm_analysis,
            anomaly_analysis,
            topology,
        )

        # Generate diagnosis
        diagnosis = {
            "diagnosis_id": f"DIAG-{uuid4().hex[:8].upper()}",
            "timestamp": datetime.utcnow().isoformat(),
            "evidence_summary": evidence_summary,
            "fault_hypotheses": correlation.get("hypotheses", []),
            "root_cause": correlation.get("root_cause"),
            "affected_equipment": correlation.get("affected_equipment", []),
            "confidence": correlation.get("confidence", 0.0),
            "severity": self._determine_severity(alarm_analysis, anomaly_analysis),
            "recommendations": correlation.get("recommendations", []),
        }

        return SkillResult(
            status=SkillStatus.SUCCESS,
            data={"diagnosis": diagnosis},
            message=f"Diagnosis complete: {diagnosis['root_cause'] or 'No fault identified'}",
            artifacts=[{"type": "diagnosis", "id": diagnosis["diagnosis_id"]}],
        )

    async def _analyze_alarms(self, context: SkillContext) -> SkillResult:
        """Analyze alarm patterns."""
        alarms = context.input_data.get("alarms", [])
        analysis = await self._analyze_alarm_patterns(alarms)

        return SkillResult(
            status=SkillStatus.SUCCESS,
            data={"alarm_analysis": analysis},
            message=f"Analyzed {len(alarms) if isinstance(alarms, list) else 0} alarms",
        )

    async def _correlate_topology(self, context: SkillContext) -> SkillResult:
        """Perform topology correlation analysis."""
        alarms = context.input_data.get("alarms", [])
        topology = context.input_data.get("topology", {})

        # Simple topology correlation
        affected_nodes = set()
        if isinstance(alarms, list):
            for alarm in alarms:
                if isinstance(alarm, dict):
                    source = alarm.get("source", "")
                    affected_nodes.add(source)

        # Find connected components
        nodes = topology.get("nodes", []) if isinstance(topology, dict) else []
        topology.get("edges", []) if isinstance(topology, dict) else []

        correlation = {
            "affected_nodes": list(affected_nodes),
            "total_nodes": len(nodes),
            "propagation_path": [],
            "isolation_points": [],
        }

        return SkillResult(
            status=SkillStatus.SUCCESS,
            data={"topology_correlation": correlation},
            message=f"Correlated {len(affected_nodes)} affected nodes",
        )

    async def _detect_anomalies(self, context: SkillContext) -> SkillResult:
        """Detect time series anomalies."""
        time_series = context.input_data.get("time_series", [])
        analysis = await self._analyze_time_series_anomalies(time_series)

        return SkillResult(
            status=SkillStatus.SUCCESS,
            data={"anomaly_analysis": analysis},
            message=f"Detected {len(analysis.get('anomalies', []))} anomalies",
        )

    async def _localize_fault(self, context: SkillContext) -> SkillResult:
        """Localize fault in the network."""
        context.input_data.get("topology", {})
        alarms = context.input_data.get("alarms", [])

        # Simple fault localization logic
        alarm_sources = []
        if isinstance(alarms, list):
            for alarm in alarms:
                if isinstance(alarm, dict):
                    alarm_sources.append(alarm.get("source", "unknown"))

        # Find most likely fault location
        if alarm_sources:
            from collections import Counter

            location_counts = Counter(alarm_sources)
            most_common = location_counts.most_common(1)
            fault_location = most_common[0][0] if most_common else "unknown"
        else:
            fault_location = "unknown"

        localization = {
            "fault_location": fault_location,
            "confidence": 0.75 if alarm_sources else 0.0,
            "affected_area": alarm_sources,
            "localization_method": "alarm_source_frequency",
        }

        return SkillResult(
            status=SkillStatus.SUCCESS,
            data={"fault_localization": localization},
            message=f"Fault localized to: {fault_location}",
        )

    async def _analyze_alarm_patterns(self, alarms: Any) -> dict[str, Any]:
        """Analyze alarm patterns for diagnosis."""
        if not isinstance(alarms, list):
            return {"total": 0, "by_severity": {}, "clusters": []}

        # Count by severity
        severity_counts: dict[str, int] = {}
        for alarm in alarms:
            if isinstance(alarm, dict):
                severity = alarm.get("level", alarm.get("severity", "unknown"))
                severity_counts[severity] = severity_counts.get(severity, 0) + 1

        # Simple clustering by source
        source_clusters: dict[str, list] = {}
        for alarm in alarms:
            if isinstance(alarm, dict):
                source = alarm.get("source", "unknown")
                if source not in source_clusters:
                    source_clusters[source] = []
                source_clusters[source].append(alarm)

        clusters = [
            {
                "source": source,
                "alarm_count": len(cluster_alarms),
                "severity_distribution": self._count_severities(cluster_alarms),
            }
            for source, cluster_alarms in source_clusters.items()
        ]

        return {
            "total": len(alarms),
            "by_severity": severity_counts,
            "clusters": clusters,
            "noise_rate": self._estimate_noise_rate(alarms),
        }

    async def _analyze_time_series_anomalies(self, time_series: Any) -> dict[str, Any]:
        """Detect anomalies in time series data."""
        if not isinstance(time_series, list):
            return {"anomalies": [], "metrics_analyzed": 0}

        anomalies = []
        for ts in time_series:
            if isinstance(ts, dict):
                values = ts.get("values", [])
                if values and len(values) > 2:
                    # Simple anomaly detection: check for values outside 2 std dev
                    mean = sum(values) / len(values)
                    variance = sum((x - mean) ** 2 for x in values) / len(values)
                    std_dev = variance**0.5

                    for i, value in enumerate(values):
                        if abs(value - mean) > 2 * std_dev:
                            anomalies.append(
                                {
                                    "metric": ts.get("metric", "unknown"),
                                    "index": i,
                                    "value": value,
                                    "expected_range": (mean - 2 * std_dev, mean + 2 * std_dev),
                                }
                            )

        return {
            "anomalies": anomalies,
            "metrics_analyzed": len(time_series),
        }

    async def _perform_topology_correlation(
        self,
        alarm_analysis: dict[str, Any],
        anomaly_analysis: dict[str, Any],
        topology: Any,
    ) -> dict[str, Any]:
        """Correlate findings with topology."""
        hypotheses = []
        affected_equipment = []

        # Extract affected sources from alarm clusters
        clusters = alarm_analysis.get("clusters", [])
        for cluster in clusters:
            affected_equipment.append(cluster.get("source", "unknown"))

            # Generate hypothesis based on cluster characteristics
            if cluster.get("alarm_count", 0) > 3:
                hypotheses.append(
                    {
                        "hypothesis": f"Potential fault at {cluster.get('source', 'unknown')}",
                        "evidence": f"{cluster.get('alarm_count', 0)} alarms from same source",
                        "confidence": min(0.5 + cluster.get("alarm_count", 0) * 0.1, 0.95),
                    }
                )

        # Add anomaly-based hypotheses
        anomalies = anomaly_analysis.get("anomalies", [])
        if anomalies:
            hypotheses.append(
                {
                    "hypothesis": "Time series anomalies detected",
                    "evidence": f"{len(anomalies)} anomalous values detected",
                    "confidence": 0.6,
                }
            )

        # Determine root cause
        root_cause = None
        max_confidence = 0.0
        for h in hypotheses:
            if h.get("confidence", 0) > max_confidence:
                max_confidence = h.get("confidence", 0)
                root_cause = h.get("hypothesis")

        return {
            "hypotheses": hypotheses,
            "root_cause": root_cause,
            "affected_equipment": list(set(affected_equipment)),
            "confidence": max_confidence,
            "recommendations": self._generate_recommendations(hypotheses),
        }

    def _count_severities(self, alarms: list) -> dict[str, int]:
        """Count alarms by severity."""
        counts: dict[str, int] = {}
        for alarm in alarms:
            if isinstance(alarm, dict):
                severity = alarm.get("level", alarm.get("severity", "unknown"))
                counts[severity] = counts.get(severity, 0) + 1
        return counts

    def _estimate_noise_rate(self, alarms: list) -> float:
        """Estimate noise rate in alarms."""
        if not alarms:
            return 0.0

        info_count = sum(
            1 for a in alarms if isinstance(a, dict) and a.get("level", a.get("severity")) == "info"
        )
        return info_count / len(alarms) if alarms else 0.0

    def _determine_severity(
        self,
        alarm_analysis: dict[str, Any],
        anomaly_analysis: dict[str, Any],
    ) -> str:
        """Determine overall severity."""
        by_severity = alarm_analysis.get("by_severity", {})

        if by_severity.get("critical", 0) > 0:
            return "critical"
        elif by_severity.get("error", 0) > 0 or by_severity.get("high", 0) > 0:
            return "high"
        elif by_severity.get("warning", 0) > 0:
            return "medium"
        else:
            return "low"

    def _generate_recommendations(self, hypotheses: list[dict]) -> list[str]:
        """Generate recommendations based on hypotheses."""
        recommendations = []

        if hypotheses:
            recommendations.append("Investigate identified fault locations")
            recommendations.append("Review related equipment status")

            for h in hypotheses:
                if h.get("confidence", 0) > 0.7:
                    recommendations.append(
                        f"Priority: Verify hypothesis - {h.get('hypothesis', 'unknown')}"
                    )

        return recommendations or ["No immediate action required"]
