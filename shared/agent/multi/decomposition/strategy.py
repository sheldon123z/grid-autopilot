"""
Task decomposition strategies for multi-agent orchestration.

Implements strategies for breaking down complex tasks into subtasks
that can be assigned to appropriate agent roles.
"""

import json
import logging
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field

from ..roles.base import RoleType

logger = logging.getLogger(__name__)


class DecompositionStrategy(str, Enum):
    """Strategies for task decomposition."""

    SEQUENTIAL = "sequential"  # Execute subtasks in order
    PARALLEL = "parallel"  # Execute independent subtasks in parallel
    HIERARCHICAL = "hierarchical"  # Nested decomposition with sub-decomposition
    ADAPTIVE = "adaptive"  # Dynamically choose based on task analysis


class SubTaskPriority(str, Enum):
    """Priority levels for subtasks."""

    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class SubTask(BaseModel):
    """A subtask resulting from decomposition."""

    task_id: str
    description: str
    assigned_role: RoleType
    priority: SubTaskPriority = SubTaskPriority.MEDIUM
    dependencies: list[str] = Field(default_factory=list)
    estimated_complexity: str = "medium"  # low, medium, high
    required_tools: list[str] = Field(default_factory=list)
    context_requirements: list[str] = Field(default_factory=list)
    timeout_seconds: float = 60.0
    can_parallelize: bool = True


class DecompositionResult(BaseModel):
    """Result of task decomposition."""

    original_task: str
    strategy_used: DecompositionStrategy
    subtasks: list[SubTask] = Field(default_factory=list)
    execution_order: list[list[str]] = Field(default_factory=list)  # Groups of parallel tasks
    estimated_total_complexity: str = "medium"
    metadata: dict[str, Any] = Field(default_factory=dict)


class DecompositionConfig(BaseModel):
    """Configuration for task decomposition."""

    model_config = {"protected_namespaces": ()}

    model_name: str = Field("qwen2.5-72b", description="LLM model for decomposition")
    max_subtasks: int = Field(10, description="Maximum number of subtasks")
    default_strategy: DecompositionStrategy = Field(
        DecompositionStrategy.ADAPTIVE,
        description="Default decomposition strategy",
    )
    enable_parallel: bool = Field(True, description="Enable parallel execution")
    complexity_threshold: float = Field(
        0.7,
        description="Complexity threshold for further decomposition",
    )


DECOMPOSITION_PROMPT = """You are a task decomposition agent for a power grid operations system.

## Task
{task}

## Available Roles
- planner: Creates execution plans and strategies
- executor: Executes tools and actions
- critic: Validates and reviews outputs
- reviewer: Synthesizes results and generates reports

## Available Tools
{available_tools}

## Context
{context}

## Decomposition Strategy
{strategy}

## Instructions
Break down the task into subtasks. Each subtask should:
1. Have a clear, specific description
2. Be assignable to exactly one role
3. List any dependencies on other subtasks
4. Identify required tools
5. Estimate complexity (low/medium/high)

Respond in JSON format:
{{
  "subtasks": [
    {{
      "task_id": "subtask_1",
      "description": "Clear description of what to do",
      "assigned_role": "planner|executor|critic|reviewer",
      "priority": "critical|high|medium|low",
      "dependencies": ["task_ids this depends on"],
      "estimated_complexity": "low|medium|high",
      "required_tools": ["tool_names"],
      "can_parallelize": true/false
    }}
  ],
  "execution_order": [["subtask_1"], ["subtask_2", "subtask_3"], ["subtask_4"]],
  "estimated_total_complexity": "low|medium|high"
}}
"""


class TaskDecomposer:
    """Decomposes complex tasks into manageable subtasks."""

    def __init__(
        self,
        config: Optional[DecompositionConfig] = None,
        llm_client: Optional[Any] = None,
        available_tools: Optional[list[str]] = None,
    ):
        """Initialize task decomposer.

        Args:
            config: Decomposition configuration
            llm_client: LLM client for intelligent decomposition
            available_tools: List of available tools
        """
        self.config = config or DecompositionConfig()
        self._llm_client = llm_client
        self.available_tools = available_tools or [
            "fetch_alarms",
            "query_device",
            "diagnose_fault",
            "generate_schedule",
            "create_ticket",
            "verify_procedure",
            "generate_report",
        ]

    async def decompose(
        self,
        task: str,
        context: Optional[dict[str, Any]] = None,
        strategy: Optional[DecompositionStrategy] = None,
    ) -> DecompositionResult:
        """Decompose a task into subtasks.

        Args:
            task: Task description to decompose
            context: Optional context for decomposition
            strategy: Strategy to use (or adaptive if None)

        Returns:
            DecompositionResult with subtasks and execution order
        """
        strategy = strategy or self.config.default_strategy

        # Analyze task complexity
        if strategy == DecompositionStrategy.ADAPTIVE:
            strategy = self._determine_strategy(task)

        try:
            # Get or create LLM client
            llm = await self._get_llm_client()

            # Format prompt
            prompt = DECOMPOSITION_PROMPT.format(
                task=task,
                available_tools=", ".join(self.available_tools),
                context=json.dumps(context or {}, indent=2, default=str),
                strategy=strategy.value,
            )

            # Generate decomposition
            response = await llm.generate(
                prompt=prompt,
                temperature=0.2,
                max_tokens=2048,
            )

            # Parse result
            result = self._parse_decomposition(response, task, strategy)

            # Validate and adjust
            result = self._validate_decomposition(result)

            return result

        except Exception as e:
            logger.error(f"Decomposition failed: {e}")
            # Return default decomposition
            return self._default_decomposition(task, strategy)

    def _determine_strategy(self, task: str) -> DecompositionStrategy:
        """Determine best strategy based on task analysis."""
        task_lower = task.lower()

        # Keywords that suggest parallelization
        parallel_keywords = ["simultaneously", "parallel", "multiple", "batch", "all"]
        if any(kw in task_lower for kw in parallel_keywords):
            return DecompositionStrategy.PARALLEL

        # Keywords that suggest sequential
        sequential_keywords = ["first", "then", "after", "before", "step by step"]
        if any(kw in task_lower for kw in sequential_keywords):
            return DecompositionStrategy.SEQUENTIAL

        # Complex tasks may need hierarchical
        if len(task.split()) > 50 or "complex" in task_lower or "comprehensive" in task_lower:
            return DecompositionStrategy.HIERARCHICAL

        # Default to sequential for simple tasks
        return DecompositionStrategy.SEQUENTIAL

    async def _get_llm_client(self) -> Any:
        """Get or create LLM client."""
        if self._llm_client is None:
            try:
                from shared.llm import get_llm_client

                self._llm_client = await get_llm_client(self.config.model_name)
            except ImportError:
                self._llm_client = MockDecompositionLLMClient()
        return self._llm_client

    def _parse_decomposition(
        self,
        response: str,
        task: str,
        strategy: DecompositionStrategy,
    ) -> DecompositionResult:
        """Parse LLM response into decomposition result."""
        try:
            if "```json" in response:
                json_str = response.split("```json")[1].split("```")[0]
            elif "```" in response:
                json_str = response.split("```")[1].split("```")[0]
            else:
                json_str = response

            data = json.loads(json_str.strip())

            subtasks = []
            for st_data in data.get("subtasks", [])[: self.config.max_subtasks]:
                role_str = st_data.get("assigned_role", "executor")
                try:
                    role = RoleType(role_str)
                except ValueError:
                    role = RoleType.EXECUTOR

                priority_str = st_data.get("priority", "medium")
                try:
                    priority = SubTaskPriority(priority_str)
                except ValueError:
                    priority = SubTaskPriority.MEDIUM

                subtasks.append(
                    SubTask(
                        task_id=st_data.get("task_id", f"subtask_{len(subtasks) + 1}"),
                        description=st_data.get("description", ""),
                        assigned_role=role,
                        priority=priority,
                        dependencies=st_data.get("dependencies", []),
                        estimated_complexity=st_data.get("estimated_complexity", "medium"),
                        required_tools=st_data.get("required_tools", []),
                        can_parallelize=st_data.get("can_parallelize", True),
                    )
                )

            return DecompositionResult(
                original_task=task,
                strategy_used=strategy,
                subtasks=subtasks,
                execution_order=data.get("execution_order", [[st.task_id] for st in subtasks]),
                estimated_total_complexity=data.get("estimated_total_complexity", "medium"),
            )

        except (json.JSONDecodeError, KeyError) as e:
            logger.error(f"Failed to parse decomposition: {e}")
            return self._default_decomposition(task, strategy)

    def _validate_decomposition(self, result: DecompositionResult) -> DecompositionResult:
        """Validate and adjust decomposition result."""
        # Check for circular dependencies
        self._check_circular_dependencies(result.subtasks)

        # Ensure execution order includes all subtasks
        all_task_ids = {st.task_id for st in result.subtasks}
        ordered_ids = {tid for group in result.execution_order for tid in group}

        if all_task_ids != ordered_ids:
            # Rebuild execution order based on dependencies
            result.execution_order = self._build_execution_order(result.subtasks)

        return result

    def _check_circular_dependencies(self, subtasks: list[SubTask]) -> None:
        """Check for circular dependencies and raise if found."""
        task_map = {st.task_id: st for st in subtasks}

        def has_cycle(task_id: str, visited: set, path: set) -> bool:
            if task_id in path:
                return True
            if task_id in visited:
                return False

            visited.add(task_id)
            path.add(task_id)

            task = task_map.get(task_id)
            if task:
                for dep in task.dependencies:
                    if has_cycle(dep, visited, path):
                        return True

            path.remove(task_id)
            return False

        for task_id in task_map:
            if has_cycle(task_id, set(), set()):
                raise ValueError(f"Circular dependency detected involving {task_id}")

    def _build_execution_order(self, subtasks: list[SubTask]) -> list[list[str]]:
        """Build execution order based on dependencies."""
        task_map = {st.task_id: st for st in subtasks}
        completed = set()
        order = []

        while len(completed) < len(subtasks):
            # Find tasks whose dependencies are all completed
            ready = []
            for task in subtasks:
                if task.task_id in completed:
                    continue
                if all(dep in completed for dep in task.dependencies):
                    ready.append(task.task_id)

            if not ready:
                # Should not happen if no circular dependencies
                break

            # Group parallelizable tasks
            if self.config.enable_parallel:
                parallel_group = [tid for tid in ready if task_map[tid].can_parallelize]
                sequential = [tid for tid in ready if not task_map[tid].can_parallelize]

                if parallel_group:
                    order.append(parallel_group)
                for tid in sequential:
                    order.append([tid])
            else:
                for tid in ready:
                    order.append([tid])

            completed.update(ready)

        return order

    def _default_decomposition(
        self,
        task: str,
        strategy: DecompositionStrategy,
    ) -> DecompositionResult:
        """Return a default decomposition when LLM fails."""
        subtasks = [
            SubTask(
                task_id="subtask_1",
                description="Plan the task execution",
                assigned_role=RoleType.PLANNER,
                priority=SubTaskPriority.HIGH,
            ),
            SubTask(
                task_id="subtask_2",
                description="Execute the planned actions",
                assigned_role=RoleType.EXECUTOR,
                priority=SubTaskPriority.HIGH,
                dependencies=["subtask_1"],
            ),
            SubTask(
                task_id="subtask_3",
                description="Validate the execution results",
                assigned_role=RoleType.CRITIC,
                priority=SubTaskPriority.MEDIUM,
                dependencies=["subtask_2"],
            ),
            SubTask(
                task_id="subtask_4",
                description="Generate final review and report",
                assigned_role=RoleType.REVIEWER,
                priority=SubTaskPriority.MEDIUM,
                dependencies=["subtask_3"],
            ),
        ]

        return DecompositionResult(
            original_task=task,
            strategy_used=strategy,
            subtasks=subtasks,
            execution_order=[["subtask_1"], ["subtask_2"], ["subtask_3"], ["subtask_4"]],
            estimated_total_complexity="medium",
        )


class MockDecompositionLLMClient:
    """Mock LLM client for testing."""

    async def generate(self, prompt: str, temperature: float = 0.2, max_tokens: int = 2048) -> str:
        return json.dumps(
            {
                "subtasks": [
                    {
                        "task_id": "subtask_1",
                        "description": "Analyze the request and create execution plan",
                        "assigned_role": "planner",
                        "priority": "high",
                        "dependencies": [],
                        "estimated_complexity": "low",
                        "required_tools": [],
                        "can_parallelize": False,
                    },
                    {
                        "task_id": "subtask_2",
                        "description": "Execute planned actions using tools",
                        "assigned_role": "executor",
                        "priority": "high",
                        "dependencies": ["subtask_1"],
                        "estimated_complexity": "medium",
                        "required_tools": ["fetch_alarms", "diagnose_fault"],
                        "can_parallelize": True,
                    },
                    {
                        "task_id": "subtask_3",
                        "description": "Validate execution results",
                        "assigned_role": "critic",
                        "priority": "medium",
                        "dependencies": ["subtask_2"],
                        "estimated_complexity": "low",
                        "required_tools": [],
                        "can_parallelize": False,
                    },
                    {
                        "task_id": "subtask_4",
                        "description": "Generate final report",
                        "assigned_role": "reviewer",
                        "priority": "medium",
                        "dependencies": ["subtask_3"],
                        "estimated_complexity": "low",
                        "required_tools": ["generate_report"],
                        "can_parallelize": False,
                    },
                ],
                "execution_order": [["subtask_1"], ["subtask_2"], ["subtask_3"], ["subtask_4"]],
                "estimated_total_complexity": "medium",
            }
        )
