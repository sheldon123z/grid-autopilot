/**
 * Fault Store
 *
 * Zustand store for managing fault diagnosis state.
 * Integrates with alarm-fusion and diagnosis backend services.
 */

import { create } from "zustand";
import type {
  AlarmEvent,
  AlarmGroup,
  AggregatedAlarmsResponse,
  CEPMatch,
  DiagnosisResult,
  FaultDiagnosisView,
  StormInfo,
  WSMessage,
  DiagnosisRequest,
  CorrelationResponse,
} from "../types/fault";
import { diagnosisResultToView, mapAlarmSeverityToRiskLevel } from "../types/fault";
import { alarmApi, getAlarmWebSocket } from "../services/alarmApi";
import { diagnosisApi } from "../services/diagnosisApi";

// ============================================
// Store Interface
// ============================================

interface FaultState {
  // Alarm data (real-time from alarm-fusion)
  alarms: AlarmEvent[];
  alarmGroups: AlarmGroup[];
  aggregatedResponse: AggregatedAlarmsResponse | null;

  // CEP data
  cepMatches: CEPMatch[];

  // Diagnosis data
  diagnoses: DiagnosisResult[];
  faultViews: FaultDiagnosisView[];

  // Selected fault for detail view
  selectedFaultId: string | null;
  selectedFault: FaultDiagnosisView | null;

  // Storm status
  isStorm: boolean;
  stormInfo: StormInfo | null;

  // Statistics
  activeCount: number;
  resolvedCount: number;

  // Loading states
  isLoadingAlarms: boolean;
  isLoadingDiagnosis: boolean;
  diagnosisInProgress: Map<string, boolean>;

  // WebSocket connection
  wsConnected: boolean;
  wsReconnecting: boolean;

  // Error state
  error: string | null;

  // Actions - Alarm operations
  fetchAggregatedAlarms: () => Promise<void>;
  correlateAlarms: (alarmIds: string[]) => Promise<CorrelationResponse>;

  // Actions - Diagnosis operations
  executeDiagnosis: (alarmGroupId: string) => Promise<DiagnosisResult | null>;
  executeDiagnosisFromAlarms: (
    eventId: string,
    alarms: AlarmEvent[]
  ) => Promise<DiagnosisResult | null>;
  fetchDiagnosisHistory: (limit?: number) => Promise<void>;

  // Actions - Selection
  selectFault: (faultId: string | null) => void;

  // Actions - WebSocket
  connectWebSocket: () => Promise<void>;
  disconnectWebSocket: () => void;

  // Actions - Real-time updates (from WebSocket)
  addAlarm: (alarm: AlarmEvent) => void;
  addCEPMatch: (match: CEPMatch) => void;
  updateStormStatus: (info: StormInfo | null) => void;

  // Actions - Utilities
  clearError: () => void;
  reset: () => void;
}

// ============================================
// Initial State
// ============================================

const initialState = {
  alarms: [],
  alarmGroups: [],
  aggregatedResponse: null,
  cepMatches: [],
  diagnoses: [],
  faultViews: [],
  selectedFaultId: null,
  selectedFault: null,
  isStorm: false,
  stormInfo: null,
  activeCount: 0,
  resolvedCount: 0,
  isLoadingAlarms: false,
  isLoadingDiagnosis: false,
  diagnosisInProgress: new Map(),
  wsConnected: false,
  wsReconnecting: false,
  error: null,
};

// ============================================
// Fault Store
// ============================================

export const useFaultStore = create<FaultState>((set, get) => ({
  ...initialState,

  // ----------------------------------------
  // Alarm Operations
  // ----------------------------------------

  fetchAggregatedAlarms: async () => {
    set({ isLoadingAlarms: true, error: null });

    try {
      const response = await alarmApi.getAggregatedAlarms({
        minCount: 1,
        includeInactive: false,
        limit: 100,
      });

      // Extract alarms from groups
      const allAlarms: AlarmEvent[] = [];
      response.groups.forEach((group) => {
        if (group.alarms) {
          allAlarms.push(...group.alarms);
        }
      });

      // Convert to fault views for display
      const faultViews = convertGroupsToFaultViews(response.groups);

      // Count active vs resolved
      const activeCount = response.groups.filter((g) => g.is_active).length;
      const resolvedCount = response.total_groups - activeCount;

      set({
        alarms: allAlarms,
        alarmGroups: response.groups,
        aggregatedResponse: response,
        faultViews,
        activeCount,
        resolvedCount,
        isStorm: response.storm_status !== "normal",
        stormInfo: response.storm_info ?? null,
        isLoadingAlarms: false,
      });
    } catch (error) {
      const message = error instanceof Error ? error.message : "Failed to fetch alarms";
      set({ isLoadingAlarms: false, error: message });
      console.error("Failed to fetch aggregated alarms:", error);
    }
  },

  correlateAlarms: async (alarmIds: string[]) => {
    try {
      const response = await alarmApi.correlateAlarms({
        alarm_ids: alarmIds,
        time_window_seconds: 60,
        include_spatial: true,
        include_temporal: true,
      });
      return response;
    } catch (error) {
      const message = error instanceof Error ? error.message : "Failed to correlate alarms";
      set({ error: message });
      throw error;
    }
  },

  // ----------------------------------------
  // Diagnosis Operations
  // ----------------------------------------

  executeDiagnosis: async (alarmGroupId: string) => {
    const state = get();

    // Find the alarm group
    const group = state.alarmGroups.find((g) => g.group_id === alarmGroupId);
    if (!group) {
      set({ error: `Alarm group ${alarmGroupId} not found` });
      return null;
    }

    // Check if already in progress
    if (state.diagnosisInProgress.get(alarmGroupId)) {
      return null;
    }

    // Mark as in progress
    const newInProgress = new Map(state.diagnosisInProgress);
    newInProgress.set(alarmGroupId, true);
    set({ diagnosisInProgress: newInProgress, isLoadingDiagnosis: true, error: null });

    try {
      // Create diagnosis request from alarm group
      const request = createDiagnosisRequestFromGroup(alarmGroupId, group);
      const result = await diagnosisApi.diagnose(request);

      // Update state with result
      set((current) => {
        const newDiagnoses = [...current.diagnoses, result];
        const newFaultView = diagnosisResultToView(result);

        // Update or add the fault view
        const existingIndex = current.faultViews.findIndex(
          (v) => v.id === alarmGroupId || v.diagnosisRequestId === result.request_id
        );

        let updatedFaultViews: FaultDiagnosisView[];
        if (existingIndex >= 0) {
          updatedFaultViews = [...current.faultViews];
          updatedFaultViews[existingIndex] = newFaultView;
        } else {
          updatedFaultViews = [newFaultView, ...current.faultViews];
        }

        // Clear in progress
        const clearedInProgress = new Map(current.diagnosisInProgress);
        clearedInProgress.delete(alarmGroupId);

        return {
          diagnoses: newDiagnoses,
          faultViews: updatedFaultViews,
          diagnosisInProgress: clearedInProgress,
          isLoadingDiagnosis: clearedInProgress.size > 0,
        };
      });

      return result;
    } catch (error) {
      const message = error instanceof Error ? error.message : "Diagnosis failed";

      set((current) => {
        const clearedInProgress = new Map(current.diagnosisInProgress);
        clearedInProgress.delete(alarmGroupId);

        return {
          error: message,
          diagnosisInProgress: clearedInProgress,
          isLoadingDiagnosis: clearedInProgress.size > 0,
        };
      });

      console.error("Diagnosis failed:", error);
      return null;
    }
  },

  executeDiagnosisFromAlarms: async (eventId: string, alarms: AlarmEvent[]) => {
    const state = get();

    // Check if already in progress
    if (state.diagnosisInProgress.get(eventId)) {
      return null;
    }

    // Mark as in progress
    const newInProgress = new Map(state.diagnosisInProgress);
    newInProgress.set(eventId, true);
    set({ diagnosisInProgress: newInProgress, isLoadingDiagnosis: true, error: null });

    try {
      // Create diagnosis request
      const request = diagnosisApi.createDiagnosisRequestFromAlarms(
        eventId,
        alarms.map((a) => ({
          device_id: a.device_id,
          alarm_type: a.alarm_type,
          timestamp: a.timestamp,
          severity: a.severity,
          description: a.description,
        }))
      );

      const result = await diagnosisApi.diagnose(request);

      // Update state
      set((current) => {
        const newDiagnoses = [...current.diagnoses, result];
        const newFaultView = diagnosisResultToView(result);

        const clearedInProgress = new Map(current.diagnosisInProgress);
        clearedInProgress.delete(eventId);

        return {
          diagnoses: newDiagnoses,
          faultViews: [newFaultView, ...current.faultViews],
          diagnosisInProgress: clearedInProgress,
          isLoadingDiagnosis: clearedInProgress.size > 0,
        };
      });

      return result;
    } catch (error) {
      const message = error instanceof Error ? error.message : "Diagnosis failed";

      set((current) => {
        const clearedInProgress = new Map(current.diagnosisInProgress);
        clearedInProgress.delete(eventId);

        return {
          error: message,
          diagnosisInProgress: clearedInProgress,
          isLoadingDiagnosis: clearedInProgress.size > 0,
        };
      });

      console.error("Diagnosis failed:", error);
      return null;
    }
  },

  fetchDiagnosisHistory: async (limit = 20) => {
    set({ isLoadingDiagnosis: true, error: null });

    try {
      const history = await diagnosisApi.getHistory({ limit, days: 7 });

      // Convert history records to fault views
      const historyViews: FaultDiagnosisView[] = history.records.map((record) => ({
        id: record.request_id,
        faultType: diagnosisApi.formatFaultType(record.fault_type || "unknown"),
        location: record.location || "Unknown",
        severity: record.confidence >= 0.9 ? "critical" : record.confidence >= 0.7 ? "high" : "medium",
        detectedAt: record.timestamp,
        affectedArea: [],
        rootCause: record.outcome || "Analysis completed",
        confidence: record.confidence,
        suggestedActions: [],
        status: "diagnosed",
        diagnosisRequestId: record.request_id,
      }));

      set((current) => ({
        faultViews: mergeFaultViews(current.faultViews, historyViews),
        isLoadingDiagnosis: false,
      }));
    } catch (error) {
      const message = error instanceof Error ? error.message : "Failed to fetch history";
      set({ isLoadingDiagnosis: false, error: message });
      console.error("Failed to fetch diagnosis history:", error);
    }
  },

  // ----------------------------------------
  // Selection
  // ----------------------------------------

  selectFault: (faultId: string | null) => {
    const state = get();
    const selectedFault = faultId
      ? state.faultViews.find((f) => f.id === faultId) ?? null
      : null;

    set({ selectedFaultId: faultId, selectedFault });
  },

  // ----------------------------------------
  // WebSocket Connection
  // ----------------------------------------

  connectWebSocket: async () => {
    const ws = getAlarmWebSocket({
      topics: ["alarms", "patterns", "storms"],
      onConnect: () => {
        set({ wsConnected: true, wsReconnecting: false });
      },
      onDisconnect: () => {
        set({ wsConnected: false });
      },
      onError: (error) => {
        console.error("WebSocket error:", error);
        set({ error: error.message });
      },
    });

    set({ wsReconnecting: true });

    try {
      await ws.connect();

      // Set up message handlers
      ws.on<AlarmEvent>("alarm", (message: WSMessage<AlarmEvent>) => {
        get().addAlarm(message.data);
      });

      ws.on<CEPMatch>("pattern_match", (message: WSMessage<CEPMatch>) => {
        get().addCEPMatch(message.data);
      });

      ws.on<StormInfo>("storm", (message: WSMessage<StormInfo>) => {
        get().updateStormStatus(message.data);
      });

      set({ wsConnected: true, wsReconnecting: false });
    } catch (error) {
      const message = error instanceof Error ? error.message : "WebSocket connection failed";
      set({ wsConnected: false, wsReconnecting: false, error: message });
      throw error;
    }
  },

  disconnectWebSocket: () => {
    const ws = getAlarmWebSocket();
    ws.disconnect();
    set({ wsConnected: false });
  },

  // ----------------------------------------
  // Real-time Updates
  // ----------------------------------------

  addAlarm: (alarm: AlarmEvent) => {
    set((state) => {
      // Add to alarms list (limit to 1000)
      const newAlarms = [alarm, ...state.alarms.slice(0, 999)];

      // Update active count
      const activeCount = newAlarms.filter(
        (a) => a.processing_status !== "forwarded"
      ).length;

      return {
        alarms: newAlarms,
        activeCount,
      };
    });
  },

  addCEPMatch: (match: CEPMatch) => {
    set((state) => ({
      cepMatches: [match, ...state.cepMatches.slice(0, 99)],
    }));
  },

  updateStormStatus: (info: StormInfo | null) => {
    set({
      isStorm: info !== null && info.status !== "ended",
      stormInfo: info,
    });
  },

  // ----------------------------------------
  // Utilities
  // ----------------------------------------

  clearError: () => set({ error: null }),

  reset: () => {
    const ws = getAlarmWebSocket();
    ws.disconnect();
    set(initialState);
  },
}));

// ============================================
// Helper Functions
// ============================================

/**
 * Convert alarm groups to fault diagnosis views
 */
function convertGroupsToFaultViews(groups: AlarmGroup[]): FaultDiagnosisView[] {
  return groups.map((group) => {
    const firstAlarm = group.alarms?.[0];
    const alarmTypes = [...new Set(group.alarms?.map((a) => a.alarm_type) || [])];
    const devices = [...new Set(group.alarms?.map((a) => a.device_id) || [])];

    return {
      id: group.group_id,
      faultType: alarmTypes.length === 1
        ? diagnosisApi.formatFaultType(alarmTypes[0])
        : `${alarmTypes.length} types of alarms`,
      location: firstAlarm?.device_id || "Unknown",
      severity: mapAlarmSeverityToRiskLevel(group.severity),
      detectedAt: group.first_alarm_time,
      affectedArea: devices,
      rootCause: `${group.alarm_count} alarms detected`,
      confidence: 0.5, // Unknown until diagnosis
      suggestedActions: ["Execute diagnosis", "Review alarms"],
      status: group.is_active ? "detected" : "resolved",
      sourceAlarmIds: group.alarms?.map((a) => a.alarm_id),
    };
  });
}

/**
 * Create diagnosis request from alarm group
 */
function createDiagnosisRequestFromGroup(
  eventId: string,
  group: AlarmGroup
): DiagnosisRequest {
  const alarms = group.alarms || [];

  return diagnosisApi.createDiagnosisRequestFromAlarms(
    eventId,
    alarms.map((a) => ({
      device_id: a.device_id,
      alarm_type: a.alarm_type,
      timestamp: a.timestamp,
      severity: a.severity,
      description: a.description,
    }))
  );
}

/**
 * Merge fault views, avoiding duplicates
 */
function mergeFaultViews(
  existing: FaultDiagnosisView[],
  incoming: FaultDiagnosisView[]
): FaultDiagnosisView[] {
  const existingIds = new Set(existing.map((v) => v.id));
  const newViews = incoming.filter((v) => !existingIds.has(v.id));
  return [...existing, ...newViews];
}

// ============================================
// Selectors
// ============================================

/**
 * Select active faults (not resolved)
 */
export function selectActiveFaults(state: FaultState): FaultDiagnosisView[] {
  return state.faultViews.filter((f) => f.status !== "resolved");
}

/**
 * Select resolved faults
 */
export function selectResolvedFaults(state: FaultState): FaultDiagnosisView[] {
  return state.faultViews.filter((f) => f.status === "resolved");
}

/**
 * Select faults by severity
 */
export function selectFaultsBySeverity(
  state: FaultState,
  severity: FaultDiagnosisView["severity"]
): FaultDiagnosisView[] {
  return state.faultViews.filter((f) => f.severity === severity);
}

/**
 * Select critical faults (high severity, not resolved)
 */
export function selectCriticalFaults(state: FaultState): FaultDiagnosisView[] {
  return state.faultViews.filter(
    (f) => (f.severity === "critical" || f.severity === "high") && f.status !== "resolved"
  );
}

/**
 * Check if a specific fault diagnosis is in progress
 */
export function selectIsDiagnosisInProgress(state: FaultState, faultId: string): boolean {
  return state.diagnosisInProgress.get(faultId) ?? false;
}
