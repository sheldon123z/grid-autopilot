/**
 * Graph Data Transformation Utilities
 *
 * Converts Neo4j query results to visualization-friendly formats.
 * Handles node/relationship mapping, property extraction, and layout.
 */

import type { Neo4jNode, Neo4jRelationship, GraphData } from '../api/neo4j';
import type { KnowledgeEntity, KnowledgeRelation } from '../types';

// ============================================
// Types
// ============================================

/**
 * Visualization node with position and styling
 */
export interface VisNode {
  id: string;
  label: string;
  type: string;
  properties: Record<string, unknown>;
  x?: number;
  y?: number;
  color?: string;
  size?: number;
}

/**
 * Visualization edge connecting nodes
 */
export interface VisEdge {
  id: string;
  source: string;
  target: string;
  type: string;
  label?: string;
  properties: Record<string, unknown>;
  color?: string;
  width?: number;
}

/**
 * Visualization graph data
 */
export interface VisGraph {
  nodes: VisNode[];
  edges: VisEdge[];
}

/**
 * Node color configuration by type
 */
export interface NodeColorConfig {
  [type: string]: {
    color: string;
    icon?: string;
  };
}

// ============================================
// Default Configuration
// ============================================

export const DEFAULT_NODE_COLORS: NodeColorConfig = {
  Device: { color: '#00f0ff', icon: '⚡' },
  Station: { color: '#00ff91', icon: '🏭' },
  Person: { color: '#a78bfa', icon: '👤' },
  Event: { color: '#ffc800', icon: '📋' },
  Rule: { color: '#ff6b8a', icon: '📜' },
  // Default for unknown types
  default: { color: '#6b7280', icon: '●' },
};

// ============================================
// Transformation Functions
// ============================================

/**
 * Convert Neo4j GraphData to visualization format
 */
export function transformToVisGraph(
  graphData: GraphData,
  colorConfig: NodeColorConfig = DEFAULT_NODE_COLORS
): VisGraph {
  const nodes = graphData.nodes.map((node) => transformNode(node, colorConfig));
  const edges = graphData.relationships.map(transformEdge);

  return { nodes, edges };
}

/**
 * Transform a single Neo4j node to visualization node
 */
export function transformNode(
  node: Neo4jNode,
  colorConfig: NodeColorConfig = DEFAULT_NODE_COLORS
): VisNode {
  // Get primary label (first label or 'Unknown')
  const primaryLabel = node.labels[0] || 'Unknown';

  // Get display name from properties
  const displayName = getDisplayName(node.properties);

  // Get color configuration
  const colorInfo = colorConfig[primaryLabel] || colorConfig.default;

  return {
    id: node.id,
    label: displayName,
    type: primaryLabel,
    properties: node.properties,
    color: colorInfo.color,
  };
}

/**
 * Transform a Neo4j relationship to visualization edge
 */
export function transformEdge(rel: Neo4jRelationship): VisEdge {
  return {
    id: rel.id,
    source: rel.startNodeId,
    target: rel.endNodeId,
    type: rel.type,
    label: rel.type,
    properties: rel.properties,
  };
}

/**
 * Convert Neo4j GraphData to KnowledgeEntity/KnowledgeRelation format
 * for backward compatibility with existing components
 */
export function transformToKnowledgeFormat(graphData: GraphData): {
  entities: KnowledgeEntity[];
  relations: KnowledgeRelation[];
  executionTime: number;
} {
  const entities: KnowledgeEntity[] = graphData.nodes.map((node) => ({
    id: node.id,
    type: node.labels[0] || 'Unknown',
    name: getDisplayName(node.properties),
    properties: node.properties as Record<string, string | number | boolean>,
    createdAt: extractDate(node.properties.createdAt) || new Date().toISOString().split('T')[0],
    updatedAt: extractDate(node.properties.updatedAt) || new Date().toISOString().split('T')[0],
  }));

  const relations: KnowledgeRelation[] = graphData.relationships.map((rel) => ({
    id: rel.id,
    sourceId: rel.startNodeId,
    targetId: rel.endNodeId,
    type: rel.type,
    properties: rel.properties as Record<string, string | number | boolean>,
  }));

  return {
    entities,
    relations,
    executionTime: graphData.metadata?.executionTime || 0,
  };
}

// ============================================
// Layout Functions
// ============================================

/**
 * Apply circular layout to nodes
 */
export function applyCircularLayout(
  nodes: VisNode[],
  centerX: number = 350,
  centerY: number = 220,
  radius: number = 180
): VisNode[] {
  return nodes.map((node, index) => {
    const angle = (index / nodes.length) * 2 * Math.PI;
    return {
      ...node,
      x: centerX + Math.cos(angle) * radius,
      y: centerY + Math.sin(angle) * radius,
    };
  });
}

/**
 * Apply force-directed layout simulation (simplified)
 * For production, consider using d3-force or similar
 */
export function applyForceLayout(
  nodes: VisNode[],
  edges: VisEdge[],
  options: {
    width?: number;
    height?: number;
    iterations?: number;
  } = {}
): VisNode[] {
  const { width = 700, height = 440, iterations = 50 } = options;

  // Initialize positions randomly if not set
  const positionedNodes = nodes.map((node) => ({
    ...node,
    x: node.x ?? Math.random() * width,
    y: node.y ?? Math.random() * height,
  }));

  // Create node index map for quick lookup
  const nodeIndex = new Map(positionedNodes.map((n, i) => [n.id, i]));

  // Simple force simulation
  for (let i = 0; i < iterations; i++) {
    // Repulsion between all nodes
    for (let j = 0; j < positionedNodes.length; j++) {
      for (let k = j + 1; k < positionedNodes.length; k++) {
        const nodeA = positionedNodes[j];
        const nodeB = positionedNodes[k];

        const dx = nodeB.x! - nodeA.x!;
        const dy = nodeB.y! - nodeA.y!;
        const distance = Math.sqrt(dx * dx + dy * dy) || 1;

        // Repulsion force
        const force = 5000 / (distance * distance);
        const fx = (dx / distance) * force;
        const fy = (dy / distance) * force;

        nodeA.x! -= fx;
        nodeA.y! -= fy;
        nodeB.x! += fx;
        nodeB.y! += fy;
      }
    }

    // Attraction along edges
    edges.forEach((edge) => {
      const sourceIdx = nodeIndex.get(edge.source);
      const targetIdx = nodeIndex.get(edge.target);

      if (sourceIdx === undefined || targetIdx === undefined) return;

      const source = positionedNodes[sourceIdx];
      const target = positionedNodes[targetIdx];

      const dx = target.x! - source.x!;
      const dy = target.y! - source.y!;
      const distance = Math.sqrt(dx * dx + dy * dy) || 1;

      // Attraction force
      const force = distance * 0.01;
      const fx = (dx / distance) * force;
      const fy = (dy / distance) * force;

      source.x! += fx;
      source.y! += fy;
      target.x! -= fx;
      target.y! -= fy;
    });

    // Center gravity
    positionedNodes.forEach((node) => {
      node.x = node.x! * 0.95 + (width / 2) * 0.05;
      node.y = node.y! * 0.95 + (height / 2) * 0.05;
    });
  }

  // Ensure nodes are within bounds
  positionedNodes.forEach((node) => {
    node.x = Math.max(50, Math.min(width - 50, node.x!));
    node.y = Math.max(50, Math.min(height - 50, node.y!));
  });

  return positionedNodes;
}

// ============================================
// Utility Functions
// ============================================

/**
 * Extract display name from node properties
 */
function getDisplayName(properties: Record<string, unknown>): string {
  // Try common name properties in order
  const nameProps = ['name', 'title', 'label', 'displayName', 'id'];

  for (const prop of nameProps) {
    if (properties[prop] && typeof properties[prop] === 'string') {
      return properties[prop] as string;
    }
  }

  return 'Unnamed';
}

/**
 * Extract date string from property value
 */
function extractDate(value: unknown): string | null {
  if (!value) return null;

  if (typeof value === 'string') {
    // Try to parse as ISO date
    const date = new Date(value);
    if (!isNaN(date.getTime())) {
      return date.toISOString().split('T')[0];
    }
    return value;
  }

  if (typeof value === 'number') {
    // Assume timestamp
    return new Date(value).toISOString().split('T')[0];
  }

  return null;
}

/**
 * Get unique node types from graph data
 */
export function getNodeTypes(graphData: GraphData): string[] {
  const types = new Set<string>();
  graphData.nodes.forEach((node) => {
    node.labels.forEach((label) => types.add(label));
  });
  return Array.from(types).sort();
}

/**
 * Get unique relationship types from graph data
 */
export function getRelationshipTypes(graphData: GraphData): string[] {
  const types = new Set<string>();
  graphData.relationships.forEach((rel) => types.add(rel.type));
  return Array.from(types).sort();
}

/**
 * Filter graph data by node types
 */
export function filterByNodeTypes(
  graphData: GraphData,
  allowedTypes: string[]
): GraphData {
  const allowedSet = new Set(allowedTypes);

  const filteredNodes = graphData.nodes.filter((node) =>
    node.labels.some((label) => allowedSet.has(label))
  );

  const nodeIds = new Set(filteredNodes.map((n) => n.id));

  const filteredRelationships = graphData.relationships.filter(
    (rel) => nodeIds.has(rel.startNodeId) && nodeIds.has(rel.endNodeId)
  );

  return {
    nodes: filteredNodes,
    relationships: filteredRelationships,
    metadata: graphData.metadata,
  };
}

/**
 * Find connected components in graph
 */
export function findConnectedComponents(graphData: GraphData): string[][] {
  const adjacency = new Map<string, Set<string>>();

  // Build adjacency list
  graphData.nodes.forEach((node) => {
    adjacency.set(node.id, new Set());
  });

  graphData.relationships.forEach((rel) => {
    adjacency.get(rel.startNodeId)?.add(rel.endNodeId);
    adjacency.get(rel.endNodeId)?.add(rel.startNodeId);
  });

  const visited = new Set<string>();
  const components: string[][] = [];

  graphData.nodes.forEach((node) => {
    if (visited.has(node.id)) return;

    const component: string[] = [];
    const queue = [node.id];

    while (queue.length > 0) {
      const current = queue.shift()!;
      if (visited.has(current)) continue;

      visited.add(current);
      component.push(current);

      adjacency.get(current)?.forEach((neighbor) => {
        if (!visited.has(neighbor)) {
          queue.push(neighbor);
        }
      });
    }

    components.push(component);
  });

  return components;
}

export default transformToVisGraph;
