/**
 * useGraphDrag - Hook for drag-and-drop functionality in graph visualizations
 * Manages dragging state, position offsets, and node position updates
 */

import { useState, useCallback, RefObject } from "react";

interface Position {
  x: number;
  y: number;
}

interface GraphNode {
  id: string;
  x: number;
  y: number;
}

interface UseGraphDragResult<T extends GraphNode> {
  dragging: string | null;
  handleNodeMouseDown: (e: React.MouseEvent, nodeId: string, nodes: T[]) => void;
  handleMouseMove: (e: React.MouseEvent, nodes: T[]) => T[];
  handleMouseUp: () => void;
}

export function useGraphDrag<T extends GraphNode>(
  svgRef: RefObject<SVGSVGElement | null>,
  onNodesChange?: (nodes: T[]) => void
): UseGraphDragResult<T> {
  const [dragging, setDragging] = useState<string | null>(null);
  const [offset, setOffset] = useState<Position>({ x: 0, y: 0 });

  const handleNodeMouseDown = useCallback(
    (e: React.MouseEvent, nodeId: string, nodes: T[]) => {
      e.preventDefault();
      setDragging(nodeId);
      const node = nodes.find((n) => n.id === nodeId);
      if (node && svgRef.current) {
        const rect = svgRef.current.getBoundingClientRect();
        setOffset({
          x: e.clientX - rect.left - node.x,
          y: e.clientY - rect.top - node.y,
        });
      }
    },
    [svgRef]
  );

  const handleMouseMove = useCallback(
    (e: React.MouseEvent, nodes: T[]): T[] => {
      if (!dragging || !svgRef.current) return nodes;
      const rect = svgRef.current.getBoundingClientRect();
      const x = e.clientX - rect.left - offset.x;
      const y = e.clientY - rect.top - offset.y;

      const updatedNodes = nodes.map((n) =>
        n.id === dragging ? { ...n, x, y } : n
      );

      if (onNodesChange) {
        onNodesChange(updatedNodes);
      }

      return updatedNodes;
    },
    [dragging, offset, svgRef, onNodesChange]
  );

  const handleMouseUp = useCallback(() => {
    setDragging(null);
  }, []);

  return {
    dragging,
    handleNodeMouseDown,
    handleMouseMove,
    handleMouseUp,
  };
}

export default useGraphDrag;
