from fastapi import APIRouter

router = APIRouter(prefix="/topology", tags=["拓扑模型"])


@router.get("/snapshot", summary="获取电网拓扑快照")
async def get_topology_snapshot():
    from main import topology_service

    snapshot = topology_service.get_current_snapshot()
    return snapshot.model_dump()
