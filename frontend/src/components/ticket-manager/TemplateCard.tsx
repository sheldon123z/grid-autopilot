/**
 * TemplateCard Component
 * Card display for a ticket template
 */

import { memo } from "react";
import { motion } from "framer-motion";
import { ChevronRight } from "lucide-react";
import type { TicketTemplate } from "./types";

interface TemplateCardProps {
  template: TicketTemplate;
  onSelect: () => void;
}

export const TemplateCard = memo(function TemplateCard({
  template,
  onSelect,
}: TemplateCardProps) {
  const Icon = template.icon;

  return (
    <motion.button
      whileHover={{ scale: 1.01, x: 4 }}
      whileTap={{ scale: 0.99 }}
      onClick={onSelect}
      className="w-full p-4 rounded-xl bg-grid-surface/50 border border-grid-border/40 hover:border-purple-500/30 transition-all text-left group"
    >
      <div className="flex items-center gap-4">
        <div
          className="w-12 h-12 rounded-xl flex items-center justify-center transition-all group-hover:shadow-lg"
          style={{
            background: `linear-gradient(135deg, ${template.color}20 0%, ${template.color}05 100%)`,
            border: `1px solid ${template.color}40`,
          }}
        >
          <Icon className="w-6 h-6" style={{ color: template.color }} />
        </div>
        <div className="flex-1">
          <div className="text-sm font-semibold text-grid-text group-hover:text-purple-400 transition-colors">
            {template.name}
          </div>
          <p className="text-xs text-grid-muted mt-0.5">{template.description}</p>
          <div className="text-xs text-grid-dim mt-1">
            {template.fields.length} 个字段
          </div>
        </div>
        <ChevronRight className="w-5 h-5 text-grid-dim group-hover:text-purple-400 transition-colors" />
      </div>
    </motion.button>
  );
});
