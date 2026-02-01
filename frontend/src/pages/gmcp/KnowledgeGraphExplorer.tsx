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
  Plus, Edit2, Trash2, X, Brain,
  ChevronLeft, ChevronRight, Database, Wifi, WifiOff, Clock,
  Trash, Zap, Network, Sparkles, GitBranch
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
import {
  GMCP_PRIMARY,
  GMCP_GLOW,
  GMCP_BG_GRADIENT,
  entityTypeStyles,
  relationTypeStyles,
  type GraphNode,
  type EntityFormData,
  type RelationFormData,
} from "../../components/knowledge-graph";
import {
  EntityDialog,
  RelationshipDialog,
  DeleteConfirmDialog,
  SearchPanel,
} from "../../components/knowledge-graph";

// ══════════════════════════════════════════════════════════════════════════════
// Mock Data Generator
// ══════════════════════════════════════════════════════════════════════════════

function generateMockEntities(): KnowledgeEntity[] {
  return [
    { id: "e1", type: "Device", name: "主变压器T1", properties: { voltage: "220kV", capacity: "180MVA" }, createdAt: "2024-01-15", updatedAt: "2024-01-20" },
    { id: "e2", type: "Device", name: "断路器CB1", properties: { type: "SF6", rating: "1250A" }, createdAt: "2024-01-15", updatedAt: "2024-01-18" },
    { id: "e3", type: "Station", name: "东风变电站", properties: { level: "220kV", area: "城东区" }, createdAt: "2024-01-10", updatedAt: "2024-01-22" },
    { id: "e4", type: "Person", name: "张工", properties: { role: "值班员", cert: "高压操作证" }, createdAt: "2024-01-08", updatedAt: "2024-01-08" },
    { id: "e5", type: "Event", name: "检修任务#1024", properties: { status: "已完成", duration: "4h" }, createdAt: "2024-01-20", updatedAt: "2024-01-20" },
    { id: "e6", type: "Rule", name: "五防规则R1", properties: { type: "操作顺序", priority: "高" }, createdAt: "2024-01-05", updatedAt: "2024-01-12" },
  ];
}

function generateMockRelations(): KnowledgeRelation[] {
  return [
    { id: "r1", sourceId: "e1", targetId: "e3", type: "LOCATED_IN", properties: {} },
    { id: "r2", sourceId: "e2", targetId: "e3", type: "LOCATED_IN", properties: {} },
    { id: "r3", sourceId: "e1", targetId: "e2", type: "PROTECTED_BY", properties: {} },
    { id: "r4", sourceId: "e4", targetId: "e5", type: "EXECUTED", properties: {} },
    { id: "r5", sourceId: "e5", targetId: "e1", type: "TARGET", properties: {} },
    { id: "r6", sourceId: "e6", targetId: "e2", type: "APPLIES_TO", properties: {} },
  ];
}

const mockQueryResult: KnowledgeQueryResult = {
  entities: generateMockEntities(),
  relations: generateMockRelations(),
  executionTime: 23,
};

// ══════════════════════════════════════════════════════════════════════════════
// Main Component
// ══════════════════════════════════════════════════════════════════════════════

export function KnowledgeGraphExplorer(): JSX.Element {
  const { t } = useTranslation("knowledgeGraph");
  const { isMobile } = useMobile();

  // Neo4j API Integration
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

  // Component State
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

  // Query Execution
  async function executeQuery(): Promise<void> {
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
  }

  function getNodePosition(nodeId: string): { x: number; y: number } {
    const node = graphNodes.find((n) => n.id === nodeId);
    return node ? { x: node.x, y: node.y } : { x: 0, y: 0 };
  }

  function handleNodeMouseDown(e: React.MouseEvent, nodeId: string): void {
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
  }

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

  function handleMouseUp(): void {
    setDragging(null);
  }

  // Double-click Node Expansion
  function generateExpandedEntities(nodeId: string): { entities: KnowledgeEntity[]; relations: KnowledgeRelation[] } {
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
  }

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

  // CRUD Handlers
  function handleCreateEntity(): void {
    setSelectedEntity(null);
    setEntityDialogMode("create");
    setEntityDialogOpen(true);
  }

  function handleEditEntity(): void {
    if (selectedEntity) {
      setEntityDialogMode("edit");
      setEntityDialogOpen(true);
    }
  }

  function handleDeleteEntity(): void {
    if (selectedEntity) {
      setEntityToDelete(selectedEntity);
      setDeleteDialogOpen(true);
    }
  }

  function handleSaveEntity(data: EntityFormData): void {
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
  }

  function handleConfirmDelete(): void {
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
  }

  function handleCreateRelation(): void {
    setRelationDialogOpen(true);
  }

  function handleSaveRelation(data: RelationFormData): void {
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
  }

  // Check if node is connected to selected/hovered
  const isNodeRelated = useCallback((nodeId: string) => {
    if (!selectedEntity && !hoveredNode) return false;
    const targetId = selectedEntity?.id || hoveredNode;
    return queryResult?.relations.some(
      (r) => (r.sourceId === targetId && r.targetId === nodeId) ||
             (r.targetId === targetId && r.sourceId === nodeId)
    );
  }, [selectedEntity, hoveredNode, queryResult]);

  // ══════════════════════════════════════════════════════════════════════════════
  // Render
  // ══════════════════════════════════════════════════════════════════════════════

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
        <div className="absolute inset-0" style={{ background: GMCP_BG_GRADIENT }} />
      </div>

      <div className="relative z-10 p-6 animate-fade-in">
        {/* Header */}
        <PageHeader
          icon={
            <motion.div
              animate={{ rotate: [0, 360] }}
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
                    <h3 className="text-sm font-display font-bold text-white">{t("cypherEditor")}</h3>
                  </div>
                  <div className="h-[180px] overflow-hidden">
                    <CypherEditor value={cypherQuery} onChange={setCypherQuery} height="100%" />
                  </div>
                  <div className="text-2xs text-gray-500 px-4 pt-2 font-mono">{t("autocompleteHint")}</div>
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
                <DataSourceToggle
                  isConnected={isConnected}
                  useMockData={useMockData}
                  onToggle={() => setUseMockData(!useMockData)}
                  apiError={apiError}
                />

                {/* Query history */}
                <QueryHistoryPanel
                  items={queryHistoryItems}
                  onSelect={setCypherQuery}
                  onRemove={removeHistoryItem}
                  onClear={clearHistory}
                  t={t}
                />

                {/* Entity details */}
                <EntityDetailsPanel
                  entity={selectedEntity}
                  onEdit={handleEditEntity}
                  onDelete={handleDeleteEntity}
                />
              </motion.div>
            )}
          </AnimatePresence>

          {/* Results panel */}
          <div className={isMobile ? '' : `col-span-12 transition-all duration-300 ${
            sidebarCollapsed ? "lg:col-span-12" : "lg:col-span-8 xl:col-span-9"
          }`}>
            <ResultsPanel
              sidebarCollapsed={sidebarCollapsed}
              onToggleSidebar={() => setSidebarCollapsed(!sidebarCollapsed)}
              activeTab={activeTab}
              onTabChange={setActiveTab}
              queryResult={queryResult}
              filteredNodes={filteredNodes}
              loading={loading}
              graphNodes={graphNodes}
              svgRef={svgRef}
              selectedEntity={selectedEntity}
              expandedNodes={expandedNodes}
              hoveredNode={hoveredNode}
              filteredNodeIds={filteredNodeIds}
              onMouseMove={handleMouseMove}
              onMouseUp={handleMouseUp}
              onNodeMouseDown={handleNodeMouseDown}
              onNodeClick={setSelectedEntity}
              onNodeDoubleClick={handleNodeDoubleClick}
              onNodeHover={setHoveredNode}
              getNodePosition={getNodePosition}
              isNodeRelated={isNodeRelated}
            />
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

// ══════════════════════════════════════════════════════════════════════════════
// Sub-Components (kept in same file as they are small and specific)
// ══════════════════════════════════════════════════════════════════════════════

interface DataSourceToggleProps {
  isConnected: boolean | undefined;
  useMockData: boolean;
  onToggle: () => void;
  apiError: Error | null;
}

function DataSourceToggle({ isConnected, useMockData, onToggle, apiError }: DataSourceToggleProps): JSX.Element {
  return (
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
          <span className="text-sm font-display font-bold text-white">数据源</span>
        </div>
        <div className="flex items-center gap-2">
          {isConnected ? (
            <Wifi className="w-3 h-3 text-green-400" />
          ) : (
            <WifiOff className="w-3 h-3 text-red-400" />
          )}
          <motion.button
            onClick={onToggle}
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
  );
}

interface QueryHistoryPanelProps {
  items: Array<{ query: string; timestamp: number }>;
  onSelect: (query: string) => void;
  onRemove: (idx: number) => void;
  onClear: () => void;
  t: (key: string) => string;
}

function QueryHistoryPanel({ items, onSelect, onRemove, onClear, t }: QueryHistoryPanelProps): JSX.Element {
  return (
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
          <h3 className="text-sm font-display font-bold text-white">{t("queryHistory")}</h3>
        </div>
        {items.length > 0 && (
          <motion.button
            onClick={onClear}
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
        {items.length === 0 ? (
          <div className="text-sm text-gray-500 text-center py-4 font-mono">{t("noHistory")}</div>
        ) : (
          items.map((item, idx) => (
            <motion.div
              key={idx}
              className="group flex items-center gap-2 p-2 rounded-lg bg-black/30 hover:bg-white/5 transition-colors cursor-pointer"
              onClick={() => onSelect(item.query)}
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
                  onRemove(idx);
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
  );
}

interface EntityDetailsPanelProps {
  entity: KnowledgeEntity | null;
  onEdit: () => void;
  onDelete: () => void;
}

function EntityDetailsPanel({ entity, onEdit, onDelete }: EntityDetailsPanelProps): JSX.Element {
  return (
    <motion.div
      className="p-4 rounded-xl"
      style={{
        background: entity
          ? `linear-gradient(135deg, ${entityTypeStyles[entity.type]?.color}08, rgba(5, 15, 30, 0.95))`
          : "linear-gradient(135deg, rgba(10, 20, 35, 0.9) 0%, rgba(5, 15, 30, 0.95) 100%)",
        border: `1px solid ${entity ? entityTypeStyles[entity.type]?.color + "40" : "rgba(255, 255, 255, 0.1)"}`,
        boxShadow: entity ? `0 0 20px ${entityTypeStyles[entity.type]?.glow}` : "none",
        transition: "all 0.3s ease",
      }}
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: 0.3 }}
    >
      <div className="flex items-center gap-2 mb-4">
        <Network className="w-4 h-4 text-gray-400" />
        <h3 className="text-sm font-display font-bold text-white">
          {entity ? "Entity Details" : "Select an Entity"}
        </h3>
      </div>
      {entity ? (
        <motion.div className="space-y-3" initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
          <div className="flex items-center gap-3">
            <motion.span
              className="text-2xl"
              animate={{ scale: [1, 1.1, 1] }}
              transition={{ duration: 2, repeat: Infinity }}
            >
              {entityTypeStyles[entity.type]?.icon || "●"}
            </motion.span>
            <div>
              <div className="font-bold text-white">{entity.name}</div>
              <div className="text-xs font-mono" style={{ color: entityTypeStyles[entity.type]?.color }}>
                {entity.type}
              </div>
            </div>
          </div>
          <div className="h-px bg-gradient-to-r from-transparent via-white/20 to-transparent" />
          <div className="space-y-1.5">
            {Object.entries(entity.properties).map(([key, value]) => (
              <div key={key} className="flex justify-between text-xs p-1.5 rounded bg-black/20">
                <span className="text-[#00ffd0] font-mono">{key}:</span>
                <span className="text-white">{String(value)}</span>
              </div>
            ))}
          </div>
          <div className="text-2xs text-gray-500 mt-2 font-mono">
            Created: {entity.createdAt} | Updated: {entity.updatedAt}
          </div>
          <div className="flex items-center gap-2 mt-4 pt-3 border-t border-white/10">
            <motion.button
              onClick={onEdit}
              className="flex-1 py-2 rounded-lg text-xs font-medium flex items-center justify-center gap-1.5 bg-white/5 border border-white/10 hover:bg-white/10 text-gray-300"
              whileHover={{ scale: 1.02 }}
              whileTap={{ scale: 0.98 }}
            >
              <Edit2 className="w-3 h-3" />
              <span>Edit</span>
            </motion.button>
            <motion.button
              onClick={onDelete}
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
  );
}

interface ResultsPanelProps {
  sidebarCollapsed: boolean;
  onToggleSidebar: () => void;
  activeTab: "graph" | "table" | "json";
  onTabChange: (tab: "graph" | "table" | "json") => void;
  queryResult: KnowledgeQueryResult | null;
  filteredNodes: GraphNode[];
  loading: boolean;
  graphNodes: GraphNode[];
  svgRef: React.RefObject<SVGSVGElement>;
  selectedEntity: KnowledgeEntity | null;
  expandedNodes: Set<string>;
  hoveredNode: string | null;
  filteredNodeIds: Set<string>;
  onMouseMove: (e: React.MouseEvent) => void;
  onMouseUp: () => void;
  onNodeMouseDown: (e: React.MouseEvent, nodeId: string) => void;
  onNodeClick: (entity: KnowledgeEntity) => void;
  onNodeDoubleClick: (nodeId: string) => void;
  onNodeHover: (nodeId: string | null) => void;
  getNodePosition: (nodeId: string) => { x: number; y: number };
  isNodeRelated: (nodeId: string) => boolean | undefined;
}

function ResultsPanel({
  sidebarCollapsed,
  onToggleSidebar,
  activeTab,
  onTabChange,
  queryResult,
  filteredNodes,
  loading,
  graphNodes,
  svgRef,
  selectedEntity,
  expandedNodes,
  hoveredNode,
  filteredNodeIds,
  onMouseMove,
  onMouseUp,
  onNodeMouseDown,
  onNodeClick,
  onNodeDoubleClick,
  onNodeHover,
  getNodePosition,
  isNodeRelated,
}: ResultsPanelProps): JSX.Element {
  return (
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
        onClick={onToggleSidebar}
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
              onClick={() => onTabChange(tab)}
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
          <GraphView
            graphNodes={graphNodes}
            svgRef={svgRef}
            queryResult={queryResult}
            selectedEntity={selectedEntity}
            expandedNodes={expandedNodes}
            hoveredNode={hoveredNode}
            filteredNodeIds={filteredNodeIds}
            onMouseMove={onMouseMove}
            onMouseUp={onMouseUp}
            onNodeMouseDown={onNodeMouseDown}
            onNodeClick={onNodeClick}
            onNodeDoubleClick={onNodeDoubleClick}
            onNodeHover={onNodeHover}
            getNodePosition={getNodePosition}
            isNodeRelated={isNodeRelated}
          />
        ) : activeTab === "table" ? (
          <TableView
            filteredNodes={filteredNodes}
            selectedEntity={selectedEntity}
            onNodeClick={onNodeClick}
          />
        ) : (
          <JsonView queryResult={queryResult} />
        )}
      </div>
    </motion.div>
  );
}

interface GraphViewProps {
  graphNodes: GraphNode[];
  svgRef: React.RefObject<SVGSVGElement>;
  queryResult: KnowledgeQueryResult | null;
  selectedEntity: KnowledgeEntity | null;
  expandedNodes: Set<string>;
  hoveredNode: string | null;
  filteredNodeIds: Set<string>;
  onMouseMove: (e: React.MouseEvent) => void;
  onMouseUp: () => void;
  onNodeMouseDown: (e: React.MouseEvent, nodeId: string) => void;
  onNodeClick: (entity: KnowledgeEntity) => void;
  onNodeDoubleClick: (nodeId: string) => void;
  onNodeHover: (nodeId: string | null) => void;
  getNodePosition: (nodeId: string) => { x: number; y: number };
  isNodeRelated: (nodeId: string) => boolean | undefined;
}

function GraphView({
  graphNodes,
  svgRef,
  queryResult,
  selectedEntity,
  expandedNodes,
  hoveredNode,
  filteredNodeIds,
  onMouseMove,
  onMouseUp,
  onNodeMouseDown,
  onNodeClick,
  onNodeDoubleClick,
  onNodeHover,
  getNodePosition,
  isNodeRelated,
}: GraphViewProps): JSX.Element {
  return (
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
        onMouseMove={onMouseMove}
        onMouseUp={onMouseUp}
        onMouseLeave={onMouseUp}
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
          <marker id="arrowhead" markerWidth="10" markerHeight="7" refX="9" refY="3.5" orient="auto">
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
              onMouseDown={(e) => onNodeMouseDown(e, node.id)}
              onClick={() => onNodeClick(node.entity)}
              onDoubleClick={() => !isExpandedChild && onNodeDoubleClick(node.id)}
              onMouseEnter={() => onNodeHover(node.id)}
              onMouseLeave={() => onNodeHover(null)}
              className="cursor-pointer"
              style={{
                opacity: isFiltered ? 1 : 0.15,
                transition: "opacity 0.3s ease",
              }}
            >
              {/* Expansion indicator ring */}
              {isExpanded && (
                <circle r={size + 15} fill="none" stroke="#ffc800" strokeWidth={2} strokeDasharray="6,4" opacity={0.6}>
                  <animateTransform attributeName="transform" type="rotate" from="0 0 0" to="360 0 0" dur="10s" repeatCount="indefinite" />
                </circle>
              )}

              {/* Related node highlight */}
              {isRelated && !isSelected && (
                <circle r={size + 8} fill="none" stroke={style.color} strokeWidth={2} opacity={0.4}>
                  <animate attributeName="r" values={`${size + 6};${size + 12};${size + 6}`} dur="1.5s" repeatCount="indefinite" />
                  <animate attributeName="opacity" values="0.4;0.1;0.4" dur="1.5s" repeatCount="indefinite" />
                </circle>
              )}

              {/* Outer glow ring for selected */}
              {isSelected && (
                <>
                  <circle r={size + 12} fill="none" stroke={style.color} strokeWidth={3} opacity={0.3}>
                    <animate attributeName="r" values={`${size + 10};${size + 18};${size + 10}`} dur="2s" repeatCount="indefinite" />
                    <animate attributeName="opacity" values="0.3;0.1;0.3" dur="2s" repeatCount="indefinite" />
                  </circle>
                  <circle r={size + 6} fill="none" stroke={style.color} strokeWidth={2} opacity={0.5} />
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
              <circle r={size - 4} fill={`url(#gradient-${node.entity.type})`} opacity={0.3}>
                {isSelected && (
                  <animate attributeName="opacity" values="0.3;0.5;0.3" dur="1.5s" repeatCount="indefinite" />
                )}
              </circle>

              {/* Icon */}
              <text textAnchor="middle" dominantBaseline="central" fontSize={isExpandedChild ? 12 : 16 * style.importance}>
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
                <rect x={-12} y={-6} width={24} height={12} rx={6} fill={style.color} opacity={0.9} />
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
  );
}

interface TableViewProps {
  filteredNodes: GraphNode[];
  selectedEntity: KnowledgeEntity | null;
  onNodeClick: (entity: KnowledgeEntity) => void;
}

function TableView({ filteredNodes, selectedEntity, onNodeClick }: TableViewProps): JSX.Element {
  return (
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
                onClick={() => onNodeClick(entity)}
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
  );
}

interface JsonViewProps {
  queryResult: KnowledgeQueryResult | null;
}

function JsonView({ queryResult }: JsonViewProps): JSX.Element {
  return (
    <div
      className="h-[480px] overflow-auto rounded-xl p-4 font-mono text-xs"
      style={{
        background: "rgba(0, 0, 0, 0.4)",
        border: `1px solid ${GMCP_PRIMARY}20`,
      }}
    >
      <pre className="text-gray-300">{JSON.stringify(queryResult, null, 2)}</pre>
    </div>
  );
}

export default KnowledgeGraphExplorer;
