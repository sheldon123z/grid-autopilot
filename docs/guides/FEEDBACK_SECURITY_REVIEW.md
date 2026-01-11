# Feedback Data Security Review

This document captures the Phase 5 security review for feedback data.

## Data Classification

Feedback records may include:

- Operator comments and corrections (potential PII)
- Session identifiers and task references
- Rejection reasons that could expose operational context

Treat feedback data as **internal operational data** with restricted access.

## Storage & Access

Current implementation writes to:

```
data/feedback/feedback.json
```

Recommended controls:

- Restrict filesystem permissions to service accounts
- Rotate files to long-term storage with access logs
- Enforce least-privilege access in downstream analytics jobs

## Transmission

- Use HTTPS/TLS between frontend and backend services
- Ensure API authentication once integrated with auth gateway

## Retention & Audit

- Default retention: align with regulatory requirements (>= 2 years recommended)
- Maintain audit logs for access to feedback datasets
- Support deletion requests for PII if required by policy

## Recommended Enhancements

1. Encrypt feedback storage at rest (KMS-managed keys)
2. Add PII masking for comments before persistence
3. Implement role-based access for compliance dashboards
4. Integrate with centralized audit logging (OpenTelemetry + SIEM)

## Feature Flag Rollout

Feedback collection can be disabled via:

```bash
export CHAT_FEEDBACK__ENABLED=false
```
