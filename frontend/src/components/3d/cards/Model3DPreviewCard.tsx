// ============================================
// Model 3D Preview Card - Interactive 3D model viewer
// ============================================

import React, { useRef, Suspense } from "react";
import { Canvas, useFrame } from "@react-three/fiber";
import { OrbitControls, Environment, useGLTF, Html } from "@react-three/drei";
import type { Group, Mesh, Material, MeshStandardMaterial } from "three";
import { Color } from "three";
import type { EquipmentState } from "../../../types/digitalTwin";
import { STATUS_COLORS } from "../../../types/digitalTwin";
import { getModelConfig } from "../ModelRegistry";

// ============================================
// Auto-rotating Model Component
// ============================================

interface RotatingModelProps {
  modelPath: string;
  scale: [number, number, number];
  color: string;
}

function RotatingModel({ modelPath, scale, color }: RotatingModelProps) {
  const groupRef = useRef<Group>(null);
  const { scene } = useGLTF(modelPath);

  // Clone and tint the model
  const clonedScene = React.useMemo(() => {
    const cloned = scene.clone(true);
    cloned.traverse((child) => {
      if ((child as Mesh).isMesh) {
        const mesh = child as Mesh;
        const materials = Array.isArray(mesh.material) ? mesh.material : [mesh.material];
        materials.forEach((mat: Material) => {
          if ((mat as MeshStandardMaterial).isMeshStandardMaterial) {
            const stdMat = mat as MeshStandardMaterial;
            if (!stdMat.userData.originalColor) {
              stdMat.userData.originalColor = stdMat.color.clone();
            }
            const originalColor = stdMat.userData.originalColor as Color;
            const statusColor = new Color(color);
            stdMat.color.copy(originalColor).lerp(statusColor, 0.2);
          }
        });
      }
    });
    return cloned;
  }, [scene, color]);

  // Auto-rotate at 2 degrees per second
  useFrame((_, delta) => {
    if (groupRef.current) {
      groupRef.current.rotation.y += delta * 0.5;
    }
  });

  return (
    <group ref={groupRef}>
      <primitive object={clonedScene} scale={scale} />
    </group>
  );
}

// ============================================
// Fallback Geometry for Preview
// ============================================

function FallbackGeometry({ equipmentType, color }: { equipmentType: string; color: string }) {
  const groupRef = useRef<Group>(null);

  useFrame((_, delta) => {
    if (groupRef.current) {
      groupRef.current.rotation.y += delta * 0.5;
    }
  });

  const getGeometry = () => {
    switch (equipmentType) {
      case "substation":
        return <boxGeometry args={[2, 1, 2]} />;
      case "transformer":
        return <cylinderGeometry args={[0.8, 0.8, 1.5, 16]} />;
      case "breaker":
        return <boxGeometry args={[0.5, 1, 0.5]} />;
      case "busbar":
        return <boxGeometry args={[3, 0.15, 0.15]} />;
      case "generator":
        return <cylinderGeometry args={[1, 1, 1.2, 8]} />;
      default:
        return <boxGeometry args={[1, 1, 1]} />;
    }
  };

  return (
    <group ref={groupRef}>
      <mesh>
        {getGeometry()}
        <meshStandardMaterial color={color} metalness={0.4} roughness={0.6} />
      </mesh>
    </group>
  );
}

// ============================================
// Loading Placeholder
// ============================================

function LoadingPlaceholder() {
  return (
    <Html center>
      <div className="text-grid-accent text-sm animate-pulse">Loading model...</div>
    </Html>
  );
}

// ============================================
// Model Preview Content
// ============================================

interface ModelPreviewContentProps {
  equipment: EquipmentState;
}

function ModelPreviewContent({ equipment }: ModelPreviewContentProps) {
  const modelConfig = getModelConfig(equipment.type);
  const color = STATUS_COLORS[equipment.status];

  // Use reduced scale for preview (0.4x of the full scale)
  const previewScale: [number, number, number] = modelConfig
    ? [modelConfig.scale[0] * 0.4, modelConfig.scale[1] * 0.4, modelConfig.scale[2] * 0.4]
    : [1, 1, 1];

  return (
    <>
      <ambientLight intensity={0.6} />
      <directionalLight position={[5, 5, 5]} intensity={0.8} />
      <directionalLight position={[-5, -5, -5]} intensity={0.3} />

      <Suspense fallback={<LoadingPlaceholder />}>
        {modelConfig ? (
          <RotatingModel
            modelPath={modelConfig.path}
            scale={previewScale}
            color={color}
          />
        ) : (
          <FallbackGeometry equipmentType={equipment.type} color={color} />
        )}
      </Suspense>

      <OrbitControls
        enablePan={false}
        enableZoom={true}
        minDistance={2}
        maxDistance={10}
        autoRotate={false}
      />
      <Environment preset="city" />
    </>
  );
}

// ============================================
// Main Card Component
// ============================================

interface Model3DPreviewCardProps {
  equipment: EquipmentState;
}

export function Model3DPreviewCard({ equipment }: Model3DPreviewCardProps) {
  return (
    <div className="equipment-card equipment-card-large">
      <div className="h-[280px] w-full rounded-xl overflow-hidden bg-gradient-to-br from-grid-bg via-grid-surface to-grid-bg">
        <Canvas
          camera={{ position: [3, 2, 3], fov: 45 }}
          gl={{ antialias: true, alpha: true }}
          style={{ background: "transparent" }}
        >
          <ModelPreviewContent equipment={equipment} />
        </Canvas>
      </div>

      {/* Equipment Name & Status */}
      <div className="mt-4 space-y-2">
        <h3 className="text-lg font-orbitron font-semibold text-grid-text">
          {equipment.name}
        </h3>
        <div className="flex items-center gap-2 flex-wrap">
          <span
            className="equipment-status-badge"
            style={{
              backgroundColor: `${STATUS_COLORS[equipment.status]}20`,
              color: STATUS_COLORS[equipment.status],
              borderColor: STATUS_COLORS[equipment.status],
            }}
          >
            {equipment.status === "normal" ? "正常" :
             equipment.status === "warning" ? "警告" :
             equipment.status === "fault" ? "故障" :
             equipment.status === "maintenance" ? "维护" :
             equipment.status === "offline" ? "离线" : equipment.status}
          </span>
          <span className="equipment-type-badge">
            {equipment.voltageLevel}
          </span>
          <span className="equipment-type-badge bg-grid-surface/50">
            {equipment.type === "transformer" ? "变压器" :
             equipment.type === "breaker" ? "断路器" :
             equipment.type === "busbar" ? "母线" :
             equipment.type === "generator" ? "发电机" :
             equipment.type === "substation" ? "变电站" :
             equipment.type === "line" ? "线路" :
             equipment.type === "load" ? "负载" : equipment.type}
          </span>
        </div>
      </div>
    </div>
  );
}

export default Model3DPreviewCard;
