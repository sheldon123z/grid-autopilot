"""
File API Routes

Handles file upload, download, and management.
Supports multimodal chat with image processing.
"""

import logging
from typing import Optional
from uuid import uuid4

from fastapi import APIRouter, File, HTTPException, Query, UploadFile, status
from fastapi.responses import Response, StreamingResponse
from pydantic import BaseModel, Field

from ...services.file_storage import file_storage, FileMetadata

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/files", tags=["files"])


# ============================================
# Request/Response Models
# ============================================


class FileUploadResponse(BaseModel):
    """File upload response."""

    success: bool = True
    data: FileMetadata
    message: str = "File uploaded successfully"


class FileInfoResponse(BaseModel):
    """File info response."""

    success: bool = True
    data: FileMetadata


class ImageProcessRequest(BaseModel):
    """Image processing request."""

    operation: str = Field(
        ..., description="Operation to perform: describe, ocr, extract"
    )
    prompt: Optional[str] = Field(
        None, description="Optional prompt for image processing"
    )


class ImageProcessResponse(BaseModel):
    """Image processing response."""

    success: bool = True
    operation: str
    result: str
    metadata: dict = Field(default_factory=dict)


class DeleteResponse(BaseModel):
    """Delete response."""

    success: bool = True
    message: str = "File deleted successfully"


# ============================================
# File Metadata Store (in-memory for now)
# TODO: Move to database
# ============================================

_file_metadata_store: dict[str, FileMetadata] = {}


def _store_metadata(metadata: FileMetadata) -> None:
    """Store file metadata."""
    _file_metadata_store[metadata.id] = metadata


def _get_metadata(file_id: str) -> Optional[FileMetadata]:
    """Get file metadata."""
    return _file_metadata_store.get(file_id)


def _delete_metadata(file_id: str) -> bool:
    """Delete file metadata."""
    if file_id in _file_metadata_store:
        del _file_metadata_store[file_id]
        return True
    return False


# ============================================
# Routes
# ============================================


@router.post("/upload", response_model=FileUploadResponse)
async def upload_file(
    file: UploadFile = File(...),
    session_id: Optional[str] = Query(None, description="Associated chat session ID"),
    project_id: Optional[str] = Query(None, description="Associated project ID"),
):
    """
    Upload a file.

    Supports documents (PDF, DOCX, XLSX, etc.) and images (PNG, JPG, etc.).
    Returns file metadata including ID for later reference.
    """
    if not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Filename is required",
        )

    try:
        # Additional metadata
        extra_metadata = {}
        if session_id:
            extra_metadata["session_id"] = session_id
        if project_id:
            extra_metadata["project_id"] = project_id

        # Save file
        metadata = await file_storage.save(
            file=file.file,
            filename=file.filename,
            content_type=file.content_type or "application/octet-stream",
            metadata=extra_metadata,
        )

        # Store metadata
        _store_metadata(metadata)

        logger.info(f"File uploaded: {metadata.id} - {metadata.filename}")

        return FileUploadResponse(data=metadata)

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except Exception as e:
        logger.error(f"File upload failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="File upload failed",
        )


@router.get("/{file_id}", response_model=FileInfoResponse)
async def get_file_info(file_id: str):
    """
    Get file information by ID.

    Returns file metadata without the actual content.
    """
    metadata = _get_metadata(file_id)
    if not metadata:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found",
        )

    return FileInfoResponse(data=metadata)


@router.get("/{file_id}/download")
async def download_file(file_id: str):
    """
    Download a file by ID.

    Returns the file content with appropriate headers.
    """
    metadata = _get_metadata(file_id)
    if not metadata:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found",
        )

    try:
        content = await file_storage.read(metadata.storage_path)

        return Response(
            content=content,
            media_type=metadata.content_type,
            headers={
                "Content-Disposition": f'attachment; filename="{metadata.filename}"',
                "Content-Length": str(metadata.size),
            },
        )

    except FileNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File content not found in storage",
        )
    except Exception as e:
        logger.error(f"File download failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="File download failed",
        )


@router.get("/{file_id}/url")
async def get_file_url(
    file_id: str,
    expires_hours: int = Query(1, ge=1, le=24, description="URL expiration in hours"),
):
    """
    Get a presigned URL for file download.

    For MinIO/S3 storage, returns a presigned URL.
    For local storage, returns API endpoint URL.
    """
    metadata = _get_metadata(file_id)
    if not metadata:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found",
        )

    url = await file_storage.get_url(metadata.storage_path, expires_hours)
    if not url:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate URL",
        )

    return {"success": True, "url": url, "expires_hours": expires_hours}


@router.post("/{file_id}/process-image", response_model=ImageProcessResponse)
async def process_image(file_id: str, request: ImageProcessRequest):
    """
    Process an image file with AI.

    Operations:
    - describe: Generate image description
    - ocr: Extract text from image
    - extract: Extract structured data

    This endpoint requires a multimodal LLM integration.
    """
    metadata = _get_metadata(file_id)
    if not metadata:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found",
        )

    # Validate it's an image
    if not metadata.content_type.startswith("image/"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File is not an image",
        )

    try:
        content = await file_storage.read(metadata.storage_path)

        # Process based on operation
        if request.operation == "describe":
            result = await _describe_image(content, metadata.content_type, request.prompt)
        elif request.operation == "ocr":
            result = await _ocr_image(content, metadata.content_type)
        elif request.operation == "extract":
            result = await _extract_from_image(
                content, metadata.content_type, request.prompt
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unknown operation: {request.operation}",
            )

        return ImageProcessResponse(
            operation=request.operation,
            result=result,
            metadata={"file_id": file_id, "filename": metadata.filename},
        )

    except Exception as e:
        logger.error(f"Image processing failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Image processing failed",
        )


@router.delete("/{file_id}", response_model=DeleteResponse)
async def delete_file(file_id: str):
    """
    Delete a file by ID.

    Removes both the file content and metadata.
    """
    metadata = _get_metadata(file_id)
    if not metadata:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found",
        )

    try:
        # Delete from storage
        await file_storage.delete(metadata.storage_path)

        # Delete metadata
        _delete_metadata(file_id)

        logger.info(f"File deleted: {file_id}")

        return DeleteResponse()

    except Exception as e:
        logger.error(f"File deletion failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="File deletion failed",
        )


# ============================================
# Image Processing Helpers
# ============================================


async def _describe_image(
    content: bytes, content_type: str, prompt: Optional[str]
) -> str:
    """Generate image description using multimodal LLM."""
    # TODO: Integrate with multimodal LLM
    # For now, return placeholder
    logger.warning("Multimodal LLM not configured, returning placeholder")
    return "[Image description placeholder - multimodal LLM integration pending]"


async def _ocr_image(content: bytes, content_type: str) -> str:
    """Extract text from image using OCR."""
    # Try to use PaddleOCR or other OCR library
    try:
        # Attempt PaddleOCR
        from paddleocr import PaddleOCR

        import tempfile

        # Save to temp file for OCR
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
            f.write(content)
            temp_path = f.name

        ocr = PaddleOCR(use_angle_cls=True, lang="ch")
        result = ocr.ocr(temp_path, cls=True)

        # Extract text
        texts = []
        for line in result:
            if line:
                for item in line:
                    if item and len(item) >= 2:
                        texts.append(item[1][0])

        import os

        os.unlink(temp_path)

        return "\n".join(texts)

    except ImportError:
        logger.warning("PaddleOCR not installed")
        return "[OCR not available - PaddleOCR not installed]"
    except Exception as e:
        logger.error(f"OCR failed: {e}")
        return f"[OCR failed: {str(e)}]"


async def _extract_from_image(
    content: bytes, content_type: str, prompt: Optional[str]
) -> str:
    """Extract structured data from image using multimodal LLM."""
    # TODO: Integrate with multimodal LLM
    logger.warning("Multimodal LLM not configured, returning placeholder")
    return "[Data extraction placeholder - multimodal LLM integration pending]"


# Export router
file_router = router
