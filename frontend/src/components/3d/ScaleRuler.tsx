// ============================================
// Scale Ruler Component - 3D Reference Scale
// ============================================

import { useMemo } from "react";
import { Html, Line } from "@react-three/drei";
import * as THREE from "three";

// ============================================
// Types
// ============================================

interface ScaleRulerProps {
  position?: [number, number, number];
  length?: number;
  unit?: string;
  divisions?: number;
  color?: string;
}

// ============================================
// Scale Ruler Component
// ============================================

export function ScaleRuler({
  position = [-40, 0.1, -40],
  length = 20,
  unit = "m",
  divisions = 4,
  color = "#00f0ff",
}: ScaleRulerProps) {
  // Generate tick positions
  const ticks = useMemo(() => {
    const tickPositions: number[] = [];
    for (let i = 0; i <= divisions; i++) {
      tickPositions.push((i / divisions) * length);
    }
    return tickPositions;
  }, [length, divisions]);

  // Main line points
  const mainLinePoints = useMemo(() => {
    return [
      new THREE.Vector3(0, 0, 0),
      new THREE.Vector3(length, 0, 0),
    ];
  }, [length]);

  return (
    <group position={position}>
      {/* Main axis line */}
      <Line
        points={mainLinePoints}
        color={color}
        lineWidth={2}
      />

      {/* Tick marks and labels */}
      {ticks.map((pos, index) => {
        const value = Math.round((pos / length) * length);
        const isEndpoint = index === 0 || index === ticks.length - 1;
        const tickHeight = isEndpoint ? 1.0 : 0.6;

        return (
          <group key={index} position={[pos, 0, 0]}>
            {/* Vertical tick mark */}
            <Line
              points={[
                new THREE.Vector3(0, 0, 0),
                new THREE.Vector3(0, tickHeight, 0),
              ]}
              color={color}
              lineWidth={isEndpoint ? 2 : 1}
            />

            {/* End markers - vertical posts */}
            {isEndpoint && (
              <mesh position={[0, tickHeight / 2, 0]}>
                <boxGeometry args={[0.15, tickHeight, 0.15]} />
                <meshBasicMaterial color={color} transparent opacity={0.8} />
              </mesh>
            )}

            {/* Label */}
            <Html
              position={[0, -0.8, 0]}
              center
              zIndexRange={[0, 5]}
              style={{
                pointerEvents: "none",
                zIndex: 5,
              }}
            >
              <span
                className="text-xs font-mono whitespace-nowrap"
                style={{
                  color: color,
                  textShadow: "0 0 4px rgba(0, 240, 255, 0.5)",
                }}
              >
                {value}{unit}
              </span>
            </Html>
          </group>
        );
      })}

      {/* Scale ruler label */}
      <Html
        position={[length / 2, 2, 0]}
        center
        zIndexRange={[0, 5]}
        style={{
          pointerEvents: "none",
          zIndex: 5,
        }}
      >
        <div
          className="text-xs font-medium px-2 py-1 rounded bg-grid-surface/80 border border-grid-border"
          style={{
            color: color,
          }}
        >
          Scale Reference
        </div>
      </Html>
    </group>
  );
}

export default ScaleRuler;
