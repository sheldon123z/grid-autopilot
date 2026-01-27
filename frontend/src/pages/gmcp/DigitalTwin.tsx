// ============================================
// Digital Twin Page - 3D Grid Visualization
// ============================================

import React, { useEffect, useCallback, Suspense, useState, Component, type ReactNode } from "react";
import { Canvas } from "@react-three/fiber";
import { useLocale } from "../../hooks/useLocale";

// ============================================
// Canvas Error Boundary Component
// ============================================

interface CanvasErrorBoundaryProps {
  children: ReactNode;
  fallback?: ReactNode;
}

interface CanvasErrorBoundaryState {
  hasError: boolean;
  error: Error | null;
}

class CanvasErrorBoundary extends Component<CanvasErrorBoundaryProps, CanvasErrorBoundaryState> {
  constructor(props: CanvasErrorBoundaryProps) {
    super(props);
    this.state = { hasError: false, error: null };
  }

  static getDerivedStateFromError(error: Error): CanvasErrorBoundaryState {
    return { hasError: true, error };
  }

  componentDidCatch(error: Error, errorInfo: React.ErrorInfo): void {
    console.error("Canvas/WebGL Error:", error, errorInfo);
  }

  render(): ReactNode {
    if (this.state.hasError) {
      if (this.props.fallback) {
        return this.props.fallback;
      }

      return (
        <div className="flex items-center justify-center h-full bg-grid-surface rounded-lg border border-grid-border">
          <div className="text-center p-8 max-w-md">
            <div className="w-16 h-16 mx-auto mb-4 rounded-full bg-red-500/10 flex items-center justify-center">
              <svg className="w-8 h-8 text-red-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
              </svg>
            </div>
            <h3 className="text-lg font-medium text-grid-text mb-2">
              3D Rendering Error
            </h3>
            <p className="text-grid-muted text-sm mb-4">
              The 3D visualization could not be loaded. This may be due to WebGL not being supported or a graphics driver issue.
            </p>
            <p className="text-red-400 text-xs font-mono bg-grid-panel p-2 rounded">
              {this.state.error?.message || "Unknown error"}
            </p>
            <button
              onClick={() => window.location.reload()}
              className="mt-4 px-4 py-2 bg-grid-accent text-white rounded hover:bg-grid-accent/80 transition-colors text-sm"
            >
              Reload Page
            </button>
          </div>
        </div>
      );
    }

    return this.props.children;
  }
}
import {
  OrbitControls,
  Environment,
  Grid,
  PerspectiveCamera,
  Html,
  useProgress,
} from "@react-three/drei";
import {
  Eye,
  Zap,
  ZapOff,
  Tag,
  Grid3X3,
  Play,
  Pause,
  Square,
  SkipBack,
  SkipForward,
  AlertTriangle,
  Activity,
  Thermometer,
  Gauge,
  RotateCcw,
  ChevronDown,
  Wifi,
  WifiOff,
  Clock,
  Info,
  Ruler,
  Building,
} from "lucide-react";
import {
  useDigitalTwinStore,
  selectEquipmentList,
  selectSelectedEquipment,
  selectEquipmentCount,
} from "../../stores/digitalTwinStore";
import {
  useScenarioStore,
  selectPlaybackProgress,
  selectIsPlaying,
  selectTimeFormatted,
} from "../../stores/scenarioStore";
import { STATUS_COLORS } from "../../types/digitalTwin";
import {
  EquipmentModel,
  EquipmentDetailModal,
  ScaleRuler,
  SkyDome,
  GroundPlane,
  PowerLines,
  ControlBuilding,
  Fence,
} from "../../components/3d";

// ============================================
// Loading Fallback Component
// ============================================

function LoadingFallback() {
  const { progress } = useProgress();

  return (
    <Html center>
      <div className="bg-grid-surface p-6 rounded-xl shadow-lg border border-grid-border">
        <div className="w-56 h-2 bg-grid-panel rounded-full overflow-hidden">
          <div
            className="h-full bg-grid-accent transition-all duration-300"
            style={{ width: `${progress}%` }}
          />
        </div>
        <p className="text-grid-muted text-sm mt-3 text-center">
          Loading 3D scene... {progress.toFixed(0)}%
        </p>
      </div>
    </Html>
  );
}

// ============================================
// Scene Component
// ============================================

// ⚠️ PERFORMANCE FIX: Removed module-level preload
// Models are now loaded on-demand by EquipmentModel component
// This prevents memory bloat and improves initial load time

function Scene() {
  const equipment = useDigitalTwinStore(selectEquipmentList);
  const selectedId = useDigitalTwinStore((s) => s.selectedEquipmentId);
  const hoveredId = useDigitalTwinStore((s) => s.hoveredEquipmentId);
  const viewSettings = useDigitalTwinStore((s) => s.viewSettings);
  const selectEquipment = useDigitalTwinStore((s) => s.selectEquipment);
  const setHoveredEquipment = useDigitalTwinStore((s) => s.setHoveredEquipment);
  const cameraPosition = useDigitalTwinStore((s) => s.cameraPosition);
  const cameraTarget = useDigitalTwinStore((s) => s.cameraTarget);
  const powerFlow = useDigitalTwinStore((s) => s.powerFlow);
  const faultZones = useDigitalTwinStore((s) => s.faultZones);

  return (
    <>
      <PerspectiveCamera
        makeDefault
        position={[cameraPosition.x, cameraPosition.y, cameraPosition.z]}
        fov={50}
      />
      <OrbitControls
        target={[cameraTarget.x, cameraTarget.y, cameraTarget.z]}
        enableDamping
        dampingFactor={0.05}
        minDistance={10}
        maxDistance={200}
      />

      {/* Lighting - Enhanced for better visibility */}
      <ambientLight intensity={0.6} />
      <directionalLight position={[50, 50, 50]} intensity={1.0} castShadow />
      <directionalLight position={[-50, 50, -50]} intensity={0.5} />
      <hemisphereLight args={["#87ceeb", "#333333", 0.3]} />

      {/* Environment - Enhanced with Phase 2 elements */}
      {viewSettings.showEnvironment ? (
        <>
          <SkyDome sunPosition={[100, 20, 100]} />
          <GroundPlane size={250} />
          <ControlBuilding position={[-70, 0, -55]} scale={1} />
          <Fence bounds={{ minX: -55, maxX: 55, minZ: -65, maxZ: 100 }} height={3} />
          <PowerLines />
        </>
      ) : (
        <Environment preset="city" background={false} />
      )}

      {/* Scale Ruler - Phase 2 */}
      {viewSettings.showScaleRuler && (
        <ScaleRuler position={[-40, 0.1, -40]} length={20} unit="m" divisions={4} />
      )}

      {/* Ground Grid */}
      {viewSettings.showGrid && (
        <Grid
          position={[0, -0.01, 0]}
          args={[100, 100]}
          cellSize={5}
          cellThickness={0.5}
          cellColor="#2a2a3e"
          sectionSize={20}
          sectionThickness={1}
          sectionColor="#3a3a4e"
          fadeDistance={200}
          fadeStrength={1}
          followCamera={false}
        />
      )}

      {/* Power Flow Lines */}
      {viewSettings.showPowerFlow && powerFlow.map((flow, index) => {
        const fromEquip = equipment.find((e) => e.id === flow.fromEquipment);
        const toEquip = equipment.find((e) => e.id === flow.toEquipment);
        if (!fromEquip || !toEquip) return null;

        const color = flow.status === "critical" ? "#ef4444" :
                      flow.status === "overload" ? "#f59e0b" : "#22c55e";

        return (
          <group key={`flow-${index}`}>
            <line>
              <bufferGeometry>
                <bufferAttribute
                  attach="attributes-position"
                  count={2}
                  array={new Float32Array([
                    fromEquip.position.x, fromEquip.position.y + 2, fromEquip.position.z,
                    toEquip.position.x, toEquip.position.y + 2, toEquip.position.z,
                  ])}
                  itemSize={3}
                />
              </bufferGeometry>
              <lineBasicMaterial color={color} linewidth={2} />
            </line>
          </group>
        );
      })}

      {/* Fault Zone Indicators */}
      {viewSettings.showFaultZones && faultZones.map((equipmentId) => {
        const faultEquip = equipment.find((e) => e.id === equipmentId);
        if (!faultEquip) return null;

        return (
          <group key={`fault-${equipmentId}`} position={[faultEquip.position.x, faultEquip.position.y + 5, faultEquip.position.z]}>
            <mesh>
              <sphereGeometry args={[3, 16, 16]} />
              <meshBasicMaterial color="#ef4444" transparent opacity={0.3} />
            </mesh>
            <mesh>
              <sphereGeometry args={[3.2, 16, 16]} />
              <meshBasicMaterial color="#ef4444" wireframe />
            </mesh>
          </group>
        );
      })}

      {/* Equipment - Using real 3D models */}
      {equipment.map((eq) => (
        <EquipmentModel
          key={eq.id}
          equipment={eq}
          isSelected={eq.id === selectedId}
          isHovered={eq.id === hoveredId}
          colorMode={viewSettings.colorMode}
          showLabels={viewSettings.showLabels}
          onSelect={() => selectEquipment(eq.id)}
          onHover={(h) => setHoveredEquipment(h ? eq.id : null)}
        />
      ))}

      {/* Click on empty space to deselect */}
      <mesh
        position={[0, -0.5, 0]}
        rotation={[-Math.PI / 2, 0, 0]}
        onClick={() => selectEquipment(null)}
      >
        <planeGeometry args={[1000, 1000]} />
        <meshBasicMaterial visible={false} />
      </mesh>
    </>
  );
}

// ============================================
// Control Panel Components
// ============================================

function ViewControls() {
  const { t } = useLocale();
  const viewSettings = useDigitalTwinStore((s) => s.viewSettings);
  const toggleLayer = useDigitalTwinStore((s) => s.toggleLayer);
  const setColorMode = useDigitalTwinStore((s) => s.setColorMode);
  const setCameraPreset = useDigitalTwinStore((s) => s.setCameraPreset);
  const resetCamera = useDigitalTwinStore((s) => s.resetCamera);

  const colorModes = [
    { id: "status", label: t("digitalTwin.normal"), labelKey: "status", icon: AlertTriangle },
    { id: "voltage", label: t("digitalTwin.voltage"), labelKey: "voltage", icon: Zap },
    { id: "loading", label: t("digitalTwin.power"), labelKey: "loading", icon: Gauge },
    { id: "temperature", label: t("digitalTwin.temperature"), labelKey: "temperature", icon: Thermometer },
  ] as const;

  return (
    <div className="bg-grid-surface rounded-lg border border-grid-border p-4">
      <h3 className="font-medium text-grid-text mb-3 flex items-center gap-2">
        <Eye className="w-4 h-4" />
        {t("digitalTwin.layer")}
      </h3>

      {/* Layer Toggles */}
      <div className="space-y-2 mb-4">
        <ToggleButton
          active={viewSettings.showGrid}
          onClick={() => toggleLayer("showGrid")}
          icon={Grid3X3}
          label={t("digitalTwin.showGrid")}
        />
        <ToggleButton
          active={viewSettings.showLabels}
          onClick={() => toggleLayer("showLabels")}
          icon={Tag}
          label={t("digitalTwin.showLabels")}
        />
        <ToggleButton
          active={viewSettings.showPowerFlow}
          onClick={() => toggleLayer("showPowerFlow")}
          icon={viewSettings.showPowerFlow ? Zap : ZapOff}
          label={t("digitalTwin.power")}
        />
        <ToggleButton
          active={viewSettings.showFaultZones}
          onClick={() => toggleLayer("showFaultZones")}
          icon={AlertTriangle}
          label={t("digitalTwin.fault")}
        />
        <ToggleButton
          active={viewSettings.showScaleRuler}
          onClick={() => toggleLayer("showScaleRuler")}
          icon={Ruler}
          label="Scale Ruler"
        />
        <ToggleButton
          active={viewSettings.showEnvironment}
          onClick={() => toggleLayer("showEnvironment")}
          icon={Building}
          label="Environment"
        />
      </div>

      {/* Color Mode */}
      <div className="mb-4">
        <label className="text-xs text-grid-muted mb-2 block">{t("digitalTwin.layer")}</label>
        <div className="grid grid-cols-2 gap-2">
          {colorModes.map((mode) => (
            <button
              key={mode.id}
              onClick={() => setColorMode(mode.id)}
              className={`flex items-center gap-1.5 px-2 py-1.5 rounded text-xs transition-colors ${
                viewSettings.colorMode === mode.id
                  ? "bg-grid-accent text-white"
                  : "bg-grid-panel text-grid-muted hover:text-grid-text"
              }`}
            >
              <mode.icon className="w-3 h-3" />
              {mode.label}
            </button>
          ))}
        </div>
      </div>

      {/* Camera Presets */}
      <div>
        <label className="text-xs text-grid-muted mb-2 block">{t("digitalTwin.view3D")}</label>
        <div className="flex gap-2">
          <button
            onClick={() => setCameraPreset("overview")}
            className={`flex-1 px-2 py-1.5 rounded text-xs transition-colors ${
              viewSettings.cameraPreset === "overview"
                ? "bg-grid-accent text-white"
                : "bg-grid-panel text-grid-muted hover:text-grid-text"
            }`}
          >
            {t("digitalTwin.view3D")}
          </button>
          <button
            onClick={resetCamera}
            className="p-1.5 rounded bg-grid-panel text-grid-muted hover:text-grid-text transition-colors"
            title={t("digitalTwin.resetView")}
          >
            <RotateCcw className="w-4 h-4" />
          </button>
        </div>
      </div>
    </div>
  );
}

function ToggleButton({
  active,
  onClick,
  icon: Icon,
  label,
}: {
  active: boolean;
  onClick: () => void;
  icon: React.ComponentType<{ className?: string }>;
  label: string;
}) {
  const handleClick = useCallback(
    (e: React.MouseEvent) => {
      e.preventDefault();
      e.stopPropagation();
      onClick();
    },
    [onClick]
  );

  return (
    <button
      type="button"
      onClick={handleClick}
      className={`flex items-center gap-2 w-full px-3 py-2 rounded text-sm transition-colors cursor-pointer ${
        active
          ? "bg-grid-accent/20 text-grid-accent border border-grid-accent/30"
          : "bg-grid-panel text-grid-muted hover:text-grid-text hover:bg-grid-panel/70 border border-transparent"
      }`}
    >
      <Icon className="w-4 h-4" />
      <span className="flex-1 text-left">{label}</span>
      <span
        className={`w-2 h-2 rounded-full ${active ? "bg-grid-accent" : "bg-grid-muted/30"}`}
      />
    </button>
  );
}

function EquipmentInfoPanel() {
  const { t } = useLocale();
  const selectedEquipment = useDigitalTwinStore(selectSelectedEquipment);
  const selectEquipment = useDigitalTwinStore((s) => s.selectEquipment);

  if (!selectedEquipment) {
    return (
      <div className="bg-grid-surface rounded-lg border border-grid-border p-4">
        <h3 className="font-medium text-grid-text mb-3 flex items-center gap-2">
          <Info className="w-4 h-4" />
          {t("digitalTwin.equipmentDetails")}
        </h3>
        <p className="text-grid-muted text-sm">
          {t("digitalTwin.select")}
        </p>
      </div>
    );
  }

  const measurements = selectedEquipment.measurements;

  return (
    <div className="bg-grid-surface rounded-lg border border-grid-border p-4">
      <div className="flex items-start justify-between mb-3">
        <h3 className="font-medium text-grid-text flex items-center gap-2">
          <Info className="w-4 h-4" />
          {selectedEquipment.name}
        </h3>
        <button
          onClick={() => selectEquipment(null)}
          className="text-grid-muted hover:text-grid-text"
        >
          &times;
        </button>
      </div>

      <div className="space-y-3 text-sm">
        {/* Status */}
        <div className="flex items-center justify-between">
          <span className="text-grid-muted">{t("digitalTwin.equipmentStatus")}</span>
          <span
            className="px-2 py-0.5 rounded text-xs"
            style={{
              backgroundColor: `${STATUS_COLORS[selectedEquipment.status]}20`,
              color: STATUS_COLORS[selectedEquipment.status],
            }}
          >
            {t(`digitalTwin.${selectedEquipment.status}`)}
          </span>
        </div>

        {/* Type */}
        <div className="flex items-center justify-between">
          <span className="text-grid-muted">{t("digitalTwin.equipment")}</span>
          <span className="text-grid-text capitalize">{selectedEquipment.type}</span>
        </div>

        {/* Voltage Level */}
        <div className="flex items-center justify-between">
          <span className="text-grid-muted">{t("digitalTwin.voltage")}</span>
          <span className="text-grid-text">{selectedEquipment.voltageLevel}</span>
        </div>

        {/* Measurements */}
        {measurements.voltage !== undefined && (
          <div className="flex items-center justify-between">
            <span className="text-grid-muted">{t("digitalTwin.voltage")}</span>
            <span className="text-grid-text">{measurements.voltage.toFixed(1)} kV</span>
          </div>
        )}
        {measurements.current !== undefined && (
          <div className="flex items-center justify-between">
            <span className="text-grid-muted">{t("digitalTwin.current")}</span>
            <span className="text-grid-text">{measurements.current.toFixed(1)} A</span>
          </div>
        )}
        {measurements.activePower !== undefined && (
          <div className="flex items-center justify-between">
            <span className="text-grid-muted">{t("digitalTwin.power")}</span>
            <span className="text-grid-text">{measurements.activePower.toFixed(1)} MW</span>
          </div>
        )}
        {measurements.temperature !== undefined && (
          <div className="flex items-center justify-between">
            <span className="text-grid-muted">{t("digitalTwin.temperature")}</span>
            <span className="text-grid-text">{measurements.temperature.toFixed(1)} °C</span>
          </div>
        )}
        {measurements.loadingPercent !== undefined && (
          <div className="flex items-center justify-between">
            <span className="text-grid-muted">{t("digitalTwin.power")}</span>
            <span className="text-grid-text">{measurements.loadingPercent.toFixed(1)}%</span>
          </div>
        )}

        {/* Alarms */}
        {selectedEquipment.alarms && selectedEquipment.alarms.length > 0 && (
          <div className="mt-3 pt-3 border-t border-grid-border">
            <span className="text-grid-muted text-xs block mb-2">{t("faultDiagnosis.alarmList")}</span>
            <div className="space-y-1">
              {selectedEquipment.alarms.map((alarm, i) => (
                <div key={i} className="text-xs text-amber-500 flex items-center gap-1">
                  <AlertTriangle className="w-3 h-3" />
                  {typeof alarm === "string" ? alarm : alarm.message}
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

function ScenarioControls() {
  const { t } = useLocale();
  const scenarios = useScenarioStore((s) => s.scenarios);
  const selectedScenarioId = useScenarioStore((s) => s.selectedScenarioId);
  const playback = useScenarioStore((s) => s.playback);
  const loadScenarios = useScenarioStore((s) => s.loadScenarios);
  const selectScenario = useScenarioStore((s) => s.selectScenario);
  const play = useScenarioStore((s) => s.play);
  const pause = useScenarioStore((s) => s.pause);
  const stop = useScenarioStore((s) => s.stop);
  const seek = useScenarioStore((s) => s.seek);
  const setSpeed = useScenarioStore((s) => s.setSpeed);
  const stepForward = useScenarioStore((s) => s.stepForward);
  const stepBackward = useScenarioStore((s) => s.stepBackward);

  const progress = useScenarioStore(selectPlaybackProgress);
  const isPlaying = useScenarioStore(selectIsPlaying);

  useEffect(() => {
    loadScenarios();
  }, [loadScenarios]);

  const [showScenarioDropdown, setShowScenarioDropdown] = useState(false);
  const selectedScenario = scenarios.find((s) => s.id === selectedScenarioId);

  return (
    <div className="bg-grid-surface rounded-lg border border-grid-border p-4">
      <h3 className="font-medium text-grid-text mb-3 flex items-center gap-2">
        <Activity className="w-4 h-4" />
        {t("digitalTwin.scenario")}
      </h3>

      {/* Scenario Selector */}
      <div className="relative mb-4">
        <button
          onClick={() => setShowScenarioDropdown(!showScenarioDropdown)}
          className="w-full flex items-center justify-between px-3 py-2 rounded bg-grid-panel text-sm text-grid-text hover:bg-grid-panel/70 transition-colors"
        >
          <span>{selectedScenario?.name || t("digitalTwin.loadScenario")}</span>
          <ChevronDown className="w-4 h-4" />
        </button>

        {showScenarioDropdown && (
          <div className="absolute top-full left-0 right-0 mt-1 bg-grid-surface rounded border border-grid-border shadow-lg z-10 max-h-48 overflow-y-auto">
            {scenarios.map((scenario) => (
              <button
                key={scenario.id}
                onClick={() => {
                  selectScenario(scenario.id);
                  setShowScenarioDropdown(false);
                }}
                className={`w-full text-left px-3 py-2 text-sm hover:bg-grid-panel transition-colors ${
                  scenario.id === selectedScenarioId ? "bg-grid-panel" : ""
                }`}
              >
                <div className="text-grid-text">{scenario.name}</div>
                <div className="text-grid-muted text-xs">{scenario.description}</div>
              </button>
            ))}
          </div>
        )}
      </div>

      {/* Playback Controls */}
      {selectedScenario && (
        <>
          {/* Timeline */}
          <div className="mb-4">
            <div className="flex items-center justify-between text-xs text-grid-muted mb-1">
              <span>{selectTimeFormatted(playback.currentTime)}</span>
              <span>{selectTimeFormatted(playback.duration)}</span>
            </div>
            <div
              className="h-2 bg-grid-panel rounded-full overflow-hidden cursor-pointer"
              onClick={(e) => {
                const rect = e.currentTarget.getBoundingClientRect();
                const percent = (e.clientX - rect.left) / rect.width;
                seek(percent * playback.duration);
              }}
            >
              <div
                className="h-full bg-grid-accent transition-all duration-100"
                style={{ width: `${progress}%` }}
              />
            </div>
          </div>

          {/* Control Buttons */}
          <div className="flex items-center justify-center gap-2 mb-4">
            <button
              onClick={stepBackward}
              className="p-2 rounded bg-grid-panel text-grid-muted hover:text-grid-text transition-colors"
              title="Previous Event"
            >
              <SkipBack className="w-4 h-4" />
            </button>

            {isPlaying ? (
              <button
                onClick={pause}
                className="p-3 rounded-full bg-grid-accent text-white hover:bg-grid-accent/80 transition-colors"
                title="Pause"
              >
                <Pause className="w-5 h-5" />
              </button>
            ) : (
              <button
                onClick={play}
                className="p-3 rounded-full bg-grid-accent text-white hover:bg-grid-accent/80 transition-colors"
                title="Play"
              >
                <Play className="w-5 h-5" />
              </button>
            )}

            <button
              onClick={stop}
              className="p-2 rounded bg-grid-panel text-grid-muted hover:text-grid-text transition-colors"
              title="Stop"
            >
              <Square className="w-4 h-4" />
            </button>

            <button
              onClick={stepForward}
              className="p-2 rounded bg-grid-panel text-grid-muted hover:text-grid-text transition-colors"
              title="Next Event"
            >
              <SkipForward className="w-4 h-4" />
            </button>
          </div>

          {/* Speed Control */}
          <div className="flex items-center gap-2 justify-center">
            <span className="text-xs text-grid-muted">Speed:</span>
            {([0.5, 1, 2, 4] as const).map((speed) => (
              <button
                key={speed}
                onClick={() => setSpeed(speed)}
                className={`px-2 py-1 rounded text-xs transition-colors ${
                  playback.speed === speed
                    ? "bg-grid-accent text-white"
                    : "bg-grid-panel text-grid-muted hover:text-grid-text"
                }`}
              >
                {speed}x
              </button>
            ))}
          </div>
        </>
      )}
    </div>
  );
}

function SystemStatus() {
  const { t } = useLocale();
  const wsConnected = useDigitalTwinStore((s) => s.wsConnected);
  const lastUpdateTime = useDigitalTwinStore((s) => s.lastUpdateTime);
  const equipmentCount = useDigitalTwinStore(selectEquipmentCount);

  return (
    <div className="bg-grid-surface rounded-lg border border-grid-border p-4">
      <h3 className="font-medium text-grid-text mb-3 flex items-center gap-2">
        <Activity className="w-4 h-4" />
        {t("digitalTwin.equipmentStatus")}
      </h3>

      <div className="space-y-3 text-sm">
        {/* Connection Status */}
        <div className="flex items-center justify-between">
          <span className="text-grid-muted flex items-center gap-2">
            {wsConnected ? (
              <Wifi className="w-4 h-4 text-green-500" />
            ) : (
              <WifiOff className="w-4 h-4 text-red-500" />
            )}
            {t("common.status")}
          </span>
          <span className={wsConnected ? "text-green-500" : "text-red-500"}>
            {wsConnected ? t("digitalTwin.normal") : t("digitalTwin.offline")}
          </span>
        </div>

        {/* Last Update */}
        {lastUpdateTime && (
          <div className="flex items-center justify-between">
            <span className="text-grid-muted flex items-center gap-2">
              <Clock className="w-4 h-4" />
              {t("digitalTwin.realtime")}
            </span>
            <span className="text-grid-text text-xs">
              {new Date(lastUpdateTime).toLocaleTimeString()}
            </span>
          </div>
        )}

        {/* Equipment Summary */}
        <div className="pt-3 border-t border-grid-border">
          <span className="text-xs text-grid-muted block mb-2">{t("digitalTwin.equipmentList")}</span>
          <div className="grid grid-cols-2 gap-2">
            <div className="bg-grid-panel rounded p-2 text-center">
              <div className="text-lg font-bold text-grid-text">{equipmentCount.total}</div>
              <div className="text-xs text-grid-muted">{t("common.all")}</div>
            </div>
            <div className="bg-grid-panel rounded p-2 text-center">
              <div className="text-lg font-bold text-green-500">{equipmentCount.normal}</div>
              <div className="text-xs text-grid-muted">{t("digitalTwin.normal")}</div>
            </div>
            <div className="bg-grid-panel rounded p-2 text-center">
              <div className="text-lg font-bold text-amber-500">{equipmentCount.warning}</div>
              <div className="text-xs text-grid-muted">{t("digitalTwin.warning")}</div>
            </div>
            <div className="bg-grid-panel rounded p-2 text-center">
              <div className="text-lg font-bold text-red-500">{equipmentCount.fault}</div>
              <div className="text-xs text-grid-muted">{t("digitalTwin.fault")}</div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

// ============================================
// Main Page Component
// ============================================

export function DigitalTwin() {
  const initializeScene = useDigitalTwinStore((s) => s.initializeScene);
  const isLoading = useDigitalTwinStore((s) => s.isLoading);
  const isInitialized = useDigitalTwinStore((s) => s.isInitialized);
  const error = useDigitalTwinStore((s) => s.error);
  const loadingProgress = useDigitalTwinStore((s) => s.loadingProgress);
  const selectedEquipment = useDigitalTwinStore(selectSelectedEquipment);
  const focusOnEquipment = useDigitalTwinStore((s) => s.focusOnEquipment);

  // Modal state - show when equipment is selected
  const [showDetailModal, setShowDetailModal] = useState(false);

  // Open modal when equipment is selected
  useEffect(() => {
    if (selectedEquipment) {
      setShowDetailModal(true);
    }
  }, [selectedEquipment]);

  const handleCloseModal = useCallback(() => {
    setShowDetailModal(false);
    // Don't deselect equipment so it remains highlighted in 3D view
  }, []);

  const handleLocateEquipment = useCallback(() => {
    if (selectedEquipment) {
      focusOnEquipment(selectedEquipment.id);
      setShowDetailModal(false);
    }
  }, [selectedEquipment, focusOnEquipment]);

  useEffect(() => {
    initializeScene();

    // Cleanup function to release resources when component unmounts
    return () => {
      // Clear three.js cache to free memory
      // This is important to prevent memory leaks from 3D models
      try {
        // useGLTF cache clearing will be handled by drei internally
        console.log("[DigitalTwin] Component unmounted, resources will be garbage collected");
      } catch (e) {
        console.warn("[DigitalTwin] Cleanup warning:", e);
      }
    };
  }, [initializeScene]);

  if (error) {
    return (
      <div className="flex items-center justify-center h-[60vh]">
        <div className="bg-red-500/10 border border-red-500/30 rounded-lg p-6 max-w-md">
          <h3 className="text-red-500 font-medium mb-2 flex items-center gap-2">
            <AlertTriangle className="w-5 h-5" />
            Error Loading Digital Twin
          </h3>
          <p className="text-grid-muted text-sm">{error}</p>
        </div>
      </div>
    );
  }

  if (!isInitialized && isLoading) {
    return (
      <div className="flex items-center justify-center h-[60vh]">
        <div className="text-center">
          <div className="w-64 h-2 bg-grid-panel rounded-full overflow-hidden mb-4">
            <div
              className="h-full bg-grid-accent transition-all duration-300"
              style={{ width: `${loadingProgress}%` }}
            />
          </div>
          <p className="text-grid-muted">Loading Digital Twin...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="h-[calc(100vh-8rem)] flex gap-4">
      {/* Left Sidebar */}
      <div className="w-72 flex-shrink-0 space-y-4 overflow-y-auto">
        <ViewControls />
        <EquipmentInfoPanel />
      </div>

      {/* Main 3D Canvas */}
      <div className="flex-1 bg-grid-surface rounded-lg border border-grid-border overflow-hidden">
        <CanvasErrorBoundary>
          <Canvas
            shadows
            gl={{
              antialias: true,
              alpha: false,
              precision: "highp",
              powerPreference: "high-performance",
            }}
            dpr={[1, 2]}
            style={{ background: "#1a1a2e" }}
          >
            <Suspense fallback={<LoadingFallback />}>
              <Scene />
            </Suspense>
          </Canvas>
        </CanvasErrorBoundary>
      </div>

      {/* Right Sidebar */}
      <div className="w-72 flex-shrink-0 space-y-4 overflow-y-auto">
        <SystemStatus />
        <ScenarioControls />
      </div>

      {/* Equipment Detail Modal */}
      {selectedEquipment && (
        <EquipmentDetailModal
          equipment={selectedEquipment}
          isOpen={showDetailModal}
          onClose={handleCloseModal}
          onLocate={handleLocateEquipment}
        />
      )}
    </div>
  );
}
