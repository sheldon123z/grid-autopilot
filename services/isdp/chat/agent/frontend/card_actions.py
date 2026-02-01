"""
Card Action Handlers

Handles actions triggered from UI cards.
"""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from enum import Enum
from typing import Any, Optional


class CardActionType(str, Enum):
    """Types of card actions"""

    CONFIRM = "confirm"  # Confirm an operation
    REJECT = "reject"  # Reject an operation
    MODIFY = "modify"  # Modify and resubmit
    EXECUTE = "execute"  # Execute an action
    NAVIGATE = "navigate"  # Navigate to another view
    COPY = "copy"  # Copy content to clipboard
    DOWNLOAD = "download"  # Download content
    EXPAND = "expand"  # Expand/collapse detail
    REFRESH = "refresh"  # Refresh data


@dataclass
class CardActionResult:
    """Result of a card action execution"""

    success: bool
    message: str = ""
    data: Any | None = None
    redirect: str | None = None  # URL or action to redirect to
    refresh_card: bool = False  # Whether to refresh the card
    close_card: bool = False  # Whether to close the card


@dataclass
class CardActionHandler:
    """Handler for a card action"""

    action_id: str
    card_type: str
    action_type: CardActionType
    label: str
    description: str = ""
    requires_confirmation: bool = False
    confirmation_message: str = ""
    handler: Callable[..., Awaitable[CardActionResult]] | None = None

    async def execute(self, card_data: dict, params: dict | None = None) -> CardActionResult:
        """Execute the action"""
        if self.handler:
            return await self.handler(card_data, params or {})

        return CardActionResult(
            success=False,
            message=f"No handler registered for action: {self.action_id}",
        )


class CardActionRegistry:
    """Registry for card action handlers"""

    _instance: Optional["CardActionRegistry"] = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._handlers: dict[str, CardActionHandler] = {}
        self._initialized = True
        self._register_default_handlers()

    def _register_default_handlers(self) -> None:
        """Register default card action handlers"""

        # ===== Diagnosis Card Actions =====
        self.register(
            CardActionHandler(
                action_id="diagnosis_confirm",
                card_type="DiagnosisCard",
                action_type=CardActionType.CONFIRM,
                label="确认诊断",
                description="确认诊断结果并继续处理",
                handler=self._handle_diagnosis_confirm,
            )
        )

        self.register(
            CardActionHandler(
                action_id="diagnosis_reject",
                card_type="DiagnosisCard",
                action_type=CardActionType.REJECT,
                label="驳回诊断",
                description="驳回诊断结果，请求重新分析",
                handler=self._handle_diagnosis_reject,
            )
        )

        self.register(
            CardActionHandler(
                action_id="diagnosis_generate_plan",
                card_type="DiagnosisCard",
                action_type=CardActionType.EXECUTE,
                label="生成处置方案",
                description="基于诊断结果生成处置方案",
                handler=self._handle_generate_plan_from_diagnosis,
            )
        )

        # ===== Ticket Draft Card Actions =====
        self.register(
            CardActionHandler(
                action_id="ticket_approve",
                card_type="TicketDraftCard",
                action_type=CardActionType.CONFIRM,
                label="批准票据",
                description="批准票据草稿",
                requires_confirmation=True,
                confirmation_message="确认批准此票据？批准后将进入执行流程。",
                handler=self._handle_ticket_approve,
            )
        )

        self.register(
            CardActionHandler(
                action_id="ticket_modify",
                card_type="TicketDraftCard",
                action_type=CardActionType.MODIFY,
                label="修改票据",
                description="修改票据内容",
                handler=self._handle_ticket_modify,
            )
        )

        self.register(
            CardActionHandler(
                action_id="ticket_reject",
                card_type="TicketDraftCard",
                action_type=CardActionType.REJECT,
                label="驳回票据",
                description="驳回票据草稿",
                handler=self._handle_ticket_reject,
            )
        )

        self.register(
            CardActionHandler(
                action_id="ticket_download",
                card_type="TicketDraftCard",
                action_type=CardActionType.DOWNLOAD,
                label="下载票据",
                description="下载票据PDF",
                handler=self._handle_ticket_download,
            )
        )

        # ===== Plan Card Actions =====
        self.register(
            CardActionHandler(
                action_id="plan_execute",
                card_type="PlanCard",
                action_type=CardActionType.EXECUTE,
                label="执行方案",
                description="开始执行处置方案",
                requires_confirmation=True,
                confirmation_message="确认开始执行此方案？",
                handler=self._handle_plan_execute,
            )
        )

        self.register(
            CardActionHandler(
                action_id="plan_compare",
                card_type="PlanCard",
                action_type=CardActionType.NAVIGATE,
                label="对比方案",
                description="与其他方案进行对比",
                handler=self._handle_plan_compare,
            )
        )

        self.register(
            CardActionHandler(
                action_id="plan_simulate",
                card_type="PlanCard",
                action_type=CardActionType.EXECUTE,
                label="仿真预演",
                description="对方案进行仿真预演",
                handler=self._handle_plan_simulate,
            )
        )

        self.register(
            CardActionHandler(
                action_id="plan_explain",
                card_type="PlanCard",
                action_type=CardActionType.EXECUTE,
                label="解释方案",
                description="解释方案设计依据",
                handler=self._handle_plan_explain,
            )
        )

        # ===== Alert Card Actions =====
        self.register(
            CardActionHandler(
                action_id="alert_acknowledge",
                card_type="AlertCard",
                action_type=CardActionType.CONFIRM,
                label="确认告警",
                description="确认已收到告警",
                handler=self._handle_alert_acknowledge,
            )
        )

        self.register(
            CardActionHandler(
                action_id="alert_diagnose",
                card_type="AlertCard",
                action_type=CardActionType.EXECUTE,
                label="诊断告警",
                description="对告警进行诊断分析",
                handler=self._handle_alert_diagnose,
            )
        )

        self.register(
            CardActionHandler(
                action_id="alert_suppress",
                card_type="AlertCard",
                action_type=CardActionType.EXECUTE,
                label="抑制告警",
                description="临时抑制此类告警",
                requires_confirmation=True,
                confirmation_message="确认抑制此类告警？这将在指定时间内不再显示同类告警。",
                handler=self._handle_alert_suppress,
            )
        )

        # ===== Data Table Card Actions =====
        self.register(
            CardActionHandler(
                action_id="table_export",
                card_type="DataTableCard",
                action_type=CardActionType.DOWNLOAD,
                label="导出数据",
                description="导出表格数据",
                handler=self._handle_table_export,
            )
        )

        self.register(
            CardActionHandler(
                action_id="table_refresh",
                card_type="DataTableCard",
                action_type=CardActionType.REFRESH,
                label="刷新数据",
                description="刷新表格数据",
                handler=self._handle_table_refresh,
            )
        )

        # ===== Recommendation Card Actions =====
        self.register(
            CardActionHandler(
                action_id="recommendation_accept",
                card_type="RecommendationCard",
                action_type=CardActionType.EXECUTE,
                label="采纳建议",
                description="采纳并执行建议的操作",
                handler=self._handle_recommendation_accept,
            )
        )

        self.register(
            CardActionHandler(
                action_id="recommendation_dismiss",
                card_type="RecommendationCard",
                action_type=CardActionType.REJECT,
                label="忽略建议",
                description="忽略此建议",
                handler=self._handle_recommendation_dismiss,
            )
        )

        # ===== Execution Progress Card Actions =====
        self.register(
            CardActionHandler(
                action_id="execution_pause",
                card_type="ExecutionProgressCard",
                action_type=CardActionType.EXECUTE,
                label="暂停执行",
                description="暂停当前执行",
                handler=self._handle_execution_pause,
            )
        )

        self.register(
            CardActionHandler(
                action_id="execution_resume",
                card_type="ExecutionProgressCard",
                action_type=CardActionType.EXECUTE,
                label="继续执行",
                description="继续暂停的执行",
                handler=self._handle_execution_resume,
            )
        )

        self.register(
            CardActionHandler(
                action_id="execution_cancel",
                card_type="ExecutionProgressCard",
                action_type=CardActionType.REJECT,
                label="取消执行",
                description="取消当前执行",
                requires_confirmation=True,
                confirmation_message="确认取消执行？已完成的步骤将不会回滚。",
                handler=self._handle_execution_cancel,
            )
        )

        self.register(
            CardActionHandler(
                action_id="execution_rollback",
                card_type="ExecutionProgressCard",
                action_type=CardActionType.EXECUTE,
                label="回滚操作",
                description="回滚已执行的操作",
                requires_confirmation=True,
                confirmation_message="确认回滚操作？这将撤销已执行的步骤。",
                handler=self._handle_execution_rollback,
            )
        )

    def register(self, handler: CardActionHandler) -> None:
        """Register a card action handler"""
        key = f"{handler.card_type}:{handler.action_id}"
        self._handlers[key] = handler

    def get(self, card_type: str, action_id: str) -> CardActionHandler | None:
        """Get a handler by card type and action ID"""
        key = f"{card_type}:{action_id}"
        return self._handlers.get(key)

    def get_actions_for_card(self, card_type: str) -> list[CardActionHandler]:
        """Get all actions available for a card type"""
        prefix = f"{card_type}:"
        return [h for k, h in self._handlers.items() if k.startswith(prefix)]

    async def execute_action(
        self,
        card_type: str,
        action_id: str,
        card_data: dict,
        params: dict | None = None,
    ) -> CardActionResult:
        """Execute a card action"""
        handler = self.get(card_type, action_id)
        if not handler:
            return CardActionResult(
                success=False,
                message=f"Unknown action: {action_id} for card type: {card_type}",
            )

        return await handler.execute(card_data, params)

    def to_frontend_format(self, card_type: str) -> list[dict]:
        """Get actions for a card type in frontend format"""
        actions = self.get_actions_for_card(card_type)
        return [
            {
                "actionId": a.action_id,
                "type": a.action_type.value,
                "label": a.label,
                "description": a.description,
                "requiresConfirmation": a.requires_confirmation,
                "confirmationMessage": a.confirmation_message if a.requires_confirmation else None,
            }
            for a in actions
        ]

    # ===== Default Handler Implementations =====

    async def _handle_diagnosis_confirm(self, card_data: dict, params: dict) -> CardActionResult:
        """Handle diagnosis confirmation"""
        diagnosis_id = card_data.get("diagnosis_id")
        return CardActionResult(
            success=True,
            message=f"诊断 {diagnosis_id} 已确认",
            data={"diagnosis_id": diagnosis_id, "status": "confirmed"},
        )

    async def _handle_diagnosis_reject(self, card_data: dict, params: dict) -> CardActionResult:
        """Handle diagnosis rejection"""
        diagnosis_id = card_data.get("diagnosis_id")
        reason = params.get("reason", "")
        return CardActionResult(
            success=True,
            message=f"诊断 {diagnosis_id} 已驳回",
            data={"diagnosis_id": diagnosis_id, "status": "rejected", "reason": reason},
        )

    async def _handle_generate_plan_from_diagnosis(
        self, card_data: dict, params: dict
    ) -> CardActionResult:
        """Handle generating plan from diagnosis"""
        diagnosis_id = card_data.get("diagnosis_id")
        return CardActionResult(
            success=True,
            message=f"正在基于诊断 {diagnosis_id} 生成处置方案...",
            redirect=f"generate_disposal_plan?diagnosis_id={diagnosis_id}",
        )

    async def _handle_ticket_approve(self, card_data: dict, params: dict) -> CardActionResult:
        """Handle ticket approval"""
        ticket_id = card_data.get("ticket_id")
        return CardActionResult(
            success=True,
            message=f"票据 {ticket_id} 已批准",
            data={"ticket_id": ticket_id, "status": "approved"},
            close_card=True,
        )

    async def _handle_ticket_modify(self, card_data: dict, params: dict) -> CardActionResult:
        """Handle ticket modification"""
        ticket_id = card_data.get("ticket_id")
        return CardActionResult(
            success=True,
            message="请在编辑器中修改票据内容",
            redirect=f"edit_ticket?ticket_id={ticket_id}",
        )

    async def _handle_ticket_reject(self, card_data: dict, params: dict) -> CardActionResult:
        """Handle ticket rejection"""
        ticket_id = card_data.get("ticket_id")
        return CardActionResult(
            success=True,
            message=f"票据 {ticket_id} 已驳回",
            data={"ticket_id": ticket_id, "status": "rejected"},
            close_card=True,
        )

    async def _handle_ticket_download(self, card_data: dict, params: dict) -> CardActionResult:
        """Handle ticket download"""
        ticket_id = card_data.get("ticket_id")
        return CardActionResult(
            success=True,
            message="正在生成票据PDF...",
            data={"download_url": f"/api/tickets/{ticket_id}/download"},
        )

    async def _handle_plan_execute(self, card_data: dict, params: dict) -> CardActionResult:
        """Handle plan execution"""
        plan_id = card_data.get("plan_id")
        return CardActionResult(
            success=True,
            message=f"开始执行方案 {plan_id}",
            data={"plan_id": plan_id, "status": "executing"},
            redirect=f"monitor_execution?plan_id={plan_id}",
        )

    async def _handle_plan_compare(self, card_data: dict, params: dict) -> CardActionResult:
        """Handle plan comparison"""
        plan_id = card_data.get("plan_id")
        return CardActionResult(
            success=True,
            redirect=f"compare_plans?plan_id={plan_id}",
        )

    async def _handle_plan_simulate(self, card_data: dict, params: dict) -> CardActionResult:
        """Handle plan simulation"""
        plan_id = card_data.get("plan_id")
        return CardActionResult(
            success=True,
            message=f"正在对方案 {plan_id} 进行仿真预演...",
            data={"plan_id": plan_id, "status": "simulating"},
        )

    async def _handle_plan_explain(self, card_data: dict, params: dict) -> CardActionResult:
        """Handle plan explanation"""
        plan_id = card_data.get("plan_id")
        return CardActionResult(
            success=True,
            message=f"正在解释方案 {plan_id} 的设计依据...",
            redirect=f"explain_plan?plan_id={plan_id}",
        )

    async def _handle_alert_acknowledge(self, card_data: dict, params: dict) -> CardActionResult:
        """Handle alert acknowledgement"""
        alarm_ids = card_data.get("alarm_ids", [])
        return CardActionResult(
            success=True,
            message=f"已确认 {len(alarm_ids)} 条告警",
            data={"alarm_ids": alarm_ids, "status": "acknowledged"},
            refresh_card=True,
        )

    async def _handle_alert_diagnose(self, card_data: dict, params: dict) -> CardActionResult:
        """Handle alert diagnosis"""
        alarm_id = card_data.get("alarm_id")
        return CardActionResult(
            success=True,
            message=f"正在诊断告警 {alarm_id}...",
            redirect=f"diagnose_alarm?alarm_id={alarm_id}",
        )

    async def _handle_alert_suppress(self, card_data: dict, params: dict) -> CardActionResult:
        """Handle alert suppression"""
        alarm_type = card_data.get("alarm_type")
        duration = params.get("duration", "1h")
        return CardActionResult(
            success=True,
            message=f"已抑制 {alarm_type} 类告警 {duration}",
            data={"alarm_type": alarm_type, "suppressed_until": duration},
        )

    async def _handle_table_export(self, card_data: dict, params: dict) -> CardActionResult:
        """Handle table export"""
        format = params.get("format", "xlsx")
        return CardActionResult(
            success=True,
            message=f"正在导出数据为 {format} 格式...",
            data={"format": format},
        )

    async def _handle_table_refresh(self, card_data: dict, params: dict) -> CardActionResult:
        """Handle table refresh"""
        return CardActionResult(
            success=True,
            message="数据已刷新",
            refresh_card=True,
        )

    async def _handle_recommendation_accept(
        self, card_data: dict, params: dict
    ) -> CardActionResult:
        """Handle recommendation acceptance"""
        card_data.get("recommendation_id")
        action = card_data.get("action")
        return CardActionResult(
            success=True,
            message="正在执行建议操作...",
            redirect=action,
            close_card=True,
        )

    async def _handle_recommendation_dismiss(
        self, card_data: dict, params: dict
    ) -> CardActionResult:
        """Handle recommendation dismissal"""
        return CardActionResult(
            success=True,
            message="已忽略此建议",
            close_card=True,
        )

    async def _handle_execution_pause(self, card_data: dict, params: dict) -> CardActionResult:
        """Handle execution pause"""
        execution_id = card_data.get("execution_id")
        return CardActionResult(
            success=True,
            message=f"执行 {execution_id} 已暂停",
            data={"execution_id": execution_id, "status": "paused"},
            refresh_card=True,
        )

    async def _handle_execution_resume(self, card_data: dict, params: dict) -> CardActionResult:
        """Handle execution resume"""
        execution_id = card_data.get("execution_id")
        return CardActionResult(
            success=True,
            message=f"执行 {execution_id} 已继续",
            data={"execution_id": execution_id, "status": "executing"},
            refresh_card=True,
        )

    async def _handle_execution_cancel(self, card_data: dict, params: dict) -> CardActionResult:
        """Handle execution cancellation"""
        execution_id = card_data.get("execution_id")
        return CardActionResult(
            success=True,
            message=f"执行 {execution_id} 已取消",
            data={"execution_id": execution_id, "status": "cancelled"},
            close_card=True,
        )

    async def _handle_execution_rollback(self, card_data: dict, params: dict) -> CardActionResult:
        """Handle execution rollback"""
        execution_id = card_data.get("execution_id")
        return CardActionResult(
            success=True,
            message=f"正在回滚执行 {execution_id}...",
            data={"execution_id": execution_id, "status": "rolling_back"},
            refresh_card=True,
        )


def get_card_action_registry() -> CardActionRegistry:
    """Get the singleton card action registry instance"""
    return CardActionRegistry()
