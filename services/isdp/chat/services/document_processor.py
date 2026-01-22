"""
Document Processor Service

Handles document text extraction, chunking, embedding, and storage.
Supports multiple file formats: PDF, DOCX, XLSX, CSV, JSON, CAD (DXF), SVG.
"""

import asyncio
import logging
import re
from io import BytesIO
from pathlib import Path
from typing import Optional

from ..models.project import (
    DocumentChunk,
    ProcessingStatus,
    ContentStrategy,
    DocumentMetadata,
)
from ..repositories.project_repository import project_repository

logger = logging.getLogger(__name__)


# Try to import optional dependencies
try:
    import PyPDF2

    HAS_PYPDF2 = True
except ImportError:
    HAS_PYPDF2 = False

try:
    from docx import Document as DocxDocument

    HAS_DOCX = True
except ImportError:
    HAS_DOCX = False

try:
    import openpyxl

    HAS_OPENPYXL = True
except ImportError:
    HAS_OPENPYXL = False

try:
    import ezdxf

    HAS_EZDXF = True
except ImportError:
    HAS_EZDXF = False


class DocumentProcessorConfig:
    """Document processor configuration."""

    def __init__(
        self,
        chunk_size: int = 1000,
        chunk_overlap: int = 200,
        max_chunks: int = 500,
        embedding_model: str = "text-embedding-3-small",
        embedding_dimensions: int = 1536,
        summary_max_length: int = 500,
    ):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.max_chunks = max_chunks
        self.embedding_model = embedding_model
        self.embedding_dimensions = embedding_dimensions
        self.summary_max_length = summary_max_length


class DocumentProcessor:
    """
    Document processing service.

    Handles:
    - Text extraction from various file formats
    - Text chunking for RAG
    - Embedding generation
    - Chunk storage
    """

    def __init__(
        self,
        config: Optional[DocumentProcessorConfig] = None,
        embedding_client: Optional[object] = None,
        llm_client: Optional[object] = None,
    ):
        self.config = config or DocumentProcessorConfig()
        self._embedding_client = embedding_client
        self._llm_client = llm_client
        self.repo = project_repository

    async def process_document(
        self,
        document_id: str,
        file_path: str,
        file_type: str,
        strategy: ContentStrategy = ContentStrategy.AUTO,
    ) -> bool:
        """
        Process a document: extract, chunk, embed, and store.

        Args:
            document_id: Document ID
            file_path: Path to the document file
            file_type: File type (pdf, docx, xlsx, etc.)
            strategy: Content injection strategy

        Returns:
            True if processing succeeded
        """
        logger.info(f"Processing document {document_id}: {file_path}")

        # Update status to processing
        await self.repo.update_document_status(
            document_id, ProcessingStatus.PROCESSING
        )

        try:
            # Read file
            file_content = Path(file_path).read_bytes()

            # Extract text
            text, metadata = await self._extract_text(file_content, file_type)
            if not text:
                raise ValueError("Failed to extract text from document")

            # Determine actual strategy
            actual_strategy = await self._determine_strategy(text, strategy)

            # Generate summary if needed
            summary = None
            if actual_strategy in [ContentStrategy.SUMMARY, ContentStrategy.AUTO]:
                summary = await self._generate_summary(text)

            # Chunk and embed if RAG enabled
            chunk_count = 0
            if actual_strategy in [ContentStrategy.RAG, ContentStrategy.AUTO]:
                chunks = self._chunk_text(text, document_id)
                if chunks:
                    # Generate embeddings
                    await self._embed_chunks(chunks)

                    # Store chunks
                    chunk_count = await self.repo.create_chunks(chunks)
                    logger.info(f"Stored {chunk_count} chunks for document {document_id}")

            # Update document with processed content
            full_text = text if actual_strategy == ContentStrategy.FULL_TEXT else None
            await self.repo.update_document_content(
                document_id=document_id,
                full_text=full_text,
                summary=summary,
                chunk_count=chunk_count,
                metadata=metadata.model_dump() if metadata else None,
            )

            logger.info(f"Document {document_id} processed successfully")
            return True

        except Exception as e:
            logger.error(f"Failed to process document {document_id}: {e}")
            await self.repo.update_document_status(
                document_id, ProcessingStatus.FAILED, str(e)
            )
            return False

    async def _extract_text(
        self, content: bytes, file_type: str
    ) -> tuple[str, Optional[DocumentMetadata]]:
        """Extract text from document content."""
        extractors = {
            "pdf": self._extract_pdf,
            "docx": self._extract_docx,
            "doc": self._extract_docx,  # Try docx parser
            "xlsx": self._extract_xlsx,
            "xls": self._extract_xlsx,
            "csv": self._extract_csv,
            "json": self._extract_json,
            "txt": self._extract_txt,
            "markdown": self._extract_txt,
            "md": self._extract_txt,
            "cad": self._extract_cad,
            "dxf": self._extract_cad,
            "dwg": self._extract_cad,
            "svg": self._extract_svg,
        }

        extractor = extractors.get(file_type.lower())
        if not extractor:
            logger.warning(f"No extractor for file type: {file_type}")
            return "", None

        try:
            return await extractor(content)
        except Exception as e:
            logger.error(f"Extraction failed for {file_type}: {e}")
            return "", None

    async def _extract_pdf(
        self, content: bytes
    ) -> tuple[str, Optional[DocumentMetadata]]:
        """Extract text from PDF."""
        if not HAS_PYPDF2:
            logger.error("PyPDF2 not installed")
            return "", None

        try:
            reader = PyPDF2.PdfReader(BytesIO(content))
            pages = []
            for page in reader.pages:
                text = page.extract_text()
                if text:
                    pages.append(text)

            full_text = "\n\n".join(pages)
            metadata = DocumentMetadata(
                page_count=len(reader.pages),
                word_count=len(full_text.split()),
            )
            return full_text, metadata

        except Exception as e:
            logger.error(f"PDF extraction failed: {e}")
            return "", None

    async def _extract_docx(
        self, content: bytes
    ) -> tuple[str, Optional[DocumentMetadata]]:
        """Extract text from DOCX."""
        if not HAS_DOCX:
            logger.error("python-docx not installed")
            return "", None

        try:
            doc = DocxDocument(BytesIO(content))
            paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
            full_text = "\n\n".join(paragraphs)

            metadata = DocumentMetadata(
                word_count=len(full_text.split()),
            )
            return full_text, metadata

        except Exception as e:
            logger.error(f"DOCX extraction failed: {e}")
            return "", None

    async def _extract_xlsx(
        self, content: bytes
    ) -> tuple[str, Optional[DocumentMetadata]]:
        """Extract text from XLSX."""
        if not HAS_OPENPYXL:
            logger.error("openpyxl not installed")
            return "", None

        try:
            workbook = openpyxl.load_workbook(BytesIO(content), data_only=True)
            sheets_text = []

            for sheet_name in workbook.sheetnames:
                sheet = workbook[sheet_name]
                rows = []
                for row in sheet.iter_rows(values_only=True):
                    cells = [str(cell) if cell is not None else "" for cell in row]
                    if any(cells):
                        rows.append(" | ".join(cells))

                if rows:
                    sheet_text = f"## Sheet: {sheet_name}\n" + "\n".join(rows)
                    sheets_text.append(sheet_text)

            full_text = "\n\n".join(sheets_text)
            metadata = DocumentMetadata(
                page_count=len(workbook.sheetnames),
                word_count=len(full_text.split()),
            )
            return full_text, metadata

        except Exception as e:
            logger.error(f"XLSX extraction failed: {e}")
            return "", None

    async def _extract_csv(
        self, content: bytes
    ) -> tuple[str, Optional[DocumentMetadata]]:
        """Extract text from CSV."""
        try:
            import csv
            from io import StringIO

            # Try different encodings
            for encoding in ["utf-8", "gb2312", "gbk", "latin-1"]:
                try:
                    text = content.decode(encoding)
                    break
                except UnicodeDecodeError:
                    continue
            else:
                text = content.decode("utf-8", errors="replace")

            reader = csv.reader(StringIO(text))
            rows = [" | ".join(row) for row in reader]
            full_text = "\n".join(rows)

            metadata = DocumentMetadata(
                word_count=len(full_text.split()),
                encoding=encoding,
            )
            return full_text, metadata

        except Exception as e:
            logger.error(f"CSV extraction failed: {e}")
            return "", None

    async def _extract_json(
        self, content: bytes
    ) -> tuple[str, Optional[DocumentMetadata]]:
        """Extract text from JSON."""
        try:
            import json

            data = json.loads(content.decode("utf-8"))
            full_text = json.dumps(data, ensure_ascii=False, indent=2)

            metadata = DocumentMetadata(
                word_count=len(full_text.split()),
            )
            return full_text, metadata

        except Exception as e:
            logger.error(f"JSON extraction failed: {e}")
            return "", None

    async def _extract_txt(
        self, content: bytes
    ) -> tuple[str, Optional[DocumentMetadata]]:
        """Extract text from plain text files."""
        try:
            # Try different encodings
            for encoding in ["utf-8", "gb2312", "gbk", "latin-1"]:
                try:
                    text = content.decode(encoding)
                    break
                except UnicodeDecodeError:
                    continue
            else:
                text = content.decode("utf-8", errors="replace")

            metadata = DocumentMetadata(
                word_count=len(text.split()),
            )
            return text, metadata

        except Exception as e:
            logger.error(f"TXT extraction failed: {e}")
            return "", None

    async def _extract_cad(
        self, content: bytes
    ) -> tuple[str, Optional[DocumentMetadata]]:
        """Extract metadata and text from CAD files (DXF)."""
        if not HAS_EZDXF:
            logger.error("ezdxf not installed")
            return "", None

        try:
            import tempfile

            # ezdxf needs a file, not bytes
            with tempfile.NamedTemporaryFile(suffix=".dxf", delete=False) as f:
                f.write(content)
                f.flush()
                doc = ezdxf.readfile(f.name)

            # Extract text entities and metadata
            texts = []
            for entity in doc.modelspace():
                if entity.dxftype() == "TEXT":
                    texts.append(entity.dxf.text)
                elif entity.dxftype() == "MTEXT":
                    texts.append(entity.text)

            # Extract layer info
            layers = [layer.dxf.name for layer in doc.layers]

            full_text = f"CAD文件信息:\n层: {', '.join(layers)}\n\n文本内容:\n" + "\n".join(texts)

            metadata = DocumentMetadata(
                extra={"layers": layers, "text_count": len(texts)},
            )
            return full_text, metadata

        except Exception as e:
            logger.error(f"CAD extraction failed: {e}")
            return "", None

    async def _extract_svg(
        self, content: bytes
    ) -> tuple[str, Optional[DocumentMetadata]]:
        """Extract text from SVG."""
        try:
            import xml.etree.ElementTree as ET

            root = ET.fromstring(content)
            namespace = {"svg": "http://www.w3.org/2000/svg"}

            # Extract text elements
            texts = []
            for text_elem in root.iter():
                if text_elem.text and text_elem.text.strip():
                    texts.append(text_elem.text.strip())

            full_text = "SVG文件文本内容:\n" + "\n".join(texts)

            metadata = DocumentMetadata(
                word_count=len(full_text.split()),
            )
            return full_text, metadata

        except Exception as e:
            logger.error(f"SVG extraction failed: {e}")
            return "", None

    async def _determine_strategy(
        self, text: str, requested: ContentStrategy
    ) -> ContentStrategy:
        """Determine the best content strategy based on document size."""
        if requested != ContentStrategy.AUTO:
            return requested

        # Estimate tokens (rough: 1 token ≈ 4 chars for Chinese, 4-5 for English)
        char_count = len(text)
        estimated_tokens = char_count // 3  # Conservative estimate

        if estimated_tokens < 2000:
            # Small document: use full text
            return ContentStrategy.FULL_TEXT
        elif estimated_tokens < 8000:
            # Medium: use summary + RAG
            return ContentStrategy.RAG
        else:
            # Large: RAG only
            return ContentStrategy.RAG

    def _chunk_text(
        self, text: str, document_id: str
    ) -> list[DocumentChunk]:
        """Split text into chunks for embedding."""
        if not text:
            return []

        chunks = []
        chunk_size = self.config.chunk_size
        overlap = self.config.chunk_overlap

        # Split by paragraphs first, then combine
        paragraphs = re.split(r"\n\s*\n", text)
        current_chunk = ""
        chunk_index = 0

        for para in paragraphs:
            para = para.strip()
            if not para:
                continue

            # If adding this paragraph exceeds chunk size
            if len(current_chunk) + len(para) > chunk_size:
                if current_chunk:
                    chunks.append(
                        DocumentChunk(
                            document_id=document_id,
                            chunk_index=chunk_index,
                            content=current_chunk.strip(),
                            token_count=len(current_chunk) // 3,
                        )
                    )
                    chunk_index += 1

                    # Keep overlap
                    if overlap > 0 and len(current_chunk) > overlap:
                        current_chunk = current_chunk[-overlap:]
                    else:
                        current_chunk = ""

                # If single paragraph is too long, split it
                if len(para) > chunk_size:
                    # Split by sentences
                    sentences = re.split(r"([。！？.!?])", para)
                    for i in range(0, len(sentences), 2):
                        sentence = sentences[i]
                        if i + 1 < len(sentences):
                            sentence += sentences[i + 1]

                        if len(current_chunk) + len(sentence) > chunk_size:
                            if current_chunk:
                                chunks.append(
                                    DocumentChunk(
                                        document_id=document_id,
                                        chunk_index=chunk_index,
                                        content=current_chunk.strip(),
                                        token_count=len(current_chunk) // 3,
                                    )
                                )
                                chunk_index += 1
                                current_chunk = ""

                        current_chunk += sentence
                else:
                    current_chunk += para + "\n\n"
            else:
                current_chunk += para + "\n\n"

            # Stop if max chunks reached
            if chunk_index >= self.config.max_chunks:
                break

        # Add remaining content
        if current_chunk.strip() and chunk_index < self.config.max_chunks:
            chunks.append(
                DocumentChunk(
                    document_id=document_id,
                    chunk_index=chunk_index,
                    content=current_chunk.strip(),
                    token_count=len(current_chunk) // 3,
                )
            )

        logger.info(f"Created {len(chunks)} chunks from document")
        return chunks

    async def _embed_chunks(self, chunks: list[DocumentChunk]) -> None:
        """Generate embeddings for chunks."""
        if not self._embedding_client:
            logger.warning("No embedding client configured, skipping embeddings")
            return

        try:
            texts = [chunk.content for chunk in chunks]

            # Call embedding API (implementation depends on client)
            embeddings = await self._embedding_client.embed_batch(texts)

            for chunk, embedding in zip(chunks, embeddings):
                chunk.embedding = embedding

        except Exception as e:
            logger.error(f"Embedding generation failed: {e}")

    async def _generate_summary(self, text: str) -> Optional[str]:
        """Generate a summary of the document."""
        if not self._llm_client:
            # Simple extractive summary
            sentences = re.split(r"[。！？.!?]", text)
            summary_sentences = sentences[: min(5, len(sentences))]
            return "。".join(s.strip() for s in summary_sentences if s.strip())[:500]

        try:
            # Use LLM for abstractive summary
            prompt = f"""请为以下文档生成一个简洁的摘要(不超过200字):

{text[:4000]}

摘要:"""

            response = await self._llm_client.complete(prompt)
            return response[:self.config.summary_max_length]

        except Exception as e:
            logger.error(f"Summary generation failed: {e}")
            return None


# Singleton instance
document_processor = DocumentProcessor()
