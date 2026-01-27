---
name: docs-sync
description: This skill should be used when the user asks to "sync documentation", "update docs from code", "check documentation consistency", "refresh documentation", or mentions "code-doc sync". Provides mapping rules and update templates for Grid AutoPilot documentation synchronization.
version: 1.0.0
---

# Documentation Synchronization Skill

Provide guidance for synchronizing Grid AutoPilot project documentation with code changes.

## Purpose

Ensure consistency between code configurations (ports, commands, APIs) and their documentation across multiple files in the project.

## Key Documentation Files

### Primary Documents (Must Stay Updated)

| Document | Content | Update Trigger |
|----------|---------|----------------|
| `docs/reference/service-ports.md` | Authoritative port reference | Port changes |
| `docs/operations/operations-manual.md` | Operations guide | Port/command changes |
| `docs/guides/quickstart.md` | Getting started guide | Command/setup changes |
| `CLAUDE.md` | Project overview & service list | Service add/remove/port |
| `docs/api/api-specification.md` | API documentation | Route changes |

### Code Configuration Sources

| Location | Pattern | Content |
|----------|---------|---------|
| `services/*/config.py` | `port.*Field.*default=\d+` | Service port definitions |
| `services/*/*/config.py` | Same pattern | Nested service configs |
| `Makefile` | Target definitions | Build/run commands |
| `scripts/*.sh` | Script files | Startup scripts |
| `services/*/main.py` | `app.include_router` | API route prefixes |

## Mapping Rules

### Port Configuration Mapping

Code pattern → Document sections:

```
services/isdp/chat/config.py:port=8102
  ↓ Updates:
  - docs/reference/service-ports.md: ISDP Services table
  - CLAUDE.md: 服务清单 table
  - docs/operations/operations-manual.md: Port list

services/fcds/*/config.py:port=81XX
  ↓ Updates:
  - docs/reference/service-ports.md: FCDS Services table
  - CLAUDE.md: 服务清单 table

services/gmcp/*/config.py:port=82XX
  ↓ Updates:
  - docs/reference/service-ports.md: GMCP Services table
  - CLAUDE.md: 服务清单 table
```

### Table Update Patterns

For Markdown tables, match and update specific cells:

```markdown
# Before
| Port | Service | Description |
|------|---------|-------------|
| 8020 | fcds-alarm | Alarm fusion |

# After (port changed to 8104)
| Port | Service | Description |
|------|---------|-------------|
| 8104 | fcds-alarm | Alarm fusion |
```

Use Edit tool with precise old_string matching the entire row.

## Update Process

### Step 1: Detection

Run detection script or use Grep:
```bash
# Find all port configurations
grep -r "port.*=.*8\d{3}" services/*/config.py
```

### Step 2: Comparison

Build comparison matrix between code and docs:
- Extract ports from config.py files
- Parse port tables from documentation
- Identify mismatches

### Step 3: Update

For each mismatch, use Edit tool:
```
old_string: "| 8020 | fcds-alarm |"
new_string: "| 8104 | fcds-alarm |"
```

### Step 4: Verification

After updates, re-run detection to confirm consistency.

## Additional Resources

### Reference Files

For detailed patterns and templates:
- **`references/mapping-rules.md`** - Complete code-to-doc mapping rules
- **`references/templates.md`** - Document section update templates

### Utility Scripts

For automated detection:
- **`scripts/detect-changes.sh`** - Detect code-doc discrepancies

## Common Update Scenarios

### Scenario 1: Service Port Change

When a service port changes in config.py:
1. Update `docs/reference/service-ports.md` - main port table
2. Update `CLAUDE.md` - service list table
3. Update `docs/operations/operations-manual.md` - if port listed there
4. Update any API documentation referencing the port

### Scenario 2: New Service Added

When a new service is added:
1. Add row to `docs/reference/service-ports.md`
2. Add row to `CLAUDE.md` service list
3. Update `docs/guides/quickstart.md` if startup instructions needed
4. Add API documentation if service has endpoints

### Scenario 3: Startup Command Change

When Makefile targets or scripts change:
1. Update `docs/guides/quickstart.md` - command examples
2. Update `docs/reference/service-ports.md` - Starting Services section
3. Update any deployment documentation

## Best Practices

1. **Always preview before updating** - Generate diff before applying changes
2. **Update authoritative source first** - `service-ports.md` is the source of truth for ports
3. **Batch related updates** - Update all affected documents in one session
4. **Verify after update** - Re-run detection to confirm consistency
5. **Commit atomically** - Group related documentation updates in single commit
