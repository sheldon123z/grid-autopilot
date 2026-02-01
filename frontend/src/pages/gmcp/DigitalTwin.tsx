// ============================================
// Digital Twin Page - 3D Grid Visualization
// Sci-Fi HUD Control Room Interface v3.0
// GMCP Platform Color: #00ffd0 (Cyan-Green)
// ============================================

import React, { useEffect, useCallback, Suspense, useState, Component, type ReactNode, useRef } from "react";
import { Canvas } from "@react-three/fiber";
import { motion, AnimatePresence } from "framer-motion";
import { useLocale } from "../../hooks/useLocale";
import { useMobile } from "../../hooks/useMobile";
import { AnimatedGrid, EnergyParticles, ScanLine } from "../../components/effects";
import {
  HUDPanel,
  ToggleSwitch,
  ControlButton,
  MeasurementRow,
  AnimatedNumber,
  HUDDivider,
  SectionLabel,
  ModeButtonGroup,
  HUDDropdown,
  slideInLeft,
  slideInRight,
  fadeInScale,
} from "../../components/ui/HUDComponents";
import { containerVariants } from "../../components/ui/AnimatedMetrics";

import {
  OrbitControls,
  Environment,
  Grid,
  PerspectiveCamera,
  Html,
  useProgress,
} from "@react-three/drei";
import {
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
  Wifi,
  WifiOff,
  Clock,
  Info,
  Ruler,
  Building,
  Camera,
  Maximize,
  X,
  Layers,
  Box,
  Monitor,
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
// Animation Variants
// ============================================

const glowPulse = {
  initial: { boxShadow: "0 0 10px rgba(0, 255, 208, 0.2)" },
  animate: {
    boxShadow: [
      "0 0 10px rgba(0, 255, 208, 0.2)",
      "0 0 20px rgba(0, 255, 208, 0.4)",
      "0 0 10px rgba(0, 255, 208, 0.2)",
    ],
    transition: { duration: 2, repeat: Infinity, ease: "easeInOut" },
  },
};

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
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          className="flex items-center justify-center h-full rounded-2xl border border-grid-danger/30 overflow-hidden"
          style={{
            background: "linear-gradient(145deg, rgba(20, 28, 44, 0.95), rgba(10, 14, 24, 0.9))",
          }}
        >
          <div className="text-center p-8 max-w-md">
            <motion.div
              initial={{ scale: 0 }}
              animate={{ scale: 1 }}
              transition={{ type: "spring", delay: 0.2 }}
              className="w-16 h-16 mx-auto mb-4 rounded-full flex items-center justify-center"
              style={{
                background: "rgba(255, 55, 90, 0.1)",
                border: "1px solid rgba(255, 55, 90, 0.3)",
                boxShadow: "0 0 30px rgba(255, 55, 90, 0.2)",
              }}
            >
              <svg className="w-8 h-8 text-grid-danger" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
              </svg>
            </motion.div>
            <h3 className="text-lg font-display font-medium text-grid-text mb-2">
              3D Rendering Error
            </h3>
            <p className="text-grid-muted text-sm mb-4 font-body">
              The 3D visualization could not be loaded. This may be due to WebGL not being supported or a graphics driver issue.
            </p>
            <p className="text-grid-danger text-xs font-mono bg-grid-panel/50 p-3 rounded-lg border border-grid-danger/20">
              {this.state.error?.message || "Unknown error"}
            </p>
            <motion.button
              whileHover={{ scale: 1.05, boxShadow: "0 0 25px rgba(0, 255, 208, 0.3)" }}
              whileTap={{ scale: 0.98 }}
              onClick={() => window.location.reload()}
              className="mt-4 px-5 py-2.5 rounded-xl text-sm font-semibold transition-all"
              style={{
                background: "linear-gradient(145deg, rgba(0, 255, 208, 0.9), rgba(0, 200, 170, 0.9))",
                color: "rgb(5, 8, 15)",
                border: "1px solid rgba(0, 255, 208, 0.5)",
              }}
            >
              Reload Page
            </motion.button>
          </div>
        </motion.div>
      );
    }

    return this.props.children;
  }
}

// ============================================
// Loading Fallback Component
// ============================================

function LoadingFallback() {
  const { progress } = useProgress();

  return (
    <Html center>
      <motion.div
        initial={{ opacity: 0, scale: 0.9 }}
        animate={{ opacity: 1, scale: 1 }}
        className="p-6 rounded-xl"
        style={{
          background: "linear-gradient(150deg, rgba(14, 20, 32, 0.98), rgba(10, 14, 24, 0.95))",
          border: "1px solid rgba(0, 255, 208, 0.2)",
          backdropFilter: "blur(16px)",
          boxShadow: "0 10px 40px rgba(0, 0, 0, 0.4), 0 0 60px rgba(0, 255, 208, 0.1)",
        }}
      >
        <div className="w-56 h-2 rounded-full overflow-hidden"
          style={{ background: "rgba(32, 45, 68, 0.6)" }}
        >
          <motion.div
            className="h-full rounded-full"
            style={{
              width: `${progress}%`,
              background: "linear-gradient(90deg, rgba(0, 255, 208, 0.7), rgb(0, 255, 208))",
              boxShadow: "0 0 15px rgba(0, 255, 208, 0.5)",
            }}
            initial={{ width: 0 }}
            animate={{ width: `${progress}%` }}
            transition={{ duration: 0.3 }}
          />
        </div>
        <p className="text-grid-muted text-sm mt-3 text-center font-body">
          Loading 3D scene... <span className="font-mono text-grid-gmcp">{progress.toFixed(0)}%</span>
        </p>
      </motion.div>
    </Html>
  );
}

// ============================================
// Scene Component
// ============================================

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

      {/* Lighting */}
      <ambientLight intensity={0.6} />
      <directionalLight position={[50, 50, 50]} intensity={1.0} castShadow />
      <directionalLight position={[-50, 50, -50]} intensity={0.5} />
      <hemisphereLight args={["#87ceeb", "#333333", 0.3]} />

      {/* Environment */}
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

      {/* Scale Ruler */}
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

      {/* Equipment */}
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
// View Controls Panel
// ============================================

function ViewControls() {
  const { t } = useLocale();
  const viewSettings = useDigitalTwinStore((s) => s.viewSettings);
  const toggleLayer = useDigitalTwinStore((s) => s.toggleLayer);
  const setColorMode = useDigitalTwinStore((s) => s.setColorMode);
  const setCameraPreset = useDigitalTwinStore((s) => s.setCameraPreset);
  const resetCamera = useDigitalTwinStore((s) => s.resetCamera);

  const colorModes = [
    { id: "status" as const, label: t("digitalTwin.normal"), icon: AlertTriangle },
    { id: "voltage" as const, label: t("digitalTwin.voltage"), icon: Zap },
    { id: "loading" as const, label: t("digitalTwin.power"), icon: Gauge },
    { id: "temperature" as const, label: t("digitalTwin.temperature"), icon: Thermometer },
  ];

  return (
    <HUDPanel title={t("digitalTwin.layer")} icon={Layers} theme="gmcp">
      {/* Layer Toggles */}
      <div className="space-y-2 mb-4">
        <ToggleSwitch
          active={viewSettings.showGrid}
          onChange={() => toggleLayer("showGrid")}
          icon={Grid3X3}
          label={t("digitalTwin.showGrid")}
          theme="gmcp"
        />
        <ToggleSwitch
          active={viewSettings.showLabels}
          onChange={() => toggleLayer("showLabels")}
          icon={Tag}
          label={t("digitalTwin.showLabels")}
          theme="gmcp"
        />
        <ToggleSwitch
          active={viewSettings.showPowerFlow}
          onChange={() => toggleLayer("showPowerFlow")}
          icon={viewSettings.showPowerFlow ? Zap : ZapOff}
          label={t("digitalTwin.power")}
          theme="gmcp"
        />
        <ToggleSwitch
          active={viewSettings.showFaultZones}
          onChange={() => toggleLayer("showFaultZones")}
          icon={AlertTriangle}
          label={t("digitalTwin.fault")}
          theme="gmcp"
        />
        <ToggleSwitch
          active={viewSettings.showScaleRuler}
          onChange={() => toggleLayer("showScaleRuler")}
          icon={Ruler}
          label="Scale Ruler"
          theme="gmcp"
        />
        <ToggleSwitch
          active={viewSettings.showEnvironment}
          onChange={() => toggleLayer("showEnvironment")}
          icon={Building}
          label="Environment"
          theme="gmcp"
        />
      </div>

      <HUDDivider theme="gmcp" />

      {/* Color Mode */}
      <div className="mb-4">
        <SectionLabel>{t("digitalTwin.layer")}</SectionLabel>
        <ModeButtonGroup
          options={colorModes}
          value={viewSettings.colorMode}
          onChange={setColorMode}
          theme="gmcp"
          columns={2}
        />
      </div>

      {/* Camera Presets */}
      <div>
        <SectionLabel>{t("digitalTwin.view3D")}</SectionLabel>
        <div className="flex gap-2">
          <ControlButton
            onClick={() => setCameraPreset("overview")}
            icon={Box}
            label={t("digitalTwin.view3D")}
            active={viewSettings.cameraPreset === "overview"}
            theme="gmcp"
            className="flex-1"
          />
          <ControlButton
            onClick={resetCamera}
            icon={RotateCcw}
            theme="gmcp"
          />
        </div>
      </div>
    </HUDPanel>
  );
}

// ============================================
// Equipment Info Panel
// ============================================

function EquipmentInfoPanel() {
  const { t } = useLocale();
  const selectedEquipment = useDigitalTwinStore(selectSelectedEquipment);
  const selectEquipment = useDigitalTwinStore((s) => s.selectEquipment);

  if (!selectedEquipment) {
    return (
      <HUDPanel title={t("digitalTwin.equipmentDetails")} icon={Info} theme="gmcp">
        <motion.div
          className="flex flex-col items-center justify-center py-6 text-center"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
        >
          <motion.div
            className="w-12 h-12 rounded-xl flex items-center justify-center mb-3"
            style={{
              background: "rgba(32, 45, 68, 0.5)",
              border: "1px solid rgba(48, 68, 100, 0.3)",
            }}
            animate={{
              boxShadow: [
                "0 0 0 rgba(0, 255, 208, 0)",
                "0 0 20px rgba(0, 255, 208, 0.2)",
                "0 0 0 rgba(0, 255, 208, 0)",
              ],
            }}
            transition={{ duration: 3, repeat: Infinity }}
          >
            <Monitor className="w-6 h-6 text-grid-muted" />
          </motion.div>
          <p className="text-grid-muted text-sm font-body">
            {t("digitalTwin.select")}
          </p>
        </motion.div>
      </HUDPanel>
    );
  }

  const measurements = selectedEquipment.measurements;
  const statusColor = STATUS_COLORS[selectedEquipment.status];

  return (
    <HUDPanel title={t("digitalTwin.equipmentDetails")} icon={Info} theme="gmcp">
      {/* Header with close button */}
      <div className="flex items-start justify-between mb-4">
        <div>
          <h4 className="text-grid-text font-display text-sm font-medium">
            {selectedEquipment.name}
          </h4>
          <div className="flex items-center gap-2 mt-1">
            <span
              className="px-2 py-0.5 rounded text-2xs font-mono uppercase tracking-wide"
              style={{
                backgroundColor: `${statusColor}20`,
                color: statusColor,
                border: `1px solid ${statusColor}40`,
              }}
            >
              {t(`digitalTwin.${selectedEquipment.status}`)}
            </span>
            <span className="text-2xs text-grid-muted font-mono">
              {selectedEquipment.voltageLevel}
            </span>
          </div>
        </div>
        <motion.button
          onClick={() => selectEquipment(null)}
          className="p-1.5 rounded-lg transition-all"
          style={{
            background: "rgba(32, 45, 68, 0.5)",
            border: "1px solid rgba(48, 68, 100, 0.3)",
          }}
          whileHover={{
            scale: 1.1,
            background: "rgba(255, 55, 90, 0.1)",
            borderColor: "rgba(255, 55, 90, 0.3)",
          }}
          whileTap={{ scale: 0.9 }}
        >
          <X className="w-4 h-4 text-grid-muted" />
        </motion.button>
      </div>

      {/* Measurements Grid */}
      <div className="space-y-2">
        {measurements.voltage !== undefined && (
          <MeasurementRow
            label={t("digitalTwin.voltage")}
            value={<AnimatedNumber value={measurements.voltage} />}
            unit="kV"
            icon={Zap}
            theme="gmcp"
          />
        )}
        {measurements.current !== undefined && (
          <MeasurementRow
            label={t("digitalTwin.current")}
            value={<AnimatedNumber value={measurements.current} />}
            unit="A"
            icon={Activity}
            theme="gmcp"
          />
        )}
        {measurements.activePower !== undefined && (
          <MeasurementRow
            label={t("digitalTwin.power")}
            value={<AnimatedNumber value={measurements.activePower} />}
            unit="MW"
            icon={Gauge}
            theme="gmcp"
          />
        )}
        {measurements.temperature !== undefined && (
          <MeasurementRow
            label={t("digitalTwin.temperature")}
            value={<AnimatedNumber value={measurements.temperature} />}
            unit="C"
            icon={Thermometer}
            warning={measurements.temperature > 60}
            theme="gmcp"
          />
        )}
        {measurements.loadingPercent !== undefined && (
          <MeasurementRow
            label={t("digitalTwin.power")}
            value={<AnimatedNumber value={measurements.loadingPercent} />}
            unit="%"
            icon={Gauge}
            warning={measurements.loadingPercent > 80}
            theme="gmcp"
          />
        )}
      </div>

      {/* Alarms */}
      {selectedEquipment.alarms && selectedEquipment.alarms.length > 0 && (
        <motion.div
          className="mt-4 pt-3"
          style={{ borderTop: "1px solid rgba(48, 68, 100, 0.3)" }}
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.2 }}
        >
          <SectionLabel>{t("faultDiagnosis.alarmList")}</SectionLabel>
          <div className="space-y-1.5">
            {selectedEquipment.alarms.map((alarm, i) => (
              <motion.div
                key={i}
                className="flex items-center gap-2 px-2.5 py-1.5 rounded-lg text-xs"
                style={{
                  background: "rgba(255, 200, 0, 0.08)",
                  border: "1px solid rgba(255, 200, 0, 0.2)",
                }}
                initial={{ opacity: 0, x: -10 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: 0.1 * i }}
              >
                <AlertTriangle className="w-3 h-3 text-amber-500 flex-shrink-0" />
                <span className="text-amber-500 font-body">
                  {typeof alarm === "string" ? alarm : alarm.message}
                </span>
              </motion.div>
            ))}
          </div>
        </motion.div>
      )}
    </HUDPanel>
  );
}

// ============================================
// Scenario Controls Panel
// ============================================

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

  const selectedScenario = scenarios.find((s) => s.id === selectedScenarioId);
  const dropdownOptions = scenarios.map((s) => ({ id: s.id, name: s.name, description: s.description }));

  return (
    <HUDPanel title={t("digitalTwin.scenario")} icon={Activity} theme="gmcp">
      {/* Scenario Selector */}
      <div className="mb-4">
        <HUDDropdown
          options={dropdownOptions}
          value={selectedScenarioId}
          onChange={selectScenario}
          placeholder={t("digitalTwin.loadScenario")}
          theme="gmcp"
        />
      </div>

      {/* Playback Controls */}
      {selectedScenario && (
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.1 }}
        >
          {/* Timeline */}
          <div className="mb-4">
            <div className="flex items-center justify-between text-2xs font-mono text-grid-muted mb-1.5">
              <span>{selectTimeFormatted(playback.currentTime)}</span>
              <span>{selectTimeFormatted(playback.duration)}</span>
            </div>
            <div
              className="h-2 rounded-full overflow-hidden cursor-pointer relative"
              style={{ background: "rgba(32, 45, 68, 0.6)" }}
              onClick={(e) => {
                const rect = e.currentTarget.getBoundingClientRect();
                const percent = (e.clientX - rect.left) / rect.width;
                seek(percent * playback.duration);
              }}
            >
              <motion.div
                className="h-full rounded-full"
                style={{
                  width: `${progress}%`,
                  background: "linear-gradient(90deg, rgba(0, 255, 208, 0.6), rgb(0, 255, 208))",
                  boxShadow: "0 0 12px rgba(0, 255, 208, 0.5)",
                }}
              />
              {/* Shimmer effect */}
              <motion.div
                className="absolute inset-0 rounded-full"
                style={{
                  background: "linear-gradient(90deg, transparent 0%, rgba(255,255,255,0.2) 50%, transparent 100%)",
                  backgroundSize: "200% 100%",
                }}
                animate={{ backgroundPosition: ["200% 0", "-200% 0"] }}
                transition={{ duration: 2, repeat: Infinity, ease: "linear" }}
              />
            </div>
          </div>

          {/* Control Buttons */}
          <div className="flex items-center justify-center gap-2 mb-4">
            <ControlButton icon={SkipBack} onClick={stepBackward} theme="gmcp" />

            {isPlaying ? (
              <motion.button
                onClick={pause}
                className="p-3 rounded-full transition-all"
                style={{
                  background: "linear-gradient(145deg, rgb(0, 255, 208), rgb(0, 200, 170))",
                  boxShadow: "0 0 20px rgba(0, 255, 208, 0.4)",
                }}
                whileHover={{ scale: 1.1, boxShadow: "0 0 30px rgba(0, 255, 208, 0.6)" }}
                whileTap={{ scale: 0.95 }}
              >
                <Pause className="w-5 h-5" style={{ color: "rgb(5, 8, 15)" }} />
              </motion.button>
            ) : (
              <motion.button
                onClick={play}
                className="p-3 rounded-full transition-all"
                style={{
                  background: "linear-gradient(145deg, rgb(0, 255, 208), rgb(0, 200, 170))",
                  boxShadow: "0 0 20px rgba(0, 255, 208, 0.4)",
                }}
                whileHover={{ scale: 1.1, boxShadow: "0 0 30px rgba(0, 255, 208, 0.6)" }}
                whileTap={{ scale: 0.95 }}
              >
                <Play className="w-5 h-5" style={{ color: "rgb(5, 8, 15)" }} />
              </motion.button>
            )}

            <ControlButton icon={Square} onClick={stop} theme="gmcp" />
            <ControlButton icon={SkipForward} onClick={stepForward} theme="gmcp" />
          </div>

          {/* Speed Control */}
          <div className="flex items-center gap-2 justify-center">
            <span className="text-2xs font-mono text-grid-muted">Speed:</span>
            {([0.5, 1, 2, 4] as const).map((speed) => (
              <motion.button
                key={speed}
                onClick={() => setSpeed(speed)}
                className="px-2.5 py-1 rounded-md text-xs font-mono transition-all"
                style={{
                  background: playback.speed === speed
                    ? "linear-gradient(135deg, rgba(0, 255, 208, 0.25), rgba(0, 255, 208, 0.1))"
                    : "rgba(32, 45, 68, 0.4)",
                  border: playback.speed === speed
                    ? "1px solid rgba(0, 255, 208, 0.4)"
                    : "1px solid transparent",
                  color: playback.speed === speed
                    ? "var(--gmcp-color)"
                    : "rgb(120, 140, 165)",
                }}
                whileHover={{ scale: 1.05 }}
                whileTap={{ scale: 0.95 }}
              >
                {speed}x
              </motion.button>
            ))}
          </div>
        </motion.div>
      )}
    </HUDPanel>
  );
}

// ============================================
// System Status Panel
// ============================================

function SystemStatus() {
  const { t } = useLocale();
  const wsConnected = useDigitalTwinStore((s) => s.wsConnected);
  const lastUpdateTime = useDigitalTwinStore((s) => s.lastUpdateTime);
  const equipmentCount = useDigitalTwinStore(selectEquipmentCount);

  return (
    <HUDPanel title={t("digitalTwin.equipmentStatus")} icon={Activity} theme="gmcp">
      <div className="space-y-3">
        {/* Connection Status */}
        <motion.div
          className="flex items-center justify-between px-3 py-2 rounded-lg"
          style={{
            background: wsConnected
              ? "rgba(0, 255, 145, 0.08)"
              : "rgba(255, 55, 90, 0.08)",
            border: wsConnected
              ? "1px solid rgba(0, 255, 145, 0.25)"
              : "1px solid rgba(255, 55, 90, 0.25)",
          }}
          animate={wsConnected ? glowPulse.animate : {}}
        >
          <span className="text-xs text-grid-muted font-body flex items-center gap-2">
            {wsConnected ? (
              <motion.div
                animate={{ scale: [1, 1.2, 1] }}
                transition={{ duration: 1.5, repeat: Infinity }}
              >
                <Wifi className="w-4 h-4 text-green-500" />
              </motion.div>
            ) : (
              <WifiOff className="w-4 h-4 text-red-500" />
            )}
            {t("common.status")}
          </span>
          <span
            className="text-xs font-display font-medium"
            style={{ color: wsConnected ? "rgb(0, 255, 145)" : "rgb(255, 55, 90)" }}
          >
            {wsConnected ? t("digitalTwin.normal") : t("digitalTwin.offline")}
          </span>
        </motion.div>

        {/* Last Update */}
        {lastUpdateTime && (
          <MeasurementRow
            label={t("digitalTwin.realtime")}
            value={new Date(lastUpdateTime).toLocaleTimeString()}
            icon={Clock}
            theme="gmcp"
          />
        )}

        <HUDDivider theme="gmcp" />

        {/* Equipment Summary */}
        <div>
          <SectionLabel>{t("digitalTwin.equipmentList")}</SectionLabel>
          <div className="grid grid-cols-2 gap-2">
            <MiniStatCard value={equipmentCount.total} label={t("common.all")} color="var(--gmcp-color)" />
            <MiniStatCard value={equipmentCount.normal} label={t("digitalTwin.normal")} color="rgb(0, 255, 145)" />
            <MiniStatCard value={equipmentCount.warning} label={t("digitalTwin.warning")} color="rgb(255, 200, 0)" />
            <MiniStatCard value={equipmentCount.fault} label={t("digitalTwin.fault")} color="rgb(255, 55, 90)" />
          </div>
        </div>
      </div>
    </HUDPanel>
  );
}

// ============================================
// Mini Stat Card Component
// ============================================

function MiniStatCard({ value, label, color }: { value: number; label: string; color: string }) {
  return (
    <motion.div
      className="p-3 rounded-lg text-center"
      style={{
        background: "rgba(10, 14, 24, 0.6)",
        border: `1px solid ${color}20`,
      }}
      whileHover={{
        scale: 1.03,
        borderColor: `${color}40`,
        boxShadow: `0 0 15px ${color}15`,
      }}
    >
      <div
        className="text-xl font-display font-bold"
        style={{ color, textShadow: `0 0 15px ${color}50` }}
      >
        <AnimatedNumber value={value} />
      </div>
      <div className="text-2xs text-grid-muted font-body">{label}</div>
    </motion.div>
  );
}

// ============================================
// Toolbar Component
// ============================================

function Toolbar() {
  const [isFullscreen, setIsFullscreen] = useState(false);

  const handleScreenshot = useCallback(() => {
    const canvas = document.querySelector("canvas");
    if (canvas) {
      const link = document.createElement("a");
      link.download = `digital-twin-${Date.now()}.png`;
      link.href = canvas.toDataURL("image/png");
      link.click();
    }
  }, []);

  const toggleFullscreen = useCallback(() => {
    if (!document.fullscreenElement) {
      document.documentElement.requestFullscreen();
      setIsFullscreen(true);
    } else {
      document.exitFullscreen();
      setIsFullscreen(false);
    }
  }, []);

  return (
    <motion.div
      className="absolute top-4 right-4 flex gap-2 z-10"
      initial={{ opacity: 0, y: -20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: 0.3 }}
    >
      <ToolbarButton icon={Camera} onClick={handleScreenshot} title="Screenshot" />
      <ToolbarButton
        icon={Maximize}
        onClick={toggleFullscreen}
        title={isFullscreen ? "Exit Fullscreen" : "Fullscreen"}
        active={isFullscreen}
      />
    </motion.div>
  );
}

function ToolbarButton({
  icon: Icon,
  onClick,
  title,
  active,
}: {
  icon: React.ComponentType<{ className?: string }>;
  onClick: () => void;
  title: string;
  active?: boolean;
}) {
  return (
    <motion.button
      onClick={onClick}
      className="p-2.5 rounded-lg transition-all"
      style={{
        background: active
          ? "rgba(0, 255, 208, 0.15)"
          : "rgba(14, 20, 32, 0.9)",
        border: active
          ? "1px solid rgba(0, 255, 208, 0.4)"
          : "1px solid rgba(48, 68, 100, 0.4)",
        backdropFilter: "blur(12px)",
      }}
      title={title}
      whileHover={{
        scale: 1.1,
        boxShadow: "0 0 20px rgba(0, 255, 208, 0.3)",
        borderColor: "rgba(0, 255, 208, 0.4)",
      }}
      whileTap={{ scale: 0.9 }}
    >
      <Icon
        className={`w-4 h-4 ${active ? "text-grid-gmcp" : "text-grid-muted"}`}
      />
    </motion.button>
  );
}

// ============================================
// Main Page Component
// ============================================

export function DigitalTwin() {
  const { isMobile, isTablet } = useMobile();
  const initializeScene = useDigitalTwinStore((s) => s.initializeScene);
  const isLoading = useDigitalTwinStore((s) => s.isLoading);
  const isInitialized = useDigitalTwinStore((s) => s.isInitialized);
  const error = useDigitalTwinStore((s) => s.error);
  const loadingProgress = useDigitalTwinStore((s) => s.loadingProgress);
  const selectedEquipment = useDigitalTwinStore(selectSelectedEquipment);
  const focusOnEquipment = useDigitalTwinStore((s) => s.focusOnEquipment);

  // Mobile panel state
  const [mobilePanel, setMobilePanel] = useState<'none' | 'left' | 'right'>('none');

  // Modal state
  const [modalDismissed, setModalDismissed] = useState(false);
  const prevEquipmentIdRef = useRef<string | null>(null);

  // Reset dismissal state when equipment changes
  const currentEquipmentId = selectedEquipment?.id ?? null;
  if (currentEquipmentId !== prevEquipmentIdRef.current) {
    prevEquipmentIdRef.current = currentEquipmentId;
    if (currentEquipmentId !== null && modalDismissed) {
      setModalDismissed(false);
    }
  }

  const modalOpen = selectedEquipment !== null && !modalDismissed;

  const handleCloseModal = useCallback(() => {
    setModalDismissed(true);
  }, []);

  const handleLocateEquipment = useCallback(() => {
    if (selectedEquipment) {
      focusOnEquipment(selectedEquipment.id);
      setModalDismissed(true);
    }
  }, [selectedEquipment, focusOnEquipment]);

  useEffect(() => {
    initializeScene();
  }, [initializeScene]);

  if (error) {
    return (
      <motion.div
        className="flex items-center justify-center h-[60vh]"
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
      >
        <motion.div
          className="max-w-md p-6 rounded-xl"
          style={{
            background: "rgba(255, 55, 90, 0.08)",
            border: "1px solid rgba(255, 55, 90, 0.25)",
            boxShadow: "0 0 40px rgba(255, 55, 90, 0.1)",
          }}
          initial={{ scale: 0.9 }}
          animate={{ scale: 1 }}
        >
          <h3 className="text-grid-danger font-display font-medium mb-2 flex items-center gap-2">
            <AlertTriangle className="w-5 h-5" />
            Error Loading Digital Twin
          </h3>
          <p className="text-grid-muted text-sm font-body">{error}</p>
        </motion.div>
      </motion.div>
    );
  }

  if (!isInitialized && isLoading) {
    return (
      <motion.div
        className="flex items-center justify-center h-[60vh]"
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
      >
        <div className="text-center">
          <div
            className="w-64 h-2 rounded-full overflow-hidden mb-4"
            style={{ background: "rgba(32, 45, 68, 0.6)" }}
          >
            <motion.div
              className="h-full rounded-full"
              style={{
                width: `${loadingProgress}%`,
                background: "linear-gradient(90deg, rgba(0, 255, 208, 0.6), rgb(0, 255, 208))",
                boxShadow: "0 0 15px rgba(0, 255, 208, 0.5)",
              }}
            />
          </div>
          <p className="text-grid-muted font-body">
            Loading Digital Twin...{" "}
            <span className="font-mono text-grid-gmcp">{loadingProgress}%</span>
          </p>
        </div>
      </motion.div>
    );
  }

  return (
    <motion.div
      className={`${isMobile ? 'h-[calc(100vh-4rem)]' : 'h-[calc(100vh-8rem)]'} flex gap-4 relative`}
      variants={containerVariants}
      initial="hidden"
      animate="visible"
    >
      {/* Background Effects */}
      {!isMobile && (
        <div className="absolute inset-0 pointer-events-none overflow-hidden rounded-xl -z-10">
          <AnimatedGrid
            opacity={0.015}
            color="rgba(0, 255, 208, VAR)"
            animate={!isTablet}
          />
          {!isTablet && <EnergyParticles count={10} />}
        </div>
      )}

      {/* GMCP Gradient Overlay */}
      {!isMobile && (
        <div
          className="absolute inset-0 pointer-events-none rounded-xl -z-10"
          style={{
            background: `
              radial-gradient(ellipse 80% 50% at 20% 0%, rgba(0, 255, 208, 0.03), transparent),
              radial-gradient(ellipse 80% 50% at 80% 100%, rgba(0, 255, 208, 0.02), transparent)
            `,
          }}
        />
      )}

      {/* Mobile Control Bar */}
      {isMobile && (
        <div className="absolute top-2 left-2 right-2 z-20 flex justify-between">
          <motion.button
            whileTap={{ scale: 0.95 }}
            onClick={() => setMobilePanel(mobilePanel === 'left' ? 'none' : 'left')}
            className="px-3 py-2 rounded-lg text-xs font-medium flex items-center gap-1.5"
            style={{
              background: mobilePanel === 'left' ? "rgba(0, 255, 208, 0.2)" : "rgba(14, 20, 32, 0.9)",
              border: mobilePanel === 'left' ? "1px solid rgba(0, 255, 208, 0.4)" : "1px solid rgba(48, 68, 100, 0.4)",
              color: mobilePanel === 'left' ? "rgb(0, 255, 208)" : "rgb(120, 140, 165)",
            }}
          >
            <Layers className="w-4 h-4" />
            控制
          </motion.button>
          <motion.button
            whileTap={{ scale: 0.95 }}
            onClick={() => setMobilePanel(mobilePanel === 'right' ? 'none' : 'right')}
            className="px-3 py-2 rounded-lg text-xs font-medium flex items-center gap-1.5"
            style={{
              background: mobilePanel === 'right' ? "rgba(0, 255, 208, 0.2)" : "rgba(14, 20, 32, 0.9)",
              border: mobilePanel === 'right' ? "1px solid rgba(0, 255, 208, 0.4)" : "1px solid rgba(48, 68, 100, 0.4)",
              color: mobilePanel === 'right' ? "rgb(0, 255, 208)" : "rgb(120, 140, 165)",
            }}
          >
            <Monitor className="w-4 h-4" />
            状态
          </motion.button>
        </div>
      )}

      {/* Left Sidebar */}
      {!isMobile && (
        <motion.div
          className="w-72 flex-shrink-0 space-y-4 overflow-y-auto scrollbar-thin"
          variants={slideInLeft}
        >
          <ViewControls />
          <EquipmentInfoPanel />
        </motion.div>
      )}

      {/* Main 3D Canvas */}
      <motion.div
        className={`flex-1 relative ${isMobile ? 'rounded-lg' : 'rounded-xl'} overflow-hidden`}
        style={{
          background: "linear-gradient(145deg, rgba(14, 20, 32, 0.95), rgba(10, 14, 24, 0.9))",
          border: "1px solid rgba(0, 255, 208, 0.15)",
          boxShadow: isMobile ? 'none' : `
            0 4px 40px rgba(0, 0, 0, 0.4),
            inset 0 0 60px rgba(0, 255, 208, 0.02)
          `,
        }}
        variants={fadeInScale}
      >
        {!isMobile && <ScanLine speed={12} color="rgba(0, 255, 208, 0.15)" />}

        {/* Corner accents */}
        {!isMobile && (
          <>
            <div
              className="absolute top-0 left-0 w-20 h-20 pointer-events-none"
              style={{
                background: "linear-gradient(135deg, rgba(0, 255, 208, 0.1), transparent 50%)",
              }}
            />
            <div
              className="absolute bottom-0 right-0 w-20 h-20 pointer-events-none"
              style={{
                background: "linear-gradient(315deg, rgba(0, 255, 208, 0.1), transparent 50%)",
              }}
            />
          </>
        )}

        {!isMobile && <Toolbar />}

        <CanvasErrorBoundary>
          <Canvas
            shadows={!isMobile}
            gl={{
              antialias: !isMobile,
              alpha: false,
              precision: isMobile ? "mediump" : "highp",
              powerPreference: isMobile ? "low-power" : "high-performance",
            }}
            dpr={isMobile ? 1 : [1, 2]}
            style={{ background: "#0a0e18" }}
          >
            <Suspense fallback={<LoadingFallback />}>
              <Scene />
            </Suspense>
          </Canvas>
        </CanvasErrorBoundary>
      </motion.div>

      {/* Right Sidebar */}
      {!isMobile && (
        <motion.div
          className="w-72 flex-shrink-0 space-y-4 overflow-y-auto scrollbar-thin"
          variants={slideInRight}
        >
          <SystemStatus />
          <ScenarioControls />
        </motion.div>
      )}

      {/* Mobile Overlay Panels */}
      <AnimatePresence>
        {isMobile && mobilePanel !== 'none' && (
          <>
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              className="absolute inset-0 bg-black/50 z-30"
              onClick={() => setMobilePanel('none')}
            />
            <motion.div
              initial={{ y: '100%' }}
              animate={{ y: 0 }}
              exit={{ y: '100%' }}
              transition={{ type: 'spring', damping: 25, stiffness: 300 }}
              className="absolute bottom-0 left-0 right-0 z-40 max-h-[70vh] overflow-y-auto rounded-t-2xl"
              style={{
                background: 'linear-gradient(150deg, rgba(14, 20, 32, 0.98), rgba(10, 14, 24, 0.95))',
                border: '1px solid rgba(0, 255, 208, 0.2)',
                borderBottom: 'none',
              }}
            >
              <div className="flex justify-center py-3">
                <div className="w-10 h-1 rounded-full bg-grid-muted/50" />
              </div>
              <div className="px-4 pb-6 space-y-4">
                {mobilePanel === 'left' && (
                  <>
                    <ViewControls />
                    <EquipmentInfoPanel />
                  </>
                )}
                {mobilePanel === 'right' && (
                  <>
                    <SystemStatus />
                    <ScenarioControls />
                  </>
                )}
              </div>
            </motion.div>
          </>
        )}
      </AnimatePresence>

      {/* Equipment Detail Modal */}
      {selectedEquipment && (
        <EquipmentDetailModal
          equipment={selectedEquipment}
          isOpen={modalOpen}
          onClose={handleCloseModal}
          onLocate={handleLocateEquipment}
        />
      )}
    </motion.div>
  );
}
