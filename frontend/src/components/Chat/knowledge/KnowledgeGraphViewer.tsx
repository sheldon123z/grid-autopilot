/**
 * KnowledgeGraphViewer - 知识图谱可视化组件
 *
 * 使用 D3.js 力导向图展示知识图谱中的实体和关系
 */

import React, { useCallback, useEffect, useRef, useState } from "react";
import { ragflowApi, type GraphNode, type GraphEdge, type Dataset } from "../../../services/ragflowApi";

// ============================================
// Types
// ============================================

export interface KnowledgeGraphViewerProps {
  /** Whether the viewer is open */
  isOpen: boolean;
  /** Callback when viewer closes */
  onClose: () => void;
  /** Dataset to visualize */
  dataset: Dataset | null;
}

interface GraphData {
  nodes: GraphNode[];
  edges: GraphEdge[];
}

interface NodePosition {
  x: number;
  y: number;
  vx: number;
  vy: number;
}

// Node color mapping by type
const NODE_COLORS: Record<string, string> = {
  person: "#6366f1",
  organization: "#22c55e",
  location: "#f59e0b",
  event: "#ec4899",
  concept: "#8b5cf6",
  equipment: "#0ea5e9",
  regulation: "#14b8a6",
  default: "#6b7280",
};

// ============================================
// Force Simulation (simplified D3-like)
// ============================================

function createForceSimulation(
  nodes: GraphNode[],
  edges: GraphEdge[],
  width: number,
  height: number
) {
  // Initialize positions
  const positions: Map<string, NodePosition> = new Map();
  nodes.forEach((node, i) => {
    const angle = (2 * Math.PI * i) / nodes.length;
    const radius = Math.min(width, height) * 0.3;
    positions.set(node.id, {
      x: width / 2 + radius * Math.cos(angle) + (Math.random() - 0.5) * 50,
      y: height / 2 + radius * Math.sin(angle) + (Math.random() - 0.5) * 50,
      vx: 0,
      vy: 0,
    });
  });

  // Create edge index for faster lookup
  const edgeIndex: Map<string, Set<string>> = new Map();
  edges.forEach((edge) => {
    if (!edgeIndex.has(edge.source)) edgeIndex.set(edge.source, new Set());
    if (!edgeIndex.has(edge.target)) edgeIndex.set(edge.target, new Set());
    edgeIndex.get(edge.source)!.add(edge.target);
    edgeIndex.get(edge.target)!.add(edge.source);
  });

  // Simulation step
  function tick() {
    const alpha = 0.3;
    const repulsionStrength = 500;
    const linkStrength = 0.1;
    const linkDistance = 100;
    const centerStrength = 0.05;

    // Apply forces
    nodes.forEach((node1) => {
      const pos1 = positions.get(node1.id)!;
      let fx = 0;
      let fy = 0;

      // Center force
      fx += (width / 2 - pos1.x) * centerStrength;
      fy += (height / 2 - pos1.y) * centerStrength;

      // Repulsion between all nodes
      nodes.forEach((node2) => {
        if (node1.id === node2.id) return;
        const pos2 = positions.get(node2.id)!;
        const dx = pos1.x - pos2.x;
        const dy = pos1.y - pos2.y;
        const distance = Math.sqrt(dx * dx + dy * dy) || 1;
        const force = repulsionStrength / (distance * distance);
        fx += (dx / distance) * force;
        fy += (dy / distance) * force;
      });

      // Link forces
      const connected = edgeIndex.get(node1.id);
      if (connected) {
        connected.forEach((targetId) => {
          const pos2 = positions.get(targetId);
          if (!pos2) return;
          const dx = pos2.x - pos1.x;
          const dy = pos2.y - pos1.y;
          const distance = Math.sqrt(dx * dx + dy * dy) || 1;
          const displacement = distance - linkDistance;
          fx += (dx / distance) * displacement * linkStrength;
          fy += (dy / distance) * displacement * linkStrength;
        });
      }

      // Apply velocity with damping
      pos1.vx = (pos1.vx + fx) * alpha;
      pos1.vy = (pos1.vy + fy) * alpha;
      pos1.x += pos1.vx;
      pos1.y += pos1.vy;

      // Boundary constraints
      pos1.x = Math.max(50, Math.min(width - 50, pos1.x));
      pos1.y = Math.max(50, Math.min(height - 50, pos1.y));
    });
  }

  return { positions, tick };
}

// ============================================
// KnowledgeGraphViewer Component
// ============================================

export function KnowledgeGraphViewer({
  isOpen,
  onClose,
  dataset,
}: KnowledgeGraphViewerProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const containerRef = useRef<HTMLDivElement>(null);
  const [graphData, setGraphData] = useState<GraphData | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [selectedNode, setSelectedNode] = useState<GraphNode | null>(null);
  const [hoveredNode, setHoveredNode] = useState<GraphNode | null>(null);
  const [zoom, setZoom] = useState(1);

  // Simulation state
  const simulationRef = useRef<ReturnType<typeof createForceSimulation> | null>(null);
  const animationRef = useRef<number | null>(null);

  // Load graph data
  useEffect(() => {
    if (!isOpen || !dataset) return;

    const loadGraphData = async () => {
      setIsLoading(true);
      setError(null);
      try {
        const data = await ragflowApi.getKnowledgeGraph(dataset.id);
        setGraphData(data);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to load knowledge graph");
      } finally {
        setIsLoading(false);
      }
    };

    loadGraphData();
  }, [isOpen, dataset]);

  // Initialize and run simulation
  useEffect(() => {
    if (!graphData || !canvasRef.current || !containerRef.current) return;

    const canvas = canvasRef.current;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const width = containerRef.current.clientWidth;
    const height = containerRef.current.clientHeight;
    canvas.width = width;
    canvas.height = height;

    // Create simulation
    simulationRef.current = createForceSimulation(
      graphData.nodes,
      graphData.edges,
      width,
      height
    );

    // Animation loop
    let frameCount = 0;
    const maxFrames = 300;

    function animate() {
      if (!ctx || !simulationRef.current || !graphData) return;

      // Run simulation step
      if (frameCount < maxFrames) {
        simulationRef.current.tick();
        frameCount++;
      }

      // Clear canvas
      ctx.fillStyle = "#0f172a";
      ctx.fillRect(0, 0, width, height);

      // Apply zoom
      ctx.save();
      ctx.translate(width / 2, height / 2);
      ctx.scale(zoom, zoom);
      ctx.translate(-width / 2, -height / 2);

      // Draw edges
      ctx.strokeStyle = "#334155";
      ctx.lineWidth = 1;
      graphData.edges.forEach((edge) => {
        const sourcePos = simulationRef.current!.positions.get(edge.source);
        const targetPos = simulationRef.current!.positions.get(edge.target);
        if (!sourcePos || !targetPos) return;

        ctx.beginPath();
        ctx.moveTo(sourcePos.x, sourcePos.y);
        ctx.lineTo(targetPos.x, targetPos.y);
        ctx.stroke();

        // Draw edge label
        if (edge.label) {
          const midX = (sourcePos.x + targetPos.x) / 2;
          const midY = (sourcePos.y + targetPos.y) / 2;
          ctx.fillStyle = "#94a3b8";
          ctx.font = "10px sans-serif";
          ctx.textAlign = "center";
          ctx.fillText(edge.label, midX, midY - 5);
        }
      });

      // Draw nodes
      graphData.nodes.forEach((node) => {
        const pos = simulationRef.current!.positions.get(node.id);
        if (!pos) return;

        const nodeColor = NODE_COLORS[node.type] || NODE_COLORS.default;
        const isSelected = selectedNode?.id === node.id;
        const isHovered = hoveredNode?.id === node.id;
        const radius = isSelected || isHovered ? 12 : 8;

        // Draw node circle
        ctx.beginPath();
        ctx.arc(pos.x, pos.y, radius, 0, 2 * Math.PI);
        ctx.fillStyle = nodeColor;
        ctx.fill();

        if (isSelected) {
          ctx.strokeStyle = "#fff";
          ctx.lineWidth = 2;
          ctx.stroke();
        }

        // Draw label
        ctx.fillStyle = "#e2e8f0";
        ctx.font = isSelected || isHovered ? "bold 12px sans-serif" : "11px sans-serif";
        ctx.textAlign = "center";
        ctx.fillText(node.label || node.name, pos.x, pos.y + radius + 14);
      });

      ctx.restore();

      animationRef.current = requestAnimationFrame(animate);
    }

    animate();

    return () => {
      if (animationRef.current) {
        cancelAnimationFrame(animationRef.current);
      }
    };
  }, [graphData, zoom, selectedNode, hoveredNode]);

  // Handle canvas click
  const handleCanvasClick = useCallback(
    (e: React.MouseEvent<HTMLCanvasElement>) => {
      if (!canvasRef.current || !simulationRef.current || !graphData) return;

      const rect = canvasRef.current.getBoundingClientRect();
      const x = e.clientX - rect.left;
      const y = e.clientY - rect.top;

      // Find clicked node
      const clickedNode = graphData.nodes.find((node) => {
        const pos = simulationRef.current!.positions.get(node.id);
        if (!pos) return false;
        const dx = x - pos.x;
        const dy = y - pos.y;
        return Math.sqrt(dx * dx + dy * dy) < 15;
      });

      setSelectedNode(clickedNode || null);
    },
    [graphData]
  );

  // Handle canvas mouse move
  const handleCanvasMouseMove = useCallback(
    (e: React.MouseEvent<HTMLCanvasElement>) => {
      if (!canvasRef.current || !simulationRef.current || !graphData) return;

      const rect = canvasRef.current.getBoundingClientRect();
      const x = e.clientX - rect.left;
      const y = e.clientY - rect.top;

      const hovered = graphData.nodes.find((node) => {
        const pos = simulationRef.current!.positions.get(node.id);
        if (!pos) return false;
        const dx = x - pos.x;
        const dy = y - pos.y;
        return Math.sqrt(dx * dx + dy * dy) < 15;
      });

      setHoveredNode(hovered || null);
      if (canvasRef.current) {
        canvasRef.current.style.cursor = hovered ? "pointer" : "default";
      }
    },
    [graphData]
  );

  // Zoom controls
  const handleZoomIn = useCallback(() => {
    setZoom((z) => Math.min(z * 1.2, 3));
  }, []);

  const handleZoomOut = useCallback(() => {
    setZoom((z) => Math.max(z / 1.2, 0.3));
  }, []);

  const handleZoomReset = useCallback(() => {
    setZoom(1);
  }, []);

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50">
      <div className="bg-grid-surface rounded-xl shadow-2xl w-full max-w-6xl h-[85vh] flex flex-col overflow-hidden">
        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-grid-border">
          <div>
            <h2 className="text-lg font-semibold text-grid-text">
              Knowledge Graph
            </h2>
            <p className="text-sm text-grid-text-secondary mt-1">
              {dataset?.name || "No dataset selected"}
              {graphData && ` • ${graphData.nodes.length} nodes, ${graphData.edges.length} edges`}
            </p>
          </div>
          <button
            onClick={onClose}
            className="p-2 text-grid-text-secondary hover:text-grid-text hover:bg-grid-hover rounded-lg transition-colors"
          >
            <svg
              className="w-5 h-5"
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M6 18L18 6M6 6l12 12"
              />
            </svg>
          </button>
        </div>

        {/* Content */}
        <div className="flex-1 flex overflow-hidden">
          {/* Graph canvas */}
          <div ref={containerRef} className="flex-1 relative bg-slate-900">
            {isLoading ? (
              <div className="absolute inset-0 flex items-center justify-center">
                <div className="w-8 h-8 border-2 border-grid-accent border-t-transparent rounded-full animate-spin" />
              </div>
            ) : error ? (
              <div className="absolute inset-0 flex items-center justify-center">
                <div className="text-center">
                  <svg
                    className="w-12 h-12 text-red-400 mx-auto mb-4"
                    fill="none"
                    viewBox="0 0 24 24"
                    stroke="currentColor"
                  >
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeWidth={1.5}
                      d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"
                    />
                  </svg>
                  <p className="text-red-400">{error}</p>
                </div>
              </div>
            ) : !graphData || graphData.nodes.length === 0 ? (
              <div className="absolute inset-0 flex items-center justify-center">
                <div className="text-center">
                  <svg
                    className="w-16 h-16 text-slate-600 mx-auto mb-4"
                    fill="none"
                    viewBox="0 0 24 24"
                    stroke="currentColor"
                  >
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeWidth={1}
                      d="M4 5a1 1 0 011-1h14a1 1 0 011 1v2a1 1 0 01-1 1H5a1 1 0 01-1-1V5zM4 13a1 1 0 011-1h6a1 1 0 011 1v6a1 1 0 01-1 1H5a1 1 0 01-1-1v-6zM16 13a1 1 0 011-1h2a1 1 0 011 1v6a1 1 0 01-1 1h-2a1 1 0 01-1-1v-6z"
                    />
                  </svg>
                  <p className="text-slate-400">No knowledge graph data</p>
                  <p className="text-sm text-slate-500 mt-1">
                    Run GraphRAG to build knowledge graph
                  </p>
                </div>
              </div>
            ) : (
              <canvas
                ref={canvasRef}
                onClick={handleCanvasClick}
                onMouseMove={handleCanvasMouseMove}
                className="w-full h-full"
              />
            )}

            {/* Zoom controls */}
            <div className="absolute bottom-4 left-4 flex items-center gap-2">
              <button
                onClick={handleZoomOut}
                className="p-2 bg-slate-800 text-slate-300 hover:bg-slate-700 rounded-lg transition-colors"
              >
                <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M20 12H4" />
                </svg>
              </button>
              <button
                onClick={handleZoomReset}
                className="px-3 py-2 bg-slate-800 text-slate-300 hover:bg-slate-700 rounded-lg text-xs transition-colors"
              >
                {Math.round(zoom * 100)}%
              </button>
              <button
                onClick={handleZoomIn}
                className="p-2 bg-slate-800 text-slate-300 hover:bg-slate-700 rounded-lg transition-colors"
              >
                <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
                </svg>
              </button>
            </div>

            {/* Legend */}
            <div className="absolute top-4 left-4 p-3 bg-slate-800/80 backdrop-blur-sm rounded-lg">
              <h4 className="text-xs font-medium text-slate-300 mb-2">Node Types</h4>
              <div className="space-y-1">
                {Object.entries(NODE_COLORS)
                  .filter(([key]) => key !== "default")
                  .map(([type, color]) => (
                    <div key={type} className="flex items-center gap-2">
                      <div
                        className="w-3 h-3 rounded-full"
                        style={{ backgroundColor: color }}
                      />
                      <span className="text-xs text-slate-400 capitalize">{type}</span>
                    </div>
                  ))}
              </div>
            </div>
          </div>

          {/* Node details panel */}
          {selectedNode && (
            <div className="w-80 border-l border-grid-border p-4 overflow-y-auto bg-grid-surface">
              <div className="flex items-center justify-between mb-4">
                <h3 className="text-sm font-medium text-grid-text">Node Details</h3>
                <button
                  onClick={() => setSelectedNode(null)}
                  className="p-1 text-grid-text-secondary hover:text-grid-text rounded"
                >
                  <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                  </svg>
                </button>
              </div>

              <div className="space-y-4">
                <div>
                  <h4 className="text-xs text-grid-text-secondary mb-1">Name</h4>
                  <p className="text-sm text-grid-text">{selectedNode.name}</p>
                </div>

                {selectedNode.label && (
                  <div>
                    <h4 className="text-xs text-grid-text-secondary mb-1">Label</h4>
                    <p className="text-sm text-grid-text">{selectedNode.label}</p>
                  </div>
                )}

                <div>
                  <h4 className="text-xs text-grid-text-secondary mb-1">Type</h4>
                  <span
                    className="inline-flex items-center px-2 py-0.5 text-xs rounded capitalize"
                    style={{
                      backgroundColor: `${NODE_COLORS[selectedNode.type] || NODE_COLORS.default}20`,
                      color: NODE_COLORS[selectedNode.type] || NODE_COLORS.default,
                    }}
                  >
                    {selectedNode.type}
                  </span>
                </div>

                {selectedNode.description && (
                  <div>
                    <h4 className="text-xs text-grid-text-secondary mb-1">Description</h4>
                    <p className="text-sm text-grid-text">{selectedNode.description}</p>
                  </div>
                )}

                {selectedNode.properties && Object.keys(selectedNode.properties).length > 0 && (
                  <div>
                    <h4 className="text-xs text-grid-text-secondary mb-1">Properties</h4>
                    <div className="space-y-2">
                      {Object.entries(selectedNode.properties).map(([key, value]) => (
                        <div key={key} className="flex justify-between text-sm">
                          <span className="text-grid-text-secondary">{key}:</span>
                          <span className="text-grid-text">{String(value)}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {/* Connected edges */}
                {graphData && (
                  <div>
                    <h4 className="text-xs text-grid-text-secondary mb-1">Connections</h4>
                    <div className="space-y-1">
                      {graphData.edges
                        .filter(
                          (e) => e.source === selectedNode.id || e.target === selectedNode.id
                        )
                        .slice(0, 10)
                        .map((edge, i) => {
                          const isSource = edge.source === selectedNode.id;
                          const otherNodeId = isSource ? edge.target : edge.source;
                          const otherNode = graphData.nodes.find((n) => n.id === otherNodeId);
                          return (
                            <div
                              key={i}
                              className="flex items-center gap-2 text-xs text-grid-text-secondary"
                            >
                              <span>{isSource ? "→" : "←"}</span>
                              <span className="text-grid-accent">{edge.label || "relates to"}</span>
                              <span className="text-grid-text truncate">
                                {otherNode?.name || otherNodeId}
                              </span>
                            </div>
                          );
                        })}
                    </div>
                  </div>
                )}
              </div>
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="px-6 py-3 border-t border-grid-border bg-grid-hover">
          <div className="flex items-center justify-between">
            <span className="text-xs text-grid-text-tertiary">
              Click on nodes to see details • Scroll to zoom
            </span>
            <button
              onClick={onClose}
              className="px-4 py-1.5 text-sm text-grid-text-secondary hover:text-grid-text border border-grid-border rounded-lg hover:bg-grid-surface transition-colors"
            >
              Close
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}

export default KnowledgeGraphViewer;
