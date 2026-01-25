"""Knowledge Skill Plugin.

This skill handles knowledge base Q&A, evidence citation,
and version management for domain knowledge.
"""

import logging
from datetime import datetime
from typing import Any
from uuid import uuid4

from .base import (
    SkillContext,
    SkillPlugin,
    SkillResult,
    SkillStatus,
)

logger = logging.getLogger(__name__)


class KnowledgeSkill(SkillPlugin):
    """Skill for knowledge base interactions.

    Handles:
    - Knowledge base RAG Q&A (connects to retrieval)
    - Evidence citation and annotation
    - Version management for knowledge entries
    """

    def __init__(self) -> None:
        super().__init__(
            name="knowledge",
            description="Knowledge base Q&A, evidence citation, and version management",
            version="1.0.0",
        )
        # Simulated knowledge base for demo
        self._knowledge_base: dict[str, dict] = self._init_knowledge_base()

    def _init_knowledge_base(self) -> dict[str, dict]:
        """Initialize sample knowledge base."""
        return {
            "transformer_maintenance": {
                "id": "KB-001",
                "title": "Transformer Maintenance Guide",
                "content": """
                Transformer maintenance procedures:
                1. Visual inspection of bushings and tank
                2. Oil level and quality check
                3. Temperature monitoring
                4. Insulation resistance testing
                5. Protective device verification

                Recommended frequency: Annually
                Critical indicators: Oil temperature > 85°C, DGA abnormalities
                """,
                "tags": ["transformer", "maintenance", "inspection"],
                "version": "2.1",
                "updated_at": "2025-01-01T00:00:00Z",
            },
            "alarm_handling": {
                "id": "KB-002",
                "title": "Alarm Handling Procedures",
                "content": """
                Alarm priority handling:
                - Critical: Immediate response required (<5 min)
                - High: Response within 15 minutes
                - Medium: Response within 1 hour
                - Low: Normal workflow handling

                Standard steps:
                1. Acknowledge alarm
                2. Assess impact and scope
                3. Coordinate with relevant parties
                4. Execute response procedures
                5. Document and close
                """,
                "tags": ["alarm", "procedure", "response"],
                "version": "1.5",
                "updated_at": "2025-01-15T00:00:00Z",
            },
            "fault_diagnosis": {
                "id": "KB-003",
                "title": "Fault Diagnosis Methodology",
                "content": """
                Fault diagnosis methodology:
                1. Evidence Collection
                   - Gather alarms, events, and logs
                   - Collect measurement data
                   - Review topology state

                2. Pattern Analysis
                   - Correlate time-coincident events
                   - Identify affected equipment
                   - Map propagation path

                3. Root Cause Identification
                   - Apply fault tree analysis
                   - Consider failure modes
                   - Validate with historical data

                4. Verification
                   - Cross-check with physical inspection
                   - Confirm with measurements
                """,
                "tags": ["fault", "diagnosis", "methodology"],
                "version": "3.0",
                "updated_at": "2024-12-01T00:00:00Z",
            },
            "voltage_fluctuation": {
                "id": "KB-004",
                "title": "Voltage Fluctuation Troubleshooting",
                "content": """
                Common causes of voltage fluctuation:
                1. Load variations
                2. Switching operations
                3. Fault conditions
                4. Generator instability
                5. Capacitor bank switching

                Diagnosis steps:
                1. Check load patterns
                2. Review switching logs
                3. Analyze waveforms
                4. Verify protection coordination

                Recommended actions:
                - Install voltage regulators
                - Optimize capacitor switching
                - Balance loads
                """,
                "tags": ["voltage", "fluctuation", "troubleshooting"],
                "version": "1.2",
                "updated_at": "2025-01-10T00:00:00Z",
            },
        }

    async def execute(self, context: SkillContext) -> SkillResult:
        """Execute knowledge skill.

        Supported operations:
        - search: Search knowledge base
        - query: Answer questions using knowledge
        - cite: Get citations for evidence
        - add_entry: Add new knowledge entry
        - update_entry: Update existing entry
        - get_versions: Get version history

        Args:
            context: Execution context with operation and data.

        Returns:
            SkillResult with knowledge operation outcome.
        """
        operation = context.input_data.get("operation", "search")

        try:
            if operation == "search":
                return await self._search(context)
            elif operation == "query":
                return await self._query(context)
            elif operation == "cite":
                return await self._cite(context)
            elif operation == "add_entry":
                return await self._add_entry(context)
            elif operation == "update_entry":
                return await self._update_entry(context)
            elif operation == "get_versions":
                return await self._get_versions(context)
            else:
                return SkillResult(
                    status=SkillStatus.FAILURE,
                    error=f"Unknown operation: {operation}",
                )
        except Exception as e:
            logger.error(f"Knowledge error: {e}")
            return SkillResult(
                status=SkillStatus.FAILURE,
                error=str(e),
            )

    async def _search(self, context: SkillContext) -> SkillResult:
        """Search knowledge base."""
        query = context.input_data.get("query", "")
        tags = context.input_data.get("tags", [])
        limit = context.input_data.get("limit", 5)

        if not query and not tags:
            return SkillResult(
                status=SkillStatus.FAILURE,
                error="Query or tags required for search",
            )

        results = []
        query_lower = query.lower()

        for key, entry in self._knowledge_base.items():
            # Simple keyword matching
            score = 0.0

            # Check title and content
            if query_lower:
                if query_lower in entry["title"].lower():
                    score += 0.5
                if query_lower in entry["content"].lower():
                    score += 0.3

            # Check tags
            if tags:
                matching_tags = set(tags) & set(entry.get("tags", []))
                score += len(matching_tags) * 0.2

            if score > 0:
                results.append(
                    {
                        "id": entry["id"],
                        "title": entry["title"],
                        "relevance_score": min(score, 1.0),
                        "tags": entry.get("tags", []),
                        "version": entry.get("version"),
                        "snippet": entry["content"][:200] + "...",
                    }
                )

        # Sort by relevance and limit
        results.sort(key=lambda x: x["relevance_score"], reverse=True)
        results = results[:limit]

        return SkillResult(
            status=SkillStatus.SUCCESS,
            data={
                "results": results,
                "query": query,
                "total_found": len(results),
            },
            message=f"Found {len(results)} relevant entries",
        )

    async def _query(self, context: SkillContext) -> SkillResult:
        """Answer question using knowledge base."""
        question = context.input_data.get("question", "")

        if not question:
            return SkillResult(
                status=SkillStatus.FAILURE,
                error="Question required",
            )

        # Search for relevant entries
        search_context = SkillContext(
            session_id=context.session_id,
            input_data={"query": question, "limit": 3},
        )
        search_result = await self._search(search_context)
        relevant_entries = search_result.data.get("results", [])

        # Build answer from relevant entries
        if not relevant_entries:
            return SkillResult(
                status=SkillStatus.SUCCESS,
                data={
                    "answer": "No relevant information found in knowledge base.",
                    "sources": [],
                },
                message="No matching knowledge found",
            )

        # Combine content from relevant entries
        answer_parts = []
        sources = []

        for entry in relevant_entries:
            entry_id = entry["id"]
            full_entry = self._get_entry_by_id(entry_id)
            if full_entry:
                answer_parts.append(f"**{full_entry['title']}**\n{full_entry['content'][:500]}")
                sources.append(
                    {
                        "id": entry_id,
                        "title": full_entry["title"],
                        "relevance": entry["relevance_score"],
                    }
                )

        answer = "\n\n---\n\n".join(answer_parts)

        return SkillResult(
            status=SkillStatus.SUCCESS,
            data={
                "answer": answer,
                "sources": sources,
                "question": question,
            },
            message=f"Answer compiled from {len(sources)} sources",
        )

    async def _cite(self, context: SkillContext) -> SkillResult:
        """Get citations for evidence."""
        entry_id = context.input_data.get("entry_id")
        text = context.input_data.get("text", "")

        if entry_id:
            entry = self._get_entry_by_id(entry_id)
            if not entry:
                return SkillResult(
                    status=SkillStatus.FAILURE,
                    error=f"Entry not found: {entry_id}",
                )

            citation = {
                "citation_id": f"CITE-{uuid4().hex[:8].upper()}",
                "source_id": entry["id"],
                "source_title": entry["title"],
                "version": entry.get("version"),
                "accessed_at": datetime.utcnow().isoformat(),
                "citation_format": f'[{entry["id"]}] {entry["title"]}, v{entry.get("version", "1.0")}, accessed {datetime.utcnow().strftime("%Y-%m-%d")}',
            }

            return SkillResult(
                status=SkillStatus.SUCCESS,
                data={"citation": citation},
                message=f"Citation generated for: {entry['title']}",
            )

        # If no entry_id, search by text and create citations
        if text:
            search_context = SkillContext(
                session_id=context.session_id,
                input_data={"query": text, "limit": 3},
            )
            search_result = await self._search(search_context)
            entries = search_result.data.get("results", [])

            citations = []
            for entry in entries:
                full_entry = self._get_entry_by_id(entry["id"])
                if full_entry:
                    citations.append(
                        {
                            "citation_id": f"CITE-{uuid4().hex[:8].upper()}",
                            "source_id": full_entry["id"],
                            "source_title": full_entry["title"],
                            "relevance": entry["relevance_score"],
                            "citation_format": f'[{full_entry["id"]}] {full_entry["title"]}',
                        }
                    )

            return SkillResult(
                status=SkillStatus.SUCCESS,
                data={"citations": citations},
                message=f"Generated {len(citations)} citations",
            )

        return SkillResult(
            status=SkillStatus.FAILURE,
            error="entry_id or text required",
        )

    async def _add_entry(self, context: SkillContext) -> SkillResult:
        """Add new knowledge entry."""
        title = context.input_data.get("title")
        content = context.input_data.get("content")
        tags = context.input_data.get("tags", [])

        if not title or not content:
            return SkillResult(
                status=SkillStatus.FAILURE,
                error="title and content required",
            )

        entry_key = title.lower().replace(" ", "_")
        entry_id = f"KB-{uuid4().hex[:6].upper()}"

        entry = {
            "id": entry_id,
            "title": title,
            "content": content,
            "tags": tags,
            "version": "1.0",
            "created_at": datetime.utcnow().isoformat(),
            "updated_at": datetime.utcnow().isoformat(),
        }

        self._knowledge_base[entry_key] = entry

        return SkillResult(
            status=SkillStatus.SUCCESS,
            data={"entry": entry},
            message=f"Added knowledge entry: {title}",
            artifacts=[{"type": "knowledge_entry", "id": entry_id}],
        )

    async def _update_entry(self, context: SkillContext) -> SkillResult:
        """Update existing knowledge entry."""
        entry_id = context.input_data.get("entry_id")
        updates = context.input_data.get("updates", {})

        if not entry_id:
            return SkillResult(
                status=SkillStatus.FAILURE,
                error="entry_id required",
            )

        # Find entry by ID
        entry = self._get_entry_by_id(entry_id)
        if not entry:
            return SkillResult(
                status=SkillStatus.FAILURE,
                error=f"Entry not found: {entry_id}",
            )

        # Update fields
        for key, value in updates.items():
            if key not in ["id", "created_at"]:
                entry[key] = value

        # Increment version
        version_parts = entry.get("version", "1.0").split(".")
        minor = int(version_parts[1]) + 1 if len(version_parts) > 1 else 1
        entry["version"] = f"{version_parts[0]}.{minor}"
        entry["updated_at"] = datetime.utcnow().isoformat()

        return SkillResult(
            status=SkillStatus.SUCCESS,
            data={"entry": entry},
            message=f"Updated entry to v{entry['version']}",
        )

    async def _get_versions(self, context: SkillContext) -> SkillResult:
        """Get version history for an entry."""
        entry_id = context.input_data.get("entry_id")

        if not entry_id:
            return SkillResult(
                status=SkillStatus.FAILURE,
                error="entry_id required",
            )

        entry = self._get_entry_by_id(entry_id)
        if not entry:
            return SkillResult(
                status=SkillStatus.FAILURE,
                error=f"Entry not found: {entry_id}",
            )

        # In production, would retrieve from version control system
        versions = [
            {
                "version": entry.get("version", "1.0"),
                "updated_at": entry.get("updated_at"),
                "current": True,
            },
        ]

        return SkillResult(
            status=SkillStatus.SUCCESS,
            data={
                "entry_id": entry_id,
                "versions": versions,
            },
            message=f"Found {len(versions)} versions",
        )

    def _get_entry_by_id(self, entry_id: str) -> dict[str, Any] | None:
        """Get entry by ID."""
        for entry in self._knowledge_base.values():
            if entry.get("id") == entry_id:
                return entry
        return None
