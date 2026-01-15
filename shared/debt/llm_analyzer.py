"""
LLM-powered technical debt analyzer.

Provides intelligent analysis and fix suggestions using configurable LLM providers.
"""

import os
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional

from shared.debt.models import DebtItem, DebtSeverity, EffortEstimate


@dataclass
class DebtAnalysis:
    """Result of LLM analysis on a debt item."""

    impact: str  # high, medium, low
    risk: str  # Description of risk if not fixed
    approach: str  # Suggested approach to fix
    effort: EffortEstimate  # Estimated effort
    safe_to_autofix: bool  # Whether it's safe to auto-fix
    reasoning: str  # LLM's reasoning


@dataclass
class RefactoringSuggestion:
    """LLM-generated refactoring suggestion."""

    original_code: str
    refactored_code: str
    explanation: str
    confidence: float  # 0-1


class LLMProvider(ABC):
    """Abstract base class for LLM providers."""

    @abstractmethod
    async def complete(self, prompt: str) -> str:
        """Send prompt to LLM and get completion."""
        pass

    @abstractmethod
    def get_model_name(self) -> str:
        """Get the model name being used."""
        pass


class OpenAIProvider(LLMProvider):
    """OpenAI API provider."""

    def __init__(self, model: str = "gpt-4o"):
        self.model = model
        self._client = None

    def _get_client(self):
        if self._client is None:
            try:
                from openai import AsyncOpenAI
                self._client = AsyncOpenAI(
                    api_key=os.environ.get("OPENAI_API_KEY")
                )
            except ImportError:
                raise ImportError("openai package not installed")
        return self._client

    async def complete(self, prompt: str) -> str:
        client = self._get_client()
        response = await client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
        )
        return response.choices[0].message.content or ""

    def get_model_name(self) -> str:
        return f"openai/{self.model}"


class QwenProvider(LLMProvider):
    """Qwen via vLLM provider."""

    def __init__(
        self,
        model: str = "qwen2.5-72b-instruct",
        base_url: str = "http://localhost:8000/v1",
    ):
        self.model = model
        self.base_url = base_url
        self._client = None

    def _get_client(self):
        if self._client is None:
            try:
                from openai import AsyncOpenAI
                self._client = AsyncOpenAI(
                    api_key="not-needed",
                    base_url=self.base_url,
                )
            except ImportError:
                raise ImportError("openai package not installed")
        return self._client

    async def complete(self, prompt: str) -> str:
        client = self._get_client()
        response = await client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
        )
        return response.choices[0].message.content or ""

    def get_model_name(self) -> str:
        return f"qwen/{self.model}"


def get_provider(provider_name: str = "openai", **kwargs) -> LLMProvider:
    """
    Get an LLM provider by name.

    Args:
        provider_name: One of "openai", "qwen", "copilot"
        **kwargs: Provider-specific configuration

    Returns:
        LLMProvider instance
    """
    providers = {
        "openai": OpenAIProvider,
        "qwen": QwenProvider,
    }

    if provider_name not in providers:
        raise ValueError(f"Unknown provider: {provider_name}")

    return providers[provider_name](**kwargs)


# Prompt templates
ANALYSIS_PROMPT = """Analyze this technical debt item and provide a JSON response.

Debt Item:
- File: {file_path}
- Line: {line_start}
- Type: {category}
- Current Severity: {severity}
- Description: {description}

Code Context:
```python
{code_snippet}
```

Respond with JSON containing:
- impact: "high" | "medium" | "low"
- risk: string describing risk if not fixed
- approach: string with suggested fix approach
- effort: "XS" | "S" | "M" | "L" | "XL"
- safe_to_autofix: boolean
- reasoning: string with your reasoning

Be conservative with safe_to_autofix - only true for trivial changes.
"""

REFACTORING_PROMPT = """Generate a refactoring for this code issue.

Issue Type: {category}
Issue Description: {description}

Current Code:
```python
{code}
```

Requirements:
1. Maintain exact same behavior
2. Follow PEP 8 and project conventions (line length 100, Black formatting)
3. Add appropriate type hints
4. Keep changes minimal and focused

Respond with:
1. The refactored code in a ```python block
2. A brief explanation of changes
"""


class DebtLLMAnalyzer:
    """
    LLM-powered technical debt analyzer.

    Uses configurable LLM providers to analyze debt items and suggest fixes.
    """

    def __init__(
        self,
        provider: Optional[LLMProvider] = None,
        provider_name: str = "openai",
        **provider_kwargs,
    ):
        """
        Initialize the LLM analyzer.

        Args:
            provider: Pre-configured LLM provider instance
            provider_name: Name of provider to create if not provided
            **provider_kwargs: Arguments for provider creation
        """
        if provider:
            self.provider = provider
        else:
            self.provider = get_provider(provider_name, **provider_kwargs)

    async def analyze_debt_item(
        self,
        item: DebtItem,
        code_context: Optional[str] = None,
    ) -> DebtAnalysis:
        """
        Analyze a debt item with LLM.

        Args:
            item: DebtItem to analyze
            code_context: Optional code snippet for context

        Returns:
            DebtAnalysis with LLM insights
        """
        import json

        prompt = ANALYSIS_PROMPT.format(
            file_path=item.file_path,
            line_start=item.line_start,
            category=item.category.value,
            severity=item.severity.value,
            description=item.description,
            code_snippet=code_context or item.code_snippet or "Not available",
        )

        response = await self.provider.complete(prompt)

        # Parse JSON response
        try:
            # Find JSON in response
            start = response.find("{")
            end = response.rfind("}") + 1
            if start >= 0 and end > start:
                data = json.loads(response[start:end])
            else:
                raise ValueError("No JSON found in response")

            return DebtAnalysis(
                impact=data.get("impact", "medium"),
                risk=data.get("risk", "Unknown risk"),
                approach=data.get("approach", "Manual review needed"),
                effort=EffortEstimate(data.get("effort", "M")),
                safe_to_autofix=data.get("safe_to_autofix", False),
                reasoning=data.get("reasoning", ""),
            )
        except (json.JSONDecodeError, KeyError, ValueError) as e:
            # Return default analysis on parse failure
            return DebtAnalysis(
                impact="medium",
                risk="Could not analyze risk",
                approach=f"LLM analysis failed: {e}",
                effort=EffortEstimate.M,
                safe_to_autofix=False,
                reasoning="Parse error",
            )

    async def suggest_refactoring(
        self,
        item: DebtItem,
        code: str,
    ) -> RefactoringSuggestion:
        """
        Generate refactoring suggestion with LLM.

        Args:
            item: DebtItem to fix
            code: Current code to refactor

        Returns:
            RefactoringSuggestion with new code
        """
        prompt = REFACTORING_PROMPT.format(
            category=item.category.value,
            description=item.description,
            code=code,
        )

        response = await self.provider.complete(prompt)

        # Extract code block
        refactored_code = code  # Default to original
        explanation = response

        if "```python" in response:
            start = response.find("```python") + 9
            end = response.find("```", start)
            if end > start:
                refactored_code = response[start:end].strip()
                explanation = response[end + 3:].strip()

        return RefactoringSuggestion(
            original_code=code,
            refactored_code=refactored_code,
            explanation=explanation,
            confidence=0.7 if refactored_code != code else 0.0,
        )

    async def batch_analyze(
        self,
        items: list[DebtItem],
        max_items: int = 50,
    ) -> list[tuple[DebtItem, DebtAnalysis]]:
        """
        Analyze multiple debt items.

        Args:
            items: List of items to analyze
            max_items: Maximum items to process

        Returns:
            List of (item, analysis) tuples
        """
        results = []

        for item in items[:max_items]:
            try:
                analysis = await self.analyze_debt_item(item)
                results.append((item, analysis))
            except Exception as e:
                # Create error analysis
                analysis = DebtAnalysis(
                    impact="unknown",
                    risk=f"Analysis failed: {e}",
                    approach="Manual review required",
                    effort=EffortEstimate.M,
                    safe_to_autofix=False,
                    reasoning=str(e),
                )
                results.append((item, analysis))

        return results

    async def prioritize_items(
        self,
        items: list[DebtItem],
    ) -> list[DebtItem]:
        """
        Use LLM to help prioritize debt items based on impact.

        Args:
            items: List of items to prioritize

        Returns:
            Sorted list of items (highest priority first)
        """
        # For now, use rule-based prioritization
        # LLM could be used to adjust scores based on business context

        # Analyze top items
        results = await self.batch_analyze(items[:20])

        # Adjust priority scores based on LLM analysis
        for item, analysis in results:
            impact_boost = {
                "high": 15,
                "medium": 5,
                "low": 0,
            }.get(analysis.impact, 5)

            item.priority_score = min(100, item.priority_score + impact_boost)
            item.llm_analysis = analysis.reasoning

        # Sort by adjusted priority
        return sorted(items, key=lambda x: x.priority_score, reverse=True)
