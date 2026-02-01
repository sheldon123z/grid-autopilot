/**
 * TopologyOverlay Component for Consistency Checker
 * SVG visualization of topology nodes and edges with issue highlighting
 */

import { useState, useCallback, memo } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { MapPin } from "lucide-react";
import { AnimatedGrid } from "../../components/effects";
import type { Discrepancy, TopologyNode, TopologyEdge, SeverityLevel } from "./types";
import { itemVariants, severityConfig } from "./types";

// Mock topology data
const mockTopologyNodes: TopologyNode[] = [
  { id: "SUB-EAST", label: "东风变", x: 80, y: 100, type: "substation" },
  { id: "SUB-WEST", label: "西风变", x: 350, y: 100, type: "substation" },
  { id: "SUB-NORTH", label: "北风变", x: 215, y: 40, type: "substation" },
  { id: "BUS-220-A", label: "220kV-A母", x: 80, y: 180, type: "bus", hasIssue: true, severity: "critical" },
  { id: "BUS-110-I", label: "110kV-I母", x: 350, y: 180, type: "bus" },
  { id: "BUS-110-II", label: "110kV-II母", x: 420, y: 220, type: "bus", hasIssue: true, severity: "minor" },
  { id: "CB-220-01", label: "CB-01", x: 150, y: 180, type: "breaker", hasIssue: true, severity: "critical" },
  { id: "TRANS-T2", label: "T2主变", x: 215, y: 140, type: "transformer", hasIssue: true, severity: "minor" },
  { id: "BS-110-02", label: "BS-02", x: 385, y: 200, type: "breaker", hasIssue: true, severity: "minor" },
  { id: "L-110-05", label: "L-05线", x: 280, y: 70, type: "line", hasIssue: true, severity: "major" },
];

const mockTopologyEdges: TopologyEdge[] = [
  { source: "SUB-EAST", target: "BUS-220-A" },
  { source: "BUS-220-A", target: "CB-220-01" },
  { source: "CB-220-01", target: "TRANS-T2" },
  { source: "TRANS-T2", target: "SUB-NORTH" },
  { source: "SUB-NORTH", target: "L-110-05", hasIssue: true },
  { source: "L-110-05", target: "SUB-WEST", hasIssue: true },
  { source: "SUB-WEST", target: "BUS-110-I" },
  { source: "BUS-110-I", target: "BS-110-02" },
  { source: "BS-110-02", target: "BUS-110-II" },
];

interface TopologyOverlayProps {
  discrepancies: Discrepancy[];
  onNodeClick: (entityIds: string[]) => void;
}

export const TopologyOverlay = memo(function TopologyOverlay({
  discrepancies,
  onNodeClick,
}: TopologyOverlayProps): JSX.Element {
  const [hoveredNode, setHoveredNode] = useState<string | null>(null);

  const getNodeColor = useCallback((node: TopologyNode): string => {
    if (!node.hasIssue) return "#00ffd0";
    return severityConfig[node.severity as SeverityLevel]?.color || "#00ffd0";
  }, []);

  const getNodeShape = useCallback((type: TopologyNode["type"]) => {
    switch (type) {
      case "substation": return { shape: "rect", w: 60, h: 30 };
      case "bus": return { shape: "rect", w: 50, h: 12 };
      case "breaker": return { shape: "circle", r: 12 };
      case "transformer": return { shape: "polygon", points: "0,-18 15,12 -15,12" };
      case "line": return { shape: "rect", w: 40, h: 10 };
      default: return { shape: "circle", r: 10 };
    }
  }, []);

  const handleNodeClick = useCallback((node: TopologyNode) => {
    if (node.hasIssue) {
      const relatedDiscrepancies = discrepancies.filter((d) =>
        d.affectedEntities.includes(node.id)
      );
      if (relatedDiscrepancies.length > 0) {
        onNodeClick(relatedDiscrepancies[0].affectedEntities);
      }
    }
  }, [discrepancies, onNodeClick]);

  const getSeverityLabel = (severity: SeverityLevel | undefined): string => {
    if (!severity) return "提示";
    return severityConfig[severity]?.label || "提示";
  };

  return (
    <motion.div
      variants={itemVariants}
      className="relative p-5 rounded-xl bg-grid-surface/50 border border-[#00ffd0]/20 backdrop-blur-sm overflow-hidden"
    >
      <div className="absolute inset-0 opacity-20">
        <AnimatedGrid opacity={0.05} color="rgba(0, 255, 208, VAR)" />
      </div>

      <div className="relative z-10">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-sm font-semibold text-grid-text flex items-center gap-2">
            <MapPin className="w-4 h-4 text-[#00ffd0]" />
            拓扑差异分布
          </h3>
          <div className="flex items-center gap-4 text-xs text-grid-muted">
            {[
              { label: "严重", color: "bg-red-500" },
              { label: "重要", color: "bg-orange-500" },
              { label: "一般", color: "bg-yellow-500" },
              { label: "正常", color: "bg-[#00ffd0]" },
            ].map((item) => (
              <span key={item.label} className="flex items-center gap-1">
                <span className={`w-3 h-3 rounded-full ${item.color}`} />
                {item.label}
              </span>
            ))}
          </div>
        </div>

        <svg viewBox="0 0 500 260" className="w-full h-[240px] bg-grid-bg/30 rounded-lg">
          <defs>
            <filter id="issueGlow" x="-50%" y="-50%" width="200%" height="200%">
              <feGaussianBlur stdDeviation="4" result="blur" />
              <feMerge>
                <feMergeNode in="blur" />
                <feMergeNode in="SourceGraphic" />
              </feMerge>
            </filter>
            <filter id="nodeGlow" x="-50%" y="-50%" width="200%" height="200%">
              <feGaussianBlur stdDeviation="2" result="blur" />
              <feMerge>
                <feMergeNode in="blur" />
                <feMergeNode in="SourceGraphic" />
              </feMerge>
            </filter>
            <marker id="arrowConsistency" markerWidth="8" markerHeight="6" refX="8" refY="3" orient="auto">
              <polygon points="0 0, 8 3, 0 6" fill="rgba(0, 255, 208, 0.5)" />
            </marker>
          </defs>

          {/* Grid lines */}
          <g opacity={0.1}>
            {Array.from({ length: 10 }, (_, i) => (
              <line key={`h${i}`} x1={0} y1={i * 30} x2={500} y2={i * 30} stroke="#00ffd0" strokeWidth={0.5} />
            ))}
            {Array.from({ length: 17 }, (_, i) => (
              <line key={`v${i}`} x1={i * 30} y1={0} x2={i * 30} y2={260} stroke="#00ffd0" strokeWidth={0.5} />
            ))}
          </g>

          {/* Edges */}
          {mockTopologyEdges.map((edge, idx) => {
            const source = mockTopologyNodes.find((n) => n.id === edge.source);
            const target = mockTopologyNodes.find((n) => n.id === edge.target);
            if (!source || !target) return null;
            return (
              <motion.line
                key={idx}
                x1={source.x}
                y1={source.y}
                x2={target.x}
                y2={target.y}
                stroke={edge.hasIssue ? "#f97316" : "rgba(0, 255, 208, 0.4)"}
                strokeWidth={edge.hasIssue ? 2 : 1}
                strokeDasharray={edge.hasIssue ? "6 3" : "none"}
                markerEnd="url(#arrowConsistency)"
                initial={{ pathLength: 0 }}
                animate={{ pathLength: 1 }}
                transition={{ duration: 1, delay: idx * 0.1 }}
              />
            );
          })}

          {/* Nodes */}
          {mockTopologyNodes.map((node, idx) => {
            const shape = getNodeShape(node.type);
            const color = getNodeColor(node);
            const isHovered = hoveredNode === node.id;
            const filter = node.hasIssue ? "url(#issueGlow)" : "url(#nodeGlow)";

            return (
              <motion.g
                key={node.id}
                transform={`translate(${node.x}, ${node.y})`}
                onClick={() => handleNodeClick(node)}
                onMouseEnter={() => setHoveredNode(node.id)}
                onMouseLeave={() => setHoveredNode(null)}
                className={node.hasIssue ? "cursor-pointer" : ""}
                initial={{ scale: 0, opacity: 0 }}
                animate={{ scale: isHovered ? 1.1 : 1, opacity: 1 }}
                transition={{ type: "spring", stiffness: 300, delay: idx * 0.05 }}
              >
                {shape.shape === "rect" && (
                  <rect
                    x={-(shape.w || 40) / 2}
                    y={-(shape.h || 20) / 2}
                    width={shape.w || 40}
                    height={shape.h || 20}
                    fill={`${color}20`}
                    stroke={color}
                    strokeWidth={node.hasIssue ? 2 : 1}
                    rx={4}
                    filter={filter}
                  />
                )}
                {shape.shape === "circle" && (
                  <circle
                    r={shape.r || 10}
                    fill={`${color}20`}
                    stroke={color}
                    strokeWidth={node.hasIssue ? 2 : 1}
                    filter={filter}
                  />
                )}
                {shape.shape === "polygon" && (
                  <polygon
                    points={shape.points}
                    fill={`${color}20`}
                    stroke={color}
                    strokeWidth={node.hasIssue ? 2 : 1}
                    filter={filter}
                  />
                )}
                <text
                  y={node.type === "transformer" ? 28 : (shape.h || 24) / 2 + 14}
                  textAnchor="middle"
                  fontSize={9}
                  fill="rgba(200, 210, 220, 0.9)"
                  fontFamily="'JetBrains Mono', monospace"
                >
                  {node.label}
                </text>
                {node.hasIssue && (
                  <motion.circle
                    cx={(shape.w || 20) / 2 - 2}
                    cy={-(shape.h || 20) / 2 + 2}
                    r={5}
                    fill={color}
                    stroke="#0a0f18"
                    strokeWidth={1}
                    animate={{ opacity: [1, 0.4, 1], scale: [1, 1.2, 1] }}
                    transition={{ duration: 1.5, repeat: Infinity }}
                  />
                )}
              </motion.g>
            );
          })}

          {/* Hovered tooltip */}
          <AnimatePresence>
            {hoveredNode && (() => {
              const node = mockTopologyNodes.find((n) => n.id === hoveredNode);
              if (!node || !node.hasIssue) return null;
              return (
                <motion.g
                  key="tooltip"
                  transform={`translate(${Math.min(node.x + 40, 420)}, ${Math.max(node.y - 30, 20)})`}
                  initial={{ opacity: 0, scale: 0.8 }}
                  animate={{ opacity: 1, scale: 1 }}
                  exit={{ opacity: 0, scale: 0.8 }}
                >
                  <rect x={0} y={0} width={85} height={32} fill="rgba(10, 15, 24, 0.95)" stroke="rgba(0, 255, 208, 0.5)" rx={4} />
                  <text x={8} y={13} fontSize={8} fill="#9ca3af">
                    {getSeverityLabel(node.severity)}问题
                  </text>
                  <text x={8} y={25} fontSize={9} fill="#00ffd0" fontWeight="bold">
                    点击查看详情
                  </text>
                </motion.g>
              );
            })()}
          </AnimatePresence>
        </svg>
      </div>
    </motion.div>
  );
});
