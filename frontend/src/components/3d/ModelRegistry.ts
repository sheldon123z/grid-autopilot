// ============================================
// 3D Model Registry - Maps equipment types to model files
// ============================================

import type { EquipmentType } from "../../types/digitalTwin";

// Extended equipment types for detailed 3D models
export type DetailedEquipmentType =
  | EquipmentType
  | "arrester"        // 避雷器
  | "insulator"       // 绝缘子
  | "tower";          // 输电塔

// Model quality variants
export type ModelQuality = "rgb" | "pbr";

// Model configuration
export interface ModelConfig {
  path: string;
  scale: [number, number, number];
  rotation?: [number, number, number];
  offset?: [number, number, number];
}

// Voltage level size multipliers for consistent scaling
export const VOLTAGE_SIZE_MULTIPLIER: Record<string, number> = {
  "500kV": 1.3,
  "220kV": 1.0,
  "110kV": 0.85,
  "35kV": 0.7,
  "10kV": 0.55,
};

// Model registry mapping equipment types to their GLB files
// Scales adjusted for better visibility (Phase 2: 2x increase from Phase 1)
export const MODEL_REGISTRY: Record<string, ModelConfig> = {
  // 220kV Transformer - 变压器 (Phase 2: 5.0)
  transformer: {
    path: "/models/transformer_220kv/pbr/mesh_textured_pbr.glb",
    scale: [5.0, 5.0, 5.0],
    rotation: [0, 0, 0],
    offset: [0, 0, 0],
  },
  transformer_220kv: {
    path: "/models/transformer_220kv/pbr/mesh_textured_pbr.glb",
    scale: [5.0, 5.0, 5.0],
    rotation: [0, 0, 0],
    offset: [0, 0, 0],
  },

  // SF6 Breaker - SF6断路器 (Phase 2: 3.6)
  breaker: {
    path: "/models/breaker_sf6_220kv/pbr/mesh_textured_pbr.glb",
    scale: [3.6, 3.6, 3.6],
    rotation: [0, 0, 0],
    offset: [0, 0, 0],
  },
  breaker_sf6: {
    path: "/models/breaker_sf6_220kv/pbr/mesh_textured_pbr.glb",
    scale: [3.6, 3.6, 3.6],
    rotation: [0, 0, 0],
    offset: [0, 0, 0],
  },

  // 220kV Busbar - 母线 (Phase 2: 6.0)
  busbar: {
    path: "/models/busbar_220kv/pbr/mesh_textured_pbr.glb",
    scale: [6.0, 6.0, 6.0],
    rotation: [0, 0, 0],
    offset: [0, 0, 0],
  },
  busbar_220kv: {
    path: "/models/busbar_220kv/pbr/mesh_textured_pbr.glb",
    scale: [6.0, 6.0, 6.0],
    rotation: [0, 0, 0],
    offset: [0, 0, 0],
  },

  // 600MW Generator - 发电机 (Phase 2: 7.0)
  generator: {
    path: "/models/generator_600mw/pbr/mesh_textured_pbr.glb",
    scale: [7.0, 7.0, 7.0],
    rotation: [0, 0, 0],
    offset: [0, 0, 0],
  },
  generator_600mw: {
    path: "/models/generator_600mw/pbr/mesh_textured_pbr.glb",
    scale: [7.0, 7.0, 7.0],
    rotation: [0, 0, 0],
    offset: [0, 0, 0],
  },

  // 220kV Arrester - 避雷器 (Phase 2: 3.0)
  arrester: {
    path: "/models/arrester_220kv/pbr/mesh_textured_pbr.glb",
    scale: [3.0, 3.0, 3.0],
    rotation: [0, 0, 0],
    offset: [0, 0, 0],
  },
  arrester_220kv: {
    path: "/models/arrester_220kv/pbr/mesh_textured_pbr.glb",
    scale: [3.0, 3.0, 3.0],
    rotation: [0, 0, 0],
    offset: [0, 0, 0],
  },

  // 220kV Post Insulator - 支柱绝缘子 (Phase 2: 2.4)
  insulator: {
    path: "/models/insulator_post_220kv/pbr/mesh_textured_pbr.glb",
    scale: [2.4, 2.4, 2.4],
    rotation: [0, 0, 0],
    offset: [0, 0, 0],
  },
  insulator_post: {
    path: "/models/insulator_post_220kv/pbr/mesh_textured_pbr.glb",
    scale: [2.4, 2.4, 2.4],
    rotation: [0, 0, 0],
    offset: [0, 0, 0],
  },

  // 500kV Tower - 输电塔 (Phase 2: 1.6)
  tower: {
    path: "/models/tower_500kv/pbr/mesh_textured_pbr.glb",
    scale: [1.6, 1.6, 1.6],
    rotation: [0, 0, 0],
    offset: [0, 0, 0],
  },
  tower_500kv: {
    path: "/models/tower_500kv/pbr/mesh_textured_pbr.glb",
    scale: [1.6, 1.6, 1.6],
    rotation: [0, 0, 0],
    offset: [0, 0, 0],
  },

  // ============================================
  // Environment Models - 环境模型
  // ============================================

  // Substation Control Building - 变电站控制室建筑
  control_building: {
    path: "/models/substation_structure/model/pbr/mesh_textured_pbr.glb",
    scale: [0.8, 0.8, 0.8],
    rotation: [0, 0, 0],
    offset: [0, 0, 0],
  },
  substation_structure: {
    path: "/models/substation_structure/model/pbr/mesh_textured_pbr.glb",
    scale: [0.8, 0.8, 0.8],
    rotation: [0, 0, 0],
    offset: [0, 0, 0],
  },

  // Transmission Tower for Power Lines - 输电线路塔架
  transmission_tower: {
    path: "/models/tower_500kv/pbr/mesh_textured_pbr.glb",
    scale: [0.6, 0.6, 0.6],
    rotation: [0, 0, 0],
    offset: [0, 0, 0],
  },
};

// Get model config for equipment type
export function getModelConfig(equipmentType: string): ModelConfig | null {
  // Try exact match first
  if (MODEL_REGISTRY[equipmentType]) {
    return MODEL_REGISTRY[equipmentType];
  }

  // Try base type (e.g., "transformer" from "transformer_220kv")
  const baseType = equipmentType.split("_")[0];
  if (MODEL_REGISTRY[baseType]) {
    return MODEL_REGISTRY[baseType];
  }

  return null;
}

// Check if a model exists for the equipment type
export function hasModel(equipmentType: string): boolean {
  return getModelConfig(equipmentType) !== null;
}

// Get all available model paths for preloading
export function getAllModelPaths(): string[] {
  const paths = new Set<string>();
  Object.values(MODEL_REGISTRY).forEach((config) => {
    paths.add(config.path);
  });
  return Array.from(paths);
}

// Map old equipment types to new model-based types
export const EQUIPMENT_TYPE_MAP: Record<EquipmentType, string> = {
  substation: "substation",
  transformer: "transformer_220kv",
  breaker: "breaker_sf6",
  busbar: "busbar_220kv",
  line: "line",
  generator: "generator_600mw",
  load: "load",
};
