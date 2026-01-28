// ══════════════════════════════════════════════════════════════════════════════
// TopologyViewer - Grid Network Intelligence Hub (Sci-Fi Redesign v3.0)
// ══════════════════════════════════════════════════════════════════════════════
// Aesthetic: "Neural Power Grid" - GMCP Platform Theme
// - Network graph with electric current flow visualization
// - GNN embedding projection with dimensional clustering
// - Interactive node exploration with pulse animations
// - Holographic connection lines with power flow indicators
// - GMCP Cyan-Green (#00ffd0) accent color scheme
// ══════════════════════════════════════════════════════════════════════════════

import { useState, useEffect, useRef, useCallback, useMemo } from "react";
import { motion, AnimatePresence } from "framer-motion";
import ReactECharts from "echarts-for-react";
import type { EChartsOption } from "echarts";
import { Network, RefreshCw, Search, Layers, ZoomIn, ZoomOut, RotateCcw, Map, X, ChevronRight, Activity, Zap, Share2 } from "lucide-react";
import type { TopologyGraph, TopologyNode, TopologyEdge } from "../../types";
import { useTranslation } from "../../hooks/useTranslation";
import { useMobile } from "../../hooks/useMobile";
import { PageHeader } from "../../components/ui/PageHeader";
import { FilterChip, FilterChipGroup } from "../../components/ui/FilterBar";
import { AnimatedGrid, EnergyParticles } from "../../components/effects";

// ══════════════════════════════════════════════════════════════════════════════
// Constants & Theme Configuration
// ══════════════════════════════════════════════════════════════════════════════

const GMCP_COLORS = {
  primary: "#00ffd0",
  primaryRgb: "0, 255, 208",
  secondary: "#00e6bc",
  dim: "#00b894",
  glow: "rgba(0, 255, 208, 0.5)",
  glowSoft: "rgba(0, 255, 208, 0.25)",
  surface: "rgba(14, 20, 32, 0.95)",
  surfaceLight: "rgba(20, 28, 44, 0.9)",
};

// Animation variants
const containerVariants = {
  hidden: { opacity: 0 },
  visible: {
    opacity: 1,
    transition: { staggerChildren: 0.1 }
  }
};

const itemVariants = {
  hidden: { opacity: 0, y: 20 },
  visible: { opacity: 1, y: 0, transition: { duration: 0.4, ease: "easeOut" } }
};

const cardHoverVariants = {
  rest: { scale: 1, borderColor: "rgba(32, 45, 68, 0.7)" },
  hover: {
    scale: 1.02,
    borderColor: GMCP_COLORS.primary,
    transition: { duration: 0.2 }
  }
};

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

// Node color/icon mapping - GMCP Theme
const getNodeStyle = (type: string, status: string) => {
  if (status === "fault") {
    return { color: "#ff375a", icon: "⚠️", glow: "rgba(255, 55, 90, 0.5)", gradient: ["#ff375a", "#ff6b8a"] };
  }
  if (status === "maintenance") {
    return { color: "#ffc800", icon: "🔧", glow: "rgba(255, 200, 0, 0.4)", gradient: ["#ffc800", "#ffe066"] };
  }

  const typeMap: Record<string, { color: string; icon: string; glow: string; gradient: string[] }> = {
    generator: { color: "#00ff91", icon: "⚡", glow: "rgba(0, 255, 145, 0.4)", gradient: ["#00ff91", "#00ffd0"] },
    substation: { color: GMCP_COLORS.primary, icon: "🏭", glow: GMCP_COLORS.glow, gradient: [GMCP_COLORS.primary, GMCP_COLORS.secondary] },
    transformer: { color: "#a78bfa", icon: "🔄", glow: "rgba(167, 139, 250, 0.4)", gradient: ["#a78bfa", "#c4b5fd"] },
    busbar: { color: GMCP_COLORS.primary, icon: "═", glow: GMCP_COLORS.glowSoft, gradient: [GMCP_COLORS.dim, GMCP_COLORS.primary] },
    line: { color: "#648cff", icon: "〰️", glow: "rgba(100, 140, 255, 0.3)", gradient: ["#648cff", "#8ba3ff"] },
    load: { color: "#ff6b8a", icon: "💡", glow: "rgba(255, 107, 138, 0.4)", gradient: ["#ff6b8a", "#ff8fa8"] },
    switch: { color: "#ffc800", icon: "⬡", glow: "rgba(255, 200, 0, 0.3)", gradient: ["#ffc800", "#ffe066"] },
  };
  return typeMap[type] || { color: GMCP_COLORS.primary, icon: "●", glow: GMCP_COLORS.glowSoft, gradient: [GMCP_COLORS.dim, GMCP_COLORS.primary] };
};

// ══════════════════════════════════════════════════════════════════════════════
// SVG Graph Types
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
  const { isMobile, isTablet } = useMobile();

  const [topology, setTopology] = useState<TopologyGraph | null>(null);
  const [loading, setLoading] = useState(true);
  const [selectedNode, setSelectedNode] = useState<TopologyNode | null>(null);
  const [hoveredNode, setHoveredNode] = useState<string | null>(null);
  const [showPredictions, setShowPredictions] = useState(true);
  const [searchTerm, setSearchTerm] = useState("");
  const [searchFocused, setSearchFocused] = useState(false);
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
  const [showLayers, setShowLayers] = useState(false);
  const [activeLayers, setActiveLayers] = useState({
    nodes: true,
    edges: true,
    labels: true,
    predictions: true,
  });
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

    const adj: Record<string, string[]> = {};
    edges.forEach((edge) => {
      if (!adj[edge.source]) adj[edge.source] = [];
      if (!adj[edge.target]) adj[edge.target] = [];
      adj[edge.source].push(edge.target);
      adj[edge.target].push(edge.source);
    });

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

    return [];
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

  // Check if a node matches search
  const isNodeHighlighted = useMemo(() => {
    if (!searchTerm) return () => false;
    return (nodeId: string) => {
      const node = topology?.nodes.find(n => n.id === nodeId);
      return node ? node.name.toLowerCase().includes(searchTerm.toLowerCase()) : false;
    };
  }, [searchTerm, topology]);

  // ═══════════════════════════════════════════════════════════════════════════
  // GNN Embedding Chart
  // ═══════════════════════════════════════════════════════════════════════════

  const getEmbeddingChartOption = useCallback((): EChartsOption => {
    if (!topology) return {};

    const typeColors: Record<string, string> = {
      generator: '#00ff88',
      substation: GMCP_COLORS.primary,
      transformer: '#ff8800',
      busbar: GMCP_COLORS.secondary,
      line: '#ffcc00',
      load: '#ff4466',
      switch: '#66ff66',
    };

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

    const scatterData = topology.nodes.map((node) => {
      const center = clusterCenters[node.type] || { x: 0, y: 0, z: 0 };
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

    if (embeddingDimension === "3d") {
      return {
        tooltip: {
          trigger: 'item',
          backgroundColor: GMCP_COLORS.surface,
          borderColor: `rgba(${GMCP_COLORS.primaryRgb}, 0.3)`,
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
            lineStyle: { color: `rgba(${GMCP_COLORS.primaryRgb}, 0.3)` }
          },
          axisPointer: {
            lineStyle: { color: `rgba(${GMCP_COLORS.primaryRgb}, 0.5)` }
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
          type: 'scatter3D' as unknown as 'scatter',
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
        backgroundColor: GMCP_COLORS.surface,
        borderColor: `rgba(${GMCP_COLORS.primaryRgb}, 0.3)`,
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

  // Responsive graph height
  const graphHeight = isMobile ? 320 : isTablet ? 420 : 580;

  return (
    <div className="min-h-screen relative overflow-hidden">
      {/* Background Effects - Simplified on mobile */}
      {!isMobile && (
        <div className="fixed inset-0 pointer-events-none">
          <AnimatedGrid opacity={0.015} color={`rgba(${GMCP_COLORS.primaryRgb}, VAR)`} animate={!isTablet} />
          <EnergyParticles count={isTablet ? 6 : 12} className="opacity-30" />
          {/* GMCP Gradient Overlay */}
          <div
            className="absolute inset-0"
            style={{
              background: `
                radial-gradient(ellipse 80% 50% at 20% 0%, rgba(${GMCP_COLORS.primaryRgb}, 0.08), transparent 50%),
                radial-gradient(ellipse 60% 40% at 80% 100%, rgba(${GMCP_COLORS.primaryRgb}, 0.05), transparent 50%)
              `
            }}
          />
        </div>
      )}

      <motion.div
        className={`relative z-10 ${isMobile ? 'p-3' : 'p-6'}`}
        variants={containerVariants}
        initial="hidden"
        animate="visible"
      >
        {/* Header */}
        <motion.div variants={itemVariants}>
          <PageHeader
            icon={<Network className="w-6 h-6" style={{ color: GMCP_COLORS.primary }} />}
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
                <motion.button
                  onClick={loadTopology}
                  disabled={loading}
                  className="btn-secondary btn-sm btn-icon"
                  whileHover={{ scale: 1.05, boxShadow: `0 0 20px ${GMCP_COLORS.glowSoft}` }}
                  whileTap={{ scale: 0.95 }}
                >
                  <RefreshCw className={`w-4 h-4 ${loading ? "animate-spin" : ""}`} style={{ color: loading ? GMCP_COLORS.primary : undefined }} />
                </motion.button>
              </div>
            }
          />
        </motion.div>

        {/* Search bar */}
        <motion.div
          variants={itemVariants}
          className={`panel-elevated rounded-xl mb-4 ${isMobile ? 'p-3 mb-3' : 'p-4 mb-6'}`}
          style={{
            borderColor: searchFocused ? GMCP_COLORS.primary : undefined,
            boxShadow: searchFocused ? `0 0 30px ${GMCP_COLORS.glowSoft}` : undefined,
            transition: 'all 0.3s ease'
          }}
        >
          <div className={`flex ${isMobile ? 'flex-col gap-2' : 'items-center gap-4'}`}>
            <div className="relative flex-1">
              <motion.div
                animate={{ scale: searchFocused ? 1.1 : 1 }}
                className={`absolute top-1/2 -translate-y-1/2 ${isMobile ? 'left-3' : 'left-4'}`}
              >
                <Search className={isMobile ? 'w-4 h-4' : 'w-5 h-5'} style={{ color: searchFocused ? GMCP_COLORS.primary : 'rgb(var(--grid-muted-rgb))' }} />
              </motion.div>
              <input
                type="text"
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                onFocus={() => setSearchFocused(true)}
                onBlur={() => setSearchFocused(false)}
                placeholder={t("searchPlaceholder")}
                className={`input w-full ${isMobile ? 'pl-9 text-sm' : 'pl-12'}`}
                style={{
                  borderColor: searchFocused ? GMCP_COLORS.primary : undefined,
                  fontSize: isMobile ? '16px' : undefined, // Prevent iOS zoom
                }}
              />
              <AnimatePresence>
                {searchTerm && (
                  <motion.button
                    initial={{ opacity: 0, scale: 0.8 }}
                    animate={{ opacity: 1, scale: 1 }}
                    exit={{ opacity: 0, scale: 0.8 }}
                    onClick={() => setSearchTerm("")}
                    className={`absolute top-1/2 -translate-y-1/2 p-1 rounded-full active:bg-grid-panel/50 ${isMobile ? 'right-3' : 'right-4 hover:bg-grid-panel/50'}`}
                  >
                    <X className={isMobile ? 'w-3.5 h-3.5' : 'w-4 h-4'} style={{ color: 'rgb(var(--grid-muted-rgb))' }} />
                  </motion.button>
                )}
              </AnimatePresence>
            </div>
            <div className={`flex items-center gap-2 font-mono text-grid-muted ${isMobile ? 'text-xs justify-center' : 'text-sm'}`}>
              <motion.span
                className={`rounded-lg bg-grid-surface border border-grid-border flex items-center gap-1.5 ${isMobile ? 'px-2 py-1' : 'px-3 py-1.5 gap-2'}`}
                whileHover={isMobile ? undefined : { borderColor: GMCP_COLORS.primary }}
              >
                <Activity className={isMobile ? 'w-3 h-3' : 'w-3.5 h-3.5'} style={{ color: GMCP_COLORS.primary }} />
                {topology?.nodes.length || 0} {t("nodes")}
              </motion.span>
              <motion.span
                className={`rounded-lg bg-grid-surface border border-grid-border flex items-center gap-1.5 ${isMobile ? 'px-2 py-1' : 'px-3 py-1.5 gap-2'}`}
                whileHover={isMobile ? undefined : { borderColor: GMCP_COLORS.primary }}
              >
                <Share2 className={isMobile ? 'w-3 h-3' : 'w-3.5 h-3.5'} style={{ color: GMCP_COLORS.primary }} />
                {topology?.edges.length || 0} {t("edges")}
              </motion.span>
            </div>
          </div>
        </motion.div>

        {/* Main content grid */}
        <div className={`grid gap-4 ${isMobile ? 'grid-cols-1' : isTablet ? 'grid-cols-1 gap-5' : 'grid-cols-12 gap-6'}`}>
          {/* Graph visualization - 80% width on desktop */}
          <motion.div variants={itemVariants} className={isMobile || isTablet ? '' : 'col-span-12 xl:col-span-9'}>
            <div
              className="panel-neural rounded-2xl relative overflow-hidden"
              style={{
                borderColor: `rgba(${GMCP_COLORS.primaryRgb}, 0.15)`,
                boxShadow: `0 4px 32px rgba(0, 0, 0, 0.35), inset 0 0 50px rgba(${GMCP_COLORS.primaryRgb}, 0.03), 0 0 0 1px rgba(${GMCP_COLORS.primaryRgb}, 0.08)`
              }}
            >
              {/* Floating toolbar */}
              <motion.div
                initial={{ opacity: 0, y: -20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.3 }}
                className="absolute top-4 left-4 z-20 flex items-center gap-3 px-4 py-2.5 rounded-xl border"
                style={{
                  background: `linear-gradient(135deg, ${GMCP_COLORS.surface}, rgba(20, 28, 44, 0.9))`,
                  borderColor: `rgba(${GMCP_COLORS.primaryRgb}, 0.2)`,
                  boxShadow: `0 8px 32px rgba(0, 0, 0, 0.4), 0 0 20px ${GMCP_COLORS.glowSoft}`
                }}
              >
                <motion.div
                  className="w-2 h-2 rounded-full"
                  style={{ backgroundColor: GMCP_COLORS.primary }}
                  animate={{
                    boxShadow: [
                      `0 0 5px ${GMCP_COLORS.glow}`,
                      `0 0 15px ${GMCP_COLORS.glow}`,
                      `0 0 5px ${GMCP_COLORS.glow}`
                    ]
                  }}
                  transition={{ duration: 2, repeat: Infinity }}
                />
                <h3 className="text-xs font-display font-bold text-grid-text uppercase tracking-wide">
                  {t("graphTitle")}
                </h3>
                <span className="text-2xs font-mono text-grid-dim ml-2">
                  {t("dragToMove")}
                </span>
              </motion.div>

              {/* SVG Graph */}
              <div className="relative overflow-hidden rounded-xl" style={{ height: graphHeight }}>
                {loading ? (
                  <div className="flex items-center justify-center h-full">
                    <motion.div
                      className="w-16 h-16 rounded-full border-2"
                      style={{ borderColor: `transparent ${GMCP_COLORS.primary} ${GMCP_COLORS.dim} transparent` }}
                      animate={{ rotate: 360 }}
                      transition={{ duration: 1, repeat: Infinity, ease: "linear" }}
                    />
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
                    {/* Enhanced Grid pattern */}
                    <defs>
                      <pattern id="gmcp-grid" width="40" height="40" patternUnits="userSpaceOnUse">
                        <path
                          d="M 40 0 L 0 0 0 40"
                          fill="none"
                          stroke={`rgba(${GMCP_COLORS.primaryRgb}, 0.05)`}
                          strokeWidth="0.5"
                        />
                      </pattern>
                      {/* Glow filter */}
                      <filter id="gmcp-glow" x="-50%" y="-50%" width="200%" height="200%">
                        <feGaussianBlur stdDeviation="4" result="blur" />
                        <feMerge>
                          <feMergeNode in="blur" />
                          <feMergeNode in="SourceGraphic" />
                        </feMerge>
                      </filter>
                      {/* Pulse filter for selected nodes */}
                      <filter id="pulse-glow" x="-100%" y="-100%" width="300%" height="300%">
                        <feGaussianBlur stdDeviation="6" result="blur" />
                        <feMerge>
                          <feMergeNode in="blur" />
                          <feMergeNode in="blur" />
                          <feMergeNode in="SourceGraphic" />
                        </feMerge>
                      </filter>
                      {/* Edge gradient */}
                      <linearGradient id="edge-gradient-gmcp" x1="0%" y1="0%" x2="100%" y2="0%">
                        <stop offset="0%" stopColor={GMCP_COLORS.dim} stopOpacity="0.3" />
                        <stop offset="50%" stopColor={GMCP_COLORS.primary} stopOpacity="0.6" />
                        <stop offset="100%" stopColor={GMCP_COLORS.dim} stopOpacity="0.3" />
                      </linearGradient>
                      <linearGradient id="edge-gradient-power" x1="0%" y1="0%" x2="100%" y2="0%">
                        <stop offset="0%" stopColor="#00ff91" stopOpacity="0.3" />
                        <stop offset="50%" stopColor="#00ffd0" stopOpacity="0.7" />
                        <stop offset="100%" stopColor="#00ff91" stopOpacity="0.3" />
                      </linearGradient>
                      <linearGradient id="edge-gradient-path" x1="0%" y1="0%" x2="100%" y2="0%">
                        <stop offset="0%" stopColor="#ffc800" stopOpacity="0.5" />
                        <stop offset="50%" stopColor="#ffe066" stopOpacity="0.9" />
                        <stop offset="100%" stopColor="#ffc800" stopOpacity="0.5" />
                      </linearGradient>
                    </defs>
                    <rect width="100%" height="100%" fill="url(#gmcp-grid)" />

                    {/* Edges with gradient */}
                    {activeLayers.edges && graphEdges.map((edge) => {
                      const source = getNodePosition(edge.source);
                      const target = getNodePosition(edge.target);
                      const onPath = isEdgeOnPath(edge.source, edge.target);

                      const gradientId = onPath
                        ? "url(#edge-gradient-path)"
                        : edge.data.type === "feeds"
                        ? "url(#edge-gradient-power)"
                        : "url(#edge-gradient-gmcp)";

                      const strokeWidth = onPath ? 4 : edge.data.type === "feeds" ? 2.5 : 2;

                      return (
                        <g key={`${edge.source}-${edge.target}`}>
                          {/* Glow layer */}
                          <line
                            x1={source.x}
                            y1={source.y}
                            x2={target.x}
                            y2={target.y}
                            stroke={onPath ? "#ffc800" : edge.data.type === "feeds" ? "#00ff91" : GMCP_COLORS.primary}
                            strokeWidth={strokeWidth + 4}
                            opacity={0.15}
                            strokeLinecap="round"
                          />
                          {/* Main line */}
                          <line
                            x1={source.x}
                            y1={source.y}
                            x2={target.x}
                            y2={target.y}
                            stroke={gradientId}
                            strokeWidth={strokeWidth}
                            filter="url(#gmcp-glow)"
                            strokeDasharray={edge.data.status === "open" ? "8,4" : undefined}
                            strokeLinecap="round"
                          />
                          {/* Arrow */}
                          <polygon
                            points={`0,-5 10,0 0,5`}
                            fill={onPath ? "#ffc800" : edge.data.type === "feeds" ? "#00ff91" : GMCP_COLORS.primary}
                            opacity={0.8}
                            transform={`translate(${(source.x + target.x) / 2}, ${(source.y + target.y) / 2}) rotate(${Math.atan2(target.y - source.y, target.x - source.x) * 180 / Math.PI})`}
                          />
                        </g>
                      );
                    })}

                    {/* Nodes */}
                    {activeLayers.nodes && graphNodes.map((node) => {
                      const style = getNodeStyle(node.data.type, node.data.status);
                      const isSelected = selectedNode?.id === node.id;
                      const isHovered = hoveredNode === node.id;
                      const onPath = isNodeOnPath(node.id);
                      const isPathEndpoint = node.id === pathStartNode || node.id === pathEndNode;
                      const isSearchMatch = isNodeHighlighted(node.id);

                      return (
                        <g
                          key={node.id}
                          transform={`translate(${node.x}, ${node.y})`}
                          onMouseDown={(e) => handleNodeMouseDown(e, node.id)}
                          onMouseEnter={() => setHoveredNode(node.id)}
                          onMouseLeave={() => setHoveredNode(null)}
                          onClick={() => handleNodeClick(node.data)}
                          className="cursor-pointer"
                          style={{ transition: 'transform 0.2s ease' }}
                        >
                          {/* Outer pulse ring for selected/path nodes */}
                          {(isSelected || isPathEndpoint || isSearchMatch) && (
                            <>
                              <circle
                                r={42}
                                fill="transparent"
                                stroke={isPathEndpoint ? "#ffc800" : isSearchMatch ? GMCP_COLORS.primary : style.color}
                                strokeWidth={1}
                                opacity={0.3}
                              >
                                <animate
                                  attributeName="r"
                                  values="38;48;38"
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
                                r={50}
                                fill="transparent"
                                stroke={isPathEndpoint ? "#ffc800" : isSearchMatch ? GMCP_COLORS.primary : style.color}
                                strokeWidth={0.5}
                                opacity={0.2}
                              >
                                <animate
                                  attributeName="r"
                                  values="45;58;45"
                                  dur="2s"
                                  repeatCount="indefinite"
                                  begin="0.3s"
                                />
                                <animate
                                  attributeName="opacity"
                                  values="0.2;0;0.2"
                                  dur="2s"
                                  repeatCount="indefinite"
                                  begin="0.3s"
                                />
                              </circle>
                            </>
                          )}

                          {/* Glow ring */}
                          <circle
                            r={isSelected || isPathEndpoint || isHovered ? 35 : onPath ? 32 : 28}
                            fill="transparent"
                            stroke={isPathEndpoint ? "#ffc800" : onPath ? "#ffa500" : style.color}
                            strokeWidth={isSelected || isPathEndpoint ? 2 : onPath ? 1.5 : 1}
                            opacity={isSelected || onPath || isHovered ? 0.6 : 0.2}
                            style={{ transition: 'all 0.3s ease' }}
                          />

                          {/* Node background glow */}
                          <circle
                            r={26}
                            fill={style.glow}
                            opacity={isSelected || isHovered ? 0.4 : 0.2}
                            filter="url(#gmcp-glow)"
                          />

                          {/* Node circle */}
                          <circle
                            r={24}
                            fill={GMCP_COLORS.surface}
                            stroke={isPathEndpoint ? "#ffc800" : onPath ? "#ffa500" : style.color}
                            strokeWidth={isPathEndpoint ? 3 : isSelected ? 2.5 : 2}
                            filter={isSelected ? "url(#pulse-glow)" : "url(#gmcp-glow)"}
                            style={{ transition: 'all 0.3s ease' }}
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
                          {activeLayers.labels && (
                            <text
                              y={38}
                              textAnchor="middle"
                              fontSize={10}
                              fontFamily="Exo 2"
                              fontWeight={600}
                              fill={isSelected || isHovered ? "rgba(235, 245, 255, 1)" : "rgba(235, 245, 255, 0.85)"}
                              style={{
                                textShadow: isSelected || isHovered ? `0 0 10px ${style.glow}` : 'none',
                                transition: 'all 0.3s ease'
                              }}
                            >
                              {node.data.name}
                            </text>
                          )}
                        </g>
                      );
                    })}
                  </svg>
                )}

                {/* Zoom Controls */}
                <motion.div
                  initial={{ opacity: 0, x: 20 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: 0.4 }}
                  className={`absolute z-20 flex flex-col gap-1.5 ${isMobile ? 'top-2 right-2' : 'top-4 right-4 gap-2'}`}
                >
                  {[
                    { icon: ZoomIn, action: () => setZoom(Math.min(zoom * 1.2, 3)), title: t("zoomIn") },
                    { icon: ZoomOut, action: () => setZoom(Math.max(zoom / 1.2, 0.3)), title: t("zoomOut") },
                    { icon: RotateCcw, action: () => { setZoom(1); setViewportOffset({ x: 0, y: 0 }); }, title: t("resetView") },
                  ].map(({ icon: Icon, action, title }, idx) => (
                    <motion.button
                      key={title}
                      onClick={action}
                      className={`rounded-lg border flex items-center justify-center text-grid-muted ${isMobile ? 'w-8 h-8' : 'w-9 h-9'}`}
                      style={{
                        background: GMCP_COLORS.surface,
                        borderColor: `rgba(${GMCP_COLORS.primaryRgb}, 0.2)`,
                      }}
                      whileHover={isMobile ? undefined : {
                        borderColor: GMCP_COLORS.primary,
                        color: GMCP_COLORS.primary,
                        boxShadow: `0 0 15px ${GMCP_COLORS.glowSoft}`
                      }}
                      whileTap={{ scale: 0.95 }}
                      initial={{ opacity: 0, y: -10 }}
                      animate={{ opacity: 1, y: 0 }}
                      transition={{ delay: 0.5 + idx * 0.1 }}
                      title={title}
                    >
                      <Icon className={isMobile ? 'w-3.5 h-3.5' : 'w-4 h-4'} />
                    </motion.button>
                  ))}

                  {/* Layers toggle */}
                  <motion.button
                    onClick={() => setShowLayers(!showLayers)}
                    className={`w-9 h-9 rounded-lg border flex items-center justify-center transition-colors`}
                    style={{
                      background: showLayers ? `rgba(${GMCP_COLORS.primaryRgb}, 0.15)` : GMCP_COLORS.surface,
                      borderColor: showLayers ? GMCP_COLORS.primary : `rgba(${GMCP_COLORS.primaryRgb}, 0.2)`,
                      color: showLayers ? GMCP_COLORS.primary : 'rgb(var(--grid-muted-rgb))',
                    }}
                    whileHover={{ boxShadow: `0 0 15px ${GMCP_COLORS.glowSoft}` }}
                    whileTap={{ scale: 0.95 }}
                    title={t("layers")}
                  >
                    <Layers className="w-4 h-4" />
                  </motion.button>

                  {/* Minimap toggle */}
                  <motion.button
                    onClick={() => setShowMinimap(!showMinimap)}
                    className={`w-9 h-9 rounded-lg border flex items-center justify-center transition-colors`}
                    style={{
                      background: showMinimap ? `rgba(${GMCP_COLORS.primaryRgb}, 0.15)` : GMCP_COLORS.surface,
                      borderColor: showMinimap ? GMCP_COLORS.primary : `rgba(${GMCP_COLORS.primaryRgb}, 0.2)`,
                      color: showMinimap ? GMCP_COLORS.primary : 'rgb(var(--grid-muted-rgb))',
                    }}
                    whileHover={{ boxShadow: `0 0 15px ${GMCP_COLORS.glowSoft}` }}
                    whileTap={{ scale: 0.95 }}
                    title={t("minimap")}
                  >
                    <Map className="w-4 h-4" />
                  </motion.button>
                </motion.div>

                {/* Layers Panel */}
                <AnimatePresence>
                  {showLayers && (
                    <motion.div
                      initial={{ opacity: 0, x: 20, scale: 0.95 }}
                      animate={{ opacity: 1, x: 0, scale: 1 }}
                      exit={{ opacity: 0, x: 20, scale: 0.95 }}
                      className="absolute top-4 right-16 z-20 p-4 rounded-xl border"
                      style={{
                        background: GMCP_COLORS.surface,
                        borderColor: `rgba(${GMCP_COLORS.primaryRgb}, 0.2)`,
                        boxShadow: `0 8px 32px rgba(0, 0, 0, 0.4)`
                      }}
                    >
                      <div className="text-xs font-display font-bold text-grid-text uppercase tracking-wide mb-3">
                        {t("layers")}
                      </div>
                      <div className="space-y-2">
                        {Object.entries(activeLayers).map(([key, value]) => (
                          <label key={key} className="flex items-center gap-2 cursor-pointer group">
                            <div
                              className={`w-4 h-4 rounded border flex items-center justify-center transition-all ${
                                value ? 'border-transparent' : 'border-grid-border'
                              }`}
                              style={{
                                background: value ? GMCP_COLORS.primary : 'transparent',
                              }}
                              onClick={() => setActiveLayers(prev => ({ ...prev, [key]: !value }))}
                            >
                              {value && <span className="text-grid-bg text-xs">✓</span>}
                            </div>
                            <span className="text-xs text-grid-muted group-hover:text-grid-text transition-colors capitalize">
                              {key}
                            </span>
                          </label>
                        ))}
                      </div>
                    </motion.div>
                  )}
                </AnimatePresence>

                {/* Minimap */}
                <AnimatePresence>
                  {showMinimap && (
                    <motion.div
                      initial={{ opacity: 0, y: 20, scale: 0.9 }}
                      animate={{ opacity: 1, y: 0, scale: 1 }}
                      exit={{ opacity: 0, y: 20, scale: 0.9 }}
                      className="absolute bottom-4 right-4 z-20 p-2 rounded-xl border"
                      style={{
                        background: GMCP_COLORS.surface,
                        borderColor: `rgba(${GMCP_COLORS.primaryRgb}, 0.2)`,
                        boxShadow: `0 8px 32px rgba(0, 0, 0, 0.4), 0 0 20px ${GMCP_COLORS.glowSoft}`
                      }}
                    >
                      <div className="text-2xs font-mono text-grid-dim mb-1 text-center">{t("minimap")}</div>
                      <svg
                        ref={minimapRef}
                        width="150"
                        height="100"
                        className="cursor-pointer rounded-lg"
                        onClick={(e) => {
                          const rect = (e.target as SVGSVGElement).getBoundingClientRect();
                          const x = ((e.clientX - rect.left) / 150) * 800 - 400;
                          const y = ((e.clientY - rect.top) / 100) * 580 - 290;
                          setViewportOffset({ x: -x, y: -y });
                        }}
                        style={{ background: "rgba(5, 8, 15, 0.8)" }}
                      >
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
                              stroke={`rgba(${GMCP_COLORS.primaryRgb}, 0.3)`}
                              strokeWidth={1}
                            />
                          );
                        })}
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
                        <rect
                          x={Math.max(0, ((-viewportOffset.x + 400) / zoom - 400) * (150 / 800))}
                          y={Math.max(0, ((-viewportOffset.y + 290) / zoom - 290) * (100 / 580))}
                          width={Math.min(150, (800 / zoom) * (150 / 800))}
                          height={Math.min(100, (580 / zoom) * (100 / 580))}
                          fill="none"
                          stroke={GMCP_COLORS.primary}
                          strokeWidth={1}
                          strokeDasharray="3,2"
                        />
                      </svg>
                      <div className="text-2xs font-mono text-grid-dim text-center mt-1">
                        {Math.round(zoom * 100)}%
                      </div>
                    </motion.div>
                  )}
                </AnimatePresence>

                {/* Hovered Node Info Card */}
                <AnimatePresence>
                  {hoveredNode && !selectedNode && (
                    <motion.div
                      initial={{ opacity: 0, y: 10, scale: 0.95 }}
                      animate={{ opacity: 1, y: 0, scale: 1 }}
                      exit={{ opacity: 0, y: 10, scale: 0.95 }}
                      className="absolute bottom-4 left-4 z-20 p-4 rounded-xl border max-w-xs"
                      style={{
                        background: GMCP_COLORS.surface,
                        borderColor: `rgba(${GMCP_COLORS.primaryRgb}, 0.3)`,
                        boxShadow: `0 8px 32px rgba(0, 0, 0, 0.4), 0 0 20px ${GMCP_COLORS.glowSoft}`
                      }}
                    >
                      {(() => {
                        const node = topology?.nodes.find(n => n.id === hoveredNode);
                        if (!node) return null;
                        const style = getNodeStyle(node.type, node.status);
                        return (
                          <>
                            <div className="flex items-center gap-2 mb-2">
                              <span className="text-lg">{style.icon}</span>
                              <span className="text-sm font-bold text-grid-text">{node.name}</span>
                            </div>
                            <div className="grid grid-cols-2 gap-2 text-xs">
                              <div className="text-grid-muted">Type:</div>
                              <div className="text-grid-text font-mono">{node.type}</div>
                              <div className="text-grid-muted">Voltage:</div>
                              <div style={{ color: GMCP_COLORS.primary }} className="font-mono">{node.voltageLevel}</div>
                            </div>
                          </>
                        );
                      })()}
                    </motion.div>
                  )}
                </AnimatePresence>
              </div>
            </div>
          </motion.div>

          {/* Side panels */}
          <div className={`space-y-4 ${isMobile ? '' : isTablet ? 'grid grid-cols-2 gap-4 space-y-0' : 'col-span-12 xl:col-span-3 space-y-6'}`}>
            {/* Node details */}
            <motion.div
              variants={itemVariants}
              className="panel-elevated p-5 rounded-xl"
              style={{
                borderColor: selectedNode ? GMCP_COLORS.primary : undefined,
                boxShadow: selectedNode ? `0 0 30px ${GMCP_COLORS.glowSoft}` : undefined,
              }}
            >
              <div className="flex items-center gap-2 mb-4">
                <Zap className="w-5 h-5" style={{ color: GMCP_COLORS.primary }} />
                <h3 className="text-sm font-display font-bold text-grid-text">
                  {selectedNode ? t("nodeDetails") : t("selectNode")}
                </h3>
              </div>
              <AnimatePresence mode="wait">
                {selectedNode ? (
                  <motion.div
                    key={selectedNode.id}
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    exit={{ opacity: 0, y: -10 }}
                    className="space-y-3"
                  >
                    <div>
                      <div className="text-2xs font-mono text-grid-dim uppercase tracking-widest mb-1">
                        {t("name")}
                      </div>
                      <div className="text-base font-bold" style={{ color: GMCP_COLORS.primary }}>
                        {selectedNode.name}
                      </div>
                    </div>
                    <div className="grid grid-cols-2 gap-3">
                      <PropertyBox label={t("type")} value={selectedNode.type} />
                      <PropertyBox label={t("status")} value={selectedNode.status} />
                      <PropertyBox label={t("voltage")} value={selectedNode.voltageLevel} />
                      <PropertyBox label={t("nodeId")} value={selectedNode.id} />
                    </div>
                    <div className="divider my-3" style={{ background: `linear-gradient(90deg, transparent, rgba(${GMCP_COLORS.primaryRgb}, 0.3), transparent)` }} />
                    <div>
                      <div className="text-2xs font-mono text-grid-dim uppercase tracking-widest mb-2">
                        {t("properties")}
                      </div>
                      <div className="space-y-1">
                        {Object.entries(selectedNode.properties).map(([key, value]) => (
                          <motion.div
                            key={key}
                            className="flex justify-between text-xs p-2 rounded-lg"
                            initial={{ opacity: 0, x: -10 }}
                            animate={{ opacity: 1, x: 0 }}
                            style={{ background: `rgba(${GMCP_COLORS.primaryRgb}, 0.05)` }}
                          >
                            <span className="text-grid-muted font-mono">{key}:</span>
                            <span className="font-semibold" style={{ color: GMCP_COLORS.primary }}>{String(value)}</span>
                          </motion.div>
                        ))}
                      </div>
                    </div>
                  </motion.div>
                ) : (
                  <motion.div
                    key="empty"
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    exit={{ opacity: 0 }}
                    className="text-center py-8 text-grid-dim"
                  >
                    <motion.div
                      className="text-3xl mb-2"
                      animate={{ y: [0, -5, 0] }}
                      transition={{ duration: 2, repeat: Infinity }}
                    >
                      👆
                    </motion.div>
                    <div className="text-sm">{t("clickNodeToView")}</div>
                  </motion.div>
                )}
              </AnimatePresence>
            </motion.div>

            {/* Link predictions */}
            <AnimatePresence>
              {showPredictions && (
                <motion.div
                  variants={itemVariants}
                  initial={{ opacity: 0, height: 0 }}
                  animate={{ opacity: 1, height: 'auto' }}
                  exit={{ opacity: 0, height: 0 }}
                  className="panel-elevated p-5 rounded-xl overflow-hidden"
                >
                  <div className="flex items-center gap-2 mb-4">
                    <span className="text-lg">🔮</span>
                    <h3 className="text-sm font-display font-bold text-grid-text">
                      {t("linkPredictions")}
                    </h3>
                    <span className="badge-gmcp ml-auto">
                      {filteredPredictions.length}/{linkPredictions.length}
                    </span>
                  </div>

                  {/* Confidence Threshold Slider */}
                  <div className="mb-4 p-3 rounded-lg border" style={{
                    background: `rgba(${GMCP_COLORS.primaryRgb}, 0.05)`,
                    borderColor: `rgba(${GMCP_COLORS.primaryRgb}, 0.15)`
                  }}>
                    <div className="flex items-center justify-between mb-2">
                      <span className="text-xs font-mono text-grid-muted">
                        {t("confidenceThreshold")}
                      </span>
                      <span className="text-xs font-bold" style={{ color: GMCP_COLORS.primary }}>
                        {(confidenceThreshold * 100).toFixed(0)}%
                      </span>
                    </div>
                    <input
                      type="range"
                      min="0"
                      max="100"
                      value={confidenceThreshold * 100}
                      onChange={(e) => setConfidenceThreshold(Number(e.target.value) / 100)}
                      className="w-full h-2 rounded-lg appearance-none cursor-pointer"
                      style={{
                        background: `linear-gradient(to right, ${GMCP_COLORS.primary} 0%, ${GMCP_COLORS.primary} ${confidenceThreshold * 100}%, rgba(32, 45, 68, 0.5) ${confidenceThreshold * 100}%, rgba(32, 45, 68, 0.5) 100%)`
                      }}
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
                        <motion.div
                          key={idx}
                          initial={{ opacity: 0, x: -10 }}
                          animate={{ opacity: 1, x: 0 }}
                          transition={{ delay: idx * 0.1 }}
                          className="p-3 rounded-lg border"
                          style={{
                            background: `rgba(${GMCP_COLORS.primaryRgb}, 0.05)`,
                            borderColor: `rgba(${GMCP_COLORS.primaryRgb}, 0.15)`
                          }}
                        >
                          <div className="flex items-center justify-between mb-2">
                            <span className="text-xs font-mono text-grid-muted flex items-center gap-1">
                              {pred.source}
                              <ChevronRight className="w-3 h-3" style={{ color: GMCP_COLORS.primary }} />
                              {pred.target}
                            </span>
                            <span
                              className={`badge ${
                                pred.probability > 0.85
                                  ? "badge-success"
                                  : pred.probability > 0.7
                                  ? "badge-gmcp"
                                  : "badge-warning"
                              }`}
                            >
                              {(pred.probability * 100).toFixed(0)}%
                            </span>
                          </div>
                          <div className="progress-track h-1.5">
                            <motion.div
                              className="h-full rounded-full"
                              style={{
                                background: `linear-gradient(90deg, ${GMCP_COLORS.dim}, ${GMCP_COLORS.primary})`,
                                boxShadow: `0 0 10px ${GMCP_COLORS.glow}`
                              }}
                              initial={{ width: 0 }}
                              animate={{ width: `${pred.probability * 100}%` }}
                              transition={{ duration: 0.5, delay: idx * 0.1 }}
                            />
                          </div>
                        </motion.div>
                      ))
                    )}
                  </div>
                </motion.div>
              )}
            </AnimatePresence>

            {/* Search results */}
            <AnimatePresence>
              {searchTerm && (
                <motion.div
                  initial={{ opacity: 0, height: 0 }}
                  animate={{ opacity: 1, height: 'auto' }}
                  exit={{ opacity: 0, height: 0 }}
                  className="panel-elevated p-5 rounded-xl overflow-hidden"
                >
                  <div className="flex items-center gap-2 mb-4">
                    <Search className="w-5 h-5" style={{ color: GMCP_COLORS.primary }} />
                    <h3 className="text-sm font-display font-bold text-grid-text">
                      {t("searchResults")}
                    </h3>
                    <span className="badge-gmcp">{filteredNodes.length}</span>
                  </div>
                  <div className="space-y-1 max-h-[200px] overflow-y-auto scrollbar-thin">
                    {filteredNodes.map((node, idx) => (
                      <motion.button
                        key={node.id}
                        initial={{ opacity: 0, x: -10 }}
                        animate={{ opacity: 1, x: 0 }}
                        transition={{ delay: idx * 0.05 }}
                        onClick={() => setSelectedNode(node)}
                        className="w-full text-left p-3 rounded-lg transition-all duration-200 border"
                        style={{
                          background: selectedNode?.id === node.id ? `rgba(${GMCP_COLORS.primaryRgb}, 0.1)` : 'transparent',
                          borderColor: selectedNode?.id === node.id ? GMCP_COLORS.primary : 'transparent'
                        }}
                        whileHover={{
                          background: `rgba(${GMCP_COLORS.primaryRgb}, 0.1)`,
                          x: 4
                        }}
                      >
                        <div className="font-semibold text-grid-text text-sm">{node.name}</div>
                        <div className="text-xs text-grid-muted font-mono">{node.type}</div>
                      </motion.button>
                    ))}
                  </div>
                </motion.div>
              )}
            </AnimatePresence>

            {/* GNN Embedding Visualization */}
            <motion.div variants={itemVariants} className="panel-elevated p-5 rounded-xl">
              <div className="flex items-center justify-between mb-4">
                <div className="flex items-center gap-2">
                  <span className="text-lg">🧠</span>
                  <h3 className="text-sm font-display font-bold text-grid-text">
                    {t("gnnEmbeddings")}
                  </h3>
                </div>
                <span className="badge-gmcp text-2xs">
                  {embeddingDimension === "3d" ? t("projection3D") : t("projection2D")}
                </span>
              </div>

              {/* Embedding Controls */}
              <div className="flex flex-wrap gap-2 mb-4">
                <div className="flex items-center gap-1 p-1 rounded-lg border" style={{
                  background: `rgba(${GMCP_COLORS.primaryRgb}, 0.05)`,
                  borderColor: `rgba(${GMCP_COLORS.primaryRgb}, 0.15)`
                }}>
                  {["2d", "3d"].map((dim) => (
                    <motion.button
                      key={dim}
                      onClick={() => setEmbeddingDimension(dim as "2d" | "3d")}
                      className={`px-2 py-1 text-2xs font-mono rounded transition-all`}
                      style={{
                        background: embeddingDimension === dim ? `rgba(${GMCP_COLORS.primaryRgb}, 0.2)` : 'transparent',
                        color: embeddingDimension === dim ? GMCP_COLORS.primary : 'rgb(var(--grid-muted-rgb))',
                        borderWidth: embeddingDimension === dim ? 1 : 0,
                        borderColor: `rgba(${GMCP_COLORS.primaryRgb}, 0.4)`,
                      }}
                      whileHover={{ color: GMCP_COLORS.primary }}
                    >
                      {dim.toUpperCase()}
                    </motion.button>
                  ))}
                </div>

                <select
                  value={embeddingAlgorithm}
                  onChange={(e) => setEmbeddingAlgorithm(e.target.value as "tsne" | "umap" | "pca")}
                  className="px-2 py-1 text-2xs font-mono rounded text-grid-text focus:outline-none"
                  style={{
                    background: `rgba(${GMCP_COLORS.primaryRgb}, 0.05)`,
                    borderWidth: 1,
                    borderColor: `rgba(${GMCP_COLORS.primaryRgb}, 0.15)`,
                  }}
                >
                  <option value="tsne">t-SNE</option>
                  <option value="umap">UMAP</option>
                  <option value="pca">PCA</option>
                </select>
              </div>

              <div className="h-[200px] rounded-lg overflow-hidden" style={{
                border: `1px solid rgba(${GMCP_COLORS.primaryRgb}, 0.1)`
              }}>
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
            </motion.div>

            {/* Legend */}
            <motion.div variants={itemVariants} className="panel-elevated p-5 rounded-xl">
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
                ].map(({ type, labelKey }, idx) => {
                  const style = getNodeStyle(type, "normal");
                  return (
                    <motion.div
                      key={type}
                      className="flex items-center gap-2 p-2 rounded-lg"
                      initial={{ opacity: 0, x: -10 }}
                      animate={{ opacity: 1, x: 0 }}
                      transition={{ delay: idx * 0.05 }}
                      whileHover={{
                        background: `rgba(${GMCP_COLORS.primaryRgb}, 0.1)`,
                        x: 2
                      }}
                    >
                      <span>{style.icon}</span>
                      <span className="text-grid-muted">{t(labelKey)}</span>
                    </motion.div>
                  );
                })}
              </div>
            </motion.div>

            {/* Path Finder */}
            <motion.div variants={itemVariants} className="panel-elevated p-5 rounded-xl">
              <div className="flex items-center gap-2 mb-4">
                <span className="text-lg">🛤️</span>
                <h3 className="text-sm font-display font-bold text-grid-text">{t("pathFinder")}</h3>
              </div>
              <div className="space-y-3">
                <div>
                  <label className="text-2xs font-mono text-grid-dim uppercase tracking-widest mb-1 block">
                    {t("startNode")}
                  </label>
                  <select
                    value={pathStartNode || ""}
                    onChange={(e) => setPathStartNode(e.target.value || null)}
                    className="input w-full text-sm"
                    style={{
                      borderColor: pathStartNode ? GMCP_COLORS.primary : undefined
                    }}
                  >
                    <option value="">{t("selectStartNode")}</option>
                    {topology?.nodes.map((node) => (
                      <option key={node.id} value={node.id}>
                        {node.name} ({node.type})
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="text-2xs font-mono text-grid-dim uppercase tracking-widest mb-1 block">
                    {t("endNode")}
                  </label>
                  <select
                    value={pathEndNode || ""}
                    onChange={(e) => setPathEndNode(e.target.value || null)}
                    className="input w-full text-sm"
                    style={{
                      borderColor: pathEndNode ? GMCP_COLORS.primary : undefined
                    }}
                  >
                    <option value="">{t("selectEndNode")}</option>
                    {topology?.nodes.map((node) => (
                      <option key={node.id} value={node.id}>
                        {node.name} ({node.type})
                      </option>
                    ))}
                  </select>
                </div>

                <AnimatePresence>
                  {highlightedPath.length > 0 && (
                    <motion.div
                      initial={{ opacity: 0, y: 10 }}
                      animate={{ opacity: 1, y: 0 }}
                      exit={{ opacity: 0, y: -10 }}
                      className="p-3 rounded-lg"
                      style={{
                        background: `rgba(${GMCP_COLORS.primaryRgb}, 0.1)`,
                        border: `1px solid rgba(${GMCP_COLORS.primaryRgb}, 0.3)`
                      }}
                    >
                      <div className="text-2xs font-mono text-grid-dim uppercase tracking-widest mb-2">
                        {t("pathFound", { count: highlightedPath.length })}
                      </div>
                      <div className="flex flex-wrap gap-1 items-center">
                        {highlightedPath.map((nodeId, idx) => {
                          const node = topology?.nodes.find((n) => n.id === nodeId);
                          return (
                            <motion.span
                              key={nodeId}
                              className="flex items-center gap-1"
                              initial={{ opacity: 0, scale: 0.8 }}
                              animate={{ opacity: 1, scale: 1 }}
                              transition={{ delay: idx * 0.1 }}
                            >
                              <span className="badge-gmcp text-2xs">{node?.name || nodeId}</span>
                              {idx < highlightedPath.length - 1 && (
                                <ChevronRight className="w-3 h-3" style={{ color: GMCP_COLORS.primary }} />
                              )}
                            </motion.span>
                          );
                        })}
                      </div>
                    </motion.div>
                  )}
                </AnimatePresence>

                {pathStartNode && pathEndNode && highlightedPath.length === 0 && (
                  <motion.div
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    className="p-3 rounded-lg bg-grid-bg/40 border border-grid-error/30 text-center"
                  >
                    <span className="text-xs text-grid-error">{t("noPathFound")}</span>
                  </motion.div>
                )}

                {(pathStartNode || pathEndNode) && (
                  <motion.button
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    onClick={clearPathSelection}
                    className="btn-secondary btn-sm w-full"
                    whileHover={{ borderColor: GMCP_COLORS.primary }}
                  >
                    {t("clearSelection")}
                  </motion.button>
                )}
              </div>
            </motion.div>
          </div>
        </div>
      </motion.div>
    </div>
  );
}

// ══════════════════════════════════════════════════════════════════════════════
// Sub-components
// ══════════════════════════════════════════════════════════════════════════════

function PropertyBox({ label, value }: { label: string; value: string }) {
  return (
    <motion.div
      className="p-2.5 rounded-lg border"
      style={{
        background: `rgba(${GMCP_COLORS.primaryRgb}, 0.05)`,
        borderColor: `rgba(${GMCP_COLORS.primaryRgb}, 0.1)`
      }}
      whileHover={{
        borderColor: `rgba(${GMCP_COLORS.primaryRgb}, 0.3)`,
        background: `rgba(${GMCP_COLORS.primaryRgb}, 0.08)`
      }}
    >
      <div className="text-2xs font-mono text-grid-dim uppercase tracking-widest mb-0.5">
        {label}
      </div>
      <div className="text-sm font-semibold truncate" style={{ color: GMCP_COLORS.primary }}>
        {value}
      </div>
    </motion.div>
  );
}
