// ============================================
// Digital Twin Store - State Management
// ============================================

import { create } from "zustand";
import { subscribeWithSelector } from "zustand/middleware";
import type {
  EquipmentState,
  PowerFlowData,
  TopologyEdge,
  ViewSettings,
  Vector3,
  EquipmentMeasurements,
  WSMessage,
} from "../types/digitalTwin";
import { digitalTwinApi } from "../services/digitalTwinApi";
import {
  getDigitalTwinWebSocket,
  resetDigitalTwinWebSocket,
} from "../services/digitalTwinWebSocket";

// ============================================
// Store State Interface
// ============================================

interface DigitalTwinState {
  // Equipment data
  equipment: Map<string, EquipmentState>;
  topology: TopologyEdge[];
  powerFlow: PowerFlowData[];

  // Selection
  selectedEquipmentId: string | null;
  hoveredEquipmentId: string | null;

  // View settings
  viewSettings: ViewSettings;

  // Camera state
  cameraPosition: Vector3;
  cameraTarget: Vector3;

  // Loading states
  isLoading: boolean;
  isInitialized: boolean;
  loadingProgress: number;

  // Connection state
  wsConnected: boolean;
  lastUpdateTime: string | null;
  updateFrequency: number;

  // Fault highlighting
  faultZones: string[];
  affectedEquipment: string[];

  // Error state
  error: string | null;

  // Actions - Data operations
  initializeScene: () => Promise<void>;
  refreshData: () => Promise<void>;
  updateEquipmentState: (id: string, state: Partial<EquipmentState>) => void;
  updateEquipmentMeasurements: (id: string, measurements: Partial<EquipmentMeasurements>) => void;
  updatePowerFlow: (flows: PowerFlowData[]) => void;
  updateTopology: (edges: TopologyEdge[]) => void;
  updateTopologyEdgeStatus: (edgeId: string, status: "open" | "closed") => void;

  // Actions - Selection
  selectEquipment: (id: string | null) => void;
  setHoveredEquipment: (id: string | null) => void;
  focusOnEquipment: (id: string) => void;

  // Actions - View settings
  setViewMode: (mode: "3d" | "2d") => void;
  toggleLayer: (
    layer: "showPowerFlow" | "showLabels" | "showMeasurements" | "showTopology" | "showFaultZones" | "showGrid" | "showScaleRuler" | "showEnvironment"
  ) => void;
  setColorMode: (mode: ViewSettings["colorMode"]) => void;
  setCameraPreset: (preset: ViewSettings["cameraPreset"]) => void;
  setAnimationSpeed: (speed: number) => void;

  // Actions - Camera
  setCameraPosition: (position: Vector3) => void;
  setCameraTarget: (target: Vector3) => void;
  resetCamera: () => void;

  // Actions - Fault handling
  highlightFaultZone: (equipmentIds: string[]) => void;
  clearFaultHighlights: () => void;
  setAffectedEquipment: (equipmentIds: string[]) => void;

  // Actions - WebSocket
  connectWebSocket: () => Promise<void>;
  disconnectWebSocket: () => void;

  // Actions - Utilities
  clearError: () => void;
  reset: () => void;
}

// ============================================
// Initial State
// ============================================

const initialViewSettings: ViewSettings = {
  mode: "3d",
  showPowerFlow: true,
  showLabels: true,
  showMeasurements: false,
  showTopology: true,
  showFaultZones: true,
  showGrid: true,
  showScaleRuler: true,      // Phase 2: Scale ruler enabled by default
  showEnvironment: true,     // Phase 2: Environment elements enabled
  colorMode: "status",
  cameraPreset: "overview",
  animationSpeed: 1,
};

const initialCameraPosition: Vector3 = { x: 50, y: 50, z: 50 };
const initialCameraTarget: Vector3 = { x: 0, y: 0, z: 0 };

const initialState = {
  equipment: new Map<string, EquipmentState>(),
  topology: [] as TopologyEdge[],
  powerFlow: [] as PowerFlowData[],
  selectedEquipmentId: null as string | null,
  hoveredEquipmentId: null as string | null,
  viewSettings: initialViewSettings,
  cameraPosition: initialCameraPosition,
  cameraTarget: initialCameraTarget,
  isLoading: false,
  isInitialized: false,
  loadingProgress: 0,
  wsConnected: false,
  lastUpdateTime: null as string | null,
  updateFrequency: 0,
  faultZones: [] as string[],
  affectedEquipment: [] as string[],
  error: null as string | null,
};

// ============================================
// Store Implementation
// ============================================

export const useDigitalTwinStore = create<DigitalTwinState>()(
  subscribeWithSelector((set, get) => ({
    ...initialState,

    // ============================================
    // Data Operations
    // ============================================

    initializeScene: async () => {
      if (get().isInitialized) return;

      set({ isLoading: true, loadingProgress: 0, error: null });

      try {
        set({ loadingProgress: 10 });

        const response = await digitalTwinApi.initializeScene();

        set({ loadingProgress: 50 });

        // Convert equipment array to Map
        const equipmentMap = new Map<string, EquipmentState>();
        response.equipment.forEach((eq) => {
          equipmentMap.set(eq.id, eq);
        });

        set({
          equipment: equipmentMap,
          topology: response.topology,
          powerFlow: response.powerFlow,
          loadingProgress: 80,
        });

        // Connect WebSocket
        await get().connectWebSocket();

        set({
          isLoading: false,
          isInitialized: true,
          loadingProgress: 100,
          lastUpdateTime: response.timestamp,
        });
      } catch (error) {
        set({
          isLoading: false,
          error: error instanceof Error ? error.message : "Failed to initialize scene",
        });
      }
    },

    refreshData: async () => {
      try {
        const response = await digitalTwinApi.initializeScene();

        const equipmentMap = new Map<string, EquipmentState>();
        response.equipment.forEach((eq) => {
          equipmentMap.set(eq.id, eq);
        });

        set({
          equipment: equipmentMap,
          topology: response.topology,
          powerFlow: response.powerFlow,
          lastUpdateTime: response.timestamp,
        });
      } catch (error) {
        set({
          error: error instanceof Error ? error.message : "Failed to refresh data",
        });
      }
    },

    updateEquipmentState: (id, state) => {
      set((current) => {
        const existing = current.equipment.get(id);
        if (!existing) return current;

        const newEquipment = new Map(current.equipment);
        newEquipment.set(id, { ...existing, ...state });

        return {
          equipment: newEquipment,
          lastUpdateTime: new Date().toISOString(),
        };
      });
    },

    updateEquipmentMeasurements: (id, measurements) => {
      set((current) => {
        const existing = current.equipment.get(id);
        if (!existing) return current;

        const newEquipment = new Map(current.equipment);
        newEquipment.set(id, {
          ...existing,
          measurements: { ...existing.measurements, ...measurements },
        });

        return {
          equipment: newEquipment,
          lastUpdateTime: new Date().toISOString(),
        };
      });
    },

    updatePowerFlow: (flows) => {
      set({
        powerFlow: flows,
        lastUpdateTime: new Date().toISOString(),
      });
    },

    updateTopology: (edges) => {
      set({
        topology: edges,
        lastUpdateTime: new Date().toISOString(),
      });
    },

    updateTopologyEdgeStatus: (edgeId, status) => {
      set((current) => {
        const newTopology = current.topology.map((edge) =>
          edge.id === edgeId ? { ...edge, status } : edge
        );
        return {
          topology: newTopology,
          lastUpdateTime: new Date().toISOString(),
        };
      });
    },

    // ============================================
    // Selection
    // ============================================

    selectEquipment: (id) => {
      set({ selectedEquipmentId: id });
    },

    setHoveredEquipment: (id) => {
      set({ hoveredEquipmentId: id });
    },

    focusOnEquipment: (id) => {
      const equipment = get().equipment.get(id);
      if (!equipment) return;

      // Calculate camera position to focus on equipment
      const { position } = equipment;
      const offset = 20;

      set({
        selectedEquipmentId: id,
        cameraPosition: {
          x: position.x + offset,
          y: position.y + offset,
          z: position.z + offset,
        },
        cameraTarget: position,
        viewSettings: {
          ...get().viewSettings,
          cameraPreset: "custom",
        },
      });
    },

    // ============================================
    // View Settings
    // ============================================

    setViewMode: (mode) => {
      set((current) => ({
        viewSettings: { ...current.viewSettings, mode },
      }));
    },

    toggleLayer: (layer) => {
      set((current) => ({
        viewSettings: {
          ...current.viewSettings,
          [layer]: !current.viewSettings[layer],
        },
      }));
    },

    setColorMode: (mode) => {
      set((current) => ({
        viewSettings: { ...current.viewSettings, colorMode: mode },
      }));
    },

    setCameraPreset: (preset) => {
      const presets = {
        overview: {
          position: { x: 50, y: 50, z: 50 },
          target: { x: 0, y: 0, z: 0 },
        },
        substation: {
          position: { x: 20, y: 15, z: 20 },
          target: { x: 0, y: 0, z: 0 },
        },
        line: {
          position: { x: 0, y: 30, z: 60 },
          target: { x: 0, y: 0, z: 0 },
        },
        custom: {
          position: get().cameraPosition,
          target: get().cameraTarget,
        },
      };

      const presetConfig = presets[preset];

      set({
        viewSettings: { ...get().viewSettings, cameraPreset: preset },
        cameraPosition: presetConfig.position,
        cameraTarget: presetConfig.target,
      });
    },

    setAnimationSpeed: (speed) => {
      set((current) => ({
        viewSettings: { ...current.viewSettings, animationSpeed: speed },
      }));
    },

    // ============================================
    // Camera
    // ============================================

    setCameraPosition: (position) => {
      set({
        cameraPosition: position,
        viewSettings: { ...get().viewSettings, cameraPreset: "custom" },
      });
    },

    setCameraTarget: (target) => {
      set({
        cameraTarget: target,
        viewSettings: { ...get().viewSettings, cameraPreset: "custom" },
      });
    },

    resetCamera: () => {
      set({
        cameraPosition: initialCameraPosition,
        cameraTarget: initialCameraTarget,
        viewSettings: { ...get().viewSettings, cameraPreset: "overview" },
      });
    },

    // ============================================
    // Fault Handling
    // ============================================

    highlightFaultZone: (equipmentIds) => {
      set({ faultZones: equipmentIds });
    },

    clearFaultHighlights: () => {
      set({ faultZones: [], affectedEquipment: [] });
    },

    setAffectedEquipment: (equipmentIds) => {
      set({ affectedEquipment: equipmentIds });
    },

    // ============================================
    // WebSocket
    // ============================================

    connectWebSocket: async () => {
      const ws = getDigitalTwinWebSocket({
        onConnect: () => {
          set({ wsConnected: true });
        },
        onDisconnect: () => {
          set({ wsConnected: false });
        },
        onError: (error) => {
          console.error("WebSocket error:", error);
        },
      });

      // Handle incoming messages
      ws.on("equipment_update", (message) => {
        const { equipmentId, measurements, status } = message.data;

        if (measurements) {
          get().updateEquipmentMeasurements(equipmentId, measurements);
        }

        if (status) {
          get().updateEquipmentState(equipmentId, { status });
        }
      });

      ws.on("power_flow_update", (message) => {
        get().updatePowerFlow(message.data);
      });

      ws.on("topology_change", (message) => {
        const { edgeId, action } = message.data;
        get().updateTopologyEdgeStatus(edgeId, action === "close" ? "closed" : "open");
      });

      ws.on("fault_alert", (message) => {
        const { equipmentId, affectedEquipment } = message.data;

        // Update equipment status
        get().updateEquipmentState(equipmentId, { status: "fault" });

        // Highlight fault zone
        get().highlightFaultZone([equipmentId]);
        get().setAffectedEquipment(affectedEquipment);
      });

      await ws.connect();
    },

    disconnectWebSocket: () => {
      resetDigitalTwinWebSocket();
      set({ wsConnected: false });
    },

    // ============================================
    // Utilities
    // ============================================

    clearError: () => {
      set({ error: null });
    },

    reset: () => {
      get().disconnectWebSocket();
      set(initialState);
    },
  }))
);

// ============================================
// Selectors
// ============================================

export const selectEquipmentList = (state: DigitalTwinState) =>
  Array.from(state.equipment.values());

export const selectEquipmentById = (state: DigitalTwinState, id: string) =>
  state.equipment.get(id);

export const selectEquipmentByType = (
  state: DigitalTwinState,
  type: EquipmentState["type"]
) => Array.from(state.equipment.values()).filter((e) => e.type === type);

export const selectSelectedEquipment = (state: DigitalTwinState) =>
  state.selectedEquipmentId ? state.equipment.get(state.selectedEquipmentId) : null;

export const selectFaultedEquipment = (state: DigitalTwinState) =>
  Array.from(state.equipment.values()).filter((e) => e.status === "fault");

export const selectWarningEquipment = (state: DigitalTwinState) =>
  Array.from(state.equipment.values()).filter((e) => e.status === "warning");

export const selectEquipmentCount = (state: DigitalTwinState) => ({
  total: state.equipment.size,
  normal: Array.from(state.equipment.values()).filter((e) => e.status === "normal").length,
  warning: Array.from(state.equipment.values()).filter((e) => e.status === "warning").length,
  fault: Array.from(state.equipment.values()).filter((e) => e.status === "fault").length,
  maintenance: Array.from(state.equipment.values()).filter((e) => e.status === "maintenance").length,
  offline: Array.from(state.equipment.values()).filter((e) => e.status === "offline").length,
});

export const selectTopologyByEquipment = (state: DigitalTwinState, equipmentId: string) =>
  state.topology.filter((e) => e.source === equipmentId || e.target === equipmentId);

export const selectPowerFlowByEquipment = (state: DigitalTwinState, equipmentId: string) =>
  state.powerFlow.filter(
    (f) => f.fromEquipment === equipmentId || f.toEquipment === equipmentId
  );

export const selectOverloadedBranches = (state: DigitalTwinState) =>
  state.powerFlow.filter((f) => f.status === "overload" || f.status === "critical");
