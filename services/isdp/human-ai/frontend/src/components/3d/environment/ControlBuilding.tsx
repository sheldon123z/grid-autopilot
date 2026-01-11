// ============================================
// Control Building Component - Substation control room
// ============================================


// ============================================
// Types
// ============================================

interface ControlBuildingProps {
  position?: [number, number, number];
  scale?: number;
}

// ============================================
// Control Building Component
// ============================================

export function ControlBuilding({
  position = [-35, 0, 30],
  scale = 1,
}: ControlBuildingProps) {
  return (
    <group position={position} scale={scale}>
      {/* Main building body */}
      <mesh position={[0, 4, 0]} castShadow receiveShadow>
        <boxGeometry args={[20, 8, 10]} />
        <meshStandardMaterial
          color="#4a5568"
          roughness={0.8}
          metalness={0.2}
        />
      </mesh>

      {/* Roof */}
      <mesh position={[0, 8.5, 0]} castShadow>
        <boxGeometry args={[21, 1, 11]} />
        <meshStandardMaterial
          color="#2d3748"
          roughness={0.9}
          metalness={0.3}
        />
      </mesh>

      {/* Windows - front */}
      {[-6, -2, 2, 6].map((x, i) => (
        <mesh key={`front-${i}`} position={[x, 4, 5.01]} castShadow>
          <boxGeometry args={[2.5, 3, 0.1]} />
          <meshStandardMaterial
            color="#1e3a5f"
            emissive="#1e3a5f"
            emissiveIntensity={0.3}
            roughness={0.1}
            metalness={0.8}
          />
        </mesh>
      ))}

      {/* Windows - back */}
      {[-6, -2, 2, 6].map((x, i) => (
        <mesh key={`back-${i}`} position={[x, 4, -5.01]} castShadow>
          <boxGeometry args={[2.5, 3, 0.1]} />
          <meshStandardMaterial
            color="#1e3a5f"
            emissive="#1e3a5f"
            emissiveIntensity={0.3}
            roughness={0.1}
            metalness={0.8}
          />
        </mesh>
      ))}

      {/* Door */}
      <mesh position={[0, 2, 5.01]} castShadow>
        <boxGeometry args={[2, 4, 0.1]} />
        <meshStandardMaterial
          color="#374151"
          roughness={0.7}
          metalness={0.3}
        />
      </mesh>

      {/* AC units on roof */}
      {[-7, 7].map((x, i) => (
        <mesh key={`ac-${i}`} position={[x, 9.5, 0]} castShadow>
          <boxGeometry args={[3, 1.5, 2]} />
          <meshStandardMaterial
            color="#6b7280"
            roughness={0.6}
            metalness={0.4}
          />
        </mesh>
      ))}

      {/* Antenna on roof */}
      <mesh position={[0, 12, 0]} castShadow>
        <cylinderGeometry args={[0.1, 0.1, 5, 8]} />
        <meshStandardMaterial
          color="#9ca3af"
          roughness={0.3}
          metalness={0.7}
        />
      </mesh>

      {/* Foundation/steps */}
      <mesh position={[0, 0.25, 6]} receiveShadow>
        <boxGeometry args={[6, 0.5, 2]} />
        <meshStandardMaterial
          color="#6b7280"
          roughness={0.9}
          metalness={0.1}
        />
      </mesh>
    </group>
  );
}

export default ControlBuilding;
