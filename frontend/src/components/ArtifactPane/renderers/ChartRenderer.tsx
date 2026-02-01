/**
 * ChartRenderer Component
 *
 * Renders ECharts charts with bidirectional interaction support.
 */

import { useEffect, useRef, useCallback } from "react";
import * as echarts from "echarts";
import type { Artifact, ChartArtifactData } from "../../../stores/artifactStore";
import { useArtifactStore } from "../../../stores/artifactStore";

interface ChartRendererProps {
  artifact: Artifact;
}

/**
 * ChartRenderer with ECharts integration
 */
export function ChartRenderer({ artifact }: ChartRendererProps) {
  const chartRef = useRef<HTMLDivElement>(null);
  const chartInstanceRef = useRef<echarts.ECharts | null>(null);
  const setChartSelection = useArtifactStore((s) => s.setChartSelection);

  const data = artifact.data as ChartArtifactData;
  const { options, theme = "dark", interactive = true } = data;

  // Initialize chart
  useEffect(() => {
    if (!chartRef.current) return;

    // Create chart instance
    const chart = echarts.init(chartRef.current, theme);
    chartInstanceRef.current = chart;

    // Set options
    chart.setOption(options);

    // Handle resize
    const resizeObserver = new ResizeObserver(() => {
      chart.resize();
    });
    resizeObserver.observe(chartRef.current);

    return () => {
      resizeObserver.disconnect();
      chart.dispose();
      chartInstanceRef.current = null;
    };
  }, [options, theme]);

  // Setup event handlers for bidirectional interaction
  useEffect(() => {
    const chart = chartInstanceRef.current;
    if (!chart || !interactive) return;

    // Click event
    const handleClick = (params: echarts.ECElementEvent) => {
      setChartSelection({
        artifactId: artifact.id,
        type: "point",
        data: {
          x: params.data && typeof params.data === "object" && "name" in params.data
            ? (params.data as { name?: unknown }).name
            : params.name,
          y: params.value,
          seriesName: params.seriesName,
          seriesIndex: params.seriesIndex,
          dataIndex: params.dataIndex,
          params,
        },
      });
    };

    // Brush selection event
    const handleBrushSelected = (params: { batch?: Array<{ selected: unknown[] }> }) => {
      if (params.batch && params.batch.length > 0) {
        setChartSelection({
          artifactId: artifact.id,
          type: "range",
          data: {
            params,
          },
        });
      }
    };

    // Data zoom event
    const handleDataZoom = (params: { start?: number; end?: number }) => {
      setChartSelection({
        artifactId: artifact.id,
        type: "zoom",
        data: {
          range: {
            xMin: params.start,
            xMax: params.end,
          },
          params,
        },
      });
    };

    chart.on("click", handleClick);
    chart.on("brushSelected", handleBrushSelected as unknown as (...args: unknown[]) => void);
    chart.on("dataZoom", handleDataZoom as unknown as (...args: unknown[]) => void);

    return () => {
      chart.off("click", handleClick);
      chart.off("brushSelected", handleBrushSelected as unknown as (...args: unknown[]) => void);
      chart.off("dataZoom", handleDataZoom as unknown as (...args: unknown[]) => void);
    };
  }, [artifact.id, interactive, setChartSelection]);

  // Expose chart instance for external control
  const exportChart = useCallback(() => {
    const chart = chartInstanceRef.current;
    if (!chart) return null;

    return chart.getDataURL({
      type: "png",
      pixelRatio: 2,
      backgroundColor: theme === "dark" ? "#1a1a2e" : "#ffffff",
    });
  }, [theme]);

  return (
    <div className="relative w-full h-full min-h-[400px]">
      {/* Chart container */}
      <div
        ref={chartRef}
        className="w-full h-full"
        style={{ minHeight: "400px" }}
      />

      {/* Interactive hint */}
      {interactive && (
        <div className="absolute bottom-2 right-2 text-2xs text-grid-muted/60 font-mono">
          Click to select data points
        </div>
      )}

      {/* Export button (hidden, for programmatic access) */}
      <button
        className="hidden"
        data-export-chart
        onClick={() => exportChart()}
      />
    </div>
  );
}

export default ChartRenderer;
