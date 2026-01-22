"""
Multimodal Message Processing

Handles conversion of multimodal messages (text + images) for different LLM providers.
Supports OpenAI-style vision messages and base64 image encoding.
"""

import base64
import logging
from enum import Enum
from pathlib import Path
from typing import Any, Optional, Union

from pydantic import BaseModel, Field

from .file_storage import file_storage

logger = logging.getLogger(__name__)


class ImageSource(str, Enum):
    """Image source type."""

    URL = "url"
    BASE64 = "base64"
    FILE_ID = "file_id"


class ImageDetail(str, Enum):
    """Image detail level for vision models."""

    AUTO = "auto"
    LOW = "low"
    HIGH = "high"


class ImageContent(BaseModel):
    """Image content for multimodal messages."""

    type: str = "image_url"
    image_url: dict = Field(default_factory=dict)


class TextContent(BaseModel):
    """Text content for multimodal messages."""

    type: str = "text"
    text: str


ContentPart = Union[TextContent, ImageContent]


class MultimodalMessage(BaseModel):
    """
    Multimodal message with mixed text and image content.

    OpenAI-compatible format:
    {
        "role": "user",
        "content": [
            {"type": "text", "text": "What's in this image?"},
            {"type": "image_url", "image_url": {"url": "...", "detail": "auto"}}
        ]
    }
    """

    role: str
    content: list[ContentPart]


def encode_image_base64(image_bytes: bytes, mime_type: str = "image/png") -> str:
    """
    Encode image bytes as base64 data URL.

    Args:
        image_bytes: Raw image bytes
        mime_type: MIME type of the image

    Returns:
        Base64 data URL string
    """
    b64 = base64.b64encode(image_bytes).decode("utf-8")
    return f"data:{mime_type};base64,{b64}"


async def get_image_url(
    source: str,
    source_type: ImageSource = ImageSource.FILE_ID,
    detail: ImageDetail = ImageDetail.AUTO,
) -> Optional[dict]:
    """
    Get image URL object for multimodal message.

    Args:
        source: Image source (file ID, URL, or base64)
        source_type: Type of source
        detail: Image detail level

    Returns:
        Image URL object or None if failed
    """
    try:
        if source_type == ImageSource.URL:
            return {"url": source, "detail": detail.value}

        elif source_type == ImageSource.BASE64:
            # Already a data URL
            return {"url": source, "detail": detail.value}

        elif source_type == ImageSource.FILE_ID:
            # Load file from storage
            from .file_storage import _get_metadata

            metadata = _get_metadata(source)
            if not metadata:
                logger.error(f"File not found: {source}")
                return None

            if not metadata.content_type.startswith("image/"):
                logger.error(f"File is not an image: {source}")
                return None

            # Read file content
            content = await file_storage.read(metadata.storage_path)

            # Encode as base64
            data_url = encode_image_base64(content, metadata.content_type)
            return {"url": data_url, "detail": detail.value}

    except Exception as e:
        logger.error(f"Failed to get image URL: {e}")
        return None


def convert_to_multimodal_message(
    message: dict[str, Any],
    file_ids: Optional[list[str]] = None,
) -> dict[str, Any]:
    """
    Convert a regular message to multimodal format if needed.

    If file_ids are provided and contain images, converts to OpenAI vision format.

    Args:
        message: Original message dict
        file_ids: Optional list of attached file IDs

    Returns:
        Converted message dict (may be same as input if no conversion needed)
    """
    if not file_ids:
        return message

    # This is a sync wrapper - actual image loading should be done elsewhere
    # Just mark the message as needing multimodal processing
    return {
        **message,
        "_file_ids": file_ids,
        "_needs_multimodal": True,
    }


async def process_multimodal_message(
    message: dict[str, Any],
) -> dict[str, Any]:
    """
    Process a message that may contain multimodal content.

    Converts attached files to proper vision API format.

    Args:
        message: Message dict potentially with _file_ids

    Returns:
        Processed message with image content
    """
    file_ids = message.pop("_file_ids", None)
    message.pop("_needs_multimodal", None)

    if not file_ids:
        return message

    # Build content array
    content_parts: list[dict[str, Any]] = []

    # Add text content
    text = message.get("content", "")
    if text:
        content_parts.append({"type": "text", "text": text})

    # Add images
    for file_id in file_ids:
        image_url = await get_image_url(file_id, ImageSource.FILE_ID)
        if image_url:
            content_parts.append({"type": "image_url", "image_url": image_url})

    if len(content_parts) == 1 and content_parts[0]["type"] == "text":
        # Single text content, return as simple message
        return message

    # Return multimodal message
    return {
        "role": message.get("role", "user"),
        "content": content_parts,
    }


async def process_messages_for_vision(
    messages: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """
    Process all messages in a conversation for vision capability.

    Args:
        messages: List of message dicts

    Returns:
        Processed messages with multimodal content
    """
    processed = []
    for message in messages:
        if message.get("_needs_multimodal"):
            processed.append(await process_multimodal_message(message))
        else:
            processed.append(message)
    return processed


def is_multimodal_message(message: dict[str, Any]) -> bool:
    """Check if a message contains multimodal content."""
    content = message.get("content")
    if isinstance(content, list):
        return any(
            isinstance(part, dict) and part.get("type") == "image_url"
            for part in content
        )
    return False


def extract_text_from_multimodal(message: dict[str, Any]) -> str:
    """
    Extract text content from a multimodal message.

    Args:
        message: Message dict (may be multimodal)

    Returns:
        Text content string
    """
    content = message.get("content")

    if isinstance(content, str):
        return content

    if isinstance(content, list):
        texts = []
        for part in content:
            if isinstance(part, dict) and part.get("type") == "text":
                texts.append(part.get("text", ""))
        return "\n".join(texts)

    return ""
