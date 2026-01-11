// ============================================
// Equipment 3D Model Component - Loads real GLB models
// ============================================

import React, { useRef, useMemo, useState, useEffect } from "react";
import { useGLTF, Html } from "@react-three/drei";
import { useFrame } from "@react-three/fiber";
import type { Group, Mesh, Material, MeshStandardMaterial } from "three";
import { Color } from "three";
import type { EquipmentState, ViewSettings } from "../../types/digitalTwin";
import { STATUS_COLORS, VOLTAGE_COLORS } from "../../types/digitalTwin";
import { getModelConfig, VOLTAGE_SIZE_MULTIPLIER } from "./ModelRegistry";

// ============================================
// Equipment Model Props
// ============================================

interface EquipmentModelProps {
  equipment: EquipmentState;
  isSelected: boolean;
  isHovered: boolean;
  colorMode: ViewSettings["colorMode"];
  showLabels: boolean;
  onSelect: () => void;
  onHover: (hovered: boolean) => void;
}

// ============================================
// Fallback Geometry Component
// ============================================

function FallbackGeometry({
  equipment,
  color
}: {
  equipment: EquipmentState;
  color: string;
}) {
  const getGeometry = () => {
    switch (equipment.type) {
      case "substation":
        return <boxGeometry args={[4, 2, 4]} />;
      case "transformer":
        return <cylinderGeometry args={[1.5, 1.5, 3, 16]} />;
      case "breaker":
        return <boxGeometry args={[0.8, 1.5, 0.8]} />;
      case "busbar":
        return <boxGeometry args={[6, 0.3, 0.3]} />;
      case "line":
        return <cylinderGeometry args={[0.1, 0.1, 8, 8]} />;
      case "generator":
        return <cylinderGeometry args={[2, 2, 2.5, 8]} />;
      case "load":
        return <coneGeometry args={[1, 2, 6]} />;
      default:
        return <boxGeometry args={[1, 1, 1]} />;
    }
  };

  return (
    <mesh>
      {getGeometry()}
      <meshStandardMaterial
        color={color}
        metalness={0.3}
        roughness={0.7}
      />
    </mesh>
  );
}

// ============================================
// GLB Model Component
// ============================================

interface GLBModelProps {
  modelPath: string;
  scale: [number, number, number];
  rotation?: [number, number, number];
  offset?: [number, number, number];
  color: string;
  isSelected: boolean;
  emissiveIntensity: number;
}

function GLBModel({
  modelPath,
  scale,
  rotation = [0, 0, 0],
  offset = [0, 0, 0],
  color,
  isSelected,
  emissiveIntensity,
}: GLBModelProps) {
  const { scene } = useGLTF(modelPath);
  const groupRef = useRef<Group>(null);

  // Clone the scene and apply color tint
  const clonedScene = useMemo(() => {
    const cloned = scene.clone(true);

    // Apply color overlay to all meshes
    cloned.traverse((child) => {
      if ((child as Mesh).isMesh) {
        const mesh = child as Mesh;
        const materials = Array.isArray(mesh.material) ? mesh.material : [mesh.material];

        materials.forEach((mat: Material) => {
          if ((mat as MeshStandardMaterial).isMeshStandardMaterial) {
            const stdMat = mat as MeshStandardMaterial;
            // Store original color if not already stored
            if (!stdMat.userData.originalColor) {
              stdMat.userData.originalColor = stdMat.color.clone();
            }

            // Blend original color with status color
            const originalColor = stdMat.userData.originalColor as Color;
            const statusColor = new Color(color);

            // Mix: 70% original, 30% status color
            stdMat.color.copy(originalColor).lerp(statusColor, 0.3);

            // Add emissive glow for selected items
            if (isSelected) {
              stdMat.emissive = statusColor;
              stdMat.emissiveIntensity = emissiveIntensity;
            } else {
              stdMat.emissiveIntensity = 0;
            }
          }
        });
      }
    });

    return cloned;
  }, [scene, color, isSelected, emissiveIntensity]);

  return (
    <group ref={groupRef}>
      <primitive
        object={clonedScene}
        scale={scale}
        rotation={rotation}
        position={offset}
      />
    </group>
  );
}

// ============================================
// Main Equipment Model Component
// ============================================

export function EquipmentModel({
  equipment,
  isSelected,
  isHovered,
  colorMode,
  showLabels,
  onSelect,
  onHover,
}: EquipmentModelProps) {
  const groupRef = useRef<Group>(null);
  const [modelError, setModelError] = useState(false);

  // Determine color based on mode
  const color = useMemo(() => {
    switch (colorMode) {
      case "status":
        return STATUS_COLORS[equipment.status];
      case "voltage":
        return VOLTAGE_COLORS[equipment.voltageLevel];
      case "loading":
        const loading = equipment.measurements.loadingPercent ?? 50;
        if (loading > 90) return "#ef4444";
        if (loading > 70) return "#f59e0b";
        return "#22c55e";
      case "temperature":
        const temp = equipment.measurements.temperature ?? 40;
        if (temp > 70) return "#ef4444";
        if (temp > 55) return "#f59e0b";
        return "#22c55e";
      default:
        return STATUS_COLORS[equipment.status];
    }
  }, [colorMode, equipment]);

  // Get model configuration with voltage-based scaling
  const modelConfig = useMemo(() => {
    const config = getModelConfig(equipment.type);
    if (!config) return null;

    // Apply voltage-level size multiplier
    const voltageMultiplier = VOLTAGE_SIZE_MULTIPLIER[equipment.voltageLevel] ?? 1.0;
    return {
      ...config,
      scale: config.scale.map((s) => s * voltageMultiplier) as [number, number, number],
    };
  }, [equipment.type, equipment.voltageLevel]);

  // Animation for hover/select
  const scale = isSelected ? 1.05 : isHovered ? 1.02 : 1;
  const emissiveIntensity = isSelected ? 0.3 : isHovered ? 0.1 : 0;

  // Floating animation for selected items
  useFrame((state) => {
    if (groupRef.current && isSelected) {
      groupRef.current.position.y =
        equipment.position.y + Math.sin(state.clock.elapsedTime * 2) * 0.1;
    }
  });

  return (
    <group
      ref={groupRef}
      position={[equipment.position.x, equipment.position.y, equipment.position.z]}
      scale={scale}
      onClick={(e) => {
        e.stopPropagation();
        onSelect();
      }}
      onPointerOver={(e) => {
        e.stopPropagation();
        onHover(true);
        document.body.style.cursor = "pointer";
      }}
      onPointerOut={() => {
        onHover(false);
        document.body.style.cursor = "default";
      }}
    >
      {/* Render GLB model if available, otherwise fallback to geometry */}
      {modelConfig && !modelError ? (
        <ErrorBoundaryModel
          modelConfig={modelConfig}
          color={color}
          isSelected={isSelected}
          emissiveIntensity={emissiveIntensity}
          onError={() => setModelError(true)}
        />
      ) : (
        <FallbackGeometry equipment={equipment} color={color} />
      )}

      {/* Selection outline */}
      {isSelected && (
        <mesh scale={1.1}>
          <sphereGeometry args={[2, 16, 16]} />
          <meshBasicMaterial color={color} wireframe transparent opacity={0.5} />
        </mesh>
      )}

      {/* Label - zIndexRange ensures labels stay below modal overlay (z-50) */}
      {(showLabels || isSelected || isHovered) && (
        <Html
          position={[0, 4, 0]}
          center
          occlude
          zIndexRange={[0, 10]}
          style={{
            pointerEvents: "none",
            opacity: isHovered || isSelected ? 1 : showLabels ? 0.7 : 0,
            transition: "opacity 0.2s",
            zIndex: 10,
          }}
        >
          <div className="bg-grid-surface/90 px-3 py-2 rounded-lg text-xs whitespace-nowrap border border-grid-border shadow-lg">
            <div className="font-medium text-grid-text">{equipment.name}</div>
            <div className="text-grid-muted text-xs mt-0.5">{equipment.voltageLevel}</div>
            {equipment.status !== "normal" && (
              <div
                className="text-xs mt-1 px-1.5 py-0.5 rounded text-center"
                style={{
                  backgroundColor: `${STATUS_COLORS[equipment.status]}20`,
                  color: STATUS_COLORS[equipment.status],
                }}
              >
                {equipment.status}
              </div>
            )}
          </div>
        </Html>
      )}
    </group>
  );
}

// ============================================
// Error Boundary for Model Loading
// ============================================

interface ErrorBoundaryModelProps {
  modelConfig: {
    path: string;
    scale: [number, number, number];
    rotation?: [number, number, number];
    offset?: [number, number, number];
  };
  color: string;
  isSelected: boolean;
  emissiveIntensity: number;
  onError: () => void;
}

function ErrorBoundaryModel({
  modelConfig,
  color,
  isSelected,
  emissiveIntensity,
  onError,
}: ErrorBoundaryModelProps) {
  const [hasError, setHasError] = useState(false);

  useEffect(() => {
    // Reset error state when model path changes
    setHasError(false);
  }, [modelConfig.path]);

  if (hasError) {
    onError();
    return null;
  }

  return (
    <React.Suspense fallback={<LoadingPlaceholder />}>
      <ErrorCatchingModel
        {...modelConfig}
        color={color}
        isSelected={isSelected}
        emissiveIntensity={emissiveIntensity}
        onError={() => {
          setHasError(true);
          onError();
        }}
      />
    </React.Suspense>
  );
}

function ErrorCatchingModel({
  path,
  scale,
  rotation,
  offset,
  color,
  isSelected,
  emissiveIntensity,
  onError,
}: {
  path: string;
  scale: [number, number, number];
  rotation?: [number, number, number];
  offset?: [number, number, number];
  color: string;
  isSelected: boolean;
  emissiveIntensity: number;
  onError: () => void;
}) {
  try {
    return (
      <GLBModel
        modelPath={path}
        scale={scale}
        rotation={rotation}
        offset={offset}
        color={color}
        isSelected={isSelected}
        emissiveIntensity={emissiveIntensity}
      />
    );
  } catch (error) {
    console.error(`Failed to load model: ${path}`, error);
    onError();
    return null;
  }
}

function LoadingPlaceholder() {
  return (
    <mesh>
      <boxGeometry args={[1, 1, 1]} />
      <meshBasicMaterial color="#666666" wireframe />
    </mesh>
  );
}

// ============================================
// Preload Models
// ============================================

export function preloadModels(modelPaths: string[]) {
  modelPaths.forEach((modelPath) => {
    try {
      useGLTF.preload(modelPath);
    } catch (error) {
      console.warn(`Failed to preload model: ${modelPath}`, error);
    }
  });
}

export default EquipmentModel;
