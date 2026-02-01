/**
 * Artifact Store
 *
 * Manages state for artifacts (charts, code previews, visualizations)
 * that can be displayed in the ArtifactPane sidebar.
 */

import { create } from "zustand";

/**
 * Supported artifact types
 */
export type ArtifactType =
  | "chart"
  | "code"
  | "table"
  | "diagram"
  | "json"
  | "markdown"
  | "image"
  | "custom";

/**
 * Chart-specific data for ECharts integration
 */
export interface ChartArtifactData {
  type: "chart";
  /** ECharts option object */
  options: Record<string, unknown>;
  /** Chart theme (dark/light) */
  theme?: "dark" | "light";
  /** Whether to enable bidirectional interaction */
  interactive?: boolean;
}

/**
 * Code-specific data for code preview
 */
export interface CodeArtifactData {
  type: "code";
  /** Programming language */
  language: string;
  /** Code content */
  code: string;
  /** Whether to show preview (for HTML/React) */
  showPreview?: boolean;
  /** File name for display */
  filename?: string;
}

/**
 * Table-specific data
 */
export interface TableArtifactData {
  type: "table";
  /** Column definitions */
  columns: Array<{
    key: string;
    label: string;
    sortable?: boolean;
  }>;
  /** Row data */
  rows: Array<Record<string, unknown>>;
  /** Enable pagination */
  pagination?: boolean;
}

/**
 * JSON viewer data
 */
export interface JsonArtifactData {
  type: "json";
  /** JSON content */
  data: unknown;
  /** Collapsed depth level */
  defaultCollapsed?: number;
}

/**
 * Markdown viewer data
 */
export interface MarkdownArtifactData {
  type: "markdown";
  /** Markdown content */
  content: string;
}

/**
 * Image viewer data
 */
export interface ImageArtifactData {
  type: "image";
  /** Image URL or base64 */
  src: string;
  /** Alt text */
  alt?: string;
  /** Caption */
  caption?: string;
}

/**
 * Diagram/Topology data for network graphs
 */
export interface DiagramArtifactData {
  type: "diagram";
  /** Network nodes */
  nodes: Array<{
    id: string;
    name: string;
    category?: number | string;
    symbolSize?: number;
    value?: number | string;
    x?: number;
    y?: number;
    fixed?: boolean;
    label?: Record<string, unknown>;
    itemStyle?: Record<string, unknown>;
  }>;
  /** Network links */
  links: Array<{
    source: string;
    target: string;
    value?: number;
    lineStyle?: Record<string, unknown>;
    label?: Record<string, unknown>;
  }>;
  /** Node categories */
  categories?: Array<{
    name: string;
    itemStyle?: Record<string, unknown>;
  }>;
  /** Layout algorithm */
  layout?: "force" | "circular" | "none";
  /** Enable zoom/pan */
  roam?: boolean;
  /** Enable node dragging */
  draggable?: boolean;
}

/**
 * Custom artifact data
 */
export interface CustomArtifactData {
  type: "custom";
  /** Custom component name */
  componentName: string;
  /** Props to pass to the component */
  props: Record<string, unknown>;
}

/**
 * Union type for all artifact data
 */
export type ArtifactData =
  | ChartArtifactData
  | CodeArtifactData
  | TableArtifactData
  | DiagramArtifactData
  | JsonArtifactData
  | MarkdownArtifactData
  | ImageArtifactData
  | CustomArtifactData;

/**
 * Artifact metadata and state
 */
export interface Artifact {
  /** Unique artifact ID */
  id: string;
  /** Display title */
  title: string;
  /** Artifact type */
  type: ArtifactType;
  /** Artifact data */
  data: ArtifactData;
  /** Source card ID that created this artifact */
  sourceCardId?: string;
  /** Source message ID */
  sourceMessageId?: string;
  /** Creation timestamp */
  createdAt: number;
  /** Last updated timestamp */
  updatedAt: number;
  /** Whether the artifact is pinned */
  pinned?: boolean;
}

/**
 * Selection event from chart interaction
 */
export interface ChartSelectionEvent {
  /** Artifact ID */
  artifactId: string;
  /** Selection type */
  type: "point" | "range" | "series" | "zoom";
  /** Selected data */
  data: {
    /** X-axis value(s) */
    x?: unknown;
    /** Y-axis value(s) */
    y?: unknown;
    /** Series name */
    seriesName?: string;
    /** Series index */
    seriesIndex?: number;
    /** Data index */
    dataIndex?: number;
    /** Range selection */
    range?: {
      xMin?: unknown;
      xMax?: unknown;
      yMin?: unknown;
      yMax?: unknown;
    };
    /** Raw ECharts event params */
    params?: unknown;
  };
}

/**
 * Artifact Store State
 */
interface ArtifactState {
  /** All artifacts keyed by ID */
  artifacts: Record<string, Artifact>;

  /** Currently active (displayed) artifact ID */
  activeArtifactId: string | null;

  /** Whether the artifact pane is open */
  isPaneOpen: boolean;

  /** Pane width in pixels */
  paneWidth: number;

  /** Last chart selection event (for bidirectional communication) */
  lastChartSelection: ChartSelectionEvent | null;

  /** History of artifact IDs for navigation */
  history: string[];

  /** Current position in history */
  historyIndex: number;
}

/**
 * Artifact Store Actions
 */
interface ArtifactActions {
  // Artifact CRUD
  /** Add a new artifact */
  addArtifact: (artifact: Omit<Artifact, "id" | "createdAt" | "updatedAt">) => string;

  /** Update an existing artifact */
  updateArtifact: (id: string, updates: Partial<Omit<Artifact, "id" | "createdAt">>) => void;

  /** Remove an artifact */
  removeArtifact: (id: string) => void;

  /** Clear all artifacts */
  clearArtifacts: () => void;

  // Pane controls
  /** Open the artifact pane with a specific artifact */
  openArtifact: (id: string) => void;

  /** Close the artifact pane */
  closePane: () => void;

  /** Toggle pane visibility */
  togglePane: () => void;

  /** Set pane width */
  setPaneWidth: (width: number) => void;

  // Navigation
  /** Go to previous artifact in history */
  goBack: () => void;

  /** Go to next artifact in history */
  goForward: () => void;

  /** Check if can go back */
  canGoBack: () => boolean;

  /** Check if can go forward */
  canGoForward: () => boolean;

  // Chart interaction
  /** Record a chart selection event */
  setChartSelection: (event: ChartSelectionEvent | null) => void;

  /** Clear the last chart selection */
  clearChartSelection: () => void;

  // Utility
  /** Get artifact by ID */
  getArtifact: (id: string) => Artifact | undefined;

  /** Get active artifact */
  getActiveArtifact: () => Artifact | undefined;

  /** Get all artifacts sorted by creation time */
  getAllArtifacts: () => Artifact[];

  /** Pin/unpin an artifact */
  togglePinned: (id: string) => void;
}

type ArtifactStore = ArtifactState & ArtifactActions;

/**
 * Generate a unique artifact ID
 */
const generateId = () => {
  if (typeof crypto !== "undefined" && "randomUUID" in crypto) {
    return `artifact-${crypto.randomUUID()}`;
  }
  return `artifact-${Date.now()}-${Math.random().toString(16).slice(2)}`;
};

/**
 * Artifact Store
 */
export const useArtifactStore = create<ArtifactStore>((set, get) => ({
  // Initial state
  artifacts: {},
  activeArtifactId: null,
  isPaneOpen: false,
  paneWidth: 480,
  lastChartSelection: null,
  history: [],
  historyIndex: -1,

  // Artifact CRUD
  addArtifact: (artifactData) => {
    const id = generateId();
    const now = Date.now();
    const artifact: Artifact = {
      ...artifactData,
      id,
      createdAt: now,
      updatedAt: now,
    };

    set((state) => ({
      artifacts: {
        ...state.artifacts,
        [id]: artifact,
      },
    }));

    return id;
  },

  updateArtifact: (id, updates) => {
    set((state) => {
      const existing = state.artifacts[id];
      if (!existing) return state;

      return {
        artifacts: {
          ...state.artifacts,
          [id]: {
            ...existing,
            ...updates,
            updatedAt: Date.now(),
          },
        },
      };
    });
  },

  removeArtifact: (id) => {
    set((state) => {
      const newArtifacts = { ...state.artifacts };
      delete newArtifacts[id];

      // Update history
      const newHistory = state.history.filter((hId) => hId !== id);
      let newHistoryIndex = state.historyIndex;
      if (state.historyIndex >= newHistory.length) {
        newHistoryIndex = newHistory.length - 1;
      }

      // Close pane if active artifact was removed
      const shouldClose = state.activeArtifactId === id;

      return {
        artifacts: newArtifacts,
        history: newHistory,
        historyIndex: newHistoryIndex,
        activeArtifactId: shouldClose ? null : state.activeArtifactId,
        isPaneOpen: shouldClose ? false : state.isPaneOpen,
      };
    });
  },

  clearArtifacts: () => {
    set({
      artifacts: {},
      activeArtifactId: null,
      isPaneOpen: false,
      history: [],
      historyIndex: -1,
      lastChartSelection: null,
    });
  },

  // Pane controls
  openArtifact: (id) => {
    const artifact = get().artifacts[id];
    if (!artifact) return;

    set((state) => {
      // Add to history if not already at the end or different from current
      let newHistory = [...state.history];
      let newIndex = state.historyIndex;

      if (state.activeArtifactId !== id) {
        // Trim history after current position if we're navigating to a new artifact
        newHistory = newHistory.slice(0, state.historyIndex + 1);
        newHistory.push(id);
        newIndex = newHistory.length - 1;
      }

      return {
        activeArtifactId: id,
        isPaneOpen: true,
        history: newHistory,
        historyIndex: newIndex,
      };
    });
  },

  closePane: () => {
    set({ isPaneOpen: false });
  },

  togglePane: () => {
    set((state) => ({ isPaneOpen: !state.isPaneOpen }));
  },

  setPaneWidth: (width) => {
    set({ paneWidth: Math.max(320, Math.min(800, width)) });
  },

  // Navigation
  goBack: () => {
    const state = get();
    if (state.historyIndex > 0) {
      const newIndex = state.historyIndex - 1;
      const newActiveId = state.history[newIndex];
      set({
        historyIndex: newIndex,
        activeArtifactId: newActiveId,
      });
    }
  },

  goForward: () => {
    const state = get();
    if (state.historyIndex < state.history.length - 1) {
      const newIndex = state.historyIndex + 1;
      const newActiveId = state.history[newIndex];
      set({
        historyIndex: newIndex,
        activeArtifactId: newActiveId,
      });
    }
  },

  canGoBack: () => {
    const state = get();
    return state.historyIndex > 0;
  },

  canGoForward: () => {
    const state = get();
    return state.historyIndex < state.history.length - 1;
  },

  // Chart interaction
  setChartSelection: (event) => {
    set({ lastChartSelection: event });
  },

  clearChartSelection: () => {
    set({ lastChartSelection: null });
  },

  // Utility
  getArtifact: (id) => {
    return get().artifacts[id];
  },

  getActiveArtifact: () => {
    const state = get();
    if (!state.activeArtifactId) return undefined;
    return state.artifacts[state.activeArtifactId];
  },

  getAllArtifacts: () => {
    const artifacts = Object.values(get().artifacts);
    return artifacts.sort((a, b) => b.createdAt - a.createdAt);
  },

  togglePinned: (id) => {
    set((state) => {
      const artifact = state.artifacts[id];
      if (!artifact) return state;

      return {
        artifacts: {
          ...state.artifacts,
          [id]: {
            ...artifact,
            pinned: !artifact.pinned,
            updatedAt: Date.now(),
          },
        },
      };
    });
  },
}));

/**
 * Hook to subscribe to chart selection events
 */
export const useChartSelection = () => {
  return useArtifactStore((state) => ({
    selection: state.lastChartSelection,
    setSelection: state.setChartSelection,
    clearSelection: state.clearChartSelection,
  }));
};

/**
 * Hook to manage artifact pane state
 */
export const useArtifactPane = () => {
  return useArtifactStore((state) => ({
    isOpen: state.isPaneOpen,
    width: state.paneWidth,
    activeArtifact: state.activeArtifactId
      ? state.artifacts[state.activeArtifactId]
      : null,
    open: state.openArtifact,
    close: state.closePane,
    toggle: state.togglePane,
    setWidth: state.setPaneWidth,
    canGoBack: state.canGoBack(),
    canGoForward: state.canGoForward(),
    goBack: state.goBack,
    goForward: state.goForward,
  }));
};

export default useArtifactStore;
