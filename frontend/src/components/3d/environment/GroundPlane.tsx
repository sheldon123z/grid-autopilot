// ============================================
// Ground Plane Component - Realistic terrain
// ============================================

import { useMemo } from "react";
import * as THREE from "three";

// ============================================
// Types
// ============================================

interface GroundPlaneProps {
  size?: number;
  color?: string;
  secondaryColor?: string;
  roughness?: number;
  metalness?: number;
}

// ============================================
// Ground Plane Component
// ============================================

export function GroundPlane({
  size = 200,
  color = "#1a3328",        // Dark green-gray for substation ground
  secondaryColor = "#2a4a3d",  // Slightly lighter for variation
  roughness = 0.95,
  metalness = 0.05,
}: GroundPlaneProps) {
  // Create a procedural texture for ground variation
  const groundTexture = useMemo(() => {
    const canvas = document.createElement("canvas");
    canvas.width = 512;
    canvas.height = 512;
    const ctx = canvas.getContext("2d");

    if (ctx) {
      // Base color
      ctx.fillStyle = color;
      ctx.fillRect(0, 0, 512, 512);

      // Add some noise/variation
      for (let i = 0; i < 500; i++) {
        const x = Math.random() * 512;
        const y = Math.random() * 512;
        const radius = Math.random() * 3 + 1;
        ctx.fillStyle = Math.random() > 0.5 ? secondaryColor : color;
        ctx.beginPath();
        ctx.arc(x, y, radius, 0, Math.PI * 2);
        ctx.fill();
      }
    }

    const texture = new THREE.CanvasTexture(canvas);
    texture.wrapS = THREE.RepeatWrapping;
    texture.wrapT = THREE.RepeatWrapping;
    texture.repeat.set(8, 8);

    return texture;
  }, [color, secondaryColor]);

  return (
    <group>
      {/* Main ground plane */}
      <mesh
        rotation={[-Math.PI / 2, 0, 0]}
        position={[0, -0.5, 0]}
        receiveShadow
      >
        <planeGeometry args={[size, size, 32, 32]} />
        <meshStandardMaterial
          map={groundTexture}
          roughness={roughness}
          metalness={metalness}
        />
      </mesh>

      {/* Substation foundation area - concrete pad */}
      <mesh
        rotation={[-Math.PI / 2, 0, 0]}
        position={[0, -0.48, 0]}
        receiveShadow
      >
        <planeGeometry args={[80, 60]} />
        <meshStandardMaterial
          color="#3d4a47"  // Concrete gray
          roughness={0.9}
          metalness={0.1}
        />
      </mesh>

      {/* Gravel area around equipment */}
      <mesh
        rotation={[-Math.PI / 2, 0, 0]}
        position={[0, -0.46, 0]}
        receiveShadow
      >
        <planeGeometry args={[70, 50]} />
        <meshStandardMaterial
          color="#5a5a5a"  // Gravel gray
          roughness={1.0}
          metalness={0.0}
        />
      </mesh>
    </group>
  );
}

export default GroundPlane;
