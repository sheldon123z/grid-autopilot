"""
Consensus mechanism for multi-agent conflict resolution.

Implements voting, weighted averaging, and tie-breaking strategies for
resolving conflicts between agent opinions.
"""

import logging
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field

from ..roles.base import RoleOutput, RoleType

logger = logging.getLogger(__name__)


class ConflictType(str, Enum):
    """Types of conflicts that can occur."""

    RECOMMENDATION = "recommendation"  # Conflicting recommendations
    DECISION = "decision"  # Conflicting decisions
    PRIORITY = "priority"  # Different priority assessments
    VALIDATION = "validation"  # Disagreement on validation


class VoteType(str, Enum):
    """Types of votes in consensus."""

    APPROVE = "approve"
    REJECT = "reject"
    ABSTAIN = "abstain"


class Vote(BaseModel):
    """A vote from an agent role."""

    role: RoleType
    vote_type: VoteType
    confidence: float = Field(0.8, ge=0.0, le=1.0)
    reasoning: Optional[str] = None
    weight: float = Field(1.0, ge=0.0)


class ConsensusResult(BaseModel):
    """Result of consensus mechanism."""

    reached_consensus: bool
    decision: str
    votes: list[Vote] = Field(default_factory=list)
    confidence: float = 0.8
    tie_broken: bool = False
    tie_break_method: Optional[str] = None
    dissenting_views: list[str] = Field(default_factory=list)


class ConsensusConfig(BaseModel):
    """Configuration for consensus mechanism."""

    quorum_threshold: float = Field(0.5, description="Minimum participation rate")
    approval_threshold: float = Field(0.6, description="Approval rate for consensus")
    tie_break_role: RoleType = Field(RoleType.REVIEWER, description="Role to break ties")
    use_weighted_voting: bool = Field(True, description="Use confidence-weighted voting")
    require_unanimous_safety: bool = Field(
        True, description="Require unanimous approval for safety"
    )


class ConsensusMechanism:
    """Mechanism for resolving conflicts between agents."""

    def __init__(self, config: Optional[ConsensusConfig] = None):
        """Initialize consensus mechanism.

        Args:
            config: Consensus configuration
        """
        self.config = config or ConsensusConfig()
        self._role_weights = {
            RoleType.PLANNER: 1.0,
            RoleType.EXECUTOR: 1.0,
            RoleType.CRITIC: 1.2,  # Critic has higher weight for validation
            RoleType.REVIEWER: 1.1,  # Reviewer has moderately higher weight
        }

    def resolve(
        self,
        outputs: list[RoleOutput],
        conflict_type: ConflictType,
        options: Optional[list[str]] = None,
    ) -> ConsensusResult:
        """Resolve conflicts using consensus mechanism.

        Args:
            outputs: Outputs from different roles
            conflict_type: Type of conflict to resolve
            options: Available options to choose from

        Returns:
            ConsensusResult with decision and votes
        """
        # Extract votes from outputs
        votes = self._extract_votes(outputs, conflict_type)

        # Check quorum
        if not self._check_quorum(votes, len(outputs)):
            return ConsensusResult(
                reached_consensus=False,
                decision="no_quorum",
                votes=votes,
                confidence=0.3,
                dissenting_views=["Insufficient participation"],
            )

        # Calculate consensus
        if self.config.use_weighted_voting:
            result = self._weighted_consensus(votes, conflict_type)
        else:
            result = self._simple_majority(votes)

        # Handle tie-breaking if needed
        if not result.reached_consensus and result.tie_broken is False:
            result = self._break_tie(result, outputs)

        return result

    def _extract_votes(
        self,
        outputs: list[RoleOutput],
        conflict_type: ConflictType,
    ) -> list[Vote]:
        """Extract votes from role outputs."""
        votes = []

        for output in outputs:
            # Determine vote based on output
            if output.success:
                vote_type = VoteType.APPROVE
            elif not output.issues:
                vote_type = VoteType.ABSTAIN
            else:
                vote_type = VoteType.REJECT

            # Get role weight
            weight = self._role_weights.get(output.role, 1.0)

            # Extract reasoning from recommendations or issues
            reasoning = None
            if output.recommendations:
                reasoning = "; ".join(output.recommendations[:2])
            elif output.issues:
                reasoning = "; ".join(output.issues[:2])

            votes.append(
                Vote(
                    role=output.role,
                    vote_type=vote_type,
                    confidence=output.confidence,
                    reasoning=reasoning,
                    weight=weight,
                )
            )

        return votes

    def _check_quorum(self, votes: list[Vote], total_roles: int) -> bool:
        """Check if quorum is met."""
        participating = len([v for v in votes if v.vote_type != VoteType.ABSTAIN])
        return (participating / max(total_roles, 1)) >= self.config.quorum_threshold

    def _weighted_consensus(
        self,
        votes: list[Vote],
        conflict_type: ConflictType,
    ) -> ConsensusResult:
        """Calculate weighted consensus."""
        approve_score = 0.0
        reject_score = 0.0
        total_weight = 0.0

        dissenting_views = []

        for vote in votes:
            if vote.vote_type == VoteType.ABSTAIN:
                continue

            weight = vote.weight * vote.confidence
            total_weight += weight

            if vote.vote_type == VoteType.APPROVE:
                approve_score += weight
            else:
                reject_score += weight
                if vote.reasoning:
                    dissenting_views.append(f"{vote.role.value}: {vote.reasoning}")

        if total_weight == 0:
            return ConsensusResult(
                reached_consensus=False,
                decision="no_votes",
                votes=votes,
                confidence=0.3,
            )

        approval_rate = approve_score / total_weight

        # Check for safety-critical conflicts
        if conflict_type == ConflictType.VALIDATION and self.config.require_unanimous_safety:
            # Any safety rejection blocks consensus
            safety_rejected = any(
                v.vote_type == VoteType.REJECT and v.reasoning and "safety" in v.reasoning.lower()
                for v in votes
            )
            if safety_rejected:
                return ConsensusResult(
                    reached_consensus=False,
                    decision="safety_concern",
                    votes=votes,
                    confidence=1.0 - approval_rate,
                    dissenting_views=dissenting_views,
                )

        # Normal consensus check
        if approval_rate >= self.config.approval_threshold:
            return ConsensusResult(
                reached_consensus=True,
                decision="approved",
                votes=votes,
                confidence=approval_rate,
                dissenting_views=dissenting_views,
            )
        elif (1 - approval_rate) >= self.config.approval_threshold:
            return ConsensusResult(
                reached_consensus=True,
                decision="rejected",
                votes=votes,
                confidence=1 - approval_rate,
                dissenting_views=dissenting_views,
            )
        else:
            # Tie or no clear consensus
            return ConsensusResult(
                reached_consensus=False,
                decision="tie",
                votes=votes,
                confidence=max(approval_rate, 1 - approval_rate),
                tie_broken=False,
                dissenting_views=dissenting_views,
            )

    def _simple_majority(self, votes: list[Vote]) -> ConsensusResult:
        """Calculate simple majority consensus."""
        approve_count = sum(1 for v in votes if v.vote_type == VoteType.APPROVE)
        reject_count = sum(1 for v in votes if v.vote_type == VoteType.REJECT)
        total = approve_count + reject_count

        if total == 0:
            return ConsensusResult(
                reached_consensus=False,
                decision="no_votes",
                votes=votes,
                confidence=0.3,
            )

        if approve_count > reject_count:
            return ConsensusResult(
                reached_consensus=True,
                decision="approved",
                votes=votes,
                confidence=approve_count / total,
            )
        elif reject_count > approve_count:
            return ConsensusResult(
                reached_consensus=True,
                decision="rejected",
                votes=votes,
                confidence=reject_count / total,
            )
        else:
            return ConsensusResult(
                reached_consensus=False,
                decision="tie",
                votes=votes,
                confidence=0.5,
                tie_broken=False,
            )

    def _break_tie(
        self,
        result: ConsensusResult,
        outputs: list[RoleOutput],
    ) -> ConsensusResult:
        """Break a tie using the designated tie-breaker role."""
        # Find the tie-breaker's output
        tie_breaker_output = None
        for output in outputs:
            if output.role == self.config.tie_break_role:
                tie_breaker_output = output
                break

        if tie_breaker_output is None:
            logger.warning(f"Tie-breaker role {self.config.tie_break_role} not found")
            return result

        # Use tie-breaker's decision
        decision = "approved" if tie_breaker_output.success else "rejected"

        return ConsensusResult(
            reached_consensus=True,
            decision=decision,
            votes=result.votes,
            confidence=tie_breaker_output.confidence
            * 0.9,  # Slightly lower confidence for tie-break
            tie_broken=True,
            tie_break_method=f"Decided by {self.config.tie_break_role.value}",
            dissenting_views=result.dissenting_views,
        )

    def aggregate_confidence(self, outputs: list[RoleOutput]) -> float:
        """Aggregate confidence scores from multiple outputs.

        Args:
            outputs: Outputs from different roles

        Returns:
            Aggregated confidence score
        """
        if not outputs:
            return 0.0

        total_weight = 0.0
        weighted_confidence = 0.0

        for output in outputs:
            weight = self._role_weights.get(output.role, 1.0)
            total_weight += weight
            weighted_confidence += output.confidence * weight

        return weighted_confidence / total_weight if total_weight > 0 else 0.0

    def merge_recommendations(self, outputs: list[RoleOutput]) -> list[str]:
        """Merge recommendations from multiple outputs, removing duplicates.

        Args:
            outputs: Outputs from different roles

        Returns:
            Merged list of unique recommendations
        """
        seen = set()
        recommendations = []

        # Prioritize by role weight
        sorted_outputs = sorted(
            outputs,
            key=lambda o: self._role_weights.get(o.role, 1.0),
            reverse=True,
        )

        for output in sorted_outputs:
            for rec in output.recommendations:
                # Normalize for comparison
                normalized = rec.lower().strip()
                if normalized not in seen:
                    seen.add(normalized)
                    recommendations.append(rec)

        return recommendations
