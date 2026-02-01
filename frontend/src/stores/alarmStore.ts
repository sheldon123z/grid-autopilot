// ============================================
// Grid AutoPilot - Alarm Store
// ============================================

import { create } from "zustand";
import type { Alarm, AlarmGroup, CEPPattern, CEPMatch, AlarmSeverity, WSMessage } from "../types";
import { alarmApi } from "../api/client";
import { getAlarmWebSocket } from "../api/websocket";

// ============================================
// Store Interface
// ============================================

interface AlarmState {
  // Alarm data
  alarms: Alarm[];
  activeAlarms: Alarm[];
  alarmGroups: AlarmGroup[];
  cepPatterns: CEPPattern[];
  cepMatches: CEPMatch[];

  // Filters
  severityFilter: AlarmSeverity[];
  acknowledgedFilter: boolean | null;
  searchQuery: string;

  // Pagination
  page: number;
  pageSize: number;
  totalAlarms: number;

  // Storm detection
  isAlarmStorm: boolean;
  stormStartTime: string | null;
  stormAlarmCount: number;

  // Loading states
  loading: boolean;
  error: string | null;

  // WebSocket connection
  wsConnected: boolean;

  // Actions
  fetchAlarms: (params?: {
    page?: number;
    pageSize?: number;
    severity?: AlarmSeverity[];
    acknowledged?: boolean;
  }) => Promise<void>;
  fetchActiveAlarms: () => Promise<void>;
  fetchAlarmGroups: () => Promise<void>;
  fetchCEPPatterns: () => Promise<void>;
  acknowledgeAlarm: (alarmId: string) => Promise<void>;
  acknowledgeMultiple: (alarmIds: string[]) => Promise<void>;
  setSeverityFilter: (severities: AlarmSeverity[]) => void;
  setAcknowledgedFilter: (acknowledged: boolean | null) => void;
  setSearchQuery: (query: string) => void;
  setPage: (page: number) => void;
  addAlarm: (alarm: Alarm) => void;
  addCEPMatch: (match: CEPMatch) => void;
  setStormStatus: (isStorm: boolean, count?: number) => void;
  clearAlarms: () => void;
  connectWebSocket: () => Promise<void>;
  disconnectWebSocket: () => void;
}

// ============================================
// Alarm Store
// ============================================

export const useAlarmStore = create<AlarmState>((set, get) => ({
  // Initial state
  alarms: [],
  activeAlarms: [],
  alarmGroups: [],
  cepPatterns: [],
  cepMatches: [],
  severityFilter: [],
  acknowledgedFilter: null,
  searchQuery: "",
  page: 1,
  pageSize: 50,
  totalAlarms: 0,
  isAlarmStorm: false,
  stormStartTime: null,
  stormAlarmCount: 0,
  loading: false,
  error: null,
  wsConnected: false,

  // Fetch paginated alarms (using aggregated endpoint as fallback)
  fetchAlarms: async (params = {}) => {
    set({ loading: true, error: null });
    try {
      const { page = 1, pageSize = 50, severity, acknowledged } = params;
      // Use getAggregated as a fallback - in real implementation, backend should provide paginated alarms
      const groups = await alarmApi.getAggregated({
        severity: severity?.[0],
        status: acknowledged === false ? "active" : undefined,
      });

      // Flatten alarms from groups (handle mock data gracefully)
      const groupsArray = Array.isArray(groups) ? groups : (groups as any)?.data || [];
      const allAlarms = groupsArray.flatMap((g: any) => g.alarms || []);
      const startIdx = (page - 1) * pageSize;
      const paginatedAlarms = allAlarms.slice(startIdx, startIdx + pageSize);

      set({
        alarms: paginatedAlarms,
        page,
        pageSize,
        totalAlarms: allAlarms.length,
        loading: false,
      });
    } catch (error) {
      set({
        loading: false,
        error: error instanceof Error ? error.message : "Failed to fetch alarms",
      });
    }
  },

  // Fetch active (unresolved) alarms
  fetchActiveAlarms: async () => {
    try {
      const groups = await alarmApi.getAggregated({ status: "active" });
      // Handle mock data gracefully
      const groupsArray = Array.isArray(groups) ? groups : (groups as any)?.data || [];
      const activeAlarms = groupsArray.flatMap((g: any) => g.alarms || []).filter((a: any) => !a.resolved);
      set({ activeAlarms });
    } catch (error) {
      console.error("Failed to fetch active alarms:", error);
    }
  },

  // Fetch alarm groups
  fetchAlarmGroups: async () => {
    try {
      const groups = await alarmApi.getAggregated();
      set({ alarmGroups: groups });
    } catch (error) {
      console.error("Failed to fetch alarm groups:", error);
    }
  },

  // Fetch CEP patterns
  fetchCEPPatterns: async () => {
    try {
      const patterns = await alarmApi.getCepPatterns();
      set({ cepPatterns: patterns });
    } catch (error) {
      console.error("Failed to fetch CEP patterns:", error);
    }
  },

  // Acknowledge single alarm (client-side only until backend supports it)
  acknowledgeAlarm: async (alarmId: string) => {
    // Note: Backend doesn't have acknowledge endpoint yet
    // For now, update local state only
    set((state) => ({
      alarms: state.alarms.map((a) =>
        a.id === alarmId
          ? { ...a, acknowledged: true, acknowledgedAt: new Date().toISOString() }
          : a
      ),
      activeAlarms: state.activeAlarms.map((a) =>
        a.id === alarmId
          ? { ...a, acknowledged: true, acknowledgedAt: new Date().toISOString() }
          : a
      ),
    }));
  },

  // Acknowledge multiple alarms (client-side only until backend supports it)
  acknowledgeMultiple: async (alarmIds: string[]) => {
    // Note: Backend doesn't have batch acknowledge endpoint yet
    // For now, update local state only
    set((state) => ({
      alarms: state.alarms.map((a) =>
        alarmIds.includes(a.id)
          ? { ...a, acknowledged: true, acknowledgedAt: new Date().toISOString() }
          : a
      ),
      activeAlarms: state.activeAlarms.map((a) =>
        alarmIds.includes(a.id)
          ? { ...a, acknowledged: true, acknowledgedAt: new Date().toISOString() }
          : a
      ),
    }));
  },

  // Filter setters
  setSeverityFilter: (severities) => set({ severityFilter: severities }),
  setAcknowledgedFilter: (acknowledged) => set({ acknowledgedFilter: acknowledged }),
  setSearchQuery: (query) => set({ searchQuery: query }),
  setPage: (page) => set({ page }),

  // Add new alarm (from WebSocket)
  addAlarm: (alarm) => {
    set((state) => {
      // Check for alarm storm (>100 alarms in 1 minute)
      const recentAlarms = state.activeAlarms.filter((a) => {
        const alarmTime = new Date(a.timestamp).getTime();
        const oneMinuteAgo = Date.now() - 60000;
        return alarmTime > oneMinuteAgo;
      });

      const isStorm = recentAlarms.length > 100;

      return {
        alarms: [alarm, ...state.alarms.slice(0, 999)],
        activeAlarms: alarm.resolved
          ? state.activeAlarms
          : [alarm, ...state.activeAlarms],
        isAlarmStorm: isStorm,
        stormStartTime: isStorm && !state.isAlarmStorm ? new Date().toISOString() : state.stormStartTime,
        stormAlarmCount: isStorm ? recentAlarms.length + 1 : 0,
      };
    });
  },

  // Add CEP match
  addCEPMatch: (match) => {
    set((state) => ({
      cepMatches: [match, ...state.cepMatches.slice(0, 99)],
    }));
  },

  // Set storm status
  setStormStatus: (isStorm, count = 0) => {
    set({
      isAlarmStorm: isStorm,
      stormStartTime: isStorm ? new Date().toISOString() : null,
      stormAlarmCount: count,
    });
  },

  // Clear all alarms
  clearAlarms: () => {
    set({
      alarms: [],
      activeAlarms: [],
      cepMatches: [],
    });
  },

  // Connect to WebSocket for real-time alarms
  connectWebSocket: async () => {
    const ws = getAlarmWebSocket();

    try {
      await ws.connect();
      ws.subscribe(["alarms", "patterns", "storms"]);

      // Set up message handlers
      ws.on<Alarm>("alarm", (message) => {
        get().addAlarm(message.data);
      });

      ws.on<CEPMatch>("pattern_match", (message) => {
        get().addCEPMatch(message.data);
      });

      ws.on("storm", (message: WSMessage<{ status: string; alarmCount: number }>) => {
        const { status, alarmCount } = message.data;
        get().setStormStatus(status === "started" || status === "ongoing", alarmCount);
      });

      set({ wsConnected: true });
    } catch (error) {
      console.error("Failed to connect to alarm WebSocket:", error);
      set({ wsConnected: false });
    }
  },

  // Disconnect WebSocket
  disconnectWebSocket: () => {
    const ws = getAlarmWebSocket();
    ws.disconnect();
    set({ wsConnected: false });
  },
}));

// ============================================
// Computed Selectors
// ============================================

export const selectFilteredAlarms = (state: AlarmState): Alarm[] => {
  let filtered = state.alarms;

  // Filter by severity
  if (state.severityFilter.length > 0) {
    filtered = filtered.filter((a) => state.severityFilter.includes(a.severity));
  }

  // Filter by acknowledged status
  if (state.acknowledgedFilter !== null) {
    filtered = filtered.filter((a) => a.acknowledged === state.acknowledgedFilter);
  }

  // Filter by search query
  if (state.searchQuery) {
    const query = state.searchQuery.toLowerCase();
    filtered = filtered.filter(
      (a) =>
        a.deviceName.toLowerCase().includes(query) ||
        a.description.toLowerCase().includes(query) ||
        a.alarmType.toLowerCase().includes(query)
    );
  }

  return filtered;
};

export const selectAlarmCountBySeverity = (
  state: AlarmState
): Record<AlarmSeverity, number> => {
  const counts: Record<AlarmSeverity, number> = {
    critical: 0,
    major: 0,
    minor: 0,
    warning: 0,
    info: 0,
  };

  state.activeAlarms.forEach((alarm) => {
    counts[alarm.severity]++;
  });

  return counts;
};

export const selectUnacknowledgedCount = (state: AlarmState): number => {
  return state.activeAlarms.filter((a) => !a.acknowledged).length;
};

export const selectCriticalAlarms = (state: AlarmState): Alarm[] => {
  return state.activeAlarms.filter(
    (a) => a.severity === "critical" && !a.acknowledged
  );
};
