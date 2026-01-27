// ============================================
// TicketManager - ISDP Ticket Generation System
// ============================================
// Sci-Fi Style Work Ticket Management Interface
// Electric Control Room v3.0 Design System
// Platform Color: #a78bfa (ISDP Purple)
// ============================================

import { useState, useEffect, useMemo, useCallback } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  FileText,
  Plus,
  Search,
  Filter,
  Download,
  Eye,
  Edit3,
  Trash2,
  CheckCircle,
  XCircle,
  AlertTriangle,
  Clock,
  FileCheck,
  FilePlus,
  FileWarning,
  Copy,
  Printer,
  Send,
  ChevronRight,
  RefreshCw,
  Sparkles,
  User,
  Calendar,
  Wrench,
  Shield,
  Tag,
  Zap,
  ArrowRight,
} from "lucide-react";
import { useTranslation } from "../../hooks/useTranslation";
import { PageHeader } from "../../components/ui/PageHeader";
import { AnimatedGrid } from "../../components/effects";

// ============================================
// Animation Variants
// ============================================

const containerVariants = {
  hidden: { opacity: 0 },
  visible: {
    opacity: 1,
    transition: {
      staggerChildren: 0.05,
    },
  },
};

const itemVariants = {
  hidden: { opacity: 0, y: 20 },
  visible: {
    opacity: 1,
    y: 0,
    transition: { duration: 0.3 },
  },
};

const cardHoverVariants = {
  rest: { scale: 1, y: 0 },
  hover: {
    scale: 1.02,
    y: -4,
    transition: { duration: 0.2 },
  },
};

const glowPulse = {
  initial: { boxShadow: "0 0 0px rgba(167, 139, 250, 0)" },
  animate: {
    boxShadow: [
      "0 0 10px rgba(167, 139, 250, 0.3)",
      "0 0 20px rgba(167, 139, 250, 0.5)",
      "0 0 10px rgba(167, 139, 250, 0.3)",
    ],
    transition: { duration: 2, repeat: Infinity },
  },
};

// ============================================
// PDF Export Utility
// ============================================

const generateTicketPDF = (ticket: GeneratedTicket, template: TicketTemplate | undefined) => {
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
    setTimeout(() => {
      printWindow.print();
    }, 250);
  }
};

// ============================================
// Types
// ============================================

type TicketType = "work_ticket" | "switching_order" | "operation_ticket";
type TicketStatus = "draft" | "pending" | "approved" | "rejected" | "completed" | "cancelled";
type ValidationStatus = "valid" | "invalid" | "warning" | "unchecked";

interface TicketTemplate {
  type: TicketType;
  name: string;
  description: string;
  fields: TicketField[];
}

interface TicketField {
  name: string;
  label: string;
  type: "text" | "textarea" | "date" | "select" | "checkbox" | "number";
  required: boolean;
  options?: string[];
  placeholder?: string;
}

interface GeneratedTicket {
  id: string;
  type: TicketType;
  title: string;
  ticketNumber: string;
  status: TicketStatus;
  validationStatus: ValidationStatus;
  createdAt: string;
  updatedAt: string;
  createdBy: string;
  approvedBy?: string;
  data: Record<string, unknown>;
  validationErrors: string[];
  validationWarnings: string[];
}

interface ValidationRule {
  id: string;
  name: string;
  description: string;
  category: string;
  enabled: boolean;
  severity: "error" | "warning";
}

// ============================================
// Status Configuration with Colors
// ============================================

const statusConfig: Record<TicketStatus, {
  label: string;
  icon: typeof Clock;
  borderColor: string;
  bgColor: string;
  textColor: string;
  glowColor: string;
}> = {
  draft: {
    label: "草稿",
    icon: Edit3,
    borderColor: "border-gray-500/60",
    bgColor: "bg-gray-500/10",
    textColor: "text-gray-400",
    glowColor: "rgba(107, 114, 128, 0.4)",
  },
  pending: {
    label: "待审批",
    icon: Clock,
    borderColor: "border-yellow-500/60",
    bgColor: "bg-yellow-500/10",
    textColor: "text-yellow-400",
    glowColor: "rgba(234, 179, 8, 0.4)",
  },
  approved: {
    label: "已批准",
    icon: CheckCircle,
    borderColor: "border-green-500/60",
    bgColor: "bg-green-500/10",
    textColor: "text-green-400",
    glowColor: "rgba(34, 197, 94, 0.4)",
  },
  rejected: {
    label: "已驳回",
    icon: XCircle,
    borderColor: "border-red-500/60",
    bgColor: "bg-red-500/10",
    textColor: "text-red-400",
    glowColor: "rgba(239, 68, 68, 0.4)",
  },
  completed: {
    label: "已完成",
    icon: FileCheck,
    borderColor: "border-blue-500/60",
    bgColor: "bg-blue-500/10",
    textColor: "text-blue-400",
    glowColor: "rgba(59, 130, 246, 0.4)",
  },
  cancelled: {
    label: "已取消",
    icon: Trash2,
    borderColor: "border-gray-600/60",
    bgColor: "bg-gray-600/10",
    textColor: "text-gray-500",
    glowColor: "rgba(75, 85, 99, 0.3)",
  },
};

const priorityConfig = {
  high: { label: "高", color: "bg-red-500/20 text-red-400 border-red-500/40", glow: "shadow-[0_0_10px_rgba(239,68,68,0.5)]" },
  medium: { label: "中", color: "bg-yellow-500/20 text-yellow-400 border-yellow-500/40", glow: "shadow-[0_0_10px_rgba(234,179,8,0.5)]" },
  low: { label: "低", color: "bg-green-500/20 text-green-400 border-green-500/40", glow: "shadow-[0_0_10px_rgba(34,197,94,0.5)]" },
};

// ============================================
// Mock Data
// ============================================

const mockTemplates: TicketTemplate[] = [
  {
    type: "work_ticket",
    name: "第一种工作票",
    description: "适用于高压设备上工作需要全部停电或部分停电的情况",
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
    description: "适用于电气设备的倒闸操作",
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
    description: "适用于一般性电气操作",
    fields: [
      { name: "equipment", label: "设备名称", type: "text", required: true },
      { name: "operationType", label: "操作类型", type: "select", required: true, options: ["合闸", "分闸", "投入", "退出"] },
      { name: "operationReason", label: "操作原因", type: "textarea", required: true },
      { name: "expectedResult", label: "预期结果", type: "textarea", required: true },
    ],
  },
];

const generateMockTickets = (): GeneratedTicket[] => [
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
    data: {
      workLocation: "35kV配电室",
      workContent: "35kV开关柜例行维护",
    },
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

const generateMockValidationRules = (): ValidationRule[] => [
  { id: "VR-001", name: "必填字段检查", description: "检查所有必填字段是否已填写", category: "完整性", enabled: true, severity: "error" },
  { id: "VR-002", name: "安全措施校验", description: "检查安全措施是否符合规范要求", category: "安全性", enabled: true, severity: "error" },
  { id: "VR-003", name: "人员资质检查", description: "检查工作人员是否具备相应资质", category: "合规性", enabled: true, severity: "error" },
  { id: "VR-004", name: "时间冲突检查", description: "检查是否与其他工作票时间冲突", category: "调度", enabled: true, severity: "warning" },
  { id: "VR-005", name: "设备状态检查", description: "检查涉及设备的当前运行状态", category: "设备", enabled: true, severity: "warning" },
  { id: "VR-006", name: "操作顺序校验", description: "检查倒闸操作顺序是否正确", category: "操作", enabled: true, severity: "error" },
];

// ============================================
// Sub-Components
// ============================================

const TicketTypeBadge = ({ type }: { type: TicketType }) => {
  const config = {
    work_ticket: { label: "工作票", color: "bg-blue-500/20 border-blue-500/40 text-blue-400" },
    switching_order: { label: "倒闸票", color: "bg-purple-500/20 border-purple-500/40 text-purple-400" },
    operation_ticket: { label: "操作票", color: "bg-cyan-500/20 border-cyan-500/40 text-cyan-400" },
  };
  const c = config[type];
  return (
    <span className={`px-2 py-0.5 text-xs font-mono font-bold rounded border ${c.color}`}>
      {c.label}
    </span>
  );
};

const StatusBadge = ({ status, animated = false }: { status: TicketStatus; animated?: boolean }) => {
  const c = statusConfig[status];
  const Icon = c.icon;
  return (
    <motion.span
      className={`inline-flex items-center gap-1 px-2 py-0.5 text-xs font-medium rounded border ${c.borderColor} ${c.bgColor} ${c.textColor}`}
      animate={animated ? {
        boxShadow: [`0 0 0px ${c.glowColor}`, `0 0 12px ${c.glowColor}`, `0 0 0px ${c.glowColor}`]
      } : undefined}
      transition={animated ? { duration: 2, repeat: Infinity } : undefined}
    >
      <Icon className="w-3 h-3" />
      {c.label}
    </motion.span>
  );
};

const ValidationBadge = ({ status }: { status: ValidationStatus }) => {
  const config = {
    valid: { label: "校验通过", icon: CheckCircle, color: "text-green-400" },
    invalid: { label: "校验失败", icon: XCircle, color: "text-red-400" },
    warning: { label: "存在警告", icon: AlertTriangle, color: "text-yellow-400" },
    unchecked: { label: "未校验", icon: FileWarning, color: "text-gray-400" },
  };
  const c = config[status];
  const Icon = c.icon;
  return (
    <span className={`inline-flex items-center gap-1 text-xs ${c.color}`}>
      <Icon className="w-3.5 h-3.5" />
      {c.label}
    </span>
  );
};

// ============================================
// Status Flow Timeline Component
// ============================================

const StatusFlowTimeline = ({ currentStatus }: { currentStatus: TicketStatus }) => {
  const flowSteps: TicketStatus[] = ["draft", "pending", "approved", "completed"];
  const currentIndex = flowSteps.indexOf(currentStatus);
  const isRejected = currentStatus === "rejected";
  const isCancelled = currentStatus === "cancelled";

  if (isRejected || isCancelled) {
    return (
      <div className="flex items-center gap-2 p-3 rounded-lg bg-red-500/10 border border-red-500/30">
        <XCircle className="w-4 h-4 text-red-400" />
        <span className="text-xs text-red-400">
          {isRejected ? "票据已被驳回" : "票据已取消"}
        </span>
      </div>
    );
  }

  return (
    <div className="flex items-center justify-between p-3 rounded-lg bg-grid-surface/50 border border-grid-border/30">
      {flowSteps.map((step, index) => {
        const config = statusConfig[step];
        const Icon = config.icon;
        const isActive = index <= currentIndex;
        const isCurrent = index === currentIndex;

        return (
          <div key={step} className="flex items-center">
            <motion.div
              className={`relative flex items-center justify-center w-8 h-8 rounded-full border-2 transition-all ${
                isActive
                  ? `${config.borderColor} ${config.bgColor}`
                  : "border-grid-border/40 bg-grid-surface/30"
              }`}
              animate={isCurrent ? {
                boxShadow: [`0 0 0px ${config.glowColor}`, `0 0 15px ${config.glowColor}`, `0 0 0px ${config.glowColor}`],
              } : undefined}
              transition={isCurrent ? { duration: 1.5, repeat: Infinity } : undefined}
            >
              <Icon className={`w-4 h-4 ${isActive ? config.textColor : "text-grid-muted"}`} />
              {isCurrent && (
                <motion.div
                  className="absolute inset-0 rounded-full border-2"
                  style={{ borderColor: config.glowColor }}
                  animate={{ scale: [1, 1.4, 1], opacity: [0.8, 0, 0.8] }}
                  transition={{ duration: 2, repeat: Infinity }}
                />
              )}
            </motion.div>
            {index < flowSteps.length - 1 && (
              <motion.div
                className={`w-12 h-0.5 mx-1 ${isActive && index < currentIndex ? "bg-gradient-to-r from-purple-500 to-purple-400" : "bg-grid-border/40"}`}
                initial={{ scaleX: 0 }}
                animate={{ scaleX: 1 }}
                transition={{ delay: index * 0.2, duration: 0.3 }}
              />
            )}
          </div>
        );
      })}
    </div>
  );
};

// ============================================
// Template Card Component
// ============================================

const TemplateCard = ({
  template,
  onSelect,
}: {
  template: TicketTemplate;
  onSelect: () => void;
}) => {
  const iconMap = {
    work_ticket: FileText,
    switching_order: RefreshCw,
    operation_ticket: Wrench,
  };
  const Icon = iconMap[template.type];

  return (
    <motion.div
      variants={cardHoverVariants}
      initial="rest"
      whileHover="hover"
      onClick={onSelect}
      className="p-4 rounded-xl bg-grid-surface/50 border border-grid-border/40 hover:border-purple-500/40 transition-all cursor-pointer group"
    >
      <div className="flex items-start gap-3">
        <motion.div
          className="p-2 rounded-lg bg-purple-500/10 border border-purple-500/20 group-hover:bg-purple-500/20 transition-colors"
          whileHover={{ rotate: [0, -10, 10, 0] }}
          transition={{ duration: 0.5 }}
        >
          <Icon className="w-5 h-5 text-purple-400" />
        </motion.div>
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 mb-1">
            <h4 className="text-sm font-semibold text-grid-text">{template.name}</h4>
            <TicketTypeBadge type={template.type} />
          </div>
          <p className="text-xs text-grid-muted line-clamp-2">{template.description}</p>
          <div className="flex items-center gap-2 mt-2 text-xs text-grid-dim">
            <span>{template.fields.length} 个字段</span>
            <span className="text-purple-400">•</span>
            <span>{template.fields.filter(f => f.required).length} 个必填</span>
          </div>
        </div>
        <ChevronRight className="w-4 h-4 text-grid-muted group-hover:text-purple-400 group-hover:translate-x-1 transition-all" />
      </div>
    </motion.div>
  );
};

// ============================================
// Ticket Card Component (Enhanced)
// ============================================

const TicketCard = ({
  ticket,
  onView,
  onEdit,
  isSelected,
}: {
  ticket: GeneratedTicket;
  onView: () => void;
  onEdit: () => void;
  isSelected: boolean;
}) => {
  const config = statusConfig[ticket.status];

  return (
    <motion.div
      variants={cardHoverVariants}
      initial="rest"
      whileHover="hover"
      onClick={onView}
      className={`relative p-4 rounded-xl border-l-4 transition-all cursor-pointer overflow-hidden ${config.borderColor} ${
        isSelected
          ? "bg-purple-500/10 border border-purple-500/40 ring-1 ring-purple-500/30"
          : "bg-grid-surface/50 border border-grid-border/40 hover:border-grid-border"
      }`}
      style={{
        boxShadow: isSelected ? `0 0 20px ${config.glowColor}` : undefined,
      }}
    >
      {/* Glow effect for selected card */}
      {isSelected && (
        <motion.div
          className="absolute inset-0 pointer-events-none"
          style={{
            background: `radial-gradient(ellipse at center, ${config.glowColor} 0%, transparent 70%)`,
            opacity: 0.1,
          }}
          animate={{ opacity: [0.05, 0.15, 0.05] }}
          transition={{ duration: 2, repeat: Infinity }}
        />
      )}

      <div className="relative z-10">
        <div className="flex items-start justify-between mb-3">
          <div className="flex items-center gap-2">
            <TicketTypeBadge type={ticket.type} />
            <span className="text-xs font-mono text-grid-muted">{ticket.ticketNumber}</span>
          </div>
          <StatusBadge status={ticket.status} animated={ticket.status === "pending"} />
        </div>

        <h4 className="text-sm font-semibold text-grid-text mb-2">{ticket.title}</h4>

        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3 text-xs text-grid-muted">
            <span className="flex items-center gap-1">
              <User className="w-3 h-3" />
              {ticket.createdBy}
            </span>
            <span className="flex items-center gap-1">
              <Calendar className="w-3 h-3" />
              {new Date(ticket.createdAt).toLocaleDateString()}
            </span>
          </div>
          <ValidationBadge status={ticket.validationStatus} />
        </div>

        {(ticket.validationErrors.length > 0 || ticket.validationWarnings.length > 0) && (
          <motion.div
            className="mt-3 pt-3 border-t border-grid-border/30 flex items-center gap-3"
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: "auto" }}
          >
            {ticket.validationErrors.length > 0 && (
              <motion.div
                className="flex items-center gap-1 text-xs text-red-400"
                animate={{ x: [0, 2, 0] }}
                transition={{ duration: 0.5, repeat: Infinity }}
              >
                <XCircle className="w-3 h-3" />
                {ticket.validationErrors.length} 个错误
              </motion.div>
            )}
            {ticket.validationWarnings.length > 0 && (
              <div className="flex items-center gap-1 text-xs text-yellow-400">
                <AlertTriangle className="w-3 h-3" />
                {ticket.validationWarnings.length} 个警告
              </div>
            )}
          </motion.div>
        )}

        <div className="flex items-center gap-2 mt-3">
          <motion.button
            whileHover={{ scale: 1.05 }}
            whileTap={{ scale: 0.95 }}
            onClick={(e) => {
              e.stopPropagation();
              onEdit();
            }}
            className="flex-1 btn-sm btn-secondary flex items-center justify-center gap-1"
          >
            <Edit3 className="w-3 h-3" />
            编辑
          </motion.button>
          <motion.button
            whileHover={{ scale: 1.05 }}
            whileTap={{ scale: 0.95 }}
            onClick={(e) => {
              e.stopPropagation();
              onView();
            }}
            className="flex-1 btn-sm btn-primary flex items-center justify-center gap-1 bg-purple-500/20 border-purple-500/40 text-purple-400 hover:bg-purple-500/30"
          >
            <Eye className="w-3 h-3" />
            查看
          </motion.button>
        </div>
      </div>
    </motion.div>
  );
};

// ============================================
// Field Edit Form Component
// ============================================

const FieldEditForm = ({
  ticket,
  template,
  onSave,
  onCancel,
}: {
  ticket: GeneratedTicket;
  template: TicketTemplate;
  onSave: (data: Record<string, unknown>) => void;
  onCancel: () => void;
}) => {
  const [formData, setFormData] = useState<Record<string, unknown>>(ticket.data);
  const [errors, setErrors] = useState<Record<string, string>>({});

  const handleFieldChange = (fieldName: string, value: unknown) => {
    setFormData((prev) => ({ ...prev, [fieldName]: value }));
    if (errors[fieldName]) {
      setErrors((prev) => {
        const next = { ...prev };
        delete next[fieldName];
        return next;
      });
    }
  };

  const validateForm = () => {
    const newErrors: Record<string, string> = {};
    template.fields.forEach((field) => {
      if (field.required && !formData[field.name]) {
        newErrors[field.name] = `${field.label}为必填项`;
      }
    });
    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };

  const handleSubmit = () => {
    if (validateForm()) {
      onSave(formData);
    }
  };

  return (
    <motion.div
      className="space-y-4"
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
    >
      <div className="text-sm font-semibold text-grid-text mb-4 flex items-center gap-2">
        <Edit3 className="w-4 h-4 text-purple-400" />
        编辑票据字段
      </div>

      <div className="max-h-96 overflow-y-auto pr-2 space-y-4 scrollbar-thin scrollbar-thumb-purple-500/30">
        {template.fields.map((field, index) => (
          <motion.div
            key={field.name}
            className="space-y-1"
            initial={{ opacity: 0, x: -20 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: index * 0.05 }}
          >
            <label className="text-xs font-medium text-grid-muted flex items-center gap-1">
              {field.label}
              {field.required && <span className="text-red-400">*</span>}
            </label>

            {field.type === "text" && (
              <input
                type="text"
                value={(formData[field.name] as string) || ""}
                onChange={(e) => handleFieldChange(field.name, e.target.value)}
                placeholder={field.placeholder || `请输入${field.label}`}
                className={`input text-sm transition-all focus:ring-2 focus:ring-purple-500/50 focus:border-purple-500/50 ${errors[field.name] ? "border-red-500/50 ring-1 ring-red-500/30" : ""}`}
              />
            )}

            {field.type === "textarea" && (
              <textarea
                value={(formData[field.name] as string) || ""}
                onChange={(e) => handleFieldChange(field.name, e.target.value)}
                placeholder={field.placeholder || `请输入${field.label}`}
                rows={3}
                className={`input text-sm resize-none transition-all focus:ring-2 focus:ring-purple-500/50 focus:border-purple-500/50 ${errors[field.name] ? "border-red-500/50 ring-1 ring-red-500/30" : ""}`}
              />
            )}

            {field.type === "date" && (
              <input
                type="datetime-local"
                value={(formData[field.name] as string) || ""}
                onChange={(e) => handleFieldChange(field.name, e.target.value)}
                className={`input text-sm transition-all focus:ring-2 focus:ring-purple-500/50 focus:border-purple-500/50 ${errors[field.name] ? "border-red-500/50 ring-1 ring-red-500/30" : ""}`}
              />
            )}

            {field.type === "select" && (
              <select
                value={(formData[field.name] as string) || ""}
                onChange={(e) => handleFieldChange(field.name, e.target.value)}
                className={`input text-sm transition-all focus:ring-2 focus:ring-purple-500/50 focus:border-purple-500/50 ${errors[field.name] ? "border-red-500/50 ring-1 ring-red-500/30" : ""}`}
              >
                <option value="">请选择{field.label}</option>
                {field.options?.map((opt) => (
                  <option key={opt} value={opt}>{opt}</option>
                ))}
              </select>
            )}

            {field.type === "number" && (
              <input
                type="number"
                value={(formData[field.name] as number) || ""}
                onChange={(e) => handleFieldChange(field.name, Number(e.target.value))}
                placeholder={field.placeholder || `请输入${field.label}`}
                className={`input text-sm transition-all focus:ring-2 focus:ring-purple-500/50 focus:border-purple-500/50 ${errors[field.name] ? "border-red-500/50 ring-1 ring-red-500/30" : ""}`}
              />
            )}

            {field.type === "checkbox" && (
              <label className="flex items-center gap-2 cursor-pointer">
                <input
                  type="checkbox"
                  checked={(formData[field.name] as boolean) || false}
                  onChange={(e) => handleFieldChange(field.name, e.target.checked)}
                  className="w-4 h-4 rounded border-grid-border bg-grid-surface text-purple-500 focus:ring-purple-500/50"
                />
                <span className="text-sm text-grid-text">{field.placeholder || field.label}</span>
              </label>
            )}

            {errors[field.name] && (
              <motion.p
                className="text-xs text-red-400"
                initial={{ opacity: 0, y: -10 }}
                animate={{ opacity: 1, y: 0 }}
              >
                {errors[field.name]}
              </motion.p>
            )}
          </motion.div>
        ))}
      </div>

      <div className="flex justify-end gap-2 pt-4 border-t border-grid-border/30">
        <motion.button
          whileHover={{ scale: 1.02 }}
          whileTap={{ scale: 0.98 }}
          onClick={onCancel}
          className="btn-sm btn-secondary"
        >
          取消
        </motion.button>
        <motion.button
          whileHover={{ scale: 1.02 }}
          whileTap={{ scale: 0.98 }}
          onClick={handleSubmit}
          className="btn-sm btn-primary flex items-center gap-1 bg-purple-500/20 border-purple-500/40 text-purple-400 hover:bg-purple-500/30"
        >
          <CheckCircle className="w-3 h-3" />
          保存
        </motion.button>
      </div>
    </motion.div>
  );
};

// ============================================
// Template Editor Component
// ============================================

const TemplateEditor = ({
  template,
  onSave,
  onCancel,
}: {
  template: TicketTemplate | null;
  onSave: (template: TicketTemplate) => void;
  onCancel: () => void;
}) => {
  const [editingTemplate, setEditingTemplate] = useState<TicketTemplate>(
    template || { type: "work_ticket", name: "", description: "", fields: [] }
  );
  const [editingFieldIndex, setEditingFieldIndex] = useState<number | null>(null);

  const addField = () => {
    const newField: TicketField = {
      name: `field_${editingTemplate.fields.length + 1}`,
      label: "新字段",
      type: "text",
      required: false,
    };
    setEditingTemplate((prev) => ({
      ...prev,
      fields: [...prev.fields, newField],
    }));
    setEditingFieldIndex(editingTemplate.fields.length);
  };

  const updateField = (index: number, updates: Partial<TicketField>) => {
    setEditingTemplate((prev) => ({
      ...prev,
      fields: prev.fields.map((f, i) => (i === index ? { ...f, ...updates } : f)),
    }));
  };

  const removeField = (index: number) => {
    setEditingTemplate((prev) => ({
      ...prev,
      fields: prev.fields.filter((_, i) => i !== index),
    }));
    setEditingFieldIndex(null);
  };

  const moveField = (index: number, direction: "up" | "down") => {
    const newIndex = direction === "up" ? index - 1 : index + 1;
    if (newIndex < 0 || newIndex >= editingTemplate.fields.length) return;
    const newFields = [...editingTemplate.fields];
    [newFields[index], newFields[newIndex]] = [newFields[newIndex], newFields[index]];
    setEditingTemplate((prev) => ({ ...prev, fields: newFields }));
  };

  return (
    <motion.div
      className="space-y-4"
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
    >
      <div className="text-sm font-semibold text-grid-text mb-4 flex items-center gap-2">
        <FilePlus className="w-4 h-4 text-purple-400" />
        {template ? "编辑模板" : "创建模板"}
      </div>

      <div className="space-y-3">
        <div>
          <label className="text-xs font-medium text-grid-muted">模板名称 *</label>
          <input
            type="text"
            value={editingTemplate.name}
            onChange={(e) => setEditingTemplate((prev) => ({ ...prev, name: e.target.value }))}
            placeholder="请输入模板名称"
            className="input text-sm mt-1 focus:ring-2 focus:ring-purple-500/50"
          />
        </div>

        <div>
          <label className="text-xs font-medium text-grid-muted">模板类型 *</label>
          <select
            value={editingTemplate.type}
            onChange={(e) => setEditingTemplate((prev) => ({ ...prev, type: e.target.value as TicketType }))}
            className="input text-sm mt-1 focus:ring-2 focus:ring-purple-500/50"
          >
            <option value="work_ticket">工作票</option>
            <option value="switching_order">倒闸票</option>
            <option value="operation_ticket">操作票</option>
          </select>
        </div>

        <div>
          <label className="text-xs font-medium text-grid-muted">模板描述</label>
          <textarea
            value={editingTemplate.description}
            onChange={(e) => setEditingTemplate((prev) => ({ ...prev, description: e.target.value }))}
            placeholder="请输入模板描述"
            rows={2}
            className="input text-sm mt-1 resize-none focus:ring-2 focus:ring-purple-500/50"
          />
        </div>
      </div>

      <div className="border-t border-grid-border/30 pt-4">
        <div className="flex items-center justify-between mb-3">
          <span className="text-xs font-medium text-grid-muted">
            模板字段 ({editingTemplate.fields.length})
          </span>
          <motion.button
            whileHover={{ scale: 1.05 }}
            whileTap={{ scale: 0.95 }}
            onClick={addField}
            className="btn-sm btn-secondary flex items-center gap-1 text-xs"
          >
            <Plus className="w-3 h-3" />
            添加字段
          </motion.button>
        </div>

        <div className="max-h-64 overflow-y-auto pr-2 space-y-2">
          <AnimatePresence>
            {editingTemplate.fields.map((field, index) => (
              <motion.div
                key={index}
                layout
                initial={{ opacity: 0, y: -10 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -10 }}
                className={`p-3 rounded-lg border transition-all cursor-pointer ${
                  editingFieldIndex === index
                    ? "bg-purple-500/10 border-purple-500/40"
                    : "bg-grid-surface/40 border-grid-border/40 hover:border-grid-border"
                }`}
                onClick={() => setEditingFieldIndex(editingFieldIndex === index ? null : index)}
              >
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <span className="text-sm text-grid-text font-medium">{field.label}</span>
                    <span className="text-xs px-1.5 py-0.5 rounded bg-grid-surface text-grid-dim font-mono">
                      {field.type}
                    </span>
                    {field.required && (
                      <span className="text-xs px-1.5 py-0.5 rounded bg-red-500/20 text-red-400">必填</span>
                    )}
                  </div>
                  <div className="flex items-center gap-1">
                    <button
                      onClick={(e) => { e.stopPropagation(); moveField(index, "up"); }}
                      disabled={index === 0}
                      className="p-1 text-grid-muted hover:text-grid-text disabled:opacity-30"
                    >
                      ↑
                    </button>
                    <button
                      onClick={(e) => { e.stopPropagation(); moveField(index, "down"); }}
                      disabled={index === editingTemplate.fields.length - 1}
                      className="p-1 text-grid-muted hover:text-grid-text disabled:opacity-30"
                    >
                      ↓
                    </button>
                    <button
                      onClick={(e) => { e.stopPropagation(); removeField(index); }}
                      className="p-1 text-red-400 hover:text-red-300"
                    >
                      <Trash2 className="w-3 h-3" />
                    </button>
                  </div>
                </div>

                <AnimatePresence>
                  {editingFieldIndex === index && (
                    <motion.div
                      initial={{ opacity: 0, height: 0 }}
                      animate={{ opacity: 1, height: "auto" }}
                      exit={{ opacity: 0, height: 0 }}
                      className="mt-3 pt-3 border-t border-grid-border/30 space-y-3"
                      onClick={(e) => e.stopPropagation()}
                    >
                      <div className="grid grid-cols-2 gap-3">
                        <div>
                          <label className="text-xs text-grid-dim">字段名称 (英文)</label>
                          <input
                            type="text"
                            value={field.name}
                            onChange={(e) => updateField(index, { name: e.target.value })}
                            className="input-sm text-xs mt-1 w-full"
                          />
                        </div>
                        <div>
                          <label className="text-xs text-grid-dim">显示标签</label>
                          <input
                            type="text"
                            value={field.label}
                            onChange={(e) => updateField(index, { label: e.target.value })}
                            className="input-sm text-xs mt-1 w-full"
                          />
                        </div>
                      </div>

                      <div className="grid grid-cols-2 gap-3">
                        <div>
                          <label className="text-xs text-grid-dim">字段类型</label>
                          <select
                            value={field.type}
                            onChange={(e) => updateField(index, { type: e.target.value as TicketField["type"] })}
                            className="input-sm text-xs mt-1 w-full"
                          >
                            <option value="text">单行文本</option>
                            <option value="textarea">多行文本</option>
                            <option value="date">日期时间</option>
                            <option value="select">下拉选择</option>
                            <option value="number">数字</option>
                            <option value="checkbox">复选框</option>
                          </select>
                        </div>
                        <div className="flex items-end">
                          <label className="flex items-center gap-2 cursor-pointer">
                            <input
                              type="checkbox"
                              checked={field.required}
                              onChange={(e) => updateField(index, { required: e.target.checked })}
                              className="w-4 h-4 rounded border-grid-border bg-grid-surface text-purple-500"
                            />
                            <span className="text-xs text-grid-muted">必填字段</span>
                          </label>
                        </div>
                      </div>

                      {field.type === "select" && (
                        <div>
                          <label className="text-xs text-grid-dim">选项 (每行一个)</label>
                          <textarea
                            value={field.options?.join("\n") || ""}
                            onChange={(e) => updateField(index, { options: e.target.value.split("\n").filter(Boolean) })}
                            placeholder="选项1&#10;选项2&#10;选项3"
                            rows={3}
                            className="input-sm text-xs mt-1 w-full resize-none font-mono"
                          />
                        </div>
                      )}

                      <div>
                        <label className="text-xs text-grid-dim">占位提示</label>
                        <input
                          type="text"
                          value={field.placeholder || ""}
                          onChange={(e) => updateField(index, { placeholder: e.target.value })}
                          placeholder="请输入..."
                          className="input-sm text-xs mt-1 w-full"
                        />
                      </div>
                    </motion.div>
                  )}
                </AnimatePresence>
              </motion.div>
            ))}
          </AnimatePresence>

          {editingTemplate.fields.length === 0 && (
            <div className="text-center py-8 text-grid-dim text-xs">
              暂无字段，点击"添加字段"开始配置
            </div>
          )}
        </div>
      </div>

      <div className="flex justify-end gap-2 pt-4 border-t border-grid-border/30">
        <motion.button whileHover={{ scale: 1.02 }} whileTap={{ scale: 0.98 }} onClick={onCancel} className="btn-sm btn-secondary">
          取消
        </motion.button>
        <motion.button
          whileHover={{ scale: 1.02 }}
          whileTap={{ scale: 0.98 }}
          onClick={() => onSave(editingTemplate)}
          disabled={!editingTemplate.name}
          className="btn-sm btn-primary flex items-center gap-1 bg-purple-500/20 border-purple-500/40 text-purple-400 hover:bg-purple-500/30 disabled:opacity-50"
        >
          <CheckCircle className="w-3 h-3" />
          保存模板
        </motion.button>
      </div>
    </motion.div>
  );
};

// ============================================
// Main Component
// ============================================

export const TicketManager = () => {
  const { t } = useTranslation("ticketManagement");

  // State
  const [tickets, setTickets] = useState<GeneratedTicket[]>([]);
  const [templates, setTemplates] = useState<TicketTemplate[]>(mockTemplates);
  const [validationRules, setValidationRules] = useState<ValidationRule[]>([]);
  const [selectedTicket, setSelectedTicket] = useState<GeneratedTicket | null>(null);
  const [activeTab, setActiveTab] = useState<"tickets" | "templates" | "rules">("tickets");
  const [searchQuery, setSearchQuery] = useState("");
  const [statusFilter, setStatusFilter] = useState<TicketStatus | "all">("all");
  const [typeFilter, setTypeFilter] = useState<TicketType | "all">("all");
  const [isCreating, setIsCreating] = useState(false);
  const [selectedTemplate, setSelectedTemplate] = useState<TicketTemplate | null>(null);
  const [isGenerating, setIsGenerating] = useState(false);
  const [isEditingTicket, setIsEditingTicket] = useState(false);
  const [isEditingTemplate, setIsEditingTemplate] = useState(false);
  const [editingTemplateData, setEditingTemplateData] = useState<TicketTemplate | null>(null);
  const [searchFocused, setSearchFocused] = useState(false);

  // Initialize data
  useEffect(() => {
    setTickets(generateMockTickets());
    setValidationRules(generateMockValidationRules());
  }, []);

  // Filtered tickets
  const filteredTickets = useMemo(() => {
    return tickets.filter((ticket) => {
      const matchesSearch =
        searchQuery === "" ||
        ticket.title.toLowerCase().includes(searchQuery.toLowerCase()) ||
        ticket.ticketNumber.toLowerCase().includes(searchQuery.toLowerCase());
      const matchesStatus = statusFilter === "all" || ticket.status === statusFilter;
      const matchesType = typeFilter === "all" || ticket.type === typeFilter;
      return matchesSearch && matchesStatus && matchesType;
    });
  }, [tickets, searchQuery, statusFilter, typeFilter]);

  // Summary statistics
  const summary = useMemo(() => ({
    total: tickets.length,
    draft: tickets.filter(t => t.status === "draft").length,
    pending: tickets.filter(t => t.status === "pending").length,
    approved: tickets.filter(t => t.status === "approved").length,
    invalid: tickets.filter(t => t.validationStatus === "invalid").length,
  }), [tickets]);

  // Generate ticket with AI
  const handleAIGenerate = useCallback(() => {
    if (!selectedTemplate) return;
    setIsGenerating(true);
    setTimeout(() => {
      const newTicket: GeneratedTicket = {
        id: `TK-${String(tickets.length + 1).padStart(3, "0")}`,
        type: selectedTemplate.type,
        title: `AI生成的${selectedTemplate.name}`,
        ticketNumber: `${selectedTemplate.type === "work_ticket" ? "GZP" : selectedTemplate.type === "switching_order" ? "DZP" : "CZP"}-2024-${String(Math.floor(Math.random() * 1000)).padStart(4, "0")}`,
        status: "draft",
        validationStatus: "unchecked",
        createdAt: new Date().toISOString(),
        updatedAt: new Date().toISOString(),
        createdBy: "AI助手",
        data: {},
        validationErrors: [],
        validationWarnings: [],
      };
      setTickets(prev => [newTicket, ...prev]);
      setSelectedTicket(newTicket);
      setIsCreating(false);
      setSelectedTemplate(null);
      setIsGenerating(false);
    }, 2000);
  }, [selectedTemplate, tickets.length]);

  // Save ticket field edits
  const handleSaveTicketData = useCallback((ticketId: string, data: Record<string, unknown>) => {
    setTickets((prev) =>
      prev.map((t) =>
        t.id === ticketId
          ? { ...t, data, updatedAt: new Date().toISOString(), validationStatus: "unchecked" as ValidationStatus }
          : t
      )
    );
    if (selectedTicket?.id === ticketId) {
      setSelectedTicket((prev) =>
        prev ? { ...prev, data, updatedAt: new Date().toISOString(), validationStatus: "unchecked" as ValidationStatus } : null
      );
    }
    setIsEditingTicket(false);
  }, [selectedTicket?.id]);

  // Save template
  const handleSaveTemplate = useCallback((template: TicketTemplate) => {
    setTemplates((prev) => {
      const existingIndex = prev.findIndex((t) => t.type === template.type);
      if (existingIndex >= 0) {
        const next = [...prev];
        next[existingIndex] = template;
        return next;
      } else {
        return [...prev, template];
      }
    });
    setIsEditingTemplate(false);
    setEditingTemplateData(null);
  }, []);

  // Validate ticket
  const handleValidate = useCallback((ticket: GeneratedTicket) => {
    const errors: string[] = [];
    const warnings: string[] = [];

    if (Math.random() > 0.7) {
      errors.push("模拟校验错误：缺少必填字段");
    }
    if (Math.random() > 0.5) {
      warnings.push("模拟校验警告：建议补充详细信息");
    }

    const validationStatus: ValidationStatus =
      errors.length > 0 ? "invalid" : warnings.length > 0 ? "warning" : "valid";

    setTickets(prev =>
      prev.map(t =>
        t.id === ticket.id
          ? { ...t, validationStatus, validationErrors: errors, validationWarnings: warnings }
          : t
      )
    );

    if (selectedTicket?.id === ticket.id) {
      setSelectedTicket(prev =>
        prev ? { ...prev, validationStatus, validationErrors: errors, validationWarnings: warnings } : null
      );
    }
  }, [selectedTicket?.id]);

  return (
    <div className="relative min-h-screen">
      {/* Background Effects */}
      <AnimatedGrid
        className="fixed inset-0 z-0"
        opacity={0.02}
        color="rgba(167, 139, 250, VAR)"
        animate={true}
      />
      <div
        className="fixed inset-0 z-0 pointer-events-none"
        style={{
          background: "radial-gradient(ellipse at top, rgba(167, 139, 250, 0.05) 0%, transparent 50%)",
        }}
      />

      <div className="relative z-10 space-y-6 animate-[fadeIn_0.5s_ease-out]">
        {/* Header */}
        <PageHeader
          icon={<FileText className="w-6 h-6" />}
          title={t("title")}
          subtitle={t("subtitle")}
          platform="isdp"
          actions={
            <motion.button
              whileHover={{ scale: 1.05 }}
              whileTap={{ scale: 0.95 }}
              onClick={() => setIsCreating(true)}
              className="btn-primary flex items-center gap-2 bg-purple-500/20 border-purple-500/40 text-purple-400 hover:bg-purple-500/30"
            >
              <Plus className="w-4 h-4" />
              {t("newTicket")}
            </motion.button>
          }
        />

        {/* Summary Stats */}
        <motion.div
          className="grid grid-cols-2 md:grid-cols-5 gap-4"
          variants={containerVariants}
          initial="hidden"
          animate="visible"
        >
          {[
            { label: "总票据", value: summary.total, icon: FileText, color: "text-purple-400", bgColor: "bg-purple-500/10", borderColor: "border-purple-500/30" },
            { label: "草稿", value: summary.draft, icon: Edit3, color: "text-gray-400", bgColor: "bg-gray-500/10", borderColor: "border-gray-500/30" },
            { label: "待审批", value: summary.pending, icon: Clock, color: "text-yellow-400", bgColor: "bg-yellow-500/10", borderColor: "border-yellow-500/30" },
            { label: "已批准", value: summary.approved, icon: CheckCircle, color: "text-green-400", bgColor: "bg-green-500/10", borderColor: "border-green-500/30" },
            { label: "校验失败", value: summary.invalid, icon: XCircle, color: "text-red-400", bgColor: "bg-red-500/10", borderColor: "border-red-500/30" },
          ].map((stat, index) => (
            <motion.div
              key={stat.label}
              variants={itemVariants}
              className={`panel p-4 border ${stat.borderColor} ${stat.bgColor} hover:scale-105 transition-transform cursor-pointer`}
            >
              <div className="flex items-center justify-between">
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
                <motion.div
                  key="tickets"
                  initial={{ opacity: 0, x: -20 }}
                  animate={{ opacity: 1, x: 0 }}
                  exit={{ opacity: 0, x: 20 }}
                  className="space-y-4"
                >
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
                      <select
                        value={statusFilter}
                        onChange={(e) => setStatusFilter(e.target.value as TicketStatus | "all")}
                        className="input-sm bg-grid-surface border-grid-border/50 focus:border-purple-500/50"
                      >
                        <option value="all">全部状态</option>
                        <option value="draft">草稿</option>
                        <option value="pending">待审批</option>
                        <option value="approved">已批准</option>
                        <option value="rejected">已驳回</option>
                        <option value="completed">已完成</option>
                      </select>
                      <select
                        value={typeFilter}
                        onChange={(e) => setTypeFilter(e.target.value as TicketType | "all")}
                        className="input-sm bg-grid-surface border-grid-border/50 focus:border-purple-500/50"
                      >
                        <option value="all">全部类型</option>
                        <option value="work_ticket">工作票</option>
                        <option value="switching_order">倒闸票</option>
                        <option value="operation_ticket">操作票</option>
                      </select>
                    </div>
                  </div>

                  {/* Tickets Grid */}
                  <motion.div
                    className="grid grid-cols-1 md:grid-cols-2 gap-4"
                    variants={containerVariants}
                    initial="hidden"
                    animate="visible"
                  >
                    {filteredTickets.map((ticket) => (
                      <motion.div key={ticket.id} variants={itemVariants}>
                        <TicketCard
                          ticket={ticket}
                          onView={() => setSelectedTicket(ticket)}
                          onEdit={() => {
                            setSelectedTicket(ticket);
                            setIsEditingTicket(true);
                          }}
                          isSelected={selectedTicket?.id === ticket.id}
                        />
                      </motion.div>
                    ))}
                  </motion.div>

                  {filteredTickets.length === 0 && (
                    <motion.div
                      className="panel p-12 text-center"
                      initial={{ opacity: 0, scale: 0.9 }}
                      animate={{ opacity: 1, scale: 1 }}
                    >
                      <FileText className="w-12 h-12 text-grid-dim mx-auto mb-4" />
                      <p className="text-grid-muted">没有找到匹配的票据</p>
                    </motion.div>
                  )}
                </motion.div>
              )}

              {activeTab === "templates" && (
                <motion.div
                  key="templates"
                  initial={{ opacity: 0, x: -20 }}
                  animate={{ opacity: 1, x: 0 }}
                  exit={{ opacity: 0, x: 20 }}
                  className="space-y-4"
                >
                  <div className="flex items-center justify-between">
                    <h3 className="text-sm font-semibold text-grid-text">可用模板</h3>
                    <motion.button
                      whileHover={{ scale: 1.05 }}
                      whileTap={{ scale: 0.95 }}
                      onClick={() => {
                        setEditingTemplateData(null);
                        setIsEditingTemplate(true);
                      }}
                      className="btn-sm btn-primary flex items-center gap-1 bg-purple-500/20 border-purple-500/40 text-purple-400"
                    >
                      <Plus className="w-3 h-3" />
                      新建模板
                    </motion.button>
                  </div>
                  <motion.div
                    className="grid gap-4"
                    variants={containerVariants}
                    initial="hidden"
                    animate="visible"
                  >
                    {templates.map((template, index) => (
                      <motion.div key={template.type} className="relative group" variants={itemVariants}>
                        <TemplateCard
                          template={template}
                          onSelect={() => {
                            setSelectedTemplate(template);
                            setIsCreating(true);
                          }}
                        />
                        <motion.button
                          whileHover={{ scale: 1.1 }}
                          whileTap={{ scale: 0.9 }}
                          onClick={(e) => {
                            e.stopPropagation();
                            setEditingTemplateData(template);
                            setIsEditingTemplate(true);
                          }}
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
                <motion.div
                  key="rules"
                  initial={{ opacity: 0, x: -20 }}
                  animate={{ opacity: 1, x: 0 }}
                  exit={{ opacity: 0, x: 20 }}
                  className="panel p-5"
                >
                  <h3 className="text-sm font-semibold text-grid-text mb-4 flex items-center gap-2">
                    <Shield className="w-4 h-4 text-purple-400" />
                    票据校验规则
                  </h3>
                  <motion.div
                    className="space-y-3"
                    variants={containerVariants}
                    initial="hidden"
                    animate="visible"
                  >
                    {validationRules.map((rule, index) => (
                      <motion.div
                        key={rule.id}
                        variants={itemVariants}
                        className={`p-4 rounded-xl border transition-all ${
                          rule.enabled
                            ? "bg-grid-surface/50 border-grid-border/40 hover:border-purple-500/30"
                            : "bg-grid-surface/20 border-grid-border/20 opacity-60"
                        }`}
                      >
                        <div className="flex items-center justify-between">
                          <div className="flex items-center gap-3">
                            <motion.div
                              className={`w-2 h-2 rounded-full ${
                                rule.enabled ? (rule.severity === "error" ? "bg-red-400" : "bg-yellow-400") : "bg-grid-muted"
                              }`}
                              animate={rule.enabled ? { scale: [1, 1.2, 1] } : undefined}
                              transition={{ duration: 2, repeat: Infinity }}
                            />
                            <span className="text-sm font-medium text-grid-text">{rule.name}</span>
                            <span className={`px-2 py-0.5 text-xs rounded ${
                              rule.severity === "error"
                                ? "bg-red-500/20 text-red-400"
                                : "bg-yellow-500/20 text-yellow-400"
                            }`}>
                              {rule.severity === "error" ? "错误" : "警告"}
                            </span>
                            <span className="px-2 py-0.5 text-xs rounded bg-grid-border/30 text-grid-muted">
                              {rule.category}
                            </span>
                          </div>
                          <label className="relative inline-flex items-center cursor-pointer">
                            <input
                              type="checkbox"
                              checked={rule.enabled}
                              onChange={() => {
                                setValidationRules((rules) =>
                                  rules.map((r) =>
                                    r.id === rule.id ? { ...r, enabled: !r.enabled } : r
                                  )
                                );
                              }}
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
                  style={{
                    boxShadow: "0 0 30px rgba(167, 139, 250, 0.1)",
                  }}
                >
                  <div className="flex items-center justify-between mb-4">
                    <h3 className="text-sm font-semibold text-grid-text">
                      {isEditingTicket ? "编辑票据" : "票据详情"}
                    </h3>
                    <motion.button
                      whileHover={{ scale: 1.1 }}
                      whileTap={{ scale: 0.9 }}
                      onClick={() => {
                        setSelectedTicket(null);
                        setIsEditingTicket(false);
                      }}
                      className="text-xs text-grid-muted hover:text-grid-text"
                    >
                      关闭
                    </motion.button>
                  </div>

                  {isEditingTicket && (
                    <FieldEditForm
                      ticket={selectedTicket}
                      template={templates.find((t) => t.type === selectedTicket.type) || templates[0]}
                      onSave={(data) => handleSaveTicketData(selectedTicket.id, data)}
                      onCancel={() => setIsEditingTicket(false)}
                    />
                  )}

                  {!isEditingTicket && (
                    <div className="space-y-4">
                      {/* Status Flow Timeline */}
                      <StatusFlowTimeline currentStatus={selectedTicket.status} />

                      {/* Header Info */}
                      <div className="flex items-center gap-2 flex-wrap">
                        <TicketTypeBadge type={selectedTicket.type} />
                        <StatusBadge status={selectedTicket.status} animated={selectedTicket.status === "pending"} />
                        <ValidationBadge status={selectedTicket.validationStatus} />
                      </div>

                      <div>
                        <div className="text-xs text-grid-muted mb-1">票据编号</div>
                        <div className="text-sm font-mono text-grid-text">{selectedTicket.ticketNumber}</div>
                      </div>

                      <div>
                        <div className="text-xs text-grid-muted mb-1">标题</div>
                        <div className="text-sm text-grid-text">{selectedTicket.title}</div>
                      </div>

                      <div className="grid grid-cols-2 gap-4">
                        <div>
                          <div className="text-xs text-grid-muted mb-1">创建人</div>
                          <div className="text-sm text-grid-text flex items-center gap-1">
                            <User className="w-3 h-3" />
                            {selectedTicket.createdBy}
                          </div>
                        </div>
                        {selectedTicket.approvedBy && (
                          <div>
                            <div className="text-xs text-grid-muted mb-1">审批人</div>
                            <div className="text-sm text-grid-text flex items-center gap-1">
                              <CheckCircle className="w-3 h-3 text-green-400" />
                              {selectedTicket.approvedBy}
                            </div>
                          </div>
                        )}
                      </div>

                      <div className="grid grid-cols-2 gap-4">
                        <div>
                          <div className="text-xs text-grid-muted mb-1">创建时间</div>
                          <div className="text-sm text-grid-text">
                            {new Date(selectedTicket.createdAt).toLocaleString()}
                          </div>
                        </div>
                        <div>
                          <div className="text-xs text-grid-muted mb-1">更新时间</div>
                          <div className="text-sm text-grid-text">
                            {new Date(selectedTicket.updatedAt).toLocaleString()}
                          </div>
                        </div>
                      </div>

                      {/* Validation Results */}
                      {selectedTicket.validationErrors.length > 0 && (
                        <motion.div
                          className="p-3 rounded-lg bg-red-500/10 border border-red-500/30"
                          initial={{ opacity: 0, y: 10 }}
                          animate={{ opacity: 1, y: 0 }}
                        >
                          <div className="text-xs font-semibold text-red-400 mb-2 flex items-center gap-1">
                            <XCircle className="w-3 h-3" />
                            校验错误
                          </div>
                          <ul className="space-y-1">
                            {selectedTicket.validationErrors.map((error, idx) => (
                              <li key={idx} className="text-xs text-red-300">• {error}</li>
                            ))}
                          </ul>
                        </motion.div>
                      )}

                      {selectedTicket.validationWarnings.length > 0 && (
                        <motion.div
                          className="p-3 rounded-lg bg-yellow-500/10 border border-yellow-500/30"
                          initial={{ opacity: 0, y: 10 }}
                          animate={{ opacity: 1, y: 0 }}
                        >
                          <div className="text-xs font-semibold text-yellow-400 mb-2 flex items-center gap-1">
                            <AlertTriangle className="w-3 h-3" />
                            校验警告
                          </div>
                          <ul className="space-y-1">
                            {selectedTicket.validationWarnings.map((warning, idx) => (
                              <li key={idx} className="text-xs text-yellow-300">• {warning}</li>
                            ))}
                          </ul>
                        </motion.div>
                      )}

                      {/* Data Fields */}
                      {Object.keys(selectedTicket.data).length > 0 && (
                        <div>
                          <div className="text-xs text-grid-muted mb-2">票据内容</div>
                          <div className="space-y-2">
                            {Object.entries(selectedTicket.data).map(([key, value]) => (
                              <div key={key} className="p-2 rounded bg-grid-surface/50 border border-grid-border/30">
                                <div className="text-xs text-grid-dim mb-1">{key}</div>
                                <div className="text-xs text-grid-text whitespace-pre-wrap">
                                  {String(value)}
                                </div>
                              </div>
                            ))}
                          </div>
                        </div>
                      )}

                      {/* Actions */}
                      <div className="flex flex-wrap gap-2 pt-4 border-t border-grid-border/30">
                        <motion.button
                          whileHover={{ scale: 1.05 }}
                          whileTap={{ scale: 0.95 }}
                          onClick={() => handleValidate(selectedTicket)}
                          className="btn-sm btn-secondary flex items-center gap-1"
                        >
                          <FileCheck className="w-3 h-3" />
                          校验
                        </motion.button>
                        <motion.button
                          whileHover={{ scale: 1.05 }}
                          whileTap={{ scale: 0.95 }}
                          onClick={() => setIsEditingTicket(true)}
                          className="btn-sm btn-secondary flex items-center gap-1"
                        >
                          <Edit3 className="w-3 h-3" />
                          编辑
                        </motion.button>
                        <motion.button
                          whileHover={{ scale: 1.05 }}
                          whileTap={{ scale: 0.95 }}
                          className="btn-sm btn-secondary flex items-center gap-1"
                        >
                          <Copy className="w-3 h-3" />
                          复制
                        </motion.button>
                        <motion.button
                          whileHover={{ scale: 1.05 }}
                          whileTap={{ scale: 0.95 }}
                          onClick={() => {
                            const template = templates.find((t) => t.type === selectedTicket.type);
                            generateTicketPDF(selectedTicket, template);
                          }}
                          className="btn-sm btn-secondary flex items-center gap-1"
                        >
                          <Printer className="w-3 h-3" />
                          打印/PDF
                        </motion.button>
                        <motion.button
                          whileHover={{ scale: 1.05 }}
                          whileTap={{ scale: 0.95 }}
                          onClick={() => {
                            const ticketData = {
                              ...selectedTicket,
                              exportedAt: new Date().toISOString(),
                            };
                            const blob = new Blob(
                              [JSON.stringify(ticketData, null, 2)],
                              { type: "application/json" }
                            );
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
                          <Download className="w-3 h-3" />
                          导出JSON
                        </motion.button>
                        {selectedTicket.status === "draft" && (
                          <motion.button
                            whileHover={{ scale: 1.05 }}
                            whileTap={{ scale: 0.95 }}
                            className="btn-sm btn-primary flex items-center gap-1 bg-purple-500/20 border-purple-500/40 text-purple-400"
                          >
                            <Send className="w-3 h-3" />
                            提交审批
                          </motion.button>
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
              style={{
                background: "linear-gradient(135deg, rgba(167, 139, 250, 0.05) 0%, rgba(139, 92, 246, 0.02) 100%)",
              }}
            >
              <h3 className="text-sm font-semibold text-grid-text mb-4 flex items-center gap-2">
                <motion.div
                  animate={{ rotate: [0, 360] }}
                  transition={{ duration: 8, repeat: Infinity, ease: "linear" }}
                >
                  <Sparkles className="w-4 h-4 text-purple-400" />
                </motion.div>
                AI 票据助手
              </h3>
              <p className="text-xs text-grid-muted mb-4">
                利用AI自动生成符合规范的票据内容，减少人工填写工作量
              </p>
              <div className="space-y-3">
                <motion.button
                  whileHover={{ scale: 1.02, boxShadow: "0 0 20px rgba(167, 139, 250, 0.3)" }}
                  whileTap={{ scale: 0.98 }}
                  onClick={() => setIsCreating(true)}
                  className="w-full btn-secondary flex items-center justify-center gap-2 py-3 border-purple-500/30 hover:border-purple-500/50"
                >
                  <FilePlus className="w-4 h-4 text-purple-400" />
                  AI 生成新票据
                </motion.button>
                <motion.button
                  whileHover={{ scale: 1.02 }}
                  whileTap={{ scale: 0.98 }}
                  className="w-full btn-secondary flex items-center justify-center gap-2 py-3"
                >
                  <RefreshCw className="w-4 h-4" />
                  智能补全当前票据
                </motion.button>
              </div>
            </motion.div>

            {/* Quick Stats */}
            <motion.div
              className="panel p-5"
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.4 }}
            >
              <h3 className="text-sm font-semibold text-grid-text mb-4 flex items-center gap-2">
                <Tag className="w-4 h-4 text-purple-400" />
                快速筛选
              </h3>
              <div className="grid grid-cols-2 gap-2">
                {[
                  { label: "我的草稿", count: summary.draft, onClick: () => { setStatusFilter("draft"); setActiveTab("tickets"); } },
                  { label: "待我审批", count: 2, onClick: () => { setStatusFilter("pending"); setActiveTab("tickets"); } },
                  { label: "校验失败", count: summary.invalid, onClick: () => { setActiveTab("tickets"); } },
                  { label: "本周创建", count: 8, onClick: () => { setActiveTab("tickets"); } },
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
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              className="fixed inset-0 z-50 flex items-center justify-center p-6 bg-black/60 backdrop-blur-sm"
            >
              <motion.div
                initial={{ scale: 0.9, opacity: 0 }}
                animate={{ scale: 1, opacity: 1 }}
                exit={{ scale: 0.9, opacity: 0 }}
                className="w-full max-w-2xl bg-grid-panel rounded-2xl border border-purple-500/30 shadow-2xl overflow-hidden"
                style={{
                  boxShadow: "0 0 60px rgba(167, 139, 250, 0.2)",
                }}
              >
                <div className="p-6 border-b border-grid-border/30 bg-gradient-to-r from-purple-500/10 to-transparent">
                  <h2 className="text-lg font-display font-bold text-grid-text flex items-center gap-2">
                    <Zap className="w-5 h-5 text-purple-400" />
                    {selectedTemplate ? `新建 ${selectedTemplate.name}` : "选择票据类型"}
                  </h2>
                </div>

                <div className="p-6">
                  {!selectedTemplate ? (
                    <motion.div
                      className="space-y-4"
                      variants={containerVariants}
                      initial="hidden"
                      animate="visible"
                    >
                      {templates.map((template, index) => (
                        <motion.div key={template.type} variants={itemVariants}>
                          <TemplateCard
                            template={template}
                            onSelect={() => setSelectedTemplate(template)}
                          />
                        </motion.div>
                      ))}
                    </motion.div>
                  ) : (
                    <div className="space-y-6">
                      <div className="p-4 rounded-xl bg-grid-surface/50 border border-purple-500/30">
                        <div className="flex items-center gap-3 mb-2">
                          <TicketTypeBadge type={selectedTemplate.type} />
                          <span className="text-sm font-semibold text-grid-text">
                            {selectedTemplate.name}
                          </span>
                        </div>
                        <p className="text-xs text-grid-muted">{selectedTemplate.description}</p>
                      </div>

                      <div className="space-y-4">
                        <p className="text-sm text-grid-muted">选择创建方式：</p>
                        <div className="grid grid-cols-2 gap-4">
                          <motion.button
                            whileHover={{ scale: 1.02, boxShadow: "0 0 30px rgba(167, 139, 250, 0.4)" }}
                            whileTap={{ scale: 0.98 }}
                            onClick={handleAIGenerate}
                            disabled={isGenerating}
                            className="p-4 rounded-xl bg-purple-500/10 border border-purple-500/30 hover:border-purple-500/50 transition-all text-left"
                          >
                            <motion.div
                              animate={isGenerating ? { rotate: 360 } : undefined}
                              transition={isGenerating ? { duration: 2, repeat: Infinity, ease: "linear" } : undefined}
                            >
                              <Sparkles className={`w-6 h-6 text-purple-400 mb-2`} />
                            </motion.div>
                            <div className="text-sm font-semibold text-grid-text mb-1">
                              {isGenerating ? "生成中..." : "AI 智能生成"}
                            </div>
                            <p className="text-xs text-grid-muted">
                              根据场景自动生成票据内容
                            </p>
                          </motion.button>
                          <motion.button
                            whileHover={{ scale: 1.02 }}
                            whileTap={{ scale: 0.98 }}
                            onClick={() => {
                              setIsCreating(false);
                              setSelectedTemplate(null);
                            }}
                            className="p-4 rounded-xl bg-grid-surface/50 border border-grid-border/40 hover:border-purple-500/40 transition-all text-left"
                          >
                            <Edit3 className="w-6 h-6 text-purple-400 mb-2" />
                            <div className="text-sm font-semibold text-grid-text mb-1">
                              手动填写
                            </div>
                            <p className="text-xs text-grid-muted">
                              逐项填写票据内容
                            </p>
                          </motion.button>
                        </div>
                      </div>
                    </div>
                  )}
                </div>

                <div className="p-6 border-t border-grid-border/30 flex justify-end gap-3 bg-grid-surface/30">
                  {selectedTemplate && (
                    <motion.button
                      whileHover={{ scale: 1.02 }}
                      whileTap={{ scale: 0.98 }}
                      onClick={() => setSelectedTemplate(null)}
                      className="btn-secondary"
                    >
                      返回
                    </motion.button>
                  )}
                  <motion.button
                    whileHover={{ scale: 1.02 }}
                    whileTap={{ scale: 0.98 }}
                    onClick={() => {
                      setIsCreating(false);
                      setSelectedTemplate(null);
                    }}
                    className="btn-secondary"
                  >
                    取消
                  </motion.button>
                </div>
              </motion.div>
            </motion.div>
          )}
        </AnimatePresence>

        {/* Template Editor Modal */}
        <AnimatePresence>
          {isEditingTemplate && (
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              className="fixed inset-0 z-50 flex items-center justify-center p-6 bg-black/60 backdrop-blur-sm"
            >
              <motion.div
                initial={{ scale: 0.9, opacity: 0 }}
                animate={{ scale: 1, opacity: 1 }}
                exit={{ scale: 0.9, opacity: 0 }}
                className="w-full max-w-2xl max-h-[90vh] overflow-y-auto bg-grid-panel rounded-2xl border border-purple-500/30 shadow-2xl"
                style={{
                  boxShadow: "0 0 60px rgba(167, 139, 250, 0.2)",
                }}
              >
                <div className="p-6 border-b border-grid-border/30 bg-gradient-to-r from-purple-500/10 to-transparent sticky top-0 z-10">
                  <h2 className="text-lg font-display font-bold text-grid-text">
                    {editingTemplateData ? `编辑模板: ${editingTemplateData.name}` : "创建新模板"}
                  </h2>
                </div>
                <div className="p-6">
                  <TemplateEditor
                    template={editingTemplateData}
                    onSave={handleSaveTemplate}
                    onCancel={() => {
                      setIsEditingTemplate(false);
                      setEditingTemplateData(null);
                    }}
                  />
                </div>
              </motion.div>
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </div>
  );
};

export default TicketManager;
