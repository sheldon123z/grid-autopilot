"""
Scheduling prompt templates for ISDP LLM Engine.

Provides specialized prompts for generating power grid dispatch schedules,
including daily scheduling, maintenance planning, and emergency response.
"""

from typing import Optional

from .base import (
    SCHEDULING_SYSTEM_PROMPT,
    PromptCategory,
    PromptTemplate,
    PromptVariable,
    VariableType,
)

# Daily scheduling template
DAILY_SCHEDULE_TEMPLATE = PromptTemplate(
    name="daily_schedule",
    category=PromptCategory.SCHEDULING,
    description="Generate a daily dispatch schedule for power grid operations",
    system_prompt=SCHEDULING_SYSTEM_PROMPT,
    template="""Generate a daily dispatch schedule for the following conditions:

## Grid Status
- Date: {schedule_date}
- Region: {region}
- Current Grid State: {grid_state}

## Load Forecast
{load_forecast}

## Available Generation
{available_generation}

## Scheduled Maintenance
{maintenance_schedule}

## Constraints
{constraints}

Please generate a detailed dispatch schedule including:
1. Hourly generation dispatch levels
2. Unit commitment decisions (start/stop times)
3. Reserve allocation
4. Tie-line flow schedules
5. Key operational notes and warnings

Output the schedule in JSON format with the following structure:
```json
{{
  "schedule_date": "YYYY-MM-DD",
  "hourly_dispatch": [
    {{
      "hour": 0,
      "generation_units": [{{"unit_id": "", "power_mw": 0, "status": ""}}],
      "total_generation_mw": 0,
      "load_mw": 0,
      "reserve_mw": 0
    }}
  ],
  "unit_commitments": [{{"unit_id": "", "start_time": "", "stop_time": ""}}],
  "tie_line_flows": [{{"line_id": "", "flow_mw": 0, "direction": ""}}],
  "warnings": [],
  "notes": []
}}
```""",
    variables=[
        PromptVariable(
            name="schedule_date",
            description="Date for the schedule (YYYY-MM-DD format)",
            var_type=VariableType.STRING,
            required=True,
            examples=["2024-01-15"],
        ),
        PromptVariable(
            name="region",
            description="Grid region or control area",
            var_type=VariableType.STRING,
            required=True,
            examples=["East China Grid", "华东电网"],
        ),
        PromptVariable(
            name="grid_state",
            description="Current grid operational state",
            var_type=VariableType.STRING,
            required=True,
            examples=["Normal operation", "Alert state - high load"],
        ),
        PromptVariable(
            name="load_forecast",
            description="Hourly load forecast data",
            var_type=VariableType.JSON,
            required=True,
            examples=["[{hour: 0, load_mw: 5000}, ...]"],
        ),
        PromptVariable(
            name="available_generation",
            description="Available generation units and capacities",
            var_type=VariableType.JSON,
            required=True,
            examples=["[{unit_id: 'G1', max_mw: 1000, min_mw: 300}, ...]"],
        ),
        PromptVariable(
            name="maintenance_schedule",
            description="Scheduled maintenance windows",
            var_type=VariableType.JSON,
            required=False,
            default="No scheduled maintenance",
            examples=["[{equipment: 'Line-1', start: '08:00', end: '16:00'}]"],
        ),
        PromptVariable(
            name="constraints",
            description="Operational constraints and limits",
            var_type=VariableType.JSON,
            required=False,
            default="Standard operational constraints apply",
            examples=["Minimum reserve: 500MW, Max ramp rate: 50MW/min"],
        ),
    ],
    output_format="JSON with hourly dispatch, unit commitments, and tie-line flows",
    version="1.0.0",
    tags=["scheduling", "daily", "dispatch", "generation"],
)


# Maintenance schedule template
MAINTENANCE_SCHEDULE_TEMPLATE = PromptTemplate(
    name="maintenance_schedule",
    category=PromptCategory.SCHEDULING,
    description="Plan and schedule maintenance activities for grid equipment",
    system_prompt=SCHEDULING_SYSTEM_PROMPT,
    template="""Plan a maintenance schedule for the following request:

## Maintenance Request
- Equipment: {equipment_id}
- Equipment Type: {equipment_type}
- Maintenance Type: {maintenance_type}
- Requested Window: {requested_window}

## Equipment Information
{equipment_info}

## Grid Conditions
- Current Topology: {topology_info}
- Load Levels: {load_levels}
- Weather Forecast: {weather_forecast}

## Constraints
{constraints}

Please generate a detailed maintenance schedule including:
1. Recommended time window with justification
2. Pre-maintenance preparation steps
3. Isolation and switching sequence
4. Maintenance execution plan
5. Post-maintenance restoration steps
6. Risk assessment and mitigation measures

Output in JSON format:
```json
{{
  "maintenance_id": "",
  "equipment_id": "",
  "recommended_window": {{
    "start": "YYYY-MM-DD HH:MM",
    "end": "YYYY-MM-DD HH:MM",
    "duration_hours": 0
  }},
  "preparation_steps": [],
  "isolation_sequence": [],
  "execution_plan": [],
  "restoration_sequence": [],
  "risk_assessment": {{
    "identified_risks": [],
    "mitigation_measures": [],
    "contingency_plan": ""
  }},
  "resource_requirements": {{
    "personnel": [],
    "equipment": [],
    "materials": []
  }},
  "approval_requirements": []
}}
```""",
    variables=[
        PromptVariable(
            name="equipment_id",
            description="Equipment identifier",
            var_type=VariableType.STRING,
            required=True,
            examples=["T1-220kV-Main", "CB-110kV-Bay5"],
        ),
        PromptVariable(
            name="equipment_type",
            description="Type of equipment",
            var_type=VariableType.STRING,
            required=True,
            examples=["Transformer", "Circuit Breaker", "Transmission Line"],
        ),
        PromptVariable(
            name="maintenance_type",
            description="Type of maintenance activity",
            var_type=VariableType.STRING,
            required=True,
            examples=["Preventive", "Corrective", "Overhaul", "Testing"],
        ),
        PromptVariable(
            name="requested_window",
            description="Requested maintenance time window",
            var_type=VariableType.STRING,
            required=True,
            examples=["2024-01-20 to 2024-01-25"],
        ),
        PromptVariable(
            name="equipment_info",
            description="Detailed equipment information",
            var_type=VariableType.JSON,
            required=True,
        ),
        PromptVariable(
            name="topology_info",
            description="Grid topology around the equipment",
            var_type=VariableType.JSON,
            required=True,
        ),
        PromptVariable(
            name="load_levels",
            description="Expected load levels during maintenance window",
            var_type=VariableType.JSON,
            required=True,
        ),
        PromptVariable(
            name="weather_forecast",
            description="Weather forecast for maintenance period",
            var_type=VariableType.STRING,
            required=False,
            default="Normal weather conditions expected",
        ),
        PromptVariable(
            name="constraints",
            description="Operational and safety constraints",
            var_type=VariableType.JSON,
            required=False,
            default="Standard safety and operational constraints",
        ),
    ],
    output_format="JSON with maintenance schedule and resource requirements",
    version="1.0.0",
    tags=["scheduling", "maintenance", "planning", "outage"],
)


# Emergency response schedule template
EMERGENCY_RESPONSE_TEMPLATE = PromptTemplate(
    name="emergency_response",
    category=PromptCategory.SCHEDULING,
    description="Generate emergency response schedule for grid incidents",
    system_prompt=SCHEDULING_SYSTEM_PROMPT,
    template="""Generate an emergency response schedule for the following incident:

## Incident Details
- Incident Type: {incident_type}
- Location: {incident_location}
- Time Detected: {detection_time}
- Severity: {severity}
- Current Impact: {current_impact}

## Affected Equipment
{affected_equipment}

## Current Grid State
{grid_state}

## Available Resources
{available_resources}

Please generate an immediate response schedule including:
1. Immediate actions (within 5 minutes)
2. Short-term actions (within 1 hour)
3. Medium-term actions (within 4 hours)
4. Communication and escalation plan
5. Load management actions if needed
6. Restoration sequence

Output in JSON format:
```json
{{
  "incident_id": "",
  "response_priority": "",
  "immediate_actions": [
    {{
      "action_id": "",
      "description": "",
      "responsible": "",
      "deadline_minutes": 0,
      "status": "pending"
    }}
  ],
  "short_term_actions": [],
  "medium_term_actions": [],
  "communication_plan": {{
    "notifications": [],
    "escalation_triggers": [],
    "reporting_schedule": []
  }},
  "load_management": {{
    "required": false,
    "actions": []
  }},
  "restoration_sequence": [],
  "estimated_restoration_time": ""
}}
```""",
    variables=[
        PromptVariable(
            name="incident_type",
            description="Type of grid incident",
            var_type=VariableType.STRING,
            required=True,
            examples=["Transformer Fault", "Line Trip", "Generator Trip", "Voltage Collapse"],
        ),
        PromptVariable(
            name="incident_location",
            description="Location of the incident",
            var_type=VariableType.STRING,
            required=True,
            examples=["Substation A - 220kV Section"],
        ),
        PromptVariable(
            name="detection_time",
            description="Time when incident was detected",
            var_type=VariableType.STRING,
            required=True,
            examples=["2024-01-15 14:30:00"],
        ),
        PromptVariable(
            name="severity",
            description="Incident severity level",
            var_type=VariableType.STRING,
            required=True,
            examples=["Critical", "High", "Medium", "Low"],
        ),
        PromptVariable(
            name="current_impact",
            description="Current impact on grid operations",
            var_type=VariableType.STRING,
            required=True,
            examples=["500MW load lost, N-1 violation on Line-2"],
        ),
        PromptVariable(
            name="affected_equipment",
            description="List of affected equipment",
            var_type=VariableType.JSON,
            required=True,
        ),
        PromptVariable(
            name="grid_state",
            description="Current grid operational state",
            var_type=VariableType.JSON,
            required=True,
        ),
        PromptVariable(
            name="available_resources",
            description="Available response resources",
            var_type=VariableType.JSON,
            required=False,
            default="Standard response resources available",
        ),
    ],
    output_format="JSON with prioritized response actions and restoration plan",
    version="1.0.0",
    tags=["scheduling", "emergency", "response", "incident"],
)


# Load balancing schedule template
LOAD_BALANCING_TEMPLATE = PromptTemplate(
    name="load_balancing",
    category=PromptCategory.SCHEDULING,
    description="Generate load balancing and power flow optimization schedule",
    system_prompt=SCHEDULING_SYSTEM_PROMPT,
    template="""Generate a load balancing schedule for the following conditions:

## Current State
- Timestamp: {timestamp}
- Total Load: {total_load} MW
- Total Generation: {total_generation} MW

## Bus Load Distribution
{bus_loads}

## Generator Status
{generator_status}

## Transmission Line Loading
{line_loading}

## Voltage Conditions
{voltage_conditions}

## Objectives
{objectives}

Please generate an optimized load balancing schedule including:
1. Generation redispatch recommendations
2. Reactive power adjustments
3. Transformer tap changes
4. Switching actions if needed
5. Expected improvement metrics

Output in JSON format:
```json
{{
  "optimization_timestamp": "",
  "generation_redispatch": [
    {{
      "generator_id": "",
      "current_mw": 0,
      "target_mw": 0,
      "ramp_rate_mw_per_min": 0
    }}
  ],
  "reactive_adjustments": [
    {{
      "device_id": "",
      "device_type": "",
      "current_mvar": 0,
      "target_mvar": 0
    }}
  ],
  "tap_changes": [
    {{
      "transformer_id": "",
      "current_tap": 0,
      "target_tap": 0
    }}
  ],
  "switching_actions": [],
  "expected_improvements": {{
    "loss_reduction_mw": 0,
    "voltage_improvement": "",
    "loading_improvement": ""
  }},
  "implementation_sequence": []
}}
```""",
    variables=[
        PromptVariable(
            name="timestamp",
            description="Current timestamp",
            var_type=VariableType.STRING,
            required=True,
        ),
        PromptVariable(
            name="total_load",
            description="Total system load in MW",
            var_type=VariableType.FLOAT,
            required=True,
        ),
        PromptVariable(
            name="total_generation",
            description="Total system generation in MW",
            var_type=VariableType.FLOAT,
            required=True,
        ),
        PromptVariable(
            name="bus_loads",
            description="Load distribution by bus",
            var_type=VariableType.JSON,
            required=True,
        ),
        PromptVariable(
            name="generator_status",
            description="Generator operating status and limits",
            var_type=VariableType.JSON,
            required=True,
        ),
        PromptVariable(
            name="line_loading",
            description="Transmission line loading percentages",
            var_type=VariableType.JSON,
            required=True,
        ),
        PromptVariable(
            name="voltage_conditions",
            description="Voltage levels at key buses",
            var_type=VariableType.JSON,
            required=True,
        ),
        PromptVariable(
            name="objectives",
            description="Optimization objectives and priorities",
            var_type=VariableType.STRING,
            required=False,
            default="Minimize losses while maintaining voltage and thermal limits",
        ),
    ],
    output_format="JSON with redispatch and adjustment recommendations",
    version="1.0.0",
    tags=["scheduling", "optimization", "load-balancing", "dispatch"],
)


# Collection of all scheduling templates
SCHEDULING_TEMPLATES: dict[str, PromptTemplate] = {
    "daily_schedule": DAILY_SCHEDULE_TEMPLATE,
    "maintenance_schedule": MAINTENANCE_SCHEDULE_TEMPLATE,
    "emergency_response": EMERGENCY_RESPONSE_TEMPLATE,
    "load_balancing": LOAD_BALANCING_TEMPLATE,
}


def get_scheduling_template(name: str) -> Optional[PromptTemplate]:
    """
    Get a scheduling template by name.

    Args:
        name: Template name

    Returns:
        PromptTemplate if found, None otherwise
    """
    return SCHEDULING_TEMPLATES.get(name)


def list_scheduling_templates() -> list[str]:
    """Get list of available scheduling template names."""
    return list(SCHEDULING_TEMPLATES.keys())
