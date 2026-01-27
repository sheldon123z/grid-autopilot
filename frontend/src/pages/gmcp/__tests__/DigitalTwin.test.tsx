import { vi, describe, it, expect } from "vitest";

vi.mock("@react-three/fiber", () => ({
  Canvas: () => null,
  useFrame: vi.fn(),
  useThree: () => ({}),
}));

vi.mock("@react-three/drei", () => {
  const useGLTF = Object.assign(() => ({}), { preload: () => {} });
  return {
    OrbitControls: () => null,
    Environment: () => null,
    Grid: () => null,
    PerspectiveCamera: () => null,
    Html: () => null,
    useProgress: () => ({ progress: 100 }),
    useGLTF,
  };
});

vi.mock("framer-motion", () => ({
  motion: { div: "div" },
  AnimatePresence: ({ children }: { children: React.ReactNode }) => children,
}));

vi.mock("../../hooks/useLocale", () => ({
  useLocale: () => ({ t: (k: string) => k, language: "en" }),
}));

vi.mock("../../stores/digitalTwinStore", () => ({
  useDigitalTwinStore: () => ({
    equipment: [],
    selectedEquipmentId: null,
    viewSettings: { showGrid: true, showLabels: true, colorMode: "status", cameraPreset: "overview" },
    selectEquipment: vi.fn(),
    toggleLayer: vi.fn(),
    setColorMode: vi.fn(),
    setCameraPreset: vi.fn(),
    resetCamera: vi.fn(),
  }),
  selectEquipmentList: () => [],
  selectSelectedEquipment: () => null,
  selectEquipmentCount: () => ({ total: 0 }),
}));

vi.mock("../../stores/scenarioStore", () => ({
  useScenarioStore: () => ({ isPlaying: false }),
  selectPlaybackProgress: () => 0,
  selectIsPlaying: () => false,
  selectTimeFormatted: () => "00:00",
}));

vi.mock("../../types/digitalTwin", () => ({ STATUS_COLORS: {} }));

vi.mock("../../components/3d", () => ({
  EquipmentModel: () => null,
  EquipmentDetailModal: () => null,
  getAllModelPaths: () => [],
  preloadModels: vi.fn(),
  ScaleRuler: () => null,
  SkyDome: () => null,
  GroundPlane: () => null,
  PowerLines: () => null,
  ControlBuilding: () => null,
  Fence: () => null,
}));

describe("DigitalTwin", () => {
  it("module can be imported without errors", async () => {
    const module = await import("../DigitalTwin");
    expect(module.DigitalTwin).toBeDefined();
  });
});
