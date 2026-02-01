// ============================================
// Layout Collision Detection Utilities
// AABB (Axis-Aligned Bounding Box) collision detection for 3D layout
// ============================================

import type { Vector3 } from "../types/digitalTwin";
import { MODEL_REGISTRY, VOLTAGE_SIZE_MULTIPLIER } from "../components/3d/ModelRegistry";

// ============================================
// Types
// ============================================

export interface BoundingBox {
  minX: number;
  maxX: number;
  minY: number;
  maxY: number;
  minZ: number;
  maxZ: number;
}

export interface LayoutItem {
  id: string;
  position: Vector3;
  type: string;
  voltageLevel?: string;
  boundingBox?: BoundingBox;
}

export interface CollisionResult {
  hasCollision: boolean;
  collidingItems: Array<{ item1: string; item2: string }>;
}

// ============================================
// Model Size Estimation
// ============================================

// Default bounding box sizes for different equipment types (in scene units)
const DEFAULT_EQUIPMENT_SIZES: Record<string, { width: number; height: number; depth: number }> = {
  substation: { width: 10, height: 6, depth: 10 },
  transformer: { width: 8, height: 6, depth: 8 },
  breaker: { width: 4, height: 3, depth: 4 },
  busbar: { width: 10, height: 1, depth: 2 },
  line: { width: 2, height: 10, depth: 2 },
  generator: { width: 10, height: 5, depth: 8 },
  load: { width: 4, height: 3, depth: 4 },
  // Environment elements
  control_building: { width: 25, height: 12, depth: 15 },
  fence_section: { width: 10, height: 4, depth: 1 },
  transmission_tower: { width: 8, height: 30, depth: 8 },
};

// Minimum safe distance between items (in scene units)
const MINIMUM_SPACING = 3;

// ============================================
// Bounding Box Calculations
// ============================================

/**
 * Get the estimated size of an equipment based on its type and voltage level
 */
export function getEquipmentSize(
  type: string,
  voltageLevel?: string
): { width: number; height: number; depth: number } {
  // Try to get size from model registry first
  const modelConfig = MODEL_REGISTRY[type];
  if (modelConfig) {
    const baseScale = modelConfig.scale[0];
    const voltageMultiplier = voltageLevel
      ? VOLTAGE_SIZE_MULTIPLIER[voltageLevel] ?? 1.0
      : 1.0;
    const effectiveScale = baseScale * voltageMultiplier;

    // Estimate size based on model scale (assuming 1 unit base size)
    return {
      width: effectiveScale * 2,
      height: effectiveScale * 2,
      depth: effectiveScale * 2,
    };
  }

  // Fall back to default sizes
  const defaultSize = DEFAULT_EQUIPMENT_SIZES[type] || { width: 4, height: 4, depth: 4 };
  const voltageMultiplier = voltageLevel
    ? VOLTAGE_SIZE_MULTIPLIER[voltageLevel] ?? 1.0
    : 1.0;

  return {
    width: defaultSize.width * voltageMultiplier,
    height: defaultSize.height * voltageMultiplier,
    depth: defaultSize.depth * voltageMultiplier,
  };
}

/**
 * Calculate bounding box for a layout item
 */
export function calculateBoundingBox(item: LayoutItem): BoundingBox {
  const size = getEquipmentSize(item.type, item.voltageLevel);
  const halfWidth = size.width / 2;
  const halfDepth = size.depth / 2;

  return {
    minX: item.position.x - halfWidth,
    maxX: item.position.x + halfWidth,
    minY: item.position.y,
    maxY: item.position.y + size.height,
    minZ: item.position.z - halfDepth,
    maxZ: item.position.z + halfDepth,
  };
}

// ============================================
// Collision Detection
// ============================================

/**
 * Check if two bounding boxes overlap (with optional margin)
 */
export function checkAABBOverlap(
  box1: BoundingBox,
  box2: BoundingBox,
  margin: number = MINIMUM_SPACING
): boolean {
  // Add margin to create safe distance
  return !(
    box1.maxX + margin < box2.minX ||
    box1.minX - margin > box2.maxX ||
    box1.maxY + margin < box2.minY ||
    box1.minY - margin > box2.maxY ||
    box1.maxZ + margin < box2.minZ ||
    box1.minZ - margin > box2.maxZ
  );
}

/**
 * Check if a position overlaps with any existing items
 */
export function checkPositionOverlap(
  newItem: LayoutItem,
  existingItems: LayoutItem[],
  margin: number = MINIMUM_SPACING
): { overlaps: boolean; collidingWith: string[] } {
  const newBox = calculateBoundingBox(newItem);
  const collidingWith: string[] = [];

  for (const existing of existingItems) {
    if (existing.id === newItem.id) continue;

    const existingBox = existing.boundingBox || calculateBoundingBox(existing);
    if (checkAABBOverlap(newBox, existingBox, margin)) {
      collidingWith.push(existing.id);
    }
  }

  return {
    overlaps: collidingWith.length > 0,
    collidingWith,
  };
}

/**
 * Check all items for collisions
 */
export function detectAllCollisions(items: LayoutItem[]): CollisionResult {
  const collisions: Array<{ item1: string; item2: string }> = [];

  for (let i = 0; i < items.length; i++) {
    const box1 = items[i].boundingBox || calculateBoundingBox(items[i]);

    for (let j = i + 1; j < items.length; j++) {
      const box2 = items[j].boundingBox || calculateBoundingBox(items[j]);

      if (checkAABBOverlap(box1, box2)) {
        collisions.push({ item1: items[i].id, item2: items[j].id });
      }
    }
  }

  return {
    hasCollision: collisions.length > 0,
    collidingItems: collisions,
  };
}

// ============================================
// Position Adjustment
// ============================================

/**
 * Find a non-overlapping position for an item
 */
export function findNonOverlappingPosition(
  item: LayoutItem,
  existingItems: LayoutItem[],
  preferredPosition: Vector3,
  maxAttempts: number = 20
): Vector3 {
  // Try original position first
  const testItem = { ...item, position: preferredPosition };
  const { overlaps } = checkPositionOverlap(testItem, existingItems);

  if (!overlaps) {
    return preferredPosition;
  }

  // Try spiral search pattern to find non-overlapping position
  const stepSize = 5;
  for (let attempt = 1; attempt <= maxAttempts; attempt++) {
    // Try positions in a spiral pattern around the preferred position
    const angle = (attempt / maxAttempts) * Math.PI * 4;
    const radius = stepSize * Math.ceil(attempt / 4);

    const candidates: Vector3[] = [
      // Radial positions
      {
        x: preferredPosition.x + Math.cos(angle) * radius,
        y: preferredPosition.y,
        z: preferredPosition.z + Math.sin(angle) * radius,
      },
      // Cardinal directions
      {
        x: preferredPosition.x + stepSize * attempt,
        y: preferredPosition.y,
        z: preferredPosition.z,
      },
      {
        x: preferredPosition.x - stepSize * attempt,
        y: preferredPosition.y,
        z: preferredPosition.z,
      },
      {
        x: preferredPosition.x,
        y: preferredPosition.y,
        z: preferredPosition.z + stepSize * attempt,
      },
      {
        x: preferredPosition.x,
        y: preferredPosition.y,
        z: preferredPosition.z - stepSize * attempt,
      },
    ];

    for (const candidate of candidates) {
      const testItem = { ...item, position: candidate };
      const { overlaps } = checkPositionOverlap(testItem, existingItems);

      if (!overlaps) {
        return candidate;
      }
    }
  }

  // If no non-overlapping position found, return original with offset
  console.warn(`Could not find non-overlapping position for ${item.id}, using offset`);
  return {
    x: preferredPosition.x + stepSize * maxAttempts,
    y: preferredPosition.y,
    z: preferredPosition.z,
  };
}

// ============================================
// Layout Validation
// ============================================

/**
 * Validate and fix layout collisions
 */
export function validateAndFixLayout(items: LayoutItem[]): LayoutItem[] {
  const fixedItems: LayoutItem[] = [];

  for (const item of items) {
    const newPosition = findNonOverlappingPosition(
      item,
      fixedItems,
      item.position
    );

    fixedItems.push({
      ...item,
      position: newPosition,
      boundingBox: calculateBoundingBox({ ...item, position: newPosition }),
    });
  }

  return fixedItems;
}

/**
 * Get layout statistics
 */
export function getLayoutStats(items: LayoutItem[]): {
  totalItems: number;
  collisions: number;
  bounds: BoundingBox;
} {
  const collisionResult = detectAllCollisions(items);

  // Calculate overall bounds
  let minX = Infinity,
    maxX = -Infinity;
  let minY = Infinity,
    maxY = -Infinity;
  let minZ = Infinity,
    maxZ = -Infinity;

  for (const item of items) {
    const box = item.boundingBox || calculateBoundingBox(item);
    minX = Math.min(minX, box.minX);
    maxX = Math.max(maxX, box.maxX);
    minY = Math.min(minY, box.minY);
    maxY = Math.max(maxY, box.maxY);
    minZ = Math.min(minZ, box.minZ);
    maxZ = Math.max(maxZ, box.maxZ);
  }

  return {
    totalItems: items.length,
    collisions: collisionResult.collidingItems.length,
    bounds: { minX, maxX, minY, maxY, minZ, maxZ },
  };
}
