"""
Document Processing for ISDP Retrieval Service.

Provides document loading, text extraction, and chunking functionality
for PDF, TXT, and Markdown files.
"""

import hashlib
import re
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Generator, Optional

from pydantic import BaseModel, Field


class DocumentType(str, Enum):
    """Supported document types."""

    PDF = "pdf"
    TXT = "txt"
    MARKDOWN = "markdown"
    UNKNOWN = "unknown"


class ChunkConfig(BaseModel):
    """Document chunking configuration."""

    chunk_size: int = Field(
        default=512,
        ge=100,
        le=4096,
        description="Target chunk size in characters",
    )
    chunk_overlap: int = Field(
        default=50,
        ge=0,
        le=500,
        description="Overlap between consecutive chunks",
    )
    min_chunk_size: int = Field(
        default=100,
        ge=10,
        le=500,
        description="Minimum chunk size to keep",
    )
    separator: str = Field(
        default="\n\n",
        description="Primary separator for splitting text",
    )
    secondary_separators: list[str] = Field(
        default_factory=lambda: ["\n", ". ", "! ", "? "],
        description="Secondary separators for further splitting",
    )


class DocumentMetadata(BaseModel):
    """Document metadata."""

    source: str = Field(
        ...,
        description="Source file path or URL",
    )
    doc_type: DocumentType = Field(
        default=DocumentType.UNKNOWN,
        description="Document type",
    )
    title: Optional[str] = Field(
        default=None,
        description="Document title",
    )
    author: Optional[str] = Field(
        default=None,
        description="Document author",
    )
    created_at: datetime = Field(
        default_factory=datetime.now,
        description="Document creation timestamp",
    )
    page_number: Optional[int] = Field(
        default=None,
        description="Page number for multi-page documents",
    )
    extra: dict[str, Any] = Field(
        default_factory=dict,
        description="Additional metadata",
    )


class DocumentChunk(BaseModel):
    """A chunk of document text with metadata."""

    id: str = Field(
        ...,
        description="Unique chunk identifier",
    )
    content: str = Field(
        ...,
        min_length=1,
        description="Chunk text content",
    )
    metadata: DocumentMetadata = Field(
        ...,
        description="Document metadata",
    )
    chunk_index: int = Field(
        ge=0,
        description="Index of chunk within document",
    )
    total_chunks: Optional[int] = Field(
        default=None,
        description="Total number of chunks in document",
    )

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for storage."""
        return {
            "id": self.id,
            "content": self.content,
            "source": self.metadata.source,
            "doc_type": self.metadata.doc_type.value,
            "title": self.metadata.title,
            "chunk_index": self.chunk_index,
            "created_at": self.metadata.created_at.isoformat(),
        }


@dataclass
class Document:
    """Represents a loaded document."""

    content: str
    metadata: DocumentMetadata
    chunks: list[DocumentChunk] = field(default_factory=list)


class DocumentProcessor:
    """
    Document processor for loading, cleaning, and chunking documents.

    Supports PDF, TXT, and Markdown file formats.
    """

    def __init__(self, config: Optional[ChunkConfig] = None):
        """
        Initialize the document processor.

        Args:
            config: Chunking configuration. Uses defaults if not provided.
        """
        self.config = config or ChunkConfig()

    def load_document(self, path: str | Path) -> Document:
        """
        Load a document from file.

        Args:
            path: Path to the document file.

        Returns:
            Loaded document with content and metadata.

        Raises:
            FileNotFoundError: If file does not exist.
            ValueError: If file type is not supported.
        """
        path = Path(path)
        if not path.exists():
            raise FileNotFoundError(f"File not found: {path}")

        doc_type = self._detect_type(path)
        content = self._extract_content(path, doc_type)

        metadata = DocumentMetadata(
            source=str(path.absolute()),
            doc_type=doc_type,
            title=path.stem,
        )

        return Document(content=content, metadata=metadata)

    def load_from_text(
        self,
        text: str,
        source: str = "text_input",
        title: Optional[str] = None,
    ) -> Document:
        """
        Create a document from raw text.

        Args:
            text: Raw text content.
            source: Source identifier.
            title: Optional document title.

        Returns:
            Document object.
        """
        metadata = DocumentMetadata(
            source=source,
            doc_type=DocumentType.TXT,
            title=title,
        )
        return Document(content=text, metadata=metadata)

    def process_document(self, document: Document) -> list[DocumentChunk]:
        """
        Process a document: clean and chunk the content.

        Args:
            document: Document to process.

        Returns:
            List of document chunks.
        """
        # Clean the content
        cleaned_content = self.clean_text(document.content)

        # Chunk the content
        chunks = self.chunk_text(cleaned_content, document.metadata)

        document.chunks = chunks
        return chunks

    def clean_text(self, text: str) -> str:
        """
        Clean and normalize text content.

        Args:
            text: Raw text to clean.

        Returns:
            Cleaned text.
        """
        # Normalize whitespace
        text = re.sub(r"\s+", " ", text)

        # Remove control characters except newlines
        text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]", "", text)

        # Normalize line breaks
        text = text.replace("\r\n", "\n").replace("\r", "\n")

        # Remove excessive newlines
        text = re.sub(r"\n{3,}", "\n\n", text)

        # Strip leading/trailing whitespace
        text = text.strip()

        return text

    def chunk_text(
        self,
        text: str,
        metadata: DocumentMetadata,
    ) -> list[DocumentChunk]:
        """
        Split text into chunks with overlap.

        Args:
            text: Text to chunk.
            metadata: Document metadata.

        Returns:
            List of document chunks.
        """
        if not text:
            return []

        chunks: list[DocumentChunk] = []
        chunk_texts = list(self._split_text(text))

        for i, chunk_text in enumerate(chunk_texts):
            chunk_id = self._generate_chunk_id(metadata.source, i, chunk_text)
            chunk = DocumentChunk(
                id=chunk_id,
                content=chunk_text,
                metadata=metadata,
                chunk_index=i,
                total_chunks=len(chunk_texts),
            )
            chunks.append(chunk)

        return chunks

    def _split_text(self, text: str) -> Generator[str, None, None]:
        """
        Split text into chunks using configured separators.

        Args:
            text: Text to split.

        Yields:
            Text chunks.
        """
        chunk_size = self.config.chunk_size
        overlap = self.config.chunk_overlap
        min_size = self.config.min_chunk_size

        # First split by primary separator
        segments = text.split(self.config.separator)

        current_chunk = ""

        for segment in segments:
            segment = segment.strip()
            if not segment:
                continue

            # If segment alone is too large, split further
            if len(segment) > chunk_size:
                # Yield current chunk if exists
                if current_chunk and len(current_chunk) >= min_size:
                    yield current_chunk.strip()
                    # Keep overlap from end of current chunk
                    if overlap > 0:
                        current_chunk = current_chunk[-overlap:]
                    else:
                        current_chunk = ""

                # Split large segment
                for sub_chunk in self._split_large_segment(segment):
                    if len(sub_chunk) >= min_size:
                        yield sub_chunk.strip()

            # If adding segment would exceed chunk size
            elif len(current_chunk) + len(segment) + 2 > chunk_size:
                if current_chunk and len(current_chunk) >= min_size:
                    yield current_chunk.strip()
                    # Keep overlap
                    if overlap > 0:
                        current_chunk = current_chunk[-overlap:] + " " + segment
                    else:
                        current_chunk = segment
                else:
                    current_chunk = segment
            else:
                # Add to current chunk
                if current_chunk:
                    current_chunk += self.config.separator + segment
                else:
                    current_chunk = segment

        # Yield remaining chunk
        if current_chunk and len(current_chunk) >= min_size:
            yield current_chunk.strip()

    def _split_large_segment(self, text: str) -> Generator[str, None, None]:
        """
        Split a large text segment using secondary separators.

        Args:
            text: Large text segment to split.

        Yields:
            Smaller text chunks.
        """
        chunk_size = self.config.chunk_size
        overlap = self.config.chunk_overlap

        # Try each secondary separator
        for sep in self.config.secondary_separators:
            if sep in text:
                parts = text.split(sep)
                current = ""

                for part in parts:
                    if len(current) + len(part) + len(sep) <= chunk_size:
                        current += (sep if current else "") + part
                    else:
                        if current:
                            yield current
                        current = part[-overlap:] + part if overlap else part

                if current:
                    yield current
                return

        # Fall back to fixed-size chunks
        for i in range(0, len(text), chunk_size - overlap):
            chunk = text[i : i + chunk_size]
            if chunk:
                yield chunk

    def _detect_type(self, path: Path) -> DocumentType:
        """
        Detect document type from file extension.

        Args:
            path: File path.

        Returns:
            Detected document type.
        """
        suffix = path.suffix.lower()
        type_map = {
            ".pdf": DocumentType.PDF,
            ".txt": DocumentType.TXT,
            ".md": DocumentType.MARKDOWN,
            ".markdown": DocumentType.MARKDOWN,
        }
        return type_map.get(suffix, DocumentType.UNKNOWN)

    def _extract_content(self, path: Path, doc_type: DocumentType) -> str:
        """
        Extract text content from document.

        Args:
            path: File path.
            doc_type: Document type.

        Returns:
            Extracted text content.

        Raises:
            ValueError: If document type is not supported.
        """
        if doc_type == DocumentType.PDF:
            return self._extract_pdf(path)
        elif doc_type in (DocumentType.TXT, DocumentType.MARKDOWN):
            return self._extract_text(path)
        else:
            raise ValueError(f"Unsupported document type: {doc_type}")

    def _extract_pdf(self, path: Path) -> str:
        """
        Extract text from PDF file.

        Args:
            path: PDF file path.

        Returns:
            Extracted text.

        Note:
            Requires PyMuPDF (fitz) to be installed.
            Falls back to placeholder if not available.
        """
        try:
            import fitz  # PyMuPDF

            doc = fitz.open(str(path))
            text_parts = []

            for page_num, page in enumerate(doc):
                text = page.get_text()
                if text.strip():
                    text_parts.append(f"[Page {page_num + 1}]\n{text}")

            doc.close()
            return "\n\n".join(text_parts)

        except ImportError:
            # Return placeholder for testing without PyMuPDF
            return f"[PDF content from {path.name} - install PyMuPDF for extraction]"

    def _extract_text(self, path: Path) -> str:
        """
        Extract text from TXT or Markdown file.

        Args:
            path: Text file path.

        Returns:
            File content.
        """
        return path.read_text(encoding="utf-8")

    def _generate_chunk_id(
        self,
        source: str,
        chunk_index: int,
        content: str,
    ) -> str:
        """
        Generate unique ID for a chunk.

        Args:
            source: Document source.
            chunk_index: Chunk index.
            content: Chunk content.

        Returns:
            Unique chunk ID.
        """
        hash_input = f"{source}:{chunk_index}:{content[:100]}"
        return hashlib.sha256(hash_input.encode()).hexdigest()[:16]
