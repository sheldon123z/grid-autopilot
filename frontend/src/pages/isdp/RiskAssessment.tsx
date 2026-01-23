// ============================================
// RiskAssessment - ISDP Risk Analysis Dashboard
// ============================================
// Power flow calculation, N-1 contingency analysis,
// risk heat maps, and safety rule validation
// ============================================

import React, { useState, useEffect, useMemo, useCallback } from "react";
import ReactECharts from "echarts-for-react";
import {
  Shield,
  AlertTriangle,
  Activity,
  Zap,
  TrendingUp,
  CheckCircle,
  XCircle,
  Play,
  RotateCcw,
  Filter,
  ChevronRight,
  Info,
  Target,
  Gauge,
  Network,
  Clock,
  FileWarning,
  Download,
  MapPin,
} from "lucide-react";
import { useTranslation } from "../../hooks/useTranslation";
import { PageHeader } from "../../components/ui/PageHeader";

// ============================================
// Types
// ============================================

type RiskLevel = "critical" | "high" | "medium" | "low";
type ViolationType = "voltage" | "thermal" | "stability";

interface BusResult {
  busId: string;
  busName: string;
  voltage: number;
  angle: number;
  pLoad: number;
  qLoad: number;
  pGen: number;
  qGen: number;
  region: string;
}

interface BranchResult {
  branchId: string;
  branchName: string;
  fromBus: string;
  toBus: string;
  pFlow: number;
  qFlow: number;
  loading: number;
}

interface ContingencyResult {
  contingencyId: string;
  description: string;
  severity: RiskLevel;
  violations: Array<{
    type: ViolationType;
    element: string;
    value: number;
    limit: number;
  }>;
  loadingChanges: Array<{
    branchId: string;
    branchName: string;
    beforeLoading: number;
    afterLoading: number;
    change: number;
  }>;
}

interface SafetyRule {
  id: string;
  name: string;
  description: string;
  category: string;
  enabled: boolean;
}

interface RiskFactor {
  name: string;
  category: "safety" | "operational" | "equipment" | "environmental";
  level: RiskLevel;
  score: number;
  description: string;
}

interface GeoLocation {
  id: string;
  name: string;
  lat: number;
  lng: number;
  riskScore: number;
  riskLevel: RiskLevel;
  substationType: "transmission" | "distribution" | "generation";
  capacity: number;
  currentLoad: number;
  alerts: number;
}

// ============================================
// Mock Data Generators
// ============================================

const generateMockBusResults = (): BusResult[] => {
  const buses = [
    { id: "BUS-001", name: "主变220kV母线", region: "区域A" },
    { id: "BUS-002", name: "主变110kV母线", region: "区域A" },
    { id: "BUS-003", name: "配电35kV母线", region: "区域B" },
    { id: "BUS-004", name: "负荷中心母线", region: "区域B" },
    { id: "BUS-005", name: "新能源接入母线", region: "区域C" },
    { id: "BUS-006", name: "储能系统母线", region: "区域C" },
    { id: "BUS-007", name: "工业负荷母线", region: "区域D" },
    { id: "BUS-008", name: "商业负荷母线", region: "区域D" },
  ];

  return buses.map((bus) => ({
    busId: bus.id,
    busName: bus.name,
    voltage: 0.95 + Math.random() * 0.1,
    angle: -15 + Math.random() * 30,
    pLoad: Math.random() * 100,
    qLoad: Math.random() * 50,
    pGen: Math.random() * 120,
    qGen: Math.random() * 60,
    region: bus.region,
  }));
};

const generateMockBranchResults = (): BranchResult[] => {
  const branches = [
    { id: "BR-001", name: "220kV线路1", from: "BUS-001", to: "BUS-002" },
    { id: "BR-002", name: "220kV线路2", from: "BUS-001", to: "BUS-003" },
    { id: "BR-003", name: "110kV线路1", from: "BUS-002", to: "BUS-004" },
    { id: "BR-004", name: "110kV线路2", from: "BUS-002", to: "BUS-005" },
    { id: "BR-005", name: "35kV配电线路1", from: "BUS-003", to: "BUS-006" },
    { id: "BR-006", name: "35kV配电线路2", from: "BUS-003", to: "BUS-007" },
    { id: "BR-007", name: "主变联络线", from: "BUS-004", to: "BUS-008" },
    { id: "BR-008", name: "新能源送出线", from: "BUS-005", to: "BUS-001" },
  ];

  return branches.map((branch) => ({
    branchId: branch.id,
    branchName: branch.name,
    fromBus: branch.from,
    toBus: branch.to,
    pFlow: Math.random() * 80,
    qFlow: Math.random() * 40,
    loading: 0.3 + Math.random() * 0.65,
  }));
};

const generateMockContingencies = (): ContingencyResult[] => {
  const contingencies: ContingencyResult[] = [
    {
      contingencyId: "N1-001",
      description: "220kV线路1断开",
      severity: "high",
      violations: [
        { type: "thermal", element: "220kV线路2", value: 1.12, limit: 1.0 },
        { type: "voltage", element: "BUS-003", value: 0.89, limit: 0.95 },
      ],
      loadingChanges: [
        {
          branchId: "BR-002",
          branchName: "220kV线路2",
          beforeLoading: 0.65,
          afterLoading: 1.12,
          change: 0.47,
        },
      ],
    },
    {
      contingencyId: "N1-002",
      description: "主变T1停运",
      severity: "critical",
      violations: [
        { type: "thermal", element: "主变T2", value: 1.25, limit: 1.0 },
        { type: "voltage", element: "BUS-002", value: 0.87, limit: 0.95 },
        { type: "stability", element: "系统", value: 0.85, limit: 0.9 },
      ],
      loadingChanges: [
        {
          branchId: "BR-003",
          branchName: "110kV线路1",
          beforeLoading: 0.55,
          afterLoading: 0.98,
          change: 0.43,
        },
        {
          branchId: "BR-004",
          branchName: "110kV线路2",
          beforeLoading: 0.48,
          afterLoading: 0.92,
          change: 0.44,
        },
      ],
    },
    {
      contingencyId: "N1-003",
      description: "110kV线路1跳闸",
      severity: "medium",
      violations: [
        { type: "thermal", element: "110kV线路2", value: 1.05, limit: 1.0 },
      ],
      loadingChanges: [
        {
          branchId: "BR-004",
          branchName: "110kV线路2",
          beforeLoading: 0.48,
          afterLoading: 1.05,
          change: 0.57,
        },
      ],
    },
    {
      contingencyId: "N1-004",
      description: "新能源送出线故障",
      severity: "medium",
      violations: [],
      loadingChanges: [
        {
          branchId: "BR-001",
          branchName: "220kV线路1",
          beforeLoading: 0.72,
          afterLoading: 0.85,
          change: 0.13,
        },
      ],
    },
    {
      contingencyId: "N1-005",
      description: "配电线路1断开",
      severity: "low",
      violations: [],
      loadingChanges: [],
    },
  ];

  return contingencies;
};

const generateMockSafetyRules = (): SafetyRule[] => [
  {
    id: "SR-001",
    name: "电压越限校验",
    description: "母线电压应维持在额定电压的95%-105%范围内",
    category: "电压",
    enabled: true,
  },
  {
    id: "SR-002",
    name: "热稳定校验",
    description: "线路负载率不应超过额定容量的100%",
    category: "热稳定",
    enabled: true,
  },
  {
    id: "SR-003",
    name: "N-1安全校验",
    description: "任意单一元件故障后系统应保持稳定运行",
    category: "安全性",
    enabled: true,
  },
  {
    id: "SR-004",
    name: "功率平衡校验",
    description: "系统有功/无功功率应保持平衡",
    category: "功率",
    enabled: true,
  },
  {
    id: "SR-005",
    name: "短路电流校验",
    description: "短路电流不应超过设备额定开断能力",
    category: "短路",
    enabled: false,
  },
  {
    id: "SR-006",
    name: "稳定裕度校验",
    description: "系统稳定裕度应大于15%",
    category: "稳定性",
    enabled: true,
  },
];

const generateMockRiskFactors = (): RiskFactor[] => [
  {
    name: "主变过载风险",
    category: "equipment",
    level: "high",
    score: 0.78,
    description: "主变T1负载率达到92%，存在过载风险",
  },
  {
    name: "电压稳定风险",
    category: "operational",
    level: "medium",
    score: 0.55,
    description: "区域B电压偏低，裕度不足",
  },
  {
    name: "线路热稳定",
    category: "safety",
    level: "medium",
    score: 0.62,
    description: "220kV线路2负载率较高",
  },
  {
    name: "新能源波动",
    category: "environmental",
    level: "low",
    score: 0.35,
    description: "光伏出力波动在可控范围内",
  },
];

// Generate mock geographic locations for substations
const generateMockGeoLocations = (): GeoLocation[] => [
  {
    id: "SUB-001",
    name: "东风220kV变电站",
    lat: 31.23,
    lng: 121.47,
    riskScore: 0.82,
    riskLevel: "high",
    substationType: "transmission",
    capacity: 360,
    currentLoad: 312,
    alerts: 3,
  },
  {
    id: "SUB-002",
    name: "西郊110kV变电站",
    lat: 31.18,
    lng: 121.35,
    riskScore: 0.45,
    riskLevel: "medium",
    substationType: "distribution",
    capacity: 180,
    currentLoad: 98,
    alerts: 1,
  },
  {
    id: "SUB-003",
    name: "南港35kV开闭站",
    lat: 31.12,
    lng: 121.52,
    riskScore: 0.25,
    riskLevel: "low",
    substationType: "distribution",
    capacity: 80,
    currentLoad: 45,
    alerts: 0,
  },
  {
    id: "SUB-004",
    name: "北城220kV变电站",
    lat: 31.32,
    lng: 121.42,
    riskScore: 0.68,
    riskLevel: "high",
    substationType: "transmission",
    capacity: 480,
    currentLoad: 402,
    alerts: 2,
  },
  {
    id: "SUB-005",
    name: "新能源汇集站",
    lat: 31.28,
    lng: 121.58,
    riskScore: 0.55,
    riskLevel: "medium",
    substationType: "generation",
    capacity: 200,
    currentLoad: 156,
    alerts: 1,
  },
  {
    id: "SUB-006",
    name: "工业园区变电站",
    lat: 31.15,
    lng: 121.40,
    riskScore: 0.92,
    riskLevel: "critical",
    substationType: "distribution",
    capacity: 240,
    currentLoad: 235,
    alerts: 5,
  },
  {
    id: "SUB-007",
    name: "滨海储能电站",
    lat: 31.08,
    lng: 121.62,
    riskScore: 0.18,
    riskLevel: "low",
    substationType: "generation",
    capacity: 150,
    currentLoad: 72,
    alerts: 0,
  },
  {
    id: "SUB-008",
    name: "中心城区变电站",
    lat: 31.22,
    lng: 121.50,
    riskScore: 0.75,
    riskLevel: "high",
    substationType: "distribution",
    capacity: 320,
    currentLoad: 289,
    alerts: 2,
  },
];

// ============================================
// Sub-Components
// ============================================

const RiskLevelBadge = ({ level }: { level: RiskLevel }) => {
  const config = {
    critical: {
      bg: "bg-red-500/20",
      border: "border-red-500/40",
      text: "text-red-400",
      label: "严重",
    },
    high: {
      bg: "bg-orange-500/20",
      border: "border-orange-500/40",
      text: "text-orange-400",
      label: "高",
    },
    medium: {
      bg: "bg-yellow-500/20",
      border: "border-yellow-500/40",
      text: "text-yellow-400",
      label: "中",
    },
    low: {
      bg: "bg-green-500/20",
      border: "border-green-500/40",
      text: "text-green-400",
      label: "低",
    },
  };

  const c = config[level];
  return (
    <span
      className={`px-2 py-0.5 text-xs font-mono font-bold uppercase rounded border ${c.bg} ${c.border} ${c.text}`}
    >
      {c.label}
    </span>
  );
};

const ViolationIcon = ({ type }: { type: ViolationType }) => {
  switch (type) {
    case "voltage":
      return <Zap className="w-4 h-4 text-yellow-400" />;
    case "thermal":
      return <Activity className="w-4 h-4 text-orange-400" />;
    case "stability":
      return <Target className="w-4 h-4 text-red-400" />;
  }
};

const MetricCard = ({
  icon: Icon,
  label,
  value,
  unit,
  trend,
  color = "accent",
}: {
  icon: React.ElementType;
  label: string;
  value: string | number;
  unit?: string;
  trend?: { value: number; positive: boolean };
  color?: "accent" | "success" | "warning" | "danger";
}) => {
  const colorClasses = {
    accent: "text-grid-accent",
    success: "text-green-400",
    warning: "text-yellow-400",
    danger: "text-red-400",
  };

  return (
    <div className="metric-card-neural">
      <div className="flex items-center justify-between mb-3">
        <div className="p-2 rounded-lg bg-grid-elevated/60 border border-grid-border/40">
          <Icon className={`w-5 h-5 ${colorClasses[color]}`} />
        </div>
        {trend && (
          <div
            className={`flex items-center gap-1 text-xs font-mono ${
              trend.positive ? "text-green-400" : "text-red-400"
            }`}
          >
            <TrendingUp
              className={`w-3 h-3 ${!trend.positive ? "rotate-180" : ""}`}
            />
            {trend.value.toFixed(1)}%
          </div>
        )}
      </div>
      <div className={`text-2xl font-display font-bold ${colorClasses[color]}`}>
        {value}
        {unit && <span className="text-sm text-grid-muted ml-1">{unit}</span>}
      </div>
      <div className="text-xs text-grid-muted font-medium mt-1">{label}</div>
    </div>
  );
};

// Geographic Heatmap Component
const GeographicHeatmap = ({
  locations,
  onLocationSelect,
}: {
  locations: GeoLocation[];
  onLocationSelect?: (location: GeoLocation) => void;
}) => {
  const [selectedLocation, setSelectedLocation] = useState<string | null>(null);
  const [mapView, setMapView] = useState<"scatter" | "heatmap">("scatter");

  // Calculate map bounds from locations
  const bounds = useMemo(() => {
    if (locations.length === 0) return { minLat: 0, maxLat: 1, minLng: 0, maxLng: 1 };
    const lats = locations.map((l) => l.lat);
    const lngs = locations.map((l) => l.lng);
    const padding = 0.05;
    return {
      minLat: Math.min(...lats) - padding,
      maxLat: Math.max(...lats) + padding,
      minLng: Math.min(...lngs) - padding,
      maxLng: Math.max(...lngs) + padding,
    };
  }, [locations]);

  // Convert lat/lng to SVG coordinates
  const toSvgCoords = (lat: number, lng: number) => {
    const x = ((lng - bounds.minLng) / (bounds.maxLng - bounds.minLng)) * 100;
    const y = 100 - ((lat - bounds.minLat) / (bounds.maxLat - bounds.minLat)) * 100;
    return { x, y };
  };

  // Get risk color
  const getRiskColor = (level: RiskLevel, opacity: number = 1) => {
    const colors = {
      critical: `rgba(255, 55, 86, ${opacity})`,
      high: `rgba(255, 140, 0, ${opacity})`,
      medium: `rgba(255, 200, 0, ${opacity})`,
      low: `rgba(0, 255, 145, ${opacity})`,
    };
    return colors[level];
  };

  // Get substation icon color
  const getSubstationColor = (type: GeoLocation["substationType"]) => {
    switch (type) {
      case "transmission":
        return "rgb(100, 140, 255)";
      case "distribution":
        return "rgb(0, 240, 255)";
      case "generation":
        return "rgb(180, 140, 255)";
    }
  };

  // Generate connection lines between nearby substations
  const connections = useMemo(() => {
    const lines: Array<{ from: GeoLocation; to: GeoLocation; voltage: string }> = [];
    for (let i = 0; i < locations.length; i++) {
      for (let j = i + 1; j < locations.length; j++) {
        const dist = Math.sqrt(
          Math.pow(locations[i].lat - locations[j].lat, 2) +
          Math.pow(locations[i].lng - locations[j].lng, 2)
        );
        if (dist < 0.15) {
          lines.push({
            from: locations[i],
            to: locations[j],
            voltage: locations[i].substationType === "transmission" ? "220kV" : "110kV",
          });
        }
      }
    }
    return lines;
  }, [locations]);

  const handleLocationClick = (location: GeoLocation) => {
    setSelectedLocation(selectedLocation === location.id ? null : location.id);
    onLocationSelect?.(location);
  };

  return (
    <div className="space-y-4">
      {/* Map view toggle */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2 text-xs text-grid-muted">
          <MapPin className="w-4 h-4" />
          <span>{locations.length} 站点</span>
        </div>
        <div className="flex items-center gap-1 p-1 bg-grid-surface/50 rounded-lg border border-grid-border/40">
          <button
            onClick={() => setMapView("scatter")}
            className={`px-2 py-1 text-xs rounded transition-all ${
              mapView === "scatter"
                ? "bg-grid-accent/20 text-grid-accent"
                : "text-grid-muted hover:text-grid-text"
            }`}
          >
            站点图
          </button>
          <button
            onClick={() => setMapView("heatmap")}
            className={`px-2 py-1 text-xs rounded transition-all ${
              mapView === "heatmap"
                ? "bg-grid-accent/20 text-grid-accent"
                : "text-grid-muted hover:text-grid-text"
            }`}
          >
            热力图
          </button>
        </div>
      </div>

      {/* Geographic visualization */}
      <div className="relative w-full h-80 bg-grid-bg rounded-xl border border-grid-border/40 overflow-hidden">
        {/* Grid background pattern */}
        <svg className="absolute inset-0 w-full h-full" preserveAspectRatio="none">
          <defs>
            <pattern id="grid" width="20" height="20" patternUnits="userSpaceOnUse">
              <path d="M 20 0 L 0 0 0 20" fill="none" stroke="rgba(32, 45, 68, 0.4)" strokeWidth="0.5" />
            </pattern>
            {/* Heatmap gradient */}
            <radialGradient id="heatGradient" cx="50%" cy="50%" r="50%">
              <stop offset="0%" stopColor="rgba(255, 55, 86, 0.8)" />
              <stop offset="50%" stopColor="rgba(255, 140, 0, 0.4)" />
              <stop offset="100%" stopColor="rgba(255, 200, 0, 0)" />
            </radialGradient>
          </defs>
          <rect width="100%" height="100%" fill="url(#grid)" />

          {/* Connection lines */}
          {connections.map((conn, idx) => {
            const from = toSvgCoords(conn.from.lat, conn.from.lng);
            const to = toSvgCoords(conn.to.lat, conn.to.lng);
            return (
              <line
                key={idx}
                x1={`${from.x}%`}
                y1={`${from.y}%`}
                x2={`${to.x}%`}
                y2={`${to.y}%`}
                stroke={conn.voltage === "220kV" ? "rgba(100, 140, 255, 0.3)" : "rgba(0, 240, 255, 0.2)"}
                strokeWidth={conn.voltage === "220kV" ? 2 : 1}
                strokeDasharray={conn.voltage === "220kV" ? "none" : "4 2"}
              />
            );
          })}

          {/* Heatmap circles (when in heatmap mode) */}
          {mapView === "heatmap" &&
            locations.map((loc) => {
              const { x, y } = toSvgCoords(loc.lat, loc.lng);
              const radius = 15 + loc.riskScore * 25;
              return (
                <circle
                  key={`heat-${loc.id}`}
                  cx={`${x}%`}
                  cy={`${y}%`}
                  r={radius}
                  fill={getRiskColor(loc.riskLevel, 0.4)}
                  className="animate-pulse"
                  style={{ animationDuration: `${2 + Math.random()}s` }}
                />
              );
            })}

          {/* Location markers */}
          {locations.map((loc) => {
            const { x, y } = toSvgCoords(loc.lat, loc.lng);
            const isSelected = selectedLocation === loc.id;
            const markerSize = isSelected ? 12 : 8;

            return (
              <g
                key={loc.id}
                onClick={() => handleLocationClick(loc)}
                style={{ cursor: "pointer" }}
              >
                {/* Risk aura */}
                <circle
                  cx={`${x}%`}
                  cy={`${y}%`}
                  r={markerSize + 6}
                  fill={getRiskColor(loc.riskLevel, 0.2)}
                  className={isSelected ? "animate-ping" : ""}
                />

                {/* Main marker */}
                <circle
                  cx={`${x}%`}
                  cy={`${y}%`}
                  r={markerSize}
                  fill={getSubstationColor(loc.substationType)}
                  stroke={isSelected ? "#fff" : "rgba(255,255,255,0.3)"}
                  strokeWidth={isSelected ? 2 : 1}
                />

                {/* Risk indicator dot */}
                <circle
                  cx={`${x + 1.5}%`}
                  cy={`${y - 1.5}%`}
                  r={4}
                  fill={getRiskColor(loc.riskLevel)}
                  stroke="#0e1420"
                  strokeWidth={1}
                />

                {/* Alert count badge */}
                {loc.alerts > 0 && (
                  <>
                    <circle cx={`${x + 2}%`} cy={`${y + 2}%`} r={6} fill="#ff3756" />
                    <text
                      x={`${x + 2}%`}
                      y={`${y + 2}%`}
                      textAnchor="middle"
                      dominantBaseline="central"
                      fill="#fff"
                      fontSize="8"
                      fontWeight="bold"
                    >
                      {loc.alerts}
                    </text>
                  </>
                )}
              </g>
            );
          })}
        </svg>

        {/* Hover tooltip */}
        {selectedLocation && (
          <div className="absolute top-4 right-4 w-56 bg-grid-panel/95 backdrop-blur border border-grid-border/50 rounded-xl p-4 shadow-xl z-10">
            {(() => {
              const loc = locations.find((l) => l.id === selectedLocation);
              if (!loc) return null;
              return (
                <>
                  <div className="flex items-center justify-between mb-3">
                    <span className="text-xs font-mono text-grid-muted">{loc.id}</span>
                    <RiskLevelBadge level={loc.riskLevel} />
                  </div>
                  <div className="text-sm font-semibold text-grid-text mb-3">{loc.name}</div>
                  <div className="space-y-2 text-xs">
                    <div className="flex justify-between">
                      <span className="text-grid-muted">类型</span>
                      <span className="text-grid-text capitalize">
                        {loc.substationType === "transmission"
                          ? "输电站"
                          : loc.substationType === "distribution"
                          ? "配电站"
                          : "发电站"}
                      </span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-grid-muted">容量</span>
                      <span className="text-grid-text">{loc.capacity} MVA</span>
                    </div>
                    <div className="flex justify-between items-center">
                      <span className="text-grid-muted">负载率</span>
                      <span
                        className={`font-mono ${
                          loc.currentLoad / loc.capacity > 0.9
                            ? "text-red-400"
                            : loc.currentLoad / loc.capacity > 0.7
                            ? "text-orange-400"
                            : "text-green-400"
                        }`}
                      >
                        {((loc.currentLoad / loc.capacity) * 100).toFixed(1)}%
                      </span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-grid-muted">风险评分</span>
                      <span
                        className={`font-mono font-bold ${
                          loc.riskScore > 0.7
                            ? "text-red-400"
                            : loc.riskScore > 0.5
                            ? "text-orange-400"
                            : loc.riskScore > 0.3
                            ? "text-yellow-400"
                            : "text-green-400"
                        }`}
                      >
                        {(loc.riskScore * 100).toFixed(0)}%
                      </span>
                    </div>
                    {loc.alerts > 0 && (
                      <div className="flex justify-between items-center pt-2 border-t border-grid-border/30">
                        <span className="text-red-400 flex items-center gap-1">
                          <AlertTriangle className="w-3 h-3" />
                          活跃告警
                        </span>
                        <span className="text-red-400 font-bold">{loc.alerts}</span>
                      </div>
                    )}
                  </div>
                </>
              );
            })()}
          </div>
        )}
      </div>

      {/* Legend */}
      <div className="flex flex-wrap items-center justify-between gap-4 text-xs">
        <div className="flex items-center gap-4">
          <span className="text-grid-muted font-medium">站点类型:</span>
          <div className="flex items-center gap-1.5">
            <div className="w-3 h-3 rounded-full" style={{ background: "rgb(100, 140, 255)" }} />
            <span className="text-grid-muted">输电站</span>
          </div>
          <div className="flex items-center gap-1.5">
            <div className="w-3 h-3 rounded-full" style={{ background: "rgb(0, 240, 255)" }} />
            <span className="text-grid-muted">配电站</span>
          </div>
          <div className="flex items-center gap-1.5">
            <div className="w-3 h-3 rounded-full" style={{ background: "rgb(180, 140, 255)" }} />
            <span className="text-grid-muted">发电站</span>
          </div>
        </div>
        <div className="flex items-center gap-4">
          <span className="text-grid-muted font-medium">风险等级:</span>
          <div className="flex items-center gap-1.5">
            <div className="w-3 h-3 rounded-full" style={{ background: getRiskColor("critical") }} />
            <span className="text-grid-muted">严重</span>
          </div>
          <div className="flex items-center gap-1.5">
            <div className="w-3 h-3 rounded-full" style={{ background: getRiskColor("high") }} />
            <span className="text-grid-muted">高</span>
          </div>
          <div className="flex items-center gap-1.5">
            <div className="w-3 h-3 rounded-full" style={{ background: getRiskColor("medium") }} />
            <span className="text-grid-muted">中</span>
          </div>
          <div className="flex items-center gap-1.5">
            <div className="w-3 h-3 rounded-full" style={{ background: getRiskColor("low") }} />
            <span className="text-grid-muted">低</span>
          </div>
        </div>
      </div>

      {/* Risk summary by region */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
        {["critical", "high", "medium", "low"].map((level) => {
          const count = locations.filter((l) => l.riskLevel === level).length;
          const levelLabels: Record<string, string> = {
            critical: "严重",
            high: "高",
            medium: "中",
            low: "低",
          };
          return (
            <div
              key={level}
              className="p-3 rounded-lg bg-grid-surface/40 border border-grid-border/40"
            >
              <div className="flex items-center justify-between">
                <span className="text-xs text-grid-muted">{levelLabels[level]}风险站点</span>
                <div
                  className="w-2 h-2 rounded-full"
                  style={{ background: getRiskColor(level as RiskLevel) }}
                />
              </div>
              <div
                className="text-2xl font-display font-bold mt-1"
                style={{ color: getRiskColor(level as RiskLevel) }}
              >
                {count}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};

const LoadingBar = ({
  loading,
  showLabel = true,
}: {
  loading: number;
  showLabel?: boolean;
}) => {
  const percentage = loading * 100;
  const color =
    percentage >= 100
      ? "bg-red-500"
      : percentage >= 80
        ? "bg-orange-500"
        : percentage >= 60
          ? "bg-yellow-500"
          : "bg-green-500";
  const glowColor =
    percentage >= 100
      ? "shadow-red-500/50"
      : percentage >= 80
        ? "shadow-orange-500/50"
        : percentage >= 60
          ? "shadow-yellow-500/50"
          : "shadow-green-500/50";

  return (
    <div className="flex items-center gap-2">
      <div className="flex-1 h-2 bg-grid-border/30 rounded-full overflow-hidden">
        <div
          className={`h-full rounded-full ${color} shadow-lg ${glowColor} transition-all duration-500`}
          style={{ width: `${Math.min(percentage, 100)}%` }}
        />
      </div>
      {showLabel && (
        <span
          className={`text-xs font-mono w-12 text-right ${
            percentage >= 100
              ? "text-red-400"
              : percentage >= 80
                ? "text-orange-400"
                : "text-grid-muted"
          }`}
        >
          {percentage.toFixed(0)}%
        </span>
      )}
    </div>
  );
};

// ============================================
// Main Component
// ============================================

export const RiskAssessment = () => {
  const { t } = useTranslation("riskAssessment");

  // State
  const [busResults, setBusResults] = useState<BusResult[]>([]);
  const [branchResults, setBranchResults] = useState<BranchResult[]>([]);
  const [contingencies, setContingencies] = useState<ContingencyResult[]>([]);
  const [safetyRules, setSafetyRules] = useState<SafetyRule[]>([]);
  const [riskFactors, setRiskFactors] = useState<RiskFactor[]>([]);
  const [geoLocations, setGeoLocations] = useState<GeoLocation[]>([]);
  const [isCalculating, setIsCalculating] = useState(false);
  const [lastCalculation, setLastCalculation] = useState<Date | null>(null);
  const [selectedContingency, setSelectedContingency] =
    useState<ContingencyResult | null>(null);
  const [activeTab, setActiveTab] = useState<
    "powerflow" | "contingency" | "heatmap" | "geomap" | "rules"
  >("powerflow");
  const [severityFilter, setSeverityFilter] = useState<RiskLevel | "all">(
    "all"
  );

  // Initialize data
  useEffect(() => {
    setBusResults(generateMockBusResults());
    setBranchResults(generateMockBranchResults());
    setContingencies(generateMockContingencies());
    setSafetyRules(generateMockSafetyRules());
    setRiskFactors(generateMockRiskFactors());
    setGeoLocations(generateMockGeoLocations());
    setLastCalculation(new Date());
  }, []);

  // Run power flow calculation
  const runPowerFlow = useCallback(() => {
    setIsCalculating(true);
    setTimeout(() => {
      setBusResults(generateMockBusResults());
      setBranchResults(generateMockBranchResults());
      setContingencies(generateMockContingencies());
      setRiskFactors(generateMockRiskFactors());
      setLastCalculation(new Date());
      setIsCalculating(false);
    }, 2000);
  }, []);

  // Summary statistics
  const summary = useMemo(() => {
    const criticalCount = contingencies.filter(
      (c) => c.severity === "critical"
    ).length;
    const highCount = contingencies.filter((c) => c.severity === "high").length;
    const violationCount = contingencies.reduce(
      (acc, c) => acc + c.violations.length,
      0
    );
    const avgLoading =
      branchResults.length > 0
        ? branchResults.reduce((acc, b) => acc + b.loading, 0) /
          branchResults.length
        : 0;
    const maxLoading =
      branchResults.length > 0
        ? Math.max(...branchResults.map((b) => b.loading))
        : 0;
    const riskScore =
      riskFactors.length > 0
        ? riskFactors.reduce((acc, f) => acc + f.score, 0) / riskFactors.length
        : 0;

    return {
      criticalCount,
      highCount,
      violationCount,
      avgLoading,
      maxLoading,
      riskScore,
    };
  }, [contingencies, branchResults, riskFactors]);

  // Filtered contingencies
  const filteredContingencies = useMemo(() => {
    if (severityFilter === "all") return contingencies;
    return contingencies.filter((c) => c.severity === severityFilter);
  }, [contingencies, severityFilter]);

  // Power flow chart options
  const powerFlowChartOption = useMemo(
    () => ({
      backgroundColor: "transparent",
      tooltip: {
        trigger: "axis",
        backgroundColor: "rgba(14, 20, 32, 0.95)",
        borderColor: "rgba(0, 240, 255, 0.3)",
        textStyle: { color: "#ebf5ff", fontFamily: "Exo 2" },
      },
      legend: {
        data: ["有功潮流", "负载率"],
        textStyle: { color: "rgba(120, 140, 165, 0.9)", fontFamily: "Exo 2" },
        top: 10,
      },
      grid: {
        left: "3%",
        right: "4%",
        bottom: "3%",
        top: 50,
        containLabel: true,
      },
      xAxis: {
        type: "category",
        data: branchResults.map((b) => b.branchName),
        axisLabel: {
          color: "rgba(120, 140, 165, 0.8)",
          fontFamily: "JetBrains Mono",
          fontSize: 10,
          rotate: 30,
        },
        axisLine: { lineStyle: { color: "rgba(32, 45, 68, 0.8)" } },
      },
      yAxis: [
        {
          type: "value",
          name: "MW",
          nameTextStyle: {
            color: "rgba(120, 140, 165, 0.8)",
            fontFamily: "JetBrains Mono",
          },
          axisLabel: {
            color: "rgba(120, 140, 165, 0.8)",
            fontFamily: "JetBrains Mono",
          },
          axisLine: { lineStyle: { color: "rgba(32, 45, 68, 0.8)" } },
          splitLine: { lineStyle: { color: "rgba(32, 45, 68, 0.4)" } },
        },
        {
          type: "value",
          name: "负载率",
          max: 1.2,
          axisLabel: {
            color: "rgba(120, 140, 165, 0.8)",
            fontFamily: "JetBrains Mono",
            formatter: (v: number) => `${(v * 100).toFixed(0)}%`,
          },
          axisLine: { lineStyle: { color: "rgba(32, 45, 68, 0.8)" } },
          splitLine: { show: false },
        },
      ],
      series: [
        {
          name: "有功潮流",
          type: "bar",
          data: branchResults.map((b) => b.pFlow.toFixed(1)),
          itemStyle: {
            color: {
              type: "linear",
              x: 0,
              y: 0,
              x2: 0,
              y2: 1,
              colorStops: [
                { offset: 0, color: "rgba(0, 240, 255, 0.8)" },
                { offset: 1, color: "rgba(0, 160, 180, 0.6)" },
              ],
            },
            borderRadius: [4, 4, 0, 0],
          },
        },
        {
          name: "负载率",
          type: "line",
          yAxisIndex: 1,
          data: branchResults.map((b) => b.loading.toFixed(3)),
          lineStyle: { color: "#ff6b8a", width: 2 },
          itemStyle: { color: "#ff6b8a" },
          symbol: "circle",
          symbolSize: 6,
          markLine: {
            silent: true,
            lineStyle: { color: "#ff3756", type: "dashed" },
            data: [{ yAxis: 1.0, label: { formatter: "限值100%" } }],
          },
        },
      ],
    }),
    [branchResults]
  );

  // Risk heatmap chart options
  const riskHeatmapOption = useMemo(() => {
    const regions = ["区域A", "区域B", "区域C", "区域D"];
    const metrics = ["电压", "负载", "稳定性", "N-1"];
    const data: Array<[number, number, number]> = [];

    regions.forEach((_, ri) => {
      metrics.forEach((_, mi) => {
        data.push([mi, ri, Math.random() * 0.8 + 0.1]);
      });
    });

    return {
      backgroundColor: "transparent",
      tooltip: {
        position: "top",
        backgroundColor: "rgba(14, 20, 32, 0.95)",
        borderColor: "rgba(0, 240, 255, 0.3)",
        textStyle: { color: "#ebf5ff", fontFamily: "Exo 2" },
        formatter: (params: { value: number[] }) => {
          const [mi, ri, value] = params.value;
          return `${regions[ri]} - ${metrics[mi]}<br/>风险值: ${(value * 100).toFixed(0)}%`;
        },
      },
      grid: {
        left: "15%",
        right: "10%",
        top: "10%",
        bottom: "15%",
      },
      xAxis: {
        type: "category",
        data: metrics,
        axisLabel: {
          color: "rgba(120, 140, 165, 0.8)",
          fontFamily: "JetBrains Mono",
          fontSize: 11,
        },
        axisLine: { lineStyle: { color: "rgba(32, 45, 68, 0.8)" } },
        splitArea: { show: true },
      },
      yAxis: {
        type: "category",
        data: regions,
        axisLabel: {
          color: "rgba(120, 140, 165, 0.8)",
          fontFamily: "Exo 2",
          fontSize: 11,
        },
        axisLine: { lineStyle: { color: "rgba(32, 45, 68, 0.8)" } },
        splitArea: { show: true },
      },
      visualMap: {
        min: 0,
        max: 1,
        calculable: true,
        orient: "horizontal",
        left: "center",
        bottom: "0%",
        textStyle: { color: "rgba(120, 140, 165, 0.8)" },
        inRange: {
          color: [
            "#00ff91",
            "#7fff00",
            "#ffc800",
            "#ff8c00",
            "#ff3756",
          ],
        },
      },
      series: [
        {
          name: "风险热力图",
          type: "heatmap",
          data: data,
          label: {
            show: true,
            color: "#fff",
            fontFamily: "JetBrains Mono",
            fontSize: 11,
            formatter: (params: { value: number[] }) =>
              `${(params.value[2] * 100).toFixed(0)}%`,
          },
          emphasis: {
            itemStyle: { shadowBlur: 10, shadowColor: "rgba(0, 0, 0, 0.5)" },
          },
        },
      ],
    };
  }, []);

  // Voltage profile chart
  const voltageProfileOption = useMemo(
    () => ({
      backgroundColor: "transparent",
      tooltip: {
        trigger: "axis",
        backgroundColor: "rgba(14, 20, 32, 0.95)",
        borderColor: "rgba(0, 240, 255, 0.3)",
        textStyle: { color: "#ebf5ff", fontFamily: "Exo 2" },
      },
      grid: {
        left: "3%",
        right: "4%",
        bottom: "3%",
        top: 30,
        containLabel: true,
      },
      xAxis: {
        type: "category",
        data: busResults.map((b) => b.busName),
        axisLabel: {
          color: "rgba(120, 140, 165, 0.8)",
          fontFamily: "JetBrains Mono",
          fontSize: 10,
          rotate: 30,
        },
        axisLine: { lineStyle: { color: "rgba(32, 45, 68, 0.8)" } },
      },
      yAxis: {
        type: "value",
        name: "p.u.",
        min: 0.9,
        max: 1.1,
        axisLabel: {
          color: "rgba(120, 140, 165, 0.8)",
          fontFamily: "JetBrains Mono",
        },
        axisLine: { lineStyle: { color: "rgba(32, 45, 68, 0.8)" } },
        splitLine: { lineStyle: { color: "rgba(32, 45, 68, 0.4)" } },
      },
      series: [
        {
          type: "bar",
          data: busResults.map((b) => ({
            value: b.voltage.toFixed(4),
            itemStyle: {
              color:
                b.voltage < 0.95 || b.voltage > 1.05
                  ? "#ff3756"
                  : b.voltage < 0.97 || b.voltage > 1.03
                    ? "#ffc800"
                    : "#00ff91",
              borderRadius: [4, 4, 0, 0],
            },
          })),
          markLine: {
            silent: true,
            lineStyle: { type: "dashed" },
            data: [
              {
                yAxis: 0.95,
                lineStyle: { color: "#ffc800" },
                label: { formatter: "下限95%", color: "#ffc800" },
              },
              {
                yAxis: 1.05,
                lineStyle: { color: "#ffc800" },
                label: { formatter: "上限105%", color: "#ffc800" },
              },
            ],
          },
        },
      ],
    }),
    [busResults]
  );

  return (
    <div className="space-y-6 animate-[fadeIn_0.5s_ease-out]">
      {/* Header */}
      <PageHeader
        icon={<Shield className="w-6 h-6" />}
        title={t("title")}
        subtitle={t("subtitle")}
        platform="isdp"
        actions={
          <div className="flex items-center gap-3">
            {lastCalculation && (
              <div className="flex items-center gap-2 text-xs text-grid-muted">
                <Clock className="w-4 h-4" />
                {lastCalculation.toLocaleTimeString()}
              </div>
            )}
            <button
              onClick={() => {
                const reportData = {
                  timestamp: new Date().toISOString(),
                  summary,
                  busResults,
                  branchResults,
                  contingencies,
                };
                const blob = new Blob(
                  [JSON.stringify(reportData, null, 2)],
                  { type: "application/json" }
                );
                const url = URL.createObjectURL(blob);
                const a = document.createElement("a");
                a.href = url;
                a.download = `risk_assessment_report_${new Date().toISOString().split("T")[0]}.json`;
                document.body.appendChild(a);
                a.click();
                document.body.removeChild(a);
                URL.revokeObjectURL(url);
              }}
              className="btn-secondary flex items-center gap-2"
            >
              <Download className="w-4 h-4" />
            </button>
            <button
              onClick={runPowerFlow}
              disabled={isCalculating}
              className="btn-primary flex items-center gap-2"
            >
              {isCalculating ? (
                <>
                  <RotateCcw className="w-4 h-4 animate-spin" />
                  {t("analyzing")}
                </>
              ) : (
                <>
                  <Play className="w-4 h-4" />
                  {t("runAnalysis")}
                </>
              )}
            </button>
          </div>
        }
      />

      {/* Summary Metrics */}
      <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-6 gap-4">
        <MetricCard
          icon={AlertTriangle}
          label="严重风险事件"
          value={summary.criticalCount}
          color="danger"
        />
        <MetricCard
          icon={FileWarning}
          label="高风险事件"
          value={summary.highCount}
          color="warning"
        />
        <MetricCard
          icon={XCircle}
          label="越限告警"
          value={summary.violationCount}
          color={summary.violationCount > 0 ? "danger" : "success"}
        />
        <MetricCard
          icon={Gauge}
          label="平均负载率"
          value={(summary.avgLoading * 100).toFixed(1)}
          unit="%"
          color={summary.avgLoading > 0.8 ? "warning" : "success"}
        />
        <MetricCard
          icon={Activity}
          label="最大负载率"
          value={(summary.maxLoading * 100).toFixed(1)}
          unit="%"
          color={summary.maxLoading > 1 ? "danger" : summary.maxLoading > 0.8 ? "warning" : "success"}
        />
        <MetricCard
          icon={Shield}
          label="综合风险评分"
          value={(summary.riskScore * 100).toFixed(0)}
          unit="%"
          color={
            summary.riskScore > 0.7
              ? "danger"
              : summary.riskScore > 0.5
                ? "warning"
                : "success"
          }
        />
      </div>

      {/* Tab Navigation */}
      <div className="flex items-center gap-2 p-1 bg-grid-surface/50 rounded-xl border border-grid-border/40">
        {[
          { id: "powerflow", label: "潮流结果", icon: Zap },
          { id: "contingency", label: "N-1分析", icon: Network },
          { id: "heatmap", label: "风险热力图", icon: Target },
          { id: "geomap", label: "地理分布图", icon: MapPin },
          { id: "rules", label: "安全规则", icon: CheckCircle },
        ].map((tab) => (
          <button
            key={tab.id}
            onClick={() =>
              setActiveTab(tab.id as typeof activeTab)
            }
            className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-all ${
              activeTab === tab.id
                ? "bg-grid-accent/20 text-grid-accent border border-grid-accent/30"
                : "text-grid-muted hover:text-grid-text hover:bg-grid-panel/50"
            }`}
          >
            <tab.icon className="w-4 h-4" />
            {tab.label}
          </button>
        ))}
      </div>

      {/* Main Content */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left Panel - Charts */}
        <div className="lg:col-span-2 space-y-6">
          {activeTab === "powerflow" && (
            <>
              {/* Power Flow Chart */}
              <div className="panel p-5">
                <h3 className="text-sm font-semibold text-grid-text mb-4 flex items-center gap-2">
                  <Zap className="w-4 h-4 text-grid-accent" />
                  支路潮流分布
                </h3>
                <ReactECharts
                  option={powerFlowChartOption}
                  style={{ height: "320px" }}
                  opts={{ renderer: "canvas" }}
                />
              </div>

              {/* Voltage Profile */}
              <div className="panel p-5">
                <h3 className="text-sm font-semibold text-grid-text mb-4 flex items-center gap-2">
                  <Activity className="w-4 h-4 text-yellow-400" />
                  节点电压分布
                </h3>
                <ReactECharts
                  option={voltageProfileOption}
                  style={{ height: "280px" }}
                  opts={{ renderer: "canvas" }}
                />
              </div>
            </>
          )}

          {activeTab === "contingency" && (
            <div className="panel p-5">
              <div className="flex items-center justify-between mb-4">
                <h3 className="text-sm font-semibold text-grid-text flex items-center gap-2">
                  <Network className="w-4 h-4 text-grid-accent" />
                  N-1 预想事故分析
                </h3>
                <div className="flex items-center gap-2">
                  <Filter className="w-4 h-4 text-grid-muted" />
                  <select
                    value={severityFilter}
                    onChange={(e) =>
                      setSeverityFilter(e.target.value as RiskLevel | "all")
                    }
                    className="input-sm bg-grid-surface border-grid-border/50 text-sm"
                  >
                    <option value="all">全部等级</option>
                    <option value="critical">严重</option>
                    <option value="high">高</option>
                    <option value="medium">中</option>
                    <option value="low">低</option>
                  </select>
                </div>
              </div>

              <div className="space-y-3">
                {filteredContingencies.map((c) => (
                  <div
                    key={c.contingencyId}
                    onClick={() => setSelectedContingency(c)}
                    className={`p-4 rounded-xl border transition-all cursor-pointer ${
                      selectedContingency?.contingencyId === c.contingencyId
                        ? "bg-grid-accent/10 border-grid-accent/40"
                        : "bg-grid-surface/50 border-grid-border/40 hover:border-grid-border"
                    }`}
                  >
                    <div className="flex items-center justify-between mb-2">
                      <div className="flex items-center gap-3">
                        <span className="text-xs font-mono text-grid-muted">
                          {c.contingencyId}
                        </span>
                        <span className="text-sm font-medium text-grid-text">
                          {c.description}
                        </span>
                      </div>
                      <div className="flex items-center gap-2">
                        <RiskLevelBadge level={c.severity} />
                        <ChevronRight className="w-4 h-4 text-grid-muted" />
                      </div>
                    </div>

                    {c.violations.length > 0 && (
                      <div className="flex flex-wrap gap-2 mt-2">
                        {c.violations.map((v, vi) => (
                          <div
                            key={vi}
                            className="flex items-center gap-1.5 px-2 py-1 rounded bg-red-500/10 border border-red-500/30 text-xs"
                          >
                            <ViolationIcon type={v.type} />
                            <span className="text-red-400">{v.element}</span>
                            <span className="text-grid-muted">
                              {(v.value * 100).toFixed(0)}%
                            </span>
                          </div>
                        ))}
                      </div>
                    )}

                    {c.loadingChanges.length > 0 && (
                      <div className="mt-3 space-y-2">
                        {c.loadingChanges.slice(0, 2).map((lc) => (
                          <div
                            key={lc.branchId}
                            className="flex items-center gap-3"
                          >
                            <span className="text-xs text-grid-muted w-24 truncate">
                              {lc.branchName}
                            </span>
                            <div className="flex-1">
                              <LoadingBar loading={lc.afterLoading} />
                            </div>
                            <span
                              className={`text-xs font-mono ${
                                lc.change > 0.3
                                  ? "text-red-400"
                                  : "text-yellow-400"
                              }`}
                            >
                              +{(lc.change * 100).toFixed(0)}%
                            </span>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}

          {activeTab === "heatmap" && (
            <div className="panel p-5">
              <h3 className="text-sm font-semibold text-grid-text mb-4 flex items-center gap-2">
                <Target className="w-4 h-4 text-orange-400" />
                区域风险热力图
              </h3>
              <ReactECharts
                option={riskHeatmapOption}
                style={{ height: "400px" }}
                opts={{ renderer: "canvas" }}
              />
            </div>
          )}

          {activeTab === "geomap" && (
            <div className="panel p-5">
              <h3 className="text-sm font-semibold text-grid-text mb-4 flex items-center gap-2">
                <MapPin className="w-4 h-4 text-grid-accent" />
                变电站地理分布与风险态势
              </h3>
              <GeographicHeatmap
                locations={geoLocations}
                onLocationSelect={(loc) => {
                  console.log("Selected location:", loc);
                }}
              />
            </div>
          )}

          {activeTab === "rules" && (
            <div className="panel p-5">
              <h3 className="text-sm font-semibold text-grid-text mb-4 flex items-center gap-2">
                <CheckCircle className="w-4 h-4 text-green-400" />
                安全校验规则
              </h3>
              <div className="space-y-3">
                {safetyRules.map((rule) => (
                  <div
                    key={rule.id}
                    className={`p-4 rounded-xl border transition-all ${
                      rule.enabled
                        ? "bg-grid-surface/50 border-grid-border/40"
                        : "bg-grid-surface/20 border-grid-border/20 opacity-60"
                    }`}
                  >
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-3">
                        <div
                          className={`w-2 h-2 rounded-full ${
                            rule.enabled ? "bg-green-400" : "bg-grid-muted"
                          }`}
                        />
                        <span className="text-sm font-medium text-grid-text">
                          {rule.name}
                        </span>
                        <span className="px-2 py-0.5 text-xs rounded bg-grid-border/30 text-grid-muted">
                          {rule.category}
                        </span>
                      </div>
                      <label className="relative inline-flex items-center cursor-pointer">
                        <input
                          type="checkbox"
                          checked={rule.enabled}
                          onChange={() => {
                            setSafetyRules((rules) =>
                              rules.map((r) =>
                                r.id === rule.id
                                  ? { ...r, enabled: !r.enabled }
                                  : r
                              )
                            );
                          }}
                          className="sr-only peer"
                        />
                        <div className="w-9 h-5 bg-grid-border/50 peer-focus:outline-none rounded-full peer peer-checked:after:translate-x-full rtl:peer-checked:after:-translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:start-[2px] after:bg-white after:rounded-full after:h-4 after:w-4 after:transition-all peer-checked:bg-grid-accent"></div>
                      </label>
                    </div>
                    <p className="text-xs text-grid-muted mt-2">
                      {rule.description}
                    </p>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Right Panel - Details & Risk Factors */}
        <div className="space-y-6">
          {/* Risk Factors */}
          <div className="panel p-5">
            <h3 className="text-sm font-semibold text-grid-text mb-4 flex items-center gap-2">
              <AlertTriangle className="w-4 h-4 text-orange-400" />
              风险因素分析
            </h3>
            <div className="space-y-4">
              {riskFactors.map((factor, idx) => (
                <div
                  key={idx}
                  className="p-3 rounded-lg bg-grid-surface/50 border border-grid-border/40"
                >
                  <div className="flex items-center justify-between mb-2">
                    <span className="text-sm font-medium text-grid-text">
                      {factor.name}
                    </span>
                    <RiskLevelBadge level={factor.level} />
                  </div>
                  <p className="text-xs text-grid-muted mb-2">
                    {factor.description}
                  </p>
                  <div className="flex items-center gap-2">
                    <div className="flex-1 h-1.5 bg-grid-border/30 rounded-full overflow-hidden">
                      <div
                        className={`h-full rounded-full transition-all ${
                          factor.score > 0.7
                            ? "bg-red-500"
                            : factor.score > 0.5
                              ? "bg-orange-500"
                              : factor.score > 0.3
                                ? "bg-yellow-500"
                                : "bg-green-500"
                        }`}
                        style={{ width: `${factor.score * 100}%` }}
                      />
                    </div>
                    <span className="text-xs font-mono text-grid-muted">
                      {(factor.score * 100).toFixed(0)}%
                    </span>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Branch Loading Table */}
          <div className="panel p-5">
            <h3 className="text-sm font-semibold text-grid-text mb-4 flex items-center gap-2">
              <Activity className="w-4 h-4 text-grid-accent" />
              支路负载率排名
            </h3>
            <div className="space-y-2">
              {[...branchResults]
                .sort((a, b) => b.loading - a.loading)
                .slice(0, 6)
                .map((branch, idx) => (
                  <div
                    key={branch.branchId}
                    className="flex items-center gap-3 p-2 rounded-lg bg-grid-surface/30"
                  >
                    <span
                      className={`w-5 h-5 flex items-center justify-center rounded text-xs font-bold ${
                        idx === 0
                          ? "bg-red-500/20 text-red-400"
                          : idx === 1
                            ? "bg-orange-500/20 text-orange-400"
                            : idx === 2
                              ? "bg-yellow-500/20 text-yellow-400"
                              : "bg-grid-border/30 text-grid-muted"
                      }`}
                    >
                      {idx + 1}
                    </span>
                    <div className="flex-1 min-w-0">
                      <div className="text-xs font-medium text-grid-text truncate">
                        {branch.branchName}
                      </div>
                      <LoadingBar loading={branch.loading} showLabel={false} />
                    </div>
                    <span
                      className={`text-xs font-mono ${
                        branch.loading >= 1
                          ? "text-red-400"
                          : branch.loading >= 0.8
                            ? "text-orange-400"
                            : "text-grid-muted"
                      }`}
                    >
                      {(branch.loading * 100).toFixed(1)}%
                    </span>
                  </div>
                ))}
            </div>
          </div>

          {/* Selected Contingency Detail */}
          {selectedContingency && (
            <div className="panel p-5 border-l-2 border-l-grid-accent">
              <div className="flex items-center justify-between mb-4">
                <h3 className="text-sm font-semibold text-grid-text flex items-center gap-2">
                  <Info className="w-4 h-4 text-grid-accent" />
                  事故详情
                </h3>
                <button
                  onClick={() => setSelectedContingency(null)}
                  className="text-xs text-grid-muted hover:text-grid-text"
                >
                  关闭
                </button>
              </div>

              <div className="space-y-4">
                <div>
                  <div className="text-xs text-grid-muted mb-1">事故描述</div>
                  <div className="text-sm text-grid-text">
                    {selectedContingency.description}
                  </div>
                </div>

                <div>
                  <div className="text-xs text-grid-muted mb-1">严重程度</div>
                  <RiskLevelBadge level={selectedContingency.severity} />
                </div>

                {selectedContingency.violations.length > 0 && (
                  <div>
                    <div className="text-xs text-grid-muted mb-2">越限告警</div>
                    <div className="space-y-2">
                      {selectedContingency.violations.map((v, vi) => (
                        <div
                          key={vi}
                          className="p-2 rounded bg-red-500/10 border border-red-500/20"
                        >
                          <div className="flex items-center gap-2 mb-1">
                            <ViolationIcon type={v.type} />
                            <span className="text-xs font-medium text-red-400">
                              {v.type === "voltage"
                                ? "电压越限"
                                : v.type === "thermal"
                                  ? "热稳定越限"
                                  : "稳定性越限"}
                            </span>
                          </div>
                          <div className="text-xs text-grid-muted">
                            {v.element}: {(v.value * 100).toFixed(1)}% (限值:{" "}
                            {(v.limit * 100).toFixed(0)}%)
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {selectedContingency.loadingChanges.length > 0 && (
                  <div>
                    <div className="text-xs text-grid-muted mb-2">
                      负载率变化
                    </div>
                    <div className="space-y-2">
                      {selectedContingency.loadingChanges.map((lc) => (
                        <div
                          key={lc.branchId}
                          className="p-2 rounded bg-grid-surface/50"
                        >
                          <div className="text-xs text-grid-text mb-1">
                            {lc.branchName}
                          </div>
                          <div className="flex items-center gap-2 text-xs">
                            <span className="text-grid-muted">
                              {(lc.beforeLoading * 100).toFixed(0)}%
                            </span>
                            <ChevronRight className="w-3 h-3 text-grid-muted" />
                            <span
                              className={
                                lc.afterLoading >= 1
                                  ? "text-red-400"
                                  : "text-orange-400"
                              }
                            >
                              {(lc.afterLoading * 100).toFixed(0)}%
                            </span>
                            <span className="text-red-400 font-mono">
                              (+{(lc.change * 100).toFixed(0)}%)
                            </span>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default RiskAssessment;
