"""
Work Ticket Template (工作票模板).

Implements the standard work ticket format according to Chinese power
system regulations for maintenance and repair work.

References:
- 《电力安全工作规程》(GB 26860)
- 《电力工作票管理规定》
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


class WorkTicketTemplate(BaseTemplate):
    """
    Work Ticket Template (工作票).

    Used for maintenance, repair, and other work activities
    on power equipment. Two types are supported:
    - First Type Work Ticket (第一种工作票): High voltage work
    - Second Type Work Ticket (第二种工作票): Low voltage or simple work
    """

    def _initialize(self) -> None:
        """Initialize the work ticket template."""
        self._metadata = TemplateMetadata(
            template_id="WK-TICKET-001",
            template_name="工作票",
            template_name_en="Work Ticket",
            version="2.0.0",
            category="work",
            description="用于电力设备检修、维护等工作的安全组织措施票据",
            regulations=[
                "《电力安全工作规程》(GB 26860)",
                "《电力工作票管理规定》",
                "《电力生产事故调查规程》",
            ],
        )

        # Build sections
        self._sections = [
            self._create_header_section(),
            self._create_work_type_section(),
            self._create_personnel_section(),
            self._create_work_team_section(),
            self._create_equipment_section(),
            self._create_work_content_section(),
            self._create_safety_measures_section(),
            self._create_schedule_section(),
            self._create_permit_section(),
            self._create_signature_section(),
        ]

    def _create_header_section(self) -> TemplateSection:
        """Override header section for work ticket specifics."""
        base_section = super()._create_header_section()
        # Add work ticket specific field
        base_section.fields.insert(
            0,
            TemplateField(
                name="work_ticket_type",
                label="工作票类型",
                label_en="Work Ticket Type",
                field_type=FieldType.SELECT,
                required=True,
                constraint=FieldConstraint(allowed_values=["第一种工作票", "第二种工作票"]),
                order=0,
            ),
        )
        return base_section

    def _create_work_type_section(self) -> TemplateSection:
        """Create work type classification section."""
        return TemplateSection(
            name="work_type",
            title="工作分类",
            title_en="Work Classification",
            order=1,
            fields=[
                TemplateField(
                    name="work_category",
                    label="工作类别",
                    label_en="Work Category",
                    field_type=FieldType.SELECT,
                    required=True,
                    constraint=FieldConstraint(
                        allowed_values=[
                            "计划检修",
                            "临时检修",
                            "故障处理",
                            "技术改造",
                            "预防性试验",
                            "巡视检查",
                        ]
                    ),
                    order=1,
                ),
                TemplateField(
                    name="work_nature",
                    label="工作性质",
                    label_en="Work Nature",
                    field_type=FieldType.SELECT,
                    required=True,
                    constraint=FieldConstraint(
                        allowed_values=[
                            "停电作业",
                            "不停电作业",
                            "带电作业",
                        ]
                    ),
                    order=2,
                ),
                TemplateField(
                    name="risk_level",
                    label="风险等级",
                    label_en="Risk Level",
                    field_type=FieldType.SELECT,
                    required=True,
                    constraint=FieldConstraint(
                        allowed_values=["特高风险", "高风险", "中风险", "低风险"]
                    ),
                    order=3,
                ),
            ],
        )

    def _create_work_team_section(self) -> TemplateSection:
        """Create work team section."""
        return TemplateSection(
            name="work_team",
            title="工作班组",
            title_en="Work Team",
            order=3,
            fields=[
                TemplateField(
                    name="work_leader",
                    label="工作负责人",
                    label_en="Work Leader",
                    field_type=FieldType.TEXT,
                    required=True,
                    order=1,
                ),
                TemplateField(
                    name="work_leader_id",
                    label="工作负责人工号",
                    label_en="Work Leader ID",
                    field_type=FieldType.TEXT,
                    required=True,
                    order=2,
                ),
                TemplateField(
                    name="work_leader_cert",
                    label="工作负责人资质证号",
                    label_en="Work Leader Certification",
                    field_type=FieldType.TEXT,
                    required=True,
                    order=3,
                ),
                TemplateField(
                    name="team_members",
                    label="工作班成员",
                    label_en="Team Members",
                    field_type=FieldType.TEXTAREA,
                    required=True,
                    help_text="每行一人，格式: 姓名(工号)",
                    constraint=FieldConstraint(min_length=5),
                    order=4,
                ),
                TemplateField(
                    name="team_size",
                    label="班组人数",
                    label_en="Team Size",
                    field_type=FieldType.NUMBER,
                    required=True,
                    constraint=FieldConstraint(min_value=2, max_value=50),
                    order=5,
                ),
            ],
        )

    def _create_work_content_section(self) -> TemplateSection:
        """Create work content section."""
        return TemplateSection(
            name="work_content",
            title="工作内容",
            title_en="Work Content",
            order=5,
            fields=[
                TemplateField(
                    name="work_task",
                    label="工作任务",
                    label_en="Work Task",
                    field_type=FieldType.TEXTAREA,
                    required=True,
                    constraint=FieldConstraint(min_length=20, max_length=2000),
                    order=1,
                ),
                TemplateField(
                    name="work_location",
                    label="工作地点",
                    label_en="Work Location",
                    field_type=FieldType.TEXT,
                    required=True,
                    order=2,
                ),
                TemplateField(
                    name="isolation_boundary",
                    label="隔离边界",
                    label_en="Isolation Boundary",
                    field_type=FieldType.TEXTAREA,
                    required=True,
                    help_text="明确工作的隔离范围和边界设备",
                    order=3,
                ),
                TemplateField(
                    name="special_requirements",
                    label="特殊要求",
                    label_en="Special Requirements",
                    field_type=FieldType.TEXTAREA,
                    required=False,
                    order=4,
                ),
            ],
        )

    def _create_safety_measures_section(self) -> TemplateSection:
        """Create safety measures section."""
        return TemplateSection(
            name="safety_measures",
            title="安全措施",
            title_en="Safety Measures",
            description="按照规程要求填写必要的安全措施",
            order=6,
            fields=[
                TemplateField(
                    name="power_cut_measures",
                    label="停电措施",
                    label_en="Power Cut Measures",
                    field_type=FieldType.TEXTAREA,
                    required=True,
                    help_text="列出需要断开的开关、刀闸等",
                    order=1,
                ),
                TemplateField(
                    name="verification_measures",
                    label="验电措施",
                    label_en="Verification Measures",
                    field_type=FieldType.TEXTAREA,
                    required=True,
                    order=2,
                ),
                TemplateField(
                    name="grounding_measures",
                    label="接地措施",
                    label_en="Grounding Measures",
                    field_type=FieldType.TEXTAREA,
                    required=True,
                    help_text="列出需要装设的接地线位置",
                    order=3,
                ),
                TemplateField(
                    name="barrier_measures",
                    label="遮拦措施",
                    label_en="Barrier Measures",
                    field_type=FieldType.TEXTAREA,
                    required=True,
                    order=4,
                ),
                TemplateField(
                    name="warning_signs",
                    label="标示牌措施",
                    label_en="Warning Signs",
                    field_type=FieldType.TEXTAREA,
                    required=True,
                    help_text="列出需要悬挂的标示牌及位置",
                    order=5,
                ),
                TemplateField(
                    name="other_safety_measures",
                    label="其他安全措施",
                    label_en="Other Safety Measures",
                    field_type=FieldType.TEXTAREA,
                    required=False,
                    order=6,
                ),
            ],
        )

    def _create_schedule_section(self) -> TemplateSection:
        """Create work schedule section."""
        return TemplateSection(
            name="schedule",
            title="工作时间",
            title_en="Work Schedule",
            order=7,
            fields=[
                TemplateField(
                    name="planned_start_time",
                    label="计划开始时间",
                    label_en="Planned Start Time",
                    field_type=FieldType.DATETIME,
                    required=True,
                    order=1,
                ),
                TemplateField(
                    name="planned_end_time",
                    label="计划结束时间",
                    label_en="Planned End Time",
                    field_type=FieldType.DATETIME,
                    required=True,
                    order=2,
                ),
                TemplateField(
                    name="actual_start_time",
                    label="实际开始时间",
                    label_en="Actual Start Time",
                    field_type=FieldType.DATETIME,
                    required=False,
                    order=3,
                ),
                TemplateField(
                    name="actual_end_time",
                    label="实际结束时间",
                    label_en="Actual End Time",
                    field_type=FieldType.DATETIME,
                    required=False,
                    order=4,
                ),
                TemplateField(
                    name="work_duration_hours",
                    label="工作时长(小时)",
                    label_en="Work Duration (hours)",
                    field_type=FieldType.NUMBER,
                    required=False,
                    constraint=FieldConstraint(min_value=0.5, max_value=72),
                    order=5,
                ),
            ],
        )

    def _create_permit_section(self) -> TemplateSection:
        """Create permit and handover section."""
        return TemplateSection(
            name="permit",
            title="许可与终结",
            title_en="Permit and Completion",
            order=8,
            fields=[
                TemplateField(
                    name="permit_person",
                    label="许可人",
                    label_en="Permit Person",
                    field_type=FieldType.TEXT,
                    required=True,
                    order=1,
                ),
                TemplateField(
                    name="permit_time",
                    label="许可时间",
                    label_en="Permit Time",
                    field_type=FieldType.DATETIME,
                    required=False,
                    order=2,
                ),
                TemplateField(
                    name="handover_content",
                    label="工作交待内容",
                    label_en="Handover Content",
                    field_type=FieldType.TEXTAREA,
                    required=False,
                    order=3,
                ),
                TemplateField(
                    name="work_completion_confirmed",
                    label="工作完成确认",
                    label_en="Work Completion Confirmed",
                    field_type=FieldType.CHECKBOX,
                    required=False,
                    default_value=False,
                    order=4,
                ),
                TemplateField(
                    name="ground_wire_removed",
                    label="接地线已拆除",
                    label_en="Ground Wires Removed",
                    field_type=FieldType.CHECKBOX,
                    required=False,
                    default_value=False,
                    order=5,
                ),
                TemplateField(
                    name="tools_checked",
                    label="工器具已清点",
                    label_en="Tools Checked",
                    field_type=FieldType.CHECKBOX,
                    required=False,
                    default_value=False,
                    order=6,
                ),
                TemplateField(
                    name="team_members_evacuated",
                    label="人员已撤离",
                    label_en="Team Evacuated",
                    field_type=FieldType.CHECKBOX,
                    required=False,
                    default_value=False,
                    order=7,
                ),
                TemplateField(
                    name="completion_time",
                    label="终结时间",
                    label_en="Completion Time",
                    field_type=FieldType.DATETIME,
                    required=False,
                    order=8,
                ),
            ],
        )

    def render(self, data: dict[str, Any], language: str = "zh-CN") -> str:
        """
        Render the work ticket template with provided data.

        Args:
            data: Dictionary of field values
            language: Output language code

        Returns:
            Rendered template as string (plain text format)
        """
        lines = []

        # Header
        ticket_type = data.get("work_ticket_type", "第一种工作票")
        lines.append("=" * 70)
        if language == "zh-CN":
            lines.append(f"{ticket_type:^66}")
        else:
            lines.append(f"{'WORK TICKET':^66}")
        lines.append("=" * 70)

        # Basic information
        lines.append(f"票号: {data.get('ticket_number', '_______________')}")
        lines.append(f"标题: {data.get('title', '_______________')}")
        lines.append("-" * 70)

        # Time information
        lines.append(f"签发时间: {data.get('issue_time', '____年__月__日 __:__')}")
        lines.append(f"生效时间: {data.get('effective_time', '____年__月__日 __:__')}")
        lines.append(f"失效时间: {data.get('expiry_time', '____年__月__日 __:__')}")
        lines.append("-" * 70)

        # Work classification
        lines.append("[工作分类]")
        lines.append(f"工作类别: {data.get('work_category', '________')}")
        lines.append(f"工作性质: {data.get('work_nature', '________')}")
        lines.append(f"风险等级: {data.get('risk_level', '________')}")
        lines.append("-" * 70)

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
        lines.append("-" * 70)

        # Work team
        lines.append("[工作班组]")
        lines.append(
            f"工作负责人: {data.get('work_leader', '________')} "
            f"工号: {data.get('work_leader_id', '________')}"
        )
        lines.append(f"资质证号: {data.get('work_leader_cert', '________')}")
        lines.append(f"班组人数: {data.get('team_size', '__')} 人")
        lines.append("工作班成员:")
        team_members = data.get("team_members", "")
        if isinstance(team_members, str):
            for member in team_members.split("\n"):
                if member.strip():
                    lines.append(f"  - {member.strip()}")
        lines.append("-" * 70)

        # Equipment
        lines.append("[设备信息]")
        lines.append(f"设备名称: {data.get('equipment_name', '________________')}")
        lines.append(f"设备编号: {data.get('equipment_id', '________')}")
        lines.append(f"电压等级: {data.get('voltage_level', '______')}")
        lines.append(f"变电站: {data.get('substation', '________________')}")
        lines.append("-" * 70)

        # Work content
        lines.append("[工作内容]")
        lines.append("工作任务:")
        lines.append(f"  {data.get('work_task', '________________')}")
        lines.append(f"工作地点: {data.get('work_location', '________________')}")
        lines.append("隔离边界:")
        lines.append(f"  {data.get('isolation_boundary', '________________')}")
        if data.get("special_requirements"):
            lines.append(f"特殊要求: {data.get('special_requirements')}")
        lines.append("-" * 70)

        # Safety measures
        lines.append("[安全措施]")
        lines.append("一、停电措施:")
        lines.append(f"  {data.get('power_cut_measures', '________________')}")
        lines.append("二、验电措施:")
        lines.append(f"  {data.get('verification_measures', '________________')}")
        lines.append("三、接地措施:")
        lines.append(f"  {data.get('grounding_measures', '________________')}")
        lines.append("四、遮拦措施:")
        lines.append(f"  {data.get('barrier_measures', '________________')}")
        lines.append("五、标示牌措施:")
        lines.append(f"  {data.get('warning_signs', '________________')}")
        if data.get("other_safety_measures"):
            lines.append("六、其他安全措施:")
            lines.append(f"  {data.get('other_safety_measures')}")
        lines.append("-" * 70)

        # Schedule
        lines.append("[工作时间]")
        lines.append(f"计划开始: {data.get('planned_start_time', '____年__月__日 __:__')}")
        lines.append(f"计划结束: {data.get('planned_end_time', '____年__月__日 __:__')}")
        if data.get("actual_start_time"):
            lines.append(f"实际开始: {data.get('actual_start_time')}")
        if data.get("actual_end_time"):
            lines.append(f"实际结束: {data.get('actual_end_time')}")
        lines.append("-" * 70)

        # Permit section
        lines.append("[许可与终结]")
        lines.append(f"许可人: {data.get('permit_person', '________')}")
        if data.get("permit_time"):
            lines.append(f"许可时间: {data.get('permit_time')}")
        if data.get("handover_content"):
            lines.append(f"工作交待: {data.get('handover_content')}")

        lines.append("")
        lines.append("工作终结确认:")
        lines.append(f"  [{'V' if data.get('work_completion_confirmed') else ' '}] 工作已完成")
        lines.append(f"  [{'V' if data.get('ground_wire_removed') else ' '}] 接地线已拆除")
        lines.append(f"  [{'V' if data.get('tools_checked') else ' '}] 工器具已清点")
        lines.append(f"  [{'V' if data.get('team_members_evacuated') else ' '}] 人员已撤离")
        if data.get("completion_time"):
            lines.append(f"终结时间: {data.get('completion_time')}")
        lines.append("-" * 70)

        # Signatures
        lines.append("[签名确认]")
        lines.append("工作负责人签名: ______________ 时间: ______________")
        lines.append("操作人签名:     ______________ 时间: ______________")
        lines.append("监护人签名:     ______________ 时间: ______________")
        lines.append("许可人签名:     ______________ 时间: ______________")
        lines.append("=" * 70)

        # Regulations
        lines.append("")
        lines.append("依据规程:")
        for reg in self._metadata.regulations:
            lines.append(f"  - {reg}")

        return "\n".join(lines)
