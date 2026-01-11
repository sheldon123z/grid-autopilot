// ============================================
// Sky Dome Component - Realistic sky background
// ============================================

import { Sky } from "@react-three/drei";

// ============================================
// Types
// ============================================

interface SkyDomeProps {
  sunPosition?: [number, number, number];
  turbidity?: number;
  rayleigh?: number;
  mieCoefficient?: number;
  mieDirectionalG?: number;
}

// ============================================
// Sky Dome Component
// ============================================

export function SkyDome({
  sunPosition = [100, 20, 100],
  turbidity = 8,
  rayleigh = 0.5,
  mieCoefficient = 0.005,
  mieDirectionalG = 0.8,
}: SkyDomeProps) {
  return (
    <Sky
      distance={450000}
      sunPosition={sunPosition}
      turbidity={turbidity}
      rayleigh={rayleigh}
      mieCoefficient={mieCoefficient}
      mieDirectionalG={mieDirectionalG}
    />
  );
}

export default SkyDome;
