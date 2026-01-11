// ============================================
// Power Lines Component - Overhead transmission lines
// ============================================

import { useMemo } from "react";
import { Line } from "@react-three/drei";
import * as THREE from "three";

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

interface PowerLinesProps {
  lines?: PowerLineProps[];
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
    const curve = new THREE.QuadraticBezierCurve3(
      startVec,
      midPoint,
      endVec
    );

    return curve.getPoints(segments);
  }, [start, end, sag, segments]);

  return (
    <Line
      points={curvePoints}
      color={color}
      lineWidth={lineWidth}
    />
  );
}

// ============================================
// Power Lines Group
// ============================================

export function PowerLines({ lines }: PowerLinesProps) {
  // Default power line configuration for a substation
  const defaultLines = useMemo<PowerLineProps[]>(() => [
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
  ], []);

  const linesToRender = lines || defaultLines;

  return (
    <group>
      {linesToRender.map((line, index) => (
        <PowerLine key={index} {...line} />
      ))}
    </group>
  );
}

export default PowerLines;
