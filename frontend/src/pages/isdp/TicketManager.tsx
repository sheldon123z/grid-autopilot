// ============================================
// TicketManager - ISDP Ticket Generation System
// ============================================
// Work tickets, switching orders, operation tickets
// Template management, validation, and export
// ============================================

import { useState, useEffect, useMemo, useCallback } from "react";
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
} from "lucide-react";
import { useTranslation } from "../../hooks/useTranslation";
import { PageHeader } from "../../components/ui/PageHeader";

// ============================================
// PDF Export Utility
// ============================================

const generateTicketPDF = (ticket: GeneratedTicket, template: TicketTemplate | undefined) => {
  // Generate HTML content for the ticket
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
        * {
          margin: 0;
          padding: 0;
          box-sizing: border-box;
        }
        body {
          font-family: "SimSun", "宋体", serif;
          font-size: 12pt;
          line-height: 1.6;
          padding: 20mm;
          color: #000;
        }
        .header {
          text-align: center;
          margin-bottom: 20px;
          padding-bottom: 10px;
          border-bottom: 2px solid #000;
        }
        .title {
          font-size: 18pt;
          font-weight: bold;
          margin-bottom: 10px;
        }
        .ticket-number {
          font-size: 14pt;
          color: #333;
        }
        .section {
          margin-bottom: 15px;
        }
        .section-title {
          font-weight: bold;
          font-size: 11pt;
          background-color: #f0f0f0;
          padding: 5px 10px;
          margin-bottom: 8px;
          border-left: 3px solid #333;
        }
        .info-row {
          display: flex;
          margin-bottom: 8px;
          padding: 5px 10px;
        }
        .info-label {
          width: 120px;
          font-weight: bold;
          flex-shrink: 0;
        }
        .info-value {
          flex: 1;
          border-bottom: 1px solid #ccc;
          padding-left: 10px;
        }
        .content-box {
          border: 1px solid #ccc;
          padding: 10px;
          margin: 5px 10px;
          min-height: 60px;
          white-space: pre-wrap;
        }
        .footer {
          margin-top: 30px;
          padding-top: 15px;
          border-top: 1px solid #ccc;
        }
        .signature-row {
          display: flex;
          justify-content: space-between;
          margin-top: 20px;
        }
        .signature-box {
          width: 30%;
          text-align: center;
        }
        .signature-line {
          border-bottom: 1px solid #000;
          height: 40px;
          margin-bottom: 5px;
        }
        .status-badge {
          display: inline-block;
          padding: 2px 8px;
          background-color: #e0e0e0;
          border-radius: 3px;
          font-size: 10pt;
        }
        .validation-box {
          background-color: #fff3cd;
          border: 1px solid #ffc107;
          padding: 10px;
          margin: 10px;
          border-radius: 4px;
        }
        .validation-error {
          background-color: #f8d7da;
          border-color: #f5c6cb;
        }
        @media print {
          body { padding: 10mm; }
          .no-print { display: none; }
        }
      </style>
    </head>
    <body>
      <div class="header">
        <div class="title">${typeLabels[ticket.type]}</div>
        <div class="ticket-number">票据编号: ${ticket.ticketNumber}</div>
      </div>

      <div class="section">
        <div class="section-title">基本信息</div>
        <div class="info-row">
          <span class="info-label">票据标题:</span>
          <span class="info-value">${ticket.title}</span>
        </div>
        <div class="info-row">
          <span class="info-label">当前状态:</span>
          <span class="info-value"><span class="status-badge">${statusLabels[ticket.status]}</span></span>
        </div>
        <div class="info-row">
          <span class="info-label">创建人:</span>
          <span class="info-value">${ticket.createdBy}</span>
        </div>
        <div class="info-row">
          <span class="info-label">创建时间:</span>
          <span class="info-value">${new Date(ticket.createdAt).toLocaleString("zh-CN")}</span>
        </div>
        ${ticket.approvedBy ? `
        <div class="info-row">
          <span class="info-label">审批人:</span>
          <span class="info-value">${ticket.approvedBy}</span>
        </div>
        ` : ""}
      </div>

      <div class="section">
        <div class="section-title">票据内容</div>
        ${Object.entries(ticket.data).map(([key, value]) => `
          <div class="info-row">
            <span class="info-label">${fieldLabels[key] || key}:</span>
            <span class="info-value">${String(value)}</span>
          </div>
        `).join("")}
        ${Object.keys(ticket.data).length === 0 ? `
          <div class="content-box" style="color: #999;">暂无内容</div>
        ` : ""}
      </div>

      ${ticket.validationErrors.length > 0 ? `
      <div class="section">
        <div class="section-title">校验错误</div>
        <div class="validation-box validation-error">
          ${ticket.validationErrors.map((e) => `<div>• ${e}</div>`).join("")}
        </div>
      </div>
      ` : ""}

      ${ticket.validationWarnings.length > 0 ? `
      <div class="section">
        <div class="section-title">校验警告</div>
        <div class="validation-box">
          ${ticket.validationWarnings.map((w) => `<div>• ${w}</div>`).join("")}
        </div>
      </div>
      ` : ""}

      <div class="footer">
        <div class="signature-row">
          <div class="signature-box">
            <div class="signature-line"></div>
            <div>工作负责人签字</div>
          </div>
          <div class="signature-box">
            <div class="signature-line"></div>
            <div>值班负责人签字</div>
          </div>
          <div class="signature-box">
            <div class="signature-line"></div>
            <div>审批人签字</div>
          </div>
        </div>
        <div style="text-align: right; margin-top: 20px; font-size: 10pt; color: #666;">
          打印时间: ${new Date().toLocaleString("zh-CN")}
        </div>
      </div>
    </body>
    </html>
  `;

  // Open in new window and trigger print
  const printWindow = window.open("", "_blank");
  if (printWindow) {
    printWindow.document.write(htmlContent);
    printWindow.document.close();
    printWindow.focus();
    // Wait for content to load before printing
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
// Mock Data Generators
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
  {
    id: "VR-001",
    name: "必填字段检查",
    description: "检查所有必填字段是否已填写",
    category: "完整性",
    enabled: true,
    severity: "error",
  },
  {
    id: "VR-002",
    name: "安全措施校验",
    description: "检查安全措施是否符合规范要求",
    category: "安全性",
    enabled: true,
    severity: "error",
  },
  {
    id: "VR-003",
    name: "人员资质检查",
    description: "检查工作人员是否具备相应资质",
    category: "合规性",
    enabled: true,
    severity: "error",
  },
  {
    id: "VR-004",
    name: "时间冲突检查",
    description: "检查是否与其他工作票时间冲突",
    category: "调度",
    enabled: true,
    severity: "warning",
  },
  {
    id: "VR-005",
    name: "设备状态检查",
    description: "检查涉及设备的当前运行状态",
    category: "设备",
    enabled: true,
    severity: "warning",
  },
  {
    id: "VR-006",
    name: "操作顺序校验",
    description: "检查倒闸操作顺序是否正确",
    category: "操作",
    enabled: true,
    severity: "error",
  },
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

const StatusBadge = ({ status }: { status: TicketStatus }) => {
  const config = {
    draft: { label: "草稿", icon: Edit3, color: "bg-gray-500/20 border-gray-500/40 text-gray-400" },
    pending: { label: "待审批", icon: Clock, color: "bg-yellow-500/20 border-yellow-500/40 text-yellow-400" },
    approved: { label: "已批准", icon: CheckCircle, color: "bg-green-500/20 border-green-500/40 text-green-400" },
    rejected: { label: "已驳回", icon: XCircle, color: "bg-red-500/20 border-red-500/40 text-red-400" },
    completed: { label: "已完成", icon: FileCheck, color: "bg-blue-500/20 border-blue-500/40 text-blue-400" },
    cancelled: { label: "已取消", icon: Trash2, color: "bg-gray-500/20 border-gray-500/40 text-gray-500" },
  };
  const c = config[status];
  const Icon = c.icon;
  return (
    <span className={`inline-flex items-center gap-1 px-2 py-0.5 text-xs font-medium rounded border ${c.color}`}>
      <Icon className="w-3 h-3" />
      {c.label}
    </span>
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
    <div
      onClick={onSelect}
      className="p-4 rounded-xl bg-grid-surface/50 border border-grid-border/40 hover:border-grid-accent/40 hover:bg-grid-accent/5 transition-all cursor-pointer group"
    >
      <div className="flex items-start gap-3">
        <div className="p-2 rounded-lg bg-grid-accent/10 border border-grid-accent/20 group-hover:bg-grid-accent/20 transition-colors">
          <Icon className="w-5 h-5 text-grid-accent" />
        </div>
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 mb-1">
            <h4 className="text-sm font-semibold text-grid-text">{template.name}</h4>
            <TicketTypeBadge type={template.type} />
          </div>
          <p className="text-xs text-grid-muted line-clamp-2">{template.description}</p>
          <div className="flex items-center gap-2 mt-2 text-xs text-grid-dim">
            <span>{template.fields.length} 个字段</span>
            <span>•</span>
            <span>{template.fields.filter(f => f.required).length} 个必填</span>
          </div>
        </div>
        <ChevronRight className="w-4 h-4 text-grid-muted group-hover:text-grid-accent transition-colors" />
      </div>
    </div>
  );
};

// Field Edit Form Component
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
    // Clear error when field is modified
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
    <div className="space-y-4">
      <div className="text-sm font-semibold text-grid-text mb-4 flex items-center gap-2">
        <Edit3 className="w-4 h-4 text-grid-accent" />
        编辑票据字段
      </div>

      <div className="max-h-96 overflow-y-auto pr-2 space-y-4">
        {template.fields.map((field) => (
          <div key={field.name} className="space-y-1">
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
                className={`input text-sm ${errors[field.name] ? "border-red-500/50" : ""}`}
              />
            )}

            {field.type === "textarea" && (
              <textarea
                value={(formData[field.name] as string) || ""}
                onChange={(e) => handleFieldChange(field.name, e.target.value)}
                placeholder={field.placeholder || `请输入${field.label}`}
                rows={3}
                className={`input text-sm resize-none ${errors[field.name] ? "border-red-500/50" : ""}`}
              />
            )}

            {field.type === "date" && (
              <input
                type="datetime-local"
                value={(formData[field.name] as string) || ""}
                onChange={(e) => handleFieldChange(field.name, e.target.value)}
                className={`input text-sm ${errors[field.name] ? "border-red-500/50" : ""}`}
              />
            )}

            {field.type === "select" && (
              <select
                value={(formData[field.name] as string) || ""}
                onChange={(e) => handleFieldChange(field.name, e.target.value)}
                className={`input text-sm ${errors[field.name] ? "border-red-500/50" : ""}`}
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
                className={`input text-sm ${errors[field.name] ? "border-red-500/50" : ""}`}
              />
            )}

            {field.type === "checkbox" && (
              <label className="flex items-center gap-2 cursor-pointer">
                <input
                  type="checkbox"
                  checked={(formData[field.name] as boolean) || false}
                  onChange={(e) => handleFieldChange(field.name, e.target.checked)}
                  className="w-4 h-4 rounded border-grid-border bg-grid-surface text-grid-accent focus:ring-grid-accent/50"
                />
                <span className="text-sm text-grid-text">{field.placeholder || field.label}</span>
              </label>
            )}

            {errors[field.name] && (
              <p className="text-xs text-red-400">{errors[field.name]}</p>
            )}
          </div>
        ))}
      </div>

      <div className="flex justify-end gap-2 pt-4 border-t border-grid-border/30">
        <button onClick={onCancel} className="btn-sm btn-secondary">
          取消
        </button>
        <button onClick={handleSubmit} className="btn-sm btn-primary flex items-center gap-1">
          <CheckCircle className="w-3 h-3" />
          保存
        </button>
      </div>
    </div>
  );
};

// Template Editor Component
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
    template || {
      type: "work_ticket",
      name: "",
      description: "",
      fields: [],
    }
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
      fields: prev.fields.map((f, i) =>
        i === index ? { ...f, ...updates } : f
      ),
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
    <div className="space-y-4">
      <div className="text-sm font-semibold text-grid-text mb-4 flex items-center gap-2">
        <FilePlus className="w-4 h-4 text-grid-accent" />
        {template ? "编辑模板" : "创建模板"}
      </div>

      {/* Basic Info */}
      <div className="space-y-3">
        <div>
          <label className="text-xs font-medium text-grid-muted">模板名称 *</label>
          <input
            type="text"
            value={editingTemplate.name}
            onChange={(e) => setEditingTemplate((prev) => ({ ...prev, name: e.target.value }))}
            placeholder="请输入模板名称"
            className="input text-sm mt-1"
          />
        </div>

        <div>
          <label className="text-xs font-medium text-grid-muted">模板类型 *</label>
          <select
            value={editingTemplate.type}
            onChange={(e) => setEditingTemplate((prev) => ({ ...prev, type: e.target.value as TicketType }))}
            className="input text-sm mt-1"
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
            className="input text-sm mt-1 resize-none"
          />
        </div>
      </div>

      {/* Fields List */}
      <div className="border-t border-grid-border/30 pt-4">
        <div className="flex items-center justify-between mb-3">
          <span className="text-xs font-medium text-grid-muted">
            模板字段 ({editingTemplate.fields.length})
          </span>
          <button
            onClick={addField}
            className="btn-sm btn-secondary flex items-center gap-1 text-xs"
          >
            <Plus className="w-3 h-3" />
            添加字段
          </button>
        </div>

        <div className="max-h-64 overflow-y-auto pr-2 space-y-2">
          {editingTemplate.fields.map((field, index) => (
            <div
              key={index}
              className={`p-3 rounded-lg border transition-all cursor-pointer ${
                editingFieldIndex === index
                  ? "bg-grid-accent/10 border-grid-accent/40"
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
                    onClick={(e) => {
                      e.stopPropagation();
                      moveField(index, "up");
                    }}
                    disabled={index === 0}
                    className="p-1 text-grid-muted hover:text-grid-text disabled:opacity-30"
                  >
                    ↑
                  </button>
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      moveField(index, "down");
                    }}
                    disabled={index === editingTemplate.fields.length - 1}
                    className="p-1 text-grid-muted hover:text-grid-text disabled:opacity-30"
                  >
                    ↓
                  </button>
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      removeField(index);
                    }}
                    className="p-1 text-red-400 hover:text-red-300"
                  >
                    <Trash2 className="w-3 h-3" />
                  </button>
                </div>
              </div>

              {editingFieldIndex === index && (
                <div className="mt-3 pt-3 border-t border-grid-border/30 space-y-3" onClick={(e) => e.stopPropagation()}>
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
                          className="w-4 h-4 rounded border-grid-border bg-grid-surface text-grid-accent"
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
                </div>
              )}
            </div>
          ))}

          {editingTemplate.fields.length === 0 && (
            <div className="text-center py-8 text-grid-dim text-xs">
              暂无字段，点击"添加字段"开始配置
            </div>
          )}
        </div>
      </div>

      <div className="flex justify-end gap-2 pt-4 border-t border-grid-border/30">
        <button onClick={onCancel} className="btn-sm btn-secondary">
          取消
        </button>
        <button
          onClick={() => onSave(editingTemplate)}
          disabled={!editingTemplate.name}
          className="btn-sm btn-primary flex items-center gap-1"
        >
          <CheckCircle className="w-3 h-3" />
          保存模板
        </button>
      </div>
    </div>
  );
};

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
  return (
    <div
      onClick={onView}
      className={`p-4 rounded-xl border transition-all cursor-pointer ${
        isSelected
          ? "bg-grid-accent/10 border-grid-accent/40"
          : "bg-grid-surface/50 border-grid-border/40 hover:border-grid-border"
      }`}
    >
      <div className="flex items-start justify-between mb-3">
        <div className="flex items-center gap-2">
          <TicketTypeBadge type={ticket.type} />
          <span className="text-xs font-mono text-grid-muted">{ticket.ticketNumber}</span>
        </div>
        <StatusBadge status={ticket.status} />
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
        <div className="mt-3 pt-3 border-t border-grid-border/30">
          {ticket.validationErrors.length > 0 && (
            <div className="text-xs text-red-400 mb-1">
              {ticket.validationErrors.length} 个错误
            </div>
          )}
          {ticket.validationWarnings.length > 0 && (
            <div className="text-xs text-yellow-400">
              {ticket.validationWarnings.length} 个警告
            </div>
          )}
        </div>
      )}

      <div className="flex items-center gap-2 mt-3">
        <button
          onClick={(e) => {
            e.stopPropagation();
            onEdit();
          }}
          className="flex-1 btn-sm btn-secondary flex items-center justify-center gap-1"
        >
          <Edit3 className="w-3 h-3" />
          编辑
        </button>
        <button
          onClick={(e) => {
            e.stopPropagation();
            onView();
          }}
          className="flex-1 btn-sm btn-primary flex items-center justify-center gap-1"
        >
          <Eye className="w-3 h-3" />
          查看
        </button>
      </div>
    </div>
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
    // Simulate validation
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
    <div className="space-y-6 animate-[fadeIn_0.5s_ease-out]">
      {/* Header */}
      <PageHeader
        icon={<FileText className="w-6 h-6" />}
        title={t("title")}
        subtitle={t("subtitle")}
        platform="isdp"
        actions={
          <button
            onClick={() => setIsCreating(true)}
            className="btn-primary flex items-center gap-2"
          >
            <Plus className="w-4 h-4" />
            {t("newTicket")}
          </button>
        }
      />

      {/* Summary Stats */}
      <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
        {[
          { label: "总票据", value: summary.total, icon: FileText, color: "text-grid-accent" },
          { label: "草稿", value: summary.draft, icon: Edit3, color: "text-gray-400" },
          { label: "待审批", value: summary.pending, icon: Clock, color: "text-yellow-400" },
          { label: "已批准", value: summary.approved, icon: CheckCircle, color: "text-green-400" },
          { label: "校验失败", value: summary.invalid, icon: XCircle, color: "text-red-400" },
        ].map((stat) => (
          <div key={stat.label} className="panel p-4">
            <div className="flex items-center justify-between">
              <stat.icon className={`w-5 h-5 ${stat.color}`} />
              <span className={`text-2xl font-display font-bold ${stat.color}`}>
                {stat.value}
              </span>
            </div>
            <div className="text-xs text-grid-muted mt-2">{stat.label}</div>
          </div>
        ))}
      </div>

      {/* Tab Navigation */}
      <div className="flex items-center gap-2 p-1 bg-grid-surface/50 rounded-xl border border-grid-border/40">
        {[
          { id: "tickets", label: "票据列表", icon: FileText },
          { id: "templates", label: "票据模板", icon: FilePlus },
          { id: "rules", label: "校验规则", icon: Shield },
        ].map((tab) => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id as typeof activeTab)}
            className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-all ${
              activeTab === tab.id
                ? "bg-grid-accent/20 text-grid-accent border border-grid-accent/30"
                : "text-grid-muted hover:text-grid-text hover:bg-grid-panel/50"
            }`}
          >
            <tab.icon className="w-4 h-4" />
            {tab.label}
          </button>
        ))}
      </div>

      {/* Main Content */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left Panel - List */}
        <div className="lg:col-span-2 space-y-4">
          {activeTab === "tickets" && (
            <>
              {/* Search & Filters */}
              <div className="flex items-center gap-3">
                <div className="relative flex-1">
                  <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-grid-muted" />
                  <input
                    type="text"
                    placeholder="搜索票据标题或编号..."
                    value={searchQuery}
                    onChange={(e) => setSearchQuery(e.target.value)}
                    className="input pl-10"
                  />
                </div>
                <div className="flex items-center gap-2">
                  <Filter className="w-4 h-4 text-grid-muted" />
                  <select
                    value={statusFilter}
                    onChange={(e) => setStatusFilter(e.target.value as TicketStatus | "all")}
                    className="input-sm bg-grid-surface border-grid-border/50"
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
                    className="input-sm bg-grid-surface border-grid-border/50"
                  >
                    <option value="all">全部类型</option>
                    <option value="work_ticket">工作票</option>
                    <option value="switching_order">倒闸票</option>
                    <option value="operation_ticket">操作票</option>
                  </select>
                </div>
              </div>

              {/* Tickets Grid */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {filteredTickets.map((ticket) => (
                  <TicketCard
                    key={ticket.id}
                    ticket={ticket}
                    onView={() => setSelectedTicket(ticket)}
                    onEdit={() => setSelectedTicket(ticket)}
                    isSelected={selectedTicket?.id === ticket.id}
                  />
                ))}
              </div>

              {filteredTickets.length === 0 && (
                <div className="panel p-12 text-center">
                  <FileText className="w-12 h-12 text-grid-dim mx-auto mb-4" />
                  <p className="text-grid-muted">没有找到匹配的票据</p>
                </div>
              )}
            </>
          )}

          {activeTab === "templates" && (
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-semibold text-grid-text">可用模板</h3>
                <button
                  onClick={() => {
                    setEditingTemplateData(null);
                    setIsEditingTemplate(true);
                  }}
                  className="btn-sm btn-primary flex items-center gap-1"
                >
                  <Plus className="w-3 h-3" />
                  新建模板
                </button>
              </div>
              <div className="grid gap-4">
                {templates.map((template) => (
                  <div key={template.type} className="relative group">
                    <TemplateCard
                      template={template}
                      onSelect={() => {
                        setSelectedTemplate(template);
                        setIsCreating(true);
                      }}
                    />
                    <button
                      onClick={(e) => {
                        e.stopPropagation();
                        setEditingTemplateData(template);
                        setIsEditingTemplate(true);
                      }}
                      className="absolute top-3 right-10 p-1.5 rounded-lg bg-grid-surface/80 border border-grid-border/40 text-grid-muted hover:text-grid-accent hover:border-grid-accent/40 opacity-0 group-hover:opacity-100 transition-all"
                      title="编辑模板"
                    >
                      <Edit3 className="w-3 h-3" />
                    </button>
                  </div>
                ))}
              </div>
            </div>
          )}

          {activeTab === "rules" && (
            <div className="panel p-5">
              <h3 className="text-sm font-semibold text-grid-text mb-4 flex items-center gap-2">
                <Shield className="w-4 h-4 text-grid-accent" />
                票据校验规则
              </h3>
              <div className="space-y-3">
                {validationRules.map((rule) => (
                  <div
                    key={rule.id}
                    className={`p-4 rounded-xl border transition-all ${
                      rule.enabled
                        ? "bg-grid-surface/50 border-grid-border/40"
                        : "bg-grid-surface/20 border-grid-border/20 opacity-60"
                    }`}
                  >
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-3">
                        <div
                          className={`w-2 h-2 rounded-full ${
                            rule.enabled ? (rule.severity === "error" ? "bg-red-400" : "bg-yellow-400") : "bg-grid-muted"
                          }`}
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
                        <div className="w-9 h-5 bg-grid-border/50 peer-focus:outline-none rounded-full peer peer-checked:after:translate-x-full rtl:peer-checked:after:-translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:start-[2px] after:bg-white after:rounded-full after:h-4 after:w-4 after:transition-all peer-checked:bg-grid-accent"></div>
                      </label>
                    </div>
                    <p className="text-xs text-grid-muted mt-2 ml-5">{rule.description}</p>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Right Panel - Detail */}
        <div className="space-y-4">
          {/* Selected Ticket Detail */}
          {selectedTicket && (
            <div className="panel p-5 border-l-2 border-l-grid-accent">
              <div className="flex items-center justify-between mb-4">
                <h3 className="text-sm font-semibold text-grid-text">
                  {isEditingTicket ? "编辑票据" : "票据详情"}
                </h3>
                <button
                  onClick={() => {
                    setSelectedTicket(null);
                    setIsEditingTicket(false);
                  }}
                  className="text-xs text-grid-muted hover:text-grid-text"
                >
                  关闭
                </button>
              </div>

              {/* Field Edit Form */}
              {isEditingTicket && (
                <FieldEditForm
                  ticket={selectedTicket}
                  template={templates.find((t) => t.type === selectedTicket.type) || templates[0]}
                  onSave={(data) => handleSaveTicketData(selectedTicket.id, data)}
                  onCancel={() => setIsEditingTicket(false)}
                />
              )}

              {/* Normal Detail View */}
              {!isEditingTicket && (
              <div className="space-y-4">
                {/* Header Info */}
                <div className="flex items-center gap-2 flex-wrap">
                  <TicketTypeBadge type={selectedTicket.type} />
                  <StatusBadge status={selectedTicket.status} />
                  <ValidationBadge status={selectedTicket.validationStatus} />
                </div>

                <div>
                  <div className="text-xs text-grid-muted mb-1">票据编号</div>
                  <div className="text-sm font-mono text-grid-text">
                    {selectedTicket.ticketNumber}
                  </div>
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
                  <div className="p-3 rounded-lg bg-red-500/10 border border-red-500/30">
                    <div className="text-xs font-semibold text-red-400 mb-2 flex items-center gap-1">
                      <XCircle className="w-3 h-3" />
                      校验错误
                    </div>
                    <ul className="space-y-1">
                      {selectedTicket.validationErrors.map((error, idx) => (
                        <li key={idx} className="text-xs text-red-300">• {error}</li>
                      ))}
                    </ul>
                  </div>
                )}

                {selectedTicket.validationWarnings.length > 0 && (
                  <div className="p-3 rounded-lg bg-yellow-500/10 border border-yellow-500/30">
                    <div className="text-xs font-semibold text-yellow-400 mb-2 flex items-center gap-1">
                      <AlertTriangle className="w-3 h-3" />
                      校验警告
                    </div>
                    <ul className="space-y-1">
                      {selectedTicket.validationWarnings.map((warning, idx) => (
                        <li key={idx} className="text-xs text-yellow-300">• {warning}</li>
                      ))}
                    </ul>
                  </div>
                )}

                {/* Data Fields */}
                {Object.keys(selectedTicket.data).length > 0 && (
                  <div>
                    <div className="text-xs text-grid-muted mb-2">票据内容</div>
                    <div className="space-y-2">
                      {Object.entries(selectedTicket.data).map(([key, value]) => (
                        <div key={key} className="p-2 rounded bg-grid-surface/50">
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
                  <button
                    onClick={() => handleValidate(selectedTicket)}
                    className="btn-sm btn-secondary flex items-center gap-1"
                  >
                    <FileCheck className="w-3 h-3" />
                    校验
                  </button>
                  <button
                    onClick={() => setIsEditingTicket(true)}
                    className="btn-sm btn-secondary flex items-center gap-1"
                  >
                    <Edit3 className="w-3 h-3" />
                    编辑
                  </button>
                  <button className="btn-sm btn-secondary flex items-center gap-1">
                    <Copy className="w-3 h-3" />
                    复制
                  </button>
                  <button
                    onClick={() => {
                      const template = templates.find((t) => t.type === selectedTicket.type);
                      generateTicketPDF(selectedTicket, template);
                    }}
                    className="btn-sm btn-secondary flex items-center gap-1"
                  >
                    <Printer className="w-3 h-3" />
                    打印/PDF
                  </button>
                  <button
                    onClick={() => {
                      // Generate and download ticket as JSON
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
                  </button>
                  {selectedTicket.status === "draft" && (
                    <button className="btn-sm btn-primary flex items-center gap-1">
                      <Send className="w-3 h-3" />
                      提交审批
                    </button>
                  )}
                </div>
              </div>
              )}
            </div>
          )}

          {/* AI Assistant */}
          <div className="panel p-5">
            <h3 className="text-sm font-semibold text-grid-text mb-4 flex items-center gap-2">
              <Sparkles className="w-4 h-4 text-purple-400" />
              AI 票据助手
            </h3>
            <p className="text-xs text-grid-muted mb-4">
              利用AI自动生成符合规范的票据内容，减少人工填写工作量
            </p>
            <div className="space-y-3">
              <button
                onClick={() => setIsCreating(true)}
                className="w-full btn-secondary flex items-center justify-center gap-2 py-3"
              >
                <FilePlus className="w-4 h-4" />
                AI 生成新票据
              </button>
              <button className="w-full btn-secondary flex items-center justify-center gap-2 py-3">
                <RefreshCw className="w-4 h-4" />
                智能补全当前票据
              </button>
            </div>
          </div>

          {/* Quick Stats */}
          <div className="panel p-5">
            <h3 className="text-sm font-semibold text-grid-text mb-4 flex items-center gap-2">
              <Tag className="w-4 h-4 text-grid-accent" />
              快速筛选
            </h3>
            <div className="space-y-2">
              {[
                { label: "我的草稿", count: summary.draft, onClick: () => { setStatusFilter("draft"); setActiveTab("tickets"); } },
                { label: "待我审批", count: 2, onClick: () => { setStatusFilter("pending"); setActiveTab("tickets"); } },
                { label: "校验失败", count: summary.invalid, onClick: () => { setActiveTab("tickets"); } },
                { label: "本周创建", count: 8, onClick: () => { setActiveTab("tickets"); } },
              ].map((item) => (
                <button
                  key={item.label}
                  onClick={item.onClick}
                  className="w-full flex items-center justify-between p-2 rounded-lg hover:bg-grid-surface/50 transition-colors text-left"
                >
                  <span className="text-sm text-grid-text">{item.label}</span>
                  <span className="text-sm font-mono text-grid-accent">{item.count}</span>
                </button>
              ))}
            </div>
          </div>
        </div>
      </div>

      {/* Create Ticket Modal */}
      {isCreating && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-6 bg-black/60 backdrop-blur-sm animate-[fadeIn_0.2s_ease-out]">
          <div className="w-full max-w-2xl bg-grid-panel rounded-2xl border border-grid-border/50 shadow-2xl animate-[scaleIn_0.2s_ease-out]">
            <div className="p-6 border-b border-grid-border/30">
              <h2 className="text-lg font-display font-bold text-grid-text">
                {selectedTemplate ? `新建 ${selectedTemplate.name}` : "选择票据类型"}
              </h2>
            </div>

            <div className="p-6">
              {!selectedTemplate ? (
                <div className="space-y-4">
                  {templates.map((template) => (
                    <TemplateCard
                      key={template.type}
                      template={template}
                      onSelect={() => setSelectedTemplate(template)}
                    />
                  ))}
                </div>
              ) : (
                <div className="space-y-6">
                  <div className="p-4 rounded-xl bg-grid-surface/50 border border-grid-border/40">
                    <div className="flex items-center gap-3 mb-2">
                      <TicketTypeBadge type={selectedTemplate.type} />
                      <span className="text-sm font-semibold text-grid-text">
                        {selectedTemplate.name}
                      </span>
                    </div>
                    <p className="text-xs text-grid-muted">{selectedTemplate.description}</p>
                  </div>

                  <div className="space-y-4">
                    <p className="text-sm text-grid-muted">
                      选择创建方式：
                    </p>
                    <div className="grid grid-cols-2 gap-4">
                      <button
                        onClick={handleAIGenerate}
                        disabled={isGenerating}
                        className="p-4 rounded-xl bg-purple-500/10 border border-purple-500/30 hover:border-purple-500/50 transition-all text-left"
                      >
                        <Sparkles className={`w-6 h-6 text-purple-400 mb-2 ${isGenerating ? "animate-pulse" : ""}`} />
                        <div className="text-sm font-semibold text-grid-text mb-1">
                          {isGenerating ? "生成中..." : "AI 智能生成"}
                        </div>
                        <p className="text-xs text-grid-muted">
                          根据场景自动生成票据内容
                        </p>
                      </button>
                      <button
                        onClick={() => {
                          // Manual creation
                          setIsCreating(false);
                          setSelectedTemplate(null);
                        }}
                        className="p-4 rounded-xl bg-grid-surface/50 border border-grid-border/40 hover:border-grid-accent/40 transition-all text-left"
                      >
                        <Edit3 className="w-6 h-6 text-grid-accent mb-2" />
                        <div className="text-sm font-semibold text-grid-text mb-1">
                          手动填写
                        </div>
                        <p className="text-xs text-grid-muted">
                          逐项填写票据内容
                        </p>
                      </button>
                    </div>
                  </div>
                </div>
              )}
            </div>

            <div className="p-6 border-t border-grid-border/30 flex justify-end gap-3">
              {selectedTemplate && (
                <button
                  onClick={() => setSelectedTemplate(null)}
                  className="btn-secondary"
                >
                  返回
                </button>
              )}
              <button
                onClick={() => {
                  setIsCreating(false);
                  setSelectedTemplate(null);
                }}
                className="btn-secondary"
              >
                取消
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Template Editor Modal */}
      {isEditingTemplate && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-6 bg-black/60 backdrop-blur-sm animate-[fadeIn_0.2s_ease-out]">
          <div className="w-full max-w-2xl max-h-[90vh] overflow-y-auto bg-grid-panel rounded-2xl border border-grid-border/50 shadow-2xl animate-[scaleIn_0.2s_ease-out]">
            <div className="p-6 border-b border-grid-border/30">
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
          </div>
        </div>
      )}
    </div>
  );
};

export default TicketManager;
