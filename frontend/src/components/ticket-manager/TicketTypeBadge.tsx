/**
 * TicketTypeBadge Component
 * Badge for displaying ticket type with icon
 */

import { memo } from "react";
import type { TicketType } from "./types";
import { ticketTypeConfig } from "./types";

interface TicketTypeBadgeProps {
  type: TicketType;
}

export const TicketTypeBadge = memo(function TicketTypeBadge({ type }: TicketTypeBadgeProps) {
  const config = ticketTypeConfig[type];

  return (
    <span
      className={`px-2 py-0.5 text-xs font-medium rounded border ${config.borderColor} ${config.bgColor} ${config.color}`}
    >
      {config.label}
    </span>
  );
});
