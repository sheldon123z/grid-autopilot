"""
Ticket generation prompt templates for ISDP LLM Engine.

Provides specialized prompts for generating power grid operation tickets,
including switching orders, work permits, and equipment operation tickets.
"""

from typing import Optional

from .base import (
    TICKET_SYSTEM_PROMPT,
    PromptCategory,
    PromptTemplate,
    PromptVariable,
    VariableType,
)

# Switching order ticket template
SWITCHING_ORDER_TEMPLATE = PromptTemplate(
    name="switching_order",
    category=PromptCategory.TICKET,
    description="Generate switching order for equipment state changes",
    system_prompt=TICKET_SYSTEM_PROMPT,
    template="""Generate a switching order ticket for the following operation:

## Operation Request
- Purpose: {operation_purpose}
- Equipment: {equipment_id}
- Target State: {target_state}
- Scheduled Time: {scheduled_time}

## Equipment Information
{equipment_info}

## Current State
{current_state}

## Related Equipment
{related_equipment}

## Safety Requirements
{safety_requirements}

Please generate a complete switching order including:
1. Pre-operation checks and verifications
2. Step-by-step switching sequence
3. State verification at each step
4. Safety interlocks and warnings
5. Post-operation verification
6. Approval and signature requirements

Output in JSON format:
```json
{{
  "ticket_type": "switching_order",
  "ticket_number": "",
  "equipment_id": "",
  "operation_purpose": "",
  "scheduled_time": "",
  "pre_operation_checks": [
    {{
      "check_id": "",
      "description": "",
      "expected_result": "",
      "verification_method": ""
    }}
  ],
  "switching_steps": [
    {{
      "step_number": 1,
      "action": "",
      "equipment": "",
      "expected_indication": "",
      "safety_notes": "",
      "executed_by": "",
      "verified_by": "",
      "timestamp": ""
    }}
  ],
  "post_operation_verification": [],
  "safety_warnings": [],
  "approval_chain": [
    {{
      "role": "",
      "name": "",
      "signature": "",
      "timestamp": ""
    }}
  ],
  "emergency_contacts": [],
  "rollback_procedure": []
}}
```""",
    variables=[
        PromptVariable(
            name="operation_purpose",
            description="Purpose of the switching operation",
            var_type=VariableType.STRING,
            required=True,
            examples=["Maintenance isolation", "Restoration after maintenance", "Load transfer"],
        ),
        PromptVariable(
            name="equipment_id",
            description="Primary equipment identifier",
            var_type=VariableType.STRING,
            required=True,
            examples=["CB-220kV-Bay3", "DS-110kV-Section2"],
        ),
        PromptVariable(
            name="target_state",
            description="Target state after operation",
            var_type=VariableType.STRING,
            required=True,
            examples=["Open", "Closed", "Isolated", "Energized"],
        ),
        PromptVariable(
            name="scheduled_time",
            description="Scheduled execution time",
            var_type=VariableType.STRING,
            required=True,
            examples=["2024-01-15 08:00"],
        ),
        PromptVariable(
            name="equipment_info",
            description="Detailed equipment information",
            var_type=VariableType.JSON,
            required=True,
        ),
        PromptVariable(
            name="current_state",
            description="Current equipment and system state",
            var_type=VariableType.JSON,
            required=True,
        ),
        PromptVariable(
            name="related_equipment",
            description="Related equipment that may be affected",
            var_type=VariableType.JSON,
            required=True,
        ),
        PromptVariable(
            name="safety_requirements",
            description="Safety requirements and precautions",
            var_type=VariableType.JSON,
            required=False,
            default="Standard safety procedures apply",
        ),
    ],
    output_format="JSON with complete switching order steps and verifications",
    version="1.0.0",
    tags=["ticket", "switching", "operation", "order"],
)


# Work permit template
WORK_PERMIT_TEMPLATE = PromptTemplate(
    name="work_permit",
    category=PromptCategory.TICKET,
    description="Generate work permit for maintenance activities",
    system_prompt=TICKET_SYSTEM_PROMPT,
    template="""Generate a work permit for the following maintenance activity:

## Work Request
- Work Description: {work_description}
- Equipment: {equipment_id}
- Work Type: {work_type}
- Work Duration: {work_duration}
- Requested By: {requester}

## Work Location
{work_location}

## Isolation Requirements
{isolation_requirements}

## Hazard Assessment
{hazard_assessment}

## Personnel
{personnel}

Please generate a complete work permit including:
1. Isolation and grounding requirements
2. Safety barriers and access control
3. Personal protective equipment (PPE) requirements
4. Hazard warnings and precautions
5. Communication requirements
6. Permit validity and renewal conditions
7. Permit release procedure

Output in JSON format:
```json
{{
  "permit_type": "work_permit",
  "permit_number": "",
  "work_description": "",
  "equipment_id": "",
  "work_location": "",
  "validity": {{
    "start_time": "",
    "end_time": "",
    "renewable": false,
    "max_extensions": 0
  }},
  "isolation_requirements": [
    {{
      "isolation_point": "",
      "method": "",
      "lock_number": "",
      "verified_by": ""
    }}
  ],
  "grounding_requirements": [
    {{
      "location": "",
      "grounding_set_number": "",
      "installed_by": "",
      "verified_by": ""
    }}
  ],
  "safety_barriers": [],
  "ppe_requirements": [],
  "hazard_warnings": [],
  "personnel_authorized": [
    {{
      "name": "",
      "role": "",
      "contact": ""
    }}
  ],
  "communication_plan": {{
    "primary_contact": "",
    "emergency_contact": "",
    "check_in_frequency": ""
  }},
  "permit_holder": "",
  "issuing_authority": "",
  "release_procedure": [],
  "signatures": {{
    "requested_by": "",
    "issued_by": "",
    "accepted_by": "",
    "released_by": ""
  }}
}}
```""",
    variables=[
        PromptVariable(
            name="work_description",
            description="Description of the work to be performed",
            var_type=VariableType.STRING,
            required=True,
            examples=["Transformer oil sampling", "Circuit breaker maintenance"],
        ),
        PromptVariable(
            name="equipment_id",
            description="Equipment identifier for work",
            var_type=VariableType.STRING,
            required=True,
        ),
        PromptVariable(
            name="work_type",
            description="Type of work activity",
            var_type=VariableType.STRING,
            required=True,
            examples=["Electrical work", "Mechanical work", "Testing", "Inspection"],
        ),
        PromptVariable(
            name="work_duration",
            description="Expected work duration",
            var_type=VariableType.STRING,
            required=True,
            examples=["4 hours", "2 days"],
        ),
        PromptVariable(
            name="requester",
            description="Person requesting the work",
            var_type=VariableType.STRING,
            required=True,
        ),
        PromptVariable(
            name="work_location",
            description="Detailed work location information",
            var_type=VariableType.JSON,
            required=True,
        ),
        PromptVariable(
            name="isolation_requirements",
            description="Required isolation points and methods",
            var_type=VariableType.JSON,
            required=True,
        ),
        PromptVariable(
            name="hazard_assessment",
            description="Hazard assessment results",
            var_type=VariableType.JSON,
            required=True,
        ),
        PromptVariable(
            name="personnel",
            description="Personnel involved in the work",
            var_type=VariableType.JSON,
            required=True,
        ),
    ],
    output_format="JSON with complete work permit details",
    version="1.0.0",
    tags=["ticket", "permit", "work", "safety"],
)


# Equipment operation ticket template
EQUIPMENT_OPERATION_TEMPLATE = PromptTemplate(
    name="equipment_operation",
    category=PromptCategory.TICKET,
    description="Generate equipment operation ticket for routine operations",
    system_prompt=TICKET_SYSTEM_PROMPT,
    template="""Generate an equipment operation ticket for the following operation:

## Operation Details
- Operation Type: {operation_type}
- Equipment: {equipment_id}
- Equipment Type: {equipment_type}
- Operation Parameters: {operation_parameters}
- Scheduled Time: {scheduled_time}

## Current Equipment Status
{current_status}

## Prerequisites
{prerequisites}

## Safety Interlocks
{safety_interlocks}

Please generate an operation ticket including:
1. Operation procedure with detailed steps
2. Parameter verification points
3. Normal and abnormal indications
4. Emergency stop procedures
5. Recording requirements

Output in JSON format:
```json
{{
  "ticket_type": "equipment_operation",
  "ticket_number": "",
  "equipment_id": "",
  "equipment_type": "",
  "operation_type": "",
  "scheduled_time": "",
  "prerequisites": [
    {{
      "requirement": "",
      "verified": false,
      "verified_by": ""
    }}
  ],
  "operation_procedure": [
    {{
      "step_number": 1,
      "action": "",
      "parameters": {{}},
      "expected_response": "",
      "timeout_seconds": 0,
      "verification_required": true
    }}
  ],
  "parameter_checks": [
    {{
      "parameter": "",
      "expected_value": "",
      "tolerance": "",
      "actual_value": "",
      "status": ""
    }}
  ],
  "normal_indications": [],
  "abnormal_indications": [
    {{
      "indication": "",
      "possible_cause": "",
      "immediate_action": ""
    }}
  ],
  "emergency_stop_procedure": [],
  "recording_requirements": [],
  "operator": "",
  "supervisor": "",
  "completion_time": "",
  "final_status": ""
}}
```""",
    variables=[
        PromptVariable(
            name="operation_type",
            description="Type of operation",
            var_type=VariableType.STRING,
            required=True,
            examples=["Start", "Stop", "Adjust", "Test", "Reset"],
        ),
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
            examples=["Generator", "Transformer", "Reactor", "Capacitor Bank"],
        ),
        PromptVariable(
            name="operation_parameters",
            description="Parameters for the operation",
            var_type=VariableType.JSON,
            required=True,
        ),
        PromptVariable(
            name="scheduled_time",
            description="Scheduled execution time",
            var_type=VariableType.STRING,
            required=True,
        ),
        PromptVariable(
            name="current_status",
            description="Current equipment status",
            var_type=VariableType.JSON,
            required=True,
        ),
        PromptVariable(
            name="prerequisites",
            description="Prerequisites for the operation",
            var_type=VariableType.JSON,
            required=False,
            default="Standard prerequisites apply",
        ),
        PromptVariable(
            name="safety_interlocks",
            description="Safety interlocks and conditions",
            var_type=VariableType.JSON,
            required=False,
            default="Standard safety interlocks apply",
        ),
    ],
    output_format="JSON with complete operation procedure and verifications",
    version="1.0.0",
    tags=["ticket", "equipment", "operation", "procedure"],
)


# Protection setting change ticket template
PROTECTION_SETTING_TEMPLATE = PromptTemplate(
    name="protection_setting",
    category=PromptCategory.TICKET,
    description="Generate ticket for protection relay setting changes",
    system_prompt=TICKET_SYSTEM_PROMPT,
    template="""Generate a protection setting change ticket for the following request:

## Setting Change Request
- Equipment: {equipment_id}
- Protection Device: {protection_device}
- Change Type: {change_type}
- Reason: {change_reason}

## Current Settings
{current_settings}

## Proposed Settings
{proposed_settings}

## System Conditions
{system_conditions}

## Coordination Study Reference
{coordination_reference}

Please generate a protection setting change ticket including:
1. Setting verification procedure
2. Pre-change testing requirements
3. Step-by-step setting change procedure
4. Post-change verification and testing
5. Rollback procedure
6. Documentation requirements

Output in JSON format:
```json
{{
  "ticket_type": "protection_setting",
  "ticket_number": "",
  "protection_device": "",
  "equipment_id": "",
  "change_reason": "",
  "coordination_study": "",
  "current_settings": {{}},
  "proposed_settings": {{}},
  "pre_change_tests": [
    {{
      "test_id": "",
      "description": "",
      "expected_result": "",
      "actual_result": "",
      "status": ""
    }}
  ],
  "setting_procedure": [
    {{
      "step": 1,
      "parameter": "",
      "old_value": "",
      "new_value": "",
      "verification": ""
    }}
  ],
  "post_change_tests": [],
  "commissioning_tests": [],
  "rollback_procedure": [],
  "documentation": {{
    "coordination_study_number": "",
    "approval_reference": "",
    "as_built_drawings": []
  }},
  "approvals": [
    {{
      "role": "",
      "name": "",
      "date": "",
      "comments": ""
    }}
  ]
}}
```""",
    variables=[
        PromptVariable(
            name="equipment_id",
            description="Protected equipment identifier",
            var_type=VariableType.STRING,
            required=True,
        ),
        PromptVariable(
            name="protection_device",
            description="Protection device identifier",
            var_type=VariableType.STRING,
            required=True,
            examples=["Relay-87T-1", "Relay-21-Line1"],
        ),
        PromptVariable(
            name="change_type",
            description="Type of setting change",
            var_type=VariableType.STRING,
            required=True,
            examples=["Pickup adjustment", "Time delay change", "Zone extension"],
        ),
        PromptVariable(
            name="change_reason",
            description="Reason for the setting change",
            var_type=VariableType.STRING,
            required=True,
        ),
        PromptVariable(
            name="current_settings",
            description="Current protection settings",
            var_type=VariableType.JSON,
            required=True,
        ),
        PromptVariable(
            name="proposed_settings",
            description="Proposed new settings",
            var_type=VariableType.JSON,
            required=True,
        ),
        PromptVariable(
            name="system_conditions",
            description="Current system operating conditions",
            var_type=VariableType.JSON,
            required=True,
        ),
        PromptVariable(
            name="coordination_reference",
            description="Reference to coordination study",
            var_type=VariableType.STRING,
            required=False,
            default="Per coordination study requirements",
        ),
    ],
    output_format="JSON with protection setting change procedure",
    version="1.0.0",
    tags=["ticket", "protection", "settings", "relay"],
)


# Collection of all ticket templates
TICKET_TEMPLATES: dict[str, PromptTemplate] = {
    "switching_order": SWITCHING_ORDER_TEMPLATE,
    "work_permit": WORK_PERMIT_TEMPLATE,
    "equipment_operation": EQUIPMENT_OPERATION_TEMPLATE,
    "protection_setting": PROTECTION_SETTING_TEMPLATE,
}


def get_ticket_template(name: str) -> Optional[PromptTemplate]:
    """
    Get a ticket template by name.

    Args:
        name: Template name

    Returns:
        PromptTemplate if found, None otherwise
    """
    return TICKET_TEMPLATES.get(name)


def list_ticket_templates() -> list[str]:
    """Get list of available ticket template names."""
    return list(TICKET_TEMPLATES.keys())
