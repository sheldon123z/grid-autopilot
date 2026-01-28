# Fault Collaborative Assistant Specification

## ADDED Requirements

### Requirement: Alarm Semantic Aggregation
The system SHALL aggregate alarms from multiple sources and generate semantic summaries with root cause hypotheses.

#### Scenario: Multi-source alarm aggregation
- **WHEN** multiple alarms arrive within a configurable time window (default: 60 seconds)
- **AND** the alarms share spatial or electrical correlation
- **THEN** the system SHALL group them into a single alarm cluster
- **AND** generate a semantic summary describing the likely fault scenario
- **AND** produce 1-3 ranked root cause hypotheses with confidence scores

#### Scenario: Evidence chain construction
- **WHEN** a root cause hypothesis is generated
- **THEN** the system SHALL construct an evidence chain linking:
  - Triggering alarms (with timestamps)
  - Affected devices (with topology relationships)
  - Supporting measurements (voltage, current, frequency)
  - Historical similar incidents (if available)

#### Scenario: No correlation found
- **WHEN** alarms cannot be correlated
- **THEN** the system SHALL treat them as independent events
- **AND** flag them for individual diagnosis

### Requirement: Disposal Recommendation Generation
The system SHALL generate disposal recommendations based on regulations and historical cases.

#### Scenario: Regulation-based recommendation
- **WHEN** a fault type matches known operation procedures
- **THEN** the system SHALL retrieve relevant regulation sections
- **AND** generate step-by-step disposal recommendations
- **AND** include safety precautions and equipment requirements

#### Scenario: Case-based recommendation
- **WHEN** similar historical cases exist
- **THEN** the system SHALL retrieve the top-3 most similar cases
- **AND** adapt their disposal actions to the current context
- **AND** note differences and lessons learned

#### Scenario: Risk and constraint prompts
- **WHEN** a disposal recommendation is generated
- **THEN** the system SHALL identify:
  - Safety constraints (isolation requirements, sequence dependencies)
  - Resource constraints (personnel, equipment availability)
  - Time constraints (outage windows, restoration deadlines)
- **AND** highlight any conflicts with current constraints
