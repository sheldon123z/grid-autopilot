"""
Switching Order Template (倒闸操作票模板).

Implements the standard switching order format according to Chinese power
system regulations for switching operations in substations.

References:
- 《电力安全工作规程》(GB 26860)
- 《变电站倒闸操作管理规定》
- 《电网调度规程》
"""

from typing import Any

from .base import (
    BaseTemplate,
    FieldConstraint,
    FieldType,
    TemplateField,
    TemplateMetadata,
    TemplateSection,
)


class SwitchingOrderTemplate(BaseTemplate):
    """
    Switching Order Template (倒闸操作票).

    Used for switching operations in substations including:
    - Breaker operations
    - Disconnector operations
    - Grounding switch operations
    - Load transfer operations
    """

    def _initialize(self) -> None:
        """Initialize the switching order template."""
        self._metadata = TemplateMetadata(
            template_id="SW-ORDER-001",
            template_name="倒闸操作票",
            template_name_en="Switching Order",
            version="2.0.0",
            category="switching",
            description="用于变电站倒闸操作的标准化操作票",
            regulations=[
                "《电力安全工作规程》(GB 26860)",
                "《变电站倒闸操作管理规定》",
                "《电网调度规程》",
                "《继电保护及安全自动装置检验规程》",
            ],
        )

        # Build sections
        self._sections = [
            self._create_header_section(),
            self._create_personnel_section(),
            self._create_dispatch_section(),
            self._create_equipment_section(),
            self._create_operation_purpose_section(),
            self._create_switching_steps_section(),
            self._create_protection_section(),
            self._create_confirmation_section(),
            self._create_execution_section(),
            self._create_signature_section(),
        ]

    def _create_dispatch_section(self) -> TemplateSection:
        """Create dispatch order section."""
        return TemplateSection(
            name="dispatch",
            title="调度命令",
            title_en="Dispatch Order",
            order=2,
            fields=[
                TemplateField(
                    name="dispatch_order_number",
                    label="调度命令号",
                    label_en="Dispatch Order Number",
                    field_type=FieldType.TEXT,
                    required=True,
                    constraint=FieldConstraint(pattern=r"^DD-\d{4}-\d{6}$"),
                    order=1,
                ),
                TemplateField(
                    name="dispatch_center",
                    label="调度中心",
                    label_en="Dispatch Center",
                    field_type=FieldType.TEXT,
                    required=True,
                    order=2,
                ),
                TemplateField(
                    name="dispatcher_on_duty",
                    label="值班调度员",
                    label_en="Dispatcher on Duty",
                    field_type=FieldType.TEXT,
                    required=True,
                    order=3,
                ),
                TemplateField(
                    name="order_receive_time",
                    label="接令时间",
                    label_en="Order Receive Time",
                    field_type=FieldType.DATETIME,
                    required=True,
                    order=4,
                ),
                TemplateField(
                    name="order_content",
                    label="调度命令内容",
                    label_en="Order Content",
                    field_type=FieldType.TEXTAREA,
                    required=True,
                    constraint=FieldConstraint(min_length=20, max_length=1000),
                    order=5,
                ),
            ],
        )

    def _create_operation_purpose_section(self) -> TemplateSection:
        """Create operation purpose section."""
        return TemplateSection(
            name="purpose",
            title="操作任务",
            title_en="Operation Task",
            order=4,
            fields=[
                TemplateField(
                    name="switching_type",
                    label="倒闸类型",
                    label_en="Switching Type",
                    field_type=FieldType.SELECT,
                    required=True,
                    constraint=FieldConstraint(
                        allowed_values=[
                            "送电操作",
                            "停电操作",
                            "倒母线操作",
                            "设备投退操作",
                            "接地操作",
                            "隔离操作",
                            "复杂倒闸操作",
                        ]
                    ),
                    order=1,
                ),
                TemplateField(
                    name="operation_task",
                    label="操作任务描述",
                    label_en="Operation Task Description",
                    field_type=FieldType.TEXTAREA,
                    required=True,
                    constraint=FieldConstraint(min_length=10, max_length=500),
                    order=2,
                ),
                TemplateField(
                    name="target_state",
                    label="目标状态",
                    label_en="Target State",
                    field_type=FieldType.TEXTAREA,
                    required=True,
                    help_text="操作完成后设备应达到的状态",
                    order=3,
                ),
                TemplateField(
                    name="related_work_ticket",
                    label="关联工作票",
                    label_en="Related Work Ticket",
                    field_type=FieldType.TEXT,
                    required=False,
                    order=4,
                ),
            ],
        )

    def _create_switching_steps_section(self) -> TemplateSection:
        """Create switching steps section."""
        return TemplateSection(
            name="switching_steps",
            title="操作项目",
            title_en="Switching Steps",
            description="按照操作顺序逐项填写，需使用标准术语",
            order=5,
            fields=[
                TemplateField(
                    name="steps",
                    label="操作步骤",
                    label_en="Operation Steps",
                    field_type=FieldType.TEXTAREA,
                    required=True,
                    help_text="每行一步，格式: 序号. 操作内容 | 执行时间 | 监护人确认",
                    order=1,
                ),
                TemplateField(
                    name="total_steps",
                    label="总步骤数",
                    label_en="Total Steps",
                    field_type=FieldType.NUMBER,
                    required=True,
                    constraint=FieldConstraint(min_value=1, max_value=150),
                    order=2,
                ),
                TemplateField(
                    name="estimated_duration",
                    label="预计耗时(分钟)",
                    label_en="Estimated Duration (min)",
                    field_type=FieldType.NUMBER,
                    required=True,
                    constraint=FieldConstraint(min_value=5, max_value=600),
                    order=3,
                ),
                TemplateField(
                    name="key_steps",
                    label="关键步骤序号",
                    label_en="Key Step Numbers",
                    field_type=FieldType.TEXT,
                    required=False,
                    help_text="需要特别注意的步骤，用逗号分隔",
                    order=4,
                ),
                TemplateField(
                    name="verification_points",
                    label="核相点",
                    label_en="Verification Points",
                    field_type=FieldType.TEXT,
                    required=False,
                    help_text="需要核相的操作步骤",
                    order=5,
                ),
            ],
        )

    def _create_protection_section(self) -> TemplateSection:
        """Create protection and automation section."""
        return TemplateSection(
            name="protection",
            title="保护与自动装置",
            title_en="Protection and Automation",
            order=6,
            fields=[
                TemplateField(
                    name="protection_actions",
                    label="保护操作",
                    label_en="Protection Actions",
                    field_type=FieldType.TEXTAREA,
                    required=False,
                    help_text="需要进行的保护投退操作",
                    order=1,
                ),
                TemplateField(
                    name="auto_device_actions",
                    label="自动装置操作",
                    label_en="Auto Device Actions",
                    field_type=FieldType.TEXTAREA,
                    required=False,
                    help_text="需要进行的自动装置投退操作",
                    order=2,
                ),
                TemplateField(
                    name="interlocking_check",
                    label="联锁检查",
                    label_en="Interlocking Check",
                    field_type=FieldType.CHECKBOX,
                    required=True,
                    default_value=False,
                    help_text="确认联锁装置状态正确",
                    order=3,
                ),
                TemplateField(
                    name="interlocking_notes",
                    label="联锁注意事项",
                    label_en="Interlocking Notes",
                    field_type=FieldType.TEXTAREA,
                    required=False,
                    order=4,
                ),
            ],
        )

    def _create_confirmation_section(self) -> TemplateSection:
        """Create pre-operation confirmation section."""
        return TemplateSection(
            name="confirmation",
            title="操作前确认",
            title_en="Pre-operation Confirmation",
            order=7,
            fields=[
                TemplateField(
                    name="dispatch_confirmed",
                    label="调度命令已复诵确认",
                    label_en="Dispatch Order Confirmed",
                    field_type=FieldType.CHECKBOX,
                    required=True,
                    default_value=False,
                    order=1,
                ),
                TemplateField(
                    name="one_diagram_checked",
                    label="一次接线图已核对",
                    label_en="One-line Diagram Checked",
                    field_type=FieldType.CHECKBOX,
                    required=True,
                    default_value=False,
                    order=2,
                ),
                TemplateField(
                    name="equipment_status_checked",
                    label="设备状态已确认",
                    label_en="Equipment Status Checked",
                    field_type=FieldType.CHECKBOX,
                    required=True,
                    default_value=False,
                    order=3,
                ),
                TemplateField(
                    name="protection_status_checked",
                    label="保护状态已确认",
                    label_en="Protection Status Checked",
                    field_type=FieldType.CHECKBOX,
                    required=True,
                    default_value=False,
                    order=4,
                ),
                TemplateField(
                    name="communication_checked",
                    label="通信联络正常",
                    label_en="Communication Normal",
                    field_type=FieldType.CHECKBOX,
                    required=True,
                    default_value=False,
                    order=5,
                ),
                TemplateField(
                    name="safety_tools_ready",
                    label="安全工器具已备齐",
                    label_en="Safety Tools Ready",
                    field_type=FieldType.CHECKBOX,
                    required=True,
                    default_value=False,
                    order=6,
                ),
                TemplateField(
                    name="weather_suitable",
                    label="天气条件适宜操作",
                    label_en="Weather Suitable",
                    field_type=FieldType.CHECKBOX,
                    required=True,
                    default_value=False,
                    order=7,
                ),
            ],
        )

    def _create_execution_section(self) -> TemplateSection:
        """Create execution tracking section."""
        return TemplateSection(
            name="execution",
            title="执行记录",
            title_en="Execution Record",
            order=8,
            fields=[
                TemplateField(
                    name="start_time",
                    label="开始时间",
                    label_en="Start Time",
                    field_type=FieldType.DATETIME,
                    required=False,
                    order=1,
                ),
                TemplateField(
                    name="end_time",
                    label="结束时间",
                    label_en="End Time",
                    field_type=FieldType.DATETIME,
                    required=False,
                    order=2,
                ),
                TemplateField(
                    name="execution_status",
                    label="执行状态",
                    label_en="Execution Status",
                    field_type=FieldType.SELECT,
                    required=False,
                    constraint=FieldConstraint(
                        allowed_values=["待执行", "执行中", "已完成", "已取消", "部分完成"]
                    ),
                    order=3,
                ),
                TemplateField(
                    name="completed_steps",
                    label="已完成步骤数",
                    label_en="Completed Steps",
                    field_type=FieldType.NUMBER,
                    required=False,
                    order=4,
                ),
                TemplateField(
                    name="issues_encountered",
                    label="执行中问题",
                    label_en="Issues Encountered",
                    field_type=FieldType.TEXTAREA,
                    required=False,
                    order=5,
                ),
                TemplateField(
                    name="report_to_dispatch_time",
                    label="向调度汇报时间",
                    label_en="Report to Dispatch Time",
                    field_type=FieldType.DATETIME,
                    required=False,
                    order=6,
                ),
                TemplateField(
                    name="report_content",
                    label="汇报内容",
                    label_en="Report Content",
                    field_type=FieldType.TEXTAREA,
                    required=False,
                    order=7,
                ),
            ],
        )

    def render(self, data: dict[str, Any], language: str = "zh-CN") -> str:
        """
        Render the switching order template with provided data.

        Args:
            data: Dictionary of field values
            language: Output language code

        Returns:
            Rendered template as string (plain text format)
        """
        lines = []

        # Header
        lines.append("=" * 80)
        if language == "zh-CN":
            lines.append(f"{'倒闸操作票':^76}")
        else:
            lines.append(f"{'SWITCHING ORDER':^76}")
        lines.append("=" * 80)

        # Basic information
        lines.append(f"票号: {data.get('ticket_number', '_______________')}")
        lines.append(f"标题: {data.get('title', '_______________')}")
        lines.append("-" * 80)

        # Time information
        lines.append(f"签发时间: {data.get('issue_time', '____年__月__日 __:__')}")
        lines.append(f"生效时间: {data.get('effective_time', '____年__月__日 __:__')}")
        lines.append(f"失效时间: {data.get('expiry_time', '____年__月__日 __:__')}")
        lines.append("-" * 80)

        # Dispatch order
        lines.append("[调度命令]")
        lines.append(f"调度命令号: {data.get('dispatch_order_number', '_______________')}")
        lines.append(f"调度中心: {data.get('dispatch_center', '_______________')}")
        lines.append(f"值班调度员: {data.get('dispatcher_on_duty', '________')}")
        lines.append(f"接令时间: {data.get('order_receive_time', '____年__月__日 __:__')}")
        lines.append("调度命令内容:")
        lines.append(f"  {data.get('order_content', '_______________')}")
        lines.append("-" * 80)

        # Personnel
        lines.append("[人员信息]")
        lines.append(
            f"操作人: {data.get('operator_name', '________')} "
            f"工号: {data.get('operator_id', '________')}"
        )
        lines.append(
            f"监护人: {data.get('supervisor_name', '________')} "
            f"工号: {data.get('supervisor_id', '________')}"
        )
        lines.append("-" * 80)

        # Equipment
        lines.append("[设备信息]")
        lines.append(f"设备名称: {data.get('equipment_name', '________________')}")
        lines.append(f"设备编号: {data.get('equipment_id', '________')}")
        lines.append(f"电压等级: {data.get('voltage_level', '______')}")
        lines.append(f"变电站: {data.get('substation', '________________')}")
        if data.get("bay"):
            lines.append(f"间隔: {data.get('bay')}")
        lines.append("-" * 80)

        # Operation task
        lines.append("[操作任务]")
        lines.append(f"倒闸类型: {data.get('switching_type', '________')}")
        lines.append(f"操作任务: {data.get('operation_task', '________________')}")
        lines.append(f"目标状态: {data.get('target_state', '________________')}")
        if data.get("related_work_ticket"):
            lines.append(f"关联工作票: {data.get('related_work_ticket')}")
        lines.append("-" * 80)

        # Switching steps
        lines.append("[操作项目]")
        lines.append(f"总步骤数: {data.get('total_steps', '__')} 步")
        lines.append(f"预计耗时: {data.get('estimated_duration', '__')} 分钟")
        if data.get("key_steps"):
            lines.append(f"关键步骤: {data.get('key_steps')}")
        if data.get("verification_points"):
            lines.append(f"核相点: {data.get('verification_points')}")
        lines.append("")
        lines.append("-" * 80)
        lines.append(f"{'序号':<6}{'操作内容':<40}{'执行时间':<16}{'确认':<10}")
        lines.append("-" * 80)

        steps = data.get("steps", "")
        if isinstance(steps, str):
            for line in steps.split("\n"):
                if line.strip():
                    lines.append(f"  {line.strip()}")
        elif isinstance(steps, list):
            for i, step in enumerate(steps, 1):
                if isinstance(step, dict):
                    content = step.get("content", "")
                    exec_time = step.get("execution_time", "")
                    confirmed = "[V]" if step.get("confirmed") else "[ ]"
                    lines.append(f"{i:<6}{content:<40}{exec_time:<16}{confirmed:<10}")
                else:
                    lines.append(f"{i:<6}{step:<40}{'________':<16}{'[ ]':<10}")

        lines.append("-" * 80)

        # Protection and automation
        lines.append("[保护与自动装置]")
        if data.get("protection_actions"):
            lines.append(f"保护操作: {data.get('protection_actions')}")
        if data.get("auto_device_actions"):
            lines.append(f"自动装置操作: {data.get('auto_device_actions')}")
        lines.append(f"[{'V' if data.get('interlocking_check') else ' '}] 联锁装置状态正确")
        if data.get("interlocking_notes"):
            lines.append(f"联锁注意事项: {data.get('interlocking_notes')}")
        lines.append("-" * 80)

        # Pre-operation confirmation
        lines.append("[操作前确认]")
        lines.append(f"[{'V' if data.get('dispatch_confirmed') else ' '}] 调度命令已复诵确认")
        lines.append(f"[{'V' if data.get('one_diagram_checked') else ' '}] 一次接线图已核对")
        lines.append(f"[{'V' if data.get('equipment_status_checked') else ' '}] 设备状态已确认")
        lines.append(f"[{'V' if data.get('protection_status_checked') else ' '}] 保护状态已确认")
        lines.append(f"[{'V' if data.get('communication_checked') else ' '}] 通信联络正常")
        lines.append(f"[{'V' if data.get('safety_tools_ready') else ' '}] 安全工器具已备齐")
        lines.append(f"[{'V' if data.get('weather_suitable') else ' '}] 天气条件适宜操作")
        lines.append("-" * 80)

        # Execution record
        lines.append("[执行记录]")
        lines.append(f"开始时间: {data.get('start_time', '____年__月__日 __:__')}")
        lines.append(f"结束时间: {data.get('end_time', '____年__月__日 __:__')}")
        lines.append(f"执行状态: {data.get('execution_status', '________')}")
        if data.get("completed_steps"):
            lines.append(
                f"已完成步骤: {data.get('completed_steps')}/{data.get('total_steps', '__')}"
            )
        if data.get("issues_encountered"):
            lines.append(f"执行中问题: {data.get('issues_encountered')}")
        if data.get("report_to_dispatch_time"):
            lines.append(f"向调度汇报时间: {data.get('report_to_dispatch_time')}")
        if data.get("report_content"):
            lines.append(f"汇报内容: {data.get('report_content')}")
        lines.append("-" * 80)

        # Signatures
        lines.append("[签名确认]")
        lines.append("操作人签名: ______________ 时间: ______________")
        lines.append("监护人签名: ______________ 时间: ______________")
        lines.append("值班调度员签名: ______________ 时间: ______________")
        lines.append("=" * 80)

        # Regulations
        lines.append("")
        lines.append("依据规程:")
        for reg in self._metadata.regulations:
            lines.append(f"  - {reg}")

        return "\n".join(lines)
