// ============================================
// TicketManager - ISDP Ticket Generation System
// ============================================
// Sci-Fi Style Work Ticket Management Interface
// Electric Control Room v3.0 Design System
// Platform Color: #a78bfa (ISDP Purple)
// ============================================

import { useState, useMemo, useCallback } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  FileText,
  Plus,
  Search,
  Filter,
  Download,
  Edit3,
  CheckCircle,
  XCircle,
  AlertTriangle,
  Clock,
  FileCheck,
  FilePlus,
  Copy,
  Printer,
  Send,
  RefreshCw,
  Sparkles,
  User,
  Wrench,
  Shield,
  Tag,
  Zap,
} from "lucide-react";
import { PageHeader } from "../../components/ui/PageHeader";
import { AnimatedGrid } from "../../components/effects";
import { useMobile } from "../../hooks/useMobile";
import { containerVariants, itemVariants } from "../../components/ui/AnimatedMetrics";
import { TicketStatusBadge, ValidationStatusBadge } from "../../components/ui/StatusBadges";
import {
  TicketCard,
  TemplateCard,
  StatusFlowTimeline,
  FieldEditForm,
  TemplateEditor,
  TicketTypeBadge,
  ticketTypeConfig,
} from "../../components/ticket-manager";
import type {
  TicketType,
  TicketStatus,
  ValidationStatus,
  TicketTemplate,
  Ticket,
  ValidationRule,
  TemplateField,
} from "../../components/ticket-manager";

// ============================================
// PDF Export Utility
// ============================================

function generateTicketPDF(ticket: Ticket, template: TicketTemplate | undefined): void {
  const typeLabels: Record<TicketType, string> = {
    work_ticket: "工作票",
    switching_order: "倒闸操作票",
    operation_ticket: "操作票",
  };

  const statusLabels: Record<TicketStatus, string> = {
    draft: "草稿",
    pending: "待审批",
    approved: "已批准",
    rejected: "已驳回",
    completed: "已完成",
    cancelled: "已取消",
  };

  const fieldLabels: Record<string, string> = template
    ? Object.fromEntries(template.fields.map((f) => [f.name, f.label]))
    : {};

  const htmlContent = `
    <!DOCTYPE html>
    <html>
    <head>
      <meta charset="UTF-8">
      <title>${ticket.ticketNumber} - ${ticket.title}</title>
      <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: "SimSun", "宋体", serif; font-size: 12pt; line-height: 1.6; padding: 20mm; color: #000; }
        .header { text-align: center; margin-bottom: 20px; padding-bottom: 10px; border-bottom: 2px solid #000; }
        .title { font-size: 18pt; font-weight: bold; margin-bottom: 10px; }
        .ticket-number { font-size: 14pt; color: #333; }
        .section { margin-bottom: 15px; }
        .section-title { font-weight: bold; font-size: 11pt; background-color: #f0f0f0; padding: 5px 10px; margin-bottom: 8px; border-left: 3px solid #333; }
        .info-row { display: flex; margin-bottom: 8px; padding: 5px 10px; }
        .info-label { width: 120px; font-weight: bold; flex-shrink: 0; }
        .info-value { flex: 1; border-bottom: 1px solid #ccc; padding-left: 10px; }
        .content-box { border: 1px solid #ccc; padding: 10px; margin: 5px 10px; min-height: 60px; white-space: pre-wrap; }
        .footer { margin-top: 30px; padding-top: 15px; border-top: 1px solid #ccc; }
        .signature-row { display: flex; justify-content: space-between; margin-top: 20px; }
        .signature-box { width: 30%; text-align: center; }
        .signature-line { border-bottom: 1px solid #000; height: 40px; margin-bottom: 5px; }
        .status-badge { display: inline-block; padding: 2px 8px; background-color: #e0e0e0; border-radius: 3px; font-size: 10pt; }
        .validation-box { background-color: #fff3cd; border: 1px solid #ffc107; padding: 10px; margin: 10px; border-radius: 4px; }
        .validation-error { background-color: #f8d7da; border-color: #f5c6cb; }
        @media print { body { padding: 10mm; } .no-print { display: none; } }
      </style>
    </head>
    <body>
      <div class="header">
        <div class="title">${typeLabels[ticket.type]}</div>
        <div class="ticket-number">票据编号: ${ticket.ticketNumber}</div>
      </div>
      <div class="section">
        <div class="section-title">基本信息</div>
        <div class="info-row"><span class="info-label">票据标题:</span><span class="info-value">${ticket.title}</span></div>
        <div class="info-row"><span class="info-label">当前状态:</span><span class="info-value"><span class="status-badge">${statusLabels[ticket.status]}</span></span></div>
        <div class="info-row"><span class="info-label">创建人:</span><span class="info-value">${ticket.createdBy}</span></div>
        <div class="info-row"><span class="info-label">创建时间:</span><span class="info-value">${new Date(ticket.createdAt).toLocaleString("zh-CN")}</span></div>
        ${ticket.approvedBy ? `<div class="info-row"><span class="info-label">审批人:</span><span class="info-value">${ticket.approvedBy}</span></div>` : ""}
      </div>
      <div class="section">
        <div class="section-title">票据内容</div>
        ${Object.entries(ticket.data).map(([key, value]) => `<div class="info-row"><span class="info-label">${fieldLabels[key] || key}:</span><span class="info-value">${String(value)}</span></div>`).join("")}
        ${Object.keys(ticket.data).length === 0 ? `<div class="content-box" style="color: #999;">暂无内容</div>` : ""}
      </div>
      ${ticket.validationErrors.length > 0 ? `<div class="section"><div class="section-title">校验错误</div><div class="validation-box validation-error">${ticket.validationErrors.map((e) => `<div>• ${e}</div>`).join("")}</div></div>` : ""}
      ${ticket.validationWarnings.length > 0 ? `<div class="section"><div class="section-title">校验警告</div><div class="validation-box">${ticket.validationWarnings.map((w) => `<div>• ${w}</div>`).join("")}</div></div>` : ""}
      <div class="footer">
        <div class="signature-row">
          <div class="signature-box"><div class="signature-line"></div><div>工作负责人签字</div></div>
          <div class="signature-box"><div class="signature-line"></div><div>值班负责人签字</div></div>
          <div class="signature-box"><div class="signature-line"></div><div>审批人签字</div></div>
        </div>
        <div style="text-align: right; margin-top: 20px; font-size: 10pt; color: #666;">打印时间: ${new Date().toLocaleString("zh-CN")}</div>
      </div>
    </body>
    </html>
  `;

  const printWindow = window.open("", "_blank");
  if (printWindow) {
    printWindow.document.write(htmlContent);
    printWindow.document.close();
    printWindow.focus();
    setTimeout(() => printWindow.print(), 250);
  }
}

// ============================================
// Mock Data
// ============================================

const mockTemplates: TicketTemplate[] = [
  {
    type: "work_ticket",
    name: "第一种工作票",
    icon: Wrench,
    description: "适用于高压设备上工作需要全部停电或部分停电的情况",
    color: ticketTypeConfig.work_ticket.color.replace("text-", "#").replace("-400", ""),
    fields: [
      { name: "workLocation", label: "工作地点", type: "text", required: true },
      { name: "workContent", label: "工作内容", type: "textarea", required: true },
      { name: "safetyMeasures", label: "安全措施", type: "textarea", required: true },
      { name: "workLeader", label: "工作负责人", type: "text", required: true },
      { name: "workMembers", label: "工作班成员", type: "textarea", required: true },
      { name: "plannedStartTime", label: "计划开始时间", type: "date", required: true },
      { name: "plannedEndTime", label: "计划结束时间", type: "date", required: true },
    ],
  },
  {
    type: "switching_order",
    name: "倒闸操作票",
    icon: Zap,
    description: "适用于电气设备的倒闸操作",
    color: "#22d3ee",
    fields: [
      { name: "taskNumber", label: "操作任务号", type: "text", required: true },
      { name: "operationContent", label: "操作任务", type: "textarea", required: true },
      { name: "operationSteps", label: "操作项目", type: "textarea", required: true },
      { name: "operator", label: "操作人", type: "text", required: true },
      { name: "guardian", label: "监护人", type: "text", required: true },
      { name: "commander", label: "发令人", type: "text", required: true },
    ],
  },
  {
    type: "operation_ticket",
    name: "操作票",
    icon: FileText,
    description: "适用于一般性电气操作",
    color: "#fbbf24",
    fields: [
      { name: "equipment", label: "设备名称", type: "text", required: true },
      { name: "operationType", label: "操作类型", type: "select", required: true, options: ["合闸", "分闸", "投入", "退出"] },
      { name: "operationReason", label: "操作原因", type: "textarea", required: true },
      { name: "expectedResult", label: "预期结果", type: "textarea", required: true },
    ],
  },
];

function generateMockTickets(): Ticket[] {
  return [
    {
      id: "TK-001",
      type: "work_ticket",
      title: "220kV变电站主变检修",
      ticketNumber: "GZP-2024-0128",
      status: "approved",
      validationStatus: "valid",
      createdAt: "2024-01-28T09:00:00Z",
      updatedAt: "2024-01-28T14:30:00Z",
      createdBy: "张工",
      approvedBy: "李主任",
      data: {
        workLocation: "220kV城南变电站",
        workContent: "主变T1年度检修，包括油化验、绝缘测试、外观检查",
        safetyMeasures: "断开220kV侧断路器，验电确认无电，装设接地线",
        workLeader: "王强",
        workMembers: "李明、赵华、刘洋",
      },
      validationErrors: [],
      validationWarnings: [],
    },
    {
      id: "TK-002",
      type: "switching_order",
      title: "110kV线路切换操作",
      ticketNumber: "DZP-2024-0256",
      status: "pending",
      validationStatus: "warning",
      createdAt: "2024-01-28T10:30:00Z",
      updatedAt: "2024-01-28T10:30:00Z",
      createdBy: "陈工",
      data: {
        taskNumber: "OT-2024-0128-001",
        operationContent: "110kV城东线由I母切换至II母运行",
        operationSteps: "1. 合上110kV城东线II母侧隔离开关\n2. 分开110kV城东线I母侧隔离开关",
        operator: "孙伟",
        guardian: "周明",
        commander: "调度员张华",
      },
      validationErrors: [],
      validationWarnings: ["操作时间临近高峰时段，建议提前确认负荷情况"],
    },
    {
      id: "TK-003",
      type: "work_ticket",
      title: "35kV开关柜维护",
      ticketNumber: "GZP-2024-0129",
      status: "draft",
      validationStatus: "invalid",
      createdAt: "2024-01-28T11:00:00Z",
      updatedAt: "2024-01-28T11:00:00Z",
      createdBy: "吴工",
      data: { workLocation: "35kV配电室", workContent: "35kV开关柜例行维护" },
      validationErrors: ["缺少安全措施说明", "未指定工作负责人", "未填写工作班成员"],
      validationWarnings: [],
    },
    {
      id: "TK-004",
      type: "operation_ticket",
      title: "电容器组投切操作",
      ticketNumber: "CZP-2024-0089",
      status: "completed",
      validationStatus: "valid",
      createdAt: "2024-01-27T16:00:00Z",
      updatedAt: "2024-01-27T17:30:00Z",
      createdBy: "郑工",
      approvedBy: "王主任",
      data: {
        equipment: "10kV并联电容器组C1",
        operationType: "投入",
        operationReason: "补偿无功，提高功率因数",
        expectedResult: "功率因数提升至0.95以上",
      },
      validationErrors: [],
      validationWarnings: [],
    },
    {
      id: "TK-005",
      type: "switching_order",
      title: "母线倒闸操作",
      ticketNumber: "DZP-2024-0257",
      status: "rejected",
      validationStatus: "invalid",
      createdAt: "2024-01-28T08:00:00Z",
      updatedAt: "2024-01-28T09:00:00Z",
      createdBy: "马工",
      data: {
        taskNumber: "OT-2024-0128-002",
        operationContent: "220kV I母停电检修前倒闸操作",
        operationSteps: "操作步骤待完善",
      },
      validationErrors: ["操作步骤不完整", "未指定操作人和监护人"],
      validationWarnings: ["该操作涉及重要设备，请确认已通知相关部门"],
    },
  ];
}

function generateMockValidationRules(): ValidationRule[] {
  return [
    { id: "VR-001", name: "必填字段检查", description: "检查所有必填字段是否已填写", category: "完整性", enabled: true, severity: "error" },
    { id: "VR-002", name: "安全措施校验", description: "检查安全措施是否符合规范要求", category: "安全性", enabled: true, severity: "error" },
    { id: "VR-003", name: "人员资质检查", description: "检查工作人员是否具备相应资质", category: "合规性", enabled: true, severity: "error" },
    { id: "VR-004", name: "时间冲突检查", description: "检查是否与其他工作票时间冲突", category: "调度", enabled: true, severity: "warning" },
    { id: "VR-005", name: "设备状态检查", description: "检查涉及设备的当前运行状态", category: "设备", enabled: true, severity: "warning" },
    { id: "VR-006", name: "操作顺序校验", description: "检查倒闸操作顺序是否正确", category: "操作", enabled: true, severity: "error" },
  ];
}

// ============================================
// Main Component
// ============================================

function TicketManager(): JSX.Element {
  const isMobile = useMobile();

  // State
  const [tickets, setTickets] = useState<Ticket[]>(generateMockTickets);
  const [templates, setTemplates] = useState<TicketTemplate[]>(mockTemplates);
  const [validationRules, setValidationRules] = useState<ValidationRule[]>(generateMockValidationRules);
  const [activeTab, setActiveTab] = useState<"tickets" | "templates" | "rules">("tickets");
  const [searchQuery, setSearchQuery] = useState("");
  const [searchFocused, setSearchFocused] = useState(false);
  const [statusFilter, setStatusFilter] = useState<TicketStatus | "all">("all");
  const [typeFilter, setTypeFilter] = useState<TicketType | "all">("all");
  const [selectedTicket, setSelectedTicket] = useState<Ticket | null>(null);
  const [selectedTemplate, setSelectedTemplate] = useState<TicketTemplate | null>(null);
  const [isCreating, setIsCreating] = useState(false);
  const [isGenerating, setIsGenerating] = useState(false);
  const [isEditingTicket, setIsEditingTicket] = useState(false);
  const [isEditingTemplate, setIsEditingTemplate] = useState(false);
  const [editingTemplateData, setEditingTemplateData] = useState<TicketTemplate | null>(null);

  // Computed values
  const filteredTickets = useMemo(() => {
    return tickets.filter((ticket) => {
      const matchesSearch = ticket.title.toLowerCase().includes(searchQuery.toLowerCase()) ||
        ticket.ticketNumber.toLowerCase().includes(searchQuery.toLowerCase());
      const matchesStatus = statusFilter === "all" || ticket.status === statusFilter;
      const matchesType = typeFilter === "all" || ticket.type === typeFilter;
      return matchesSearch && matchesStatus && matchesType;
    });
  }, [tickets, searchQuery, statusFilter, typeFilter]);

  const summary = useMemo(() => ({
    total: tickets.length,
    draft: tickets.filter((t) => t.status === "draft").length,
    pending: tickets.filter((t) => t.status === "pending").length,
    approved: tickets.filter((t) => t.status === "approved").length,
    invalid: tickets.filter((t) => t.validationStatus === "invalid").length,
  }), [tickets]);

  // Handlers
  const handleValidate = useCallback((ticket: Ticket) => {
    const errors: string[] = [];
    const warnings: string[] = [];
    const template = templates.find((t) => t.type === ticket.type);

    if (template) {
      template.fields.forEach((field) => {
        if (field.required && !ticket.data[field.name]) {
          errors.push(`缺少必填字段: ${field.label}`);
        }
      });
    }

    if (ticket.type === "switching_order" && ticket.data.operationSteps) {
      const steps = String(ticket.data.operationSteps).split("\n").filter(Boolean);
      if (steps.length < 2) {
        warnings.push("操作步骤较少，请确认是否完整");
      }
    }

    const validationStatus: ValidationStatus = errors.length > 0 ? "invalid" : warnings.length > 0 ? "warning" : "valid";

    setTickets((prev) =>
      prev.map((t) =>
        t.id === ticket.id ? { ...t, validationStatus, validationErrors: errors, validationWarnings: warnings } : t
      )
    );
    setSelectedTicket((prev) =>
      prev?.id === ticket.id ? { ...prev, validationStatus, validationErrors: errors, validationWarnings: warnings } : prev
    );
  }, [templates]);

  const handleAIGenerate = useCallback(() => {
    if (!selectedTemplate) return;

    setIsGenerating(true);
    setTimeout(() => {
      const newTicket: Ticket = {
        id: `TK-${Date.now()}`,
        type: selectedTemplate.type,
        title: `AI生成-${selectedTemplate.name}`,
        ticketNumber: `AI-${new Date().getFullYear()}-${String(Math.floor(Math.random() * 10000)).padStart(4, "0")}`,
        status: "draft",
        validationStatus: "unchecked",
        createdAt: new Date().toISOString(),
        updatedAt: new Date().toISOString(),
        createdBy: "AI助手",
        data: Object.fromEntries(selectedTemplate.fields.map((f) => [f.name, f.defaultValue || `[AI生成的${f.label}]`])),
        validationErrors: [],
        validationWarnings: [],
      };

      setTickets((prev) => [newTicket, ...prev]);
      setSelectedTicket(newTicket);
      setIsCreating(false);
      setSelectedTemplate(null);
      setIsGenerating(false);
    }, 2000);
  }, [selectedTemplate]);

  const handleSaveTicketData = useCallback((ticketId: string, data: Record<string, unknown>) => {
    setTickets((prev) =>
      prev.map((t) =>
        t.id === ticketId ? { ...t, data, updatedAt: new Date().toISOString() } : t
      )
    );
    setSelectedTicket((prev) =>
      prev?.id === ticketId ? { ...prev, data, updatedAt: new Date().toISOString() } : prev
    );
    setIsEditingTicket(false);
  }, []);

  const handleSaveTemplate = useCallback((templateData: Partial<TicketTemplate>) => {
    if (editingTemplateData) {
      setTemplates((prev) =>
        prev.map((t) => (t.type === editingTemplateData.type ? { ...t, ...templateData } : t))
      );
    }
    setIsEditingTemplate(false);
    setEditingTemplateData(null);
  }, [editingTemplateData]);

  const statsCards = [
    { label: "总票据", value: summary.total, icon: FileText, color: "text-purple-400" },
    { label: "草稿", value: summary.draft, icon: Edit3, color: "text-gray-400" },
    { label: "待审批", value: summary.pending, icon: Clock, color: "text-yellow-400" },
    { label: "已批准", value: summary.approved, icon: CheckCircle, color: "text-green-400" },
  ];

  return (
    <div className="min-h-screen bg-grid-dark relative overflow-hidden">
      <AnimatedGrid color="rgba(167, 139, 250, 0.03)" />

      <div className={`relative z-10 ${isMobile ? "px-4 py-4" : "px-6 py-6"} space-y-6`}>
        <PageHeader
          title="票据管理"
          subtitle="工作票、倒闸票、操作票智能生成与管理"
          platform="isdp"
          actions={
            <motion.button
              whileHover={{ scale: 1.02, boxShadow: "0 0 25px rgba(167, 139, 250, 0.4)" }}
              whileTap={{ scale: 0.98 }}
              onClick={() => setIsCreating(true)}
              className="btn-primary flex items-center gap-2 bg-purple-500/20 border-purple-500/40 text-purple-400 hover:bg-purple-500/30"
            >
              <Plus className="w-4 h-4" />
              新建票据
            </motion.button>
          }
        />

        {/* Stats Cards */}
        <motion.div
          className="grid grid-cols-2 md:grid-cols-4 gap-4"
          variants={containerVariants}
          initial="hidden"
          animate="visible"
        >
          {statsCards.map((stat, index) => (
            <motion.div
              key={stat.label}
              variants={itemVariants}
              className="relative overflow-hidden rounded-xl bg-grid-surface/50 border border-grid-border/40 p-4 backdrop-blur-sm hover:border-purple-500/30 transition-all"
            >
              <div className="flex items-center gap-3">
                <stat.icon className={`w-5 h-5 ${stat.color}`} />
                <motion.span
                  className={`text-2xl font-display font-bold ${stat.color}`}
                  initial={{ opacity: 0, scale: 0 }}
                  animate={{ opacity: 1, scale: 1 }}
                  transition={{ delay: index * 0.1 + 0.3 }}
                >
                  {stat.value}
                </motion.span>
              </div>
              <div className="text-xs text-grid-muted mt-2">{stat.label}</div>
            </motion.div>
          ))}
        </motion.div>

        {/* Tab Navigation */}
        <motion.div
          className="flex items-center gap-2 p-1 bg-grid-surface/50 rounded-xl border border-grid-border/40 backdrop-blur-sm"
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.2 }}
        >
          {[
            { id: "tickets", label: "票据列表", icon: FileText },
            { id: "templates", label: "票据模板", icon: FilePlus },
            { id: "rules", label: "校验规则", icon: Shield },
          ].map((tab) => (
            <motion.button
              key={tab.id}
              whileHover={{ scale: 1.02 }}
              whileTap={{ scale: 0.98 }}
              onClick={() => setActiveTab(tab.id as typeof activeTab)}
              className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-all ${
                activeTab === tab.id
                  ? "bg-purple-500/20 text-purple-400 border border-purple-500/30 shadow-[0_0_15px_rgba(167,139,250,0.2)]"
                  : "text-grid-muted hover:text-grid-text hover:bg-grid-panel/50"
              }`}
            >
              <tab.icon className="w-4 h-4" />
              {tab.label}
            </motion.button>
          ))}
        </motion.div>

        {/* Main Content */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Left Panel - List */}
          <div className="lg:col-span-2 space-y-4">
            <AnimatePresence mode="wait">
              {activeTab === "tickets" && (
                <motion.div key="tickets" initial={{ opacity: 0, x: -20 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: 20 }} className="space-y-4">
                  {/* Search & Filters */}
                  <div className="flex items-center gap-3">
                    <motion.div
                      className={`relative flex-1 transition-all ${searchFocused ? "ring-2 ring-purple-500/50 rounded-lg" : ""}`}
                      animate={searchFocused ? { boxShadow: "0 0 20px rgba(167, 139, 250, 0.3)" } : { boxShadow: "none" }}
                    >
                      <Search className={`absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 transition-colors ${searchFocused ? "text-purple-400" : "text-grid-muted"}`} />
                      <input
                        type="text"
                        placeholder="搜索票据标题或编号..."
                        value={searchQuery}
                        onChange={(e) => setSearchQuery(e.target.value)}
                        onFocus={() => setSearchFocused(true)}
                        onBlur={() => setSearchFocused(false)}
                        className="input pl-10 focus:border-purple-500/50"
                      />
                    </motion.div>
                    <div className="flex items-center gap-2">
                      <Filter className="w-4 h-4 text-grid-muted" />
                      <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value as TicketStatus | "all")} className="input-sm bg-grid-surface border-grid-border/50 focus:border-purple-500/50">
                        <option value="all">全部状态</option>
                        <option value="draft">草稿</option>
                        <option value="pending">待审批</option>
                        <option value="approved">已批准</option>
                        <option value="rejected">已驳回</option>
                        <option value="completed">已完成</option>
                      </select>
                      <select value={typeFilter} onChange={(e) => setTypeFilter(e.target.value as TicketType | "all")} className="input-sm bg-grid-surface border-grid-border/50 focus:border-purple-500/50">
                        <option value="all">全部类型</option>
                        <option value="work_ticket">工作票</option>
                        <option value="switching_order">倒闸票</option>
                        <option value="operation_ticket">操作票</option>
                      </select>
                    </div>
                  </div>

                  {/* Tickets Grid */}
                  <motion.div className="grid grid-cols-1 md:grid-cols-2 gap-4" variants={containerVariants} initial="hidden" animate="visible">
                    {filteredTickets.map((ticket) => (
                      <motion.div key={ticket.id} variants={itemVariants}>
                        <TicketCard
                          ticket={ticket}
                          onView={() => setSelectedTicket(ticket)}
                          onEdit={() => { setSelectedTicket(ticket); setIsEditingTicket(true); }}
                          isSelected={selectedTicket?.id === ticket.id}
                        />
                      </motion.div>
                    ))}
                  </motion.div>

                  {filteredTickets.length === 0 && (
                    <motion.div className="panel p-12 text-center" initial={{ opacity: 0, scale: 0.9 }} animate={{ opacity: 1, scale: 1 }}>
                      <FileText className="w-12 h-12 text-grid-dim mx-auto mb-4" />
                      <p className="text-grid-muted">没有找到匹配的票据</p>
                    </motion.div>
                  )}
                </motion.div>
              )}

              {activeTab === "templates" && (
                <motion.div key="templates" initial={{ opacity: 0, x: -20 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: 20 }} className="space-y-4">
                  <div className="flex items-center justify-between">
                    <h3 className="text-sm font-semibold text-grid-text">可用模板</h3>
                    <motion.button
                      whileHover={{ scale: 1.05 }}
                      whileTap={{ scale: 0.95 }}
                      onClick={() => { setEditingTemplateData(null); setIsEditingTemplate(true); }}
                      className="btn-sm btn-primary flex items-center gap-1 bg-purple-500/20 border-purple-500/40 text-purple-400"
                    >
                      <Plus className="w-3 h-3" />
                      新建模板
                    </motion.button>
                  </div>
                  <motion.div className="grid gap-4" variants={containerVariants} initial="hidden" animate="visible">
                    {templates.map((template) => (
                      <motion.div key={template.type} className="relative group" variants={itemVariants}>
                        <TemplateCard template={template} onSelect={() => { setSelectedTemplate(template); setIsCreating(true); }} />
                        <motion.button
                          whileHover={{ scale: 1.1 }}
                          whileTap={{ scale: 0.9 }}
                          onClick={(e) => { e.stopPropagation(); setEditingTemplateData(template); setIsEditingTemplate(true); }}
                          className="absolute top-3 right-10 p-1.5 rounded-lg bg-grid-surface/80 border border-grid-border/40 text-grid-muted hover:text-purple-400 hover:border-purple-500/40 opacity-0 group-hover:opacity-100 transition-all"
                          title="编辑模板"
                        >
                          <Edit3 className="w-3 h-3" />
                        </motion.button>
                      </motion.div>
                    ))}
                  </motion.div>
                </motion.div>
              )}

              {activeTab === "rules" && (
                <motion.div key="rules" initial={{ opacity: 0, x: -20 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: 20 }} className="panel p-5">
                  <h3 className="text-sm font-semibold text-grid-text mb-4 flex items-center gap-2">
                    <Shield className="w-4 h-4 text-purple-400" />
                    票据校验规则
                  </h3>
                  <motion.div className="space-y-3" variants={containerVariants} initial="hidden" animate="visible">
                    {validationRules.map((rule) => (
                      <motion.div
                        key={rule.id}
                        variants={itemVariants}
                        className={`p-4 rounded-xl border transition-all ${rule.enabled ? "bg-grid-surface/50 border-grid-border/40 hover:border-purple-500/30" : "bg-grid-surface/20 border-grid-border/20 opacity-60"}`}
                      >
                        <div className="flex items-center justify-between">
                          <div className="flex items-center gap-3">
                            <motion.div
                              className={`w-2 h-2 rounded-full ${rule.enabled ? (rule.severity === "error" ? "bg-red-400" : "bg-yellow-400") : "bg-grid-muted"}`}
                              animate={rule.enabled ? { scale: [1, 1.2, 1] } : undefined}
                              transition={{ duration: 2, repeat: Infinity }}
                            />
                            <span className="text-sm font-medium text-grid-text">{rule.name}</span>
                            <span className={`px-2 py-0.5 text-xs rounded ${rule.severity === "error" ? "bg-red-500/20 text-red-400" : "bg-yellow-500/20 text-yellow-400"}`}>
                              {rule.severity === "error" ? "错误" : "警告"}
                            </span>
                            <span className="px-2 py-0.5 text-xs rounded bg-grid-border/30 text-grid-muted">{rule.category}</span>
                          </div>
                          <label className="relative inline-flex items-center cursor-pointer">
                            <input
                              type="checkbox"
                              checked={rule.enabled}
                              onChange={() => setValidationRules((rules) => rules.map((r) => (r.id === rule.id ? { ...r, enabled: !r.enabled } : r)))}
                              className="sr-only peer"
                            />
                            <div className="w-9 h-5 bg-grid-border/50 peer-focus:outline-none rounded-full peer peer-checked:after:translate-x-full rtl:peer-checked:after:-translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:start-[2px] after:bg-white after:rounded-full after:h-4 after:w-4 after:transition-all peer-checked:bg-purple-500"></div>
                          </label>
                        </div>
                        <p className="text-xs text-grid-muted mt-2 ml-5">{rule.description}</p>
                      </motion.div>
                    ))}
                  </motion.div>
                </motion.div>
              )}
            </AnimatePresence>
          </div>

          {/* Right Panel - Detail */}
          <div className="space-y-4">
            {/* Selected Ticket Detail */}
            <AnimatePresence>
              {selectedTicket && (
                <motion.div
                  initial={{ opacity: 0, x: 20 }}
                  animate={{ opacity: 1, x: 0 }}
                  exit={{ opacity: 0, x: 20 }}
                  className="panel p-5 border-l-2 border-l-purple-500"
                  style={{ boxShadow: "0 0 30px rgba(167, 139, 250, 0.1)" }}
                >
                  <div className="flex items-center justify-between mb-4">
                    <h3 className="text-sm font-semibold text-grid-text">{isEditingTicket ? "编辑票据" : "票据详情"}</h3>
                    <motion.button whileHover={{ scale: 1.1 }} whileTap={{ scale: 0.9 }} onClick={() => { setSelectedTicket(null); setIsEditingTicket(false); }} className="text-xs text-grid-muted hover:text-grid-text">
                      关闭
                    </motion.button>
                  </div>

                  {isEditingTicket ? (
                    <FieldEditForm
                      ticket={selectedTicket}
                      template={templates.find((t) => t.type === selectedTicket.type) || templates[0]}
                      onSave={(data) => handleSaveTicketData(selectedTicket.id, data)}
                      onCancel={() => setIsEditingTicket(false)}
                    />
                  ) : (
                    <div className="space-y-4">
                      <StatusFlowTimeline currentStatus={selectedTicket.status} />
                      <div className="flex items-center gap-2 flex-wrap">
                        <TicketTypeBadge type={selectedTicket.type} />
                        <TicketStatusBadge status={selectedTicket.status} animated={selectedTicket.status === "pending"} />
                        <ValidationStatusBadge status={selectedTicket.validationStatus} />
                      </div>
                      <div><div className="text-xs text-grid-muted mb-1">票据编号</div><div className="text-sm font-mono text-grid-text">{selectedTicket.ticketNumber}</div></div>
                      <div><div className="text-xs text-grid-muted mb-1">标题</div><div className="text-sm text-grid-text">{selectedTicket.title}</div></div>
                      <div className="grid grid-cols-2 gap-4">
                        <div><div className="text-xs text-grid-muted mb-1">创建人</div><div className="text-sm text-grid-text flex items-center gap-1"><User className="w-3 h-3" />{selectedTicket.createdBy}</div></div>
                        {selectedTicket.approvedBy && <div><div className="text-xs text-grid-muted mb-1">审批人</div><div className="text-sm text-grid-text flex items-center gap-1"><CheckCircle className="w-3 h-3 text-green-400" />{selectedTicket.approvedBy}</div></div>}
                      </div>
                      <div className="grid grid-cols-2 gap-4">
                        <div><div className="text-xs text-grid-muted mb-1">创建时间</div><div className="text-sm text-grid-text">{new Date(selectedTicket.createdAt).toLocaleString()}</div></div>
                        <div><div className="text-xs text-grid-muted mb-1">更新时间</div><div className="text-sm text-grid-text">{new Date(selectedTicket.updatedAt).toLocaleString()}</div></div>
                      </div>

                      {selectedTicket.validationErrors.length > 0 && (
                        <motion.div className="p-3 rounded-lg bg-red-500/10 border border-red-500/30" initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }}>
                          <div className="text-xs font-semibold text-red-400 mb-2 flex items-center gap-1"><XCircle className="w-3 h-3" />校验错误</div>
                          <ul className="space-y-1">{selectedTicket.validationErrors.map((error, idx) => <li key={idx} className="text-xs text-red-300">• {error}</li>)}</ul>
                        </motion.div>
                      )}

                      {selectedTicket.validationWarnings.length > 0 && (
                        <motion.div className="p-3 rounded-lg bg-yellow-500/10 border border-yellow-500/30" initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }}>
                          <div className="text-xs font-semibold text-yellow-400 mb-2 flex items-center gap-1"><AlertTriangle className="w-3 h-3" />校验警告</div>
                          <ul className="space-y-1">{selectedTicket.validationWarnings.map((warning, idx) => <li key={idx} className="text-xs text-yellow-300">• {warning}</li>)}</ul>
                        </motion.div>
                      )}

                      {Object.keys(selectedTicket.data).length > 0 && (
                        <div>
                          <div className="text-xs text-grid-muted mb-2">票据内容</div>
                          <div className="space-y-2">
                            {Object.entries(selectedTicket.data).map(([key, value]) => (
                              <div key={key} className="p-2 rounded bg-grid-surface/50 border border-grid-border/30">
                                <div className="text-xs text-grid-dim mb-1">{key}</div>
                                <div className="text-xs text-grid-text whitespace-pre-wrap">{String(value)}</div>
                              </div>
                            ))}
                          </div>
                        </div>
                      )}

                      {/* Actions */}
                      <div className="flex flex-wrap gap-2 pt-4 border-t border-grid-border/30">
                        <motion.button whileHover={{ scale: 1.05 }} whileTap={{ scale: 0.95 }} onClick={() => handleValidate(selectedTicket)} className="btn-sm btn-secondary flex items-center gap-1"><FileCheck className="w-3 h-3" />校验</motion.button>
                        <motion.button whileHover={{ scale: 1.05 }} whileTap={{ scale: 0.95 }} onClick={() => setIsEditingTicket(true)} className="btn-sm btn-secondary flex items-center gap-1"><Edit3 className="w-3 h-3" />编辑</motion.button>
                        <motion.button whileHover={{ scale: 1.05 }} whileTap={{ scale: 0.95 }} className="btn-sm btn-secondary flex items-center gap-1"><Copy className="w-3 h-3" />复制</motion.button>
                        <motion.button whileHover={{ scale: 1.05 }} whileTap={{ scale: 0.95 }} onClick={() => generateTicketPDF(selectedTicket, templates.find((t) => t.type === selectedTicket.type))} className="btn-sm btn-secondary flex items-center gap-1"><Printer className="w-3 h-3" />打印/PDF</motion.button>
                        <motion.button
                          whileHover={{ scale: 1.05 }}
                          whileTap={{ scale: 0.95 }}
                          onClick={() => {
                            const blob = new Blob([JSON.stringify({ ...selectedTicket, exportedAt: new Date().toISOString() }, null, 2)], { type: "application/json" });
                            const url = URL.createObjectURL(blob);
                            const a = document.createElement("a");
                            a.href = url;
                            a.download = `ticket_${selectedTicket.ticketNumber}_${new Date().toISOString().split("T")[0]}.json`;
                            document.body.appendChild(a);
                            a.click();
                            document.body.removeChild(a);
                            URL.revokeObjectURL(url);
                          }}
                          className="btn-sm btn-secondary flex items-center gap-1"
                        >
                          <Download className="w-3 h-3" />导出JSON
                        </motion.button>
                        {selectedTicket.status === "draft" && (
                          <motion.button whileHover={{ scale: 1.05 }} whileTap={{ scale: 0.95 }} className="btn-sm btn-primary flex items-center gap-1 bg-purple-500/20 border-purple-500/40 text-purple-400"><Send className="w-3 h-3" />提交审批</motion.button>
                        )}
                      </div>
                    </div>
                  )}
                </motion.div>
              )}
            </AnimatePresence>

            {/* AI Assistant */}
            <motion.div
              className="panel p-5 border border-purple-500/20"
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.3 }}
              style={{ background: "linear-gradient(135deg, rgba(167, 139, 250, 0.05) 0%, rgba(139, 92, 246, 0.02) 100%)" }}
            >
              <h3 className="text-sm font-semibold text-grid-text mb-4 flex items-center gap-2">
                <motion.div animate={{ rotate: [0, 360] }} transition={{ duration: 8, repeat: Infinity, ease: "linear" }}><Sparkles className="w-4 h-4 text-purple-400" /></motion.div>
                AI 票据助手
              </h3>
              <p className="text-xs text-grid-muted mb-4">利用AI自动生成符合规范的票据内容，减少人工填写工作量</p>
              <div className="space-y-3">
                <motion.button whileHover={{ scale: 1.02, boxShadow: "0 0 20px rgba(167, 139, 250, 0.3)" }} whileTap={{ scale: 0.98 }} onClick={() => setIsCreating(true)} className="w-full btn-secondary flex items-center justify-center gap-2 py-3 border-purple-500/30 hover:border-purple-500/50">
                  <FilePlus className="w-4 h-4 text-purple-400" />AI 生成新票据
                </motion.button>
                <motion.button whileHover={{ scale: 1.02 }} whileTap={{ scale: 0.98 }} className="w-full btn-secondary flex items-center justify-center gap-2 py-3">
                  <RefreshCw className="w-4 h-4" />智能补全当前票据
                </motion.button>
              </div>
            </motion.div>

            {/* Quick Stats */}
            <motion.div className="panel p-5" initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.4 }}>
              <h3 className="text-sm font-semibold text-grid-text mb-4 flex items-center gap-2"><Tag className="w-4 h-4 text-purple-400" />快速筛选</h3>
              <div className="grid grid-cols-2 gap-2">
                {[
                  { label: "我的草稿", count: summary.draft, onClick: () => { setStatusFilter("draft"); setActiveTab("tickets"); } },
                  { label: "待我审批", count: 2, onClick: () => { setStatusFilter("pending"); setActiveTab("tickets"); } },
                  { label: "校验失败", count: summary.invalid, onClick: () => setActiveTab("tickets") },
                  { label: "本周创建", count: 8, onClick: () => setActiveTab("tickets") },
                ].map((item) => (
                  <motion.button
                    key={item.label}
                    whileHover={{ scale: 1.05, backgroundColor: "rgba(167, 139, 250, 0.1)" }}
                    whileTap={{ scale: 0.95 }}
                    onClick={item.onClick}
                    className="flex items-center justify-between p-2 rounded-lg border border-grid-border/30 hover:border-purple-500/30 transition-colors text-left"
                  >
                    <span className="text-xs text-grid-text">{item.label}</span>
                    <span className="text-sm font-mono text-purple-400">{item.count}</span>
                  </motion.button>
                ))}
              </div>
            </motion.div>
          </div>
        </div>

        {/* Create Ticket Modal */}
        <AnimatePresence>
          {isCreating && (
            <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} className="fixed inset-0 z-50 flex items-center justify-center p-6 bg-black/60 backdrop-blur-sm">
              <motion.div
                initial={{ scale: 0.9, opacity: 0 }}
                animate={{ scale: 1, opacity: 1 }}
                exit={{ scale: 0.9, opacity: 0 }}
                className="w-full max-w-2xl bg-grid-panel rounded-2xl border border-purple-500/30 shadow-2xl overflow-hidden"
                style={{ boxShadow: "0 0 60px rgba(167, 139, 250, 0.2)" }}
              >
                <div className="p-6 border-b border-grid-border/30 bg-gradient-to-r from-purple-500/10 to-transparent">
                  <h2 className="text-lg font-display font-bold text-grid-text flex items-center gap-2"><Zap className="w-5 h-5 text-purple-400" />{selectedTemplate ? `新建 ${selectedTemplate.name}` : "选择票据类型"}</h2>
                </div>
                <div className="p-6">
                  {!selectedTemplate ? (
                    <motion.div className="space-y-4" variants={containerVariants} initial="hidden" animate="visible">
                      {templates.map((template) => (
                        <motion.div key={template.type} variants={itemVariants}>
                          <TemplateCard template={template} onSelect={() => setSelectedTemplate(template)} />
                        </motion.div>
                      ))}
                    </motion.div>
                  ) : (
                    <div className="space-y-6">
                      <div className="p-4 rounded-xl bg-grid-surface/50 border border-purple-500/30">
                        <div className="flex items-center gap-3 mb-2"><TicketTypeBadge type={selectedTemplate.type} /><span className="text-sm font-semibold text-grid-text">{selectedTemplate.name}</span></div>
                        <p className="text-xs text-grid-muted">{selectedTemplate.description}</p>
                      </div>
                      <div className="space-y-4">
                        <p className="text-sm text-grid-muted">选择创建方式：</p>
                        <div className="grid grid-cols-2 gap-4">
                          <motion.button whileHover={{ scale: 1.02, boxShadow: "0 0 30px rgba(167, 139, 250, 0.4)" }} whileTap={{ scale: 0.98 }} onClick={handleAIGenerate} disabled={isGenerating} className="p-4 rounded-xl bg-purple-500/10 border border-purple-500/30 hover:border-purple-500/50 transition-all text-left">
                            <motion.div animate={isGenerating ? { rotate: 360 } : undefined} transition={isGenerating ? { duration: 2, repeat: Infinity, ease: "linear" } : undefined}><Sparkles className="w-6 h-6 text-purple-400 mb-2" /></motion.div>
                            <div className="text-sm font-semibold text-grid-text mb-1">{isGenerating ? "生成中..." : "AI 智能生成"}</div>
                            <p className="text-xs text-grid-muted">根据场景自动生成票据内容</p>
                          </motion.button>
                          <motion.button whileHover={{ scale: 1.02 }} whileTap={{ scale: 0.98 }} onClick={() => { setIsCreating(false); setSelectedTemplate(null); }} className="p-4 rounded-xl bg-grid-surface/50 border border-grid-border/40 hover:border-purple-500/40 transition-all text-left">
                            <Edit3 className="w-6 h-6 text-purple-400 mb-2" />
                            <div className="text-sm font-semibold text-grid-text mb-1">手动填写</div>
                            <p className="text-xs text-grid-muted">逐项填写票据内容</p>
                          </motion.button>
                        </div>
                      </div>
                    </div>
                  )}
                </div>
                <div className="p-6 border-t border-grid-border/30 flex justify-end gap-3 bg-grid-surface/30">
                  {selectedTemplate && <motion.button whileHover={{ scale: 1.02 }} whileTap={{ scale: 0.98 }} onClick={() => setSelectedTemplate(null)} className="btn-secondary">返回</motion.button>}
                  <motion.button whileHover={{ scale: 1.02 }} whileTap={{ scale: 0.98 }} onClick={() => { setIsCreating(false); setSelectedTemplate(null); }} className="btn-secondary">取消</motion.button>
                </div>
              </motion.div>
            </motion.div>
          )}
        </AnimatePresence>

        {/* Template Editor Modal */}
        <AnimatePresence>
          {isEditingTemplate && (
            <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} className="fixed inset-0 z-50 flex items-center justify-center p-6 bg-black/60 backdrop-blur-sm">
              <motion.div
                initial={{ scale: 0.9, opacity: 0 }}
                animate={{ scale: 1, opacity: 1 }}
                exit={{ scale: 0.9, opacity: 0 }}
                className="w-full max-w-2xl max-h-[90vh] overflow-y-auto bg-grid-panel rounded-2xl border border-purple-500/30 shadow-2xl"
                style={{ boxShadow: "0 0 60px rgba(167, 139, 250, 0.2)" }}
              >
                <div className="p-6 border-b border-grid-border/30 bg-gradient-to-r from-purple-500/10 to-transparent sticky top-0 z-10">
                  <h2 className="text-lg font-display font-bold text-grid-text">{editingTemplateData ? `编辑模板: ${editingTemplateData.name}` : "创建新模板"}</h2>
                </div>
                <div className="p-6">
                  <TemplateEditor template={editingTemplateData} onSave={handleSaveTemplate} onCancel={() => { setIsEditingTemplate(false); setEditingTemplateData(null); }} />
                </div>
              </motion.div>
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </div>
  );
}

export { TicketManager };
export default TicketManager;
