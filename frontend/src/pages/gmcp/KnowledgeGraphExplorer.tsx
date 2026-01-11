// ══════════════════════════════════════════════════════════════════════════════
// KnowledgeGraphExplorer - Neo4j Knowledge Network Interface
// ══════════════════════════════════════════════════════════════════════════════
// Aesthetic: "Neural Knowledge Matrix"
// - Graph visualization with entity-relationship connections
// - Cypher query editor with syntax highlighting
// - Multiple result views (Graph, Table, JSON)
// - Entity CRUD operations with validation
// ══════════════════════════════════════════════════════════════════════════════

import React, { useState, useEffect, useRef, useCallback } from "react";
import Editor from "@monaco-editor/react";
import type { KnowledgeEntity, KnowledgeRelation, KnowledgeQueryResult } from "../../types";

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
// Main Component
// ══════════════════════════════════════════════════════════════════════════════

export function KnowledgeGraphExplorer() {
  const [queryResult, setQueryResult] = useState<KnowledgeQueryResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [cypherQuery, setCypherQuery] = useState("MATCH (n)-[r]->(m) RETURN n, r, m LIMIT 25");
  const [activeTab, setActiveTab] = useState<"graph" | "table" | "json">("graph");
  const [selectedEntity, setSelectedEntity] = useState<KnowledgeEntity | null>(null);
  const [queryHistory, setQueryHistory] = useState<string[]>([]);
  const [graphNodes, setGraphNodes] = useState<GraphNode[]>([]);
  const [dragging, setDragging] = useState<string | null>(null);
  const [offset, setOffset] = useState({ x: 0, y: 0 });
  const svgRef = useRef<SVGSVGElement>(null);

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
  // Render
  // ═══════════════════════════════════════════════════════════════════════════

  return (
    <div className="min-h-screen p-6 animate-fade-in">
      {/* Header */}
      <div className="panel-elevated p-6 mb-6 animate-slide-up">
        <div className="flex items-center justify-between flex-wrap gap-4">
          <div className="flex items-center gap-3">
            <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-grid-isdp/20 to-grid-isdp/5 flex items-center justify-center border border-grid-isdp/20">
              <span className="text-2xl">🧠</span>
            </div>
            <div>
              <h1 className="text-2xl font-display font-bold text-gradient-accent">
                Knowledge Graph Explorer
              </h1>
              <p className="text-sm text-grid-muted font-mono">
                Neo4j interactive browser with Cypher query interface
              </p>
            </div>
          </div>
        </div>
      </div>

      {/* Main content */}
      <div className="grid grid-cols-12 gap-6">
        {/* Query panel */}
        <div className="col-span-12 lg:col-span-4 space-y-6">
          {/* Cypher editor */}
          <div className="panel animate-slide-up animation-delay-100">
            <div className="p-4 border-b border-grid-border/30">
              <div className="flex items-center gap-2">
                <span className="text-sm">💻</span>
                <h3 className="text-sm font-display font-bold text-grid-text">
                  Cypher Query
                </h3>
              </div>
            </div>
            <div className="h-[180px] overflow-hidden">
              <Editor
                height="100%"
                defaultLanguage="cypher"
                value={cypherQuery}
                onChange={(value) => setCypherQuery(value || "")}
                theme="vs-dark"
                options={{
                  minimap: { enabled: false },
                  fontSize: 13,
                  fontFamily: "'JetBrains Mono', monospace",
                  lineNumbers: "on",
                  scrollBeyondLastLine: false,
                  wordWrap: "on",
                  padding: { top: 12 },
                }}
              />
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
                    <span>Execute Query</span>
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
                Query History
              </h3>
            </div>
            <div className="space-y-2 max-h-[200px] overflow-y-auto scrollbar-thin">
              {queryHistory.length === 0 ? (
                <div className="text-sm text-grid-dim text-center py-4">No history yet</div>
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
              </div>
            ) : (
              <div className="text-center py-6 text-grid-dim">
                <div className="text-2xl mb-2">👆</div>
                <div className="text-sm">Click an entity to view details</div>
              </div>
            )}
          </div>
        </div>

        {/* Results panel */}
        <div className="col-span-12 lg:col-span-8">
          <div className="panel-neural animate-slide-up animation-delay-100">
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

                      return (
                        <g
                          key={node.id}
                          transform={`translate(${node.x}, ${node.y})`}
                          onMouseDown={(e) => handleNodeMouseDown(e, node.id)}
                          onClick={() => setSelectedEntity(node.entity)}
                          className="cursor-pointer"
                        >
                          <circle
                            r={isSelected ? 38 : 30}
                            fill="rgba(14, 20, 32, 0.95)"
                            stroke={style.color}
                            strokeWidth={isSelected ? 3 : 2}
                            filter="url(#entityGlow)"
                          />
                          <text
                            textAnchor="middle"
                            dominantBaseline="central"
                            fontSize={18}
                          >
                            {style.icon}
                          </text>
                          <text
                            y={45}
                            textAnchor="middle"
                            fontSize={10}
                            fill="rgba(235, 245, 255, 0.9)"
                            fontFamily="Exo 2"
                            fontWeight={600}
                          >
                            {node.entity.name.length > 10
                              ? node.entity.name.substring(0, 10) + "..."
                              : node.entity.name}
                          </text>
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
    </div>
  );
}
