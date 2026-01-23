// ══════════════════════════════════════════════════════════════════════════════
// TopologyViewer - Grid Network Intelligence Hub (Redesigned)
// ══════════════════════════════════════════════════════════════════════════════
// Aesthetic: "Neural Power Grid"
// - Network graph with electric current flow visualization
// - GNN embedding projection with dimensional clustering
// - Interactive node exploration with pulse animations
// - Holographic connection lines with power flow indicators
// ══════════════════════════════════════════════════════════════════════════════

import { useState, useEffect, useRef, useCallback } from "react";
import ReactECharts from "echarts-for-react";
import type { EChartsOption } from "echarts";
import { Network, RefreshCw } from "lucide-react";
import type { TopologyGraph, TopologyNode, TopologyEdge } from "../../types";
import { useTranslation } from "../../hooks/useTranslation";
import { PageHeader } from "../../components/ui/PageHeader";
import { FilterChip, FilterChipGroup } from "../../components/ui/FilterBar";

// ══════════════════════════════════════════════════════════════════════════════
// Mock Data Generator
// ══════════════════════════════════════════════════════════════════════════════

const generateMockTopology = (): TopologyGraph => {
  const nodes: TopologyNode[] = [
    {
      id: "sub1",
      type: "substation",
      name: "主变电站 A",
      voltageLevel: "220kV",
      status: "normal",
      position: { x: 200, y: 200 },
      properties: { capacity: "500MVA", load: 0.75 },
    },
    {
      id: "bus1",
      type: "busbar",
      name: "母线 B1",
      voltageLevel: "110kV",
      status: "normal",
      position: { x: 400, y: 150 },
      properties: { voltage: "110.2kV", current: "245A" },
    },
    {
      id: "trans1",
      type: "transformer",
      name: "变压器 T1",
      voltageLevel: "220/110kV",
      status: "normal",
      position: { x: 300, y: 180 },
      properties: { ratio: "220/110", temp: "65°C" },
    },
    {
      id: "line1",
      type: "line",
      name: "线路 L1",
      voltageLevel: "110kV",
      status: "normal",
      position: { x: 500, y: 250 },
      properties: { length: "15km", impedance: "0.05+j0.35Ω/km" },
    },
    {
      id: "load1",
      type: "load",
      name: "负载 LD1",
      voltageLevel: "110kV",
      status: "normal",
      position: { x: 600, y: 200 },
      properties: { power: "45MW", pf: "0.92" },
    },
    {
      id: "gen1",
      type: "generator",
      name: "发电机 G1",
      voltageLevel: "220kV",
      status: "normal",
      position: { x: 100, y: 250 },
      properties: { capacity: "100MW", output: "85MW" },
    },
    {
      id: "switch1",
      type: "switch",
      name: "断路器 CB1",
      voltageLevel: "110kV",
      status: "normal",
      position: { x: 450, y: 300 },
      properties: { state: "closed", trips: 0 },
    },
  ];

  const edges: TopologyEdge[] = [
    { id: "e1", source: "gen1", target: "sub1", type: "feeds", status: "closed", properties: {} },
    { id: "e2", source: "sub1", target: "trans1", type: "connected", status: "closed", properties: {} },
    { id: "e3", source: "trans1", target: "bus1", type: "connected", status: "closed", properties: {} },
    { id: "e4", source: "bus1", target: "line1", type: "connected", status: "closed", properties: {} },
    { id: "e5", source: "line1", target: "load1", type: "feeds", status: "closed", properties: {} },
    { id: "e6", source: "bus1", target: "switch1", type: "controlled_by", status: "closed", properties: {} },
  ];

  return {
    nodes,
    edges,
    timestamp: new Date().toISOString(),
  };
};

// Mock link predictions
const generateMockLinkPredictions = (): Array<{ source: string; target: string; probability: number }> => {
  return [
    { source: "bus1", target: "load1", probability: 0.92 },
    { source: "sub1", target: "line1", probability: 0.78 },
    { source: "trans1", target: "switch1", probability: 0.65 },
  ];
};

// Node color/icon mapping
const getNodeStyle = (type: string, status: string) => {
  if (status === "fault") {
    return { color: "#ff375a", icon: "⚠️", glow: "rgba(255, 55, 90, 0.5)" };
  }
  if (status === "maintenance") {
    return { color: "#ffc800", icon: "🔧", glow: "rgba(255, 200, 0, 0.4)" };
  }

  const typeMap: Record<string, { color: string; icon: string; glow: string }> = {
    generator: { color: "#00ff91", icon: "⚡", glow: "rgba(0, 255, 145, 0.4)" },
    substation: { color: "#00f0ff", icon: "🏭", glow: "rgba(0, 240, 255, 0.4)" },
    transformer: { color: "#a78bfa", icon: "🔄", glow: "rgba(167, 139, 250, 0.4)" },
    busbar: { color: "#00f0ff", icon: "═", glow: "rgba(0, 240, 255, 0.3)" },
    line: { color: "#648cff", icon: "〰️", glow: "rgba(100, 140, 255, 0.3)" },
    load: { color: "#ff6b8a", icon: "💡", glow: "rgba(255, 107, 138, 0.4)" },
    switch: { color: "#ffc800", icon: "⬡", glow: "rgba(255, 200, 0, 0.3)" },
  };
  return typeMap[type] || { color: "#00f0ff", icon: "●", glow: "rgba(0, 240, 255, 0.3)" };
};

// ══════════════════════════════════════════════════════════════════════════════
// SVG Graph Renderer (Simple Canvas-based approach for v5 compatibility)
// ══════════════════════════════════════════════════════════════════════════════

interface GraphNode {
  id: string;
  x: number;
  y: number;
  data: TopologyNode;
}

interface GraphEdge {
  source: string;
  target: string;
  data: TopologyEdge;
}

// ══════════════════════════════════════════════════════════════════════════════
// Main Component
// ══════════════════════════════════════════════════════════════════════════════

export function TopologyViewer() {
  const { t } = useTranslation("topology");

  const [topology, setTopology] = useState<TopologyGraph | null>(null);
  const [loading, setLoading] = useState(true);
  const [selectedNode, setSelectedNode] = useState<TopologyNode | null>(null);
  const [showPredictions, setShowPredictions] = useState(true);
  const [searchTerm, setSearchTerm] = useState("");
  const [graphNodes, setGraphNodes] = useState<GraphNode[]>([]);
  const [graphEdges, setGraphEdges] = useState<GraphEdge[]>([]);
  const [dragging, setDragging] = useState<string | null>(null);
  const [offset, setOffset] = useState({ x: 0, y: 0 });
  const [confidenceThreshold, setConfidenceThreshold] = useState(0.5);
  const [pathStartNode, setPathStartNode] = useState<string | null>(null);
  const [pathEndNode, setPathEndNode] = useState<string | null>(null);
  const [highlightedPath, setHighlightedPath] = useState<string[]>([]);
  const [embeddingDimension, setEmbeddingDimension] = useState<"2d" | "3d">("2d");
  const [embeddingAlgorithm, setEmbeddingAlgorithm] = useState<"tsne" | "umap" | "pca">("tsne");
  const [viewportOffset, setViewportOffset] = useState({ x: 0, y: 0 });
  const [zoom, setZoom] = useState(1);
  const [showMinimap, setShowMinimap] = useState(true);
  const svgRef = useRef<SVGSVGElement>(null);
  const minimapRef = useRef<SVGSVGElement>(null);

  // Load topology data
  useEffect(() => {
    loadTopology();
  }, []);

  // Convert topology to graph nodes
  useEffect(() => {
    if (!topology) return;

    const nodes: GraphNode[] = topology.nodes.map((node, idx) => ({
      id: node.id,
      x: 100 + (idx % 4) * 180 + Math.random() * 20,
      y: 80 + Math.floor(idx / 4) * 150 + Math.random() * 20,
      data: node,
    }));

    const edges: GraphEdge[] = topology.edges.map((edge) => ({
      source: edge.source,
      target: edge.target,
      data: edge,
    }));

    setGraphNodes(nodes);
    setGraphEdges(edges);
  }, [topology]);

  const loadTopology = async () => {
    setLoading(true);
    try {
      const mockTopology = generateMockTopology();
      setTopology(mockTopology);
    } catch (error) {
      console.error("Error loading topology:", error);
      const mockTopology = generateMockTopology();
      setTopology(mockTopology);
    } finally {
      setLoading(false);
    }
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

  const handleNodeClick = (node: TopologyNode) => {
    setSelectedNode(node);
  };

  // Find path between two nodes using BFS
  const findPath = useCallback((start: string, end: string, edges: GraphEdge[]): string[] => {
    if (start === end) return [start];

    // Build adjacency list
    const adj: Record<string, string[]> = {};
    edges.forEach((edge) => {
      if (!adj[edge.source]) adj[edge.source] = [];
      if (!adj[edge.target]) adj[edge.target] = [];
      adj[edge.source].push(edge.target);
      adj[edge.target].push(edge.source); // undirected
    });

    // BFS
    const queue: Array<{ node: string; path: string[] }> = [{ node: start, path: [start] }];
    const visited = new Set<string>([start]);

    while (queue.length > 0) {
      const { node, path } = queue.shift()!;
      const neighbors = adj[node] || [];

      for (const neighbor of neighbors) {
        if (neighbor === end) {
          return [...path, neighbor];
        }
        if (!visited.has(neighbor)) {
          visited.add(neighbor);
          queue.push({ node: neighbor, path: [...path, neighbor] });
        }
      }
    }

    return []; // No path found
  }, []);

  // Update highlighted path when start/end nodes change
  useEffect(() => {
    if (pathStartNode && pathEndNode && graphEdges.length > 0) {
      const path = findPath(pathStartNode, pathEndNode, graphEdges);
      setHighlightedPath(path);
    } else {
      setHighlightedPath([]);
    }
  }, [pathStartNode, pathEndNode, graphEdges, findPath]);

  const clearPathSelection = () => {
    setPathStartNode(null);
    setPathEndNode(null);
    setHighlightedPath([]);
  };

  const isEdgeOnPath = (source: string, target: string): boolean => {
    for (let i = 0; i < highlightedPath.length - 1; i++) {
      if ((highlightedPath[i] === source && highlightedPath[i + 1] === target) ||
          (highlightedPath[i] === target && highlightedPath[i + 1] === source)) {
        return true;
      }
    }
    return false;
  };

  const isNodeOnPath = (nodeId: string): boolean => {
    return highlightedPath.includes(nodeId);
  };

  const getNodePosition = (nodeId: string) => {
    const node = graphNodes.find((n) => n.id === nodeId);
    return node ? { x: node.x, y: node.y } : { x: 0, y: 0 };
  };

  const linkPredictions = generateMockLinkPredictions();
  const filteredPredictions = linkPredictions.filter(
    (pred) => pred.probability >= confidenceThreshold
  );
  const filteredNodes = topology?.nodes.filter((node) =>
    node.name.toLowerCase().includes(searchTerm.toLowerCase())
  ) || [];

  // ═══════════════════════════════════════════════════════════════════════════
  // GNN Embedding Chart (supports 2D/3D and multiple algorithms)
  // ═══════════════════════════════════════════════════════════════════════════

  const getEmbeddingChartOption = useCallback((): EChartsOption => {
    if (!topology) return {};

    // Generate mock embedding coordinates for each node
    // In production, these would come from backend GNN model
    const typeColors: Record<string, string> = {
      generator: '#00ff88',
      substation: '#00f0ff',
      transformer: '#ff8800',
      busbar: '#8866ff',
      line: '#ffcc00',
      load: '#ff4466',
      switch: '#66ff66',
    };

    // Different cluster patterns based on algorithm
    const algorithmPatterns: Record<string, Record<string, { x: number; y: number; z?: number }>> = {
      tsne: {
        generator: { x: -2, y: 2, z: 1 },
        substation: { x: 0, y: 2, z: -1 },
        transformer: { x: 2, y: 1, z: 0 },
        busbar: { x: -1, y: -1, z: 1 },
        line: { x: 1, y: -1, z: -1 },
        load: { x: 2, y: -2, z: 0 },
        switch: { x: 0, y: 0, z: 0 },
      },
      umap: {
        generator: { x: -2.5, y: 1.5, z: 0.5 },
        substation: { x: -1, y: 2.5, z: -0.5 },
        transformer: { x: 1.5, y: 1.5, z: 1 },
        busbar: { x: -1.5, y: -0.5, z: -1 },
        line: { x: 0.5, y: -1.5, z: 0.5 },
        load: { x: 2.5, y: -1, z: -0.5 },
        switch: { x: 0, y: 0.5, z: 0 },
      },
      pca: {
        generator: { x: -2, y: 1, z: 2 },
        substation: { x: -1, y: 2, z: 0 },
        transformer: { x: 1, y: 2, z: -1 },
        busbar: { x: 0, y: -1, z: 1 },
        line: { x: 2, y: 0, z: -1 },
        load: { x: 1.5, y: -2, z: 0 },
        switch: { x: 0, y: 0, z: 0 },
      },
    };

    const clusterCenters = algorithmPatterns[embeddingAlgorithm];

    // Generate scatter data based on dimension
    const scatterData = topology.nodes.map((node) => {
      const center = clusterCenters[node.type] || { x: 0, y: 0, z: 0 };
      // Add small random offset to spread cluster
      const x = center.x + (Math.random() - 0.5) * 1.5;
      const y = center.y + (Math.random() - 0.5) * 1.5;
      const z = (center.z || 0) + (Math.random() - 0.5) * 1.5;

      return {
        value: embeddingDimension === "3d" ? [x, y, z] : [x, y],
        name: node.name,
        nodeId: node.id,
        nodeType: node.type,
        itemStyle: {
          color: typeColors[node.type] || '#888',
          shadowBlur: selectedNode?.id === node.id ? 15 : 5,
          shadowColor: typeColors[node.type] || '#888',
        },
        symbolSize: selectedNode?.id === node.id ? 18 : 12,
      };
    });

    // 3D configuration (using type assertion for ECharts GL extension)
    if (embeddingDimension === "3d") {
      return {
        tooltip: {
          trigger: 'item',
          backgroundColor: "rgba(14, 20, 32, 0.95)",
          borderColor: "rgba(0, 240, 255, 0.3)",
          textStyle: { color: "#ebf5ff", fontSize: 11 },
          formatter: '{b}',
        },
        grid3D: {
          viewControl: {
            autoRotate: true,
            autoRotateSpeed: 5,
            distance: 200,
          },
          axisLine: {
            lineStyle: { color: 'rgba(0, 240, 255, 0.3)' }
          },
          axisPointer: {
            lineStyle: { color: 'rgba(0, 240, 255, 0.5)' }
          },
          splitLine: {
            lineStyle: { color: 'rgba(32, 45, 68, 0.3)' }
          },
          environment: 'transparent',
        },
        xAxis3D: { type: 'value', min: -4, max: 4, show: false },
        yAxis3D: { type: 'value', min: -4, max: 4, show: false },
        zAxis3D: { type: 'value', min: -4, max: 4, show: false },
        series: [{
          type: 'scatter3D' as unknown as 'scatter', // ECharts GL extension type
          data: scatterData,
          emphasis: {
            itemStyle: {
              borderColor: '#fff',
              borderWidth: 2,
            }
          },
        }],
      } as EChartsOption;
    }

    // 2D configuration
    return {
      grid: {
        left: '5%',
        right: '5%',
        top: '5%',
        bottom: '5%',
        containLabel: false,
      },
      tooltip: {
        trigger: 'item',
        backgroundColor: "rgba(14, 20, 32, 0.95)",
        borderColor: "rgba(0, 240, 255, 0.3)",
        textStyle: { color: "#ebf5ff", fontSize: 11 },
        formatter: '{b}',
      },
      xAxis: {
        type: 'value',
        show: false,
        min: -4,
        max: 4,
      },
      yAxis: {
        type: 'value',
        show: false,
        min: -4,
        max: 4,
      },
      series: [{
        type: 'scatter',
        data: scatterData,
        emphasis: {
          scale: 1.5,
        },
      }],
    };
  }, [topology, selectedNode, embeddingDimension, embeddingAlgorithm]);

  // ═══════════════════════════════════════════════════════════════════════════
  // Render
  // ═══════════════════════════════════════════════════════════════════════════

  return (
    <div className="min-h-screen p-6 animate-fade-in">
      {/* Header */}
      <PageHeader
        icon={<Network className="w-6 h-6" />}
        title={t("title")}
        subtitle={t("subtitle")}
        platform="gmcp"
        actions={
          <div className="flex items-center gap-3">
            <FilterChipGroup>
              <FilterChip
                label={t("showPredictions")}
                active={showPredictions}
                onClick={() => setShowPredictions(!showPredictions)}
                variant="accent"
              />
            </FilterChipGroup>
            <button
              onClick={loadTopology}
              disabled={loading}
              className="btn-secondary btn-sm btn-icon"
            >
              <RefreshCw className={`w-4 h-4 ${loading ? "animate-spin" : ""}`} />
            </button>
          </div>
        }
      />

      {/* Search bar */}
      <div className="panel rounded-xl p-4 mb-6 animate-slide-up animation-delay-100">
        <div className="flex items-center gap-4">
          <div className="relative flex-1">
            <input
              type="text"
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              placeholder={t("searchPlaceholder")}
              className="input w-full pl-11"
            />
            <span className="absolute left-4 top-1/2 -translate-y-1/2 text-grid-accent text-lg">
              🔍
            </span>
          </div>
          <div className="flex items-center gap-2 text-sm font-mono text-grid-muted">
            <span className="px-2 py-1 rounded bg-grid-surface border border-grid-border">
              {topology?.nodes.length || 0} {t("nodes")}
            </span>
            <span className="px-2 py-1 rounded bg-grid-surface border border-grid-border">
              {topology?.edges.length || 0} {t("edges")}
            </span>
          </div>
        </div>
      </div>

      {/* Main content grid - Enhanced layout with maximized graph */}
      <div className="grid grid-cols-12 gap-6">
        {/* Graph visualization - 80% width on large screens */}
        <div className="col-span-12 xl:col-span-9">
          <div className="panel-neural animate-slide-up animation-delay-100 relative">
            {/* Floating toolbar - positioned at top */}
            <div className="absolute top-4 left-4 z-20 flex items-center gap-2 bg-grid-bg/95 backdrop-blur-sm px-4 py-2 rounded-lg border border-grid-border/50 shadow-lg">
              <div className="w-2 h-2 rounded-full bg-grid-accent animate-glow" />
              <h3 className="text-xs font-display font-bold text-grid-text uppercase tracking-wide">
                {t("graphTitle")}
              </h3>
              <span className="text-2xs font-mono text-grid-dim ml-2">
                {t("dragToMove")}
              </span>
            </div>

            {/* SVG Graph */}
            <div className="relative overflow-hidden rounded-xl" style={{ height: 580 }}>
              {loading ? (
                <div className="flex items-center justify-center h-full">
                  <div className="power-loading" />
                </div>
              ) : (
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
                  {/* Grid pattern */}
                  <defs>
                    <pattern id="grid" width="40" height="40" patternUnits="userSpaceOnUse">
                      <path
                        d="M 40 0 L 0 0 0 40"
                        fill="none"
                        stroke="rgba(32, 45, 68, 0.3)"
                        strokeWidth="0.5"
                      />
                    </pattern>
                    {/* Glow filter */}
                    <filter id="glow" x="-50%" y="-50%" width="200%" height="200%">
                      <feGaussianBlur stdDeviation="3" result="blur" />
                      <feMerge>
                        <feMergeNode in="blur" />
                        <feMergeNode in="SourceGraphic" />
                      </feMerge>
                    </filter>
                  </defs>
                  <rect width="100%" height="100%" fill="url(#grid)" />

                  {/* Edges */}
                  {graphEdges.map((edge) => {
                    const source = getNodePosition(edge.source);
                    const target = getNodePosition(edge.target);
                    const onPath = isEdgeOnPath(edge.source, edge.target);
                    const style = onPath
                      ? { stroke: "rgba(255, 200, 0, 0.9)", strokeWidth: 4 }
                      : edge.data.type === "feeds"
                      ? { stroke: "rgba(0, 255, 145, 0.5)", strokeWidth: 2.5 }
                      : { stroke: "rgba(0, 240, 255, 0.4)", strokeWidth: 2 };

                    return (
                      <g key={`${edge.source}-${edge.target}`}>
                        <line
                          x1={source.x}
                          y1={source.y}
                          x2={target.x}
                          y2={target.y}
                          {...style}
                          filter="url(#glow)"
                          strokeDasharray={edge.data.status === "open" ? "5,5" : undefined}
                        />
                        {/* Arrow */}
                        <polygon
                          points={`0,-5 10,0 0,5`}
                          fill={style.stroke}
                          transform={`translate(${(source.x + target.x) / 2}, ${(source.y + target.y) / 2}) rotate(${Math.atan2(target.y - source.y, target.x - source.x) * 180 / Math.PI})`}
                        />
                      </g>
                    );
                  })}

                  {/* Nodes */}
                  {graphNodes.map((node) => {
                    const style = getNodeStyle(node.data.type, node.data.status);
                    const isSelected = selectedNode?.id === node.id;
                    const onPath = isNodeOnPath(node.id);
                    const isPathEndpoint = node.id === pathStartNode || node.id === pathEndNode;

                    return (
                      <g
                        key={node.id}
                        transform={`translate(${node.x}, ${node.y})`}
                        onMouseDown={(e) => handleNodeMouseDown(e, node.id)}
                        onClick={() => handleNodeClick(node.data)}
                        className="cursor-pointer"
                      >
                        {/* Glow ring */}
                        <circle
                          r={isSelected || isPathEndpoint ? 35 : onPath ? 32 : 28}
                          fill="transparent"
                          stroke={isPathEndpoint ? "#ffc800" : onPath ? "#ffa500" : style.color}
                          strokeWidth={isSelected || isPathEndpoint ? 2 : onPath ? 1.5 : 1}
                          opacity={isSelected || onPath ? 0.6 : 0.2}
                          className={isSelected || isPathEndpoint ? "animate-glow" : ""}
                        />
                        {/* Node circle */}
                        <circle
                          r={24}
                          fill="rgba(14, 20, 32, 0.95)"
                          stroke={isPathEndpoint ? "#ffc800" : onPath ? "#ffa500" : style.color}
                          strokeWidth={isPathEndpoint ? 3 : 2}
                          filter="url(#glow)"
                        />
                        {/* Icon */}
                        <text
                          textAnchor="middle"
                          dominantBaseline="central"
                          fontSize={16}
                          fill={style.color}
                        >
                          {style.icon}
                        </text>
                        {/* Label */}
                        <text
                          y={38}
                          textAnchor="middle"
                          fontSize={10}
                          fontFamily="Exo 2"
                          fontWeight={600}
                          fill="rgba(235, 245, 255, 0.9)"
                        >
                          {node.data.name}
                        </text>
                      </g>
                    );
                  })}
                </svg>
              )}

              {/* Zoom Controls */}
              <div className="absolute top-4 right-4 z-20 flex flex-col gap-2">
                <button
                  onClick={() => setZoom(Math.min(zoom * 1.2, 3))}
                  className="w-8 h-8 rounded-lg bg-grid-bg/95 border border-grid-border/50 flex items-center justify-center text-grid-muted hover:text-grid-accent transition-colors"
                  title={t("zoomIn")}
                >
                  <span className="text-lg">+</span>
                </button>
                <button
                  onClick={() => setZoom(Math.max(zoom / 1.2, 0.3))}
                  className="w-8 h-8 rounded-lg bg-grid-bg/95 border border-grid-border/50 flex items-center justify-center text-grid-muted hover:text-grid-accent transition-colors"
                  title={t("zoomOut")}
                >
                  <span className="text-lg">−</span>
                </button>
                <button
                  onClick={() => {
                    setZoom(1);
                    setViewportOffset({ x: 0, y: 0 });
                  }}
                  className="w-8 h-8 rounded-lg bg-grid-bg/95 border border-grid-border/50 flex items-center justify-center text-grid-muted hover:text-grid-accent transition-colors"
                  title={t("resetView")}
                >
                  <span className="text-sm">⟲</span>
                </button>
                <button
                  onClick={() => setShowMinimap(!showMinimap)}
                  className={`w-8 h-8 rounded-lg border flex items-center justify-center transition-colors ${
                    showMinimap
                      ? "bg-grid-accent/20 border-grid-accent/50 text-grid-accent"
                      : "bg-grid-bg/95 border-grid-border/50 text-grid-muted hover:text-grid-accent"
                  }`}
                  title={t("minimap")}
                >
                  <span className="text-sm">🗺️</span>
                </button>
              </div>

              {/* Minimap */}
              {showMinimap && (
                <div className="absolute bottom-4 right-4 z-20 bg-grid-bg/95 border border-grid-border/50 rounded-lg p-2 shadow-lg">
                  <div className="text-2xs font-mono text-grid-dim mb-1 text-center">{t("minimap")}</div>
                  <svg
                    ref={minimapRef}
                    width="150"
                    height="100"
                    className="cursor-pointer"
                    onClick={(e) => {
                      const rect = (e.target as SVGSVGElement).getBoundingClientRect();
                      const x = ((e.clientX - rect.left) / 150) * 800 - 400;
                      const y = ((e.clientY - rect.top) / 100) * 580 - 290;
                      setViewportOffset({ x: -x, y: -y });
                    }}
                    style={{ background: "rgba(14, 20, 32, 0.8)" }}
                  >
                    {/* Minimap edges */}
                    {graphEdges.map((edge) => {
                      const source = getNodePosition(edge.source);
                      const target = getNodePosition(edge.target);
                      const scale = 150 / 800;
                      return (
                        <line
                          key={`mini-${edge.source}-${edge.target}`}
                          x1={source.x * scale}
                          y1={source.y * scale * (100 / 150)}
                          x2={target.x * scale}
                          y2={target.y * scale * (100 / 150)}
                          stroke="rgba(0, 240, 255, 0.3)"
                          strokeWidth={1}
                        />
                      );
                    })}
                    {/* Minimap nodes */}
                    {graphNodes.map((node) => {
                      const style = getNodeStyle(node.data.type, node.data.status);
                      const scale = 150 / 800;
                      return (
                        <circle
                          key={`mini-${node.id}`}
                          cx={node.x * scale}
                          cy={node.y * scale * (100 / 150)}
                          r={3}
                          fill={style.color}
                          opacity={selectedNode?.id === node.id ? 1 : 0.6}
                        />
                      );
                    })}
                    {/* Viewport indicator */}
                    <rect
                      x={Math.max(0, ((-viewportOffset.x + 400) / zoom - 400) * (150 / 800))}
                      y={Math.max(0, ((-viewportOffset.y + 290) / zoom - 290) * (100 / 580))}
                      width={Math.min(150, (800 / zoom) * (150 / 800))}
                      height={Math.min(100, (580 / zoom) * (100 / 580))}
                      fill="none"
                      stroke="rgba(0, 240, 255, 0.8)"
                      strokeWidth={1}
                      strokeDasharray="3,2"
                    />
                  </svg>
                  <div className="text-2xs font-mono text-grid-dim text-center mt-1">
                    {Math.round(zoom * 100)}%
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>

        {/* Side panels - 20% width on XL screens, slide-out on smaller */}
        <div className="col-span-12 xl:col-span-3 space-y-6">
          {/* Node details */}
          <div className="panel p-5 animate-slide-up animation-delay-200">
            <div className="flex items-center gap-2 mb-4">
              <span className="text-lg">⚡</span>
              <h3 className="text-sm font-display font-bold text-grid-text">
                {selectedNode ? t("nodeDetails") : t("selectNode")}
              </h3>
            </div>
            {selectedNode ? (
              <div className="space-y-3">
                <div>
                  <div className="text-2xs font-mono text-grid-dim uppercase tracking-widest mb-1">
                    {t("name")}
                  </div>
                  <div className="text-base font-bold text-grid-text">{selectedNode.name}</div>
                </div>
                <div className="grid grid-cols-2 gap-3">
                  <PropertyBox label={t("type")} value={selectedNode.type} />
                  <PropertyBox label={t("status")} value={selectedNode.status} />
                  <PropertyBox label={t("voltage")} value={selectedNode.voltageLevel} />
                  <PropertyBox label={t("nodeId")} value={selectedNode.id} />
                </div>
                <div className="divider my-3" />
                <div>
                  <div className="text-2xs font-mono text-grid-dim uppercase tracking-widest mb-2">
                    {t("properties")}
                  </div>
                  <div className="space-y-1">
                    {Object.entries(selectedNode.properties).map(([key, value]) => (
                      <div key={key} className="flex justify-between text-xs">
                        <span className="text-grid-muted font-mono">{key}:</span>
                        <span className="text-grid-text font-semibold">{String(value)}</span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            ) : (
              <div className="text-center py-8 text-grid-dim">
                <div className="text-3xl mb-2">👆</div>
                <div className="text-sm">{t("clickNodeToView")}</div>
              </div>
            )}
          </div>

          {/* Link predictions */}
          {showPredictions && (
            <div className="panel p-5 animate-slide-up animation-delay-250">
              <div className="flex items-center gap-2 mb-4">
                <span className="text-lg">🔮</span>
                <h3 className="text-sm font-display font-bold text-grid-text">
                  {t("linkPredictions")}
                </h3>
                <span className="badge-muted ml-auto">
                  {filteredPredictions.length}/{linkPredictions.length}
                </span>
              </div>

              {/* Confidence Threshold Slider */}
              <div className="mb-4 p-3 rounded-lg bg-grid-bg/40 border border-grid-border/20">
                <div className="flex items-center justify-between mb-2">
                  <span className="text-xs font-mono text-grid-muted">
                    {t("confidenceThreshold")}
                  </span>
                  <span className="text-xs font-bold text-grid-accent">
                    {(confidenceThreshold * 100).toFixed(0)}%
                  </span>
                </div>
                <input
                  type="range"
                  min="0"
                  max="100"
                  value={confidenceThreshold * 100}
                  onChange={(e) => setConfidenceThreshold(Number(e.target.value) / 100)}
                  className="w-full h-2 bg-grid-border/30 rounded-lg appearance-none cursor-pointer
                    [&::-webkit-slider-thumb]:appearance-none
                    [&::-webkit-slider-thumb]:w-4
                    [&::-webkit-slider-thumb]:h-4
                    [&::-webkit-slider-thumb]:rounded-full
                    [&::-webkit-slider-thumb]:bg-grid-accent
                    [&::-webkit-slider-thumb]:cursor-pointer
                    [&::-webkit-slider-thumb]:shadow-[0_0_8px_rgba(0,240,255,0.5)]
                    [&::-moz-range-thumb]:w-4
                    [&::-moz-range-thumb]:h-4
                    [&::-moz-range-thumb]:rounded-full
                    [&::-moz-range-thumb]:bg-grid-accent
                    [&::-moz-range-thumb]:cursor-pointer
                    [&::-moz-range-thumb]:border-0"
                />
                <div className="flex justify-between text-2xs text-grid-dim mt-1">
                  <span>0%</span>
                  <span>50%</span>
                  <span>100%</span>
                </div>
              </div>

              <div className="space-y-2">
                {filteredPredictions.length === 0 ? (
                  <div className="text-center py-4 text-grid-dim text-sm">
                    {t("noPredictions")}
                  </div>
                ) : (
                  filteredPredictions.map((pred, idx) => (
                    <div
                      key={idx}
                      className="p-3 rounded-lg bg-grid-bg/40 border border-grid-border/30"
                    >
                      <div className="flex items-center justify-between mb-1">
                        <span className="text-xs font-mono text-grid-muted">
                          {pred.source} → {pred.target}
                        </span>
                        <span
                          className={`badge ${
                            pred.probability > 0.85
                              ? "badge-success"
                              : pred.probability > 0.7
                              ? "badge-accent"
                              : "badge-warning"
                          }`}
                        >
                          {(pred.probability * 100).toFixed(0)}%
                        </span>
                      </div>
                      <div className="progress-track">
                        <div
                          className="progress-fill-accent"
                          style={{ width: `${pred.probability * 100}%` }}
                        />
                      </div>
                    </div>
                  ))
                )}
              </div>
            </div>
          )}

          {/* Search results */}
          {searchTerm && (
            <div className="panel p-5 animate-slide-up animation-delay-300">
              <div className="flex items-center gap-2 mb-4">
                <span className="text-lg">🔍</span>
                <h3 className="text-sm font-display font-bold text-grid-text">
                  {t("searchResults")}
                </h3>
                <span className="badge-muted">{filteredNodes.length}</span>
              </div>
              <div className="space-y-1 max-h-[200px] overflow-y-auto scrollbar-thin">
                {filteredNodes.map((node) => (
                  <button
                    key={node.id}
                    onClick={() => setSelectedNode(node)}
                    className="w-full text-left p-2 rounded-lg hover:bg-grid-panel/50 transition-colors text-sm"
                  >
                    <div className="font-semibold text-grid-text">{node.name}</div>
                    <div className="text-xs text-grid-muted font-mono">{node.type}</div>
                  </button>
                ))}
              </div>
            </div>
          )}

          {/* GNN Embedding Visualization */}
          <div className="panel p-5 animate-slide-up animation-delay-300">
            <div className="flex items-center justify-between mb-4">
              <div className="flex items-center gap-2">
                <span className="text-lg">🧠</span>
                <h3 className="text-sm font-display font-bold text-grid-text">
                  {t("gnnEmbeddings")}
                </h3>
              </div>
              <span className="badge-accent text-2xs">
                {embeddingDimension === "3d" ? t("projection3D") : t("projection2D")}
              </span>
            </div>

            {/* Embedding Controls */}
            <div className="flex flex-wrap gap-2 mb-4">
              {/* Dimension Selector */}
              <div className="flex items-center gap-1 p-1 bg-grid-bg/40 rounded-lg border border-grid-border/30">
                <button
                  onClick={() => setEmbeddingDimension("2d")}
                  className={`px-2 py-1 text-2xs font-mono rounded transition-all ${
                    embeddingDimension === "2d"
                      ? "bg-grid-accent/20 text-grid-accent border border-grid-accent/40"
                      : "text-grid-muted hover:text-grid-text"
                  }`}
                >
                  2D
                </button>
                <button
                  onClick={() => setEmbeddingDimension("3d")}
                  className={`px-2 py-1 text-2xs font-mono rounded transition-all ${
                    embeddingDimension === "3d"
                      ? "bg-grid-accent/20 text-grid-accent border border-grid-accent/40"
                      : "text-grid-muted hover:text-grid-text"
                  }`}
                >
                  3D
                </button>
              </div>

              {/* Algorithm Selector */}
              <select
                value={embeddingAlgorithm}
                onChange={(e) => setEmbeddingAlgorithm(e.target.value as "tsne" | "umap" | "pca")}
                className="px-2 py-1 text-2xs font-mono rounded bg-grid-bg/40 border border-grid-border/30 text-grid-text focus:border-grid-accent/50 focus:outline-none"
              >
                <option value="tsne">t-SNE</option>
                <option value="umap">UMAP</option>
                <option value="pca">PCA</option>
              </select>
            </div>

            <div className="h-[200px]">
              <ReactECharts
                option={getEmbeddingChartOption()}
                style={{ height: "100%", width: "100%" }}
                opts={{ renderer: "canvas" }}
                onEvents={{
                  click: (params: { data?: { nodeId?: string } }) => {
                    if (params.data?.nodeId) {
                      const node = topology?.nodes.find(n => n.id === params.data?.nodeId);
                      if (node) setSelectedNode(node);
                    }
                  }
                }}
              />
            </div>
            <div className="mt-2 text-2xs text-grid-muted text-center">
              {t("clickPointsHint")}
            </div>
          </div>

          {/* Legend */}
          <div className="panel p-5 animate-slide-up animation-delay-350">
            <div className="flex items-center gap-2 mb-4">
              <span className="text-lg">📋</span>
              <h3 className="text-sm font-display font-bold text-grid-text">{t("legend")}</h3>
            </div>
            <div className="grid grid-cols-2 gap-2 text-xs">
              {[
                { type: "generator", labelKey: "generator" },
                { type: "substation", labelKey: "substation" },
                { type: "transformer", labelKey: "transformer" },
                { type: "busbar", labelKey: "busbar" },
                { type: "line", labelKey: "line" },
                { type: "load", labelKey: "load" },
              ].map(({ type, labelKey }) => {
                const style = getNodeStyle(type, "normal");
                return (
                  <div key={type} className="flex items-center gap-2">
                    <span>{style.icon}</span>
                    <span className="text-grid-muted">{t(labelKey)}</span>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Path Finder */}
          <div className="panel p-5 animate-slide-up animation-delay-400">
            <div className="flex items-center gap-2 mb-4">
              <span className="text-lg">🛤️</span>
              <h3 className="text-sm font-display font-bold text-grid-text">{t("pathFinder")}</h3>
            </div>
            <div className="space-y-3">
              {/* Start Node */}
              <div>
                <label className="text-2xs font-mono text-grid-dim uppercase tracking-widest mb-1 block">
                  {t("startNode")}
                </label>
                <select
                  value={pathStartNode || ""}
                  onChange={(e) => setPathStartNode(e.target.value || null)}
                  className="input w-full text-sm"
                >
                  <option value="">{t("selectStartNode")}</option>
                  {topology?.nodes.map((node) => (
                    <option key={node.id} value={node.id}>
                      {node.name} ({node.type})
                    </option>
                  ))}
                </select>
              </div>

              {/* End Node */}
              <div>
                <label className="text-2xs font-mono text-grid-dim uppercase tracking-widest mb-1 block">
                  {t("endNode")}
                </label>
                <select
                  value={pathEndNode || ""}
                  onChange={(e) => setPathEndNode(e.target.value || null)}
                  className="input w-full text-sm"
                >
                  <option value="">{t("selectEndNode")}</option>
                  {topology?.nodes.map((node) => (
                    <option key={node.id} value={node.id}>
                      {node.name} ({node.type})
                    </option>
                  ))}
                </select>
              </div>

              {/* Path Result */}
              {highlightedPath.length > 0 && (
                <div className="p-3 rounded-lg bg-grid-bg/40 border border-grid-warning/30">
                  <div className="text-2xs font-mono text-grid-dim uppercase tracking-widest mb-2">
                    {t("pathFound", { count: highlightedPath.length })}
                  </div>
                  <div className="flex flex-wrap gap-1 items-center">
                    {highlightedPath.map((nodeId, idx) => {
                      const node = topology?.nodes.find((n) => n.id === nodeId);
                      return (
                        <span key={nodeId} className="flex items-center gap-1">
                          <span className="badge-warning text-2xs">{node?.name || nodeId}</span>
                          {idx < highlightedPath.length - 1 && (
                            <span className="text-grid-warning">→</span>
                          )}
                        </span>
                      );
                    })}
                  </div>
                </div>
              )}

              {pathStartNode && pathEndNode && highlightedPath.length === 0 && (
                <div className="p-3 rounded-lg bg-grid-bg/40 border border-grid-error/30 text-center">
                  <span className="text-xs text-grid-error">{t("noPathFound")}</span>
                </div>
              )}

              {/* Clear Button */}
              {(pathStartNode || pathEndNode) && (
                <button
                  onClick={clearPathSelection}
                  className="btn-secondary btn-sm w-full"
                >
                  {t("clearSelection")}
                </button>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

// ══════════════════════════════════════════════════════════════════════════════
// Sub-components
// ══════════════════════════════════════════════════════════════════════════════

function PropertyBox({ label, value }: { label: string; value: string }) {
  return (
    <div className="p-2 rounded-lg bg-grid-bg/40 border border-grid-border/20">
      <div className="text-2xs font-mono text-grid-dim uppercase tracking-widest mb-0.5">
        {label}
      </div>
      <div className="text-sm font-semibold text-grid-accent truncate">{value}</div>
    </div>
  );
}
