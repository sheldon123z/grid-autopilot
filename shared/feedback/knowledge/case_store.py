"""
Experience case store for fault resolution cases.

Stores resolved fault cases for similarity search and learning.
"""

import logging
import uuid
from datetime import datetime
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class CaseStatus(str, Enum):
    """Status of an experience case."""

    PENDING_APPROVAL = "pending_approval"
    APPROVED = "approved"
    REJECTED = "rejected"
    ARCHIVED = "archived"


class CaseSensitivity(str, Enum):
    """Sensitivity level of a case."""

    PUBLIC = "public"
    INTERNAL = "internal"
    SENSITIVE = "sensitive"
    CONFIDENTIAL = "confidential"


class ExperienceCase(BaseModel):
    """An experience case from resolved fault."""

    case_id: str
    fault_type: str
    symptoms: list[str] = Field(default_factory=list)
    resolution_steps: list[str] = Field(default_factory=list)
    resolution_summary: str
    root_cause: Optional[str] = None
    affected_devices: list[str] = Field(default_factory=list)
    time_to_resolve_minutes: Optional[float] = None
    operator_id: Optional[str] = None

    # Metadata
    status: CaseStatus = CaseStatus.PENDING_APPROVAL
    sensitivity: CaseSensitivity = CaseSensitivity.INTERNAL
    created_at: datetime = Field(default_factory=datetime.utcnow)
    approved_at: Optional[datetime] = None
    approved_by: Optional[str] = None

    # Vectorization
    embedding: Optional[list[float]] = None
    embedding_model: Optional[str] = None

    # Context
    context: dict[str, Any] = Field(default_factory=dict)
    tags: list[str] = Field(default_factory=list)

    def to_search_text(self) -> str:
        """Generate text for similarity search.

        Returns:
            Concatenated text for embedding
        """
        parts = [
            f"Fault type: {self.fault_type}",
            f"Symptoms: {', '.join(self.symptoms)}",
            f"Resolution: {self.resolution_summary}",
        ]
        if self.root_cause:
            parts.append(f"Root cause: {self.root_cause}")
        if self.affected_devices:
            parts.append(f"Devices: {', '.join(self.affected_devices)}")
        return " | ".join(parts)


class CaseSearchResult(BaseModel):
    """Result of a case similarity search."""

    case: ExperienceCase
    similarity_score: float
    matched_symptoms: list[str] = Field(default_factory=list)


class CaseStoreConfig(BaseModel):
    """Configuration for case store."""

    require_approval_for_sensitive: bool = Field(
        True, description="Require approval for sensitive cases"
    )
    auto_approve_threshold: CaseSensitivity = Field(
        CaseSensitivity.PUBLIC,
        description="Auto-approve cases at or below this sensitivity",
    )
    max_search_results: int = Field(10, description="Maximum search results")
    similarity_threshold: float = Field(0.7, description="Minimum similarity for results")


class CaseStore:
    """Stores and retrieves experience cases.

    Provides:
    - Case ingestion with approval workflow
    - Similarity search using vector embeddings
    - Case lifecycle management
    """

    def __init__(
        self,
        config: Optional[CaseStoreConfig] = None,
        vectorizer: Optional[Any] = None,
        vector_store: Optional[Any] = None,
    ):
        """Initialize case store.

        Args:
            config: Store configuration
            vectorizer: Embedding generator
            vector_store: Vector database for similarity search
        """
        self.config = config or CaseStoreConfig()
        self.vectorizer = vectorizer
        self.vector_store = vector_store
        self._cases: dict[str, ExperienceCase] = {}
        self._pending_cases: list[str] = []

    async def ingest_case(
        self,
        fault_type: str,
        symptoms: list[str],
        resolution_steps: list[str],
        resolution_summary: str,
        root_cause: Optional[str] = None,
        affected_devices: Optional[list[str]] = None,
        time_to_resolve_minutes: Optional[float] = None,
        operator_id: Optional[str] = None,
        sensitivity: CaseSensitivity = CaseSensitivity.INTERNAL,
        context: Optional[dict[str, Any]] = None,
        tags: Optional[list[str]] = None,
    ) -> ExperienceCase:
        """Ingest a resolved fault case.

        Args:
            fault_type: Type of fault
            symptoms: List of symptoms observed
            resolution_steps: Steps taken to resolve
            resolution_summary: Summary of resolution
            root_cause: Root cause if identified
            affected_devices: Devices affected
            time_to_resolve_minutes: Time to resolve
            operator_id: Operator who resolved
            sensitivity: Case sensitivity level
            context: Additional context
            tags: Tags for categorization

        Returns:
            Created experience case
        """
        case = ExperienceCase(
            case_id=f"case_{uuid.uuid4().hex[:12]}",
            fault_type=fault_type,
            symptoms=symptoms,
            resolution_steps=resolution_steps,
            resolution_summary=resolution_summary,
            root_cause=root_cause,
            affected_devices=affected_devices or [],
            time_to_resolve_minutes=time_to_resolve_minutes,
            operator_id=operator_id,
            sensitivity=sensitivity,
            context=context or {},
            tags=tags or [],
        )

        # Check if approval needed
        needs_approval = self.config.require_approval_for_sensitive and self._sensitivity_level(
            sensitivity
        ) > self._sensitivity_level(self.config.auto_approve_threshold)

        if needs_approval:
            case.status = CaseStatus.PENDING_APPROVAL
            self._pending_cases.append(case.case_id)
        else:
            case.status = CaseStatus.APPROVED
            case.approved_at = datetime.utcnow()
            case.approved_by = "auto"

            # Vectorize for search
            await self._vectorize_case(case)

        self._cases[case.case_id] = case
        logger.info(f"Ingested case {case.case_id} with status {case.status}")

        return case

    async def approve_case(
        self,
        case_id: str,
        approver: str,
    ) -> bool:
        """Approve a pending case.

        Args:
            case_id: Case to approve
            approver: Person approving

        Returns:
            True if approved
        """
        if case_id not in self._cases:
            return False

        case = self._cases[case_id]
        if case.status != CaseStatus.PENDING_APPROVAL:
            return False

        case.status = CaseStatus.APPROVED
        case.approved_at = datetime.utcnow()
        case.approved_by = approver

        # Vectorize for search
        await self._vectorize_case(case)

        # Remove from pending
        if case_id in self._pending_cases:
            self._pending_cases.remove(case_id)

        logger.info(f"Case {case_id} approved by {approver}")
        return True

    async def reject_case(
        self,
        case_id: str,
        rejector: str,
        reason: str,
    ) -> bool:
        """Reject a pending case.

        Args:
            case_id: Case to reject
            rejector: Person rejecting
            reason: Rejection reason

        Returns:
            True if rejected
        """
        if case_id not in self._cases:
            return False

        case = self._cases[case_id]
        case.status = CaseStatus.REJECTED
        case.context["rejection_reason"] = reason
        case.context["rejected_by"] = rejector
        case.context["rejected_at"] = datetime.utcnow().isoformat()

        # Remove from pending
        if case_id in self._pending_cases:
            self._pending_cases.remove(case_id)

        logger.info(f"Case {case_id} rejected by {rejector}")
        return True

    async def search_similar(
        self,
        query_symptoms: list[str],
        fault_type: Optional[str] = None,
        max_results: Optional[int] = None,
    ) -> list[CaseSearchResult]:
        """Search for similar cases.

        Args:
            query_symptoms: Symptoms to match
            fault_type: Optional fault type filter
            max_results: Maximum results to return

        Returns:
            List of similar cases with scores
        """
        max_results = max_results or self.config.max_search_results

        # Get approved cases only
        approved_cases = [c for c in self._cases.values() if c.status == CaseStatus.APPROVED]

        # Filter by fault type if specified
        if fault_type:
            approved_cases = [c for c in approved_cases if c.fault_type == fault_type]

        if not approved_cases:
            return []

        # If we have a vector store, use vector similarity
        if self.vector_store:
            return await self._vector_search(query_symptoms, approved_cases, max_results)

        # Fall back to symptom matching
        return self._symptom_match_search(query_symptoms, approved_cases, max_results)

    async def get_case(self, case_id: str) -> Optional[ExperienceCase]:
        """Get a case by ID.

        Args:
            case_id: Case identifier

        Returns:
            Case or None if not found
        """
        return self._cases.get(case_id)

    def get_pending_cases(self) -> list[ExperienceCase]:
        """Get all pending cases.

        Returns:
            List of pending cases
        """
        return [self._cases[cid] for cid in self._pending_cases if cid in self._cases]

    def get_cases_by_fault_type(self, fault_type: str) -> list[ExperienceCase]:
        """Get approved cases by fault type.

        Args:
            fault_type: Fault type to filter

        Returns:
            List of matching cases
        """
        return [
            c
            for c in self._cases.values()
            if c.status == CaseStatus.APPROVED and c.fault_type == fault_type
        ]

    def get_statistics(self) -> dict[str, Any]:
        """Get case store statistics.

        Returns:
            Statistics dictionary
        """
        total = len(self._cases)
        approved = sum(1 for c in self._cases.values() if c.status == CaseStatus.APPROVED)
        pending = len(self._pending_cases)
        rejected = sum(1 for c in self._cases.values() if c.status == CaseStatus.REJECTED)

        fault_types: dict[str, int] = {}
        for case in self._cases.values():
            if case.status == CaseStatus.APPROVED:
                fault_types[case.fault_type] = fault_types.get(case.fault_type, 0) + 1

        return {
            "total_cases": total,
            "approved_cases": approved,
            "pending_cases": pending,
            "rejected_cases": rejected,
            "fault_type_distribution": fault_types,
        }

    async def _vectorize_case(self, case: ExperienceCase) -> None:
        """Generate embedding for a case."""
        if not self.vectorizer:
            return

        try:
            search_text = case.to_search_text()
            embedding = await self.vectorizer.embed(search_text)
            case.embedding = embedding
            case.embedding_model = getattr(self.vectorizer, "model_name", "unknown")

            # Add to vector store if available
            if self.vector_store:
                await self.vector_store.add(
                    case.case_id,
                    embedding,
                    metadata={"fault_type": case.fault_type},
                )

        except Exception as e:
            logger.warning(f"Failed to vectorize case {case.case_id}: {e}")

    async def _vector_search(
        self,
        query_symptoms: list[str],
        cases: list[ExperienceCase],
        max_results: int,
    ) -> list[CaseSearchResult]:
        """Search using vector similarity."""
        query_text = ", ".join(query_symptoms)

        try:
            query_embedding = await self.vectorizer.embed(query_text)
            results = await self.vector_store.search(
                query_embedding,
                limit=max_results,
            )

            search_results = []
            for result in results:
                case_id = result["id"]
                if case_id in self._cases:
                    case = self._cases[case_id]
                    matched = [
                        s for s in query_symptoms if s.lower() in case.to_search_text().lower()
                    ]
                    search_results.append(
                        CaseSearchResult(
                            case=case,
                            similarity_score=result["score"],
                            matched_symptoms=matched,
                        )
                    )

            return search_results

        except Exception as e:
            logger.warning(f"Vector search failed: {e}, falling back to symptom match")
            return self._symptom_match_search(query_symptoms, cases, max_results)

    def _symptom_match_search(
        self,
        query_symptoms: list[str],
        cases: list[ExperienceCase],
        max_results: int,
    ) -> list[CaseSearchResult]:
        """Search using symptom overlap."""
        results = []

        query_symptoms_lower = {s.lower() for s in query_symptoms}

        for case in cases:
            case_symptoms_lower = {s.lower() for s in case.symptoms}
            matched = query_symptoms_lower & case_symptoms_lower

            if matched:
                # Calculate Jaccard similarity
                union = query_symptoms_lower | case_symptoms_lower
                similarity = len(matched) / len(union) if union else 0

                if similarity >= self.config.similarity_threshold:
                    results.append(
                        CaseSearchResult(
                            case=case,
                            similarity_score=similarity,
                            matched_symptoms=list(matched),
                        )
                    )

        # Sort by similarity and limit
        results.sort(key=lambda r: r.similarity_score, reverse=True)
        return results[:max_results]

    def _sensitivity_level(self, sensitivity: CaseSensitivity) -> int:
        """Get numeric sensitivity level."""
        levels = {
            CaseSensitivity.PUBLIC: 0,
            CaseSensitivity.INTERNAL: 1,
            CaseSensitivity.SENSITIVE: 2,
            CaseSensitivity.CONFIDENTIAL: 3,
        }
        return levels.get(sensitivity, 1)
