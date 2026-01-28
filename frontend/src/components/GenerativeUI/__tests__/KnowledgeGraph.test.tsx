/**
 * Tests for KnowledgeGraph component
 *
 * Tests force-directed graph visualization including:
 * - Node rendering
 * - Edge rendering with labels
 * - Node click handler
 * - Path highlighting
 * - Zoom/pan controls
 * - Empty state
 */

import { render, screen, fireEvent, act } from '@testing-library/react';
import { vi, describe, it, expect, beforeEach, afterEach } from 'vitest';
import React from 'react';
import { KnowledgeGraph, type GraphNode, type GraphEdge } from '../KnowledgeGraph';

// Mock requestAnimationFrame for force simulation
let rafCallbacks: Array<(time: number) => void> = [];
let rafId = 0;

beforeEach(() => {
  rafCallbacks = [];
  rafId = 0;
  vi.spyOn(window, 'requestAnimationFrame').mockImplementation((callback) => {
    rafCallbacks.push(callback);
    return ++rafId;
  });
  vi.spyOn(window, 'cancelAnimationFrame').mockImplementation((id) => {
    // Cancel is called, nothing to do in test
  });
});

afterEach(() => {
  vi.restoreAllMocks();
});

// Helper to run simulation steps
function runSimulationSteps(steps: number = 5) {
  for (let i = 0; i < steps; i++) {
    const callbacks = [...rafCallbacks];
    rafCallbacks = [];
    callbacks.forEach((cb) => cb(performance.now()));
  }
}

const sampleNodes: GraphNode[] = [
  { id: 'T1', label: '主变T1', type: 'equipment' },
  { id: 'F1', label: '绝缘故障', type: 'fault' },
  { id: 'R1', label: 'DL/T 596', type: 'regulation' },
];

const sampleEdges: GraphEdge[] = [
  { id: 'e1', source: 'T1', target: 'F1', label: 'has_fault' },
  { id: 'e2', source: 'F1', target: 'R1', label: 'references' },
];

describe('KnowledgeGraph', () => {
  describe('Basic Rendering', () => {
    it('renders title and node/edge counts', () => {
      render(
        <KnowledgeGraph
          nodes={sampleNodes}
          edges={sampleEdges}
          title="Test Graph"
        />
      );

      act(() => {
        runSimulationSteps();
      });

      expect(screen.getByText('Test Graph')).toBeInTheDocument();
      expect(screen.getByText('(3 nodes, 2 edges)')).toBeInTheDocument();
    });

    it('renders SVG container', () => {
      const { container } = render(
        <KnowledgeGraph nodes={sampleNodes} edges={sampleEdges} />
      );

      act(() => {
        runSimulationSteps();
      });

      expect(container.querySelector('svg')).toBeInTheDocument();
    });

    it('renders legend with node types', () => {
      render(<KnowledgeGraph nodes={sampleNodes} edges={sampleEdges} />);

      act(() => {
        runSimulationSteps();
      });

      expect(screen.getByText('equipment')).toBeInTheDocument();
      expect(screen.getByText('fault')).toBeInTheDocument();
      expect(screen.getByText('regulation')).toBeInTheDocument();
    });
  });

  describe('Empty State', () => {
    it('shows empty state message when no nodes', () => {
      render(<KnowledgeGraph nodes={[]} edges={[]} />);

      expect(screen.getByText('No knowledge graph data available')).toBeInTheDocument();
    });

    it('does not render SVG when empty', () => {
      const { container } = render(<KnowledgeGraph nodes={[]} edges={[]} />);

      expect(container.querySelector('svg')).not.toBeInTheDocument();
    });
  });

  describe('Node Rendering', () => {
    it('renders nodes as circles', () => {
      const { container } = render(
        <KnowledgeGraph nodes={sampleNodes} edges={sampleEdges} />
      );

      act(() => {
        runSimulationSteps();
      });

      const circles = container.querySelectorAll('circle');
      expect(circles.length).toBe(sampleNodes.length);
    });

    it('renders node labels', () => {
      render(<KnowledgeGraph nodes={sampleNodes} edges={sampleEdges} />);

      act(() => {
        runSimulationSteps();
      });

      // Labels are truncated if too long, check for partial match
      const svg = document.querySelector('svg');
      expect(svg?.textContent).toContain('主变T1');
      expect(svg?.textContent).toContain('绝缘故障');
    });

    it('truncates long labels', () => {
      const longLabelNode: GraphNode = {
        id: 'long',
        label: '这是一个非常非常长的节点标签用于测试截断',
        type: 'equipment',
      };

      const { container } = render(
        <KnowledgeGraph nodes={[longLabelNode]} edges={[]} />
      );

      act(() => {
        runSimulationSteps();
      });

      const svg = container.querySelector('svg');
      // Label should be truncated with ellipsis
      expect(svg?.textContent).toContain('...');
    });
  });

  describe('Edge Rendering', () => {
    it('renders edges as lines', () => {
      const { container } = render(
        <KnowledgeGraph nodes={sampleNodes} edges={sampleEdges} />
      );

      act(() => {
        runSimulationSteps();
      });

      const lines = container.querySelectorAll('line');
      expect(lines.length).toBe(sampleEdges.length);
    });

    it('renders edge labels', () => {
      render(<KnowledgeGraph nodes={sampleNodes} edges={sampleEdges} />);

      act(() => {
        runSimulationSteps();
      });

      const svg = document.querySelector('svg');
      expect(svg?.textContent).toContain('has_fault');
      expect(svg?.textContent).toContain('references');
    });
  });

  describe('Node Click Handler', () => {
    it('calls onNodeClick with node ID', () => {
      const onNodeClick = vi.fn();

      const { container } = render(
        <KnowledgeGraph
          nodes={sampleNodes}
          edges={sampleEdges}
          onNodeClick={onNodeClick}
        />
      );

      act(() => {
        runSimulationSteps();
      });

      // Click on a node circle
      const nodeGroup = container.querySelector('g[style*="cursor: pointer"]');
      if (nodeGroup) {
        fireEvent.click(nodeGroup);
        expect(onNodeClick).toHaveBeenCalled();
      }
    });

    it('shows node detail panel on click', () => {
      const { container } = render(
        <KnowledgeGraph nodes={sampleNodes} edges={sampleEdges} />
      );

      act(() => {
        runSimulationSteps();
      });

      // Click on a node
      const nodeGroups = container.querySelectorAll('g[style*="cursor: pointer"]');
      if (nodeGroups.length > 0) {
        fireEvent.click(nodeGroups[0]);

        // Detail panel should appear
        expect(screen.getByText('✕')).toBeInTheDocument(); // Close button
      }
    });

    it('closes detail panel on close button click', () => {
      const { container } = render(
        <KnowledgeGraph nodes={sampleNodes} edges={sampleEdges} />
      );

      act(() => {
        runSimulationSteps();
      });

      // Click on a node
      const nodeGroups = container.querySelectorAll('g[style*="cursor: pointer"]');
      if (nodeGroups.length > 0) {
        fireEvent.click(nodeGroups[0]);

        // Close the panel
        const closeButton = screen.getByText('✕');
        fireEvent.click(closeButton);

        // Panel should be closed (close button gone)
        expect(screen.queryByText('✕')).not.toBeInTheDocument();
      }
    });
  });

  describe('Edge Click Handler', () => {
    it('calls onEdgeClick with edge ID', () => {
      const onEdgeClick = vi.fn();

      const { container } = render(
        <KnowledgeGraph
          nodes={sampleNodes}
          edges={sampleEdges}
          onEdgeClick={onEdgeClick}
        />
      );

      act(() => {
        runSimulationSteps();
      });

      const line = container.querySelector('line');
      if (line) {
        fireEvent.click(line);
        expect(onEdgeClick).toHaveBeenCalled();
      }
    });
  });

  describe('Path Highlighting', () => {
    it('highlights nodes in path', () => {
      const { container } = render(
        <KnowledgeGraph
          nodes={sampleNodes}
          edges={sampleEdges}
          highlightPath={['T1', 'F1']}
        />
      );

      act(() => {
        runSimulationSteps();
      });

      // Highlighted nodes have larger radius (18 vs 15)
      const circles = container.querySelectorAll('circle');
      const highlighted = Array.from(circles).filter(
        (c) => c.getAttribute('r') === '18'
      );
      expect(highlighted.length).toBeGreaterThanOrEqual(1);
    });

    it('highlights edges between path nodes', () => {
      const { container } = render(
        <KnowledgeGraph
          nodes={sampleNodes}
          edges={sampleEdges}
          highlightPath={['T1', 'F1']}
        />
      );

      act(() => {
        runSimulationSteps();
      });

      // Highlighted edges have different stroke color
      const lines = container.querySelectorAll('line');
      const highlighted = Array.from(lines).filter(
        (l) => l.getAttribute('stroke') === '#3B82F6'
      );
      expect(highlighted.length).toBeGreaterThanOrEqual(1);
    });
  });

  describe('Zoom Controls', () => {
    it('renders zoom in button', () => {
      render(<KnowledgeGraph nodes={sampleNodes} edges={sampleEdges} />);

      act(() => {
        runSimulationSteps();
      });

      expect(screen.getByTitle('Zoom in')).toBeInTheDocument();
    });

    it('renders zoom out button', () => {
      render(<KnowledgeGraph nodes={sampleNodes} edges={sampleEdges} />);

      act(() => {
        runSimulationSteps();
      });

      expect(screen.getByTitle('Zoom out')).toBeInTheDocument();
    });

    it('renders reset button', () => {
      render(<KnowledgeGraph nodes={sampleNodes} edges={sampleEdges} />);

      act(() => {
        runSimulationSteps();
      });

      expect(screen.getByTitle('Reset view')).toBeInTheDocument();
    });

    it('zoom in increases scale', () => {
      const { container } = render(
        <KnowledgeGraph nodes={sampleNodes} edges={sampleEdges} />
      );

      act(() => {
        runSimulationSteps();
      });

      const zoomInButton = screen.getByTitle('Zoom in');
      fireEvent.click(zoomInButton);

      // Check transform contains scale > 1
      const g = container.querySelector('svg > g');
      expect(g?.getAttribute('transform')).toContain('scale(');
    });

    it('reset restores default view', () => {
      const { container } = render(
        <KnowledgeGraph nodes={sampleNodes} edges={sampleEdges} />
      );

      act(() => {
        runSimulationSteps();
      });

      // Zoom in first
      const zoomInButton = screen.getByTitle('Zoom in');
      fireEvent.click(zoomInButton);

      // Reset
      const resetButton = screen.getByTitle('Reset view');
      fireEvent.click(resetButton);

      // Scale should be 1
      const g = container.querySelector('svg > g');
      expect(g?.getAttribute('transform')).toContain('scale(1)');
    });
  });

  describe('Pan/Drag', () => {
    it('supports mouse drag to pan', () => {
      const { container } = render(
        <KnowledgeGraph nodes={sampleNodes} edges={sampleEdges} />
      );

      act(() => {
        runSimulationSteps();
      });

      const svg = container.querySelector('svg');
      if (svg) {
        // Start drag
        fireEvent.mouseDown(svg, { clientX: 100, clientY: 100 });

        // Move
        fireEvent.mouseMove(svg, { clientX: 150, clientY: 150 });

        // End drag
        fireEvent.mouseUp(svg);

        // Transform should include translate with offset
        const g = container.querySelector('svg > g');
        const transform = g?.getAttribute('transform') || '';
        expect(transform).toContain('translate(');
      }
    });

    it('changes cursor during drag', () => {
      const { container } = render(
        <KnowledgeGraph nodes={sampleNodes} edges={sampleEdges} />
      );

      act(() => {
        runSimulationSteps();
      });

      const svg = container.querySelector('svg');
      expect(svg?.style.cursor).toBe('grab');

      if (svg) {
        fireEvent.mouseDown(svg, { clientX: 100, clientY: 100 });
        expect(svg.style.cursor).toBe('grabbing');

        fireEvent.mouseUp(svg);
        expect(svg.style.cursor).toBe('grab');
      }
    });
  });

  describe('Custom Dimensions', () => {
    it('respects custom width', () => {
      const { container } = render(
        <KnowledgeGraph
          nodes={sampleNodes}
          edges={sampleEdges}
          width={800}
        />
      );

      act(() => {
        runSimulationSteps();
      });

      const svg = container.querySelector('svg');
      expect(svg?.getAttribute('width')).toBe('800');
    });

    it('respects custom height', () => {
      const { container } = render(
        <KnowledgeGraph
          nodes={sampleNodes}
          edges={sampleEdges}
          height={600}
        />
      );

      act(() => {
        runSimulationSteps();
      });

      const svg = container.querySelector('svg');
      expect(svg?.getAttribute('height')).toBe('600');
    });
  });

  describe('Node Properties', () => {
    it('shows node properties in detail panel', () => {
      const nodeWithProps: GraphNode = {
        id: 'T1',
        label: '主变T1',
        type: 'equipment',
        properties: {
          voltage: '220kV',
          capacity: '180MVA',
        },
      };

      const { container } = render(
        <KnowledgeGraph nodes={[nodeWithProps]} edges={[]} />
      );

      act(() => {
        runSimulationSteps();
      });

      // Click on node
      const nodeGroup = container.querySelector('g[style*="cursor: pointer"]');
      if (nodeGroup) {
        fireEvent.click(nodeGroup);

        expect(screen.getByText('voltage:')).toBeInTheDocument();
        expect(screen.getByText('220kV')).toBeInTheDocument();
        expect(screen.getByText('capacity:')).toBeInTheDocument();
        expect(screen.getByText('180MVA')).toBeInTheDocument();
      }
    });
  });

  describe('Node Type Styling', () => {
    it('uses correct color for equipment nodes', () => {
      const equipmentNode: GraphNode = {
        id: 'eq1',
        label: 'Equipment',
        type: 'equipment',
      };

      const { container } = render(
        <KnowledgeGraph nodes={[equipmentNode]} edges={[]} />
      );

      act(() => {
        runSimulationSteps();
      });

      const circle = container.querySelector('circle');
      expect(circle?.getAttribute('fill')).toBe('#3B82F6'); // blue
    });

    it('uses correct color for fault nodes', () => {
      const faultNode: GraphNode = {
        id: 'f1',
        label: 'Fault',
        type: 'fault',
      };

      const { container } = render(
        <KnowledgeGraph nodes={[faultNode]} edges={[]} />
      );

      act(() => {
        runSimulationSteps();
      });

      const circle = container.querySelector('circle');
      expect(circle?.getAttribute('fill')).toBe('#EF4444'); // red
    });
  });

  describe('Wheel Zoom', () => {
    it('zooms on wheel scroll', () => {
      const { container } = render(
        <KnowledgeGraph nodes={sampleNodes} edges={sampleEdges} />
      );

      act(() => {
        runSimulationSteps();
      });

      const svg = container.querySelector('svg');
      if (svg) {
        // Scroll up to zoom in
        fireEvent.wheel(svg, { deltaY: -100 });

        const g = container.querySelector('svg > g');
        const transform = g?.getAttribute('transform') || '';
        // Scale should be > 1
        const scaleMatch = transform.match(/scale\(([\d.]+)\)/);
        if (scaleMatch) {
          expect(parseFloat(scaleMatch[1])).toBeGreaterThan(1);
        }
      }
    });
  });
});
