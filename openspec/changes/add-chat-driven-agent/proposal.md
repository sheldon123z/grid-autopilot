# Change: Add Chat-Driven Agent System

## Why

The current Grid AutoPilot system has powerful backend services (GMCP, ISDP, FCDS) but lacks a unified way for users to interact with these services through natural language. Users currently need to navigate between different UI panels and manually invoke APIs. This creates friction and prevents the system from delivering its full value as an autonomous scheduling assistant.

By implementing a Chat-Driven Agent system, users can:
- Issue natural language commands that are automatically routed to the correct backend service
- Receive structured UI cards (tasks, plans, diagnostics, tickets) as responses
- Monitor execution progress in real-time via SSE/WebSocket
- Use quick action buttons for common workflows without typing

## What Changes

### Core Agent Architecture
- Add LangGraph-based orchestration layer with state machine (route → plan → execute → observe → format → deliver)
- Implement Router Agent for intent classification and module routing (GMCP/ISDP/FCDS)
- Implement Module Agents connecting to existing autopilot agents (diagnosis_agent_v2, scheduling_agent_v2, decision_agent_v2)
- Add Formatter Agent for converting tool results to UI cards

### Tool Integration
- Create GridToolRegistry wrapping 55+ backend API endpoints as LangGraph tools
- Implement HTTP/gRPC tool adapters with retry policies
- Add tool execution monitoring and tracing

### Prompt System
- Implement hierarchical prompt structure (Global → Router → Module → Playbook → Tool → Formatter)
- Create 15+ standard Playbooks for common workflows
- Add dynamic prompt composition with Jinja2 templating

### Frontend Components
- Implement 10+ card types (TaskCard, PlanCard, DiagnosisCard, RiskAssessmentCard, TicketDraftCard, etc.)
- Add QuickActionBar with 70+ module-specific quick actions
- Implement ExecutionPanel for real-time execution monitoring
- Add WebSocket integration for live updates

### API Extensions
- Add execution control endpoints (pause/resume/cancel)
- Extend SSE streaming to include tool execution events
- Add agent execution state persistence

## Impact

- **Affected specs**: New capability (chat-agent)
- **Affected code**:
  - `services/isdp/chat/` - Main agent orchestration
  - `shared/agent/` - Core agent framework (already exists, will be extended)
  - `services/isdp/human-ai/frontend/` - UI components
  - `prompts/` - Prompt templates (already exists)
- **Dependencies**:
  - All GMCP/ISDP/FCDS services (read-only tool access)
  - PostgreSQL (session persistence)
  - LangGraph, LangChain libraries
- **Risk level**: Medium - integrates with existing services but doesn't modify them
- **Testing scope**:
  - Unit tests for agent nodes and tools
  - Integration tests for end-to-end flows
  - Frontend component tests
