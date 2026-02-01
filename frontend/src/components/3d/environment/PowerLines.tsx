// ============================================
// Power Lines Component - Overhead transmission lines with towers
// ============================================

import { useMemo, Suspense } from "react";
import { Line, useGLTF } from "@react-three/drei";
import * as THREE from "three";
import type { Mesh, Material, MeshStandardMaterial } from "three";

// ============================================
// Types
// ============================================

interface PowerLineProps {
  start: [number, number, number];
  end: [number, number, number];
  sag?: number;
  segments?: number;
  color?: string;
  lineWidth?: number;
}

interface TowerPosition {
  position: [number, number, number];
  rotation?: [number, number, number];
  scale?: number;
}

interface PowerLinesProps {
  lines?: PowerLineProps[];
  towers?: TowerPosition[];
  showTowers?: boolean;
}

// ============================================
// Transmission Tower Model
// ============================================

function TransmissionTower({
  position,
  rotation = [0, 0, 0],
  scale = 0.6,
}: TowerPosition) {
  const { scene } = useGLTF("/models/tower_500kv/pbr/mesh_textured_pbr.glb");

  const clonedScene = useMemo(() => {
    const cloned = scene.clone(true);

    cloned.traverse((child) => {
      if ((child as Mesh).isMesh) {
        const mesh = child as Mesh;
        mesh.castShadow = true;
        mesh.receiveShadow = true;

        const materials = Array.isArray(mesh.material)
          ? mesh.material
          : [mesh.material];

        materials.forEach((mat: Material) => {
          if ((mat as MeshStandardMaterial).isMeshStandardMaterial) {
            const stdMat = mat as MeshStandardMaterial;
            stdMat.roughness = Math.min(stdMat.roughness, 0.7);
            stdMat.metalness = Math.max(stdMat.metalness, 0.3);
          }
        });
      }
    });

    return cloned;
  }, [scene]);

  return (
    <primitive
      object={clonedScene}
      position={position}
      rotation={rotation}
      scale={[scale, scale, scale]}
    />
  );
}

// Fallback tower geometry
function FallbackTower({
  position,
  scale = 1,
}: {
  position: [number, number, number];
  scale?: number;
}) {
  return (
    <group position={position} scale={scale}>
      {/* Main tower structure */}
      <mesh position={[0, 12, 0]} castShadow>
        <boxGeometry args={[0.5, 24, 0.5]} />
        <meshStandardMaterial color="#6b7280" metalness={0.6} roughness={0.4} />
      </mesh>

      {/* Cross arms */}
      <mesh position={[0, 22, 0]} castShadow>
        <boxGeometry args={[6, 0.3, 0.3]} />
        <meshStandardMaterial color="#4b5563" metalness={0.5} roughness={0.5} />
      </mesh>
      <mesh position={[0, 18, 0]} castShadow>
        <boxGeometry args={[4, 0.3, 0.3]} />
        <meshStandardMaterial color="#4b5563" metalness={0.5} roughness={0.5} />
      </mesh>

      {/* Base */}
      <mesh position={[0, 0.5, 0]} receiveShadow>
        <boxGeometry args={[2, 1, 2]} />
        <meshStandardMaterial color="#374151" roughness={0.8} />
      </mesh>
    </group>
  );
}

// ============================================
// Single Power Line with Sag
// ============================================

function PowerLine({
  start,
  end,
  sag = 2,
  segments = 20,
  color = "#4a4a4a",
  lineWidth = 1.5,
}: PowerLineProps) {
  const curvePoints = useMemo(() => {
    const startVec = new THREE.Vector3(...start);
    const endVec = new THREE.Vector3(...end);
    const midPoint = new THREE.Vector3().lerpVectors(startVec, endVec, 0.5);

    // Add sag at middle point
    midPoint.y -= sag;

    // Create catenary-like curve
    const curve = new THREE.QuadraticBezierCurve3(startVec, midPoint, endVec);

    return curve.getPoints(segments);
  }, [start, end, sag, segments]);

  return <Line points={curvePoints} color={color} lineWidth={lineWidth} />;
}

// ============================================
// Power Lines Group
// ============================================

export function PowerLines({ lines, towers, showTowers = true }: PowerLinesProps) {
  // Default power line configuration for a substation
  const defaultLines = useMemo<PowerLineProps[]>(
    () => [
      // Main transmission lines coming into substation
      { start: [-60, 25, -30], end: [-20, 15, -15], sag: 3, color: "#3d3d3d" },
      { start: [-60, 24, -28], end: [-20, 14, -14], sag: 3.2, color: "#3d3d3d" },
      { start: [-60, 23, -26], end: [-20, 13, -13], sag: 3.4, color: "#3d3d3d" },

      // Lines going out from substation
      { start: [20, 15, -15], end: [60, 25, -30], sag: 3, color: "#3d3d3d" },
      { start: [20, 14, -14], end: [60, 24, -28], sag: 3.2, color: "#3d3d3d" },
      { start: [20, 13, -13], end: [60, 23, -26], sag: 3.4, color: "#3d3d3d" },

      // Distribution lines
      { start: [15, 10, 20], end: [50, 15, 45], sag: 2, color: "#4a4a4a" },
      { start: [-15, 10, 20], end: [-50, 15, 45], sag: 2, color: "#4a4a4a" },
    ],
    []
  );

  // Default tower positions based on power line endpoints
  const defaultTowers = useMemo<TowerPosition[]>(
    () => [
      // Incoming transmission towers
      { position: [-60, 0, -30], rotation: [0, Math.PI / 6, 0], scale: 0.5 },
      // Outgoing transmission towers
      { position: [60, 0, -30], rotation: [0, -Math.PI / 6, 0], scale: 0.5 },
      // Distribution towers
      { position: [50, 0, 45], rotation: [0, Math.PI / 4, 0], scale: 0.35 },
      { position: [-50, 0, 45], rotation: [0, -Math.PI / 4, 0], scale: 0.35 },
    ],
    []
  );

  const linesToRender = lines || defaultLines;
  const towersToRender = towers || defaultTowers;

  return (
    <group>
      {/* Power Lines */}
      {linesToRender.map((line, index) => (
        <PowerLine key={`line-${index}`} {...line} />
      ))}

      {/* Transmission Towers */}
      {showTowers &&
        towersToRender.map((tower, index) => (
          <Suspense
            key={`tower-${index}`}
            fallback={
              <FallbackTower position={tower.position} scale={tower.scale} />
            }
          >
            <TransmissionTower {...tower} />
          </Suspense>
        ))}
    </group>
  );
}

// Preload the tower model
useGLTF.preload("/models/tower_500kv/pbr/mesh_textured_pbr.glb");

export default PowerLines;
