/**
 * SearchPanel Component
 * Search and filter panel for knowledge graph entities
 */

import { useState, memo } from "react";
import { motion } from "framer-motion";
import { Search, Filter } from "lucide-react";
import { GMCP_PRIMARY, GMCP_GLOW, entityTypeStyles, ENTITY_TYPES } from "./types";

interface SearchPanelProps {
  searchTerm: string;
  onSearchChange: (value: string) => void;
  filterType: string;
  onFilterChange: (value: string) => void;
}

export const SearchPanel = memo(function SearchPanel({
  searchTerm,
  onSearchChange,
  filterType,
  onFilterChange,
}: SearchPanelProps) {
  const [isFocused, setIsFocused] = useState(false);

  return (
    <motion.div
      className="relative p-4 rounded-xl overflow-hidden"
      style={{
        background: "linear-gradient(135deg, rgba(0, 255, 208, 0.03) 0%, rgba(0, 0, 0, 0.3) 100%)",
        border: `1px solid ${isFocused ? GMCP_PRIMARY : "rgba(255,255,255,0.1)"}`,
        boxShadow: isFocused ? `0 0 30px ${GMCP_GLOW}, inset 0 0 20px ${GMCP_GLOW}` : "none",
        transition: "all 0.3s ease",
      }}
    >
      {/* Search input */}
      <div className="relative">
        <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
        <input
          type="text"
          value={searchTerm}
          onChange={(e) => onSearchChange(e.target.value)}
          onFocus={() => setIsFocused(true)}
          onBlur={() => setIsFocused(false)}
          placeholder="Search entities..."
          className="w-full pl-10 pr-4 py-2.5 rounded-lg bg-black/40 border border-white/10 text-white placeholder-gray-500 text-sm font-mono focus:outline-none focus:border-[#00ffd0] transition-all"
          style={{
            boxShadow: isFocused ? `inset 0 0 10px ${GMCP_GLOW}` : "none",
          }}
        />
        {isFocused && (
          <motion.div
            className="absolute inset-0 rounded-lg pointer-events-none"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            style={{
              background: `linear-gradient(90deg, transparent, ${GMCP_PRIMARY}10, transparent)`,
            }}
          />
        )}
      </div>

      {/* Filter grid */}
      <div className="mt-3">
        <label className="block text-2xs font-mono text-gray-500 mb-2 uppercase tracking-wider flex items-center gap-1">
          <Filter className="w-3 h-3" />
          Filter by Type
        </label>
        <div className="grid grid-cols-3 gap-1.5">
          <motion.button
            onClick={() => onFilterChange("")}
            className="px-2 py-1.5 rounded-lg text-2xs font-mono transition-all"
            style={{
              background: filterType === "" ? `${GMCP_PRIMARY}20` : "rgba(255,255,255,0.03)",
              border: `1px solid ${filterType === "" ? GMCP_PRIMARY : "rgba(255,255,255,0.1)"}`,
              color: filterType === "" ? GMCP_PRIMARY : "#9ca3af",
            }}
            whileHover={{ scale: 1.02 }}
            whileTap={{ scale: 0.98 }}
          >
            All
          </motion.button>
          {ENTITY_TYPES.map((type) => {
            const style = entityTypeStyles[type];
            const isActive = filterType === type;
            return (
              <motion.button
                key={type}
                onClick={() => onFilterChange(type)}
                className="px-2 py-1.5 rounded-lg text-2xs font-mono transition-all flex items-center justify-center gap-1"
                style={{
                  background: isActive ? `${style.color}20` : "rgba(255,255,255,0.03)",
                  border: `1px solid ${isActive ? style.color : "rgba(255,255,255,0.1)"}`,
                  color: isActive ? style.color : "#9ca3af",
                }}
                whileHover={{ scale: 1.02 }}
                whileTap={{ scale: 0.98 }}
              >
                <span>{style.icon}</span>
                <span>{type}</span>
              </motion.button>
            );
          })}
        </div>
      </div>
    </motion.div>
  );
});
