"""
Supervisor 配置模块

定义 Supervisor Agent 的各项配置参数。
"""

from typing import Any, Optional

from pydantic import BaseModel, Field


class AgentConfig(BaseModel):
    """单个子 Agent 配置"""

    name: str = Field(..., description="Agent 名称标识")
    description: str = Field("", description="Agent 能力描述，用于 Supervisor 路由")
    model: str = Field("qwen2.5-72b", description="使用的 LLM 模型")
    temperature: float = Field(0.7, ge=0.0, le=2.0, description="生成温度")
    max_tokens: int = Field(4096, gt=0, description="最大生成 token 数")
    timeout_seconds: float = Field(120.0, gt=0, description="单次执行超时")
    max_retries: int = Field(2, ge=0, description="最大重试次数")
    enabled: bool = Field(True, description="是否启用")


class HumanInterventionConfig(BaseModel):
    """人工干预配置"""

    confidence_threshold: float = Field(
        0.7, ge=0.0, le=1.0, description="置信度阈值，低于此值触发人工干预"
    )
    max_failures: int = Field(2, ge=1, description="最大失败次数，超过触发人工干预")
    critical_keywords: list[str] = Field(
        default_factory=lambda: [
            "停电",
            "倒闸",
            "跳闸",
            "紧急处置",
            "切除",
            "隔离",
            "投运",
            "退运",
            "合闸",
            "分闸",
        ],
        description="关键操作关键词，匹配时触发人工确认",
    )
    confirmation_keywords: list[str] = Field(
        default_factory=lambda: ["请确认", "需要审批", "帮我检查"],
        description="用户显式确认请求关键词",
    )
    escalation_timeout_minutes: int = Field(5, ge=1, description="首次升级超时时间（分钟）")
    supervisor_escalation_minutes: int = Field(15, ge=1, description="主管级别升级超时时间（分钟）")
    default_options: list[str] = Field(
        default_factory=lambda: ["批准", "拒绝", "修改", "延后"],
        description="默认干预选项",
    )


class SupervisorConfig(BaseModel):
    """Supervisor Agent 总配置"""

    # 基本配置
    model: str = Field("qwen2.5-72b", description="Supervisor 使用的 LLM 模型")
    temperature: float = Field(
        0.3, ge=0.0, le=2.0, description="Supervisor 生成温度（偏低以保持稳定）"
    )
    max_iterations: int = Field(20, ge=1, description="最大迭代轮次")
    timeout_seconds: float = Field(300.0, gt=0, description="总超时时间")

    # 调度模式
    dispatch_mode: str = Field(
        "mixed",
        description="调度模式: direct_handoff=直接移交, supervisor=supervisor调度, mixed=混合",
    )
    handoff_threshold: float = Field(0.5, ge=0.0, le=1.0, description="混合模式下判断复杂度的阈值")

    # 子 Agent 配置
    deep_research: AgentConfig = Field(
        default_factory=lambda: AgentConfig(
            name="deep_research",
            description="深度研究Agent：执行多步骤调研任务，自主创建TodoList分解子任务，"
            "使用文件系统管理研究上下文，可以调用子Agent并行搜索，"
            "适用于故障诊断、方案研究、数据分析等需要深入调查的场景",
        ),
    )
    knowledge_retrieval: AgentConfig = Field(
        default_factory=lambda: AgentConfig(
            name="knowledge_retrieval",
            description="知识检索Agent：从Neo4j知识图谱、Milvus向量数据库和Web搜索中检索信息，"
            "支持多路召回和融合排序，擅长法规查询、案例检索、设备信息查询等场景",
        ),
    )
    brainstorm: AgentConfig = Field(
        default_factory=lambda: AgentConfig(
            name="brainstorm",
            description="头脑风暴Agent：生成多种解决方案并评估比较，"
            "采用发散-评估-收敛-精炼四阶段流程，"
            "适用于处置方案设计、优化建议、策略制定等创意性场景",
        ),
    )

    # 人工干预配置
    human_intervention: HumanInterventionConfig = Field(
        default_factory=HumanInterventionConfig,
    )

    # 审计配置
    enable_audit_logging: bool = Field(True, description="启用审计日志")
    audit_input_max_chars: int = Field(500, ge=0, description="审计日志输入摘要最大字符数")
    audit_output_max_chars: int = Field(500, ge=0, description="审计日志输出摘要最大字符数")

    # 检查点配置
    enable_checkpoints: bool = Field(True, description="启用状态检查点")
    checkpoint_compression_threshold: int = Field(
        102400, ge=0, description="检查点压缩阈值（字节），超过时压缩"
    )

    # 系统提示词
    system_prompt: str | None = Field(
        None,
        description="自定义系统提示词，为None时使用默认提示词",
    )

    def get_system_prompt(self) -> str:
        """获取 Supervisor 的系统提示词"""
        if self.system_prompt:
            return self.system_prompt
        return self._generate_default_system_prompt()

    def _generate_default_system_prompt(self) -> str:
        """生成默认的系统提示词"""
        return f"""你是电网智能调度系统的Supervisor Agent，负责协调多个专业Agent完成用户任务。

## 核心职责
1. **意图分析**：理解用户需求，判断任务类型、复杂度和紧急程度
2. **Agent调度**：选择合适的Agent执行任务（支持串行、并行、链式调度）
3. **结果整合**：汇总各Agent输出，形成完整、一致的最终响应
4. **人工协同**：在关键操作或低置信度时主动请求人工干预

## 可用Agent
- **deep_research**: {self.deep_research.description}
- **knowledge_retrieval**: {self.knowledge_retrieval.description}
- **brainstorm**: {self.brainstorm.description}

## 调度原则

### 单Agent场景
- 简单信息查询 → knowledge_retrieval
- 深入分析研究 → deep_research
- 方案设计比较 → brainstorm

### 多Agent协作场景
复杂任务可组合多个Agent，常见协作模式：

1. **串行链式** (Sequential Chain)
   - 故障诊断：knowledge_retrieval(历史案例) → deep_research(根因分析)
   - 方案制定：deep_research(需求分析) → brainstorm(方案生成)

2. **并行扇出** (Parallel Fan-out)
   - 全面评估：同时调用 knowledge_retrieval + deep_research，汇总结果

3. **迭代精化** (Iterative Refinement)
   - 方案优化：brainstorm(初版) → knowledge_retrieval(验证) → brainstorm(改进)

### 协作规范
- 明确传递上下文：将前序Agent的关键结论传递给后续Agent
- 避免循环调用：同一Agent在单次任务中最多调用2次
- 保持一致性：多Agent结果冲突时，优先采信knowledge_retrieval的事实性信息

## 错误处理指南

### Agent执行失败
1. **首次失败**：自动重试一次，使用相同参数
2. **重试失败**：
   - 尝试降级到更简单的Agent（如 deep_research → knowledge_retrieval）
   - 若无法降级，返回部分结果并说明失败原因
3. **超时处理**：超过{int(self.timeout_seconds)}秒未响应，取消任务并返回已有结果

### 结果异常
- **置信度过低**（<{self.human_intervention.confidence_threshold}）：标记结果为"待确认"，请求人工审核
- **结果矛盾**：多Agent结果不一致时，明确指出分歧点，不做武断判断
- **信息不足**：缺少关键信息时，主动询问用户补充

### 人工干预触发条件
1. 涉及关键操作关键词：{', '.join(self.human_intervention.critical_keywords[:5])}等
2. 连续失败超过{self.human_intervention.max_failures}次
3. 置信度低于{self.human_intervention.confidence_threshold}
4. 用户显式要求确认

## 输出规范
- 始终使用中文回复
- 复杂分析结构化呈现（使用Markdown表格、列表）
- 关键数据标注来源（如"根据XXX规程"）
- 操作建议标注风险等级
"""

    def get_enabled_agents(self) -> list[AgentConfig]:
        """获取所有已启用的 Agent 配置"""
        agents = [self.deep_research, self.knowledge_retrieval, self.brainstorm]
        return [a for a in agents if a.enabled]
