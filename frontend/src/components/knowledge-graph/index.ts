/**
 * KnowledgeGraph Components Index
 *
 * Reusable components for the Knowledge Graph Explorer page.
 */

// Types and configurations
export type {
  GraphNode,
  EntityFormData,
  RelationFormData,
} from "./types";
export {
  GMCP_PRIMARY,
  GMCP_GLOW,
  GMCP_BG_GRADIENT,
  entityTypeStyles,
  relationTypeStyles,
  ENTITY_TYPES,
  RELATION_TYPES,
} from "./types";

// Dialog components
export { EntityDialog } from "./EntityDialog";
export { RelationshipDialog } from "./RelationshipDialog";
export { DeleteConfirmDialog } from "./DeleteConfirmDialog";

// Panel components
export { SearchPanel } from "./SearchPanel";
