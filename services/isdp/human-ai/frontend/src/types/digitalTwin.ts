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

// Alarm types
export type AlarmSeverity = "critical" | "major" | "minor" | "warning";

export interface Alarm {
  id: string;
  severity: AlarmSeverity;
  message: string;
  timestamp: string;
  acknowledged?: boolean;
}

// Connection info for topology display
export interface Connection {
  targetId: string;
  targetName: string;
  status: "closed" | "open";
  type?: "connected" | "switched" | "protected";
}

// Power flow info for equipment
export interface PowerFlow {
  targetId: string;
  targetName: string;
  activePower: number;    // MW (positive = outgoing, negative = incoming)
  reactivePower: number;  // MVAR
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
  alarms?: Alarm[];             // Detailed alarm objects
  alarmIds?: string[];          // Legacy: alarm IDs for backward compatibility
  connections?: Connection[];   // Connected equipment info
  powerFlows?: PowerFlow[];     // Power flow to/from this equipment
  metadata: Record<string, unknown>;
  parentId?: string;            // For hierarchical grouping
  children?: string[];          // Child equipment IDs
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

// Topology - renamed to avoid conflict with TopologyEdge in types/index.ts
export interface DigitalTwinEdge {
  id: string;
  source: string;
  target: string;
  type: "connected" | "switched" | "protected";
  status: "closed" | "open";
  controlPoints?: Vector3[]; // For curved lines
}

// Alias for backwards compatibility within digital twin module
export type TopologyEdge = DigitalTwinEdge;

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
  showScaleRuler: boolean;      // Phase 2: Scale ruler for size reference
  showEnvironment: boolean;     // Phase 2: Environment elements (sky, ground, buildings)
  colorMode: "status" | "voltage" | "loading" | "temperature";
  cameraPreset: "overview" | "substation" | "line" | "custom";
  animationSpeed: number;
}

// Playback state - using discriminated union to prevent invalid state combinations
export type PlaybackStatus = "stopped" | "playing" | "paused";

export interface PlaybackState {
  status: PlaybackStatus;
  speed: 0.5 | 1 | 2 | 4;
  currentTime: number;
  duration: number;
}

// Helper type guards for playback state
export const isPlaying = (state: PlaybackState): boolean => state.status === "playing";
export const isPaused = (state: PlaybackState): boolean => state.status === "paused";
export const isStopped = (state: PlaybackState): boolean => state.status === "stopped";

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

export interface WSScenarioEvent {
  type: "scenario_event";
  data: ScenarioEvent;
  timestamp: string;
}

export interface WSPlaybackUpdate {
  type: "playback_update";
  data: {
    currentTime: number;
    isPlaying: boolean;
  };
  timestamp: string;
}

// Digital Twin WebSocket message union - renamed to avoid conflict with WSMessage in types/index.ts
export type DigitalTwinWSMessage =
  | WSEquipmentUpdate
  | WSPowerFlowUpdate
  | WSTopologyChange
  | WSFaultAlert
  | WSScenarioEvent
  | WSPlaybackUpdate;

// Alias for backwards compatibility within digital twin module
export type WSMessage = DigitalTwinWSMessage;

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

export interface EquipmentDetailResponse {
  equipment: EquipmentState;
  connections: TopologyEdge[];
  powerFlow: PowerFlowData[];
  history: {
    timestamp: string;
    measurements: EquipmentMeasurements;
  }[];
}

// Camera presets
export interface CameraPreset {
  name: string;
  nameZh: string;
  position: Vector3;
  target: Vector3;
  zoom?: number;
}

export const CAMERA_PRESETS: Record<ViewSettings["cameraPreset"], CameraPreset> = {
  overview: {
    name: "Overview",
    nameZh: "全局视图",
    position: { x: 50, y: 50, z: 50 },
    target: { x: 0, y: 0, z: 0 },
  },
  substation: {
    name: "Substation",
    nameZh: "变电站视图",
    position: { x: 20, y: 15, z: 20 },
    target: { x: 0, y: 0, z: 0 },
  },
  line: {
    name: "Transmission Line",
    nameZh: "输电线路视图",
    position: { x: 0, y: 30, z: 60 },
    target: { x: 0, y: 0, z: 0 },
  },
  custom: {
    name: "Custom",
    nameZh: "自定义视图",
    position: { x: 0, y: 0, z: 0 },
    target: { x: 0, y: 0, z: 0 },
  },
};

// Status colors
export const STATUS_COLORS: Record<EquipmentStatus, string> = {
  normal: "#22c55e",    // Green
  warning: "#f59e0b",   // Amber
  fault: "#ef4444",     // Red
  maintenance: "#3b82f6", // Blue
  offline: "#6b7280",   // Gray
};

// Voltage level colors
export const VOLTAGE_COLORS: Record<VoltageLevel, string> = {
  "500kV": "#dc2626",   // Red
  "220kV": "#ea580c",   // Orange
  "110kV": "#ca8a04",   // Yellow
  "35kV": "#16a34a",    // Green
  "10kV": "#2563eb",    // Blue
};

// Event injection types for what-if
export interface EventInjection {
  id: string;
  type: ScenarioEventType;
  equipmentId: string;
  parameters: Record<string, unknown>;
  injectedAt: string;
}
