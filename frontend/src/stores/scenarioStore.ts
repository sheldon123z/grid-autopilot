// ============================================
// Scenario Store - Simulation & Playback State
// ============================================

import { create, type StoreApi } from "zustand";
import type {
  Scenario,
  ScenarioEvent,
  PlaybackState,
  EventInjection,
} from "../types/digitalTwin";
import { isPlaying as checkIsPlaying } from "../types/digitalTwin";
import { digitalTwinApi } from "../services/digitalTwinApi";

// ============================================
// Store State Interface
// ============================================

interface ScenarioState {
  // Available scenarios
  scenarios: Scenario[];
  selectedScenarioId: string | null;

  // Playback
  playback: PlaybackState;

  // Internal playback timer ID (managed within store)
  _playbackTimerId: ReturnType<typeof setInterval> | null;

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
  loadScenarios: (category?: Scenario["category"]) => Promise<void>;
  selectScenario: (id: string | null) => void;
  createScenario: (scenario: Omit<Scenario, "id" | "createdAt">) => Promise<Scenario>;

  // Actions - Playback
  play: () => void;
  pause: () => void;
  stop: () => void;
  seek: (time: number) => void;
  setSpeed: (speed: PlaybackState["speed"]) => void;
  stepForward: () => void;
  stepBackward: () => void;

  // Actions - What-if
  enableWhatIfMode: () => void;
  disableWhatIfMode: () => void;
  injectEvent: (event: Omit<EventInjection, "id" | "injectedAt">) => void;
  clearInjections: () => void;

  // Actions - Event log
  addEventToLog: (event: ScenarioEvent) => void;
  clearEventLog: () => void;

  // Actions - Utilities
  clearError: () => void;
  reset: () => void;
}

// ============================================
// Initial State
// ============================================

const initialPlayback: PlaybackState = {
  status: "stopped",
  speed: 1,
  currentTime: 0,
  duration: 0,
};

const initialState = {
  scenarios: [] as Scenario[],
  selectedScenarioId: null as string | null,
  playback: initialPlayback,
  _playbackTimerId: null as ReturnType<typeof setInterval> | null,
  eventLog: [] as ScenarioEvent[],
  injections: [] as EventInjection[],
  isWhatIfMode: false,
  isLoadingScenarios: false,
  isExecutingScenario: false,
  error: null as string | null,
};

// ============================================
// Playback Timer Utilities
// ============================================

type StoreGetSet = Pick<StoreApi<ScenarioState>, "getState" | "setState">;

const startPlaybackTimer = ({ getState, setState }: StoreGetSet): void => {
  const currentState = getState();
  if (currentState._playbackTimerId) return;

  const timerId = setInterval(() => {
    const state = getState();
    if (!checkIsPlaying(state.playback)) return;

    const selectedScenario = state.scenarios.find(
      (s) => s.id === state.selectedScenarioId
    );
    if (!selectedScenario) return;

    const increment = 0.1 * state.playback.speed; // 100ms tick
    const newTime = state.playback.currentTime + increment;

    // Check if we've reached the end
    if (newTime >= state.playback.duration) {
      setState({
        playback: {
          ...state.playback,
          status: "stopped",
          currentTime: state.playback.duration,
        },
        _playbackTimerId: null,
      });
      clearInterval(timerId);
      return;
    }

    // Check for events to trigger
    const previousTime = state.playback.currentTime;
    const eventsToTrigger = selectedScenario.events.filter(
      (e) => e.timestamp > previousTime && e.timestamp <= newTime
    );

    // Add triggered events to log
    if (eventsToTrigger.length > 0) {
      setState({
        eventLog: [...state.eventLog, ...eventsToTrigger],
      });
    }

    setState({
      playback: {
        ...state.playback,
        currentTime: newTime,
      },
    });
  }, 100);

  setState({ _playbackTimerId: timerId });
};

const stopPlaybackTimer = ({ getState, setState }: StoreGetSet): void => {
  const timerId = getState()._playbackTimerId;
  if (timerId) {
    clearInterval(timerId);
    setState({ _playbackTimerId: null });
  }
};

// ============================================
// Store Implementation
// ============================================

export const useScenarioStore = create<ScenarioState>()((set, get, api) => ({
  ...initialState,

  // ============================================
  // Scenario Management
  // ============================================

  loadScenarios: async (category) => {
    set({ isLoadingScenarios: true, error: null });

    try {
      const response = await digitalTwinApi.listScenarios(category);
      set({
        scenarios: response.scenarios,
        isLoadingScenarios: false,
      });
    } catch (error) {
      set({
        isLoadingScenarios: false,
        error: error instanceof Error ? error.message : "Failed to load scenarios",
      });
    }
  },

  selectScenario: (id) => {
    const scenario = id ? get().scenarios.find((s) => s.id === id) : null;

    // Stop any current playback
    stopPlaybackTimer({ getState: api.getState, setState: api.setState });

    set({
      selectedScenarioId: id,
      playback: {
        ...initialPlayback,
        duration: scenario?.duration ?? 0,
      },
      eventLog: [],
    });
  },

  createScenario: async (scenarioData) => {
    set({ isLoadingScenarios: true, error: null });

    try {
      const scenario = await digitalTwinApi.createScenario(scenarioData);
      set((current) => ({
        scenarios: [...current.scenarios, scenario],
        isLoadingScenarios: false,
      }));
      return scenario;
    } catch (error) {
      set({
        isLoadingScenarios: false,
        error: error instanceof Error ? error.message : "Failed to create scenario",
      });
      throw error;
    }
  },

  // ============================================
  // Playback Controls
  // ============================================

  play: () => {
    const scenario = get().scenarios.find((s) => s.id === get().selectedScenarioId);
    if (!scenario) return;

    // If at the end, reset to beginning
    if (get().playback.currentTime >= get().playback.duration) {
      set((current) => ({
        playback: {
          ...current.playback,
          currentTime: 0,
        },
        eventLog: [],
      }));
    }

    set((current) => ({
      playback: {
        ...current.playback,
        status: "playing",
      },
      isExecutingScenario: true,
    }));

    startPlaybackTimer({ getState: api.getState, setState: api.setState });

    // Notify backend (if available)
    digitalTwinApi.executeScenarioAction(scenario.id, "start", {
      time: get().playback.currentTime,
      speed: get().playback.speed,
    }).catch((error) => {
      // Backend not available, continue with local playback
      console.debug("Backend not available for scenario playback:", error.message);
    });
  },

  pause: () => {
    stopPlaybackTimer({ getState: api.getState, setState: api.setState });

    set((current) => ({
      playback: {
        ...current.playback,
        status: "paused",
      },
    }));

    const scenarioId = get().selectedScenarioId;
    if (scenarioId) {
      digitalTwinApi.executeScenarioAction(scenarioId, "pause").catch((error) => {
        console.debug("Backend pause action failed:", error.message);
      });
    }
  },

  stop: () => {
    stopPlaybackTimer({ getState: api.getState, setState: api.setState });

    set({
      playback: {
        ...get().playback,
        status: "stopped",
        currentTime: 0,
      },
      eventLog: [],
      isExecutingScenario: false,
    });

    const scenarioId = get().selectedScenarioId;
    if (scenarioId) {
      digitalTwinApi.executeScenarioAction(scenarioId, "stop").catch((error) => {
        console.debug("Backend stop action failed:", error.message);
      });
    }
  },

  seek: (time) => {
    const scenario = get().scenarios.find((s) => s.id === get().selectedScenarioId);
    if (!scenario) return;

    const clampedTime = Math.max(0, Math.min(time, get().playback.duration));

    // Update event log based on new time
    const eventsBeforeTime = scenario.events.filter(
      (e) => e.timestamp <= clampedTime
    );

    set({
      playback: {
        ...get().playback,
        currentTime: clampedTime,
      },
      eventLog: eventsBeforeTime,
    });

    digitalTwinApi.executeScenarioAction(scenario.id, "seek", {
      time: clampedTime,
    }).catch((error) => {
      console.debug("Backend seek action failed:", error.message);
    });
  },

  setSpeed: (speed) => {
    set((current) => ({
      playback: {
        ...current.playback,
        speed,
      },
    }));
  },

  stepForward: () => {
    const scenario = get().scenarios.find((s) => s.id === get().selectedScenarioId);
    if (!scenario) return;

    const currentTime = get().playback.currentTime;

    // Find next event
    const nextEvent = scenario.events
      .filter((e) => e.timestamp > currentTime)
      .sort((a, b) => a.timestamp - b.timestamp)[0];

    if (nextEvent) {
      get().seek(nextEvent.timestamp);
    } else {
      // Step to end
      get().seek(get().playback.duration);
    }
  },

  stepBackward: () => {
    const scenario = get().scenarios.find((s) => s.id === get().selectedScenarioId);
    if (!scenario) return;

    const currentTime = get().playback.currentTime;

    // Find previous event
    const previousEvent = scenario.events
      .filter((e) => e.timestamp < currentTime)
      .sort((a, b) => b.timestamp - a.timestamp)[0];

    if (previousEvent) {
      get().seek(previousEvent.timestamp);
    } else {
      // Step to beginning
      get().seek(0);
    }
  },

  // ============================================
  // What-if Mode
  // ============================================

  enableWhatIfMode: () => {
    set({ isWhatIfMode: true });
  },

  disableWhatIfMode: () => {
    set({ isWhatIfMode: false });
    get().clearInjections();
  },

  injectEvent: (eventData) => {
    const injection: EventInjection = {
      id: `INJ-${Date.now()}`,
      ...eventData,
      injectedAt: new Date().toISOString(),
    };

    set((current) => ({
      injections: [...current.injections, injection],
    }));

    // Send to backend
    digitalTwinApi.injectEvent({
      timestamp: get().playback.currentTime,
      type: eventData.type,
      equipmentId: eventData.equipmentId,
      description: `What-if: ${eventData.type} on ${eventData.equipmentId}`,
      parameters: eventData.parameters,
    }).catch((error) => {
      console.debug("Backend event injection failed:", error.message);
    });
  },

  clearInjections: () => {
    set({ injections: [] });
    digitalTwinApi.clearWhatIf().catch((error) => {
      console.debug("Backend what-if clear failed:", error.message);
    });
  },

  // ============================================
  // Event Log
  // ============================================

  addEventToLog: (event) => {
    set((current) => ({
      eventLog: [...current.eventLog, event],
    }));
  },

  clearEventLog: () => {
    set({ eventLog: [] });
  },

  // ============================================
  // Utilities
  // ============================================

  clearError: () => {
    set({ error: null });
  },

  reset: () => {
    stopPlaybackTimer({ getState: api.getState, setState: api.setState });
    set(initialState);
  },
}));

// ============================================
// Selectors
// ============================================

export const selectSelectedScenario = (state: ScenarioState) =>
  state.selectedScenarioId
    ? state.scenarios.find((s) => s.id === state.selectedScenarioId)
    : null;

export const selectPlaybackProgress = (state: ScenarioState) =>
  state.playback.duration > 0
    ? (state.playback.currentTime / state.playback.duration) * 100
    : 0;

export const selectIsPlaying = (state: ScenarioState) =>
  state.playback.status === "playing";

export const selectIsPaused = (state: ScenarioState) =>
  state.playback.status === "paused";

export const selectIsStopped = (state: ScenarioState) =>
  state.playback.status === "stopped";

export const selectUpcomingEvents = (state: ScenarioState) => {
  const scenario = state.selectedScenarioId
    ? state.scenarios.find((s) => s.id === state.selectedScenarioId)
    : null;

  if (!scenario) return [];

  return scenario.events
    .filter((e) => e.timestamp > state.playback.currentTime)
    .sort((a, b) => a.timestamp - b.timestamp)
    .slice(0, 5);
};

export const selectPastEvents = (state: ScenarioState) =>
  state.eventLog.slice(-10).reverse();

export const selectScenariosByCategory = (
  state: ScenarioState,
  category: Scenario["category"]
) => state.scenarios.filter((s) => s.category === category);

export const selectCurrentEvent = (state: ScenarioState) => {
  const scenario = selectSelectedScenario(state);
  if (!scenario) return null;

  const currentTime = state.playback.currentTime;
  return scenario.events
    .filter((e) => e.timestamp <= currentTime)
    .sort((a, b) => b.timestamp - a.timestamp)[0];
};

export const selectTimeFormatted = (seconds: number) => {
  const mins = Math.floor(seconds / 60);
  const secs = Math.floor(seconds % 60);
  return `${mins}:${secs.toString().padStart(2, "0")}`;
};
