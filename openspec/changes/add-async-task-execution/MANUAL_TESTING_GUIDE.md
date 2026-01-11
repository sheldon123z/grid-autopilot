# Manual Testing Guide for Async Task Execution

This guide provides step-by-step instructions to manually verify the async task execution feature and frontend integration.

## Prerequisites

1. **Backend services running**:
   ```bash
   # Start the chat service (if not already running)
   cd services/isdp/chat
   python main.py
   ```

2. **Frontend application running**:
   ```bash
   # Start the frontend dev server
   cd frontend
   npm run dev
   ```

3. **Autopilot service running** (for autopilot task tests):
   ```bash
   # Start the autopilot service
   cd services/isdp/autopilot
   python main.py
   ```

## Test Scenario 1: Chat Agent Background Execution

### Objective
Verify that users can start a chat execution in background mode, leave the chat interface, and still monitor execution progress.

### Steps

1. **Navigate to the Chat Interface**
   - Open the application in your browser
   - Go to `/isdp/llm-assistant` or click "LLM Assistant" in the sidebar

2. **Start a Background Execution**
   - In the chat input, type a task that will take some time to execute, for example:
     ```
     分析最近的告警数据并生成故障诊断报告
     ```
   - Look for a button or option to "Run in Background" (if implemented in UI)
   - Alternatively, the execution will start in background mode automatically
   - You should see a confirmation message with the execution ID

3. **Navigate Away from Chat**
   - Click on "Execution Center" in the header navigation or go to `/isdp/executions`
   - You should see your task listed in the execution list

4. **Verify Status Updates**
   - The execution should show:
     - Status badge (Running, Executing, Planning, etc.)
     - Progress bar with percentage
     - Current step information
     - Last updated timestamp
   - **Wait for updates**: The list auto-refreshes every 8 seconds
   - Verify that the progress updates without manual refresh

5. **View Execution Detail**
   - Click on the execution in the list
   - The detail panel should show:
     - Full execution summary
     - Progress information
     - Timeline (if available)
     - Event stream (last 10 events)
     - Output cards (when available)
     - Errors (if any)

6. **Verify Notifications**
   - Click the bell icon in the header
   - When the execution completes, you should see a notification:
     - "Execution completed successfully" (for success)
     - "Execution failed. Review the details for next steps." (for failure)
   - Click the notification to navigate back to the execution detail

### Expected Results

- ✅ Execution starts and returns execution ID immediately
- ✅ Execution appears in Execution Center list
- ✅ Progress updates automatically (8-second polling interval)
- ✅ Detail view shows real-time progress and events
- ✅ Notification appears when execution completes/fails
- ✅ Source label shows "Chat Agent"

### API Endpoints Tested

- `POST /api/v1/agent/executions/async` - Start background execution
- `GET /api/v1/agent/executions/` - List executions
- `GET /api/v1/agent/executions/{execution_id}/detail` - Get execution detail
- `GET /api/v1/agent/executions/{execution_id}/events` - Get execution events

---

## Test Scenario 2: Autopilot Task Integration

### Objective
Verify that autopilot tasks appear in the unified Execution Center alongside chat executions.

### Steps

1. **Create an Autopilot Task**
   - Using the API or autopilot interface, create a new autopilot task
   - Example API call:
     ```bash
     curl -X POST http://localhost:8000/api/v1/autopilot/tasks \
       -H "Content-Type: application/json" \
       -d '{
         "title": "Test Autopilot Task",
         "task_type": "maintenance_check",
         "priority": "high"
       }'
     ```
   - Note the task ID from the response

2. **Navigate to Execution Center**
   - Go to `/isdp/executions`
   - You should see both chat executions and autopilot tasks in the list

3. **Verify Autopilot Task Display**
   - Find the autopilot task in the list
   - Verify it shows:
     - Source label: "Autopilot" (not "Chat Agent")
     - Task title
     - Status badge
     - Progress bar (if available)
     - Last updated timestamp

4. **View Autopilot Task Detail**
   - Click on the autopilot task
   - The detail panel should show:
     - Task summary
     - Progress information
     - Timeline with steps
     - Alerts (if any)
     - Status and timestamps

5. **Verify Multi-Source Filtering**
   - Use the filter buttons: "All", "Running", "Completed", "Failed"
   - Verify that both chat and autopilot executions are filtered correctly

### Expected Results

- ✅ Autopilot tasks appear in the execution list
- ✅ Source label correctly shows "Autopilot"
- ✅ Autopilot task details load correctly with timeline and alerts
- ✅ Filters work for both chat and autopilot sources
- ✅ No UI errors when displaying different execution sources

### API Endpoints Tested

- `GET /api/v1/autopilot/tasks` - List autopilot tasks (mapped to execution summaries)
- `GET /api/v1/autopilot/tasks/{task_id}` - Get autopilot task detail

---

## Test Scenario 3: Execution Lifecycle Controls

### Objective
Verify pause/resume/cancel operations work for background executions.

### Steps

1. **Start a Long-Running Execution**
   - Start a background execution that will take time to complete
   - Navigate to Execution Center

2. **Test Pause Operation**
   - Click on a running execution to view details
   - If pause controls are visible, click "Pause"
   - Verify:
     - Status changes to "Paused"
     - Progress stops updating

3. **Test Resume Operation**
   - Click "Resume" on the paused execution
   - Verify:
     - Status changes back to "Running" or "Executing"
     - Progress resumes updating

4. **Test Cancel Operation**
   - Click "Cancel" on a running execution
   - Verify:
     - Status changes to "Cancelled"
     - Execution stops and shows as completed

### Expected Results

- ✅ Pause button works and status updates
- ✅ Resume button works and execution continues
- ✅ Cancel button works and execution terminates
- ✅ Status changes reflected immediately in the UI

### API Endpoints Tested

- `POST /api/v1/agent/executions/{execution_id}/pause`
- `POST /api/v1/agent/executions/{execution_id}/resume`
- `POST /api/v1/agent/executions/{execution_id}/cancel`

---

## Test Scenario 4: Event Replay and Recovery

### Objective
Verify that the UI can recover execution state after disconnect or page refresh.

### Steps

1. **Start a Background Execution**
   - Start an execution and note the execution ID

2. **Refresh the Page**
   - Hard refresh the browser (Ctrl+Shift+R or Cmd+Shift+R)
   - Navigate back to Execution Center

3. **Verify State Recovery**
   - Find the same execution in the list
   - Click to view details
   - Verify that:
     - Latest status is shown
     - Progress is accurate
     - Events are replayed (last 10 events visible)

4. **Test Event Cursor**
   - Open browser DevTools > Network tab
   - Monitor the `/events` API calls
   - Verify that the `after_cursor` parameter is used correctly
   - New events should be fetched incrementally

### Expected Results

- ✅ Execution state persists across page refreshes
- ✅ Events are replayed correctly
- ✅ Cursor-based pagination works for events
- ✅ No duplicate events shown

---

## Test Scenario 5: Concurrency Limits and Retention

### Objective
Verify that execution limits and retention cleanup work as configured.

### Steps

1. **Test Concurrency Limits**
   - Check the configuration: `configs/base/execution.yaml`
   - Note `max_concurrent_per_session: 1` and `max_concurrent_per_user: 3`
   - Try to start multiple executions in the same session
   - Expected: After reaching the limit, you should get an error:
     ```json
     {
       "detail": "Session execution limit exceeded"
     }
     ```

2. **Test Retention Cleanup**
   - Note `retention_hours: 24` in config
   - For testing, you can temporarily change this to a lower value (e.g., 0.01 for ~36 seconds)
   - Restart the service
   - Create and complete an execution
   - Wait for the retention period to expire
   - Verify that:
     - Old executions are removed from the list
     - Accessing the execution detail returns 404

3. **Test Event Buffer Size**
   - Note `event_buffer_size: 500` in config
   - Start an execution that generates many events
   - Verify that only the last 500 events are kept
   - Older events should be dropped

### Expected Results

- ✅ Concurrency limits enforced correctly
- ✅ Retention cleanup removes old executions
- ✅ Event buffer size is respected
- ✅ Configuration changes apply after service restart

---

## Troubleshooting

### Issue: Executions not appearing in list

**Possible causes:**
1. Backend service not running
2. API endpoint returning errors
3. CORS issues

**Debug steps:**
```bash
# Check backend logs
tail -f services/isdp/chat/logs/app.log

# Test API manually
curl http://localhost:8000/api/v1/agent/executions/

# Check browser console for errors
# Open DevTools > Console
```

### Issue: Progress not updating

**Possible causes:**
1. Polling not started
2. Execution store not persisting events
3. WebSocket/SSE connection issues

**Debug steps:**
```bash
# Check if polling is active in browser console
# Should see periodic API calls every 8 seconds

# Verify execution store is working
# Check backend logs for event persistence

# Test event endpoint manually
curl http://localhost:8000/api/v1/agent/executions/{execution_id}/events
```

### Issue: Notifications not appearing

**Possible causes:**
1. Status changes not detected
2. Notification state not updating
3. Header component not polling

**Debug steps:**
```javascript
// In browser console, check execution store state
useExecutionStore.getState().notifications

// Verify polling is running
useExecutionStore.getState().pollingId // should be a number

// Check if executions are loading
useExecutionStore.getState().executions
```

---

## Success Criteria

All test scenarios should pass with the following results:

- [ ] **Scenario 1 (Chat Background Execution)**: All checks passed
- [ ] **Scenario 2 (Autopilot Integration)**: All checks passed
- [ ] **Scenario 3 (Lifecycle Controls)**: All checks passed
- [ ] **Scenario 4 (Event Replay)**: All checks passed
- [ ] **Scenario 5 (Limits & Retention)**: All checks passed

## Notes

- The implementation uses **in-memory storage**, so all executions will be lost on service restart
- **Polling interval** is 8 seconds, so updates may take up to 8 seconds to appear
- **Event buffer** is limited to 500 events per execution to prevent memory issues
- **Retention window** is 24 hours by default - completed executions are cleaned up after this period

## Configuration Reference

All execution-related settings are in `configs/base/execution.yaml`:

```yaml
retention_hours: 24              # How long to keep completed executions
event_buffer_size: 500           # Max events per execution
max_concurrent_per_user: 3       # Max concurrent executions per user
max_concurrent_per_session: 1    # Max concurrent executions per session
cleanup_interval_seconds: 300    # How often to run cleanup (5 minutes)
```
