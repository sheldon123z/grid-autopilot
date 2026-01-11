// ============================================
// Parameter Card - Equipment real-time measurements
// ============================================

import type { EquipmentState } from "../../../types/digitalTwin";

// ============================================
// Parameter Item Component
// ============================================

interface ParameterItemProps {
  label: string;
  value: string | number;
  unit: string;
  trend?: "up" | "down" | "stable";
  warning?: boolean;
}

function ParameterItem({ label, value, unit, trend, warning }: ParameterItemProps) {
  return (
    <div className={`parameter-item ${warning ? "parameter-warning" : ""}`}>
      <div className="text-grid-muted text-xs mb-1">{label}</div>
      <div className="flex items-baseline gap-1">
        <span className={`text-lg font-mono font-bold ${warning ? "text-grid-warning" : "text-grid-accent"}`}>
          {typeof value === "number" ? value.toFixed(1) : value}
        </span>
        <span className="text-grid-muted text-xs">{unit}</span>
        {trend && (
          <span className={`ml-1 text-xs ${
            trend === "up" ? "text-grid-danger" :
            trend === "down" ? "text-grid-success" : "text-grid-muted"
          }`}>
            {trend === "up" ? "↑" : trend === "down" ? "↓" : "→"}
          </span>
        )}
      </div>
    </div>
  );
}

// ============================================
// Loading Progress Bar
// ============================================

interface LoadingBarProps {
  value: number;
  label: string;
}

function LoadingBar({ value, label }: LoadingBarProps) {
  const getColorClass = (percent: number) => {
    if (percent > 90) return "bg-grid-danger";
    if (percent > 70) return "bg-grid-warning";
    return "bg-grid-success";
  };

  return (
    <div className="mt-4">
      <div className="flex justify-between items-center mb-2">
        <span className="text-grid-muted text-xs">{label}</span>
        <span className={`text-sm font-mono font-bold ${
          value > 90 ? "text-grid-danger" :
          value > 70 ? "text-grid-warning" : "text-grid-success"
        }`}>
          {value.toFixed(1)}%
        </span>
      </div>
      <div className="h-2 bg-grid-bg rounded-full overflow-hidden">
        <div
          className={`h-full rounded-full transition-all duration-500 ${getColorClass(value)}`}
          style={{ width: `${Math.min(value, 100)}%` }}
        />
      </div>
    </div>
  );
}

// ============================================
// Main Parameter Card Component
// ============================================

interface ParameterCardProps {
  equipment: EquipmentState;
}

export function ParameterCard({ equipment }: ParameterCardProps) {
  const { measurements } = equipment;

  // Determine if any measurements are in warning state
  const tempWarning = (measurements.temperature ?? 0) > 70;

  return (
    <div className="equipment-card">
      <h4 className="card-title">
        <span className="card-title-icon">📊</span>
        实时参数
      </h4>

      {/* Parameter Grid */}
      <div className="parameter-grid">
        {measurements.voltage !== undefined && (
          <ParameterItem
            label="电压"
            value={measurements.voltage}
            unit="kV"
          />
        )}
        {measurements.current !== undefined && (
          <ParameterItem
            label="电流"
            value={measurements.current}
            unit="A"
          />
        )}
        {measurements.activePower !== undefined && (
          <ParameterItem
            label="有功功率"
            value={measurements.activePower}
            unit="MW"
          />
        )}
        {measurements.reactivePower !== undefined && (
          <ParameterItem
            label="无功功率"
            value={measurements.reactivePower}
            unit="MVar"
          />
        )}
        {measurements.temperature !== undefined && (
          <ParameterItem
            label="温度"
            value={measurements.temperature}
            unit="°C"
            warning={tempWarning}
            trend={measurements.temperature > 60 ? "up" : "stable"}
          />
        )}
        {measurements.frequency !== undefined && (
          <ParameterItem
            label="频率"
            value={measurements.frequency}
            unit="Hz"
          />
        )}
      </div>

      {/* Loading Progress Bar */}
      {measurements.loadingPercent !== undefined && (
        <LoadingBar
          value={measurements.loadingPercent}
          label="负载率"
        />
      )}
    </div>
  );
}

export default ParameterCard;
