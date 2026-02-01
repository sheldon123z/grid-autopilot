/**
 * TicketManager Types
 * Shared type definitions for ticket management components
 */

export type TicketType = "work_ticket" | "switching_order" | "operation_ticket";
export type TicketStatus = "draft" | "pending" | "approved" | "rejected" | "completed" | "cancelled";
export type ValidationStatus = "valid" | "invalid" | "warning" | "unchecked";

export interface TemplateField {
  name: string;
  label: string;
  type: "text" | "textarea" | "date" | "select" | "number";
  required: boolean;
  options?: string[];
  defaultValue?: string;
}

export interface TicketTemplate {
  type: TicketType;
  name: string;
  icon: React.ComponentType<{ className?: string; style?: React.CSSProperties }>;
  description: string;
  fields: TemplateField[];
  color: string;
}

export interface Ticket {
  id: string;
  ticketNumber: string;
  type: TicketType;
  title: string;
  status: TicketStatus;
  validationStatus: ValidationStatus;
  validationErrors: string[];
  validationWarnings: string[];
  createdAt: string;
  updatedAt: string;
  createdBy: string;
  approvedBy?: string;
  data: Record<string, unknown>;
}

export interface ValidationRule {
  id: string;
  name: string;
  description: string;
  severity: "error" | "warning";
  enabled: boolean;
  category: string;
}

// Ticket type configuration for badges
export const ticketTypeConfig: Record<TicketType, {
  label: string;
  color: string;
  borderColor: string;
  bgColor: string;
}> = {
  work_ticket: {
    label: "工作票",
    color: "text-purple-400",
    borderColor: "border-purple-500/40",
    bgColor: "bg-purple-500/10",
  },
  switching_order: {
    label: "倒闸票",
    color: "text-cyan-400",
    borderColor: "border-cyan-500/40",
    bgColor: "bg-cyan-500/10",
  },
  operation_ticket: {
    label: "操作票",
    color: "text-amber-400",
    borderColor: "border-amber-500/40",
    bgColor: "bg-amber-500/10",
  },
};
