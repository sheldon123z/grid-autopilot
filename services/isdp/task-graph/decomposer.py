"""ISDP Task Graph Service - Task Decomposer.

Task decomposition and dependency extraction from natural language
and structured task definitions.
"""

import logging
import re
import uuid
from datetime import datetime, timedelta
from typing import Any, Optional

from .models import (
    TaskGraph,
    TaskNode,
    TaskStatus,
    TaskPriority,
    Dependency,
    DependencyType,
    Resource,
    ResourceType,
)


logger = logging.getLogger(__name__)


# Task templates for common grid operations
TASK_TEMPLATES: dict[str, dict[str, Any]] = {
    "maintenance": {
        "subtasks": [
            {"name": "准备工作", "type": "preparation", "duration": 1800},
            {"name": "隔离操作", "type": "isolation", "duration": 900},
            {"name": "安全措施", "type": "safety_measures", "duration": 600},
            {"name": "检修作业", "type": "maintenance_work", "duration": 7200},
            {"name": "恢复操作", "type": "restoration", "duration": 1200},
            {"name": "验收测试", "type": "testing", "duration": 1800},
        ],
        "resources": ["maintenance_team", "safety_equipment"],
    },
    "inspection": {
        "subtasks": [
            {"name": "巡检准备", "type": "preparation", "duration": 600},
            {"name": "设备检查", "type": "inspection", "duration": 3600},
            {"name": "数据记录", "type": "recording", "duration": 900},
            {"name": "报告生成", "type": "reporting", "duration": 1200},
        ],
        "resources": ["inspection_team", "measurement_tools"],
    },
    "switching": {
        "subtasks": [
            {"name": "倒闸准备", "type": "preparation", "duration": 600},
            {"name": "操作确认", "type": "confirmation", "duration": 300},
            {"name": "执行倒闸", "type": "switching", "duration": 1800},
            {"name": "状态验证", "type": "verification", "duration": 600},
        ],
        "resources": ["operation_team"],
    },
    "repair": {
        "subtasks": [
            {"name": "故障定位", "type": "diagnosis", "duration": 1800},
            {"name": "抢修准备", "type": "preparation", "duration": 900},
            {"name": "隔离故障", "type": "isolation", "duration": 600},
            {"name": "修复作业", "type": "repair_work", "duration": 10800},
            {"name": "恢复送电", "type": "restoration", "duration": 1200},
            {"name": "运行监测", "type": "monitoring", "duration": 3600},
        ],
        "resources": ["repair_team", "spare_parts", "test_equipment"],
    },
    "emergency": {
        "subtasks": [
            {"name": "紧急响应", "type": "response", "duration": 300},
            {"name": "现场评估", "type": "assessment", "duration": 600},
            {"name": "应急处置", "type": "emergency_action", "duration": 3600},
            {"name": "安全确认", "type": "safety_check", "duration": 600},
            {"name": "后续监控", "type": "monitoring", "duration": 7200},
        ],
        "resources": ["emergency_team", "emergency_equipment"],
    },
}


class TaskDecomposer:
    """Task decomposition engine.

    Decomposes high-level tasks into detailed subtasks
    with dependencies and resource requirements.
    """

    def __init__(self):
        """Initialize decomposer."""
        self.templates = TASK_TEMPLATES

    def decompose(
        self,
        task_type: str,
        equipment_ids: list[str],
        priority: int = 3,
        start_time: Optional[datetime] = None,
        custom_subtasks: Optional[list[dict[str, Any]]] = None,
        metadata: Optional[dict[str, Any]] = None,
    ) -> TaskGraph:
        """Decompose a task into a graph.

        Args:
            task_type: Type of task (maintenance, inspection, etc.).
            equipment_ids: Equipment IDs involved.
            priority: Task priority (1-5).
            start_time: Planned start time.
            custom_subtasks: Custom subtask definitions.
            metadata: Additional metadata.

        Returns:
            Task graph with decomposed subtasks.
        """
        graph = TaskGraph(
            name=f"{task_type.title()} - {', '.join(equipment_ids[:3])}",
            description=f"Decomposed task graph for {task_type} operation",
        )

        # Create root task
        root_task = TaskNode(
            name=f"{task_type.title()} 作业",
            description=f"Root task for {task_type} operation on {equipment_ids}",
            task_type=task_type,
            priority=TaskPriority(priority),
            equipment_ids=equipment_ids,
            metadata=metadata or {},
        )
        graph.add_task(root_task)

        # Get template or use custom subtasks
        if custom_subtasks:
            subtask_defs = custom_subtasks
            resource_names: list[str] = []
        elif task_type in self.templates:
            template = self.templates[task_type]
            subtask_defs = template["subtasks"]
            resource_names = template.get("resources", [])
        else:
            # Generic decomposition
            subtask_defs = [
                {"name": "准备阶段", "type": "preparation", "duration": 1800},
                {"name": "执行阶段", "type": "execution", "duration": 3600},
                {"name": "验收阶段", "type": "verification", "duration": 1200},
            ]
            resource_names = ["generic_team"]

        # Add resources
        for res_name in resource_names:
            resource = Resource(
                name=res_name,
                resource_type=ResourceType.PERSONNEL,
            )
            graph.resources[resource.id] = resource

        # Create subtasks
        prev_task_id: Optional[str] = None
        current_time = start_time or datetime.now()

        for i, subtask_def in enumerate(subtask_defs):
            subtask = TaskNode(
                name=subtask_def["name"],
                description=subtask_def.get("description", ""),
                task_type=subtask_def.get("type", "generic"),
                priority=TaskPriority(priority),
                parent_id=root_task.id,
                equipment_ids=equipment_ids,
                resources=[r.id for r in graph.resources.values()],
                estimated_duration_seconds=subtask_def.get("duration", 3600),
                scheduled_start=current_time,
            )

            # Calculate scheduled end
            duration = timedelta(seconds=subtask.estimated_duration_seconds)
            subtask.scheduled_end = current_time + duration
            current_time = subtask.scheduled_end

            graph.add_task(subtask)

            # Add dependency to previous task
            if prev_task_id:
                dep = Dependency(
                    from_task_id=prev_task_id,
                    to_task_id=subtask.id,
                    dependency_type=DependencyType.FINISH_TO_START,
                )
                graph.add_dependency(dep)

            prev_task_id = subtask.id

        # Update root task duration
        root_task.estimated_duration_seconds = sum(
            t.estimated_duration_seconds
            for t in graph.tasks.values()
            if t.parent_id == root_task.id
        )
        root_task.scheduled_start = start_time or datetime.now()
        root_task.scheduled_end = current_time

        graph.status = "ready"
        return graph

    def decompose_from_text(
        self,
        text: str,
        equipment_ids: Optional[list[str]] = None,
    ) -> TaskGraph:
        """Decompose a task from natural language description.

        Args:
            text: Natural language task description.
            equipment_ids: Optional equipment IDs (extracted from text if not provided).

        Returns:
            Task graph with decomposed subtasks.
        """
        # Simple keyword-based task type detection
        text_lower = text.lower()

        if any(kw in text_lower for kw in ["检修", "维护", "维修", "maintenance"]):
            task_type = "maintenance"
        elif any(kw in text_lower for kw in ["巡检", "检查", "inspection"]):
            task_type = "inspection"
        elif any(kw in text_lower for kw in ["倒闸", "操作", "switching"]):
            task_type = "switching"
        elif any(kw in text_lower for kw in ["抢修", "故障", "repair"]):
            task_type = "repair"
        elif any(kw in text_lower for kw in ["紧急", "应急", "emergency"]):
            task_type = "emergency"
        else:
            task_type = "inspection"  # Default

        # Extract equipment IDs from text if not provided
        if not equipment_ids:
            # Simple pattern matching for equipment names
            patterns = [
                r"主变(?:压器)?[A-Z0-9\-#]+",
                r"断路器[A-Z0-9\-#]+",
                r"母线[A-Z0-9\-#]+",
                r"线路[A-Z0-9\-#]+",
                r"[A-Z]{2,4}[-_]?\d+(?:kV)?",
            ]
            equipment_ids = []
            for pattern in patterns:
                matches = re.findall(pattern, text)
                equipment_ids.extend(matches)

            if not equipment_ids:
                equipment_ids = ["UNKNOWN-001"]

        # Extract priority
        if any(kw in text_lower for kw in ["紧急", "立即", "urgent", "critical"]):
            priority = 1
        elif any(kw in text_lower for kw in ["重要", "high"]):
            priority = 2
        else:
            priority = 3

        return self.decompose(
            task_type=task_type,
            equipment_ids=equipment_ids,
            priority=priority,
            metadata={"source_text": text},
        )

    def merge_graphs(
        self,
        graphs: list[TaskGraph],
        name: str = "Merged Task Graph",
    ) -> TaskGraph:
        """Merge multiple task graphs into one.

        Args:
            graphs: List of task graphs to merge.
            name: Name for the merged graph.

        Returns:
            Merged task graph.
        """
        merged = TaskGraph(
            name=name,
            description=f"Merged from {len(graphs)} graphs",
        )

        # Track ID mappings for dependency updates
        id_mapping: dict[str, str] = {}

        for graph in graphs:
            # Copy tasks with new IDs
            for old_id, task in graph.tasks.items():
                new_id = str(uuid.uuid4())
                id_mapping[old_id] = new_id

                new_task = TaskNode(
                    id=new_id,
                    name=task.name,
                    description=task.description,
                    task_type=task.task_type,
                    status=task.status,
                    priority=task.priority,
                    equipment_ids=task.equipment_ids.copy(),
                    resources=task.resources.copy(),
                    estimated_duration_seconds=task.estimated_duration_seconds,
                    scheduled_start=task.scheduled_start,
                    scheduled_end=task.scheduled_end,
                    metadata=task.metadata.copy(),
                )

                # Update parent ID
                if task.parent_id and task.parent_id in id_mapping:
                    new_task.parent_id = id_mapping[task.parent_id]

                merged.add_task(new_task)

            # Copy dependencies with updated IDs
            for dep in graph.dependencies:
                if dep.from_task_id in id_mapping and dep.to_task_id in id_mapping:
                    new_dep = Dependency(
                        from_task_id=id_mapping[dep.from_task_id],
                        to_task_id=id_mapping[dep.to_task_id],
                        dependency_type=dep.dependency_type,
                        lag_seconds=dep.lag_seconds,
                        condition=dep.condition,
                    )
                    merged.add_dependency(new_dep)

            # Copy resources
            for resource in graph.resources.values():
                if resource.id not in merged.resources:
                    merged.resources[resource.id] = resource

        # Update predecessor/successor references
        for task in merged.tasks.values():
            task.predecessors = [
                id_mapping.get(pid, pid) for pid in task.predecessors
            ]
            task.successors = [
                id_mapping.get(sid, sid) for sid in task.successors
            ]

        return merged

    def add_parallel_tasks(
        self,
        graph: TaskGraph,
        tasks: list[TaskNode],
        predecessor_id: Optional[str] = None,
        successor_id: Optional[str] = None,
    ) -> None:
        """Add parallel tasks to a graph.

        Args:
            graph: Target task graph.
            tasks: Tasks to add in parallel.
            predecessor_id: ID of predecessor task.
            successor_id: ID of successor task.
        """
        for task in tasks:
            graph.add_task(task)

            # Add dependency from predecessor
            if predecessor_id:
                dep = Dependency(
                    from_task_id=predecessor_id,
                    to_task_id=task.id,
                    dependency_type=DependencyType.FINISH_TO_START,
                )
                graph.add_dependency(dep)

            # Add dependency to successor
            if successor_id:
                dep = Dependency(
                    from_task_id=task.id,
                    to_task_id=successor_id,
                    dependency_type=DependencyType.FINISH_TO_START,
                )
                graph.add_dependency(dep)
