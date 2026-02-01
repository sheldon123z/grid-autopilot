/**
 * TopologyRenderer Component
 *
 * Renders network topology diagrams using ECharts graph visualization.
 */

import { useRef, useEffect, useMemo } from "react";
import * as echarts from "echarts";
import type { EChartsOption, ECharts } from "echarts";
import type { Artifact } from "../../../stores/artifactStore";

interface TopologyRendererProps {
  artifact: Artifact;
}

interface TopologyNode {
  id: string;
  name: string;
  category?: number | string;
  symbolSize?: number;
  value?: number | string;
  x?: number;
  y?: number;
  fixed?: boolean;
  label?: Record<string, unknown>;
  itemStyle?: Record<string, unknown>;
}

interface TopologyLink {
  source: string;
  target: string;
  value?: number;
  lineStyle?: Record<string, unknown>;
  label?: Record<string, unknown>;
}

interface TopologyCategory {
  name: string;
  itemStyle?: Record<string, unknown>;
}

interface TopologyData {
  type: "diagram";
  nodes: TopologyNode[];
  links: TopologyLink[];
  categories?: TopologyCategory[];
  layout?: "force" | "circular" | "none";
  roam?: boolean;
  draggable?: boolean;
}

/**
 * Default category colors
 */
const CATEGORY_COLORS = [
  "#22d3ee", // cyan
  "#a78bfa", // purple
  "#34d399", // green
  "#fbbf24", // yellow
  "#f472b6", // pink
  "#60a5fa", // blue
  "#fb923c", // orange
];

export function TopologyRenderer({ artifact }: TopologyRendererProps) {
  const chartRef = useRef<HTMLDivElement>(null);
  const chartInstance = useRef<ECharts | null>(null);
  const { data } = artifact;

  // Validate data type
  if (data.type !== "diagram") {
    return (
      <div className="p-4 text-red-400 text-sm font-mono">
        Invalid artifact type for TopologyRenderer: {data.type}
      </div>
    );
  }

  const topologyData = data as unknown as TopologyData;

  // Build ECharts option
  const option = useMemo<EChartsOption>(() => {
    const { nodes, links, categories, layout = "force", roam = true, draggable = true } = topologyData;

    // Build categories with colors
    const chartCategories = (categories || []).map((cat, idx) => ({
      name: cat.name,
      itemStyle: cat.itemStyle || {
        color: CATEGORY_COLORS[idx % CATEGORY_COLORS.length],
      },
    }));

    // If no categories but nodes have category, create default categories
    if (chartCategories.length === 0 && nodes.some((n) => n.category !== undefined)) {
      const uniqueCategories = Array.from(new Set(nodes.map((n) => String(n.category))));
      uniqueCategories.forEach((cat, idx) => {
        chartCategories.push({
          name: String(cat),
          itemStyle: {
            color: CATEGORY_COLORS[idx % CATEGORY_COLORS.length],
          },
        });
      });
    }

    // Process nodes
    const chartNodes = nodes.map((node) => ({
      id: node.id,
      name: node.name,
      symbolSize: node.symbolSize || 30,
      value: node.value,
      x: node.x,
      y: node.y,
      fixed: node.fixed,
      category: typeof node.category === "string"
        ? chartCategories.findIndex((c) => c.name === node.category)
        : node.category,
      label: node.label || {
        show: true,
        position: "bottom",
        fontSize: 10,
        color: "#e5e7eb",
      },
      itemStyle: node.itemStyle,
    }));

    // Process links
    const chartLinks = links.map((link) => ({
      source: link.source,
      target: link.target,
      value: link.value,
      lineStyle: link.lineStyle || {
        color: "#4b5563",
        width: 1,
        curveness: 0.1,
      },
      label: link.label,
    }));

    return {
      backgroundColor: "transparent",
      tooltip: {
        trigger: "item",
        backgroundColor: "#1f2937",
        borderColor: "#374151",
        textStyle: {
          color: "#e5e7eb",
          fontSize: 12,
        },
        formatter: (params: any) => {
          if (params.dataType === "node") {
            return `<strong>${params.name}</strong>${
              params.value ? `<br/>Value: ${params.value}` : ""
            }`;
          }
          if (params.dataType === "edge") {
            return `${params.data.source} → ${params.data.target}${
              params.data.value ? `<br/>Value: ${params.data.value}` : ""
            }`;
          }
          return params.name;
        },
      },
      legend: chartCategories.length > 0 ? {
        type: "scroll",
        orient: "horizontal",
        bottom: 10,
        textStyle: {
          color: "#9ca3af",
          fontSize: 11,
        },
        data: chartCategories.map((c) => c.name),
      } : undefined,
      animationDuration: 1500,
      animationEasingUpdate: "quinticInOut",
      series: [
        {
          type: "graph",
          layout,
          data: chartNodes,
          links: chartLinks,
          categories: chartCategories.length > 0 ? chartCategories : undefined,
          roam,
          draggable,
          label: {
            show: true,
            position: "bottom",
            fontSize: 10,
            color: "#e5e7eb",
          },
          edgeLabel: {
            show: false,
          },
          emphasis: {
            focus: "adjacency",
            lineStyle: {
              width: 3,
            },
          },
          lineStyle: {
            color: "#4b5563",
            width: 1,
            curveness: 0.1,
          },
          ...(layout === "force"
            ? {
                force: {
                  repulsion: 200,
                  gravity: 0.1,
                  edgeLength: [80, 200],
                  layoutAnimation: true,
                },
              }
            : {}),
          ...(layout === "circular"
            ? {
                circular: {
                  rotateLabel: true,
                },
              }
            : {}),
        },
      ],
    };
  }, [topologyData]);

  // Initialize and update chart
  useEffect(() => {
    if (!chartRef.current) return;

    // Initialize chart
    if (!chartInstance.current) {
      chartInstance.current = echarts.init(chartRef.current, undefined, {
        renderer: "canvas",
      });
    }

    // Set option
    chartInstance.current.setOption(option);

    // Handle resize
    const handleResize = () => {
      chartInstance.current?.resize();
    };
    window.addEventListener("resize", handleResize);

    return () => {
      window.removeEventListener("resize", handleResize);
    };
  }, [option]);

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      chartInstance.current?.dispose();
    };
  }, []);

  return (
    <div
      ref={chartRef}
      className="w-full h-full min-h-[300px]"
      style={{ minHeight: 300 }}
    />
  );
}

export default TopologyRenderer;
