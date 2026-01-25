"""
Operation Ticket Template (操作票模板).

Implements the standard operation ticket format according to Chinese power
system regulations for equipment operations and maintenance.

References:
- 《电力安全工作规程》
- 《电网操作票管理规定》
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


class OperationTicketTemplate(BaseTemplate):
    """
    Operation Ticket Template (操作票).

    Used for standard equipment operations including switching,
    grounding, and other operational tasks.
    """

    def _initialize(self) -> None:
        """Initialize the operation ticket template."""
        self._metadata = TemplateMetadata(
            template_id="OP-TICKET-001",
            template_name="操作票",
            template_name_en="Operation Ticket",
            version="2.0.0",
            category="operation",
            description="用于电力设备倒闸操作、设备检修等标准化操作流程",
            regulations=[
                "《电力安全工作规程》(GB 26860)",
                "《电网操作票管理规定》",
                "《变电站运行规程》",
            ],
        )

        # Build sections
        self._sections = [
            self._create_header_section(),
            self._create_personnel_section(),
            self._create_equipment_section(),
            self._create_operation_section(),
            self._create_steps_section(),
            self._create_confirmation_section(),
            self._create_signature_section(),
        ]

    def _create_operation_section(self) -> TemplateSection:
        """Create operation details section."""
        return TemplateSection(
            name="operation",
            title="操作内容",
            title_en="Operation Details",
            order=3,
            fields=[
                TemplateField(
                    name="operation_type",
                    label="操作类型",
                    label_en="Operation Type",
                    field_type=FieldType.SELECT,
                    required=True,
                    constraint=FieldConstraint(
                        allowed_values=[
                            "倒闸操作",
                            "验电接地",
                            "设备试验",
                            "保护操作",
                            "其他操作",
                        ]
                    ),
                    order=1,
                ),
                TemplateField(
                    name="operation_purpose",
                    label="操作目的",
                    label_en="Operation Purpose",
                    field_type=FieldType.TEXTAREA,
                    required=True,
                    constraint=FieldConstraint(min_length=10, max_length=500),
                    placeholder="请详细描述本次操作的目的和背景",
                    order=2,
                ),
                TemplateField(
                    name="work_order_number",
                    label="工作票编号",
                    label_en="Work Order Number",
                    field_type=FieldType.TEXT,
                    required=False,
                    help_text="关联的工作票编号（如有）",
                    order=3,
                ),
                TemplateField(
                    name="dispatcher_order_number",
                    label="调度命令编号",
                    label_en="Dispatcher Order Number",
                    field_type=FieldType.TEXT,
                    required=False,
                    order=4,
                ),
                TemplateField(
                    name="weather_condition",
                    label="天气条件",
                    label_en="Weather Condition",
                    field_type=FieldType.SELECT,
                    required=True,
                    constraint=FieldConstraint(
                        allowed_values=[
                            "晴",
                            "多云",
                            "阴",
                            "小雨",
                            "中雨",
                            "大雨",
                            "雷雨",
                            "雪",
                            "雾",
                        ]
                    ),
                    order=5,
                ),
                TemplateField(
                    name="ambient_temperature",
                    label="环境温度(C)",
                    label_en="Ambient Temperature",
                    field_type=FieldType.NUMBER,
                    required=False,
                    constraint=FieldConstraint(min_value=-40, max_value=60),
                    order=6,
                ),
            ],
        )

    def _create_steps_section(self) -> TemplateSection:
        """Create operation steps section."""
        return TemplateSection(
            name="steps",
            title="操作步骤",
            title_en="Operation Steps",
            description="按顺序列出所有操作步骤，每步需明确操作内容和预期结果",
            order=4,
            fields=[
                TemplateField(
                    name="steps",
                    label="操作步骤列表",
                    label_en="Operation Steps List",
                    field_type=FieldType.TEXTAREA,
                    required=True,
                    help_text="每行一个步骤，格式: 序号. 操作内容 (预期结果)",
                    order=1,
                ),
                TemplateField(
                    name="total_steps",
                    label="总步骤数",
                    label_en="Total Steps",
                    field_type=FieldType.NUMBER,
                    required=True,
                    constraint=FieldConstraint(min_value=1, max_value=100),
                    order=2,
                ),
                TemplateField(
                    name="estimated_duration",
                    label="预计时长(分钟)",
                    label_en="Estimated Duration (min)",
                    field_type=FieldType.NUMBER,
                    required=True,
                    constraint=FieldConstraint(min_value=5, max_value=480),
                    order=3,
                ),
            ],
        )

    def _create_confirmation_section(self) -> TemplateSection:
        """Create confirmation and verification section."""
        return TemplateSection(
            name="confirmation",
            title="操作确认",
            title_en="Operation Confirmation",
            order=5,
            fields=[
                TemplateField(
                    name="pre_operation_check",
                    label="操作前检查",
                    label_en="Pre-operation Check",
                    field_type=FieldType.CHECKBOX,
                    required=True,
                    default_value=False,
                    help_text="确认已完成操作前检查",
                    order=1,
                ),
                TemplateField(
                    name="safety_measures_verified",
                    label="安全措施确认",
                    label_en="Safety Measures Verified",
                    field_type=FieldType.CHECKBOX,
                    required=True,
                    default_value=False,
                    order=2,
                ),
                TemplateField(
                    name="communication_confirmed",
                    label="通信确认",
                    label_en="Communication Confirmed",
                    field_type=FieldType.CHECKBOX,
                    required=True,
                    default_value=False,
                    help_text="确认与调度、监护人通信正常",
                    order=3,
                ),
                TemplateField(
                    name="equipment_state_verified",
                    label="设备状态核实",
                    label_en="Equipment State Verified",
                    field_type=FieldType.CHECKBOX,
                    required=True,
                    default_value=False,
                    order=4,
                ),
                TemplateField(
                    name="remarks",
                    label="备注",
                    label_en="Remarks",
                    field_type=FieldType.TEXTAREA,
                    required=False,
                    constraint=FieldConstraint(max_length=1000),
                    order=5,
                ),
            ],
        )

    def render(self, data: dict[str, Any], language: str = "zh-CN") -> str:
        """
        Render the operation ticket template with provided data.

        Args:
            data: Dictionary of field values
            language: Output language code

        Returns:
            Rendered template as string (plain text format)
        """
        lines = []

        # Header
        lines.append("=" * 60)
        if language == "zh-CN":
            lines.append(f"{'操作票':^56}")
        else:
            lines.append(f"{'OPERATION TICKET':^56}")
        lines.append("=" * 60)

        # Ticket number and title
        lines.append(f"票号: {data.get('ticket_number', '_______________')}")
        lines.append(f"标题: {data.get('title', '_______________')}")
        lines.append("-" * 60)

        # Issue information
        lines.append(f"签发时间: {data.get('issue_time', '____年__月__日 __:__')}")
        lines.append(f"生效时间: {data.get('effective_time', '____年__月__日 __:__')}")
        lines.append(f"失效时间: {data.get('expiry_time', '____年__月__日 __:__')}")
        lines.append("-" * 60)

        # Personnel information
        lines.append("[人员信息]")
        lines.append(
            f"操作人: {data.get('operator_name', '________')} "
            f"工号: {data.get('operator_id', '________')}"
        )
        lines.append(
            f"监护人: {data.get('supervisor_name', '________')} "
            f"工号: {data.get('supervisor_id', '________')}"
        )
        if data.get("dispatcher_name"):
            lines.append(f"调度员: {data.get('dispatcher_name')}")
        lines.append("-" * 60)

        # Equipment information
        lines.append("[设备信息]")
        lines.append(f"设备名称: {data.get('equipment_name', '________________')}")
        lines.append(f"设备编号: {data.get('equipment_id', '________')}")
        lines.append(f"电压等级: {data.get('voltage_level', '______')}")
        lines.append(f"变电站/线路: {data.get('substation', '________________')}")
        if data.get("bay"):
            lines.append(f"间隔: {data.get('bay')}")
        lines.append("-" * 60)

        # Operation details
        lines.append("[操作内容]")
        lines.append(f"操作类型: {data.get('operation_type', '________')}")
        lines.append(f"操作目的: {data.get('operation_purpose', '________________')}")
        if data.get("work_order_number"):
            lines.append(f"工作票编号: {data.get('work_order_number')}")
        if data.get("dispatcher_order_number"):
            lines.append(f"调度命令编号: {data.get('dispatcher_order_number')}")
        lines.append(f"天气条件: {data.get('weather_condition', '____')}")
        if data.get("ambient_temperature"):
            lines.append(f"环境温度: {data.get('ambient_temperature')}C")
        lines.append("-" * 60)

        # Operation steps
        lines.append("[操作步骤]")
        lines.append(f"总步骤数: {data.get('total_steps', '__')} 步")
        lines.append(f"预计时长: {data.get('estimated_duration', '__')} 分钟")
        lines.append("")

        steps = data.get("steps", "")
        if isinstance(steps, str):
            for line in steps.split("\n"):
                if line.strip():
                    lines.append(f"  {line.strip()}")
        elif isinstance(steps, list):
            for i, step in enumerate(steps, 1):
                if isinstance(step, dict):
                    lines.append(
                        f"  {i}. {step.get('content', '')} " f"({step.get('expected_result', '')})"
                    )
                else:
                    lines.append(f"  {i}. {step}")

        lines.append("-" * 60)

        # Confirmation
        lines.append("[操作确认]")
        lines.append(f"[{'V' if data.get('pre_operation_check') else ' '}] 操作前检查已完成")
        lines.append(f"[{'V' if data.get('safety_measures_verified') else ' '}] 安全措施已确认")
        lines.append(f"[{'V' if data.get('communication_confirmed') else ' '}] 通信已确认")
        lines.append(f"[{'V' if data.get('equipment_state_verified') else ' '}] 设备状态已核实")

        if data.get("remarks"):
            lines.append(f"备注: {data.get('remarks')}")
        lines.append("-" * 60)

        # Signatures
        lines.append("[签名确认]")
        lines.append("操作人签名: ______________ 时间: ______________")
        lines.append("监护人签名: ______________ 时间: ______________")
        lines.append("调度员签名: ______________ 时间: ______________")
        lines.append("=" * 60)

        # Regulations reference
        lines.append("")
        lines.append("依据规程:")
        for reg in self._metadata.regulations:
            lines.append(f"  - {reg}")

        return "\n".join(lines)
