/**
 * KnowledgeGraph Types
 * Shared type definitions and styling constants for knowledge graph components
 */

import type { KnowledgeEntity } from "../../types";

// GMCP Design System Constants
export const GMCP_PRIMARY = "#00ffd0";
export const GMCP_GLOW = "rgba(0, 255, 208, 0.6)";
export const GMCP_BG_GRADIENT = "linear-gradient(135deg, rgba(0, 255, 208, 0.03) 0%, rgba(0, 180, 255, 0.02) 100%)";

// Graph Node Interface
export interface GraphNode {
  id: string;
  x: number;
  y: number;
  entity: KnowledgeEntity;
}

// Entity Form Interface
export interface EntityFormData {
  type: string;
  name: string;
  properties: Record<string, string>;
}

// Relation Form Interface
export interface RelationFormData {
  sourceId: string;
  targetId: string;
  type: string;
}

// Entity type styling with GMCP color scheme
export const entityTypeStyles: Record<string, { color: string; icon: string; glow: string; importance: number }> = {
  Device: { color: "#00ffd0", icon: "\u26A1", glow: "rgba(0, 255, 208, 0.5)", importance: 1 },
  Station: { color: "#00ff91", icon: "\uD83C\uDFED", glow: "rgba(0, 255, 145, 0.5)", importance: 1.2 },
  Person: { color: "#a78bfa", icon: "\uD83D\uDC64", glow: "rgba(167, 139, 250, 0.5)", importance: 0.8 },
  Event: { color: "#ffc800", icon: "\uD83D\uDCCB", glow: "rgba(255, 200, 0, 0.5)", importance: 0.9 },
  Rule: { color: "#ff6b8a", icon: "\uD83D\uDCDC", glow: "rgba(255, 107, 138, 0.5)", importance: 0.85 },
};

// Relation type colors
export const relationTypeStyles: Record<string, { color: string; dashArray?: string }> = {
  LOCATED_IN: { color: "#00ffd0" },
  PROTECTED_BY: { color: "#ff6b8a" },
  EXECUTED: { color: "#a78bfa" },
  TARGET: { color: "#ffc800", dashArray: "5,5" },
  APPLIES_TO: { color: "#00ff91" },
  CONNECTED_TO: { color: "#648cff" },
  DEPENDS_ON: { color: "#ff8c00", dashArray: "8,4" },
  HAS_EVENT: { color: "#00bfff" },
};

// Available entity and relation types
export const ENTITY_TYPES = ["Device", "Station", "Person", "Event", "Rule"];
export const RELATION_TYPES = ["LOCATED_IN", "PROTECTED_BY", "EXECUTED", "TARGET", "APPLIES_TO", "CONNECTED_TO", "DEPENDS_ON"];
