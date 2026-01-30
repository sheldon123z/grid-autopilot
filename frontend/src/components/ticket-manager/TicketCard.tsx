/**
 * TicketCard Component
 * Card display for a single ticket with status and actions
 */

import { memo } from "react";
import { motion } from "framer-motion";
import { Clock, User, Eye, Edit3 } from "lucide-react";
import { TicketStatusBadge, ValidationStatusBadge } from "../ui/StatusBadges";
import { TicketTypeBadge } from "./TicketTypeBadge";
import type { Ticket } from "./types";

interface TicketCardProps {
  ticket: Ticket;
  onView: () => void;
  onEdit: () => void;
  isSelected: boolean;
}

export const TicketCard = memo(function TicketCard({
  ticket,
  onView,
  onEdit,
  isSelected,
}: TicketCardProps) {
  return (
    <motion.div
      whileHover={{ scale: 1.01, y: -2 }}
      onClick={onView}
      className={`group relative p-4 rounded-xl border cursor-pointer transition-all ${
        isSelected
          ? "bg-purple-500/10 border-purple-500/40 shadow-[0_0_20px_rgba(167,139,250,0.15)]"
          : "bg-grid-surface/50 border-grid-border/40 hover:border-purple-500/30"
      }`}
    >
      {/* Left accent bar */}
      <div
        className={`absolute left-0 top-0 bottom-0 w-1 rounded-l-xl transition-all ${
          isSelected ? "bg-purple-500" : "bg-transparent group-hover:bg-purple-500/50"
        }`}
      />

      <div className="flex items-start justify-between gap-3">
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 flex-wrap mb-2">
            <TicketTypeBadge type={ticket.type} />
            <TicketStatusBadge status={ticket.status} animated={ticket.status === "pending"} />
            <ValidationStatusBadge status={ticket.validationStatus} />
          </div>
          <h4 className="text-sm font-medium text-grid-text truncate">{ticket.title}</h4>
          <div className="text-xs text-grid-dim font-mono mt-1">{ticket.ticketNumber}</div>
          <div className="flex items-center gap-4 mt-2 text-xs text-grid-muted">
            <span className="flex items-center gap-1">
              <User className="w-3 h-3" />
              {ticket.createdBy}
            </span>
            <span className="flex items-center gap-1">
              <Clock className="w-3 h-3" />
              {new Date(ticket.createdAt).toLocaleDateString()}
            </span>
          </div>
        </div>

        {/* Action buttons */}
        <div className="flex items-center gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
          <motion.button
            whileHover={{ scale: 1.1 }}
            whileTap={{ scale: 0.9 }}
            onClick={(e) => {
              e.stopPropagation();
              onView();
            }}
            className="p-1.5 rounded-lg bg-grid-surface/80 border border-grid-border/40 text-grid-muted hover:text-purple-400 hover:border-purple-500/40"
          >
            <Eye className="w-3.5 h-3.5" />
          </motion.button>
          <motion.button
            whileHover={{ scale: 1.1 }}
            whileTap={{ scale: 0.9 }}
            onClick={(e) => {
              e.stopPropagation();
              onEdit();
            }}
            className="p-1.5 rounded-lg bg-grid-surface/80 border border-grid-border/40 text-grid-muted hover:text-purple-400 hover:border-purple-500/40"
          >
            <Edit3 className="w-3.5 h-3.5" />
          </motion.button>
        </div>
      </div>
    </motion.div>
  );
});
