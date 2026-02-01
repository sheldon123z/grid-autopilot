/**
 * RelationshipDialog Component
 * Dialog for creating relationships between entities
 */

import { useState, useEffect, memo } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { GitBranch, Link, X } from "lucide-react";
import type { KnowledgeEntity } from "../../types";
import {
  GMCP_PRIMARY,
  GMCP_GLOW,
  entityTypeStyles,
  relationTypeStyles,
  RELATION_TYPES,
  type RelationFormData,
} from "./types";

interface RelationshipDialogProps {
  isOpen: boolean;
  entities: KnowledgeEntity[];
  onClose: () => void;
  onSave: (data: RelationFormData) => void;
}

export const RelationshipDialog = memo(function RelationshipDialog({
  isOpen,
  entities,
  onClose,
  onSave,
}: RelationshipDialogProps) {
  const [formData, setFormData] = useState<RelationFormData>({
    sourceId: entities[0]?.id || "",
    targetId: entities[1]?.id || "",
    type: "CONNECTED_TO",
  });

  useEffect(() => {
    if (isOpen && entities.length >= 2) {
      setFormData({
        sourceId: entities[0]?.id || "",
        targetId: entities[1]?.id || "",
        type: "CONNECTED_TO",
      });
    }
  }, [isOpen, entities]);

  if (!isOpen) return null;

  const relStyle = relationTypeStyles[formData.type] || { color: GMCP_PRIMARY };

  return (
    <AnimatePresence>
      <motion.div
        className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 backdrop-blur-md"
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        exit={{ opacity: 0 }}
      >
        <motion.div
          className="relative w-full max-w-lg mx-4 rounded-2xl overflow-hidden"
          initial={{ scale: 0.9, y: 20 }}
          animate={{ scale: 1, y: 0 }}
          exit={{ scale: 0.9, y: 20 }}
          style={{
            background: "linear-gradient(180deg, rgba(10, 20, 35, 0.98) 0%, rgba(5, 15, 30, 0.99) 100%)",
            border: `1px solid ${GMCP_PRIMARY}40`,
            boxShadow: `0 0 40px ${GMCP_GLOW}, inset 0 1px 0 rgba(255,255,255,0.05)`,
          }}
        >
          {/* Header */}
          <div className="relative p-5 border-b border-white/10 flex items-center justify-between">
            <div className="flex items-center gap-3">
              <motion.div
                className="w-10 h-10 rounded-xl flex items-center justify-center"
                style={{
                  background: `linear-gradient(135deg, ${GMCP_PRIMARY}30, ${GMCP_PRIMARY}10)`,
                  boxShadow: `0 0 20px ${GMCP_GLOW}`,
                }}
                animate={{ rotate: [0, 360] }}
                transition={{ duration: 20, repeat: Infinity, ease: "linear" }}
              >
                <GitBranch className="w-5 h-5 text-[#00ffd0]" />
              </motion.div>
              <h3 className="text-lg font-display font-bold text-white">
                Create Relationship
              </h3>
            </div>
            <motion.button
              onClick={onClose}
              className="p-2 rounded-lg transition-colors hover:bg-white/10"
              whileHover={{ scale: 1.1 }}
              whileTap={{ scale: 0.95 }}
            >
              <X className="w-5 h-5 text-gray-400" />
            </motion.button>
          </div>

          {/* Form Content */}
          <div className="relative p-6 space-y-5">
            {/* Source entity */}
            <div>
              <label className="block text-xs font-mono text-gray-400 mb-2 uppercase tracking-wider">Source Entity</label>
              <select
                value={formData.sourceId}
                onChange={(e) => setFormData((prev) => ({ ...prev, sourceId: e.target.value }))}
                className="w-full px-4 py-3 rounded-lg bg-black/40 border border-white/10 text-white focus:outline-none focus:border-[#00ffd0] transition-all font-mono text-sm"
              >
                {entities.map((ent) => (
                  <option key={ent.id} value={ent.id}>
                    {entityTypeStyles[ent.type]?.icon} {ent.name}
                  </option>
                ))}
              </select>
            </div>

            {/* Relationship type */}
            <div>
              <label className="block text-xs font-mono text-gray-400 mb-2 uppercase tracking-wider">Relationship Type</label>
              <div className="grid grid-cols-4 gap-2">
                {RELATION_TYPES.map((type) => {
                  const style = relationTypeStyles[type] || { color: GMCP_PRIMARY };
                  const isSelected = formData.type === type;
                  return (
                    <motion.button
                      key={type}
                      onClick={() => setFormData((prev) => ({ ...prev, type }))}
                      className="p-2 rounded-lg text-2xs font-mono text-center transition-all"
                      style={{
                        background: isSelected ? `${style.color}20` : "rgba(255,255,255,0.03)",
                        border: `1px solid ${isSelected ? style.color : "rgba(255,255,255,0.1)"}`,
                        color: isSelected ? style.color : "#9ca3af",
                        boxShadow: isSelected ? `0 0 10px ${style.color}40` : "none",
                      }}
                      whileHover={{ scale: 1.03 }}
                      whileTap={{ scale: 0.97 }}
                    >
                      {type.replace("_", " ")}
                    </motion.button>
                  );
                })}
              </div>
            </div>

            {/* Target entity */}
            <div>
              <label className="block text-xs font-mono text-gray-400 mb-2 uppercase tracking-wider">Target Entity</label>
              <select
                value={formData.targetId}
                onChange={(e) => setFormData((prev) => ({ ...prev, targetId: e.target.value }))}
                className="w-full px-4 py-3 rounded-lg bg-black/40 border border-white/10 text-white focus:outline-none focus:border-[#00ffd0] transition-all font-mono text-sm"
              >
                {entities.map((ent) => (
                  <option key={ent.id} value={ent.id}>
                    {entityTypeStyles[ent.type]?.icon} {ent.name}
                  </option>
                ))}
              </select>
            </div>

            {/* Preview */}
            <motion.div
              className="p-4 rounded-xl"
              style={{
                background: `linear-gradient(135deg, ${relStyle.color}10, transparent)`,
                border: `1px solid ${relStyle.color}30`,
              }}
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
            >
              <div className="text-xs font-mono text-gray-400 mb-2 uppercase tracking-wider">Preview</div>
              <div className="flex items-center gap-3 text-sm font-medium">
                <span style={{ color: entityTypeStyles[entities.find((e) => e.id === formData.sourceId)?.type || "Device"]?.color }}>
                  {entities.find((e) => e.id === formData.sourceId)?.name || "?"}
                </span>
                <motion.div
                  className="flex items-center gap-1 px-3 py-1 rounded-full text-xs font-mono"
                  style={{
                    background: `${relStyle.color}20`,
                    border: `1px solid ${relStyle.color}50`,
                    color: relStyle.color,
                  }}
                  animate={{ x: [0, 5, 0] }}
                  transition={{ duration: 1.5, repeat: Infinity }}
                >
                  <span>&rarr;</span>
                  <span>{formData.type}</span>
                  <span>&rarr;</span>
                </motion.div>
                <span style={{ color: entityTypeStyles[entities.find((e) => e.id === formData.targetId)?.type || "Device"]?.color }}>
                  {entities.find((e) => e.id === formData.targetId)?.name || "?"}
                </span>
              </div>
            </motion.div>
          </div>

          {/* Footer */}
          <div className="relative p-5 border-t border-white/10 flex justify-end gap-3">
            <motion.button
              onClick={onClose}
              className="px-5 py-2.5 rounded-lg text-sm font-medium text-gray-300 bg-white/5 border border-white/10 hover:bg-white/10 transition-colors"
              whileHover={{ scale: 1.02 }}
              whileTap={{ scale: 0.98 }}
            >
              Cancel
            </motion.button>
            <motion.button
              onClick={() => onSave(formData)}
              disabled={formData.sourceId === formData.targetId}
              className="px-5 py-2.5 rounded-lg text-sm font-medium text-black flex items-center gap-2 disabled:opacity-50 disabled:cursor-not-allowed"
              style={{
                background: `linear-gradient(135deg, ${GMCP_PRIMARY}, ${GMCP_PRIMARY}cc)`,
                boxShadow: `0 0 20px ${GMCP_GLOW}`,
              }}
              whileHover={{ scale: 1.02, boxShadow: `0 0 30px ${GMCP_GLOW}` }}
              whileTap={{ scale: 0.98 }}
            >
              <Link className="w-4 h-4" />
              <span>Create Relationship</span>
            </motion.button>
          </div>
        </motion.div>
      </motion.div>
    </AnimatePresence>
  );
});
