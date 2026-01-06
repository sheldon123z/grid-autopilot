"""
RAG Pipeline for ISDP Retrieval Service.

Provides end-to-end Retrieval-Augmented Generation with
context building and LLM-based answer generation.
"""

import asyncio
from datetime import datetime
from typing import Any, Optional, Union

from pydantic import BaseModel, Field

from .config import LLMConfig, RetrievalConfig
from .retriever.dense_retriever import DenseRetriever, RetrievalResponse, RetrievalResult
from .retriever.hybrid_retriever import HybridRetriever
from .retriever.reranker import Reranker, RerankResponse


class RAGContext(BaseModel):
    """Context information for RAG generation."""

    documents: list[RetrievalResult] = Field(
        default_factory=list,
        description="Retrieved documents used for context",
    )
    formatted_context: str = Field(
        default="",
        description="Formatted context string for LLM",
    )
    total_tokens: Optional[int] = Field(
        default=None,
        description="Estimated token count of context",
    )


class RAGResponse(BaseModel):
    """Response from RAG pipeline."""

    query: str = Field(..., description="Original query")
    answer: str = Field(..., description="Generated answer")
    context: RAGContext = Field(
        default_factory=RAGContext,
        description="Context used for generation",
    )
    sources: list[str] = Field(
        default_factory=list,
        description="Source references",
    )
    retrieval_took_ms: float = Field(
        default=0.0,
        description="Retrieval time in milliseconds",
    )
    generation_took_ms: float = Field(
        default=0.0,
        description="Generation time in milliseconds",
    )
    total_took_ms: float = Field(
        default=0.0,
        description="Total time in milliseconds",
    )
    model: str = Field(default="", description="LLM model used")


class MockLLMClient:
    """
    Mock LLM client for testing without actual LLM.

    Generates responses based on context keywords.
    """

    def __init__(self, model_name: str = "mock-llm"):
        """
        Initialize mock LLM client.

        Args:
            model_name: Model name for identification.
        """
        self.model_name = model_name

    async def generate(
        self,
        prompt: str,
        max_tokens: int = 1024,
        temperature: float = 0.7,
    ) -> str:
        """
        Generate mock response.

        Args:
            prompt: Input prompt.
            max_tokens: Maximum tokens (ignored).
            temperature: Temperature (ignored).

        Returns:
            Mock generated response.
        """
        # Extract query from prompt
        if "Question:" in prompt and "Answer:" in prompt:
            query_start = prompt.find("Question:") + 9
            query_end = prompt.find("Answer:")
            query = prompt[query_start:query_end].strip()
        else:
            query = "the query"

        # Check if context is present
        if "Context:" in prompt:
            context_start = prompt.find("Context:") + 8
            context_end = prompt.find("Question:")
            context = prompt[context_start:context_end].strip()

            if context:
                # Generate response mentioning context
                return (
                    f"Based on the provided context about {query[:50]}..., "
                    f"here is the relevant information extracted from the documents. "
                    f"The context mentions key points that address your question."
                )

        return (
            f"I don't have enough context to answer your question about '{query}'. "
            f"Please provide more relevant documents for accurate information."
        )


class RAGPipeline:
    """
    RAG (Retrieval-Augmented Generation) Pipeline.

    Orchestrates retrieval, optional reranking, context building,
    and LLM-based answer generation.
    """

    # Default system prompt for power grid domain
    SYSTEM_PROMPT = """You are an expert assistant for power grid operations and scheduling.
Your role is to provide accurate, helpful answers based on the provided context.
Always cite specific information from the context when answering.
If the context doesn't contain enough information, acknowledge the limitation.
Respond in the same language as the question."""

    # Default RAG prompt template
    RAG_PROMPT_TEMPLATE = """Context:
{context}

Question: {query}

Answer based on the context above. If the context doesn't provide enough information, say so clearly."""

    def __init__(
        self,
        retriever: Union[DenseRetriever, HybridRetriever],
        reranker: Optional[Reranker] = None,
        llm_config: Optional[LLMConfig] = None,
        retrieval_config: Optional[RetrievalConfig] = None,
        use_mock_llm: bool = False,
    ):
        """
        Initialize RAG pipeline.

        Args:
            retriever: Retriever instance (dense or hybrid).
            reranker: Optional reranker for precision improvement.
            llm_config: LLM configuration.
            retrieval_config: Retrieval configuration.
            use_mock_llm: Use mock LLM for testing.
        """
        self.retriever = retriever
        self.reranker = reranker
        self.llm_config = llm_config or LLMConfig()
        self.retrieval_config = retrieval_config or RetrievalConfig()
        self._use_mock_llm = use_mock_llm
        self._llm_client: Optional[Any] = None

    async def initialize(self) -> None:
        """Initialize LLM client."""
        if self._llm_client is not None:
            return

        if self._use_mock_llm:
            self._llm_client = MockLLMClient(model_name="mock-llm")
            return

        try:
            # Try OpenAI-compatible client (vLLM, etc.)
            from openai import AsyncOpenAI

            self._llm_client = AsyncOpenAI(
                base_url=self.llm_config.api_base,
                api_key=self.llm_config.api_key,
                timeout=self.llm_config.timeout,
            )
        except ImportError:
            # Use mock if openai not available
            self._llm_client = MockLLMClient(model_name="mock-llm")
            self._use_mock_llm = True

    async def query(
        self,
        query: str,
        top_k: Optional[int] = None,
        rerank_top_k: Optional[int] = None,
        collection_name: Optional[str] = None,
        system_prompt: Optional[str] = None,
        prompt_template: Optional[str] = None,
    ) -> RAGResponse:
        """
        Execute RAG query: retrieve, optionally rerank, and generate.

        Args:
            query: User query.
            top_k: Number of documents to retrieve.
            rerank_top_k: Number of documents after reranking.
            collection_name: Collection to search.
            system_prompt: Custom system prompt.
            prompt_template: Custom prompt template.

        Returns:
            RAGResponse with answer and context.
        """
        import time
        start_time = time.time()

        top_k = top_k or self.retrieval_config.top_k
        rerank_top_k = rerank_top_k or self.retrieval_config.rerank_top_k

        # Initialize LLM if needed
        await self.initialize()

        # Step 1: Retrieve documents
        retrieval_start = time.time()
        retrieval_response = await self.retriever.retrieve(
            query=query,
            top_k=top_k,
            collection_name=collection_name,
        )
        retrieval_took_ms = (time.time() - retrieval_start) * 1000

        # Step 2: Optionally rerank
        if self.reranker and self.retrieval_config.enable_rerank:
            rerank_response = await self.reranker.rerank(
                query=query,
                results=retrieval_response.results,
                top_k=rerank_top_k,
            )
            # Convert rerank results back to retrieval results
            context_docs = [
                RetrievalResult(
                    id=r.id,
                    content=r.content,
                    score=r.final_score,
                    source=r.source,
                    metadata=r.metadata,
                )
                for r in rerank_response.results
            ]
        else:
            context_docs = retrieval_response.results[:rerank_top_k]

        # Step 3: Build context
        context = self._build_context(context_docs)

        # Step 4: Generate answer
        generation_start = time.time()
        answer = await self._generate_answer(
            query=query,
            context=context,
            system_prompt=system_prompt,
            prompt_template=prompt_template,
        )
        generation_took_ms = (time.time() - generation_start) * 1000

        # Build sources list
        sources = list(set(
            doc.source for doc in context_docs if doc.source
        ))

        total_took_ms = (time.time() - start_time) * 1000

        return RAGResponse(
            query=query,
            answer=answer,
            context=RAGContext(
                documents=context_docs,
                formatted_context=context.formatted_context,
            ),
            sources=sources,
            retrieval_took_ms=retrieval_took_ms,
            generation_took_ms=generation_took_ms,
            total_took_ms=total_took_ms,
            model=self.llm_config.model_name,
        )

    def _build_context(
        self,
        documents: list[RetrievalResult],
        max_tokens: Optional[int] = None,
    ) -> RAGContext:
        """
        Build context from retrieved documents.

        Args:
            documents: Retrieved documents.
            max_tokens: Maximum context tokens.

        Returns:
            RAGContext with formatted context.
        """
        if not documents:
            return RAGContext(
                documents=[],
                formatted_context="No relevant documents found.",
            )

        context_parts = []
        total_chars = 0
        max_chars = (max_tokens or 4000) * 4  # Rough char estimate

        for i, doc in enumerate(documents):
            # Format document with source
            source_info = f" (Source: {doc.source})" if doc.source else ""
            doc_text = f"[Document {i + 1}{source_info}]\n{doc.content}"

            if total_chars + len(doc_text) > max_chars:
                break

            context_parts.append(doc_text)
            total_chars += len(doc_text)

        formatted_context = "\n\n".join(context_parts)

        return RAGContext(
            documents=documents,
            formatted_context=formatted_context,
            total_tokens=total_chars // 4,  # Rough estimate
        )

    async def _generate_answer(
        self,
        query: str,
        context: RAGContext,
        system_prompt: Optional[str] = None,
        prompt_template: Optional[str] = None,
    ) -> str:
        """
        Generate answer using LLM.

        Args:
            query: User query.
            context: RAG context.
            system_prompt: Custom system prompt.
            prompt_template: Custom prompt template.

        Returns:
            Generated answer.
        """
        system_prompt = system_prompt or self.SYSTEM_PROMPT
        prompt_template = prompt_template or self.RAG_PROMPT_TEMPLATE

        # Format prompt
        prompt = prompt_template.format(
            context=context.formatted_context,
            query=query,
        )

        if self._use_mock_llm or isinstance(self._llm_client, MockLLMClient):
            return await self._llm_client.generate(
                prompt=prompt,
                max_tokens=self.llm_config.max_tokens,
                temperature=self.llm_config.temperature,
            )

        # Use OpenAI-compatible API
        try:
            response = await self._llm_client.chat.completions.create(
                model=self.llm_config.model_name,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt},
                ],
                max_tokens=self.llm_config.max_tokens,
                temperature=self.llm_config.temperature,
                top_p=self.llm_config.top_p,
            )
            return response.choices[0].message.content
        except Exception as e:
            return f"Error generating response: {str(e)}"

    async def retrieve_only(
        self,
        query: str,
        top_k: Optional[int] = None,
        collection_name: Optional[str] = None,
    ) -> RetrievalResponse:
        """
        Perform retrieval without generation.

        Args:
            query: User query.
            top_k: Number of documents.
            collection_name: Collection to search.

        Returns:
            RetrievalResponse with results.
        """
        return await self.retriever.retrieve(
            query=query,
            top_k=top_k,
            collection_name=collection_name,
        )

    def get_config(self) -> dict[str, Any]:
        """Get pipeline configuration as dictionary."""
        config = {
            "retriever": self.retriever.get_config() if hasattr(self.retriever, 'get_config') else {},
            "llm": {
                "model_name": self.llm_config.model_name,
                "api_base": self.llm_config.api_base,
                "max_tokens": self.llm_config.max_tokens,
                "temperature": self.llm_config.temperature,
            },
            "retrieval": {
                "top_k": self.retrieval_config.top_k,
                "rerank_top_k": self.retrieval_config.rerank_top_k,
                "enable_rerank": self.retrieval_config.enable_rerank,
            },
        }

        if self.reranker:
            config["reranker"] = self.reranker.get_config()

        return config
