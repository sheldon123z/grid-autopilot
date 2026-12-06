"""Tests for ISDP Retrieval (RAG) Service."""

from __future__ import annotations

from datetime import datetime

import pytest

from services.isdp.retrieval.config import (EmbeddingConfig, MilvusConfig,
                                            RetrievalConfig)
from services.isdp.retrieval.indexer.document_processor import (
    ChunkConfig, DocumentProcessor)
from services.isdp.retrieval.indexer.embedding_generator import \
    EmbeddingGenerator
from services.isdp.retrieval.indexer.milvus_indexer import MilvusIndexer
from services.isdp.retrieval.rag_pipeline import RAGPipeline
from services.isdp.retrieval.retriever.dense_retriever import (DenseRetriever,
                                                               RetrievalResult)
from services.isdp.retrieval.retriever.reranker import Reranker


def test_document_processor_chunking_is_stable():
    processor = DocumentProcessor(
        ChunkConfig(
            chunk_size=200,
            chunk_overlap=10,
            min_chunk_size=10,
            separator="\n\n",
        )
    )
    doc = processor.load_from_text(
        "Paragraph one.\n\nParagraph two is a bit longer.\n\nParagraph three.",
        source="unit_test",
        title="demo",
    )
    chunks = processor.process_document(doc)

    assert len(chunks) >= 1
    assert chunks[0].metadata.source == "unit_test"
    assert all(c.chunk_index >= 0 for c in chunks)
    assert all(c.total_chunks == len(chunks) for c in chunks)
    assert all(len(c.id) == 16 for c in chunks)


@pytest.mark.asyncio
async def test_embedding_generator_mock_is_deterministic():
    generator = EmbeddingGenerator(
        config=EmbeddingConfig(max_length=128, normalize_embeddings=True),
        use_mock=True,
    )
    vec1 = await generator.encode_single("transformer outage")
    vec2 = await generator.encode_single("transformer outage")

    assert vec1 == vec2
    assert len(vec1) == generator.dim


@pytest.mark.asyncio
async def test_dense_retriever_returns_exact_match_first():
    embedding_generator = EmbeddingGenerator(
        config=EmbeddingConfig(max_length=128, normalize_embeddings=True),
        use_mock=True,
    )
    milvus = MilvusIndexer(
        config=MilvusConfig(
            collection_name="unit_test_collection",
            dim=embedding_generator.dim,
        ),
        use_mock=True,
    )

    docs = [
        {
            "id": "doc-1",
            "content": "transformer outage",
            "source": "ops_manual",
            "created_at": datetime.now(),
        },
        {
            "id": "doc-2",
            "content": "busbar operation",
            "source": "ops_manual",
            "created_at": datetime.now(),
        },
    ]
    embeddings = (await embedding_generator.encode([d["content"] for d in docs])).embeddings
    await milvus.insert(docs, embeddings)

    retriever = DenseRetriever(
        embedding_generator=embedding_generator,
        milvus_indexer=milvus,
        config=RetrievalConfig(top_k=5, score_threshold=0.0),
    )
    response = await retriever.retrieve(query="transformer outage", top_k=2)

    assert response.total == 2
    assert response.results[0].id == "doc-1"
    assert response.results[0].score >= response.results[1].score


@pytest.mark.asyncio
async def test_reranker_mock_prioritizes_overlap():
    reranker = Reranker(use_mock=True)
    results = [
        RetrievalResult(
            id="a", content="transformer outage plan", score=0.5, source="", metadata={}
        ),
        RetrievalResult(id="b", content="busbar operation", score=0.9, source="", metadata={}),
        RetrievalResult(
            id="c", content="transformer maintenance", score=0.7, source="", metadata={}
        ),
    ]

    response = await reranker.rerank(query="transformer outage", results=results, top_k=2)

    assert [r.id for r in response.results] == ["a", "c"]


@pytest.mark.asyncio
async def test_rag_pipeline_uses_mock_llm_when_enabled():
    embedding_generator = EmbeddingGenerator(
        config=EmbeddingConfig(max_length=128, normalize_embeddings=True),
        use_mock=True,
    )
    milvus = MilvusIndexer(
        config=MilvusConfig(
            collection_name="unit_test_rag_collection",
            dim=embedding_generator.dim,
        ),
        use_mock=True,
    )
    docs = [
        {"id": "d1", "content": "transformer outage handling procedure", "source": "handbook"},
        {"id": "d2", "content": "routine inspection checklist", "source": "handbook"},
    ]
    embeddings = (await embedding_generator.encode([d["content"] for d in docs])).embeddings
    await milvus.insert(docs, embeddings)

    retriever = DenseRetriever(embedding_generator=embedding_generator, milvus_indexer=milvus)
    reranker = Reranker(use_mock=True)
    pipeline = RAGPipeline(retriever=retriever, reranker=reranker, use_mock_llm=True)

    response = await pipeline.query(
        "transformer outage handling procedure", top_k=2, rerank_top_k=1
    )

    assert response.query == "transformer outage handling procedure"
    assert "Based on the provided context" in response.answer
    assert len(response.context.documents) == 1
