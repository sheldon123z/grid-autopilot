/**
 * EntityDialog Component
 * Dialog for creating/editing knowledge graph entities
 */

import { useState, useEffect, memo } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Plus, Trash2, Save, X } from "lucide-react";
import type { KnowledgeEntity } from "../../types";
import { entityTypeStyles, ENTITY_TYPES, type EntityFormData } from "./types";

interface EntityDialogProps {
  isOpen: boolean;
  mode: "create" | "edit";
  entity?: KnowledgeEntity | null;
  onClose: () => void;
  onSave: (data: EntityFormData) => void;
}

export const EntityDialog = memo(function EntityDialog({
  isOpen,
  mode,
  entity,
  onClose,
  onSave,
}: EntityDialogProps) {
  const [formData, setFormData] = useState<EntityFormData>({
    type: entity?.type || "Device",
    name: entity?.name || "",
    properties: entity?.properties ? { ...entity.properties } as Record<string, string> : {},
  });
  const [newPropKey, setNewPropKey] = useState("");
  const [newPropValue, setNewPropValue] = useState("");

  useEffect(() => {
    if (entity) {
      setFormData({
        type: entity.type,
        name: entity.name,
        properties: { ...entity.properties } as Record<string, string>,
      });
    } else {
      setFormData({ type: "Device", name: "", properties: {} });
    }
  }, [entity, isOpen]);

  if (!isOpen) return null;

  function handleAddProperty(): void {
    if (newPropKey && newPropValue) {
      setFormData((prev) => ({
        ...prev,
        properties: { ...prev.properties, [newPropKey]: newPropValue },
      }));
      setNewPropKey("");
      setNewPropValue("");
    }
  }

  function handleRemoveProperty(key: string): void {
    setFormData((prev) => {
      const newProps = { ...prev.properties };
      delete newProps[key];
      return { ...prev, properties: newProps };
    });
  }

  const typeStyle = entityTypeStyles[formData.type] || entityTypeStyles.Device;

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
            border: `1px solid ${typeStyle.color}40`,
            boxShadow: `0 0 40px ${typeStyle.glow}, inset 0 1px 0 rgba(255,255,255,0.05)`,
          }}
        >
          {/* Animated border glow */}
          <div
            className="absolute inset-0 pointer-events-none"
            style={{
              background: `linear-gradient(90deg, transparent, ${typeStyle.color}20, transparent)`,
              animation: "borderGlow 3s ease-in-out infinite",
            }}
          />

          {/* Header */}
          <div className="relative p-5 border-b border-white/10 flex items-center justify-between">
            <div className="flex items-center gap-3">
              <motion.div
                className="w-10 h-10 rounded-xl flex items-center justify-center text-lg"
                style={{
                  background: `linear-gradient(135deg, ${typeStyle.color}30, ${typeStyle.color}10)`,
                  boxShadow: `0 0 20px ${typeStyle.glow}`,
                }}
                animate={{ boxShadow: [`0 0 15px ${typeStyle.glow}`, `0 0 25px ${typeStyle.glow}`, `0 0 15px ${typeStyle.glow}`] }}
                transition={{ duration: 2, repeat: Infinity }}
              >
                {typeStyle.icon}
              </motion.div>
              <h3 className="text-lg font-display font-bold text-white">
                {mode === "create" ? "Create New Entity" : "Edit Entity"}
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
            {/* Type selector */}
            <div>
              <label className="block text-xs font-mono text-gray-400 mb-2 uppercase tracking-wider">Entity Type</label>
              <div className="grid grid-cols-5 gap-2">
                {ENTITY_TYPES.map((type) => {
                  const style = entityTypeStyles[type];
                  const isSelected = formData.type === type;
                  return (
                    <motion.button
                      key={type}
                      onClick={() => setFormData((prev) => ({ ...prev, type }))}
                      className="relative p-3 rounded-lg text-center transition-all"
                      style={{
                        background: isSelected ? `${style.color}20` : "rgba(255,255,255,0.03)",
                        border: `1px solid ${isSelected ? style.color : "rgba(255,255,255,0.1)"}`,
                        boxShadow: isSelected ? `0 0 15px ${style.glow}` : "none",
                      }}
                      whileHover={{ scale: 1.05 }}
                      whileTap={{ scale: 0.95 }}
                    >
                      <span className="text-xl block mb-1">{style.icon}</span>
                      <span className="text-2xs font-mono" style={{ color: isSelected ? style.color : "#9ca3af" }}>
                        {type}
                      </span>
                    </motion.button>
                  );
                })}
              </div>
            </div>

            {/* Name input */}
            <div>
              <label className="block text-xs font-mono text-gray-400 mb-2 uppercase tracking-wider">Name</label>
              <input
                type="text"
                value={formData.name}
                onChange={(e) => setFormData((prev) => ({ ...prev, name: e.target.value }))}
                className="w-full px-4 py-3 rounded-lg bg-black/40 border border-white/10 text-white placeholder-gray-500 focus:outline-none focus:border-[#00ffd0] focus:ring-2 focus:ring-[#00ffd0]/20 transition-all font-mono"
                placeholder="Enter entity name..."
                style={{ boxShadow: "inset 0 2px 4px rgba(0,0,0,0.3)" }}
              />
            </div>

            {/* Properties */}
            <div>
              <label className="block text-xs font-mono text-gray-400 mb-2 uppercase tracking-wider">Properties</label>
              <div className="space-y-2 mb-3 max-h-32 overflow-y-auto">
                {Object.entries(formData.properties).map(([key, value]) => (
                  <motion.div
                    key={key}
                    className="flex items-center gap-2 p-2 rounded-lg bg-black/30 border border-white/5"
                    initial={{ opacity: 0, x: -10 }}
                    animate={{ opacity: 1, x: 0 }}
                  >
                    <span className="text-xs font-mono text-[#00ffd0] flex-1">{key}</span>
                    <span className="text-xs text-white flex-1">{value}</span>
                    <motion.button
                      onClick={() => handleRemoveProperty(key)}
                      className="p-1.5 rounded-lg hover:bg-red-500/20 transition-colors"
                      whileHover={{ scale: 1.1 }}
                      whileTap={{ scale: 0.9 }}
                    >
                      <Trash2 className="w-3 h-3 text-red-400" />
                    </motion.button>
                  </motion.div>
                ))}
              </div>
              <div className="flex items-center gap-2">
                <input
                  type="text"
                  value={newPropKey}
                  onChange={(e) => setNewPropKey(e.target.value)}
                  className="flex-1 px-3 py-2 rounded-lg bg-black/40 border border-white/10 text-white placeholder-gray-500 focus:outline-none focus:border-[#00ffd0] text-sm font-mono"
                  placeholder="Key"
                />
                <input
                  type="text"
                  value={newPropValue}
                  onChange={(e) => setNewPropValue(e.target.value)}
                  className="flex-1 px-3 py-2 rounded-lg bg-black/40 border border-white/10 text-white placeholder-gray-500 focus:outline-none focus:border-[#00ffd0] text-sm font-mono"
                  placeholder="Value"
                />
                <motion.button
                  onClick={handleAddProperty}
                  className="p-2 rounded-lg bg-[#00ffd0]/20 border border-[#00ffd0]/30 transition-colors hover:bg-[#00ffd0]/30"
                  whileHover={{ scale: 1.05 }}
                  whileTap={{ scale: 0.95 }}
                >
                  <Plus className="w-4 h-4 text-[#00ffd0]" />
                </motion.button>
              </div>
            </div>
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
              disabled={!formData.name}
              className="px-5 py-2.5 rounded-lg text-sm font-medium text-black flex items-center gap-2 disabled:opacity-50 disabled:cursor-not-allowed"
              style={{
                background: `linear-gradient(135deg, ${typeStyle.color}, ${typeStyle.color}cc)`,
                boxShadow: `0 0 20px ${typeStyle.glow}`,
              }}
              whileHover={{ scale: 1.02, boxShadow: `0 0 30px ${typeStyle.glow}` }}
              whileTap={{ scale: 0.98 }}
            >
              <Save className="w-4 h-4" />
              <span>{mode === "create" ? "Create" : "Save"}</span>
            </motion.button>
          </div>
        </motion.div>
      </motion.div>
    </AnimatePresence>
  );
});
