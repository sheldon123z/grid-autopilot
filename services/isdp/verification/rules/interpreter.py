"""
LLM interpreter for context-dependent regulation interpretation.

Handles edge cases and ambiguous situations that require semantic understanding.
"""

import json
import logging
from typing import Any, Optional

from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class InterpretationResult(BaseModel):
    """Result of LLM interpretation."""

    applicable_regulations: list[str] = Field(
        default_factory=list, description="Applicable regulation references"
    )
    interpretation: str = Field(..., description="LLM's interpretation")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence in interpretation")
    requires_human_review: bool = Field(False, description="Whether human review is recommended")
    edge_case_detected: bool = Field(False, description="Whether this is an edge case")
    explanation: str = Field("", description="Detailed explanation of reasoning")
    suggested_action: Optional[str] = Field(None, description="Suggested action if any")


class LLMInterpreterConfig(BaseModel):
    """Configuration for LLM interpreter."""

    model_name: str = Field("qwen2.5-72b", description="Model to use")
    temperature: float = Field(0.1, description="Temperature for generation")
    max_tokens: int = Field(1024, description="Max tokens for response")
    confidence_threshold: float = Field(0.7, description="Threshold for human review flag")


# Prompt template for regulation interpretation
INTERPRETATION_PROMPT = """You are an expert in power grid regulations and safety procedures.

## Task
Analyze the given operation context and determine which regulations apply and how they should be interpreted.

## Operation Context
{context}

## Question/Issue
{question}

## Available Regulations
{regulations}

## Instructions
1. Identify which regulations apply to this specific situation
2. Interpret any ambiguous requirements in the context of the operation
3. Flag if this is an edge case that requires human review
4. Provide clear guidance on what is permitted and what is not

Respond in JSON format:
{{
  "applicable_regulations": ["list of regulation IDs that apply"],
  "interpretation": "clear interpretation of requirements",
  "confidence": 0.0-1.0,
  "edge_case_detected": true/false,
  "explanation": "detailed reasoning",
  "suggested_action": "recommended action if any"
}}
"""


class LLMInterpreter:
    """Uses LLM to interpret context-dependent regulations."""

    def __init__(
        self,
        config: Optional[LLMInterpreterConfig] = None,
        llm_client: Optional[Any] = None,
    ):
        """Initialize LLM interpreter.

        Args:
            config: Configuration for the interpreter
            llm_client: Optional pre-configured LLM client
        """
        self.config = config or LLMInterpreterConfig()
        self._llm_client = llm_client
        self._regulation_cache: dict[str, str] = {}

    async def _get_llm_client(self) -> Any:
        """Get or create LLM client."""
        if self._llm_client is None:
            try:
                from shared.llm import get_llm_client

                self._llm_client = await get_llm_client(self.config.model_name)
            except ImportError:
                logger.warning("Could not import LLM client, using mock")
                self._llm_client = MockLLMClient()
        return self._llm_client

    async def interpret(
        self,
        context: dict[str, Any],
        question: str,
        regulations: Optional[list[dict[str, str]]] = None,
    ) -> InterpretationResult:
        """Interpret regulations for a specific context.

        Args:
            context: Operation context (equipment, voltage, conditions)
            question: Specific question or issue to interpret
            regulations: Available regulations (id, text pairs)

        Returns:
            InterpretationResult with LLM's interpretation
        """
        # Format regulations for prompt
        regulations = regulations or []
        reg_text = "\n".join(
            f"- {r.get('id', 'N/A')}: {r.get('text', r.get('description', 'N/A'))}"
            for r in regulations
        )

        if not reg_text:
            reg_text = "(No specific regulations provided - use general safety principles)"

        # Build prompt
        prompt = INTERPRETATION_PROMPT.format(
            context=json.dumps(context, indent=2, default=str),
            question=question,
            regulations=reg_text,
        )

        # Get LLM response
        llm_client = await self._get_llm_client()
        response = await llm_client.generate(
            prompt=prompt,
            temperature=self.config.temperature,
            max_tokens=self.config.max_tokens,
        )

        # Parse response
        result = self._parse_response(response)

        # Flag for human review if confidence is low
        if result.confidence < self.config.confidence_threshold:
            result.requires_human_review = True

        return result

    def _parse_response(self, response: str) -> InterpretationResult:
        """Parse LLM response into structured result."""
        try:
            # Extract JSON from response
            if "```json" in response:
                json_str = response.split("```json")[1].split("```")[0]
            elif "```" in response:
                json_str = response.split("```")[1].split("```")[0]
            else:
                json_str = response

            data = json.loads(json_str.strip())

            return InterpretationResult(
                applicable_regulations=data.get("applicable_regulations", []),
                interpretation=data.get("interpretation", "Unable to interpret"),
                confidence=float(data.get("confidence", 0.5)),
                edge_case_detected=data.get("edge_case_detected", False),
                explanation=data.get("explanation", ""),
                suggested_action=data.get("suggested_action"),
            )

        except (json.JSONDecodeError, KeyError, ValueError) as e:
            logger.error(f"Failed to parse LLM response: {e}")
            return InterpretationResult(
                interpretation="Failed to parse interpretation",
                confidence=0.0,
                requires_human_review=True,
                explanation=f"Parse error: {e}",
            )

    async def detect_edge_cases(
        self,
        context: dict[str, Any],
    ) -> list[str]:
        """Detect potential edge cases in the given context.

        Args:
            context: Operation context

        Returns:
            List of detected edge case descriptions
        """
        edge_cases = []

        # Check for unusual conditions
        weather = context.get("weather", {})
        if weather.get("wind_speed", 0) > 20:
            edge_cases.append("High wind conditions may affect outdoor operations")

        if weather.get("temperature", 20) < -10 or weather.get("temperature", 20) > 40:
            edge_cases.append("Extreme temperature conditions may require special procedures")

        # Check for equipment age/condition
        equipment_age = context.get("equipment_age_years", 0)
        if equipment_age > 30:
            edge_cases.append("Aged equipment may require additional safety precautions")

        # Check for unusual voltage levels
        voltage = context.get("voltage_level", "")
        if voltage and voltage not in ["10kV", "35kV", "110kV", "220kV", "500kV"]:
            edge_cases.append(f"Non-standard voltage level ({voltage}) may require special rules")

        return edge_cases

    async def generate_explanation(
        self,
        decision: str,
        context: dict[str, Any],
        regulations_used: list[str],
    ) -> str:
        """Generate explanation for a verification decision.

        Args:
            decision: The decision that was made
            context: Operation context
            regulations_used: List of regulations that informed the decision

        Returns:
            Human-readable explanation
        """
        prompt = f"""Generate a clear explanation for the following verification decision.

Decision: {decision}

Context:
{json.dumps(context, indent=2, default=str)}

Regulations Referenced:
{chr(10).join(f'- {r}' for r in regulations_used)}

Provide a concise explanation (2-3 paragraphs) suitable for grid operators.
"""

        llm_client = await self._get_llm_client()
        explanation = await llm_client.generate(
            prompt=prompt,
            temperature=0.3,
            max_tokens=512,
        )

        return explanation.strip()


class MockLLMClient:
    """Mock LLM client for testing."""

    async def generate(
        self,
        prompt: str,
        temperature: float = 0.1,
        max_tokens: int = 1024,
    ) -> str:
        """Generate mock response."""
        return json.dumps(
            {
                "applicable_regulations": ["REG-001", "REG-002"],
                "interpretation": "Based on the context, standard safety procedures apply.",
                "confidence": 0.85,
                "edge_case_detected": False,
                "explanation": "This is a standard operation scenario with no special conditions.",
                "suggested_action": "Proceed with standard safety protocols",
            }
        )
