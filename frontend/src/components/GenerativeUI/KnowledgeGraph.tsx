/**
 * KnowledgeGraph - Interactive knowledge graph visualization
 *
 * Shows:
 * - Force-directed graph layout
 * - Node click handler for details
 * - Edge labels
 * - Zoom/pan controls
 * - Path highlighting
 */

import React, { useCallback, useRef, useState, useEffect } from 'react';

// ============================================
// Types
// ============================================

export interface GraphNode {
  id: string;
  label: string;
  type: 'equipment' | 'fault' | 'rule' | 'regulation' | 'case' | 'concept';
  properties?: Record<string, unknown>;
  highlighted?: boolean;
}

export interface GraphEdge {
  id: string;
  source: string;
  target: string;
  label?: string;
  type?: string;
  weight?: number;
  highlighted?: boolean;
}

export interface KnowledgeGraphProps {
  /** Nodes in the graph */
  nodes: GraphNode[];
  /** Edges connecting nodes */
  edges: GraphEdge[];
  /** Callback when a node is clicked */
  onNodeClick?: (nodeId: string) => void;
  /** Callback when an edge is clicked */
  onEdgeClick?: (edgeId: string) => void;
  /** Path to highlight (array of node IDs) */
  highlightPath?: string[];
  /** Width of the graph container */
  width?: number;
  /** Height of the graph container */
  height?: number;
  /** Title for the graph */
  title?: string;
}

// ============================================
// Constants
// ============================================

const NODE_COLORS: Record<GraphNode['type'], string> = {
  equipment: '#3B82F6', // blue
  fault: '#EF4444',     // red
  rule: '#22C55E',      // green
  regulation: '#A855F7', // purple
  case: '#F59E0B',      // amber
  concept: '#6B7280',   // gray
};

const NODE_ICONS: Record<GraphNode['type'], string> = {
  equipment: '⚡',
  fault: '⚠️',
  rule: '📋',
  regulation: '📖',
  case: '📁',
  concept: '💡',
};

// ============================================
// Simple Force Layout (no external deps)
// ============================================

interface Position {
  x: number;
  y: number;
  vx: number;
  vy: number;
}

function useSimpleForceLayout(
  nodes: GraphNode[],
  edges: GraphEdge[],
  width: number,
  height: number
) {
  const [positions, setPositions] = useState<Record<string, Position>>({});
  const animationRef = useRef<number | null>(null);

  useEffect(() => {
    // Initialize positions
    const initialPositions: Record<string, Position> = {};
    nodes.forEach((node, index) => {
      const angle = (2 * Math.PI * index) / nodes.length;
      const radius = Math.min(width, height) * 0.3;
      initialPositions[node.id] = {
        x: width / 2 + radius * Math.cos(angle),
        y: height / 2 + radius * Math.sin(angle),
        vx: 0,
        vy: 0,
      };
    });
    setPositions(initialPositions);

    // Simple force simulation
    let iteration = 0;
    const maxIterations = 100;

    const simulate = () => {
      if (iteration >= maxIterations) return;

      setPositions((prev) => {
        const next = { ...prev };
        const k = 0.01; // Spring constant
        const repulsion = 5000; // Repulsion strength
        const damping = 0.9;

        // Apply forces
        nodes.forEach((node) => {
          if (!next[node.id]) return;

          let fx = 0;
          let fy = 0;

          // Repulsion from other nodes
          nodes.forEach((other) => {
            if (node.id === other.id || !next[other.id]) return;

            const dx = next[node.id].x - next[other.id].x;
            const dy = next[node.id].y - next[other.id].y;
            const dist = Math.sqrt(dx * dx + dy * dy) || 1;
            const force = repulsion / (dist * dist);

            fx += (dx / dist) * force;
            fy += (dy / dist) * force;
          });

          // Attraction along edges
          edges.forEach((edge) => {
            let otherId: string | null = null;
            if (edge.source === node.id) otherId = edge.target;
            else if (edge.target === node.id) otherId = edge.source;

            if (otherId && next[otherId]) {
              const dx = next[otherId].x - next[node.id].x;
              const dy = next[otherId].y - next[node.id].y;
              const dist = Math.sqrt(dx * dx + dy * dy) || 1;

              fx += dx * k;
              fy += dy * k;
            }
          });

          // Center gravity
          fx += (width / 2 - next[node.id].x) * 0.001;
          fy += (height / 2 - next[node.id].y) * 0.001;

          // Update velocity and position
          next[node.id] = {
            ...next[node.id],
            vx: (next[node.id].vx + fx) * damping,
            vy: (next[node.id].vy + fy) * damping,
            x: Math.max(30, Math.min(width - 30, next[node.id].x + next[node.id].vx)),
            y: Math.max(30, Math.min(height - 30, next[node.id].y + next[node.id].vy)),
          };
        });

        return next;
      });

      iteration++;
      animationRef.current = requestAnimationFrame(simulate);
    };

    animationRef.current = requestAnimationFrame(simulate);

    return () => {
      if (animationRef.current) {
        cancelAnimationFrame(animationRef.current);
      }
    };
  }, [nodes, edges, width, height]);

  return positions;
}

// ============================================
// Sub Components
// ============================================

interface NodeDetailPanelProps {
  node: GraphNode;
  onClose: () => void;
}

function NodeDetailPanel({ node, onClose }: NodeDetailPanelProps) {
  return (
    <div className="absolute right-2 top-2 bg-white border border-gray-200 rounded-lg shadow-lg p-4 w-64 z-10">
      <div className="flex items-center justify-between mb-2">
        <div className="flex items-center gap-2">
          <span>{NODE_ICONS[node.type]}</span>
          <span
            className="w-3 h-3 rounded-full"
            style={{ backgroundColor: NODE_COLORS[node.type] }}
          />
          <span className="text-xs text-gray-500 capitalize">{node.type}</span>
        </div>
        <button
          onClick={onClose}
          className="text-gray-400 hover:text-gray-600"
        >
          ✕
        </button>
      </div>
      <h4 className="font-semibold text-gray-900 mb-2">{node.label}</h4>
      {node.properties && Object.keys(node.properties).length > 0 && (
        <div className="space-y-1 text-sm">
          {Object.entries(node.properties).map(([key, value]) => (
            <div key={key} className="flex justify-between">
              <span className="text-gray-500">{key}:</span>
              <span className="text-gray-700">{String(value)}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

// ============================================
// Main Component
// ============================================

export function KnowledgeGraph({
  nodes,
  edges,
  onNodeClick,
  onEdgeClick,
  highlightPath = [],
  width = 600,
  height = 400,
  title = 'Knowledge Graph',
}: KnowledgeGraphProps) {
  const [selectedNode, setSelectedNode] = useState<GraphNode | null>(null);
  const [scale, setScale] = useState(1);
  const [offset, setOffset] = useState({ x: 0, y: 0 });
  const [isDragging, setIsDragging] = useState(false);
  const [dragStart, setDragStart] = useState({ x: 0, y: 0 });
  const svgRef = useRef<SVGSVGElement>(null);

  const positions = useSimpleForceLayout(nodes, edges, width, height);

  const highlightSet = new Set(highlightPath);

  const handleNodeClick = useCallback(
    (node: GraphNode) => {
      setSelectedNode(node);
      onNodeClick?.(node.id);
    },
    [onNodeClick]
  );

  const handleWheel = useCallback((e: React.WheelEvent) => {
    e.preventDefault();
    const delta = e.deltaY > 0 ? 0.9 : 1.1;
    setScale((s) => Math.max(0.5, Math.min(2, s * delta)));
  }, []);

  const handleMouseDown = useCallback((e: React.MouseEvent) => {
    if (e.target === svgRef.current) {
      setIsDragging(true);
      setDragStart({ x: e.clientX - offset.x, y: e.clientY - offset.y });
    }
  }, [offset]);

  const handleMouseMove = useCallback(
    (e: React.MouseEvent) => {
      if (isDragging) {
        setOffset({
          x: e.clientX - dragStart.x,
          y: e.clientY - dragStart.y,
        });
      }
    },
    [isDragging, dragStart]
  );

  const handleMouseUp = useCallback(() => {
    setIsDragging(false);
  }, []);

  const resetView = useCallback(() => {
    setScale(1);
    setOffset({ x: 0, y: 0 });
  }, []);

  if (nodes.length === 0) {
    return (
      <div className="bg-white border border-gray-200 rounded-lg p-8 text-center text-gray-500">
        No knowledge graph data available
      </div>
    );
  }

  return (
    <div className="bg-white border border-gray-200 rounded-lg shadow-sm overflow-hidden">
      {/* Header */}
      <div className="px-4 py-3 bg-gray-50 border-b border-gray-200">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <span className="text-lg">🕸️</span>
            <h3 className="font-semibold text-gray-900">{title}</h3>
            <span className="text-sm text-gray-500">
              ({nodes.length} nodes, {edges.length} edges)
            </span>
          </div>
          <div className="flex items-center gap-2">
            <button
              onClick={() => setScale((s) => Math.min(2, s * 1.2))}
              className="p-1 text-gray-500 hover:bg-gray-100 rounded"
              title="Zoom in"
            >
              +
            </button>
            <button
              onClick={() => setScale((s) => Math.max(0.5, s * 0.8))}
              className="p-1 text-gray-500 hover:bg-gray-100 rounded"
              title="Zoom out"
            >
              −
            </button>
            <button
              onClick={resetView}
              className="p-1 text-gray-500 hover:bg-gray-100 rounded text-xs"
              title="Reset view"
            >
              Reset
            </button>
          </div>
        </div>
      </div>

      {/* Graph */}
      <div className="relative" style={{ width, height }}>
        <svg
          ref={svgRef}
          width={width}
          height={height}
          onWheel={handleWheel}
          onMouseDown={handleMouseDown}
          onMouseMove={handleMouseMove}
          onMouseUp={handleMouseUp}
          onMouseLeave={handleMouseUp}
          style={{ cursor: isDragging ? 'grabbing' : 'grab' }}
        >
          <g transform={`translate(${offset.x}, ${offset.y}) scale(${scale})`}>
            {/* Edges */}
            {edges.map((edge) => {
              const source = positions[edge.source];
              const target = positions[edge.target];
              if (!source || !target) return null;

              const isHighlighted =
                edge.highlighted ||
                (highlightSet.has(edge.source) && highlightSet.has(edge.target));

              const midX = (source.x + target.x) / 2;
              const midY = (source.y + target.y) / 2;

              return (
                <g key={edge.id}>
                  <line
                    x1={source.x}
                    y1={source.y}
                    x2={target.x}
                    y2={target.y}
                    stroke={isHighlighted ? '#3B82F6' : '#CBD5E1'}
                    strokeWidth={isHighlighted ? 2 : 1}
                    onClick={() => onEdgeClick?.(edge.id)}
                    style={{ cursor: onEdgeClick ? 'pointer' : 'default' }}
                  />
                  {edge.label && (
                    <text
                      x={midX}
                      y={midY}
                      textAnchor="middle"
                      fontSize={10}
                      fill="#6B7280"
                      dy={-4}
                    >
                      {edge.label}
                    </text>
                  )}
                </g>
              );
            })}

            {/* Nodes */}
            {nodes.map((node) => {
              const pos = positions[node.id];
              if (!pos) return null;

              const isHighlighted = node.highlighted || highlightSet.has(node.id);

              return (
                <g
                  key={node.id}
                  transform={`translate(${pos.x}, ${pos.y})`}
                  onClick={() => handleNodeClick(node)}
                  style={{ cursor: 'pointer' }}
                >
                  <circle
                    r={isHighlighted ? 18 : 15}
                    fill={NODE_COLORS[node.type]}
                    opacity={isHighlighted ? 1 : 0.8}
                    stroke={isHighlighted ? '#1E40AF' : 'white'}
                    strokeWidth={isHighlighted ? 3 : 2}
                  />
                  <text
                    textAnchor="middle"
                    dy={4}
                    fontSize={12}
                    fill="white"
                    fontWeight="bold"
                  >
                    {NODE_ICONS[node.type]}
                  </text>
                  <text
                    textAnchor="middle"
                    dy={28}
                    fontSize={10}
                    fill="#374151"
                    className="pointer-events-none"
                  >
                    {node.label.length > 15
                      ? `${node.label.substring(0, 15)}...`
                      : node.label}
                  </text>
                </g>
              );
            })}
          </g>
        </svg>

        {/* Selected Node Detail Panel */}
        {selectedNode && (
          <NodeDetailPanel
            node={selectedNode}
            onClose={() => setSelectedNode(null)}
          />
        )}
      </div>

      {/* Legend */}
      <div className="px-4 py-2 bg-gray-50 border-t border-gray-200 flex flex-wrap gap-4 text-xs">
        {(Object.keys(NODE_COLORS) as Array<GraphNode['type']>).map((type) => (
          <div key={type} className="flex items-center gap-1">
            <span
              className="w-3 h-3 rounded-full"
              style={{ backgroundColor: NODE_COLORS[type] }}
            />
            <span className="capitalize text-gray-600">{type}</span>
          </div>
        ))}
      </div>
    </div>
  );
}

export default KnowledgeGraph;
