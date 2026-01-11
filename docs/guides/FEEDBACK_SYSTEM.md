# Feedback System User Guide

This guide describes how operators provide feedback on agent outputs and how
the feedback loop integrates with Phase 5.

## Operator Workflow

1. Respond to an assistant message in the chat sidebar.
2. Use the feedback widget to:
   - Give a 1–5 star rating
   - Select quick tags (helpful, incorrect, incomplete, slow)
   - Add optional comments
3. For corrections, choose **提出修正** and submit the corrected text.
4. For explicit rejection, choose **拒绝建议** and capture the reason.

Feedback is optional and non-blocking.

## Compliance Dashboard

Visit `/isdp/compliance` to monitor feedback metrics and recent entries.

Metrics shown:

- Total feedback volume
- Average rating
- Correction rate
- Rejection rate

## Backend Endpoints

Feedback endpoints live under `/api/v1/feedback`:

- `POST /rating`
- `POST /correction`
- `POST /rejection`
- `GET /summary`
- `GET /recent`

By default, feedback is stored in `data/feedback/feedback.json`.

## Feature Flag

Disable feedback collection by setting:

```bash
export CHAT_FEEDBACK__ENABLED=false
```
