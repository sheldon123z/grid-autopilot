# Digital Twin 3D Visualization Frontend Architecture

## Overview

This document outlines the frontend architecture for the Digital Twin 3D visualization feature within the Grid AutoPilot system. The design integrates with the existing React/TypeScript/Zustand architecture at `services/isdp/human_ai/frontend/`.

---

## 1. Component Tree Diagram

```
src/
├── pages/
│   └── gmcp/
│       └── DigitalTwin.tsx                    # Main page entry point
│
├── components/
│   └── DigitalTwin/
│       ├── index.ts                           # Barrel export
│       │
│       ├── Scene/                             # 3D Scene Components
│       │   ├── DigitalTwinCanvas.tsx          # Main R3F Canvas wrapper
│       │   ├── SceneEnvironment.tsx           # Lighting, fog, ground plane
│       │   ├── CameraController.tsx           # Orbit controls, camera presets
│       │   ├── GridHelper.tsx                 # Reference grid overlay
│       │   └── SelectionOutline.tsx           # Highlight selected objects
│       │
│       ├── Equipment/                         # 3D Equipment Models
│       │   ├── EquipmentGroup.tsx             # Container for all equipment
│       │   ├── Substation.tsx                 # Substation 3D model
│       │   ├── Transformer.tsx                # Transformer 3D model
│       │   ├── Breaker.tsx                    # Circuit breaker model
│       │   ├── BusBar.tsx                     # Bus bar line model
│       │   ├── TransmissionLine.tsx           # Power line with catenary curve
│       │   ├── Generator.tsx                  # Generator model
│       │   ├── Load.tsx                       # Load indicator model
│       │   └── EquipmentStatus.tsx            # Status indicator overlay
│       │
│       ├── Topology/                          # Network Topology Overlay
│       │   ├── TopologyOverlay.tsx            # 2D/3D topology switch wrapper
│       │   ├── TopologyGraph2D.tsx            # 2D SVG/Canvas topology view
│       │   ├── TopologyGraph3D.tsx            # 3D line connections
│       │   ├── PowerFlowArrow.tsx             # Animated directional arrows
│       │   ├── PowerFlowParticles.tsx         # Particle system for flow
│       │   └── FaultHighlight.tsx             # Fault zone highlighting
│       │
│       ├── Controls/                          # UI Control Panels
│       │   ├── ViewModeToggle.tsx             # 2D/3D view toggle
│       │   ├── ScenarioSelector.tsx           # Scenario dropdown
│       │   ├── PlaybackControls.tsx           # Play/pause/speed/timeline
│       │   ├── TimelineSlider.tsx             # Scenario timeline scrubber
│       │   ├── EventInjector.tsx              # What-if event panel
│       │   ├── LayerControls.tsx              # Toggle visibility layers
│       │   └── CameraPresets.tsx              # Predefined camera positions
│       │
│       ├── Panels/                            # Information Panels
│       │   ├── EquipmentInfoPanel.tsx         # Selected equipment details
│       │   ├── SystemOverviewPanel.tsx        # System-wide metrics
│       │   ├── EventLogPanel.tsx              # Simulation event log
│       │   ├── AlertNotificationPanel.tsx    # Real-time alert display
│       │   └── MiniMap.tsx                    # Overview minimap
│       │
│       ├── Indicators/                        # Status Indicators
│       │   ├── ConnectionStatus.tsx           # WebSocket connection badge
│       │   ├── SimulationStatus.tsx           # Simulation state indicator
│       │   ├── LoadingOverlay.tsx             # 3D asset loading progress
│       │   └── PerformanceMonitor.tsx         # FPS/memory stats (dev mode)
│       │
│       └── Hooks/                             # Custom React Hooks
│           ├── useDigitalTwinScene.ts         # Scene state management
│           ├── useEquipmentSelection.ts       # Selection logic
│           ├── useScenarioPlayback.ts         # Playback state logic
│           ├── usePowerFlowAnimation.ts       # Flow animation timing
│           ├── useWebSocketConnection.ts      # WS connection handling
│           └── useKeyboardShortcuts.ts        # Keyboard navigation
│
├── stores/
│   ├── digitalTwinStore.ts                    # Main digital twin state
│   └── scenarioStore.ts                       # Scenario/simulation state
│
├── services/
│   ├── digitalTwinApi.ts                      # REST API client
│   └── digitalTwinWebSocket.ts                # WebSocket client
│
└── types/
    └── digitalTwin.ts                         # Type definitions
```

---

## 2. State Management Design (Zustand Stores)

### 2.1 Digital Twin Store (`digitalTwinStore.ts`)

```typescript
// ============================================
// Digital Twin Store - State Interface
// ============================================

import { create } from "zustand";
import { subscribeWithSelector } from "zustand/middleware";

// Equipment state from backend
interface EquipmentState {
  id: string;
  type: "substation" | "transformer" | "breaker" | "busbar" | "line" | "generator" | "load";
  name: string;
  position: { x: number; y: number; z: number };
  rotation?: { x: number; y: number; z: number };
  status: "normal" | "warning" | "fault" | "maintenance" | "offline";
  voltageLevel: string;
  measurements: {
    voltage?: number;
    current?: number;
    activePower?: number;
    reactivePower?: number;
    frequency?: number;
    temperature?: number;
  };
  alarms: string[];
  metadata: Record<string, unknown>;
}

// Power flow data
interface PowerFlowData {
  branchId: string;
  fromEquipment: string;
  toEquipment: string;
  activePowerMW: number;
  reactivePowerMVAR: number;
  currentA: number;
  loadingPercent: number;
  direction: "forward" | "reverse";
}

// Connection topology
interface TopologyEdge {
  id: string;
  source: string;
  target: string;
  type: "connected" | "switched" | "protected";
  status: "closed" | "open";
}

// View settings
interface ViewSettings {
  mode: "3d" | "2d";
  showPowerFlow: boolean;
  showLabels: boolean;
  showMeasurements: boolean;
  showTopology: boolean;
  showFaultZones: boolean;
  colorMode: "status" | "voltage" | "loading" | "temperature";
  cameraPreset: "overview" | "substation" | "line" | "custom";
}

// Store state
interface DigitalTwinState {
  // Equipment data
  equipment: Map<string, EquipmentState>;
  topology: TopologyEdge[];
  powerFlow: PowerFlowData[];

  // Selection
  selectedEquipmentId: string | null;
  hoveredEquipmentId: string | null;
  selectedEquipment: EquipmentState | null;

  // View settings
  viewSettings: ViewSettings;

  // Camera state
  cameraPosition: { x: number; y: number; z: number };
  cameraTarget: { x: number; y: number; z: number };

  // Loading states
  isLoading: boolean;
  isInitialized: boolean;
  loadingProgress: number;

  // Connection state
  wsConnected: boolean;
  lastUpdateTime: string | null;
  updateFrequency: number; // updates per second

  // Fault highlighting
  faultZones: string[];
  affectedEquipment: string[];

  // Error state
  error: string | null;

  // Actions - Data operations
  initializeScene: () => Promise<void>;
  updateEquipmentState: (id: string, state: Partial<EquipmentState>) => void;
  updatePowerFlow: (flows: PowerFlowData[]) => void;
  updateTopology: (edges: TopologyEdge[]) => void;

  // Actions - Selection
  selectEquipment: (id: string | null) => void;
  setHoveredEquipment: (id: string | null) => void;
  focusOnEquipment: (id: string) => void;

  // Actions - View settings
  setViewMode: (mode: "3d" | "2d") => void;
  toggleLayer: (layer: keyof Pick<ViewSettings, "showPowerFlow" | "showLabels" | "showMeasurements" | "showTopology" | "showFaultZones">) => void;
  setColorMode: (mode: ViewSettings["colorMode"]) => void;
  setCameraPreset: (preset: ViewSettings["cameraPreset"]) => void;

  // Actions - Camera
  setCameraPosition: (position: { x: number; y: number; z: number }) => void;
  setCameraTarget: (target: { x: number; y: number; z: number }) => void;
  resetCamera: () => void;

  // Actions - Fault handling
  highlightFaultZone: (equipmentIds: string[]) => void;
  clearFaultHighlights: () => void;

  // Actions - WebSocket
  connectWebSocket: () => Promise<void>;
  disconnectWebSocket: () => void;

  // Actions - Utilities
  clearError: () => void;
  reset: () => void;
}

// Initial state
const initialState = {
  equipment: new Map(),
  topology: [],
  powerFlow: [],
  selectedEquipmentId: null,
  hoveredEquipmentId: null,
  selectedEquipment: null,
  viewSettings: {
    mode: "3d" as const,
    showPowerFlow: true,
    showLabels: true,
    showMeasurements: false,
    showTopology: true,
    showFaultZones: true,
    colorMode: "status" as const,
    cameraPreset: "overview" as const,
  },
  cameraPosition: { x: 50, y: 50, z: 50 },
  cameraTarget: { x: 0, y: 0, z: 0 },
  isLoading: false,
  isInitialized: false,
  loadingProgress: 0,
  wsConnected: false,
  lastUpdateTime: null,
  updateFrequency: 0,
  faultZones: [],
  affectedEquipment: [],
  error: null,
};

// Store implementation
export const useDigitalTwinStore = create<DigitalTwinState>()(
  subscribeWithSelector((set, get) => ({
    ...initialState,

    // Implementation details...
  }))
);

// Selectors
export const selectEquipmentList = (state: DigitalTwinState) =>
  Array.from(state.equipment.values());

export const selectEquipmentByType = (state: DigitalTwinState, type: EquipmentState["type"]) =>
  Array.from(state.equipment.values()).filter(e => e.type === type);

export const selectFaultedEquipment = (state: DigitalTwinState) =>
  Array.from(state.equipment.values()).filter(e => e.status === "fault");

export const selectEquipmentCount = (state: DigitalTwinState) => ({
  total: state.equipment.size,
  normal: Array.from(state.equipment.values()).filter(e => e.status === "normal").length,
  warning: Array.from(state.equipment.values()).filter(e => e.status === "warning").length,
  fault: Array.from(state.equipment.values()).filter(e => e.status === "fault").length,
});
```

### 2.2 Scenario Store (`scenarioStore.ts`)

```typescript
// ============================================
// Scenario Store - Simulation & Playback State
// ============================================

import { create } from "zustand";

// Scenario definition
interface Scenario {
  id: string;
  name: string;
  description: string;
  duration: number; // seconds
  events: ScenarioEvent[];
  createdAt: string;
  category: "fault" | "restoration" | "switching" | "custom";
}

// Time-stamped event in scenario
interface ScenarioEvent {
  id: string;
  timestamp: number; // seconds from start
  type: "fault" | "switching" | "load_change" | "generation_change" | "protection_trip";
  equipmentId: string;
  description: string;
  parameters: Record<string, unknown>;
}

// Playback state
interface PlaybackState {
  isPlaying: boolean;
  isPaused: boolean;
  speed: number; // 0.5x, 1x, 2x, 4x
  currentTime: number; // seconds
  duration: number;
}

// What-if injection
interface EventInjection {
  id: string;
  type: ScenarioEvent["type"];
  equipmentId: string;
  parameters: Record<string, unknown>;
  injectedAt: string;
}

interface ScenarioState {
  // Available scenarios
  scenarios: Scenario[];
  selectedScenarioId: string | null;
  selectedScenario: Scenario | null;

  // Playback
  playback: PlaybackState;

  // Event log during playback
  eventLog: ScenarioEvent[];

  // What-if injections
  injections: EventInjection[];
  isWhatIfMode: boolean;

  // Loading states
  isLoadingScenarios: boolean;
  isExecutingScenario: boolean;

  // Error state
  error: string | null;

  // Actions - Scenario management
  loadScenarios: () => Promise<void>;
  selectScenario: (id: string | null) => void;
  createScenario: (scenario: Omit<Scenario, "id" | "createdAt">) => Promise<Scenario>;

  // Actions - Playback
  play: () => void;
  pause: () => void;
  stop: () => void;
  seek: (time: number) => void;
  setSpeed: (speed: number) => void;
  stepForward: () => void;
  stepBackward: () => void;

  // Actions - What-if
  enableWhatIfMode: () => void;
  disableWhatIfMode: () => void;
  injectEvent: (event: Omit<EventInjection, "id" | "injectedAt">) => void;
  clearInjections: () => void;

  // Actions - Utilities
  clearEventLog: () => void;
  clearError: () => void;
  reset: () => void;
}

// Initial playback state
const initialPlayback: PlaybackState = {
  isPlaying: false,
  isPaused: false,
  speed: 1,
  currentTime: 0,
  duration: 0,
};

// Initial state
const initialState = {
  scenarios: [],
  selectedScenarioId: null,
  selectedScenario: null,
  playback: initialPlayback,
  eventLog: [],
  injections: [],
  isWhatIfMode: false,
  isLoadingScenarios: false,
  isExecutingScenario: false,
  error: null,
};

export const useScenarioStore = create<ScenarioState>((set, get) => ({
  ...initialState,

  // Implementation details...
}));

// Selectors
export const selectPlaybackProgress = (state: ScenarioState) =>
  state.playback.duration > 0
    ? (state.playback.currentTime / state.playback.duration) * 100
    : 0;

export const selectUpcomingEvents = (state: ScenarioState) =>
  state.selectedScenario?.events.filter(
    e => e.timestamp > state.playback.currentTime
  ).slice(0, 5) || [];

export const selectPastEvents = (state: ScenarioState) =>
  state.eventLog.slice(-10);
```

---

## 3. 3D Library Recommendation

### Primary Recommendation: **React Three Fiber (R3F)** with **@react-three/drei**

#### Rationale

| Factor | React Three Fiber | Babylon.js React | Raw Three.js |
|--------|-------------------|------------------|--------------|
| React Integration | Native (declarative) | Wrapper-based | Manual |
| Learning Curve | Moderate | Steep | Steep |
| Bundle Size | ~150KB (tree-shakeable) | ~800KB | ~150KB |
| Ecosystem | Excellent (drei, postprocessing) | Good | Manual |
| Community | Very Active | Active | Huge |
| Performance | Excellent | Excellent | Excellent |
| TypeScript Support | Excellent | Good | Good |
| Accessibility | Via React patterns | Limited | Manual |

#### Required Dependencies

```json
{
  "dependencies": {
    "@react-three/fiber": "^8.15.0",
    "@react-three/drei": "^9.96.0",
    "@react-three/postprocessing": "^2.16.0",
    "three": "^0.160.0",
    "zustand": "^4.5.0",
    "leva": "^0.9.35"
  },
  "devDependencies": {
    "@types/three": "^0.160.0"
  }
}
```

#### Key Features Utilized

1. **@react-three/drei utilities:**
   - `OrbitControls` - Camera interaction
   - `Environment` - HDR lighting
   - `Float` - Subtle animations
   - `Html` - DOM overlays in 3D
   - `Line` - Power flow lines
   - `Text` - Equipment labels
   - `useGLTF` - 3D model loading
   - `Edges` - Selection highlighting
   - `Billboard` - Always-facing labels
   - `Sparkles` - Power flow particles

2. **Performance optimizations:**
   - `Instances` - Hardware instancing for repeated equipment
   - `Preload` - Asset preloading
   - `useFrame` with delta-based updates
   - `Suspense` boundaries

3. **Post-processing effects:**
   - `EffectComposer`
   - `Outline` - Selection glow
   - `Bloom` - Power flow glow
   - `Vignette` - Cinematic effect

#### Alternative: 2D Topology with D3.js/React Flow

For the 2D topology mode, consider:
- **@xyflow/react** (formerly React Flow) - For node-based topology
- **D3.js** - For custom force-directed graphs
- **vis-network** - For large-scale networks

---

## 4. Routing Configuration

### Updated Navigation Items (`appStore.ts`)

```typescript
// Add to existing navigationItems array in appStore.ts
{
  id: "digital-twin",
  label: "Digital Twin",
  labelZh: "数字孪生",
  icon: "Box",  // Lucide icon
  path: "/gmcp/digital-twin",
  platform: "gmcp",
}
```

### Route Configuration (`App.tsx`)

```typescript
// Add to GMCP routes section
import { DigitalTwin } from "./pages/gmcp/DigitalTwin";

// Inside Routes
<Route path="gmcp">
  <Route index element={<Navigate to="data-sources" replace />} />
  <Route path="data-sources" element={<DataSourceManager />} />
  <Route path="time-series" element={<TimeSeriesAnalyzer />} />
  <Route path="topology" element={<TopologyViewer />} />
  <Route path="knowledge" element={<KnowledgeGraphExplorer />} />
  <Route path="consistency" element={<ConsistencyChecker />} />
  {/* New Digital Twin route */}
  <Route path="digital-twin" element={<DigitalTwin />} />
</Route>
```

### Deep Linking Support

The Digital Twin page should support URL parameters for direct linking:

```
/gmcp/digital-twin                        # Default overview
/gmcp/digital-twin?equipment=TR-001       # Focus on specific equipment
/gmcp/digital-twin?scenario=fault-001     # Load and play scenario
/gmcp/digital-twin?view=2d                # Start in 2D mode
/gmcp/digital-twin?fault=active           # Highlight active faults
```

---

## 5. Accessibility Considerations

### 5.1 Keyboard Navigation

| Key/Shortcut | Action |
|--------------|--------|
| `Tab` / `Shift+Tab` | Navigate between UI controls |
| `Arrow Keys` | Pan camera (when canvas focused) |
| `+` / `-` | Zoom in/out |
| `R` | Reset camera to default position |
| `Space` | Play/pause scenario |
| `[` / `]` | Decrease/increase playback speed |
| `Escape` | Deselect equipment, close panels |
| `F` | Focus on selected equipment |
| `1-5` | Switch camera presets |
| `?` | Open keyboard shortcuts help |

### 5.2 Screen Reader Support

```typescript
// Equipment announcements
const announceEquipmentSelection = (equipment: EquipmentState) => {
  const announcement = `Selected ${equipment.name}, ${equipment.type},
    status ${equipment.status}, voltage level ${equipment.voltageLevel}`;

  // Use live region for announcements
  const liveRegion = document.getElementById("a11y-announcements");
  if (liveRegion) {
    liveRegion.textContent = announcement;
  }
};

// Include in layout
<div
  id="a11y-announcements"
  role="status"
  aria-live="polite"
  aria-atomic="true"
  className="sr-only"
/>
```

### 5.3 Alternative Representations

- **Data Table View**: Provide equipment list in tabular format
- **Text Description**: Describe scene state for screen readers
- **High Contrast Mode**: Support system high contrast preferences
- **Reduced Motion**: Respect `prefers-reduced-motion` for animations

```typescript
// Reduced motion hook
const usePrefersReducedMotion = () => {
  const [prefersReducedMotion, setPrefersReducedMotion] = useState(false);

  useEffect(() => {
    const mediaQuery = window.matchMedia("(prefers-reduced-motion: reduce)");
    setPrefersReducedMotion(mediaQuery.matches);

    const handler = (e: MediaQueryListEvent) => setPrefersReducedMotion(e.matches);
    mediaQuery.addEventListener("change", handler);
    return () => mediaQuery.removeEventListener("change", handler);
  }, []);

  return prefersReducedMotion;
};
```

### 5.4 Focus Management

```typescript
// Focus trap for modal panels
import { FocusTrap } from "@radix-ui/react-focus-trap";

// Skip link for 3D canvas
<a href="#main-controls" className="sr-only focus:not-sr-only">
  Skip to controls
</a>
```

---

## 6. Performance Optimization Strategies

### 6.1 3D Rendering Optimizations

#### Level of Detail (LOD)

```typescript
import { LOD } from "three";
import { useFrame } from "@react-three/fiber";

function EquipmentWithLOD({ equipment }: { equipment: EquipmentState }) {
  const lodRef = useRef<LOD>(null);

  useFrame(({ camera }) => {
    lodRef.current?.update(camera);
  });

  return (
    <lod ref={lodRef}>
      {/* High detail - close range */}
      <mesh>
        <boxGeometry args={[1, 1, 1, 8, 8, 8]} />
      </mesh>
      {/* Medium detail - medium range */}
      <mesh>
        <boxGeometry args={[1, 1, 1, 4, 4, 4]} />
      </mesh>
      {/* Low detail - far range */}
      <mesh>
        <boxGeometry args={[1, 1, 1, 2, 2, 2]} />
      </mesh>
    </lod>
  );
}
```

#### Instance Rendering for Repeated Equipment

```typescript
import { Instances, Instance } from "@react-three/drei";

function TransformerInstances({ transformers }: { transformers: EquipmentState[] }) {
  return (
    <Instances limit={1000} range={1000}>
      <boxGeometry args={[2, 3, 2]} />
      <meshStandardMaterial />

      {transformers.map((transformer) => (
        <Instance
          key={transformer.id}
          position={[transformer.position.x, transformer.position.y, transformer.position.z]}
          color={getStatusColor(transformer.status)}
        />
      ))}
    </Instances>
  );
}
```

#### Frustum Culling & Occlusion

```typescript
// Automatic in Three.js, ensure objects have proper bounding boxes
mesh.frustumCulled = true;
mesh.geometry.computeBoundingBox();
mesh.geometry.computeBoundingSphere();
```

### 6.2 Data Update Optimizations

#### Batched State Updates

```typescript
// In digitalTwinStore.ts
updateEquipmentBatch: (updates: Array<{ id: string; state: Partial<EquipmentState> }>) => {
  set((current) => {
    const newEquipment = new Map(current.equipment);

    for (const { id, state } of updates) {
      const existing = newEquipment.get(id);
      if (existing) {
        newEquipment.set(id, { ...existing, ...state });
      }
    }

    return { equipment: newEquipment };
  });
},
```

#### Throttled WebSocket Updates

```typescript
import { throttle } from "lodash-es";

const throttledUpdate = throttle((data: EquipmentState[]) => {
  useDigitalTwinStore.getState().updateEquipmentBatch(
    data.map(e => ({ id: e.id, state: e }))
  );
}, 100); // Max 10 updates per second for visual changes
```

#### Virtualized Equipment List

```typescript
import { useVirtualizer } from "@tanstack/react-virtual";

function EquipmentListPanel({ equipment }: { equipment: EquipmentState[] }) {
  const parentRef = useRef<HTMLDivElement>(null);

  const virtualizer = useVirtualizer({
    count: equipment.length,
    getScrollElement: () => parentRef.current,
    estimateSize: () => 60,
    overscan: 5,
  });

  return (
    <div ref={parentRef} className="h-[400px] overflow-auto">
      <div style={{ height: virtualizer.getTotalSize() }}>
        {virtualizer.getVirtualItems().map((virtualItem) => (
          <EquipmentListItem
            key={equipment[virtualItem.index].id}
            equipment={equipment[virtualItem.index]}
            style={{
              transform: `translateY(${virtualItem.start}px)`,
            }}
          />
        ))}
      </div>
    </div>
  );
}
```

### 6.3 Asset Loading Strategy

#### Progressive Loading with Suspense

```typescript
import { Suspense } from "react";
import { useProgress, Html } from "@react-three/drei";

function LoadingFallback() {
  const { progress, active } = useProgress();

  return (
    <Html center>
      <div className="bg-grid-surface p-4 rounded-lg">
        <div className="w-48 h-2 bg-grid-panel rounded-full overflow-hidden">
          <div
            className="h-full bg-grid-accent transition-all"
            style={{ width: `${progress}%` }}
          />
        </div>
        <p className="text-grid-muted text-sm mt-2">
          Loading 3D assets... {progress.toFixed(0)}%
        </p>
      </div>
    </Html>
  );
}

function DigitalTwinCanvas() {
  return (
    <Canvas>
      <Suspense fallback={<LoadingFallback />}>
        <EquipmentGroup />
        <TopologyOverlay />
      </Suspense>
    </Canvas>
  );
}
```

#### Asset Preloading

```typescript
import { useGLTF } from "@react-three/drei";

// Preload critical assets
useGLTF.preload("/models/transformer.glb");
useGLTF.preload("/models/breaker.glb");
useGLTF.preload("/models/substation.glb");
```

### 6.4 Memory Management

```typescript
// Cleanup on unmount
useEffect(() => {
  return () => {
    // Dispose geometries and materials
    scene.traverse((object) => {
      if (object instanceof Mesh) {
        object.geometry.dispose();
        if (Array.isArray(object.material)) {
          object.material.forEach(m => m.dispose());
        } else {
          object.material.dispose();
        }
      }
    });

    // Clear textures
    renderer.dispose();
  };
}, []);
```

### 6.5 Render Optimization

```typescript
// Conditional rendering based on visibility
import { useInView } from "react-intersection-observer";

function DigitalTwinPage() {
  const { ref, inView } = useInView({
    threshold: 0,
    triggerOnce: false,
  });

  return (
    <div ref={ref}>
      {inView && <DigitalTwinCanvas />}
    </div>
  );
}

// Frame rate limiting for background tabs
import { useFrame } from "@react-three/fiber";

useFrame((state, delta) => {
  // Skip updates when tab is not visible
  if (document.hidden) return;

  // Your animation logic
}, 1); // Priority 1 = runs every frame
```

### 6.6 Performance Monitoring

```typescript
import { Perf } from "r3f-perf";

function DigitalTwinCanvas() {
  const isDev = import.meta.env.DEV;

  return (
    <Canvas>
      {isDev && <Perf position="bottom-left" />}
      {/* Scene content */}
    </Canvas>
  );
}
```

---

## 7. Type Definitions (`types/digitalTwin.ts`)

```typescript
// ============================================
// Digital Twin Type Definitions
// ============================================

// Equipment types aligned with backend
export type EquipmentType =
  | "substation"
  | "transformer"
  | "breaker"
  | "busbar"
  | "line"
  | "generator"
  | "load";

export type EquipmentStatus =
  | "normal"
  | "warning"
  | "fault"
  | "maintenance"
  | "offline";

export type VoltageLevel =
  | "500kV"
  | "220kV"
  | "110kV"
  | "35kV"
  | "10kV";

// 3D Position
export interface Vector3 {
  x: number;
  y: number;
  z: number;
}

// Equipment measurements
export interface EquipmentMeasurements {
  voltage?: number;        // kV
  current?: number;        // A
  activePower?: number;    // MW
  reactivePower?: number;  // MVAR
  frequency?: number;      // Hz
  temperature?: number;    // Celsius
  loadingPercent?: number; // %
}

// Equipment state
export interface EquipmentState {
  id: string;
  type: EquipmentType;
  name: string;
  nameZh?: string;
  position: Vector3;
  rotation?: Vector3;
  scale?: Vector3;
  status: EquipmentStatus;
  voltageLevel: VoltageLevel;
  measurements: EquipmentMeasurements;
  alarms: string[];
  metadata: Record<string, unknown>;
  parentId?: string;       // For hierarchical grouping
  children?: string[];     // Child equipment IDs
}

// Power flow
export interface PowerFlowData {
  branchId: string;
  fromEquipment: string;
  toEquipment: string;
  activePowerMW: number;
  reactivePowerMVAR: number;
  currentA: number;
  loadingPercent: number;
  direction: "forward" | "reverse";
  status: "normal" | "overload" | "critical";
}

// Topology
export interface TopologyEdge {
  id: string;
  source: string;
  target: string;
  type: "connected" | "switched" | "protected";
  status: "closed" | "open";
  controlPoints?: Vector3[]; // For curved lines
}

// Scenario types
export type ScenarioEventType =
  | "fault"
  | "switching"
  | "load_change"
  | "generation_change"
  | "protection_trip"
  | "restoration";

export interface ScenarioEvent {
  id: string;
  timestamp: number;
  type: ScenarioEventType;
  equipmentId: string;
  description: string;
  descriptionZh?: string;
  parameters: Record<string, unknown>;
  severity?: "info" | "warning" | "critical";
}

export interface Scenario {
  id: string;
  name: string;
  nameZh?: string;
  description: string;
  descriptionZh?: string;
  duration: number;
  events: ScenarioEvent[];
  createdAt: string;
  updatedAt?: string;
  category: "fault" | "restoration" | "switching" | "training" | "custom";
  tags?: string[];
}

// View settings
export interface ViewSettings {
  mode: "3d" | "2d";
  showPowerFlow: boolean;
  showLabels: boolean;
  showMeasurements: boolean;
  showTopology: boolean;
  showFaultZones: boolean;
  showGrid: boolean;
  colorMode: "status" | "voltage" | "loading" | "temperature";
  cameraPreset: "overview" | "substation" | "line" | "custom";
  animationSpeed: number;
}

// Playback state
export interface PlaybackState {
  isPlaying: boolean;
  isPaused: boolean;
  speed: 0.5 | 1 | 2 | 4;
  currentTime: number;
  duration: number;
}

// WebSocket message types
export interface WSEquipmentUpdate {
  type: "equipment_update";
  data: {
    equipmentId: string;
    measurements: Partial<EquipmentMeasurements>;
    status?: EquipmentStatus;
  };
  timestamp: string;
}

export interface WSPowerFlowUpdate {
  type: "power_flow_update";
  data: PowerFlowData[];
  timestamp: string;
}

export interface WSTopologyChange {
  type: "topology_change";
  data: {
    action: "open" | "close";
    edgeId: string;
  };
  timestamp: string;
}

export interface WSFaultAlert {
  type: "fault_alert";
  data: {
    equipmentId: string;
    faultType: string;
    severity: "warning" | "critical";
    affectedEquipment: string[];
  };
  timestamp: string;
}

export type WSMessage =
  | WSEquipmentUpdate
  | WSPowerFlowUpdate
  | WSTopologyChange
  | WSFaultAlert;

// API response types
export interface DigitalTwinInitResponse {
  equipment: EquipmentState[];
  topology: TopologyEdge[];
  powerFlow: PowerFlowData[];
  scenarios: Scenario[];
  timestamp: string;
}

export interface ScenarioListResponse {
  scenarios: Scenario[];
  total: number;
}
```

---

## 8. API Client (`services/digitalTwinApi.ts`)

```typescript
// ============================================
// Digital Twin API Client
// ============================================

import type {
  DigitalTwinInitResponse,
  EquipmentState,
  PowerFlowData,
  Scenario,
  ScenarioEvent,
  ScenarioListResponse,
} from "../types/digitalTwin";

const API_BASE = "/api/v1/digital-twin";

// Response mapper
const mapEquipment = (data: any): EquipmentState => ({
  id: data.id,
  type: data.type,
  name: data.name,
  nameZh: data.name_zh,
  position: data.position,
  rotation: data.rotation,
  scale: data.scale,
  status: data.status,
  voltageLevel: data.voltage_level,
  measurements: {
    voltage: data.measurements?.voltage,
    current: data.measurements?.current,
    activePower: data.measurements?.active_power,
    reactivePower: data.measurements?.reactive_power,
    frequency: data.measurements?.frequency,
    temperature: data.measurements?.temperature,
    loadingPercent: data.measurements?.loading_percent,
  },
  alarms: data.alarms || [],
  metadata: data.metadata || {},
  parentId: data.parent_id,
  children: data.children,
});

export const digitalTwinApi = {
  // Initialize scene with all data
  initializeScene: async (): Promise<DigitalTwinInitResponse> => {
    const res = await fetch(`${API_BASE}/scene`);
    if (!res.ok) throw new Error("Failed to initialize digital twin scene");
    const json = await res.json();

    return {
      equipment: json.equipment.map(mapEquipment),
      topology: json.topology,
      powerFlow: json.power_flow,
      scenarios: json.scenarios,
      timestamp: json.timestamp,
    };
  },

  // Get equipment by ID
  getEquipment: async (id: string): Promise<EquipmentState> => {
    const res = await fetch(`${API_BASE}/equipment/${id}`);
    if (!res.ok) throw new Error(`Failed to get equipment ${id}`);
    const json = await res.json();
    return mapEquipment(json);
  },

  // Get current power flow
  getPowerFlow: async (): Promise<PowerFlowData[]> => {
    const res = await fetch(`${API_BASE}/power-flow`);
    if (!res.ok) throw new Error("Failed to get power flow data");
    const json = await res.json();
    return json.flows;
  },

  // List scenarios
  listScenarios: async (
    category?: Scenario["category"],
    page = 1,
    pageSize = 20
  ): Promise<ScenarioListResponse> => {
    const params = new URLSearchParams({
      page: page.toString(),
      page_size: pageSize.toString(),
    });
    if (category) params.append("category", category);

    const res = await fetch(`${API_BASE}/scenarios?${params}`);
    if (!res.ok) throw new Error("Failed to list scenarios");
    return res.json();
  },

  // Get scenario by ID
  getScenario: async (id: string): Promise<Scenario> => {
    const res = await fetch(`${API_BASE}/scenarios/${id}`);
    if (!res.ok) throw new Error(`Failed to get scenario ${id}`);
    return res.json();
  },

  // Create scenario
  createScenario: async (
    scenario: Omit<Scenario, "id" | "createdAt">
  ): Promise<Scenario> => {
    const res = await fetch(`${API_BASE}/scenarios`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(scenario),
    });
    if (!res.ok) throw new Error("Failed to create scenario");
    return res.json();
  },

  // Execute scenario action (for simulation backend)
  executeScenarioAction: async (
    scenarioId: string,
    action: "start" | "pause" | "stop" | "seek",
    params?: { time?: number; speed?: number }
  ): Promise<void> => {
    const res = await fetch(`${API_BASE}/scenarios/${scenarioId}/execute`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ action, ...params }),
    });
    if (!res.ok) throw new Error(`Failed to execute scenario action: ${action}`);
  },

  // Inject what-if event
  injectEvent: async (event: Omit<ScenarioEvent, "id">): Promise<ScenarioEvent> => {
    const res = await fetch(`${API_BASE}/what-if/inject`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(event),
    });
    if (!res.ok) throw new Error("Failed to inject event");
    return res.json();
  },

  // Clear what-if state
  clearWhatIf: async (): Promise<void> => {
    const res = await fetch(`${API_BASE}/what-if/clear`, { method: "POST" });
    if (!res.ok) throw new Error("Failed to clear what-if state");
  },
};
```

---

## 9. WebSocket Client (`services/digitalTwinWebSocket.ts`)

```typescript
// ============================================
// Digital Twin WebSocket Client
// ============================================

import type { WSMessage } from "../types/digitalTwin";

type MessageHandler<T> = (message: T) => void;
type ConnectionHandler = () => void;
type ErrorHandler = (error: Error) => void;

interface WebSocketOptions {
  onConnect?: ConnectionHandler;
  onDisconnect?: ConnectionHandler;
  onError?: ErrorHandler;
  reconnectAttempts?: number;
  reconnectInterval?: number;
}

class DigitalTwinWebSocket {
  private ws: WebSocket | null = null;
  private url: string;
  private options: WebSocketOptions;
  private handlers: Map<string, Set<MessageHandler<any>>> = new Map();
  private reconnectCount = 0;
  private reconnectTimer: NodeJS.Timeout | null = null;
  private isIntentionalClose = false;

  constructor(options: WebSocketOptions = {}) {
    const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
    this.url = `${protocol}//${window.location.host}/ws/digital-twin`;
    this.options = {
      reconnectAttempts: 5,
      reconnectInterval: 3000,
      ...options,
    };
  }

  connect(): Promise<void> {
    return new Promise((resolve, reject) => {
      if (this.ws?.readyState === WebSocket.OPEN) {
        resolve();
        return;
      }

      this.isIntentionalClose = false;
      this.ws = new WebSocket(this.url);

      this.ws.onopen = () => {
        this.reconnectCount = 0;
        this.options.onConnect?.();
        resolve();
      };

      this.ws.onclose = () => {
        this.options.onDisconnect?.();

        if (!this.isIntentionalClose && this.shouldReconnect()) {
          this.scheduleReconnect();
        }
      };

      this.ws.onerror = (event) => {
        const error = new Error("WebSocket connection error");
        this.options.onError?.(error);
        reject(error);
      };

      this.ws.onmessage = (event) => {
        try {
          const message: WSMessage = JSON.parse(event.data);
          this.dispatchMessage(message);
        } catch (error) {
          console.error("Failed to parse WebSocket message:", error);
        }
      };
    });
  }

  disconnect(): void {
    this.isIntentionalClose = true;

    if (this.reconnectTimer) {
      clearTimeout(this.reconnectTimer);
      this.reconnectTimer = null;
    }

    if (this.ws) {
      this.ws.close();
      this.ws = null;
    }
  }

  on<T extends WSMessage["type"]>(
    type: T,
    handler: MessageHandler<Extract<WSMessage, { type: T }>>
  ): () => void {
    if (!this.handlers.has(type)) {
      this.handlers.set(type, new Set());
    }

    this.handlers.get(type)!.add(handler);

    // Return unsubscribe function
    return () => {
      this.handlers.get(type)?.delete(handler);
    };
  }

  off<T extends WSMessage["type"]>(
    type: T,
    handler?: MessageHandler<Extract<WSMessage, { type: T }>>
  ): void {
    if (handler) {
      this.handlers.get(type)?.delete(handler);
    } else {
      this.handlers.delete(type);
    }
  }

  send(message: object): void {
    if (this.ws?.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify(message));
    } else {
      console.warn("WebSocket not connected, message not sent");
    }
  }

  get isConnected(): boolean {
    return this.ws?.readyState === WebSocket.OPEN;
  }

  private dispatchMessage(message: WSMessage): void {
    const handlers = this.handlers.get(message.type);
    handlers?.forEach((handler) => handler(message));

    // Also dispatch to wildcard handlers
    const wildcardHandlers = this.handlers.get("*");
    wildcardHandlers?.forEach((handler) => handler(message));
  }

  private shouldReconnect(): boolean {
    return this.reconnectCount < (this.options.reconnectAttempts ?? 5);
  }

  private scheduleReconnect(): void {
    this.reconnectCount++;
    const delay = this.options.reconnectInterval ?? 3000;

    console.log(`Reconnecting in ${delay}ms (attempt ${this.reconnectCount})`);

    this.reconnectTimer = setTimeout(() => {
      this.connect().catch(() => {
        // Reconnect will be scheduled again by onclose handler
      });
    }, delay);
  }
}

// Singleton instance
let instance: DigitalTwinWebSocket | null = null;

export function getDigitalTwinWebSocket(
  options?: WebSocketOptions
): DigitalTwinWebSocket {
  if (!instance) {
    instance = new DigitalTwinWebSocket(options);
  }
  return instance;
}

export function resetDigitalTwinWebSocket(): void {
  instance?.disconnect();
  instance = null;
}
```

---

## 10. Integration with Existing Systems

### 10.1 Fault System Integration

The Digital Twin should react to faults detected by FCDS:

```typescript
// In DigitalTwin page component
import { useFaultStore } from "../../stores/faultStore";

function DigitalTwin() {
  const activeFaults = useFaultStore(selectActiveFaults);
  const highlightFaultZone = useDigitalTwinStore(s => s.highlightFaultZone);

  // Sync faults to 3D visualization
  useEffect(() => {
    if (activeFaults.length > 0) {
      const affectedEquipment = activeFaults.flatMap(f => f.affectedArea);
      highlightFaultZone(affectedEquipment);
    } else {
      highlightFaultZone([]);
    }
  }, [activeFaults, highlightFaultZone]);

  // ...
}
```

### 10.2 Chat Integration

Enable asking questions about equipment in the Digital Twin:

```typescript
// Context for chat
const buildDigitalTwinContext = (
  selectedEquipment: EquipmentState | null,
  viewSettings: ViewSettings
) => ({
  page: "digital-twin",
  selectedEquipment: selectedEquipment ? {
    id: selectedEquipment.id,
    name: selectedEquipment.name,
    type: selectedEquipment.type,
    status: selectedEquipment.status,
    measurements: selectedEquipment.measurements,
  } : null,
  currentView: viewSettings.mode,
});
```

---

## 11. File Structure Summary

```
services/isdp/human_ai/frontend/src/
├── pages/
│   └── gmcp/
│       └── DigitalTwin.tsx              # New page
├── components/
│   └── DigitalTwin/                     # New component directory (18 files)
├── stores/
│   ├── digitalTwinStore.ts              # New store
│   └── scenarioStore.ts                 # New store
├── services/
│   ├── digitalTwinApi.ts                # New API client
│   └── digitalTwinWebSocket.ts          # New WebSocket client
└── types/
    └── digitalTwin.ts                   # New type definitions
```

**New dependencies to add to `package.json`:**
```json
{
  "@react-three/fiber": "^8.15.0",
  "@react-three/drei": "^9.96.0",
  "@react-three/postprocessing": "^2.16.0",
  "three": "^0.160.0",
  "@types/three": "^0.160.0",
  "leva": "^0.9.35",
  "@tanstack/react-virtual": "^3.1.0"
}
```

---

## 12. Implementation Priority

1. **Phase 1: Core Infrastructure**
   - Type definitions
   - Zustand stores
   - API/WebSocket clients
   - Basic page routing

2. **Phase 2: 3D Scene Foundation**
   - Canvas setup with R3F
   - Camera controls
   - Basic equipment rendering
   - Selection system

3. **Phase 3: Real-time Features**
   - WebSocket integration
   - Power flow visualization
   - Status color coding
   - Fault highlighting

4. **Phase 4: Simulation**
   - Scenario loading
   - Playback controls
   - Event injection
   - Timeline scrubber

5. **Phase 5: Polish**
   - Accessibility features
   - Performance optimization
   - 2D topology mode
   - Help/documentation

---

*Document Version: 1.0*
*Last Updated: 2026-01-06*
*Author: Grid AutoPilot Development Team*
