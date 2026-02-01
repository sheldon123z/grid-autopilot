/**
 * DiscrepancyCard Component for Consistency Checker
 * Displays a single discrepancy with expandable details
 */

import { memo } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Clock, ChevronDown, Wrench } from "lucide-react";
import type { Discrepancy } from "./types";
import { cardVariants, severityConfig } from "./types";
import { SeverityBadge, TypeBadge, StatusBadge } from "./Badges";

interface DiscrepancyCardProps {
  discrepancy: Discrepancy;
  isSelected: boolean;
  isExpanded: boolean;
  onClick: () => void;
  onToggleExpand: () => void;
}

export const DiscrepancyCard = memo(function DiscrepancyCard({
  discrepancy,
  isSelected,
  isExpanded,
  onClick,
  onToggleExpand,
}: DiscrepancyCardProps): JSX.Element {
  const sc = severityConfig[discrepancy.severity];

  return (
    <motion.div
      variants={cardVariants}
      layout
      onClick={onClick}
      className={`relative p-4 rounded-xl border-l-4 transition-all cursor-pointer ${
        isSelected
          ? "bg-[#00ffd0]/10 border border-[#00ffd0]/40 shadow-[0_0_20px_rgba(0,255,208,0.15)]"
          : "bg-grid-surface/50 border border-grid-border/40 hover:border-grid-border"
      }`}
      style={{
        borderLeftColor: sc.color,
      }}
    >
      <div className="flex items-start justify-between mb-2">
        <div className="flex items-center gap-2 flex-wrap">
          <SeverityBadge severity={discrepancy.severity} />
          <TypeBadge type={discrepancy.type} />
        </div>
        <StatusBadge status={discrepancy.status} />
      </div>

      <p className="text-sm text-grid-text mb-3 leading-relaxed">{discrepancy.description}</p>

      <AnimatePresence>
        {isExpanded && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: "auto", opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.3 }}
            className="overflow-hidden"
          >
            {(discrepancy.modelValue || discrepancy.realValue) && (
              <div className="p-3 rounded-lg bg-grid-bg/50 mb-3 space-y-2">
                {discrepancy.modelValue && (
                  <div className="flex items-center gap-2">
                    <span className="text-xs text-grid-muted w-16">模型值:</span>
                    <span className="text-sm font-mono text-orange-400">{discrepancy.modelValue}</span>
                  </div>
                )}
                {discrepancy.realValue && (
                  <div className="flex items-center gap-2">
                    <span className="text-xs text-grid-muted w-16">实际值:</span>
                    <span className="text-sm font-mono text-green-400">{discrepancy.realValue}</span>
                  </div>
                )}
              </div>
            )}

            {discrepancy.suggestedFix && (
              <div className="p-3 rounded-lg bg-green-500/10 border border-green-500/30 mb-3">
                <div className="text-xs font-semibold text-green-400 mb-1 flex items-center gap-1">
                  <Wrench className="w-3 h-3" />
                  建议修复
                </div>
                <p className="text-xs text-green-300">{discrepancy.suggestedFix}</p>
              </div>
            )}

            <div className="flex flex-wrap gap-2">
              {discrepancy.affectedEntities.map((entity) => (
                <span
                  key={entity}
                  className="px-2 py-1 text-xs font-mono rounded bg-grid-surface border border-grid-border/50 text-grid-text"
                >
                  {entity}
                </span>
              ))}
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      <div className="flex items-center justify-between text-xs text-grid-muted mt-3 pt-3 border-t border-grid-border/30">
        <span className="flex items-center gap-1">
          <Clock className="w-3 h-3" />
          {new Date(discrepancy.detectedAt).toLocaleString()}
        </span>
        <button
          onClick={(e) => {
            e.stopPropagation();
            onToggleExpand();
          }}
          className="flex items-center gap-1 text-[#00ffd0] hover:text-[#00ffd0]/80 transition-colors"
        >
          {isExpanded ? "收起" : "展开"}
          <motion.span animate={{ rotate: isExpanded ? 180 : 0 }}>
            <ChevronDown className="w-3 h-3" />
          </motion.span>
        </button>
      </div>
    </motion.div>
  );
});
