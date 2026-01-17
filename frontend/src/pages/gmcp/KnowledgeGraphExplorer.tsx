// ══════════════════════════════════════════════════════════════════════════════
// KnowledgeGraphExplorer - Neo4j Knowledge Network Interface
// ══════════════════════════════════════════════════════════════════════════════
// Aesthetic: "Neural Knowledge Matrix"
// - Graph visualization with entity-relationship connections
// - Cypher query editor with syntax highlighting
// - Multiple result views (Graph, Table, JSON)
// - Entity CRUD operations with validation
// ══════════════════════════════════════════════════════════════════════════════

import { useState, useEffect, useRef, useCallback } from "react";
import Editor, { type Monaco } from "@monaco-editor/react";
import type { editor } from "monaco-editor";
import { Plus, Edit2, Trash2, Link, X, Save, AlertTriangle, Brain, ChevronLeft, ChevronRight } from "lucide-react";
import type { KnowledgeEntity, KnowledgeRelation, KnowledgeQueryResult } from "../../types";
import { useTranslation } from "../../hooks/useTranslation";
import { PageHeader } from "../../components/ui/PageHeader";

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

// Entity type styling
const entityTypeStyles: Record<string, { color: string; icon: string }> = {
  Device: { color: "#00f0ff", icon: "⚡" },
  Station: { color: "#00ff91", icon: "🏭" },
  Person: { color: "#a78bfa", icon: "👤" },
  Event: { color: "#ffc800", icon: "📋" },
  Rule: { color: "#ff6b8a", icon: "📜" },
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
// Cypher Autocomplete Configuration
// ══════════════════════════════════════════════════════════════════════════════

const CYPHER_KEYWORDS = [
  "MATCH", "WHERE", "RETURN", "WITH", "OPTIONAL", "MATCH", "CREATE", "DELETE",
  "SET", "REMOVE", "MERGE", "ON", "CREATE", "MATCH", "LIMIT", "SKIP", "ORDER",
  "BY", "ASC", "DESC", "UNION", "ALL", "DISTINCT", "AS", "AND", "OR", "NOT",
  "XOR", "NULL", "TRUE", "FALSE", "IN", "STARTS", "ENDS", "CONTAINS", "IS",
  "CASE", "WHEN", "THEN", "ELSE", "END", "COUNT", "SUM", "AVG", "MIN", "MAX",
  "COLLECT", "UNWIND", "CALL", "YIELD", "FOREACH", "DETACH", "EXISTS",
];

const CYPHER_FUNCTIONS = [
  "id", "labels", "type", "properties", "keys", "nodes", "relationships",
  "length", "size", "head", "last", "tail", "range", "reduce", "abs",
  "ceil", "floor", "round", "sign", "sqrt", "toInteger", "toFloat",
  "toString", "coalesce", "timestamp", "date", "datetime", "time",
  "duration", "point", "distance", "startNode", "endNode", "split", "trim",
  "toLower", "toUpper", "replace", "substring", "left", "right",
];

const ENTITY_PROPERTIES = [
  "id", "type", "name", "status", "voltage", "capacity", "level", "area",
  "role", "cert", "duration", "priority", "rating", "createdAt", "updatedAt",
];

// Register Cypher language with Monaco
const registerCypherLanguage = (monaco: Monaco) => {
  // Check if already registered
  const languages = monaco.languages.getLanguages();
  if (languages.some((lang: { id: string }) => lang.id === "cypher")) {
    return;
  }

  // Register the language
  monaco.languages.register({ id: "cypher" });

  // Define token provider for syntax highlighting
  monaco.languages.setMonarchTokensProvider("cypher", {
    tokenizer: {
      root: [
        // Keywords (case-insensitive)
        [/\b(MATCH|WHERE|RETURN|WITH|OPTIONAL|CREATE|DELETE|SET|REMOVE|MERGE|ON|LIMIT|SKIP|ORDER|BY|ASC|DESC|UNION|ALL|DISTINCT|AS|AND|OR|NOT|XOR|NULL|TRUE|FALSE|IN|STARTS|ENDS|CONTAINS|IS|CASE|WHEN|THEN|ELSE|END|UNWIND|CALL|YIELD|FOREACH|DETACH|EXISTS)\b/i, "keyword"],
        // Functions
        [/\b(id|labels|type|properties|keys|nodes|relationships|length|size|head|last|tail|range|reduce|abs|ceil|floor|round|sign|sqrt|toInteger|toFloat|toString|coalesce|timestamp|date|datetime|time|duration|point|distance|startNode|endNode|split|trim|toLower|toUpper|replace|substring|left|right|count|sum|avg|min|max|collect)\b/i, "function"],
        // Node labels
        [/:\w+/, "type"],
        // Relationship types
        [/\[:\w+\]/, "annotation"],
        // Properties
        [/\{\s*\w+\s*:/, "attribute"],
        // Variables
        [/\b[a-z_]\w*\b/, "variable"],
        // Strings
        [/"[^"]*"/, "string"],
        [/'[^']*'/, "string"],
        // Numbers
        [/\d+\.?\d*/, "number"],
        // Comments
        [/\/\/.*$/, "comment"],
        // Operators
        [/[<>=!]+/, "operator"],
        [/[\-\+\*\/]/, "operator"],
        // Brackets
        [/[\[\]()]/, "bracket"],
        [/[\{\}]/, "delimiter.curly"],
      ],
    },
    ignoreCase: true,
  });

  // Register completion provider
  monaco.languages.registerCompletionItemProvider("cypher", {
    provideCompletionItems: (model: editor.ITextModel, position: { lineNumber: number; column: number }) => {
      const word = model.getWordUntilPosition(position);
      const range = {
        startLineNumber: position.lineNumber,
        endLineNumber: position.lineNumber,
        startColumn: word.startColumn,
        endColumn: word.endColumn,
      };

      const suggestions: Array<{
        label: string;
        kind: number;
        insertText: string;
        range: typeof range;
        detail?: string;
        documentation?: string;
      }> = [];

      // Add keywords
      CYPHER_KEYWORDS.forEach((keyword) => {
        suggestions.push({
          label: keyword,
          kind: monaco.languages.CompletionItemKind.Keyword,
          insertText: keyword + " ",
          range,
          detail: "Keyword",
        });
      });

      // Add functions
      CYPHER_FUNCTIONS.forEach((func) => {
        suggestions.push({
          label: func,
          kind: monaco.languages.CompletionItemKind.Function,
          insertText: func + "()",
          range,
          detail: "Function",
        });
      });

      // Add entity labels
      ENTITY_TYPES.forEach((type) => {
        suggestions.push({
          label: `:${type}`,
          kind: monaco.languages.CompletionItemKind.Class,
          insertText: `:${type}`,
          range,
          detail: "Entity Label",
          documentation: `Filter nodes by ${type} type`,
        });
      });

      // Add relationship types
      RELATION_TYPES.forEach((rel) => {
        suggestions.push({
          label: `[:${rel}]`,
          kind: monaco.languages.CompletionItemKind.Interface,
          insertText: `[:${rel}]`,
          range,
          detail: "Relationship Type",
        });
      });

      // Add properties
      ENTITY_PROPERTIES.forEach((prop) => {
        suggestions.push({
          label: prop,
          kind: monaco.languages.CompletionItemKind.Property,
          insertText: prop,
          range,
          detail: "Property",
        });
      });

      // Add snippets
      const snippets = [
        { label: "MATCH node pattern", insertText: "MATCH (n:${1:Label}) RETURN n", detail: "Match all nodes of a label" },
        { label: "MATCH relationship", insertText: "MATCH (a)-[r:${1:TYPE}]->(b) RETURN a, r, b", detail: "Match relationship pattern" },
        { label: "WHERE clause", insertText: "WHERE n.${1:property} = '${2:value}'", detail: "Add filter condition" },
        { label: "CREATE node", insertText: "CREATE (n:${1:Label} {name: '${2:name}'})", detail: "Create a new node" },
        { label: "CREATE relationship", insertText: "MATCH (a), (b) WHERE a.id = '${1:id1}' AND b.id = '${2:id2}' CREATE (a)-[:${3:TYPE}]->(b)", detail: "Create a relationship" },
      ];

      snippets.forEach((snippet) => {
        suggestions.push({
          label: snippet.label,
          kind: monaco.languages.CompletionItemKind.Snippet,
          insertText: snippet.insertText,
          range,
          detail: snippet.detail,
        });
      });

      return { suggestions };
    },
  });
};

// ══════════════════════════════════════════════════════════════════════════════
// Entity Dialog Component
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

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm">
      <div className="panel w-full max-w-lg mx-4 animate-slide-up">
        <div className="p-4 border-b border-grid-border/30 flex items-center justify-between">
          <h3 className="text-lg font-display font-bold text-grid-text">
            {mode === "create" ? "Create New Entity" : "Edit Entity"}
          </h3>
          <button onClick={onClose} className="p-2 hover:bg-grid-panel/50 rounded-lg transition-colors">
            <X className="w-4 h-4 text-grid-muted" />
          </button>
        </div>
        <div className="p-5 space-y-4">
          {/* Type selector */}
          <div>
            <label className="block text-xs font-mono text-grid-muted mb-2">Entity Type</label>
            <select
              value={formData.type}
              onChange={(e) => setFormData((prev) => ({ ...prev, type: e.target.value }))}
              className="input w-full"
            >
              {ENTITY_TYPES.map((type) => (
                <option key={type} value={type}>
                  {entityTypeStyles[type]?.icon} {type}
                </option>
              ))}
            </select>
          </div>

          {/* Name input */}
          <div>
            <label className="block text-xs font-mono text-grid-muted mb-2">Name</label>
            <input
              type="text"
              value={formData.name}
              onChange={(e) => setFormData((prev) => ({ ...prev, name: e.target.value }))}
              className="input w-full"
              placeholder="Enter entity name..."
            />
          </div>

          {/* Properties */}
          <div>
            <label className="block text-xs font-mono text-grid-muted mb-2">Properties</label>
            <div className="space-y-2 mb-3">
              {Object.entries(formData.properties).map(([key, value]) => (
                <div key={key} className="flex items-center gap-2">
                  <span className="text-xs font-mono text-grid-muted flex-1">{key}</span>
                  <span className="text-xs text-grid-text flex-1">{value}</span>
                  <button
                    onClick={() => handleRemoveProperty(key)}
                    className="p-1 hover:bg-red-500/20 rounded transition-colors"
                  >
                    <Trash2 className="w-3 h-3 text-red-400" />
                  </button>
                </div>
              ))}
            </div>
            <div className="flex items-center gap-2">
              <input
                type="text"
                value={newPropKey}
                onChange={(e) => setNewPropKey(e.target.value)}
                className="input flex-1"
                placeholder="Key"
              />
              <input
                type="text"
                value={newPropValue}
                onChange={(e) => setNewPropValue(e.target.value)}
                className="input flex-1"
                placeholder="Value"
              />
              <button
                onClick={handleAddProperty}
                className="p-2 bg-grid-accent/20 hover:bg-grid-accent/30 rounded-lg transition-colors"
              >
                <Plus className="w-4 h-4 text-grid-accent" />
              </button>
            </div>
          </div>
        </div>
        <div className="p-4 border-t border-grid-border/30 flex justify-end gap-3">
          <button onClick={onClose} className="btn-ghost">
            Cancel
          </button>
          <button
            onClick={() => onSave(formData)}
            disabled={!formData.name}
            className="btn-primary"
          >
            <Save className="w-4 h-4" />
            <span>{mode === "create" ? "Create" : "Save"}</span>
          </button>
        </div>
      </div>
    </div>
  );
}

// ══════════════════════════════════════════════════════════════════════════════
// Relationship Dialog Component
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

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm">
      <div className="panel w-full max-w-lg mx-4 animate-slide-up">
        <div className="p-4 border-b border-grid-border/30 flex items-center justify-between">
          <h3 className="text-lg font-display font-bold text-grid-text">
            Create Relationship
          </h3>
          <button onClick={onClose} className="p-2 hover:bg-grid-panel/50 rounded-lg transition-colors">
            <X className="w-4 h-4 text-grid-muted" />
          </button>
        </div>
        <div className="p-5 space-y-4">
          {/* Source entity */}
          <div>
            <label className="block text-xs font-mono text-grid-muted mb-2">Source Entity</label>
            <select
              value={formData.sourceId}
              onChange={(e) => setFormData((prev) => ({ ...prev, sourceId: e.target.value }))}
              className="input w-full"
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
            <label className="block text-xs font-mono text-grid-muted mb-2">Relationship Type</label>
            <select
              value={formData.type}
              onChange={(e) => setFormData((prev) => ({ ...prev, type: e.target.value }))}
              className="input w-full"
            >
              {RELATION_TYPES.map((type) => (
                <option key={type} value={type}>
                  {type}
                </option>
              ))}
            </select>
          </div>

          {/* Target entity */}
          <div>
            <label className="block text-xs font-mono text-grid-muted mb-2">Target Entity</label>
            <select
              value={formData.targetId}
              onChange={(e) => setFormData((prev) => ({ ...prev, targetId: e.target.value }))}
              className="input w-full"
            >
              {entities.map((ent) => (
                <option key={ent.id} value={ent.id}>
                  {entityTypeStyles[ent.type]?.icon} {ent.name}
                </option>
              ))}
            </select>
          </div>

          {/* Preview */}
          <div className="bg-grid-bg/60 p-4 rounded-lg">
            <div className="text-xs font-mono text-grid-muted mb-1">Preview</div>
            <div className="flex items-center gap-2 text-sm">
              <span className="text-grid-accent">
                {entities.find((e) => e.id === formData.sourceId)?.name || "?"}
              </span>
              <span className="text-grid-muted">—[{formData.type}]→</span>
              <span className="text-grid-accent">
                {entities.find((e) => e.id === formData.targetId)?.name || "?"}
              </span>
            </div>
          </div>
        </div>
        <div className="p-4 border-t border-grid-border/30 flex justify-end gap-3">
          <button onClick={onClose} className="btn-ghost">
            Cancel
          </button>
          <button
            onClick={() => onSave(formData)}
            disabled={formData.sourceId === formData.targetId}
            className="btn-primary"
          >
            <Link className="w-4 h-4" />
            <span>Create Relationship</span>
          </button>
        </div>
      </div>
    </div>
  );
}

// ══════════════════════════════════════════════════════════════════════════════
// Delete Confirmation Dialog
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
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm">
      <div className="panel w-full max-w-md mx-4 animate-slide-up">
        <div className="p-4 border-b border-grid-border/30 flex items-center gap-3">
          <div className="w-10 h-10 rounded-lg bg-red-500/20 flex items-center justify-center">
            <AlertTriangle className="w-5 h-5 text-red-400" />
          </div>
          <h3 className="text-lg font-display font-bold text-grid-text">
            Confirm Delete
          </h3>
        </div>
        <div className="p-5">
          <p className="text-sm text-grid-muted">
            Are you sure you want to delete <span className="font-bold text-grid-text">{entityName}</span>?
            This action cannot be undone and will also remove all related relationships.
          </p>
        </div>
        <div className="p-4 border-t border-grid-border/30 flex justify-end gap-3">
          <button onClick={onClose} className="btn-ghost">
            Cancel
          </button>
          <button onClick={onConfirm} className="btn-primary bg-red-500 hover:bg-red-600">
            <Trash2 className="w-4 h-4" />
            <span>Delete</span>
          </button>
        </div>
      </div>
    </div>
  );
}

// ══════════════════════════════════════════════════════════════════════════════
// Main Component
// ══════════════════════════════════════════════════════════════════════════════

export function KnowledgeGraphExplorer() {
  const { t } = useTranslation("knowledgeGraph");

  const [queryResult, setQueryResult] = useState<KnowledgeQueryResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [cypherQuery, setCypherQuery] = useState("MATCH (n)-[r]->(m) RETURN n, r, m LIMIT 25");
  const [activeTab, setActiveTab] = useState<"graph" | "table" | "json">("graph");
  const [selectedEntity, setSelectedEntity] = useState<KnowledgeEntity | null>(null);
  const [queryHistory, setQueryHistory] = useState<string[]>([]);
  const [graphNodes, setGraphNodes] = useState<GraphNode[]>([]);
  const [dragging, setDragging] = useState<string | null>(null);
  const [offset, setOffset] = useState({ x: 0, y: 0 });
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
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

  // Load initial data
  useEffect(() => {
    executeQuery();
  }, []);

  // Convert entities to graph nodes
  useEffect(() => {
    if (!queryResult) return;

    const nodes: GraphNode[] = queryResult.entities.map((entity, idx) => {
      const angle = (idx / queryResult.entities.length) * 2 * Math.PI;
      const radius = 180;
      return {
        id: entity.id,
        x: 350 + Math.cos(angle) * radius,
        y: 220 + Math.sin(angle) * radius,
        entity,
      };
    });

    setGraphNodes(nodes);
  }, [queryResult]);

  const executeQuery = async () => {
    setLoading(true);
    try {
      // Simulate API call delay
      await new Promise((r) => setTimeout(r, 500));
      setQueryResult(mockQueryResult);
      setQueryHistory((prev) => [cypherQuery, ...prev.filter((q) => q !== cypherQuery)].slice(0, 10));
    } catch (error) {
      console.error("Query execution error:", error);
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

  // Generate mock expanded entities for a given node
  const generateExpandedEntities = (nodeId: string): { entities: KnowledgeEntity[]; relations: KnowledgeRelation[] } => {
    const baseEntity = queryResult?.entities.find((e) => e.id === nodeId);
    if (!baseEntity) return { entities: [], relations: [] };

    // Generate 2-3 related mock entities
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
    // Check if already expanded
    if (expandedNodes.has(nodeId)) {
      // Collapse: remove expanded entities
      setExpandedNodes((prev) => {
        const newSet = new Set(prev);
        newSet.delete(nodeId);
        return newSet;
      });

      // Remove expanded entities from query result
      setQueryResult((prev) => {
        if (!prev) return null;
        return {
          ...prev,
          entities: prev.entities.filter((e) => !e.id.startsWith(`exp_${nodeId}_`)),
          relations: prev.relations.filter((r) => !r.id.startsWith(`rel_exp_${nodeId}_`)),
        };
      });
    } else {
      // Expand: add related entities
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
      // Update query result to reflect new entity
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
      // Remove entity
      setEntities((prev) => prev.filter((e) => e.id !== entityToDelete.id));
      // Remove related relations
      setRelations((prev) =>
        prev.filter(
          (r) => r.sourceId !== entityToDelete.id && r.targetId !== entityToDelete.id
        )
      );
      // Update query result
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

  // ═══════════════════════════════════════════════════════════════════════════
  // Render
  // ═══════════════════════════════════════════════════════════════════════════

  return (
    <div className="min-h-screen p-6 animate-fade-in">
      {/* Header */}
      <PageHeader
        icon={<Brain className="w-6 h-6" />}
        title={t("title")}
        subtitle={t("subtitle")}
        platform="gmcp"
        actions={
          <div className="flex items-center gap-2">
            <button
              onClick={handleCreateEntity}
              className="btn-primary"
            >
              <Plus className="w-4 h-4" />
              <span>{t("newEntity")}</span>
            </button>
            <button
              onClick={handleCreateRelation}
              disabled={entities.length < 2}
              className="btn-ghost"
            >
              <Link className="w-4 h-4" />
              <span>{t("addRelation")}</span>
            </button>
          </div>
        }
      />

      {/* Main content - Enhanced with collapsible sidebar */}
      <div className="relative grid grid-cols-12 gap-6">
        {/* Collapsible Query panel - Left sidebar */}
        <div className={`col-span-12 lg:col-span-4 xl:col-span-3 space-y-6 transition-all duration-300 ${
          sidebarCollapsed ? "lg:hidden xl:hidden" : ""
        }`}>
          {/* Cypher editor */}
          <div className="panel animate-slide-up animation-delay-100">
            <div className="p-4 border-b border-grid-border/30">
              <div className="flex items-center gap-2">
                <span className="text-sm">💻</span>
                <h3 className="text-sm font-display font-bold text-grid-text">
                  {t("cypherEditor")}
                </h3>
              </div>
            </div>
            <div className="h-[180px] overflow-hidden">
              <Editor
                height="100%"
                defaultLanguage="cypher"
                value={cypherQuery}
                onChange={(value) => setCypherQuery(value || "")}
                beforeMount={registerCypherLanguage}
                theme="vs-dark"
                options={{
                  minimap: { enabled: false },
                  fontSize: 13,
                  fontFamily: "'JetBrains Mono', monospace",
                  lineNumbers: "on",
                  scrollBeyondLastLine: false,
                  wordWrap: "on",
                  padding: { top: 12 },
                  quickSuggestions: true,
                  suggestOnTriggerCharacters: true,
                }}
              />
            </div>
            <div className="text-2xs text-grid-dim px-4 pt-2">
              {t("autocompleteHint")}
            </div>
            <div className="p-4 border-t border-grid-border/30">
              <button
                onClick={executeQuery}
                disabled={loading}
                className="btn-primary w-full"
              >
                {loading ? (
                  <span className="spinner spinner-sm" />
                ) : (
                  <>
                    <span>▶</span>
                    <span>{t("execute")}</span>
                  </>
                )}
              </button>
            </div>
          </div>

          {/* Query history */}
          <div className="panel p-5 animate-slide-up animation-delay-150">
            <div className="flex items-center gap-2 mb-4">
              <span className="text-sm">📜</span>
              <h3 className="text-sm font-display font-bold text-grid-text">
                {t("queryHistory")}
              </h3>
            </div>
            <div className="space-y-2 max-h-[200px] overflow-y-auto scrollbar-thin">
              {queryHistory.length === 0 ? (
                <div className="text-sm text-grid-dim text-center py-4">{t("noHistory")}</div>
              ) : (
                queryHistory.map((query, idx) => (
                  <button
                    key={idx}
                    onClick={() => setCypherQuery(query)}
                    className="w-full text-left p-2 rounded-lg bg-grid-bg/40 hover:bg-grid-panel/50 transition-colors text-xs font-mono text-grid-muted truncate"
                  >
                    {query}
                  </button>
                ))
              )}
            </div>
          </div>

          {/* Entity details */}
          <div className="panel p-5 animate-slide-up animation-delay-200">
            <div className="flex items-center gap-2 mb-4">
              <span className="text-sm">📋</span>
              <h3 className="text-sm font-display font-bold text-grid-text">
                {selectedEntity ? "Entity Details" : "Select an Entity"}
              </h3>
            </div>
            {selectedEntity ? (
              <div className="space-y-3">
                <div className="flex items-center gap-2">
                  <span className="text-xl">
                    {entityTypeStyles[selectedEntity.type]?.icon || "●"}
                  </span>
                  <div>
                    <div className="font-bold text-grid-text">{selectedEntity.name}</div>
                    <div
                      className="text-xs font-mono"
                      style={{ color: entityTypeStyles[selectedEntity.type]?.color }}
                    >
                      {selectedEntity.type}
                    </div>
                  </div>
                </div>
                <div className="divider" />
                <div className="space-y-1">
                  {Object.entries(selectedEntity.properties).map(([key, value]) => (
                    <div key={key} className="flex justify-between text-xs">
                      <span className="text-grid-muted font-mono">{key}:</span>
                      <span className="text-grid-text">{String(value)}</span>
                    </div>
                  ))}
                </div>
                <div className="text-2xs text-grid-dim mt-2">
                  Created: {selectedEntity.createdAt} | Updated: {selectedEntity.updatedAt}
                </div>
                {/* Edit/Delete buttons */}
                <div className="flex items-center gap-2 mt-4 pt-3 border-t border-grid-border/20">
                  <button
                    onClick={handleEditEntity}
                    className="btn-ghost flex-1 text-xs"
                  >
                    <Edit2 className="w-3 h-3" />
                    <span>Edit</span>
                  </button>
                  <button
                    onClick={handleDeleteEntity}
                    className="btn-ghost flex-1 text-xs text-red-400 hover:text-red-300"
                  >
                    <Trash2 className="w-3 h-3" />
                    <span>Delete</span>
                  </button>
                </div>
              </div>
            ) : (
              <div className="text-center py-6 text-grid-dim">
                <div className="text-2xl mb-2">👆</div>
                <div className="text-sm">Click an entity to view details</div>
              </div>
            )}
          </div>
        </div>

        {/* Results panel - Full width when sidebar collapsed */}
        <div className={`col-span-12 transition-all duration-300 ${
          sidebarCollapsed ? "lg:col-span-12" : "lg:col-span-8 xl:col-span-9"
        }`}>
          <div className="panel-neural animate-slide-up animation-delay-100 relative">
            {/* Floating toggle button for sidebar */}
            <button
              onClick={() => setSidebarCollapsed(!sidebarCollapsed)}
              className="absolute top-4 left-4 z-20 p-2 bg-grid-bg/95 backdrop-blur-sm rounded-lg border border-grid-border/50 hover:border-grid-accent/50 transition-colors shadow-lg"
              title={sidebarCollapsed ? "Show Query Panel" : "Hide Query Panel"}
            >
              {sidebarCollapsed ? (
                <ChevronRight className="w-4 h-4 text-grid-accent" />
              ) : (
                <ChevronLeft className="w-4 h-4 text-grid-accent" />
              )}
            </button>
            {/* Tabs */}
            <div className="flex items-center justify-between p-4 border-b border-grid-border/30">
              <div className="flex items-center gap-1">
                {(["graph", "table", "json"] as const).map((tab) => (
                  <button
                    key={tab}
                    onClick={() => setActiveTab(tab)}
                    className={`px-4 py-2 text-xs font-mono font-bold uppercase rounded-lg transition-all ${
                      activeTab === tab
                        ? "bg-grid-accent text-grid-bg"
                        : "text-grid-muted hover:text-grid-text hover:bg-grid-panel/50"
                    }`}
                  >
                    {tab === "graph" && "🔗 "}
                    {tab === "table" && "📊 "}
                    {tab === "json" && "{ } "}
                    {tab}
                  </button>
                ))}
              </div>
              {queryResult && (
                <div className="text-xs font-mono text-grid-muted">
                  {queryResult.entities.length} entities • {queryResult.relations.length} relations •{" "}
                  {queryResult.executionTime}ms
                </div>
              )}
            </div>

            {/* Result content */}
            <div className="p-4" style={{ minHeight: 450 }}>
              {loading ? (
                <div className="flex items-center justify-center h-[400px]">
                  <div className="power-loading" />
                </div>
              ) : activeTab === "graph" ? (
                // Graph view
                <div className="h-[420px] relative">
                  {/* Double-click hint */}
                  <div className="absolute top-2 left-2 z-10 text-2xs text-grid-dim bg-grid-bg/80 px-2 py-1 rounded">
                    Double-click a node to expand/collapse related entities
                  </div>
                  <svg
                    ref={svgRef}
                    width="100%"
                    height="100%"
                    onMouseMove={handleMouseMove}
                    onMouseUp={handleMouseUp}
                    onMouseLeave={handleMouseUp}
                    className="cursor-grab"
                  >
                    <defs>
                      <filter id="entityGlow" x="-50%" y="-50%" width="200%" height="200%">
                        <feGaussianBlur stdDeviation="4" result="blur" />
                        <feMerge>
                          <feMergeNode in="blur" />
                          <feMergeNode in="SourceGraphic" />
                        </feMerge>
                      </filter>
                      <marker
                        id="arrowhead"
                        markerWidth="10"
                        markerHeight="7"
                        refX="9"
                        refY="3.5"
                        orient="auto"
                      >
                        <polygon points="0 0, 10 3.5, 0 7" fill="rgba(0, 240, 255, 0.6)" />
                      </marker>
                    </defs>

                    {/* Relations */}
                    {queryResult?.relations.map((rel) => {
                      const source = getNodePosition(rel.sourceId);
                      const target = getNodePosition(rel.targetId);
                      const midX = (source.x + target.x) / 2;
                      const midY = (source.y + target.y) / 2;

                      return (
                        <g key={rel.id}>
                          <line
                            x1={source.x}
                            y1={source.y}
                            x2={target.x}
                            y2={target.y}
                            stroke="rgba(0, 240, 255, 0.3)"
                            strokeWidth={1.5}
                            markerEnd="url(#arrowhead)"
                          />
                          <text
                            x={midX}
                            y={midY - 6}
                            textAnchor="middle"
                            fontSize={9}
                            fill="rgba(120, 140, 165, 0.8)"
                            fontFamily="JetBrains Mono"
                          >
                            {rel.type}
                          </text>
                        </g>
                      );
                    })}

                    {/* Entities */}
                    {graphNodes.map((node) => {
                      const style = entityTypeStyles[node.entity.type] || { color: "#00f0ff", icon: "●" };
                      const isSelected = selectedEntity?.id === node.id;
                      const isExpanded = expandedNodes.has(node.id);
                      const isExpandedChild = node.id.startsWith("exp_");

                      return (
                        <g
                          key={node.id}
                          transform={`translate(${node.x}, ${node.y})`}
                          onMouseDown={(e) => handleNodeMouseDown(e, node.id)}
                          onClick={() => setSelectedEntity(node.entity)}
                          onDoubleClick={() => !isExpandedChild && handleNodeDoubleClick(node.id)}
                          className="cursor-pointer"
                        >
                          {/* Expansion indicator ring */}
                          {isExpanded && (
                            <circle
                              r={42}
                              fill="none"
                              stroke="rgba(255, 200, 0, 0.4)"
                              strokeWidth={2}
                              strokeDasharray="4,4"
                              className="animate-pulse"
                            />
                          )}
                          <circle
                            r={isSelected ? 38 : isExpandedChild ? 25 : 30}
                            fill={isExpandedChild ? "rgba(20, 30, 45, 0.95)" : "rgba(14, 20, 32, 0.95)"}
                            stroke={isExpanded ? "#ffc800" : style.color}
                            strokeWidth={isSelected ? 3 : 2}
                            filter="url(#entityGlow)"
                          />
                          <text
                            textAnchor="middle"
                            dominantBaseline="central"
                            fontSize={isExpandedChild ? 14 : 18}
                          >
                            {style.icon}
                          </text>
                          <text
                            y={isExpandedChild ? 38 : 45}
                            textAnchor="middle"
                            fontSize={isExpandedChild ? 8 : 10}
                            fill="rgba(235, 245, 255, 0.9)"
                            fontFamily="Exo 2"
                            fontWeight={600}
                          >
                            {node.entity.name.length > 10
                              ? node.entity.name.substring(0, 10) + "..."
                              : node.entity.name}
                          </text>
                          {/* Double-click hint */}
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
                <div className="table-container max-h-[420px] overflow-auto">
                  <table className="table">
                    <thead>
                      <tr>
                        <th>ID</th>
                        <th>Type</th>
                        <th>Name</th>
                        <th>Properties</th>
                        <th>Updated</th>
                      </tr>
                    </thead>
                    <tbody>
                      {queryResult?.entities.map((entity) => (
                        <tr
                          key={entity.id}
                          onClick={() => setSelectedEntity(entity)}
                          className="cursor-pointer"
                        >
                          <td className="font-mono text-xs">{entity.id}</td>
                          <td>
                            <span
                              className="badge"
                              style={{
                                color: entityTypeStyles[entity.type]?.color,
                                background: `${entityTypeStyles[entity.type]?.color}20`,
                                borderColor: `${entityTypeStyles[entity.type]?.color}40`,
                              }}
                            >
                              {entity.type}
                            </span>
                          </td>
                          <td className="font-semibold">{entity.name}</td>
                          <td className="text-xs text-grid-muted font-mono">
                            {JSON.stringify(entity.properties).substring(0, 40)}...
                          </td>
                          <td className="text-xs text-grid-dim">{entity.updatedAt}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ) : (
                // JSON view
                <div className="code-block h-[420px] overflow-auto">
                  <pre className="text-xs">{JSON.stringify(queryResult, null, 2)}</pre>
                </div>
              )}
            </div>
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
    </div>
  );
}
