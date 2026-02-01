/**
 * TicketManager Components Index
 *
 * Reusable components for the Ticket Management page.
 */

// Types and configurations
export type {
  TicketType,
  TicketStatus,
  ValidationStatus,
  TemplateField,
  TicketTemplate,
  Ticket,
  ValidationRule,
} from "./types";
export { ticketTypeConfig } from "./types";

// Badge components
export { TicketTypeBadge } from "./TicketTypeBadge";

// Card components
export { TicketCard } from "./TicketCard";
export { TemplateCard } from "./TemplateCard";

// Timeline components
export { StatusFlowTimeline } from "./StatusFlowTimeline";

// Form components
export { FieldEditForm } from "./FieldEditForm";
export { TemplateEditor } from "./TemplateEditor";
