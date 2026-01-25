"""
Fault diagnosis prompt templates for ISDP LLM Engine.

Provides specialized prompts for analyzing and diagnosing power grid faults,
including alarm correlation, root cause analysis, and impact assessment.
"""

from typing import Optional

from .base import (
    DIAGNOSIS_SYSTEM_PROMPT,
    PromptCategory,
    PromptTemplate,
    PromptVariable,
    VariableType,
)

# Fault analysis template
FAULT_ANALYSIS_TEMPLATE = PromptTemplate(
    name="fault_analysis",
    category=PromptCategory.DIAGNOSIS,
    description="Analyze fault events and determine root cause",
    system_prompt=DIAGNOSIS_SYSTEM_PROMPT,
    template="""Analyze the following fault event and provide diagnosis:

## Fault Event Summary
- Event ID: {event_id}
- Event Type: {event_type}
- Detection Time: {detection_time}
- Location: {fault_location}
- Initial Severity: {initial_severity}

## Alarm Sequence
{alarm_sequence}

## Protection Operations
{protection_operations}

## Equipment Status Before Event
{equipment_status_before}

## Equipment Status After Event
{equipment_status_after}

## Grid Measurements
{grid_measurements}

## Weather Conditions
{weather_conditions}

## Historical Context
{historical_context}

Please provide a comprehensive fault analysis including:
1. Root cause determination with confidence level
2. Event sequence reconstruction
3. Protection system performance assessment
4. Impact assessment on grid operations
5. Recommended immediate actions
6. Long-term corrective actions
7. Lessons learned

Output in JSON format:
```json
{{
  "analysis_id": "",
  "event_id": "",
  "analysis_timestamp": "",
  "root_cause": {{
    "primary_cause": "",
    "contributing_factors": [],
    "confidence_level": 0.0,
    "evidence": []
  }},
  "event_sequence": [
    {{
      "sequence_number": 1,
      "timestamp": "",
      "event": "",
      "equipment": "",
      "significance": ""
    }}
  ],
  "protection_assessment": {{
    "correct_operations": [],
    "incorrect_operations": [],
    "missing_operations": [],
    "timing_analysis": "",
    "recommendations": []
  }},
  "impact_assessment": {{
    "load_lost_mw": 0,
    "customers_affected": 0,
    "duration_minutes": 0,
    "equipment_damage": [],
    "grid_stability_impact": "",
    "economic_impact": ""
  }},
  "immediate_actions": [
    {{
      "priority": "",
      "action": "",
      "responsible": "",
      "deadline": ""
    }}
  ],
  "corrective_actions": [
    {{
      "action": "",
      "timeline": "",
      "resources_required": "",
      "expected_benefit": ""
    }}
  ],
  "lessons_learned": [],
  "similar_historical_events": []
}}
```""",
    variables=[
        PromptVariable(
            name="event_id",
            description="Unique event identifier",
            var_type=VariableType.STRING,
            required=True,
        ),
        PromptVariable(
            name="event_type",
            description="Type of fault event",
            var_type=VariableType.STRING,
            required=True,
            examples=["Line Fault", "Transformer Fault", "Bus Fault", "Generator Trip"],
        ),
        PromptVariable(
            name="detection_time",
            description="Time when fault was detected",
            var_type=VariableType.STRING,
            required=True,
        ),
        PromptVariable(
            name="fault_location",
            description="Location of the fault",
            var_type=VariableType.STRING,
            required=True,
        ),
        PromptVariable(
            name="initial_severity",
            description="Initial severity assessment",
            var_type=VariableType.STRING,
            required=True,
            examples=["Critical", "High", "Medium", "Low"],
        ),
        PromptVariable(
            name="alarm_sequence",
            description="Sequence of alarms with timestamps",
            var_type=VariableType.JSON,
            required=True,
        ),
        PromptVariable(
            name="protection_operations",
            description="Protection relay operations",
            var_type=VariableType.JSON,
            required=True,
        ),
        PromptVariable(
            name="equipment_status_before",
            description="Equipment status before the fault",
            var_type=VariableType.JSON,
            required=True,
        ),
        PromptVariable(
            name="equipment_status_after",
            description="Equipment status after the fault",
            var_type=VariableType.JSON,
            required=True,
        ),
        PromptVariable(
            name="grid_measurements",
            description="Relevant grid measurements",
            var_type=VariableType.JSON,
            required=True,
        ),
        PromptVariable(
            name="weather_conditions",
            description="Weather conditions at time of fault",
            var_type=VariableType.STRING,
            required=False,
            default="Weather data not available",
        ),
        PromptVariable(
            name="historical_context",
            description="Historical context and similar events",
            var_type=VariableType.JSON,
            required=False,
            default="No relevant historical data",
        ),
    ],
    output_format="JSON with comprehensive fault analysis",
    version="1.0.0",
    tags=["diagnosis", "fault", "analysis", "root-cause"],
)


# Alarm correlation template
ALARM_CORRELATION_TEMPLATE = PromptTemplate(
    name="alarm_correlation",
    category=PromptCategory.DIAGNOSIS,
    description="Correlate and analyze multiple alarms to identify root event",
    system_prompt=DIAGNOSIS_SYSTEM_PROMPT,
    template="""Correlate and analyze the following alarm storm:

## Alarm Storm Summary
- Start Time: {storm_start_time}
- End Time: {storm_end_time}
- Total Alarms: {total_alarms}

## Alarm List
{alarm_list}

## Topology Context
{topology_context}

## Equipment Relationships
{equipment_relationships}

## Recent Operations
{recent_operations}

Please analyze the alarms and provide:
1. Root event identification
2. Alarm grouping by cause
3. Primary vs consequential alarm classification
4. Key indicators and patterns
5. Suppression recommendations

Output in JSON format:
```json
{{
  "correlation_id": "",
  "analysis_timestamp": "",
  "storm_duration_seconds": 0,
  "root_event": {{
    "event_type": "",
    "location": "",
    "timestamp": "",
    "confidence": 0.0,
    "supporting_evidence": []
  }},
  "alarm_groups": [
    {{
      "group_id": "",
      "cause": "",
      "alarm_count": 0,
      "alarms": [],
      "is_primary": false
    }}
  ],
  "primary_alarms": [
    {{
      "alarm_id": "",
      "description": "",
      "significance": ""
    }}
  ],
  "consequential_alarms": [],
  "nuisance_alarms": [],
  "patterns_identified": [
    {{
      "pattern": "",
      "occurrences": 0,
      "significance": ""
    }}
  ],
  "suppression_recommendations": [
    {{
      "alarm_type": "",
      "condition": "",
      "reason": ""
    }}
  ],
  "operator_focus_points": []
}}
```""",
    variables=[
        PromptVariable(
            name="storm_start_time",
            description="Alarm storm start time",
            var_type=VariableType.STRING,
            required=True,
        ),
        PromptVariable(
            name="storm_end_time",
            description="Alarm storm end time",
            var_type=VariableType.STRING,
            required=True,
        ),
        PromptVariable(
            name="total_alarms",
            description="Total number of alarms",
            var_type=VariableType.INTEGER,
            required=True,
        ),
        PromptVariable(
            name="alarm_list",
            description="List of alarms with details",
            var_type=VariableType.JSON,
            required=True,
        ),
        PromptVariable(
            name="topology_context",
            description="Grid topology around affected area",
            var_type=VariableType.JSON,
            required=True,
        ),
        PromptVariable(
            name="equipment_relationships",
            description="Relationships between affected equipment",
            var_type=VariableType.JSON,
            required=True,
        ),
        PromptVariable(
            name="recent_operations",
            description="Recent operations in the area",
            var_type=VariableType.JSON,
            required=False,
            default="No recent operations",
        ),
    ],
    output_format="JSON with correlated alarm analysis",
    version="1.0.0",
    tags=["diagnosis", "alarm", "correlation", "storm"],
)


# Equipment condition assessment template
EQUIPMENT_CONDITION_TEMPLATE = PromptTemplate(
    name="equipment_condition",
    category=PromptCategory.DIAGNOSIS,
    description="Assess equipment condition based on monitoring data",
    system_prompt=DIAGNOSIS_SYSTEM_PROMPT,
    template="""Assess the condition of the following equipment:

## Equipment Information
- Equipment ID: {equipment_id}
- Equipment Type: {equipment_type}
- Installation Date: {installation_date}
- Last Maintenance: {last_maintenance}

## Monitoring Data
{monitoring_data}

## Operating History
{operating_history}

## Maintenance History
{maintenance_history}

## Manufacturer Specifications
{manufacturer_specs}

## Industry Benchmarks
{industry_benchmarks}

Please provide a comprehensive condition assessment including:
1. Current condition rating
2. Key health indicators analysis
3. Degradation trends
4. Remaining useful life estimation
5. Risk assessment
6. Maintenance recommendations

Output in JSON format:
```json
{{
  "assessment_id": "",
  "equipment_id": "",
  "assessment_date": "",
  "condition_rating": {{
    "overall": "",
    "score": 0,
    "trend": ""
  }},
  "health_indicators": [
    {{
      "indicator": "",
      "current_value": 0,
      "normal_range": "",
      "status": "",
      "trend": "",
      "significance": ""
    }}
  ],
  "degradation_analysis": {{
    "rate": "",
    "primary_factors": [],
    "acceleration_risk": ""
  }},
  "remaining_useful_life": {{
    "estimate_years": 0,
    "confidence_level": 0.0,
    "limiting_factors": []
  }},
  "risk_assessment": {{
    "failure_probability": "",
    "failure_consequence": "",
    "risk_level": "",
    "risk_factors": []
  }},
  "maintenance_recommendations": [
    {{
      "priority": "",
      "action": "",
      "timeline": "",
      "expected_benefit": "",
      "estimated_cost": ""
    }}
  ],
  "monitoring_recommendations": [],
  "replacement_consideration": {{
    "recommended": false,
    "timing": "",
    "reason": ""
  }}
}}
```""",
    variables=[
        PromptVariable(
            name="equipment_id",
            description="Equipment identifier",
            var_type=VariableType.STRING,
            required=True,
        ),
        PromptVariable(
            name="equipment_type",
            description="Type of equipment",
            var_type=VariableType.STRING,
            required=True,
            examples=["Transformer", "Circuit Breaker", "Cable", "GIS"],
        ),
        PromptVariable(
            name="installation_date",
            description="Equipment installation date",
            var_type=VariableType.STRING,
            required=True,
        ),
        PromptVariable(
            name="last_maintenance",
            description="Date of last maintenance",
            var_type=VariableType.STRING,
            required=True,
        ),
        PromptVariable(
            name="monitoring_data",
            description="Recent monitoring data",
            var_type=VariableType.JSON,
            required=True,
        ),
        PromptVariable(
            name="operating_history",
            description="Equipment operating history",
            var_type=VariableType.JSON,
            required=True,
        ),
        PromptVariable(
            name="maintenance_history",
            description="Maintenance history records",
            var_type=VariableType.JSON,
            required=True,
        ),
        PromptVariable(
            name="manufacturer_specs",
            description="Manufacturer specifications and limits",
            var_type=VariableType.JSON,
            required=False,
            default="Standard equipment specifications",
        ),
        PromptVariable(
            name="industry_benchmarks",
            description="Industry benchmarks for comparison",
            var_type=VariableType.JSON,
            required=False,
            default="Industry standard benchmarks",
        ),
    ],
    output_format="JSON with equipment condition assessment",
    version="1.0.0",
    tags=["diagnosis", "equipment", "condition", "assessment"],
)


# Predictive failure analysis template
PREDICTIVE_FAILURE_TEMPLATE = PromptTemplate(
    name="predictive_failure",
    category=PromptCategory.DIAGNOSIS,
    description="Predict potential equipment failures based on patterns",
    system_prompt=DIAGNOSIS_SYSTEM_PROMPT,
    template="""Analyze the following data for potential failure prediction:

## Equipment Fleet
{equipment_fleet}

## Recent Anomalies
{recent_anomalies}

## Trend Data
{trend_data}

## Environmental Factors
{environmental_factors}

## Loading Patterns
{loading_patterns}

## Similar Equipment Failures
{similar_failures}

Please provide a predictive failure analysis including:
1. Equipment at risk ranking
2. Failure mode predictions
3. Time-to-failure estimates
4. Early warning indicators
5. Preventive action recommendations

Output in JSON format:
```json
{{
  "analysis_id": "",
  "analysis_date": "",
  "prediction_horizon": "",
  "equipment_at_risk": [
    {{
      "equipment_id": "",
      "risk_score": 0,
      "failure_probability_30_days": 0.0,
      "failure_probability_90_days": 0.0,
      "predicted_failure_modes": [],
      "key_indicators": [],
      "recommended_actions": []
    }}
  ],
  "failure_mode_analysis": [
    {{
      "failure_mode": "",
      "affected_equipment_count": 0,
      "likelihood": "",
      "typical_precursors": [],
      "mitigation_strategies": []
    }}
  ],
  "early_warning_indicators": [
    {{
      "indicator": "",
      "threshold": "",
      "current_status": "",
      "equipment_ids": []
    }}
  ],
  "preventive_actions": [
    {{
      "priority": "",
      "action": "",
      "equipment_ids": [],
      "deadline": "",
      "expected_risk_reduction": ""
    }}
  ],
  "monitoring_enhancements": [],
  "fleet_health_summary": {{
    "healthy": 0,
    "watch": 0,
    "warning": 0,
    "critical": 0
  }}
}}
```""",
    variables=[
        PromptVariable(
            name="equipment_fleet",
            description="Equipment fleet information",
            var_type=VariableType.JSON,
            required=True,
        ),
        PromptVariable(
            name="recent_anomalies",
            description="Recent anomalies detected",
            var_type=VariableType.JSON,
            required=True,
        ),
        PromptVariable(
            name="trend_data",
            description="Historical trend data",
            var_type=VariableType.JSON,
            required=True,
        ),
        PromptVariable(
            name="environmental_factors",
            description="Environmental factors",
            var_type=VariableType.JSON,
            required=False,
            default="Standard environmental conditions",
        ),
        PromptVariable(
            name="loading_patterns",
            description="Equipment loading patterns",
            var_type=VariableType.JSON,
            required=False,
            default="Normal loading patterns",
        ),
        PromptVariable(
            name="similar_failures",
            description="Historical similar equipment failures",
            var_type=VariableType.JSON,
            required=False,
            default="No similar failures in database",
        ),
    ],
    output_format="JSON with predictive failure analysis",
    version="1.0.0",
    tags=["diagnosis", "predictive", "failure", "analysis"],
)


# Collection of all diagnosis templates
DIAGNOSIS_TEMPLATES: dict[str, PromptTemplate] = {
    "fault_analysis": FAULT_ANALYSIS_TEMPLATE,
    "alarm_correlation": ALARM_CORRELATION_TEMPLATE,
    "equipment_condition": EQUIPMENT_CONDITION_TEMPLATE,
    "predictive_failure": PREDICTIVE_FAILURE_TEMPLATE,
}


def get_diagnosis_template(name: str) -> Optional[PromptTemplate]:
    """
    Get a diagnosis template by name.

    Args:
        name: Template name

    Returns:
        PromptTemplate if found, None otherwise
    """
    return DIAGNOSIS_TEMPLATES.get(name)


def list_diagnosis_templates() -> list[str]:
    """Get list of available diagnosis template names."""
    return list(DIAGNOSIS_TEMPLATES.keys())
