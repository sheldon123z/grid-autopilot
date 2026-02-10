"""
Custom Model Management API Router

自定义模型管理 API 端点：
- POST   /api/v1/custom-models/upload      — 上传自定义模型
- GET    /api/v1/custom-models              — 列出自定义模型
- GET    /api/v1/custom-models/{model_id}   — 模型详情
- DELETE /api/v1/custom-models/{model_id}   — 删除模型
- POST   /api/v1/custom-models/{model_id}/predict  — 使用模型预测
- POST   /api/v1/custom-models/{model_id}/validate — 验证模型可加载
"""
from __future__ import annotations

import json
import logging
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile
from pydantic import BaseModel, Field

from auth import TokenData, get_current_user_with_org

from models_store import (
    CustomModelInfo,
    ModelConfigSchema,
    ModelIndex,
    ModelMetadata,
    PredictRequest,
    PredictResponse,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/custom-models", tags=["custom-models"])


# ============================================================================
# Response helpers
# ============================================================================


class UploadResponse(BaseModel):
    model_id: str
    name: str
    message: str = "Model uploaded successfully"


class DeleteResponse(BaseModel):
    model_id: str
    deleted: bool
    message: str = ""


class ValidateResponse(BaseModel):
    model_id: str
    valid: bool
    num_parameters: int | None = None
    device: str | None = None
    message: str = ""


class CustomModelListResponse(BaseModel):
    models: list[ModelMetadata]
    total: int
    skip: int = 0
    limit: int = 20


# ============================================================================
# Endpoints
# ============================================================================


@router.post("/upload", response_model=UploadResponse)
async def upload_custom_model(
    checkpoint: UploadFile,
    config: UploadFile,
    current_user: TokenData = Depends(get_current_user_with_org),
) -> UploadResponse:
    """上传自定义模型（checkpoint + config JSON）"""
    # --- Read and validate config ------------------------------------------
    try:
        config_bytes = await config.read()
        config_dict = json.loads(config_bytes)
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid config JSON: {exc}",
        )

    try:
        validated_config = ModelConfigSchema(**config_dict)
    except Exception as exc:
        raise HTTPException(
            status_code=400,
            detail=f"Config validation failed: {exc}",
        )

    # --- Read checkpoint ---------------------------------------------------
    checkpoint_bytes = await checkpoint.read()
    if not checkpoint_bytes:
        raise HTTPException(status_code=400, detail="Checkpoint file is empty")

    # --- Persist -----------------------------------------------------------
    model_id = str(uuid.uuid4())
    index = ModelIndex.get_instance()

    try:
        index._storage.save_model(model_id, checkpoint_bytes, config_dict)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    # --- Update index ------------------------------------------------------
    metadata = ModelMetadata(
        model_id=model_id,
        name=validated_config.model.name,
        class_name=validated_config.model.class_name,
        task_name=validated_config.model.task_name,
        description_zh=validated_config.model.description_zh,
        domain_type=validated_config.domain.type,
        file_size_mb=len(checkpoint_bytes) / (1024 * 1024),
        status="ready",
        training_dataset=validated_config.training.dataset,
        training_metrics=validated_config.training.metrics,
    )
    index.add(model_id, metadata)

    logger.info("User %s uploaded model %s (%s)", current_user.user_id, model_id, metadata.name)

    return UploadResponse(model_id=model_id, name=metadata.name)


@router.get("", response_model=CustomModelListResponse)
async def list_custom_models(
    skip: int = Query(0, ge=0, description="分页偏移"),
    limit: int = Query(20, ge=1, le=100, description="每页数量"),
    task_name: str | None = Query(None, description="按任务类型筛选"),
    domain_type: str | None = Query(None, description="按领域筛选"),
    current_user: TokenData = Depends(get_current_user_with_org),
) -> CustomModelListResponse:
    """列出所有自定义模型"""
    index = ModelIndex.get_instance()
    all_models = index.list_all(task_name=task_name, domain_type=domain_type)
    total = len(all_models)
    page = all_models[skip : skip + limit]

    return CustomModelListResponse(
        models=page,
        total=total,
        skip=skip,
        limit=limit,
    )


@router.get("/{model_id}", response_model=CustomModelInfo)
async def get_custom_model(
    model_id: str,
    current_user: TokenData = Depends(get_current_user_with_org),
) -> CustomModelInfo:
    """获取自定义模型详情"""
    index = ModelIndex.get_instance()
    metadata = index.get(model_id)
    if metadata is None:
        raise HTTPException(status_code=404, detail=f"Model not found: {model_id}")

    # Load full config for extra fields
    try:
        config = index._storage.load_config(model_id)
        hyperparams = config.hyperparameters.model_dump()
        scenarios = config.domain.applicable_scenarios
    except FileNotFoundError:
        hyperparams = {}
        scenarios = []

    return CustomModelInfo(
        **metadata.model_dump(),
        hyperparameters=hyperparams,
        applicable_scenarios=scenarios,
    )


@router.delete("/{model_id}", response_model=DeleteResponse)
async def delete_custom_model(
    model_id: str,
    current_user: TokenData = Depends(get_current_user_with_org),
) -> DeleteResponse:
    """删除自定义模型"""
    index = ModelIndex.get_instance()
    metadata = index.get(model_id)
    if metadata is None:
        raise HTTPException(status_code=404, detail=f"Model not found: {model_id}")

    deleted = index._storage.delete_model(model_id)
    index.remove(model_id)

    logger.info("User %s deleted model %s", current_user.user_id, model_id)

    return DeleteResponse(
        model_id=model_id,
        deleted=deleted,
        message="Model deleted" if deleted else "Model not found on disk",
    )


@router.post("/{model_id}/predict", response_model=PredictResponse)
async def predict_with_custom_model(
    model_id: str,
    request: PredictRequest,
    current_user: TokenData = Depends(get_current_user_with_org),
) -> PredictResponse:
    """使用指定自定义模型执行预测"""
    index = ModelIndex.get_instance()
    metadata = index.get(model_id)
    if metadata is None:
        raise HTTPException(status_code=404, detail=f"Model not found: {model_id}")

    try:
        result = index.predict(
            model_id=model_id,
            data=request.data,
            horizon=request.horizon,
            freq=request.freq,
        )
        return result
    except Exception as exc:
        logger.exception("Prediction failed for model %s", model_id)
        raise HTTPException(
            status_code=500,
            detail="Prediction failed. Please check server logs.",
        )


@router.post("/{model_id}/validate", response_model=ValidateResponse)
async def validate_custom_model(
    model_id: str,
    current_user: TokenData = Depends(get_current_user_with_org),
) -> ValidateResponse:
    """验证自定义模型是否可加载"""
    index = ModelIndex.get_instance()
    metadata = index.get(model_id)
    if metadata is None:
        raise HTTPException(status_code=404, detail=f"Model not found: {model_id}")

    try:
        torch_model, _scaler, _hp = index.get_loaded_model(model_id)
        params = list(torch_model.parameters())
        num_params = sum(p.numel() for p in params)
        device = str(params[0].device) if params else "unknown"

        return ValidateResponse(
            model_id=model_id,
            valid=True,
            num_parameters=num_params,
            device=device,
            message="Model loaded and validated successfully",
        )
    except Exception as exc:
        logger.exception("Validation failed for model %s", model_id)
        return ValidateResponse(
            model_id=model_id,
            valid=False,
            message=f"Validation failed: {exc}",
        )
