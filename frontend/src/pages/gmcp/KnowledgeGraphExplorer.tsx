// ══════════════════════════════════════════════════════════════════════════════
// KnowledgeGraphExplorer - Neural Knowledge Matrix Interface
// ══════════════════════════════════════════════════════════════════════════════
// Aesthetic: "Synaptic Network Core" - Electric Control Room v3.0
// - Graph visualization with entity-relationship connections
// - Cypher query editor with syntax highlighting
// - Multiple result views (Graph, Table, JSON)
// - Entity CRUD operations with validation
// - GMCP Platform Color: #00ffd0 (Cyan-Green)
// ══════════════════════════════════════════════════════════════════════════════

import { useState, useEffect, useRef, useCallback, useMemo } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  Plus, Edit2, Trash2, Link, X, Save, AlertTriangle, Brain,
  ChevronLeft, ChevronRight, Database, Wifi, WifiOff, Clock,
  Trash, Search, Filter, Zap, Network, Sparkles, GitBranch
} from "lucide-react";
import { CypherEditor } from "../../components/CypherEditor";
import type { KnowledgeEntity, KnowledgeRelation, KnowledgeQueryResult } from "../../types";
import { useTranslation } from "../../hooks/useTranslation";
import { useMobile } from "../../hooks/useMobile";
import { PageHeader } from "../../components/ui/PageHeader";
import { useNeo4jMutation, useNeo4jHealth } from "../../hooks/useNeo4jQuery";
import { useQueryHistory, formatQueryTimestamp, truncateQuery } from "../../hooks/useQueryHistory";
import { transformToKnowledgeFormat } from "../../utils/graphTransform";
import { AnimatedGrid, EnergyParticles } from "../../components/effects";

// ══════════════════════════════════════════════════════════════════════════════
// GMCP Design System Constants
// ══════════════════════════════════════════════════════════════════════════════

const GMCP_PRIMARY = "#00ffd0";  // Platform accent color
const GMCP_GLOW = "rgba(0, 255, 208, 0.6)";
const GMCP_BG_GRADIENT = "linear-gradient(135deg, rgba(0, 255, 208, 0.03) 0%, rgba(0, 180, 255, 0.02) 100%)";

// ══════════════════════════════════════════════════════════════════════════════
// Mock Data Generator
// ══════════════════════════════════════════════════════════════════════════════

const generateMockEntities = (): KnowledgeEntity[] => [
  { id: "e1", type: "Device", name: "主变压器T1", properties: { voltage: "220kV", capacity: "180MVA" }, createdAt: "2024-01-15", updatedAt: "2024-01-20" },
  { id: "e2", type: "Device", name: "断路器CB1", properties: { type: "SF6", rating: "1250A" }, createdAt: "2024-01-15", updatedAt: "2024-01-18" },
  { id: "e3", type: "Station", name: "东风变电站", properties: { level: "220kV", area: "城东区" }, createdAt: "2024-01-10", updatedAt: "2024-01-22" },
  { id: "e4", type: "Person", name: "张工", properties: { role: "值班员", cert: "高压操作证" }, createdAt: "2024-01-08", updatedAt: "2024-01-08" },
  { id: "e5", type: "Event", name: "检修任务#1024", properties: { status: "已完成", duration: "4h" }, createdAt: "2024-01-20", updatedAt: "2024-01-20" },
  { id: "e6", type: "Rule", name: "五防规则R1", properties: { type: "操作顺序", priority: "高" }, createdAt: "2024-01-05", updatedAt: "2024-01-12" },
];

const generateMockRelations = (): KnowledgeRelation[] => [
  { id: "r1", sourceId: "e1", targetId: "e3", type: "LOCATED_IN", properties: {} },
  { id: "r2", sourceId: "e2", targetId: "e3", type: "LOCATED_IN", properties: {} },
  { id: "r3", sourceId: "e1", targetId: "e2", type: "PROTECTED_BY", properties: {} },
  { id: "r4", sourceId: "e4", targetId: "e5", type: "EXECUTED", properties: {} },
  { id: "r5", sourceId: "e5", targetId: "e1", type: "TARGET", properties: {} },
  { id: "r6", sourceId: "e6", targetId: "e2", type: "APPLIES_TO", properties: {} },
];

const mockQueryResult: KnowledgeQueryResult = {
  entities: generateMockEntities(),
  relations: generateMockRelations(),
  executionTime: 23,
};

// Entity type styling with GMCP color scheme
const entityTypeStyles: Record<string, { color: string; icon: string; glow: string; importance: number }> = {
  Device: { color: "#00ffd0", icon: "⚡", glow: "rgba(0, 255, 208, 0.5)", importance: 1 },
  Station: { color: "#00ff91", icon: "🏭", glow: "rgba(0, 255, 145, 0.5)", importance: 1.2 },
  Person: { color: "#a78bfa", icon: "👤", glow: "rgba(167, 139, 250, 0.5)", importance: 0.8 },
  Event: { color: "#ffc800", icon: "📋", glow: "rgba(255, 200, 0, 0.5)", importance: 0.9 },
  Rule: { color: "#ff6b8a", icon: "📜", glow: "rgba(255, 107, 138, 0.5)", importance: 0.85 },
};

// Relation type colors
const relationTypeStyles: Record<string, { color: string; dashArray?: string }> = {
  LOCATED_IN: { color: "#00ffd0" },
  PROTECTED_BY: { color: "#ff6b8a" },
  EXECUTED: { color: "#a78bfa" },
  TARGET: { color: "#ffc800", dashArray: "5,5" },
  APPLIES_TO: { color: "#00ff91" },
  CONNECTED_TO: { color: "#648cff" },
  DEPENDS_ON: { color: "#ff8c00", dashArray: "8,4" },
  HAS_EVENT: { color: "#00bfff" },
};

// ══════════════════════════════════════════════════════════════════════════════
// Graph Node/Edge Interfaces
// ══════════════════════════════════════════════════════════════════════════════

interface GraphNode {
  id: string;
  x: number;
  y: number;
  entity: KnowledgeEntity;
}

// ══════════════════════════════════════════════════════════════════════════════
// Entity Form Interface
// ══════════════════════════════════════════════════════════════════════════════

interface EntityFormData {
  type: string;
  name: string;
  properties: Record<string, string>;
}

interface RelationFormData {
  sourceId: string;
  targetId: string;
  type: string;
}

const ENTITY_TYPES = ["Device", "Station", "Person", "Event", "Rule"];
const RELATION_TYPES = ["LOCATED_IN", "PROTECTED_BY", "EXECUTED", "TARGET", "APPLIES_TO", "CONNECTED_TO", "DEPENDS_ON"];


// ══════════════════════════════════════════════════════════════════════════════
// Entity Dialog Component (Sci-Fi Styled)
// ══════════════════════════════════════════════════════════════════════════════

function EntityDialog({
  isOpen,
  mode,
  entity,
  onClose,
  onSave,
}: {
  isOpen: boolean;
  mode: "create" | "edit";
  entity?: KnowledgeEntity | null;
  onClose: () => void;
  onSave: (data: EntityFormData) => void;
}) {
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

  const handleAddProperty = () => {
    if (newPropKey && newPropValue) {
      setFormData((prev) => ({
        ...prev,
        properties: { ...prev.properties, [newPropKey]: newPropValue },
      }));
      setNewPropKey("");
      setNewPropValue("");
    }
  };

  const handleRemoveProperty = (key: string) => {
    setFormData((prev) => {
      const newProps = { ...prev.properties };
      delete newProps[key];
      return { ...prev, properties: newProps };
    });
  };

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
}

// ══════════════════════════════════════════════════════════════════════════════
// Relationship Dialog Component (Sci-Fi Styled)
// ══════════════════════════════════════════════════════════════════════════════

function RelationshipDialog({
  isOpen,
  entities,
  onClose,
  onSave,
}: {
  isOpen: boolean;
  entities: KnowledgeEntity[];
  onClose: () => void;
  onSave: (data: RelationFormData) => void;
}) {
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
                  <span>→</span>
                  <span>{formData.type}</span>
                  <span>→</span>
                </motion.div>
                <span style={{ color: entityTypeStyles[entities.find((e) => e.id === formData.targetId)?.type || "Device"]?.color }}>
                  {entities.find((e) => e.id === formData.targetId)?.name || "?"}
                </span>
              </div>
            </motion.div>
          </div>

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
}

// ══════════════════════════════════════════════════════════════════════════════
// Delete Confirmation Dialog (Sci-Fi Styled)
// ══════════════════════════════════════════════════════════════════════════════

function DeleteConfirmDialog({
  isOpen,
  entityName,
  onClose,
  onConfirm,
}: {
  isOpen: boolean;
  entityName: string;
  onClose: () => void;
  onConfirm: () => void;
}) {
  if (!isOpen) return null;

  return (
    <AnimatePresence>
      <motion.div
        className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 backdrop-blur-md"
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        exit={{ opacity: 0 }}
      >
        <motion.div
          className="relative w-full max-w-md mx-4 rounded-2xl overflow-hidden"
          initial={{ scale: 0.9, y: 20 }}
          animate={{ scale: 1, y: 0 }}
          exit={{ scale: 0.9, y: 20 }}
          style={{
            background: "linear-gradient(180deg, rgba(30, 15, 20, 0.98) 0%, rgba(20, 10, 15, 0.99) 100%)",
            border: "1px solid rgba(255, 55, 90, 0.4)",
            boxShadow: "0 0 40px rgba(255, 55, 90, 0.3), inset 0 1px 0 rgba(255,255,255,0.05)",
          }}
        >
          <div className="relative p-5 border-b border-white/10 flex items-center gap-4">
            <motion.div
              className="w-12 h-12 rounded-xl flex items-center justify-center bg-red-500/20"
              animate={{
                boxShadow: ["0 0 15px rgba(255,55,90,0.3)", "0 0 25px rgba(255,55,90,0.5)", "0 0 15px rgba(255,55,90,0.3)"]
              }}
              transition={{ duration: 1.5, repeat: Infinity }}
            >
              <AlertTriangle className="w-6 h-6 text-red-400" />
            </motion.div>
            <h3 className="text-lg font-display font-bold text-white">
              Confirm Delete
            </h3>
          </div>

          <div className="relative p-6">
            <p className="text-sm text-gray-300 leading-relaxed">
              Are you sure you want to delete{" "}
              <span className="font-bold text-white bg-white/10 px-2 py-0.5 rounded">{entityName}</span>?
              <br />
              <span className="text-red-400/80 text-xs mt-2 block">
                This action cannot be undone and will remove all related relationships.
              </span>
            </p>
          </div>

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
              onClick={onConfirm}
              className="px-5 py-2.5 rounded-lg text-sm font-medium text-white flex items-center gap-2 bg-gradient-to-r from-red-600 to-red-500"
              style={{ boxShadow: "0 0 20px rgba(255, 55, 90, 0.4)" }}
              whileHover={{ scale: 1.02, boxShadow: "0 0 30px rgba(255, 55, 90, 0.5)" }}
              whileTap={{ scale: 0.98 }}
            >
              <Trash2 className="w-4 h-4" />
              <span>Delete</span>
            </motion.button>
          </div>
        </motion.div>
      </motion.div>
    </AnimatePresence>
  );
}

// ══════════════════════════════════════════════════════════════════════════════
// Search Panel Component (Sci-Fi Styled)
// ══════════════════════════════════════════════════════════════════════════════

function SearchPanel({
  searchTerm,
  onSearchChange,
  filterType,
  onFilterChange,
}: {
  searchTerm: string;
  onSearchChange: (value: string) => void;
  filterType: string;
  onFilterChange: (value: string) => void;
}) {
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
}

// ══════════════════════════════════════════════════════════════════════════════
// Main Component
// ══════════════════════════════════════════════════════════════════════════════

export function KnowledgeGraphExplorer() {
  const { t } = useTranslation("knowledgeGraph");
  const { isMobile, isTablet } = useMobile();

  // ═══════════════════════════════════════════════════════════════════════════
  // Neo4j API Integration
  // ═══════════════════════════════════════════════════════════════════════════

  const { data: isConnected } = useNeo4jHealth();

  const { execute: executeNeo4jQuery, isPending: isApiLoading, error: apiError } = useNeo4jMutation({
    onSuccess: (result) => {
      if (result.success && result.data) {
        const transformed = transformToKnowledgeFormat(result.data);
        setQueryResult(transformed);
        addQuery(cypherQuery, {
          executionTime: transformed.executionTime,
          resultCount: transformed.entities.length,
        });
      }
    },
    onError: (error) => {
      console.error("Neo4j query error:", error);
      setQueryResult(mockQueryResult);
    },
  });

  const { history: queryHistoryItems, addQuery, removeQuery: removeHistoryItem, clearHistory } = useQueryHistory({
    storageKey: 'knowledge-graph-query-history',
    maxItems: 20,
  });

  // ═══════════════════════════════════════════════════════════════════════════
  // Component State
  // ═══════════════════════════════════════════════════════════════════════════

  const [queryResult, setQueryResult] = useState<KnowledgeQueryResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [cypherQuery, setCypherQuery] = useState("MATCH (n)-[r]->(m) RETURN n, r, m LIMIT 25");
  const [activeTab, setActiveTab] = useState<"graph" | "table" | "json">("graph");
  const [selectedEntity, setSelectedEntity] = useState<KnowledgeEntity | null>(null);
  const [graphNodes, setGraphNodes] = useState<GraphNode[]>([]);
  const [dragging, setDragging] = useState<string | null>(null);
  const [offset, setOffset] = useState({ x: 0, y: 0 });
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [useMockData, setUseMockData] = useState(true);
  const [searchTerm, setSearchTerm] = useState("");
  const [filterType, setFilterType] = useState("");
  const svgRef = useRef<SVGSVGElement>(null);

  // CRUD dialog states
  const [entityDialogOpen, setEntityDialogOpen] = useState(false);
  const [entityDialogMode, setEntityDialogMode] = useState<"create" | "edit">("create");
  const [relationDialogOpen, setRelationDialogOpen] = useState(false);
  const [deleteDialogOpen, setDeleteDialogOpen] = useState(false);
  const [entityToDelete, setEntityToDelete] = useState<KnowledgeEntity | null>(null);
  const [entities, setEntities] = useState<KnowledgeEntity[]>(generateMockEntities());
  const [relations, setRelations] = useState<KnowledgeRelation[]>(generateMockRelations());
  const [expandedNodes, setExpandedNodes] = useState<Set<string>>(new Set());
  const [hoveredNode, setHoveredNode] = useState<string | null>(null);

  // Load initial data
  useEffect(() => {
    executeQuery();
  }, []);

  // Convert entities to graph nodes with force-directed layout
  useEffect(() => {
    if (!queryResult) return;

    const nodes: GraphNode[] = queryResult.entities.map((entity, idx) => {
      const angle = (idx / queryResult.entities.length) * 2 * Math.PI;
      const radius = 200;
      const importance = entityTypeStyles[entity.type]?.importance || 1;
      return {
        id: entity.id,
        x: 400 + Math.cos(angle) * radius * (0.8 + Math.random() * 0.4),
        y: 250 + Math.sin(angle) * radius * (0.8 + Math.random() * 0.4),
        entity,
      };
    });

    setGraphNodes(nodes);
  }, [queryResult]);

  // Filter graph nodes based on search
  const filteredNodes = useMemo(() => {
    return graphNodes.filter((node) => {
      const matchesSearch = searchTerm === "" ||
        node.entity.name.toLowerCase().includes(searchTerm.toLowerCase());
      const matchesFilter = filterType === "" || node.entity.type === filterType;
      return matchesSearch && matchesFilter;
    });
  }, [graphNodes, searchTerm, filterType]);

  const filteredNodeIds = useMemo(() => new Set(filteredNodes.map(n => n.id)), [filteredNodes]);

  // ═══════════════════════════════════════════════════════════════════════════
  // Query Execution
  // ═══════════════════════════════════════════════════════════════════════════

  const executeQuery = async () => {
    setLoading(true);
    try {
      if (useMockData || !isConnected) {
        await new Promise((r) => setTimeout(r, 500));
        setQueryResult(mockQueryResult);
        addQuery(cypherQuery, {
          executionTime: mockQueryResult.executionTime,
          resultCount: mockQueryResult.entities.length,
        });
      } else {
        await executeNeo4jQuery({ query: cypherQuery });
      }
    } catch (error) {
      console.error("Query execution error:", error);
      setQueryResult(mockQueryResult);
    } finally {
      setLoading(false);
    }
  };

  const getNodePosition = (nodeId: string) => {
    const node = graphNodes.find((n) => n.id === nodeId);
    return node ? { x: node.x, y: node.y } : { x: 0, y: 0 };
  };

  const handleNodeMouseDown = (e: React.MouseEvent, nodeId: string) => {
    e.preventDefault();
    setDragging(nodeId);
    const node = graphNodes.find((n) => n.id === nodeId);
    if (node && svgRef.current) {
      const rect = svgRef.current.getBoundingClientRect();
      setOffset({
        x: e.clientX - rect.left - node.x,
        y: e.clientY - rect.top - node.y,
      });
    }
  };

  const handleMouseMove = useCallback(
    (e: React.MouseEvent) => {
      if (!dragging || !svgRef.current) return;
      const rect = svgRef.current.getBoundingClientRect();
      const x = e.clientX - rect.left - offset.x;
      const y = e.clientY - rect.top - offset.y;

      setGraphNodes((nodes) =>
        nodes.map((n) => (n.id === dragging ? { ...n, x, y } : n))
      );
    },
    [dragging, offset]
  );

  const handleMouseUp = () => {
    setDragging(null);
  };

  // ═══════════════════════════════════════════════════════════════════════════
  // Double-click Node Expansion
  // ═══════════════════════════════════════════════════════════════════════════

  const generateExpandedEntities = (nodeId: string): { entities: KnowledgeEntity[]; relations: KnowledgeRelation[] } => {
    const baseEntity = queryResult?.entities.find((e) => e.id === nodeId);
    if (!baseEntity) return { entities: [], relations: [] };

    const expandedEntities: KnowledgeEntity[] = [
      {
        id: `exp_${nodeId}_1`,
        type: "Device",
        name: `${baseEntity.name}-相关设备A`,
        properties: { status: "运行中", priority: "高" },
        createdAt: new Date().toISOString().split("T")[0],
        updatedAt: new Date().toISOString().split("T")[0],
      },
      {
        id: `exp_${nodeId}_2`,
        type: "Event",
        name: `${baseEntity.name}-维护记录`,
        properties: { date: "2024-01-15", result: "正常" },
        createdAt: new Date().toISOString().split("T")[0],
        updatedAt: new Date().toISOString().split("T")[0],
      },
    ];

    const expandedRelations: KnowledgeRelation[] = [
      {
        id: `rel_exp_${nodeId}_1`,
        sourceId: nodeId,
        targetId: `exp_${nodeId}_1`,
        type: "CONNECTED_TO",
        properties: {},
      },
      {
        id: `rel_exp_${nodeId}_2`,
        sourceId: nodeId,
        targetId: `exp_${nodeId}_2`,
        type: "HAS_EVENT",
        properties: {},
      },
    ];

    return { entities: expandedEntities, relations: expandedRelations };
  };

  const handleNodeDoubleClick = useCallback((nodeId: string) => {
    if (expandedNodes.has(nodeId)) {
      setExpandedNodes((prev) => {
        const newSet = new Set(prev);
        newSet.delete(nodeId);
        return newSet;
      });

      setQueryResult((prev) => {
        if (!prev) return null;
        return {
          ...prev,
          entities: prev.entities.filter((e) => !e.id.startsWith(`exp_${nodeId}_`)),
          relations: prev.relations.filter((r) => !r.id.startsWith(`rel_exp_${nodeId}_`)),
        };
      });
    } else {
      const { entities: newEntities, relations: newRelations } = generateExpandedEntities(nodeId);

      if (newEntities.length > 0) {
        setExpandedNodes((prev) => new Set(prev).add(nodeId));

        setQueryResult((prev) => {
          if (!prev) return null;
          return {
            ...prev,
            entities: [...prev.entities, ...newEntities],
            relations: [...prev.relations, ...newRelations],
          };
        });
      }
    }
  }, [expandedNodes, queryResult]);

  // ═══════════════════════════════════════════════════════════════════════════
  // CRUD Handlers
  // ═══════════════════════════════════════════════════════════════════════════

  const handleCreateEntity = () => {
    setSelectedEntity(null);
    setEntityDialogMode("create");
    setEntityDialogOpen(true);
  };

  const handleEditEntity = () => {
    if (selectedEntity) {
      setEntityDialogMode("edit");
      setEntityDialogOpen(true);
    }
  };

  const handleDeleteEntity = () => {
    if (selectedEntity) {
      setEntityToDelete(selectedEntity);
      setDeleteDialogOpen(true);
    }
  };

  const handleSaveEntity = (data: EntityFormData) => {
    if (entityDialogMode === "create") {
      const newEntity: KnowledgeEntity = {
        id: `e${Date.now()}`,
        type: data.type,
        name: data.name,
        properties: data.properties,
        createdAt: new Date().toISOString().split("T")[0],
        updatedAt: new Date().toISOString().split("T")[0],
      };
      setEntities((prev) => [...prev, newEntity]);
      setQueryResult((prev) =>
        prev
          ? { ...prev, entities: [...prev.entities, newEntity] }
          : { entities: [newEntity], relations: [], executionTime: 0 }
      );
    } else if (selectedEntity) {
      const updatedEntity: KnowledgeEntity = {
        ...selectedEntity,
        type: data.type,
        name: data.name,
        properties: data.properties,
        updatedAt: new Date().toISOString().split("T")[0],
      };
      setEntities((prev) =>
        prev.map((e) => (e.id === selectedEntity.id ? updatedEntity : e))
      );
      setQueryResult((prev) =>
        prev
          ? {
              ...prev,
              entities: prev.entities.map((e) =>
                e.id === selectedEntity.id ? updatedEntity : e
              ),
            }
          : null
      );
      setSelectedEntity(updatedEntity);
    }
    setEntityDialogOpen(false);
  };

  const handleConfirmDelete = () => {
    if (entityToDelete) {
      setEntities((prev) => prev.filter((e) => e.id !== entityToDelete.id));
      setRelations((prev) =>
        prev.filter(
          (r) => r.sourceId !== entityToDelete.id && r.targetId !== entityToDelete.id
        )
      );
      setQueryResult((prev) =>
        prev
          ? {
              ...prev,
              entities: prev.entities.filter((e) => e.id !== entityToDelete.id),
              relations: prev.relations.filter(
                (r) => r.sourceId !== entityToDelete.id && r.targetId !== entityToDelete.id
              ),
            }
          : null
      );
      if (selectedEntity?.id === entityToDelete.id) {
        setSelectedEntity(null);
      }
    }
    setDeleteDialogOpen(false);
    setEntityToDelete(null);
  };

  const handleCreateRelation = () => {
    setRelationDialogOpen(true);
  };

  const handleSaveRelation = (data: RelationFormData) => {
    const newRelation: KnowledgeRelation = {
      id: `r${Date.now()}`,
      sourceId: data.sourceId,
      targetId: data.targetId,
      type: data.type,
      properties: {},
    };
    setRelations((prev) => [...prev, newRelation]);
    setQueryResult((prev) =>
      prev
        ? { ...prev, relations: [...prev.relations, newRelation] }
        : { entities: [], relations: [newRelation], executionTime: 0 }
    );
    setRelationDialogOpen(false);
  };

  // Check if node is connected to selected/hovered
  const isNodeRelated = useCallback((nodeId: string) => {
    if (!selectedEntity && !hoveredNode) return false;
    const targetId = selectedEntity?.id || hoveredNode;
    return queryResult?.relations.some(
      (r) => (r.sourceId === targetId && r.targetId === nodeId) ||
             (r.targetId === targetId && r.sourceId === nodeId)
    );
  }, [selectedEntity, hoveredNode, queryResult]);

  // ═══════════════════════════════════════════════════════════════════════════
  // Render
  // ═══════════════════════════════════════════════════════════════════════════

  return (
    <div className="min-h-screen relative overflow-hidden">
      {/* Animated Background */}
      <div className="fixed inset-0 pointer-events-none">
        <AnimatedGrid
          opacity={0.015}
          color={`rgba(0, 255, 208, VAR)`}
          animate={true}
        />
        <EnergyParticles count={15} />
        {/* GMCP gradient overlay */}
        <div
          className="absolute inset-0"
          style={{
            background: GMCP_BG_GRADIENT,
          }}
        />
      </div>

      <div className="relative z-10 p-6 animate-fade-in">
        {/* Header */}
        <PageHeader
          icon={
            <motion.div
              animate={{
                rotate: [0, 360],
              }}
              transition={{ duration: 20, repeat: Infinity, ease: "linear" }}
            >
              <Brain className="w-6 h-6" />
            </motion.div>
          }
          title={t("title")}
          subtitle={t("subtitle")}
          platform="gmcp"
          actions={
            <div className="flex items-center gap-3">
              <motion.button
                onClick={handleCreateEntity}
                className="px-4 py-2 rounded-lg text-sm font-medium text-black flex items-center gap-2"
                style={{
                  background: `linear-gradient(135deg, ${GMCP_PRIMARY}, ${GMCP_PRIMARY}cc)`,
                  boxShadow: `0 0 20px ${GMCP_GLOW}`,
                }}
                whileHover={{ scale: 1.05, boxShadow: `0 0 30px ${GMCP_GLOW}` }}
                whileTap={{ scale: 0.95 }}
              >
                <Plus className="w-4 h-4" />
                <span>{t("newEntity")}</span>
              </motion.button>
              <motion.button
                onClick={handleCreateRelation}
                disabled={entities.length < 2}
                className="px-4 py-2 rounded-lg text-sm font-medium flex items-center gap-2 disabled:opacity-50"
                style={{
                  background: "rgba(255,255,255,0.05)",
                  border: `1px solid ${GMCP_PRIMARY}50`,
                  color: GMCP_PRIMARY,
                }}
                whileHover={{ scale: 1.05, background: `${GMCP_PRIMARY}20` }}
                whileTap={{ scale: 0.95 }}
              >
                <GitBranch className="w-4 h-4" />
                <span>{t("addRelation")}</span>
              </motion.button>
            </div>
          }
        />

        {/* Main content */}
        <div className={`relative grid ${isMobile ? 'grid-cols-1 gap-4' : 'grid-cols-12 gap-6'} mt-6`}>
          {/* Collapsible Query panel - Left sidebar */}
          <AnimatePresence>
            {!sidebarCollapsed && (
              <motion.div
                className={isMobile ? 'space-y-4' : 'col-span-12 lg:col-span-4 xl:col-span-3 space-y-4'}
                initial={{ opacity: 0, x: -20 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0, x: -20 }}
                transition={{ duration: 0.3 }}
              >
                {/* Search Panel */}
                <motion.div
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: 0.1 }}
                >
                  <SearchPanel
                    searchTerm={searchTerm}
                    onSearchChange={setSearchTerm}
                    filterType={filterType}
                    onFilterChange={setFilterType}
                  />
                </motion.div>

                {/* Cypher editor */}
                <motion.div
                  className="rounded-xl overflow-hidden"
                  style={{
                    background: "linear-gradient(180deg, rgba(10, 20, 35, 0.9) 0%, rgba(5, 15, 30, 0.95) 100%)",
                    border: `1px solid rgba(0, 255, 208, 0.2)`,
                    boxShadow: `0 4px 20px rgba(0, 0, 0, 0.3)`,
                  }}
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: 0.15 }}
                >
                  <div className="p-4 border-b border-white/10 flex items-center gap-2">
                    <Zap className="w-4 h-4 text-[#00ffd0]" />
                    <h3 className="text-sm font-display font-bold text-white">
                      {t("cypherEditor")}
                    </h3>
                  </div>
                  <div className="h-[180px] overflow-hidden">
                    <CypherEditor
                      value={cypherQuery}
                      onChange={setCypherQuery}
                      height="100%"
                    />
                  </div>
                  <div className="text-2xs text-gray-500 px-4 pt-2 font-mono">
                    {t("autocompleteHint")}
                  </div>
                  <div className="p-4 border-t border-white/10">
                    <motion.button
                      onClick={executeQuery}
                      disabled={loading}
                      className="w-full py-2.5 rounded-lg text-sm font-medium text-black flex items-center justify-center gap-2"
                      style={{
                        background: `linear-gradient(135deg, ${GMCP_PRIMARY}, ${GMCP_PRIMARY}cc)`,
                        boxShadow: `0 0 15px ${GMCP_GLOW}`,
                      }}
                      whileHover={{ boxShadow: `0 0 25px ${GMCP_GLOW}` }}
                      whileTap={{ scale: 0.98 }}
                    >
                      {loading ? (
                        <motion.div
                          className="w-4 h-4 border-2 border-black/30 border-t-black rounded-full"
                          animate={{ rotate: 360 }}
                          transition={{ duration: 1, repeat: Infinity, ease: "linear" }}
                        />
                      ) : (
                        <>
                          <Sparkles className="w-4 h-4" />
                          <span>{t("execute")}</span>
                        </>
                      )}
                    </motion.button>
                  </div>
                </motion.div>

                {/* Data Source Toggle */}
                <motion.div
                  className="p-4 rounded-xl"
                  style={{
                    background: "linear-gradient(135deg, rgba(10, 20, 35, 0.9) 0%, rgba(5, 15, 30, 0.95) 100%)",
                    border: `1px solid rgba(255, 255, 255, 0.1)`,
                  }}
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: 0.2 }}
                >
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <Database className="w-4 h-4 text-gray-400" />
                      <span className="text-sm font-display font-bold text-white">
                        数据源
                      </span>
                    </div>
                    <div className="flex items-center gap-2">
                      {isConnected ? (
                        <Wifi className="w-3 h-3 text-green-400" />
                      ) : (
                        <WifiOff className="w-3 h-3 text-red-400" />
                      )}
                      <motion.button
                        onClick={() => setUseMockData(!useMockData)}
                        className="px-3 py-1 text-xs font-mono rounded-full transition-colors"
                        style={{
                          background: useMockData ? "rgba(255, 200, 0, 0.15)" : "rgba(0, 255, 145, 0.15)",
                          border: `1px solid ${useMockData ? "rgba(255, 200, 0, 0.4)" : "rgba(0, 255, 145, 0.4)"}`,
                          color: useMockData ? "#ffc800" : "#00ff91",
                        }}
                        whileHover={{ scale: 1.05 }}
                        whileTap={{ scale: 0.95 }}
                      >
                        {useMockData ? "模拟数据" : "Neo4j API"}
                      </motion.button>
                    </div>
                  </div>
                  {apiError && (
                    <div className="mt-2 text-xs text-red-400 bg-red-500/10 p-2 rounded-lg border border-red-500/20">
                      API错误: {apiError.message}
                    </div>
                  )}
                </motion.div>

                {/* Query history */}
                <motion.div
                  className="p-4 rounded-xl"
                  style={{
                    background: "linear-gradient(135deg, rgba(10, 20, 35, 0.9) 0%, rgba(5, 15, 30, 0.95) 100%)",
                    border: `1px solid rgba(255, 255, 255, 0.1)`,
                  }}
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: 0.25 }}
                >
                  <div className="flex items-center justify-between mb-3">
                    <div className="flex items-center gap-2">
                      <Clock className="w-4 h-4 text-gray-400" />
                      <h3 className="text-sm font-display font-bold text-white">
                        {t("queryHistory")}
                      </h3>
                    </div>
                    {queryHistoryItems.length > 0 && (
                      <motion.button
                        onClick={clearHistory}
                        className="p-1.5 rounded-lg hover:bg-red-500/20 transition-colors"
                        title="清除历史"
                        whileHover={{ scale: 1.1 }}
                        whileTap={{ scale: 0.9 }}
                      >
                        <Trash className="w-3 h-3 text-gray-500 hover:text-red-400" />
                      </motion.button>
                    )}
                  </div>
                  <div className="space-y-1.5 max-h-[150px] overflow-y-auto scrollbar-thin">
                    {queryHistoryItems.length === 0 ? (
                      <div className="text-sm text-gray-500 text-center py-4 font-mono">{t("noHistory")}</div>
                    ) : (
                      queryHistoryItems.map((item, idx) => (
                        <motion.div
                          key={idx}
                          className="group flex items-center gap-2 p-2 rounded-lg bg-black/30 hover:bg-white/5 transition-colors cursor-pointer"
                          onClick={() => setCypherQuery(item.query)}
                          whileHover={{ x: 2 }}
                        >
                          <span className="flex-1 text-xs font-mono text-gray-400 truncate">
                            {truncateQuery(item.query, 35)}
                          </span>
                          <span className="text-2xs text-gray-600 whitespace-nowrap">
                            {formatQueryTimestamp(item.timestamp)}
                          </span>
                          <motion.button
                            onClick={(e) => {
                              e.stopPropagation();
                              removeHistoryItem(idx);
                            }}
                            className="opacity-0 group-hover:opacity-100 p-1 rounded hover:bg-red-500/20 transition-all"
                            whileHover={{ scale: 1.1 }}
                          >
                            <X className="w-3 h-3 text-gray-500 hover:text-red-400" />
                          </motion.button>
                        </motion.div>
                      ))
                    )}
                  </div>
                </motion.div>

                {/* Entity details */}
                <motion.div
                  className="p-4 rounded-xl"
                  style={{
                    background: selectedEntity
                      ? `linear-gradient(135deg, ${entityTypeStyles[selectedEntity.type]?.color}08, rgba(5, 15, 30, 0.95))`
                      : "linear-gradient(135deg, rgba(10, 20, 35, 0.9) 0%, rgba(5, 15, 30, 0.95) 100%)",
                    border: `1px solid ${selectedEntity ? entityTypeStyles[selectedEntity.type]?.color + "40" : "rgba(255, 255, 255, 0.1)"}`,
                    boxShadow: selectedEntity ? `0 0 20px ${entityTypeStyles[selectedEntity.type]?.glow}` : "none",
                    transition: "all 0.3s ease",
                  }}
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: 0.3 }}
                >
                  <div className="flex items-center gap-2 mb-4">
                    <Network className="w-4 h-4 text-gray-400" />
                    <h3 className="text-sm font-display font-bold text-white">
                      {selectedEntity ? "Entity Details" : "Select an Entity"}
                    </h3>
                  </div>
                  {selectedEntity ? (
                    <motion.div
                      className="space-y-3"
                      initial={{ opacity: 0 }}
                      animate={{ opacity: 1 }}
                    >
                      <div className="flex items-center gap-3">
                        <motion.span
                          className="text-2xl"
                          animate={{ scale: [1, 1.1, 1] }}
                          transition={{ duration: 2, repeat: Infinity }}
                        >
                          {entityTypeStyles[selectedEntity.type]?.icon || "●"}
                        </motion.span>
                        <div>
                          <div className="font-bold text-white">{selectedEntity.name}</div>
                          <div
                            className="text-xs font-mono"
                            style={{ color: entityTypeStyles[selectedEntity.type]?.color }}
                          >
                            {selectedEntity.type}
                          </div>
                        </div>
                      </div>
                      <div className="h-px bg-gradient-to-r from-transparent via-white/20 to-transparent" />
                      <div className="space-y-1.5">
                        {Object.entries(selectedEntity.properties).map(([key, value]) => (
                          <div key={key} className="flex justify-between text-xs p-1.5 rounded bg-black/20">
                            <span className="text-[#00ffd0] font-mono">{key}:</span>
                            <span className="text-white">{String(value)}</span>
                          </div>
                        ))}
                      </div>
                      <div className="text-2xs text-gray-500 mt-2 font-mono">
                        Created: {selectedEntity.createdAt} | Updated: {selectedEntity.updatedAt}
                      </div>
                      <div className="flex items-center gap-2 mt-4 pt-3 border-t border-white/10">
                        <motion.button
                          onClick={handleEditEntity}
                          className="flex-1 py-2 rounded-lg text-xs font-medium flex items-center justify-center gap-1.5 bg-white/5 border border-white/10 hover:bg-white/10 text-gray-300"
                          whileHover={{ scale: 1.02 }}
                          whileTap={{ scale: 0.98 }}
                        >
                          <Edit2 className="w-3 h-3" />
                          <span>Edit</span>
                        </motion.button>
                        <motion.button
                          onClick={handleDeleteEntity}
                          className="flex-1 py-2 rounded-lg text-xs font-medium flex items-center justify-center gap-1.5 bg-red-500/10 border border-red-500/20 hover:bg-red-500/20 text-red-400"
                          whileHover={{ scale: 1.02 }}
                          whileTap={{ scale: 0.98 }}
                        >
                          <Trash2 className="w-3 h-3" />
                          <span>Delete</span>
                        </motion.button>
                      </div>
                    </motion.div>
                  ) : (
                    <div className="text-center py-8 text-gray-500">
                      <motion.div
                        className="text-3xl mb-2"
                        animate={{ y: [0, -5, 0] }}
                        transition={{ duration: 2, repeat: Infinity }}
                      >
                        👆
                      </motion.div>
                      <div className="text-sm font-mono">Click an entity to view details</div>
                    </div>
                  )}
                </motion.div>
              </motion.div>
            )}
          </AnimatePresence>

          {/* Results panel */}
          <div className={isMobile ? '' : `col-span-12 transition-all duration-300 ${
            sidebarCollapsed ? "lg:col-span-12" : "lg:col-span-8 xl:col-span-9"
          }`}>
            <motion.div
              className="rounded-2xl overflow-hidden relative"
              style={{
                background: "linear-gradient(180deg, rgba(10, 20, 35, 0.95) 0%, rgba(5, 15, 30, 0.98) 100%)",
                border: `1px solid ${GMCP_PRIMARY}30`,
                boxShadow: `0 0 40px rgba(0, 0, 0, 0.4), inset 0 1px 0 rgba(255,255,255,0.03)`,
              }}
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
            >
              {/* Floating toggle button for sidebar */}
              <motion.button
                onClick={() => setSidebarCollapsed(!sidebarCollapsed)}
                className="absolute top-4 left-4 z-20 p-2 rounded-lg"
                style={{
                  background: "rgba(0, 0, 0, 0.6)",
                  border: `1px solid ${GMCP_PRIMARY}40`,
                  backdropFilter: "blur(8px)",
                }}
                whileHover={{ scale: 1.1, boxShadow: `0 0 15px ${GMCP_GLOW}` }}
                whileTap={{ scale: 0.95 }}
                title={sidebarCollapsed ? "Show Query Panel" : "Hide Query Panel"}
              >
                {sidebarCollapsed ? (
                  <ChevronRight className="w-4 h-4 text-[#00ffd0]" />
                ) : (
                  <ChevronLeft className="w-4 h-4 text-[#00ffd0]" />
                )}
              </motion.button>

              {/* Tabs */}
              <div className="flex items-center justify-between p-4 border-b border-white/10">
                <div className="flex items-center gap-1 ml-12">
                  {(["graph", "table", "json"] as const).map((tab) => (
                    <motion.button
                      key={tab}
                      onClick={() => setActiveTab(tab)}
                      className="px-4 py-2 text-xs font-mono font-bold uppercase rounded-lg transition-all"
                      style={{
                        background: activeTab === tab ? `${GMCP_PRIMARY}` : "transparent",
                        color: activeTab === tab ? "#000" : "#9ca3af",
                        boxShadow: activeTab === tab ? `0 0 15px ${GMCP_GLOW}` : "none",
                      }}
                      whileHover={{ scale: 1.05 }}
                      whileTap={{ scale: 0.95 }}
                    >
                      {tab === "graph" && "🔗 "}
                      {tab === "table" && "📊 "}
                      {tab === "json" && "{ } "}
                      {tab}
                    </motion.button>
                  ))}
                </div>
                {queryResult && (
                  <motion.div
                    className="text-xs font-mono px-3 py-1.5 rounded-full"
                    style={{
                      background: `${GMCP_PRIMARY}15`,
                      border: `1px solid ${GMCP_PRIMARY}30`,
                      color: GMCP_PRIMARY,
                    }}
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                  >
                    {filteredNodes.length}/{queryResult.entities.length} entities • {queryResult.relations.length} relations •{" "}
                    {queryResult.executionTime}ms
                  </motion.div>
                )}
              </div>

              {/* Result content */}
              <div className="p-4" style={{ minHeight: 500 }}>
                {loading ? (
                  <div className="flex items-center justify-center h-[480px]">
                    <motion.div
                      className="w-16 h-16 rounded-full"
                      style={{
                        border: `3px solid ${GMCP_PRIMARY}20`,
                        borderTopColor: GMCP_PRIMARY,
                      }}
                      animate={{ rotate: 360 }}
                      transition={{ duration: 1, repeat: Infinity, ease: "linear" }}
                    />
                  </div>
                ) : activeTab === "graph" ? (
                  // Graph view
                  <div className="h-[480px] relative">
                    {/* Double-click hint */}
                    <motion.div
                      className="absolute top-2 left-2 z-10 text-2xs px-3 py-1.5 rounded-lg font-mono"
                      style={{
                        background: "rgba(0, 0, 0, 0.7)",
                        border: `1px solid ${GMCP_PRIMARY}30`,
                        color: GMCP_PRIMARY,
                        backdropFilter: "blur(4px)",
                      }}
                      initial={{ opacity: 0, y: -10 }}
                      animate={{ opacity: 1, y: 0 }}
                    >
                      Double-click a node to expand/collapse
                    </motion.div>
                    <svg
                      ref={svgRef}
                      width="100%"
                      height="100%"
                      onMouseMove={handleMouseMove}
                      onMouseUp={handleMouseUp}
                      onMouseLeave={handleMouseUp}
                      className="cursor-grab"
                      style={{ background: "transparent" }}
                    >
                      <defs>
                        {/* Entity glow filters */}
                        {Object.entries(entityTypeStyles).map(([type, style]) => (
                          <filter key={type} id={`glow-${type}`} x="-100%" y="-100%" width="300%" height="300%">
                            <feGaussianBlur stdDeviation="6" result="blur" />
                            <feFlood floodColor={style.color} floodOpacity="0.6" result="color" />
                            <feComposite in="color" in2="blur" operator="in" result="glow" />
                            <feMerge>
                              <feMergeNode in="glow" />
                              <feMergeNode in="SourceGraphic" />
                            </feMerge>
                          </filter>
                        ))}
                        {/* Selected node super glow */}
                        <filter id="selected-glow" x="-150%" y="-150%" width="400%" height="400%">
                          <feGaussianBlur stdDeviation="10" result="blur" />
                          <feFlood floodColor="#ffffff" floodOpacity="0.4" result="color" />
                          <feComposite in="color" in2="blur" operator="in" result="glow" />
                          <feMerge>
                            <feMergeNode in="glow" />
                            <feMergeNode in="glow" />
                            <feMergeNode in="SourceGraphic" />
                          </feMerge>
                        </filter>
                        {/* Arrow markers for each relation type */}
                        {Object.entries(relationTypeStyles).map(([type, style]) => (
                          <marker
                            key={`arrow-${type}`}
                            id={`arrow-${type}`}
                            markerWidth="12"
                            markerHeight="8"
                            refX="11"
                            refY="4"
                            orient="auto"
                          >
                            <polygon points="0 0, 12 4, 0 8" fill={style.color} opacity="0.8" />
                          </marker>
                        ))}
                        {/* Default arrow */}
                        <marker
                          id="arrowhead"
                          markerWidth="10"
                          markerHeight="7"
                          refX="9"
                          refY="3.5"
                          orient="auto"
                        >
                          <polygon points="0 0, 10 3.5, 0 7" fill={`${GMCP_PRIMARY}99`} />
                        </marker>
                        {/* Animated flow gradient */}
                        <linearGradient id="flow-gradient" x1="0%" y1="0%" x2="100%" y2="0%">
                          <stop offset="0%" stopColor="transparent">
                            <animate attributeName="stop-color" values="transparent;#00ffd0;transparent" dur="2s" repeatCount="indefinite" />
                          </stop>
                          <stop offset="50%" stopColor={GMCP_PRIMARY}>
                            <animate attributeName="offset" values="0;0.5;1" dur="2s" repeatCount="indefinite" />
                          </stop>
                          <stop offset="100%" stopColor="transparent" />
                        </linearGradient>
                      </defs>

                      {/* Relations */}
                      {queryResult?.relations.map((rel) => {
                        const source = getNodePosition(rel.sourceId);
                        const target = getNodePosition(rel.targetId);
                        const midX = (source.x + target.x) / 2;
                        const midY = (source.y + target.y) / 2;
                        const style = relationTypeStyles[rel.type] || { color: GMCP_PRIMARY };
                        const isHighlighted = filteredNodeIds.has(rel.sourceId) && filteredNodeIds.has(rel.targetId);
                        const isRelatedToSelected = selectedEntity &&
                          (rel.sourceId === selectedEntity.id || rel.targetId === selectedEntity.id);

                        return (
                          <g key={rel.id} style={{ opacity: isHighlighted ? 1 : 0.2 }}>
                            {/* Edge glow effect */}
                            {isRelatedToSelected && (
                              <line
                                x1={source.x}
                                y1={source.y}
                                x2={target.x}
                                y2={target.y}
                                stroke={style.color}
                                strokeWidth={6}
                                opacity={0.3}
                                strokeLinecap="round"
                              />
                            )}
                            <line
                              x1={source.x}
                              y1={source.y}
                              x2={target.x}
                              y2={target.y}
                              stroke={style.color}
                              strokeWidth={isRelatedToSelected ? 2.5 : 1.5}
                              strokeDasharray={style.dashArray}
                              markerEnd={`url(#arrow-${rel.type})`}
                              opacity={isRelatedToSelected ? 0.9 : 0.5}
                            />
                            {/* Relation label */}
                            <g transform={`translate(${midX}, ${midY - 8})`}>
                              <rect
                                x={-rel.type.length * 3}
                                y={-8}
                                width={rel.type.length * 6}
                                height={14}
                                rx={4}
                                fill="rgba(0,0,0,0.7)"
                                stroke={style.color}
                                strokeWidth={0.5}
                                opacity={0.8}
                              />
                              <text
                                textAnchor="middle"
                                fontSize={8}
                                fill={style.color}
                                fontFamily="JetBrains Mono, monospace"
                                dominantBaseline="central"
                              >
                                {rel.type}
                              </text>
                            </g>
                          </g>
                        );
                      })}

                      {/* Entities */}
                      {graphNodes.map((node) => {
                        const style = entityTypeStyles[node.entity.type] || { color: GMCP_PRIMARY, icon: "●", glow: GMCP_GLOW, importance: 1 };
                        const isSelected = selectedEntity?.id === node.id;
                        const isExpanded = expandedNodes.has(node.id);
                        const isExpandedChild = node.id.startsWith("exp_");
                        const isFiltered = filteredNodeIds.has(node.id);
                        const isRelated = isNodeRelated(node.id);
                        const isHovered = hoveredNode === node.id;
                        const baseSize = isExpandedChild ? 22 : 32 * style.importance;
                        const size = isSelected ? baseSize * 1.25 : isHovered ? baseSize * 1.1 : baseSize;

                        return (
                          <g
                            key={node.id}
                            transform={`translate(${node.x}, ${node.y})`}
                            onMouseDown={(e) => handleNodeMouseDown(e, node.id)}
                            onClick={() => setSelectedEntity(node.entity)}
                            onDoubleClick={() => !isExpandedChild && handleNodeDoubleClick(node.id)}
                            onMouseEnter={() => setHoveredNode(node.id)}
                            onMouseLeave={() => setHoveredNode(null)}
                            className="cursor-pointer"
                            style={{
                              opacity: isFiltered ? 1 : 0.15,
                              transition: "opacity 0.3s ease",
                            }}
                          >
                            {/* Expansion indicator ring */}
                            {isExpanded && (
                              <circle
                                r={size + 15}
                                fill="none"
                                stroke="#ffc800"
                                strokeWidth={2}
                                strokeDasharray="6,4"
                                opacity={0.6}
                              >
                                <animateTransform
                                  attributeName="transform"
                                  type="rotate"
                                  from="0 0 0"
                                  to="360 0 0"
                                  dur="10s"
                                  repeatCount="indefinite"
                                />
                              </circle>
                            )}

                            {/* Related node highlight */}
                            {isRelated && !isSelected && (
                              <circle
                                r={size + 8}
                                fill="none"
                                stroke={style.color}
                                strokeWidth={2}
                                opacity={0.4}
                              >
                                <animate
                                  attributeName="r"
                                  values={`${size + 6};${size + 12};${size + 6}`}
                                  dur="1.5s"
                                  repeatCount="indefinite"
                                />
                                <animate
                                  attributeName="opacity"
                                  values="0.4;0.1;0.4"
                                  dur="1.5s"
                                  repeatCount="indefinite"
                                />
                              </circle>
                            )}

                            {/* Outer glow ring for selected */}
                            {isSelected && (
                              <>
                                <circle
                                  r={size + 12}
                                  fill="none"
                                  stroke={style.color}
                                  strokeWidth={3}
                                  opacity={0.3}
                                >
                                  <animate
                                    attributeName="r"
                                    values={`${size + 10};${size + 18};${size + 10}`}
                                    dur="2s"
                                    repeatCount="indefinite"
                                  />
                                  <animate
                                    attributeName="opacity"
                                    values="0.3;0.1;0.3"
                                    dur="2s"
                                    repeatCount="indefinite"
                                  />
                                </circle>
                                <circle
                                  r={size + 6}
                                  fill="none"
                                  stroke={style.color}
                                  strokeWidth={2}
                                  opacity={0.5}
                                />
                              </>
                            )}

                            {/* Main node circle */}
                            <circle
                              r={size}
                              fill={isExpandedChild ? "rgba(15, 25, 40, 0.95)" : "rgba(10, 20, 35, 0.95)"}
                              stroke={isExpanded ? "#ffc800" : style.color}
                              strokeWidth={isSelected ? 3 : 2}
                              filter={isSelected ? "url(#selected-glow)" : `url(#glow-${node.entity.type})`}
                            />

                            {/* Inner gradient */}
                            <circle
                              r={size - 4}
                              fill={`url(#gradient-${node.entity.type})`}
                              opacity={0.3}
                            >
                              {isSelected && (
                                <animate
                                  attributeName="opacity"
                                  values="0.3;0.5;0.3"
                                  dur="1.5s"
                                  repeatCount="indefinite"
                                />
                              )}
                            </circle>

                            {/* Icon */}
                            <text
                              textAnchor="middle"
                              dominantBaseline="central"
                              fontSize={isExpandedChild ? 12 : 16 * style.importance}
                            >
                              {style.icon}
                            </text>

                            {/* Label */}
                            <text
                              y={size + 14}
                              textAnchor="middle"
                              fontSize={isExpandedChild ? 9 : 11}
                              fill="rgba(235, 245, 255, 0.9)"
                              fontFamily="'Exo 2', sans-serif"
                              fontWeight={isSelected ? 700 : 500}
                            >
                              {node.entity.name.length > 12
                                ? node.entity.name.substring(0, 12) + "..."
                                : node.entity.name}
                            </text>

                            {/* Type badge */}
                            <g transform={`translate(${size - 5}, ${-size + 5})`}>
                              <rect
                                x={-12}
                                y={-6}
                                width={24}
                                height={12}
                                rx={6}
                                fill={style.color}
                                opacity={0.9}
                              />
                              <text
                                textAnchor="middle"
                                dominantBaseline="central"
                                fontSize={6}
                                fill="#000"
                                fontFamily="JetBrains Mono, monospace"
                                fontWeight={700}
                              >
                                {node.entity.type.substring(0, 3).toUpperCase()}
                              </text>
                            </g>

                            {/* Double-click hint tooltip */}
                            {!isExpandedChild && (
                              <title>Double-click to {isExpanded ? "collapse" : "expand"} related entities</title>
                            )}
                          </g>
                        );
                      })}
                    </svg>
                  </div>
                ) : activeTab === "table" ? (
                  // Table view
                  <div className="overflow-auto max-h-[480px] rounded-xl" style={{ border: `1px solid ${GMCP_PRIMARY}20` }}>
                    <table className="w-full text-sm">
                      <thead>
                        <tr style={{ background: `${GMCP_PRIMARY}10` }}>
                          <th className="p-3 text-left font-mono text-xs text-gray-400 uppercase tracking-wider">ID</th>
                          <th className="p-3 text-left font-mono text-xs text-gray-400 uppercase tracking-wider">Type</th>
                          <th className="p-3 text-left font-mono text-xs text-gray-400 uppercase tracking-wider">Name</th>
                          <th className="p-3 text-left font-mono text-xs text-gray-400 uppercase tracking-wider">Properties</th>
                          <th className="p-3 text-left font-mono text-xs text-gray-400 uppercase tracking-wider">Updated</th>
                        </tr>
                      </thead>
                      <tbody>
                        {filteredNodes.map((node, idx) => {
                          const entity = node.entity;
                          const style = entityTypeStyles[entity.type] || entityTypeStyles.Device;
                          return (
                            <motion.tr
                              key={entity.id}
                              onClick={() => setSelectedEntity(entity)}
                              className="cursor-pointer transition-colors"
                              style={{
                                background: selectedEntity?.id === entity.id ? `${style.color}15` : "transparent",
                                borderBottom: "1px solid rgba(255,255,255,0.05)",
                              }}
                              initial={{ opacity: 0, y: 10 }}
                              animate={{ opacity: 1, y: 0 }}
                              transition={{ delay: idx * 0.03 }}
                              whileHover={{ background: `${style.color}10` }}
                            >
                              <td className="p-3 font-mono text-xs text-gray-500">{entity.id}</td>
                              <td className="p-3">
                                <span
                                  className="px-2 py-1 rounded-full text-xs font-mono"
                                  style={{
                                    color: style.color,
                                    background: `${style.color}20`,
                                    border: `1px solid ${style.color}40`,
                                  }}
                                >
                                  {style.icon} {entity.type}
                                </span>
                              </td>
                              <td className="p-3 font-semibold text-white">{entity.name}</td>
                              <td className="p-3 text-xs text-gray-400 font-mono">
                                {JSON.stringify(entity.properties).substring(0, 40)}...
                              </td>
                              <td className="p-3 text-xs text-gray-500">{entity.updatedAt}</td>
                            </motion.tr>
                          );
                        })}
                      </tbody>
                    </table>
                  </div>
                ) : (
                  // JSON view
                  <div
                    className="h-[480px] overflow-auto rounded-xl p-4 font-mono text-xs"
                    style={{
                      background: "rgba(0, 0, 0, 0.4)",
                      border: `1px solid ${GMCP_PRIMARY}20`,
                    }}
                  >
                    <pre className="text-gray-300">{JSON.stringify(queryResult, null, 2)}</pre>
                  </div>
                )}
              </div>
            </motion.div>
          </div>
        </div>
      </div>

      {/* CRUD Dialogs */}
      <EntityDialog
        isOpen={entityDialogOpen}
        mode={entityDialogMode}
        entity={entityDialogMode === "edit" ? selectedEntity : null}
        onClose={() => setEntityDialogOpen(false)}
        onSave={handleSaveEntity}
      />

      <RelationshipDialog
        isOpen={relationDialogOpen}
        entities={entities}
        onClose={() => setRelationDialogOpen(false)}
        onSave={handleSaveRelation}
      />

      <DeleteConfirmDialog
        isOpen={deleteDialogOpen}
        entityName={entityToDelete?.name || ""}
        onClose={() => {
          setDeleteDialogOpen(false);
          setEntityToDelete(null);
        }}
        onConfirm={handleConfirmDelete}
      />

      {/* CSS Keyframes for border glow animation */}
      <style>{`
        @keyframes borderGlow {
          0%, 100% { opacity: 0; }
          50% { opacity: 1; }
        }
      `}</style>
    </div>
  );
}
