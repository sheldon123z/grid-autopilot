// ============================================
// Fence Component - Substation perimeter fence
// ============================================

import { useMemo } from "react";
import * as THREE from "three";

// ============================================
// Types
// ============================================

interface FenceProps {
  bounds?: {
    minX: number;
    maxX: number;
    minZ: number;
    maxZ: number;
  };
  height?: number;
  postSpacing?: number;
  color?: string;
}

// ============================================
// Fence Post Component
// ============================================

function FencePost({
  position,
  height,
  color,
}: {
  position: [number, number, number];
  height: number;
  color: string;
}) {
  return (
    <group position={position}>
      {/* Post */}
      <mesh position={[0, height / 2, 0]} castShadow>
        <cylinderGeometry args={[0.1, 0.1, height, 8]} />
        <meshStandardMaterial color={color} roughness={0.6} metalness={0.4} />
      </mesh>
      {/* Top cap */}
      <mesh position={[0, height + 0.1, 0]} castShadow>
        <sphereGeometry args={[0.15, 8, 8]} />
        <meshStandardMaterial color={color} roughness={0.6} metalness={0.4} />
      </mesh>
    </group>
  );
}

// ============================================
// Fence Section Component
// ============================================

function FenceSection({
  start,
  end,
  height,
  color,
}: {
  start: [number, number, number];
  end: [number, number, number];
  height: number;
  color: string;
}) {
  const { geometry, position, rotation } = useMemo(() => {
    const startVec = new THREE.Vector3(...start);
    const endVec = new THREE.Vector3(...end);
    const length = startVec.distanceTo(endVec);
    const midPoint = new THREE.Vector3().lerpVectors(startVec, endVec, 0.5);

    // Calculate rotation
    const direction = new THREE.Vector3().subVectors(endVec, startVec).normalize();
    const angle = Math.atan2(direction.x, direction.z);

    return {
      geometry: [length, height, 0.05] as [number, number, number],
      position: [midPoint.x, height / 2, midPoint.z] as [number, number, number],
      rotation: [0, angle, 0] as [number, number, number],
    };
  }, [start, end, height]);

  return (
    <mesh position={position} rotation={rotation} castShadow>
      <boxGeometry args={geometry} />
      <meshStandardMaterial
        color={color}
        transparent
        opacity={0.3}
        side={THREE.DoubleSide}
      />
    </mesh>
  );
}

// ============================================
// Fence Component
// ============================================

export function Fence({
  bounds = { minX: -45, maxX: 45, minZ: -35, maxZ: 45 },
  height = 3,
  postSpacing = 8,
  color = "#6b7280",
}: FenceProps) {
  const { posts, sections } = useMemo(() => {
    const postPositions: [number, number, number][] = [];
    const sectionData: { start: [number, number, number]; end: [number, number, number] }[] = [];

    // Generate posts and sections for each side
    const sides = [
      { start: [bounds.minX, 0, bounds.minZ], end: [bounds.maxX, 0, bounds.minZ] }, // Front
      { start: [bounds.maxX, 0, bounds.minZ], end: [bounds.maxX, 0, bounds.maxZ] }, // Right
      { start: [bounds.maxX, 0, bounds.maxZ], end: [bounds.minX, 0, bounds.maxZ] }, // Back
      { start: [bounds.minX, 0, bounds.maxZ], end: [bounds.minX, 0, bounds.minZ] }, // Left
    ];

    sides.forEach((side) => {
      const startVec = new THREE.Vector3(...side.start as [number, number, number]);
      const endVec = new THREE.Vector3(...side.end as [number, number, number]);
      const length = startVec.distanceTo(endVec);
      const numPosts = Math.ceil(length / postSpacing);

      for (let i = 0; i <= numPosts; i++) {
        const t = i / numPosts;
        const pos = new THREE.Vector3().lerpVectors(startVec, endVec, t);
        postPositions.push([pos.x, 0, pos.z]);

        if (i < numPosts) {
          const nextT = (i + 1) / numPosts;
          const nextPos = new THREE.Vector3().lerpVectors(startVec, endVec, nextT);
          sectionData.push({
            start: [pos.x, 0, pos.z],
            end: [nextPos.x, 0, nextPos.z],
          });
        }
      }
    });

    return { posts: postPositions, sections: sectionData };
  }, [bounds, postSpacing]);

  return (
    <group>
      {/* Fence posts */}
      {posts.map((pos, i) => (
        <FencePost key={`post-${i}`} position={pos} height={height} color={color} />
      ))}

      {/* Wire mesh sections */}
      {sections.map((section, i) => (
        <FenceSection
          key={`section-${i}`}
          start={section.start}
          end={section.end}
          height={height}
          color={color}
        />
      ))}

      {/* Top rail */}
      {sections.map((section, i) => (
        <FenceSection
          key={`rail-${i}`}
          start={[section.start[0], height, section.start[2]]}
          end={[section.end[0], height, section.end[2]]}
          height={0.08}
          color={color}
        />
      ))}
    </group>
  );
}

export default Fence;
