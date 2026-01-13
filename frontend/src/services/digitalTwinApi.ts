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
  TopologyEdge,
  EquipmentDetailResponse,
  EquipmentMeasurements,
  Vector3,
} from "../types/digitalTwin";
import {
  type LayoutItem,
  findNonOverlappingPosition,
  getLayoutStats,
} from "../utils/layoutCollision";

const API_BASE = "/api/v1/digital-twin";

// ============================================
// Configuration
// ============================================

// Environment check for mock data fallback
// Only allow mock data in development mode
const isDevelopment = import.meta.env.DEV;
const ALLOW_MOCK_FALLBACK = isDevelopment;

// Error class for API failures
export class DigitalTwinApiError extends Error {
  constructor(
    message: string,
    public readonly status?: number,
    public readonly usedMockData = false
  ) {
    super(message);
    this.name = "DigitalTwinApiError";
  }
}

// ============================================
// Response Mappers
// ============================================

const mapEquipment = (data: Record<string, unknown>): EquipmentState => ({
  id: data.id as string,
  type: data.type as EquipmentState["type"],
  name: data.name as string,
  nameZh: data.name_zh as string | undefined,
  position: data.position as Vector3,
  rotation: data.rotation as Vector3 | undefined,
  scale: data.scale as Vector3 | undefined,
  status: data.status as EquipmentState["status"],
  voltageLevel: data.voltage_level as EquipmentState["voltageLevel"],
  measurements: {
    voltage: (data.measurements as Record<string, unknown>)?.voltage as number | undefined,
    current: (data.measurements as Record<string, unknown>)?.current as number | undefined,
    activePower: (data.measurements as Record<string, unknown>)?.active_power as number | undefined,
    reactivePower: (data.measurements as Record<string, unknown>)?.reactive_power as number | undefined,
    frequency: (data.measurements as Record<string, unknown>)?.frequency as number | undefined,
    temperature: (data.measurements as Record<string, unknown>)?.temperature as number | undefined,
    loadingPercent: (data.measurements as Record<string, unknown>)?.loading_percent as number | undefined,
  },
  alarmIds: (data.alarms as string[]) || [],
  metadata: (data.metadata as Record<string, unknown>) || {},
  parentId: data.parent_id as string | undefined,
  children: data.children as string[] | undefined,
});

const mapTopologyEdge = (data: Record<string, unknown>): TopologyEdge => ({
  id: data.id as string,
  source: data.source as string,
  target: data.target as string,
  type: data.type as TopologyEdge["type"],
  status: data.status as TopologyEdge["status"],
  controlPoints: data.control_points as Vector3[] | undefined,
});

const mapPowerFlow = (data: Record<string, unknown>): PowerFlowData => ({
  branchId: data.branch_id as string,
  fromEquipment: data.from_equipment as string,
  toEquipment: data.to_equipment as string,
  activePowerMW: data.active_power_mw as number,
  reactivePowerMVAR: data.reactive_power_mvar as number,
  currentA: data.current_a as number,
  loadingPercent: data.loading_percent as number,
  direction: data.direction as PowerFlowData["direction"],
  status: data.status as PowerFlowData["status"],
});

const mapScenario = (data: Record<string, unknown>): Scenario => ({
  id: data.id as string,
  name: data.name as string,
  nameZh: data.name_zh as string | undefined,
  description: data.description as string,
  descriptionZh: data.description_zh as string | undefined,
  duration: data.duration as number,
  events: ((data.events as Record<string, unknown>[]) || []).map(mapScenarioEvent),
  createdAt: data.created_at as string,
  updatedAt: data.updated_at as string | undefined,
  category: data.category as Scenario["category"],
  tags: data.tags as string[] | undefined,
});

const mapScenarioEvent = (data: Record<string, unknown>): ScenarioEvent => ({
  id: data.id as string,
  timestamp: data.timestamp as number,
  type: data.type as ScenarioEvent["type"],
  equipmentId: data.equipment_id as string,
  description: data.description as string,
  descriptionZh: data.description_zh as string | undefined,
  parameters: (data.parameters as Record<string, unknown>) || {},
  severity: data.severity as ScenarioEvent["severity"] | undefined,
});

// ============================================
// Mock Data Generator (for development)
// ============================================

const generateMockEquipment = (): EquipmentState[] => {
  const equipment: EquipmentState[] = [];
  const placedItems: LayoutItem[] = [];
  const statuses: EquipmentState["status"][] = ["normal", "normal", "normal", "warning", "fault"];
  const voltageLevels: EquipmentState["voltageLevel"][] = ["500kV", "220kV", "110kV", "35kV", "10kV"];

  // Helper function to add equipment with collision detection
  const addEquipmentWithCollisionCheck = (
    equipmentData: EquipmentState,
    preferredPosition: Vector3
  ): EquipmentState => {
    const layoutItem: LayoutItem = {
      id: equipmentData.id,
      position: preferredPosition,
      type: equipmentData.type,
      voltageLevel: equipmentData.voltageLevel,
    };

    // Find non-overlapping position
    const finalPosition = findNonOverlappingPosition(
      layoutItem,
      placedItems,
      preferredPosition
    );

    // Add to placed items for future collision checks
    placedItems.push({ ...layoutItem, position: finalPosition });

    return { ...equipmentData, position: finalPosition };
  };

  // Layout configuration with increased spacing
  const LAYOUT = {
    substations: { startX: -40, spacing: 45, z: 0 },
    transformers: { startX: -40, spacingX: 40, spacingZ: 25, z: 20 },
    breakers: { startX: -45, spacingX: 25, spacingZ: 18, z: 55 },
    lines: { startX: -35, spacing: 18, z: -25, y: 5 },
    generators: { startX: -35, spacing: 55, z: -50 },
    loads: { startX: -45, spacing: 25, z: 85 },
  };

  // Generate substations (positioned away from control building at [-55, 0, 50])
  for (let i = 0; i < 3; i++) {
    const preferredPos: Vector3 = {
      x: LAYOUT.substations.startX + i * LAYOUT.substations.spacing,
      y: 0,
      z: LAYOUT.substations.z,
    };

    const eq = addEquipmentWithCollisionCheck(
      {
        id: `SUB-${String(i + 1).padStart(3, "0")}`,
        type: "substation",
        name: `Substation ${i + 1}`,
        nameZh: `变电站 ${i + 1}`,
        position: preferredPos,
        status: statuses[i % statuses.length],
        voltageLevel: voltageLevels[i % voltageLevels.length],
        measurements: {
          voltage: 220 + Math.random() * 10 - 5,
          activePower: 100 + Math.random() * 50,
          reactivePower: 30 + Math.random() * 20,
        },
        alarms: [],
        metadata: {},
      },
      preferredPos
    );
    equipment.push(eq);
  }

  // Generate transformers
  for (let i = 0; i < 6; i++) {
    const preferredPos: Vector3 = {
      x: LAYOUT.transformers.startX + (i % 3) * LAYOUT.transformers.spacingX,
      y: 0,
      z: LAYOUT.transformers.z + Math.floor(i / 3) * LAYOUT.transformers.spacingZ,
    };

    const eq = addEquipmentWithCollisionCheck(
      {
        id: `TR-${String(i + 1).padStart(3, "0")}`,
        type: "transformer",
        name: `Transformer ${i + 1}`,
        nameZh: `变压器 ${i + 1}`,
        position: preferredPos,
        status: statuses[i % statuses.length],
        voltageLevel: voltageLevels[i % voltageLevels.length],
        measurements: {
          voltage: 110 + Math.random() * 5 - 2.5,
          current: 200 + Math.random() * 100,
          activePower: 80 + Math.random() * 40,
          temperature: 45 + Math.random() * 20,
          loadingPercent: 60 + Math.random() * 30,
        },
        alarmIds: i === 3 ? ["High temperature warning"] : [],
        metadata: {},
      },
      preferredPos
    );
    equipment.push(eq);
  }

  // Generate breakers
  for (let i = 0; i < 12; i++) {
    const preferredPos: Vector3 = {
      x: LAYOUT.breakers.startX + (i % 4) * LAYOUT.breakers.spacingX,
      y: 0,
      z: LAYOUT.breakers.z + Math.floor(i / 4) * LAYOUT.breakers.spacingZ,
    };

    const eq = addEquipmentWithCollisionCheck(
      {
        id: `BRK-${String(i + 1).padStart(3, "0")}`,
        type: "breaker",
        name: `Breaker ${i + 1}`,
        nameZh: `断路器 ${i + 1}`,
        position: preferredPos,
        status: i === 8 ? "fault" : "normal",
        voltageLevel: voltageLevels[i % voltageLevels.length],
        measurements: {
          current: 100 + Math.random() * 50,
        },
        alarmIds: i === 8 ? ["Trip signal detected", "Protection activated"] : [],
        metadata: { operationCount: Math.floor(Math.random() * 1000) },
      },
      preferredPos
    );
    equipment.push(eq);
  }

  // Generate lines
  for (let i = 0; i < 5; i++) {
    const preferredPos: Vector3 = {
      x: LAYOUT.lines.startX + i * LAYOUT.lines.spacing,
      y: LAYOUT.lines.y,
      z: LAYOUT.lines.z,
    };

    const eq = addEquipmentWithCollisionCheck(
      {
        id: `LINE-${String(i + 1).padStart(3, "0")}`,
        type: "line",
        name: `Line ${i + 1}`,
        nameZh: `线路 ${i + 1}`,
        position: preferredPos,
        status: "normal",
        voltageLevel: "220kV",
        measurements: {
          current: 300 + Math.random() * 100,
          loadingPercent: 50 + Math.random() * 30,
        },
        alarms: [],
        metadata: { length: 50 + Math.random() * 100 },
      },
      preferredPos
    );
    equipment.push(eq);
  }

  // Generate generators
  for (let i = 0; i < 2; i++) {
    const preferredPos: Vector3 = {
      x: LAYOUT.generators.startX + i * LAYOUT.generators.spacing,
      y: 0,
      z: LAYOUT.generators.z,
    };

    const eq = addEquipmentWithCollisionCheck(
      {
        id: `GEN-${String(i + 1).padStart(3, "0")}`,
        type: "generator",
        name: `Generator ${i + 1}`,
        nameZh: `发电机 ${i + 1}`,
        position: preferredPos,
        status: "normal",
        voltageLevel: "220kV",
        measurements: {
          voltage: 220 + Math.random() * 2,
          activePower: 200 + Math.random() * 100,
          reactivePower: 50 + Math.random() * 30,
          frequency: 50 + (Math.random() - 0.5) * 0.2,
        },
        alarms: [],
        metadata: { capacity: 300 },
      },
      preferredPos
    );
    equipment.push(eq);
  }

  // Generate loads
  for (let i = 0; i < 4; i++) {
    const preferredPos: Vector3 = {
      x: LAYOUT.loads.startX + i * LAYOUT.loads.spacing,
      y: 0,
      z: LAYOUT.loads.z,
    };

    const eq = addEquipmentWithCollisionCheck(
      {
        id: `LOAD-${String(i + 1).padStart(3, "0")}`,
        type: "load",
        name: `Load ${i + 1}`,
        nameZh: `负荷 ${i + 1}`,
        position: preferredPos,
        status: "normal",
        voltageLevel: "10kV",
        measurements: {
          activePower: 20 + Math.random() * 30,
          reactivePower: 5 + Math.random() * 10,
        },
        alarms: [],
        metadata: {},
      },
      preferredPos
    );
    equipment.push(eq);
  }

  // Log layout stats for debugging
  const stats = getLayoutStats(placedItems);
  if (stats.collisions > 0) {
    console.warn(`Layout has ${stats.collisions} remaining collisions after adjustment`);
  }

  return equipment;
};

const generateMockTopology = (equipment: EquipmentState[]): TopologyEdge[] => {
  const edges: TopologyEdge[] = [];
  let edgeId = 1;

  // Connect substations to transformers
  const substations = equipment.filter(e => e.type === "substation");
  const transformers = equipment.filter(e => e.type === "transformer");
  transformers.forEach((tr, i) => {
    const sub = substations[i % substations.length];
    edges.push({
      id: `EDGE-${String(edgeId++).padStart(3, "0")}`,
      source: sub.id,
      target: tr.id,
      type: "connected",
      status: "closed",
    });
  });

  // Connect transformers to breakers
  const breakers = equipment.filter(e => e.type === "breaker");
  breakers.forEach((brk, i) => {
    const tr = transformers[i % transformers.length];
    edges.push({
      id: `EDGE-${String(edgeId++).padStart(3, "0")}`,
      source: tr.id,
      target: brk.id,
      type: "switched",
      status: brk.status === "fault" ? "open" : "closed",
    });
  });

  // Connect generators to substations
  const generators = equipment.filter(e => e.type === "generator");
  generators.forEach((gen, i) => {
    const sub = substations[i % substations.length];
    edges.push({
      id: `EDGE-${String(edgeId++).padStart(3, "0")}`,
      source: gen.id,
      target: sub.id,
      type: "connected",
      status: "closed",
    });
  });

  // Connect lines between substations
  const lines = equipment.filter(e => e.type === "line");
  lines.forEach((line, i) => {
    const fromSub = substations[i % substations.length];
    const toSub = substations[(i + 1) % substations.length];
    edges.push({
      id: `EDGE-${String(edgeId++).padStart(3, "0")}`,
      source: fromSub.id,
      target: line.id,
      type: "connected",
      status: "closed",
    });
    edges.push({
      id: `EDGE-${String(edgeId++).padStart(3, "0")}`,
      source: line.id,
      target: toSub.id,
      type: "connected",
      status: "closed",
    });
  });

  return edges;
};

const generateMockPowerFlow = (topology: TopologyEdge[]): PowerFlowData[] => {
  return topology
    .filter(e => e.status === "closed")
    .slice(0, 10)
    .map((edge, i) => ({
      branchId: edge.id,
      fromEquipment: edge.source,
      toEquipment: edge.target,
      activePowerMW: 50 + Math.random() * 100,
      reactivePowerMVAR: 10 + Math.random() * 30,
      currentA: 200 + Math.random() * 200,
      loadingPercent: 40 + Math.random() * 40,
      direction: Math.random() > 0.5 ? "forward" : "reverse",
      status: i === 3 ? "overload" : "normal",
    }));
};

const generateMockScenarios = (): Scenario[] => [
  {
    id: "SCN-001",
    name: "Transformer Fault Scenario",
    nameZh: "变压器故障场景",
    description: "Simulates a transformer fault with protection system response",
    descriptionZh: "模拟变压器故障及保护系统响应",
    duration: 120,
    events: [
      {
        id: "EVT-001",
        timestamp: 10,
        type: "fault",
        equipmentId: "TR-003",
        description: "Transformer internal fault detected",
        descriptionZh: "检测到变压器内部故障",
        parameters: { faultType: "internal", severity: "critical" },
        severity: "critical",
      },
      {
        id: "EVT-002",
        timestamp: 10.5,
        type: "protection_trip",
        equipmentId: "BRK-005",
        description: "Protection relay triggers breaker trip",
        descriptionZh: "保护继电器触发断路器跳闸",
        parameters: { relayType: "differential", tripTime: 0.05 },
        severity: "warning",
      },
      {
        id: "EVT-003",
        timestamp: 60,
        type: "switching",
        equipmentId: "BRK-006",
        description: "Manual isolation of affected area",
        descriptionZh: "手动隔离受影响区域",
        parameters: { action: "open" },
        severity: "info",
      },
    ],
    createdAt: "2026-01-06T10:00:00Z",
    category: "fault",
    tags: ["transformer", "protection", "training"],
  },
  {
    id: "SCN-002",
    name: "Load Shedding Scenario",
    nameZh: "负荷切除场景",
    description: "Emergency load shedding during system stress",
    descriptionZh: "系统紧急状态下的负荷切除",
    duration: 180,
    events: [
      {
        id: "EVT-004",
        timestamp: 5,
        type: "load_change",
        equipmentId: "LOAD-001",
        description: "System frequency drop detected",
        descriptionZh: "检测到系统频率下降",
        parameters: { frequency: 49.5 },
        severity: "warning",
      },
      {
        id: "EVT-005",
        timestamp: 10,
        type: "switching",
        equipmentId: "BRK-010",
        description: "First stage load shedding",
        descriptionZh: "第一级负荷切除",
        parameters: { loadMW: 50 },
        severity: "warning",
      },
    ],
    createdAt: "2026-01-05T14:00:00Z",
    category: "fault",
    tags: ["load shedding", "frequency", "emergency"],
  },
  {
    id: "SCN-003",
    name: "System Restoration",
    nameZh: "系统恢复场景",
    description: "Step-by-step system restoration after blackout",
    descriptionZh: "停电后的逐步系统恢复",
    duration: 300,
    events: [
      {
        id: "EVT-006",
        timestamp: 0,
        type: "restoration",
        equipmentId: "GEN-001",
        description: "Black start generator activation",
        descriptionZh: "黑启动发电机激活",
        parameters: { power: 50 },
        severity: "info",
      },
      {
        id: "EVT-007",
        timestamp: 30,
        type: "switching",
        equipmentId: "BRK-001",
        description: "Energize first transmission path",
        descriptionZh: "第一条输电通道送电",
        parameters: { action: "close" },
        severity: "info",
      },
    ],
    createdAt: "2026-01-04T09:00:00Z",
    category: "restoration",
    tags: ["restoration", "blackstart", "training"],
  },
];

// ============================================
// API Functions
// ============================================

export const digitalTwinApi = {
  // Initialize scene with all data
  initializeScene: async (): Promise<DigitalTwinInitResponse & { usedMockData: boolean }> => {
    try {
      const res = await fetch(`${API_BASE}/scene`);
      if (!res.ok) {
        throw new DigitalTwinApiError(
          "Failed to initialize digital twin scene",
          res.status
        );
      }
      const json = await res.json();

      return {
        equipment: json.equipment.map(mapEquipment),
        topology: json.topology.map(mapTopologyEdge),
        powerFlow: json.power_flow.map(mapPowerFlow),
        scenarios: json.scenarios.map(mapScenario),
        timestamp: json.timestamp,
        usedMockData: false,
      };
    } catch (error) {
      // Only fall back to mock data in development
      if (!ALLOW_MOCK_FALLBACK) {
        throw error instanceof DigitalTwinApiError
          ? error
          : new DigitalTwinApiError(
              error instanceof Error ? error.message : "Failed to initialize digital twin scene"
            );
      }

      console.warn("[DEV] Using mock data for digital twin - backend unavailable");
      const equipment = generateMockEquipment();
      const topology = generateMockTopology(equipment);
      const powerFlow = generateMockPowerFlow(topology);
      const scenarios = generateMockScenarios();

      return {
        equipment,
        topology,
        powerFlow,
        scenarios,
        timestamp: new Date().toISOString(),
        usedMockData: true,
      };
    }
  },

  // Get equipment by ID
  getEquipment: async (id: string): Promise<EquipmentState & { usedMockData?: boolean }> => {
    try {
      const res = await fetch(`${API_BASE}/equipment/${id}`);
      if (!res.ok) {
        throw new DigitalTwinApiError(`Failed to get equipment ${id}`, res.status);
      }
      const json = await res.json();
      return mapEquipment(json);
    } catch (error) {
      if (!ALLOW_MOCK_FALLBACK) {
        throw error instanceof DigitalTwinApiError
          ? error
          : new DigitalTwinApiError(
              error instanceof Error ? error.message : `Failed to get equipment ${id}`
            );
      }

      console.warn(`[DEV] Using mock data for equipment ${id}`);
      const allEquipment = generateMockEquipment();
      const equipment = allEquipment.find(e => e.id === id);
      if (!equipment) throw new DigitalTwinApiError(`Equipment ${id} not found`);
      return { ...equipment, usedMockData: true };
    }
  },

  // Get equipment details with connections
  getEquipmentDetail: async (id: string): Promise<EquipmentDetailResponse & { usedMockData?: boolean }> => {
    try {
      const res = await fetch(`${API_BASE}/equipment/${id}/detail`);
      if (!res.ok) {
        throw new DigitalTwinApiError(`Failed to get equipment detail ${id}`, res.status);
      }
      const json = await res.json();
      return {
        equipment: mapEquipment(json.equipment),
        connections: json.connections.map(mapTopologyEdge),
        powerFlow: json.power_flow.map(mapPowerFlow),
        history: json.history.map((h: Record<string, unknown>) => ({
          timestamp: h.timestamp as string,
          measurements: h.measurements as EquipmentMeasurements,
        })),
      };
    } catch (error) {
      if (!ALLOW_MOCK_FALLBACK) {
        throw error instanceof DigitalTwinApiError
          ? error
          : new DigitalTwinApiError(
              error instanceof Error ? error.message : `Failed to get equipment detail ${id}`
            );
      }

      console.warn(`[DEV] Using mock data for equipment detail ${id}`);
      const allEquipment = generateMockEquipment();
      const equipment = allEquipment.find(e => e.id === id);
      if (!equipment) throw new DigitalTwinApiError(`Equipment ${id} not found`);

      const topology = generateMockTopology(allEquipment);
      const connections = topology.filter(e => e.source === id || e.target === id);
      const powerFlow = generateMockPowerFlow(topology).filter(
        p => p.fromEquipment === id || p.toEquipment === id
      );

      // Generate mock history
      const history: { timestamp: string; measurements: EquipmentMeasurements }[] = [];
      const now = new Date();
      for (let i = 0; i < 24; i++) {
        const timestamp = new Date(now.getTime() - i * 3600000).toISOString();
        history.push({
          timestamp,
          measurements: {
            voltage: equipment.measurements.voltage ? equipment.measurements.voltage + (Math.random() - 0.5) * 2 : undefined,
            current: equipment.measurements.current ? equipment.measurements.current + (Math.random() - 0.5) * 10 : undefined,
            activePower: equipment.measurements.activePower ? equipment.measurements.activePower + (Math.random() - 0.5) * 5 : undefined,
            temperature: equipment.measurements.temperature ? equipment.measurements.temperature + (Math.random() - 0.5) * 3 : undefined,
          },
        });
      }

      return { equipment, connections, powerFlow, history, usedMockData: true };
    }
  },

  // Get current power flow
  getPowerFlow: async (): Promise<PowerFlowData[] & { usedMockData?: boolean }> => {
    try {
      const res = await fetch(`${API_BASE}/power-flow`);
      if (!res.ok) {
        throw new DigitalTwinApiError("Failed to get power flow data", res.status);
      }
      const json = await res.json();
      return json.flows.map(mapPowerFlow);
    } catch (error) {
      if (!ALLOW_MOCK_FALLBACK) {
        throw error instanceof DigitalTwinApiError
          ? error
          : new DigitalTwinApiError(
              error instanceof Error ? error.message : "Failed to get power flow data"
            );
      }

      console.warn("[DEV] Using mock data for power flow");
      const equipment = generateMockEquipment();
      const topology = generateMockTopology(equipment);
      const result = generateMockPowerFlow(topology) as PowerFlowData[] & { usedMockData?: boolean };
      result.usedMockData = true;
      return result;
    }
  },

  // List scenarios
  listScenarios: async (
    category?: Scenario["category"],
    page = 1,
    pageSize = 20
  ): Promise<ScenarioListResponse & { usedMockData?: boolean }> => {
    try {
      const params = new URLSearchParams({
        page: page.toString(),
        page_size: pageSize.toString(),
      });
      if (category) params.append("category", category);

      const res = await fetch(`${API_BASE}/scenarios?${params}`);
      if (!res.ok) {
        throw new DigitalTwinApiError("Failed to list scenarios", res.status);
      }
      const json = await res.json();
      return {
        scenarios: json.scenarios.map(mapScenario),
        total: json.total,
      };
    } catch (error) {
      if (!ALLOW_MOCK_FALLBACK) {
        throw error instanceof DigitalTwinApiError
          ? error
          : new DigitalTwinApiError(
              error instanceof Error ? error.message : "Failed to list scenarios"
            );
      }

      console.warn("[DEV] Using mock data for scenarios");
      const scenarios = generateMockScenarios();
      const filtered = category
        ? scenarios.filter(s => s.category === category)
        : scenarios;
      return {
        scenarios: filtered.slice((page - 1) * pageSize, page * pageSize),
        total: filtered.length,
        usedMockData: true,
      };
    }
  },

  // Get scenario by ID
  getScenario: async (id: string): Promise<Scenario & { usedMockData?: boolean }> => {
    try {
      const res = await fetch(`${API_BASE}/scenarios/${id}`);
      if (!res.ok) {
        throw new DigitalTwinApiError(`Failed to get scenario ${id}`, res.status);
      }
      const json = await res.json();
      return mapScenario(json);
    } catch (error) {
      if (!ALLOW_MOCK_FALLBACK) {
        throw error instanceof DigitalTwinApiError
          ? error
          : new DigitalTwinApiError(
              error instanceof Error ? error.message : `Failed to get scenario ${id}`
            );
      }

      console.warn(`[DEV] Using mock data for scenario ${id}`);
      const scenarios = generateMockScenarios();
      const scenario = scenarios.find(s => s.id === id);
      if (!scenario) throw new DigitalTwinApiError(`Scenario ${id} not found`);
      return { ...scenario, usedMockData: true };
    }
  },

  // Create scenario
  createScenario: async (
    scenario: Omit<Scenario, "id" | "createdAt">
  ): Promise<Scenario> => {
    const res = await fetch(`${API_BASE}/scenarios`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        name: scenario.name,
        name_zh: scenario.nameZh,
        description: scenario.description,
        description_zh: scenario.descriptionZh,
        duration: scenario.duration,
        events: scenario.events.map(e => ({
          timestamp: e.timestamp,
          type: e.type,
          equipment_id: e.equipmentId,
          description: e.description,
          description_zh: e.descriptionZh,
          parameters: e.parameters,
          severity: e.severity,
        })),
        category: scenario.category,
        tags: scenario.tags,
      }),
    });
    if (!res.ok) throw new Error("Failed to create scenario");
    const json = await res.json();
    return mapScenario(json);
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
      body: JSON.stringify({
        timestamp: event.timestamp,
        type: event.type,
        equipment_id: event.equipmentId,
        description: event.description,
        description_zh: event.descriptionZh,
        parameters: event.parameters,
        severity: event.severity,
      }),
    });
    if (!res.ok) throw new Error("Failed to inject event");
    const json = await res.json();
    return mapScenarioEvent(json);
  },

  // Clear what-if state
  clearWhatIf: async (): Promise<void> => {
    const res = await fetch(`${API_BASE}/what-if/clear`, { method: "POST" });
    if (!res.ok) throw new Error("Failed to clear what-if state");
  },

  // Health check
  healthCheck: async (): Promise<{ status: string; timestamp: string; usedMockData?: boolean }> => {
    try {
      const res = await fetch(`${API_BASE}/health`);
      if (!res.ok) {
        throw new DigitalTwinApiError("Health check failed", res.status);
      }
      return res.json();
    } catch (error) {
      if (!ALLOW_MOCK_FALLBACK) {
        throw error instanceof DigitalTwinApiError
          ? error
          : new DigitalTwinApiError(
              error instanceof Error ? error.message : "Health check failed"
            );
      }

      console.warn("[DEV] Backend health check failed, returning mock status");
      return { status: "mock", timestamp: new Date().toISOString(), usedMockData: true };
    }
  },
};
