import asyncio
from datetime import datetime
from fastapi import APIRouter
from fastapi.responses import StreamingResponse

router = APIRouter(prefix="/alarms", tags=["告警"])


@router.get("/recent", summary="获取最近告警列表")
async def get_recent_alarms(n: int = 50):
    from main import alarm_service

    alarms = alarm_service.get_recent(n=n)
    return {"alarms": [a.model_dump(mode="json") for a in alarms], "total": len(alarms)}


@router.get("/stream", summary="告警 SSE 实时流")
async def alarm_stream():
    from main import alarm_service

    async def event_generator():
        queue = alarm_service.subscribe()
        try:
            for alarm in alarm_service.get_recent(5):
                yield f"event: alarm\ndata: {alarm.model_dump_json()}\n\n"
            heartbeat_interval = 5.0
            last_heartbeat = asyncio.get_event_loop().time()
            while True:
                now = asyncio.get_event_loop().time()
                try:
                    alarm = await asyncio.wait_for(queue.get(), timeout=1.0)
                    yield f"event: alarm\ndata: {alarm.model_dump_json()}\n\n"
                except asyncio.TimeoutError:
                    pass
                if now - last_heartbeat >= heartbeat_interval:
                    ts = datetime.utcnow().isoformat()
                    yield f"event: heartbeat\ndata: {{\"ts\": \"{ts}\"}}\n\n"
                    last_heartbeat = now
        finally:
            alarm_service.unsubscribe(queue)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
