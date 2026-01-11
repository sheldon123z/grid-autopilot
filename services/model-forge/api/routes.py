"""
Model Forge API Routes - FastAPI 路由定义

使用独立的 model-forge 仓库作为后端
"""

import os
import sys
import asyncio
from pathlib import Path
from typing import Optional
from fastapi import APIRouter, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

# 添加 model-forge 到路径（独立仓库位于 ~/exps/model-forge）
model_forge_path = Path(__file__).parent.parent.parent.parent.parent / 'model-forge'
sys.path.insert(0, str(model_forge_path))

from model_forge import ModelForgePipeline, PipelineConfig
from model_forge.core.pipeline import PipelineStage

# 创建路由器
router = APIRouter(prefix="/api/v1", tags=["model-forge"])

# 全局流水线实例（延迟初始化）
_pipeline: ModelForgePipeline = None

# 任务状态存储
_running_jobs = {}


def get_pipeline() -> ModelForgePipeline:
    """获取流水线实例"""
    global _pipeline
    if _pipeline is None:
        gemini_key = os.environ.get("GEMINI_API_KEY")
        ark_key = os.environ.get("ARK_API_KEY")

        if not gemini_key:
            raise ValueError("未设置 GEMINI_API_KEY 环境变量，请在 .env 文件中配置")
        if not ark_key:
            raise ValueError("未设置 ARK_API_KEY 环境变量，请在 .env 文件中配置")

        config = PipelineConfig(
            gemini_api_key=gemini_key,
            ark_api_key=ark_key,
            output_base_dir=Path(os.environ.get("OUTPUT_DIR", "./output")),
            mesh_quality=os.environ.get("MESH_QUALITY", "medium"),
            file_format=os.environ.get("FILE_FORMAT", "glb")
        )
        _pipeline = ModelForgePipeline(config)
    return _pipeline


# Request/Response Models
class GenerateRequest(BaseModel):
    """生成请求"""
    description: str = Field(..., description="设备描述/需求", min_length=10)
    equipment_type: Optional[str] = Field(None, description="设备类型，如：变压器、断路器等")
    voltage_level: Optional[str] = Field(None, description="电压等级，如：220kV、500kV等")
    custom_prompt: Optional[str] = Field(None, description="自定义提示词（跳过AI生成prompt）")
    mesh_quality: Optional[str] = Field("medium", description="面数质量：high/medium/low")

    class Config:
        json_schema_extra = {
            "example": {
                "description": "一台220kV的油浸式电力变压器，具有三个高压套管和散热翅片",
                "equipment_type": "变压器",
                "voltage_level": "220kV",
                "mesh_quality": "high"
            }
        }


class GenerateResponse(BaseModel):
    """生成响应"""
    job_id: str
    status: str
    message: str


class JobStatusResponse(BaseModel):
    """任务状态响应"""
    job_id: str
    stage: str
    description: str
    prompt: Optional[str] = None
    image_path: Optional[str] = None
    model_dir: Optional[str] = None
    model_files: Optional[list] = None
    error: Optional[str] = None
    created_at: Optional[str] = None
    completed_at: Optional[str] = None


class PromptGenerateRequest(BaseModel):
    """Prompt生成请求"""
    description: str = Field(..., description="设备描述")
    equipment_type: Optional[str] = None
    voltage_level: Optional[str] = None


class PromptGenerateResponse(BaseModel):
    """Prompt生成响应"""
    prompt: str
    negative_prompt: str


# 后台任务
async def run_pipeline_task(job_id: str, request: GenerateRequest):
    """后台运行流水线任务"""
    pipeline = get_pipeline()

    # 临时修改配置
    if request.mesh_quality:
        pipeline.config.mesh_quality = request.mesh_quality

    def progress_callback(progress):
        _running_jobs[job_id] = progress

    # 在线程池中运行同步代码
    loop = asyncio.get_event_loop()
    await loop.run_in_executor(
        None,
        lambda: pipeline.run(
            description=request.description,
            equipment_type=request.equipment_type,
            voltage_level=request.voltage_level,
            custom_prompt=request.custom_prompt,
            progress_callback=progress_callback
        )
    )


# API 端点
@router.post("/generate", response_model=GenerateResponse)
async def generate(request: GenerateRequest, background_tasks: BackgroundTasks):
    """
    启动完整的3D模型生成流水线

    流程：需求描述 -> AI生成Prompt -> AI生成图像 -> AI生成3D模型
    """
    import uuid
    job_id = str(uuid.uuid4())[:8]

    _running_jobs[job_id] = {
        "job_id": job_id,
        "stage": "init",
        "message": "任务已创建，等待处理..."
    }

    background_tasks.add_task(run_pipeline_task, job_id, request)

    return GenerateResponse(
        job_id=job_id,
        status="accepted",
        message="任务已创建，正在后台处理"
    )


@router.get("/jobs/{job_id}", response_model=JobStatusResponse)
async def get_job_status(job_id: str):
    """获取任务状态"""
    # 先检查运行中的任务
    if job_id in _running_jobs:
        progress = _running_jobs[job_id]
        return JobStatusResponse(
            job_id=job_id,
            stage=progress.get("stage", "unknown"),
            description=progress.get("description", ""),
            prompt=progress.get("prompt"),
            error=progress.get("error")
        )

    # 检查已完成的任务
    pipeline = get_pipeline()
    result = pipeline.get_job_status(job_id)

    if result:
        return JobStatusResponse(**result)

    raise HTTPException(status_code=404, detail=f"任务 {job_id} 不存在")


@router.get("/jobs")
async def list_jobs():
    """列出所有任务"""
    pipeline = get_pipeline()
    return pipeline.list_jobs()


@router.post("/prompt/generate", response_model=PromptGenerateResponse)
async def generate_prompt(request: PromptGenerateRequest):
    """单独生成Prompt（不执行后续流程）"""
    pipeline = get_pipeline()
    result = pipeline.prompt_generator.generate(
        description=request.description,
        equipment_type=request.equipment_type,
        voltage_level=request.voltage_level
    )
    return PromptGenerateResponse(
        prompt=result["prompt"],
        negative_prompt=result["negative_prompt"]
    )


@router.get("/jobs/{job_id}/image")
async def get_job_image(job_id: str):
    """获取任务生成的图像"""
    pipeline = get_pipeline()
    job_dir = pipeline.config.output_base_dir / job_id
    image_path = job_dir / "image.png"

    if not image_path.exists():
        raise HTTPException(status_code=404, detail="图像不存在")

    return FileResponse(image_path, media_type="image/png")


@router.get("/jobs/{job_id}/model/{filename}")
async def get_job_model(job_id: str, filename: str):
    """获取任务生成的3D模型文件"""
    pipeline = get_pipeline()
    job_dir = pipeline.config.output_base_dir / job_id / "model"

    # 查找文件
    for file_path in job_dir.rglob(filename):
        if file_path.is_file():
            media_type = "model/gltf-binary" if filename.endswith(".glb") else "application/octet-stream"
            return FileResponse(file_path, media_type=media_type)

    raise HTTPException(status_code=404, detail="模型文件不存在")


@router.get("/health")
async def health_check():
    """健康检查"""
    return {"status": "healthy", "service": "model-forge"}
