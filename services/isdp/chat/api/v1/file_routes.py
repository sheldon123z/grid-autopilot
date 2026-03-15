"""
File API Routes

Handles file upload, download, and management.
Supports multimodal chat with image processing.

SECURITY: All endpoints require authentication.
OWASP Reference: A01:2021 - Broken Access Control
"""

import logging
import sys
from pathlib import Path
from typing import Optional

from fastapi import (APIRouter, Depends, File, HTTPException, Query,
                     UploadFile, status)
from fastapi.responses import Response
from pydantic import BaseModel, Field

# Add shared module paths
sys.path.insert(0, str((Path(__file__).parents[5] / "shared").resolve()))

from auth import TokenData, get_current_user_with_org

from ...services.file_storage import FileMetadata, file_storage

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

    operation: str = Field(..., description="Operation to perform: describe, ocr, extract")
    prompt: str | None = Field(None, description="Optional prompt for image processing")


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

# Store both metadata and ownership: {file_id: {"metadata": FileMetadata, "user_id": str}}
_file_metadata_store: dict[str, dict] = {}


def _store_metadata(metadata: FileMetadata, user_id: str) -> None:
    """Store file metadata with ownership."""
    _file_metadata_store[metadata.id] = {
        "metadata": metadata,
        "user_id": user_id,
    }


def _get_metadata(file_id: str) -> FileMetadata | None:
    """Get file metadata."""
    entry = _file_metadata_store.get(file_id)
    return entry["metadata"] if entry else None


def _get_file_owner(file_id: str) -> str | None:
    """Get file owner user_id."""
    entry = _file_metadata_store.get(file_id)
    return entry["user_id"] if entry else None


def _delete_metadata(file_id: str) -> bool:
    """Delete file metadata."""
    if file_id in _file_metadata_store:
        del _file_metadata_store[file_id]
        return True
    return False


def _verify_file_ownership(file_id: str, user_id: str) -> FileMetadata:
    """
    Verify file ownership and return metadata.

    SECURITY FIX (P1-3): Prevent IDOR by checking ownership.
    OWASP Reference: A01:2021 - Broken Access Control

    Raises:
        HTTPException: 404 if not found, 403 if not authorized
    """
    metadata = _get_metadata(file_id)
    if not metadata:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found",
        )

    owner_id = _get_file_owner(file_id)
    if owner_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to access this file",
        )

    return metadata


# ============================================
# Routes
# ============================================


@router.post("/upload", response_model=FileUploadResponse)
async def upload_file(
    file: UploadFile = File(...),
    session_id: str | None = Query(None, description="Associated chat session ID"),
    project_id: str | None = Query(None, description="Associated project ID"),
    current_user: TokenData = Depends(get_current_user_with_org),
):
    """
    Upload a file.

    Supports documents (PDF, DOCX, XLSX, etc.) and images (PNG, JPG, etc.).
    Returns file metadata including ID for later reference.

    SECURITY: Requires authentication. Files are associated with the uploading user.
    """
    if not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Filename is required",
        )

    try:
        # Additional metadata including user_id for tracking
        extra_metadata = {
            "user_id": current_user.user_id,  # Track ownership
        }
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

        # Store metadata with ownership
        _store_metadata(metadata, current_user.user_id)

        logger.info(
            f"File uploaded: {metadata.id} - {metadata.filename} by user {current_user.user_id}"
        )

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
async def get_file_info(
    file_id: str,
    current_user: TokenData = Depends(get_current_user_with_org),
):
    """
    Get file information by ID.

    Returns file metadata without the actual content.

    SECURITY: Requires authentication and ownership verification.
    """
    # SECURITY FIX (P1-3): Verify ownership before returning info
    metadata = _verify_file_ownership(file_id, current_user.user_id)

    return FileInfoResponse(data=metadata)


@router.get("/{file_id}/download")
async def download_file(
    file_id: str,
    current_user: TokenData = Depends(get_current_user_with_org),
):
    """
    Download a file by ID.

    Returns the file content with appropriate headers.

    SECURITY: Requires authentication and ownership verification.
    """
    # SECURITY FIX (P1-3): Verify ownership before allowing download
    metadata = _verify_file_ownership(file_id, current_user.user_id)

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
    current_user: TokenData = Depends(get_current_user_with_org),
):
    """
    Get a presigned URL for file download.

    For MinIO/S3 storage, returns a presigned URL.
    For local storage, returns API endpoint URL.

    SECURITY: Requires authentication and ownership verification.
    """
    # SECURITY FIX (P1-3): Verify ownership before generating URL
    metadata = _verify_file_ownership(file_id, current_user.user_id)

    url = await file_storage.get_url(metadata.storage_path, expires_hours)
    if not url:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate URL",
        )

    return {"success": True, "url": url, "expires_hours": expires_hours}


@router.post("/{file_id}/process-image", response_model=ImageProcessResponse)
async def process_image(
    file_id: str,
    request: ImageProcessRequest,
    current_user: TokenData = Depends(get_current_user_with_org),
):
    """
    Process an image file with AI.

    Operations:
    - describe: Generate image description
    - ocr: Extract text from image
    - extract: Extract structured data

    This endpoint requires a multimodal LLM integration.

    SECURITY: Requires authentication and ownership verification.
    """
    # SECURITY FIX (P1-3): Verify ownership before processing
    metadata = _verify_file_ownership(file_id, current_user.user_id)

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
            result = await _extract_from_image(content, metadata.content_type, request.prompt)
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
async def delete_file(
    file_id: str,
    current_user: TokenData = Depends(get_current_user_with_org),
):
    """
    Delete a file by ID.

    Removes both the file content and metadata.

    SECURITY: Requires authentication and ownership verification.
    """
    # SECURITY FIX (P1-3): Verify ownership before deletion
    metadata = _verify_file_ownership(file_id, current_user.user_id)

    try:
        # Delete from storage
        await file_storage.delete(metadata.storage_path)

        # Delete metadata
        _delete_metadata(file_id)

        logger.info(f"File deleted: {file_id} by user {current_user.user_id}")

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


async def _describe_image(content: bytes, content_type: str, prompt: str | None) -> str:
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
        import tempfile

        from paddleocr import PaddleOCR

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


async def _extract_from_image(content: bytes, content_type: str, prompt: str | None) -> str:
    """Extract structured data from image using multimodal LLM."""
    # TODO: Integrate with multimodal LLM
    logger.warning("Multimodal LLM not configured, returning placeholder")
    return "[Data extraction placeholder - multimodal LLM integration pending]"


# Export router
file_router = router
