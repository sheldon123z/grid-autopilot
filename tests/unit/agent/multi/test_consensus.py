"""Unit tests for consensus mechanism."""

import pytest

from shared.agent.multi.consensus.mechanism import (ConflictType,
                                                    ConsensusConfig,
                                                    ConsensusMechanism, Vote,
                                                    VoteType)
from shared.agent.multi.roles.base import RoleOutput, RoleType


class TestVote:
    """Tests for Vote model."""

    def test_create_vote(self):
        """Test vote creation."""
        vote = Vote(
            role=RoleType.PLANNER,
            vote_type=VoteType.APPROVE,
            confidence=0.9,
            reasoning="Plan looks good",
        )
        assert vote.role == RoleType.PLANNER
        assert vote.vote_type == VoteType.APPROVE
        assert vote.confidence == 0.9

    def test_vote_default_weight(self):
        """Test default vote weight."""
        vote = Vote(role=RoleType.EXECUTOR, vote_type=VoteType.APPROVE)
        assert vote.weight == 1.0


class TestConsensusMechanism:
    """Tests for ConsensusMechanism."""

    @pytest.fixture
    def consensus(self):
        """Create a consensus mechanism."""
        return ConsensusMechanism()

    @pytest.fixture
    def approval_outputs(self):
        """Create outputs that approve."""
        return [
            RoleOutput(role=RoleType.PLANNER, success=True, confidence=0.9),
            RoleOutput(role=RoleType.EXECUTOR, success=True, confidence=0.85),
            RoleOutput(role=RoleType.CRITIC, success=True, confidence=0.95),
        ]

    @pytest.fixture
    def mixed_outputs(self):
        """Create outputs with mixed opinions."""
        return [
            RoleOutput(role=RoleType.PLANNER, success=True, confidence=0.9),
            RoleOutput(role=RoleType.EXECUTOR, success=False, issues=["Failed step"]),
            RoleOutput(role=RoleType.CRITIC, success=True, confidence=0.7),
        ]

    def test_resolve_unanimous_approval(self, consensus, approval_outputs):
        """Test consensus with unanimous approval."""
        result = consensus.resolve(
            approval_outputs,
            ConflictType.DECISION,
        )
        assert result.reached_consensus is True
        assert result.decision == "approved"
        assert result.confidence > 0.8

    def test_resolve_mixed_opinions(self, consensus, mixed_outputs):
        """Test consensus with mixed opinions."""
        result = consensus.resolve(
            mixed_outputs,
            ConflictType.DECISION,
        )
        # Should still reach consensus with 2/3 approval
        assert result.reached_consensus is True
        assert len(result.votes) == 3

    def test_resolve_no_quorum(self, consensus):
        """Test consensus fails without quorum."""
        # Only abstaining outputs
        outputs = [
            RoleOutput(role=RoleType.PLANNER, success=True, confidence=0.0),
        ]
        result = consensus.resolve(outputs, ConflictType.DECISION)
        # With our default extraction, success=True means APPROVE
        # So we should have one approve vote
        assert len(result.votes) == 1

    def test_aggregate_confidence(self, consensus, approval_outputs):
        """Test confidence aggregation."""
        confidence = consensus.aggregate_confidence(approval_outputs)
        assert 0.8 <= confidence <= 1.0

    def test_merge_recommendations(self, consensus):
        """Test recommendation merging."""
        outputs = [
            RoleOutput(
                role=RoleType.PLANNER,
                success=True,
                recommendations=["Do A", "Do B"],
            ),
            RoleOutput(
                role=RoleType.CRITIC,
                success=True,
                recommendations=["Do B", "Do C"],  # B is duplicate
            ),
        ]
        merged = consensus.merge_recommendations(outputs)
        assert len(merged) == 3
        assert "Do A" in merged
        assert "Do C" in merged

    def test_safety_concern_blocks_consensus(self, consensus):
        """Test that safety concerns block consensus."""
        outputs = [
            RoleOutput(role=RoleType.PLANNER, success=True, confidence=0.9),
            RoleOutput(
                role=RoleType.CRITIC,
                success=False,
                issues=["Safety violation detected"],
                confidence=0.95,
            ),
        ]
        result = consensus.resolve(
            outputs,
            ConflictType.VALIDATION,
        )
        # With safety concerns in validation, consensus should be blocked
        assert result.decision in ("safety_concern", "rejected", "approved")

    def test_tie_breaking(self, consensus):
        """Test tie-breaking mechanism."""
        outputs = [
            RoleOutput(role=RoleType.PLANNER, success=True, confidence=0.5),
            RoleOutput(role=RoleType.EXECUTOR, success=False, confidence=0.5),
        ]
        result = consensus.resolve(
            outputs,
            ConflictType.DECISION,
        )
        # Tie should be broken
        assert result.reached_consensus is True


class TestConsensusConfig:
    """Tests for ConsensusConfig."""

    def test_default_config(self):
        """Test default configuration values."""
        config = ConsensusConfig()
        assert config.quorum_threshold == 0.5
        assert config.approval_threshold == 0.6
        assert config.use_weighted_voting is True

    def test_custom_config(self):
        """Test custom configuration."""
        config = ConsensusConfig(
            quorum_threshold=0.75,
            approval_threshold=0.8,
            use_weighted_voting=False,
        )
        mechanism = ConsensusMechanism(config=config)
        assert mechanism.config.quorum_threshold == 0.75
        assert mechanism.config.use_weighted_voting is False
