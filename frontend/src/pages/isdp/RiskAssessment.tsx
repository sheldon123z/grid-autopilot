// ============================================
// RiskAssessment - ISDP Risk Analysis Dashboard (Sci-Fi Edition)
// ============================================
// Design System: Electric Control Room v3.0
// Platform Color: ISDP Purple (#a78bfa)
// Features: Animated gauges, risk heatmaps, glowing effects
// ============================================

import React, { useState, useEffect, useMemo, useCallback, memo } from "react";
import { motion, AnimatePresence } from "framer-motion";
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
  ChevronDown,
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
import { AnimatedGrid } from "../../components/effects";
import { useMobile } from "../../hooks/useMobile";

// ============================================
// ISDP Theme Colors
// ============================================
const ISDP_COLORS = {
  primary: "#a78bfa",
  primaryGlow: "rgba(167, 139, 250, 0.6)",
  primaryBg: "rgba(167, 139, 250, 0.1)",
  gradientStart: "#a78bfa",
  gradientEnd: "#8b5cf6",
};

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
// Animation Variants
// ============================================

const containerVariants = {
  hidden: { opacity: 0 },
  visible: {
    opacity: 1,
    transition: { staggerChildren: 0.08 },
  },
};

const itemVariants = {
  hidden: { opacity: 0, y: 20, scale: 0.95 },
  visible: {
    opacity: 1,
    y: 0,
    scale: 1,
    transition: { type: "spring", stiffness: 300, damping: 25 },
  },
};

const pulseVariants = {
  initial: { scale: 1, opacity: 0.8 },
  animate: {
    scale: [1, 1.05, 1],
    opacity: [0.8, 1, 0.8],
    transition: { duration: 2, repeat: Infinity, ease: "easeInOut" },
  },
};

const glowVariants = {
  initial: { boxShadow: "0 0 0px rgba(167, 139, 250, 0)" },
  animate: {
    boxShadow: [
      "0 0 10px rgba(167, 139, 250, 0.3)",
      "0 0 20px rgba(167, 139, 250, 0.5)",
      "0 0 10px rgba(167, 139, 250, 0.3)",
    ],
    transition: { duration: 2, repeat: Infinity, ease: "easeInOut" },
  },
};

// ============================================
// Sub-Components
// ============================================

// Animated Counter Hook
const useAnimatedCounter = (target: number, duration: number = 1000) => {
  const [current, setCurrent] = useState(0);

  useEffect(() => {
    const startTime = Date.now();
    const startValue = current;

    const animate = () => {
      const now = Date.now();
      const elapsed = now - startTime;
      const progress = Math.min(elapsed / duration, 1);

      // Ease out cubic
      const eased = 1 - Math.pow(1 - progress, 3);
      const value = startValue + (target - startValue) * eased;

      setCurrent(value);

      if (progress < 1) {
        requestAnimationFrame(animate);
      }
    };

    requestAnimationFrame(animate);
  }, [target, duration]);

  return current;
};

// Animated Number Display
const AnimatedNumber = memo(function AnimatedNumber({
  value,
  decimals = 0,
  suffix = "",
  className = "",
}: {
  value: number;
  decimals?: number;
  suffix?: string;
  className?: string;
}) {
  const animatedValue = useAnimatedCounter(value, 800);
  return (
    <span className={className}>
      {animatedValue.toFixed(decimals)}
      {suffix}
    </span>
  );
});

// Risk Level Badge with Glow
const RiskLevelBadge = memo(function RiskLevelBadge({
  level,
  size = "default",
}: {
  level: RiskLevel;
  size?: "default" | "large";
}) {
  const config = {
    critical: {
      bg: "bg-red-500/20",
      border: "border-red-500/50",
      text: "text-red-400",
      glow: "shadow-red-500/30",
      label: "严重",
    },
    high: {
      bg: "bg-orange-500/20",
      border: "border-orange-500/50",
      text: "text-orange-400",
      glow: "shadow-orange-500/30",
      label: "高",
    },
    medium: {
      bg: "bg-yellow-500/20",
      border: "border-yellow-500/50",
      text: "text-yellow-400",
      glow: "shadow-yellow-500/30",
      label: "中",
    },
    low: {
      bg: "bg-green-500/20",
      border: "border-green-500/50",
      text: "text-green-400",
      glow: "shadow-green-500/30",
      label: "低",
    },
  };

  const c = config[level];
  const sizeClasses =
    size === "large" ? "px-3 py-1 text-sm" : "px-2 py-0.5 text-xs";

  return (
    <motion.span
      initial={{ scale: 0.8, opacity: 0 }}
      animate={{ scale: 1, opacity: 1 }}
      className={`${sizeClasses} font-mono font-bold uppercase rounded border shadow-lg ${c.bg} ${c.border} ${c.text} ${c.glow}`}
    >
      {c.label}
    </motion.span>
  );
});

// Violation Icon with Animation
const ViolationIcon = memo(function ViolationIcon({
  type,
}: {
  type: ViolationType;
}) {
  const icons = {
    voltage: { Icon: Zap, color: "text-yellow-400" },
    thermal: { Icon: Activity, color: "text-orange-400" },
    stability: { Icon: Target, color: "text-red-400" },
  };

  const { Icon, color } = icons[type];

  return (
    <motion.div
      animate={{ scale: [1, 1.2, 1] }}
      transition={{ duration: 1.5, repeat: Infinity }}
    >
      <Icon className={`w-4 h-4 ${color}`} />
    </motion.div>
  );
});

// Sci-Fi Metric Card with Glow and Animation
const MetricCard = memo(function MetricCard({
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
}) {
  const colorClasses = {
    accent: {
      text: "text-grid-isdp",
      bg: "bg-grid-isdp/10",
      border: "border-grid-isdp/30",
      glow: "shadow-[0_0_15px_rgba(167,139,250,0.2)]",
    },
    success: {
      text: "text-green-400",
      bg: "bg-green-500/10",
      border: "border-green-500/30",
      glow: "shadow-[0_0_15px_rgba(34,197,94,0.2)]",
    },
    warning: {
      text: "text-yellow-400",
      bg: "bg-yellow-500/10",
      border: "border-yellow-500/30",
      glow: "shadow-[0_0_15px_rgba(234,179,8,0.2)]",
    },
    danger: {
      text: "text-red-400",
      bg: "bg-red-500/10",
      border: "border-red-500/30",
      glow: "shadow-[0_0_15px_rgba(239,68,68,0.2)]",
    },
  };

  const c = colorClasses[color];
  const numValue = typeof value === "string" ? parseFloat(value) : value;

  return (
    <motion.div
      variants={itemVariants}
      whileHover={{ scale: 1.02, y: -2 }}
      className={`relative overflow-hidden rounded-xl border ${c.border} ${c.bg} ${c.glow} p-4 backdrop-blur-sm transition-all duration-300`}
    >
      {/* Corner accent */}
      <div
        className={`absolute top-0 right-0 w-16 h-16 ${c.bg} blur-2xl opacity-50`}
      />

      <div className="relative z-10">
        <div className="flex items-center justify-between mb-3">
          <motion.div
            animate={{ rotate: [0, 5, -5, 0] }}
            transition={{ duration: 4, repeat: Infinity }}
            className={`p-2 rounded-lg ${c.bg} border ${c.border}`}
          >
            <Icon className={`w-5 h-5 ${c.text}`} />
          </motion.div>
          {trend && (
            <motion.div
              initial={{ opacity: 0, x: 10 }}
              animate={{ opacity: 1, x: 0 }}
              className={`flex items-center gap-1 text-xs font-mono ${
                trend.positive ? "text-green-400" : "text-red-400"
              }`}
            >
              <TrendingUp
                className={`w-3 h-3 ${!trend.positive ? "rotate-180" : ""}`}
              />
              {trend.value.toFixed(1)}%
            </motion.div>
          )}
        </div>
        <div className={`text-2xl font-display font-bold ${c.text}`}>
          {!isNaN(numValue) ? (
            <AnimatedNumber
              value={numValue}
              decimals={unit === "%" ? 1 : 0}
              suffix={unit ? ` ${unit}` : ""}
            />
          ) : (
            <>
              {value}
              {unit && (
                <span className="text-sm text-grid-muted ml-1">{unit}</span>
              )}
            </>
          )}
        </div>
        <div className="text-xs text-grid-muted font-medium mt-1">{label}</div>
      </div>

      {/* Scanning line effect */}
      <motion.div
        className={`absolute left-0 right-0 h-px ${c.bg}`}
        style={{ background: `linear-gradient(90deg, transparent, ${c.text}, transparent)` }}
        animate={{ top: ["0%", "100%"] }}
        transition={{ duration: 3, repeat: Infinity, ease: "linear" }}
      />
    </motion.div>
  );
});

// Circular Risk Gauge with Glow
const RiskGauge = memo(function RiskGauge({
  value,
  size = 120,
  label,
}: {
  value: number;
  size?: number;
  label: string;
}) {
  const animatedValue = useAnimatedCounter(value * 100, 1200);
  const percentage = animatedValue;

  // Color gradient based on risk level
  const getColor = (val: number) => {
    if (val >= 80) return { stroke: "#ef4444", glow: "rgba(239, 68, 68, 0.5)" };
    if (val >= 60)
      return { stroke: "#f97316", glow: "rgba(249, 115, 22, 0.5)" };
    if (val >= 40)
      return { stroke: "#eab308", glow: "rgba(234, 179, 8, 0.5)" };
    return { stroke: "#22c55e", glow: "rgba(34, 197, 94, 0.5)" };
  };

  const colors = getColor(percentage);
  const radius = (size - 20) / 2;
  const circumference = 2 * Math.PI * radius;
  const strokeDashoffset = circumference - (percentage / 100) * circumference;

  return (
    <motion.div
      initial={{ scale: 0.8, opacity: 0 }}
      animate={{ scale: 1, opacity: 1 }}
      className="relative flex flex-col items-center"
    >
      <svg width={size} height={size} className="transform -rotate-90">
        <defs>
          <filter id="glow-filter">
            <feGaussianBlur stdDeviation="3" result="coloredBlur" />
            <feMerge>
              <feMergeNode in="coloredBlur" />
              <feMergeNode in="SourceGraphic" />
            </feMerge>
          </filter>
        </defs>
        {/* Background track */}
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke="rgba(32, 45, 68, 0.6)"
          strokeWidth="8"
        />
        {/* Progress arc with glow */}
        <motion.circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke={colors.stroke}
          strokeWidth="8"
          strokeLinecap="round"
          strokeDasharray={circumference}
          initial={{ strokeDashoffset: circumference }}
          animate={{ strokeDashoffset }}
          transition={{ duration: 1.2, ease: "easeOut" }}
          filter="url(#glow-filter)"
          style={{
            filter: `drop-shadow(0 0 8px ${colors.glow})`,
          }}
        />
      </svg>
      {/* Center value */}
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <motion.span
          className="text-2xl font-display font-bold"
          style={{ color: colors.stroke }}
        >
          {percentage.toFixed(0)}%
        </motion.span>
      </div>
      <span className="text-xs text-grid-muted mt-2 font-medium">{label}</span>
    </motion.div>
  );
});

// Loading Bar with Glow Effect
const LoadingBar = memo(function LoadingBar({
  loading,
  showLabel = true,
  animate = true,
}: {
  loading: number;
  showLabel?: boolean;
  animate?: boolean;
}) {
  const percentage = loading * 100;
  const getColorConfig = (pct: number) => {
    if (pct >= 100)
      return { bg: "bg-red-500", glow: "shadow-red-500/50", text: "text-red-400" };
    if (pct >= 80)
      return {
        bg: "bg-orange-500",
        glow: "shadow-orange-500/50",
        text: "text-orange-400",
      };
    if (pct >= 60)
      return {
        bg: "bg-yellow-500",
        glow: "shadow-yellow-500/50",
        text: "text-yellow-400",
      };
    return { bg: "bg-green-500", glow: "shadow-green-500/50", text: "text-green-400" };
  };

  const config = getColorConfig(percentage);

  return (
    <div className="flex items-center gap-2">
      <div className="flex-1 h-2 bg-grid-border/30 rounded-full overflow-hidden">
        <motion.div
          className={`h-full rounded-full ${config.bg} shadow-lg ${config.glow}`}
          initial={animate ? { width: 0 } : undefined}
          animate={{ width: `${Math.min(percentage, 100)}%` }}
          transition={{ duration: 0.8, ease: "easeOut" }}
        />
      </div>
      {showLabel && (
        <span className={`text-xs font-mono w-12 text-right ${config.text}`}>
          {percentage.toFixed(0)}%
        </span>
      )}
    </div>
  );
});

// Geographic Heatmap Component
const GeographicHeatmap = memo(function GeographicHeatmap({
  locations,
  onLocationSelect,
}: {
  locations: GeoLocation[];
  onLocationSelect?: (location: GeoLocation) => void;
}) {
  const [selectedLocation, setSelectedLocation] = useState<string | null>(null);
  const [mapView, setMapView] = useState<"scatter" | "heatmap">("scatter");

  const bounds = useMemo(() => {
    if (locations.length === 0)
      return { minLat: 0, maxLat: 1, minLng: 0, maxLng: 1 };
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

  const toSvgCoords = (lat: number, lng: number) => {
    const x = ((lng - bounds.minLng) / (bounds.maxLng - bounds.minLng)) * 100;
    const y =
      100 - ((lat - bounds.minLat) / (bounds.maxLat - bounds.minLat)) * 100;
    return { x, y };
  };

  const getRiskColor = (level: RiskLevel, opacity: number = 1) => {
    const colors = {
      critical: `rgba(255, 55, 86, ${opacity})`,
      high: `rgba(255, 140, 0, ${opacity})`,
      medium: `rgba(255, 200, 0, ${opacity})`,
      low: `rgba(0, 255, 145, ${opacity})`,
    };
    return colors[level];
  };

  const getSubstationColor = (type: GeoLocation["substationType"]) => {
    switch (type) {
      case "transmission":
        return ISDP_COLORS.primary;
      case "distribution":
        return "rgb(0, 240, 255)";
      case "generation":
        return "rgb(180, 140, 255)";
    }
  };

  const connections = useMemo(() => {
    const lines: Array<{
      from: GeoLocation;
      to: GeoLocation;
      voltage: string;
    }> = [];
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
            voltage:
              locations[i].substationType === "transmission" ? "220kV" : "110kV",
          });
        }
      }
    }
    return lines;
  }, [locations]);

  const handleLocationClick = (location: GeoLocation) => {
    setSelectedLocation(
      selectedLocation === location.id ? null : location.id
    );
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
          {["scatter", "heatmap"].map((view) => (
            <motion.button
              key={view}
              onClick={() => setMapView(view as typeof mapView)}
              whileHover={{ scale: 1.05 }}
              whileTap={{ scale: 0.95 }}
              className={`px-3 py-1.5 text-xs rounded-md transition-all ${
                mapView === view
                  ? "bg-grid-isdp/20 text-grid-isdp border border-grid-isdp/30"
                  : "text-grid-muted hover:text-grid-text"
              }`}
            >
              {view === "scatter" ? "站点图" : "热力图"}
            </motion.button>
          ))}
        </div>
      </div>

      {/* Geographic visualization */}
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        className="relative w-full h-80 bg-gradient-to-br from-grid-bg via-grid-surface/20 to-grid-bg rounded-xl border border-grid-border/40 overflow-hidden"
      >
        {/* Grid background pattern */}
        <svg
          className="absolute inset-0 w-full h-full"
          preserveAspectRatio="none"
        >
          <defs>
            <pattern
              id="geo-grid"
              width="20"
              height="20"
              patternUnits="userSpaceOnUse"
            >
              <path
                d="M 20 0 L 0 0 0 20"
                fill="none"
                stroke="rgba(167, 139, 250, 0.1)"
                strokeWidth="0.5"
              />
            </pattern>
            <radialGradient
              id="heatGradient"
              cx="50%"
              cy="50%"
              r="50%"
            >
              <stop offset="0%" stopColor="rgba(255, 55, 86, 0.8)" />
              <stop offset="50%" stopColor="rgba(255, 140, 0, 0.4)" />
              <stop offset="100%" stopColor="rgba(255, 200, 0, 0)" />
            </radialGradient>
            <filter id="location-glow">
              <feGaussianBlur stdDeviation="2" result="coloredBlur" />
              <feMerge>
                <feMergeNode in="coloredBlur" />
                <feMergeNode in="SourceGraphic" />
              </feMerge>
            </filter>
          </defs>
          <rect width="100%" height="100%" fill="url(#geo-grid)" />

          {/* Connection lines */}
          {connections.map((conn, idx) => {
            const from = toSvgCoords(conn.from.lat, conn.from.lng);
            const to = toSvgCoords(conn.to.lat, conn.to.lng);
            return (
              <motion.line
                key={idx}
                x1={`${from.x}%`}
                y1={`${from.y}%`}
                x2={`${to.x}%`}
                y2={`${to.y}%`}
                stroke={
                  conn.voltage === "220kV"
                    ? "rgba(167, 139, 250, 0.4)"
                    : "rgba(0, 240, 255, 0.25)"
                }
                strokeWidth={conn.voltage === "220kV" ? 2 : 1}
                strokeDasharray={conn.voltage === "220kV" ? "none" : "4 2"}
                initial={{ pathLength: 0 }}
                animate={{ pathLength: 1 }}
                transition={{ duration: 1.5, delay: idx * 0.1 }}
              />
            );
          })}

          {/* Heatmap circles */}
          {mapView === "heatmap" &&
            locations.map((loc) => {
              const { x, y } = toSvgCoords(loc.lat, loc.lng);
              const radius = 15 + loc.riskScore * 30;
              return (
                <motion.circle
                  key={`heat-${loc.id}`}
                  cx={`${x}%`}
                  cy={`${y}%`}
                  r={radius}
                  fill={getRiskColor(loc.riskLevel, 0.4)}
                  initial={{ scale: 0, opacity: 0 }}
                  animate={{
                    scale: [1, 1.1, 1],
                    opacity: [0.3, 0.5, 0.3],
                  }}
                  transition={{
                    duration: 2 + Math.random(),
                    repeat: Infinity,
                    delay: Math.random() * 0.5,
                  }}
                />
              );
            })}

          {/* Location markers */}
          {locations.map((loc) => {
            const { x, y } = toSvgCoords(loc.lat, loc.lng);
            const isSelected = selectedLocation === loc.id;
            const markerSize = isSelected ? 14 : 10;

            return (
              <g
                key={loc.id}
                onClick={() => handleLocationClick(loc)}
                style={{ cursor: "pointer" }}
              >
                {/* Pulse effect for selected */}
                {isSelected && (
                  <motion.circle
                    cx={`${x}%`}
                    cy={`${y}%`}
                    r={markerSize + 15}
                    fill="none"
                    stroke={getSubstationColor(loc.substationType)}
                    strokeWidth="1"
                    initial={{ scale: 0.5, opacity: 1 }}
                    animate={{ scale: 1.5, opacity: 0 }}
                    transition={{ duration: 1.5, repeat: Infinity }}
                  />
                )}

                {/* Risk aura */}
                <circle
                  cx={`${x}%`}
                  cy={`${y}%`}
                  r={markerSize + 6}
                  fill={getRiskColor(loc.riskLevel, 0.25)}
                  filter="url(#location-glow)"
                />

                {/* Main marker */}
                <motion.circle
                  cx={`${x}%`}
                  cy={`${y}%`}
                  r={markerSize}
                  fill={getSubstationColor(loc.substationType)}
                  stroke={isSelected ? "#fff" : "rgba(255,255,255,0.3)"}
                  strokeWidth={isSelected ? 2 : 1}
                  whileHover={{ scale: 1.2 }}
                  filter="url(#location-glow)"
                />

                {/* Risk indicator dot */}
                <circle
                  cx={`${x + 1.8}%`}
                  cy={`${y - 1.8}%`}
                  r={5}
                  fill={getRiskColor(loc.riskLevel)}
                  stroke="#0e1420"
                  strokeWidth={1.5}
                />

                {/* Alert count badge */}
                {loc.alerts > 0 && (
                  <>
                    <circle
                      cx={`${x + 2.5}%`}
                      cy={`${y + 2.5}%`}
                      r={8}
                      fill="#ff3756"
                    />
                    <text
                      x={`${x + 2.5}%`}
                      y={`${y + 2.5}%`}
                      textAnchor="middle"
                      dominantBaseline="central"
                      fill="#fff"
                      fontSize="9"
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
        <AnimatePresence>
          {selectedLocation && (
            <motion.div
              initial={{ opacity: 0, scale: 0.9, y: 10 }}
              animate={{ opacity: 1, scale: 1, y: 0 }}
              exit={{ opacity: 0, scale: 0.9, y: 10 }}
              className="absolute top-4 right-4 w-60 bg-grid-panel/95 backdrop-blur-md border border-grid-border/60 rounded-xl p-4 shadow-2xl z-10"
            >
              {(() => {
                const loc = locations.find((l) => l.id === selectedLocation);
                if (!loc) return null;
                return (
                  <>
                    <div className="flex items-center justify-between mb-3">
                      <span className="text-xs font-mono text-grid-muted">
                        {loc.id}
                      </span>
                      <RiskLevelBadge level={loc.riskLevel} />
                    </div>
                    <div className="text-sm font-semibold text-grid-text mb-3">
                      {loc.name}
                    </div>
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
                        <span className="text-grid-text font-mono">
                          {loc.capacity} MVA
                        </span>
                      </div>
                      <div className="flex justify-between items-center">
                        <span className="text-grid-muted">负载率</span>
                        <span
                          className={`font-mono font-bold ${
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
                      <div className="pt-2 border-t border-grid-border/30">
                        <div className="text-grid-muted mb-1">负载进度</div>
                        <LoadingBar
                          loading={loc.currentLoad / loc.capacity}
                          showLabel={false}
                          animate={false}
                        />
                      </div>
                      {loc.alerts > 0 && (
                        <motion.div
                          initial={{ opacity: 0 }}
                          animate={{ opacity: 1 }}
                          className="flex justify-between items-center pt-2 border-t border-grid-border/30"
                        >
                          <span className="text-red-400 flex items-center gap-1">
                            <AlertTriangle className="w-3 h-3" />
                            活跃告警
                          </span>
                          <span className="text-red-400 font-bold font-mono">
                            {loc.alerts}
                          </span>
                        </motion.div>
                      )}
                    </div>
                  </>
                );
              })()}
            </motion.div>
          )}
        </AnimatePresence>
      </motion.div>

      {/* Legend */}
      <div className="flex flex-wrap items-center justify-between gap-4 text-xs">
        <div className="flex items-center gap-4">
          <span className="text-grid-muted font-medium">站点类型:</span>
          {[
            { type: "transmission", label: "输电站", color: ISDP_COLORS.primary },
            { type: "distribution", label: "配电站", color: "rgb(0, 240, 255)" },
            { type: "generation", label: "发电站", color: "rgb(180, 140, 255)" },
          ].map((item) => (
            <div key={item.type} className="flex items-center gap-1.5">
              <div
                className="w-3 h-3 rounded-full"
                style={{
                  background: item.color,
                  boxShadow: `0 0 6px ${item.color}`,
                }}
              />
              <span className="text-grid-muted">{item.label}</span>
            </div>
          ))}
        </div>
        <div className="flex items-center gap-4">
          <span className="text-grid-muted font-medium">风险等级:</span>
          {(["critical", "high", "medium", "low"] as RiskLevel[]).map(
            (level) => (
              <div key={level} className="flex items-center gap-1.5">
                <div
                  className="w-3 h-3 rounded-full"
                  style={{
                    background: getRiskColor(level),
                    boxShadow: `0 0 6px ${getRiskColor(level)}`,
                  }}
                />
                <span className="text-grid-muted">
                  {level === "critical"
                    ? "严重"
                    : level === "high"
                    ? "高"
                    : level === "medium"
                    ? "中"
                    : "低"}
                </span>
              </div>
            )
          )}
        </div>
      </div>

      {/* Risk summary by region */}
      <motion.div
        variants={containerVariants}
        initial="hidden"
        animate="visible"
        className="grid grid-cols-2 md:grid-cols-4 gap-3"
      >
        {(["critical", "high", "medium", "low"] as RiskLevel[]).map((level) => {
          const count = locations.filter((l) => l.riskLevel === level).length;
          const levelLabels: Record<string, string> = {
            critical: "严重",
            high: "高",
            medium: "中",
            low: "低",
          };
          return (
            <motion.div
              key={level}
              variants={itemVariants}
              whileHover={{ scale: 1.02 }}
              className="p-3 rounded-lg bg-grid-surface/40 border border-grid-border/40 hover:border-grid-border/60 transition-all"
            >
              <div className="flex items-center justify-between">
                <span className="text-xs text-grid-muted">
                  {levelLabels[level]}风险站点
                </span>
                <div
                  className="w-2 h-2 rounded-full"
                  style={{
                    background: getRiskColor(level),
                    boxShadow: `0 0 6px ${getRiskColor(level)}`,
                  }}
                />
              </div>
              <div
                className="text-2xl font-display font-bold mt-1"
                style={{ color: getRiskColor(level) }}
              >
                <AnimatedNumber value={count} />
              </div>
            </motion.div>
          );
        })}
      </motion.div>
    </div>
  );
});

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
  const [expandedContingency, setExpandedContingency] = useState<string | null>(
    null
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
    const highCount = contingencies.filter(
      (c) => c.severity === "high"
    ).length;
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
        borderColor: "rgba(167, 139, 250, 0.4)",
        borderWidth: 1,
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
        axisLine: { lineStyle: { color: "rgba(167, 139, 250, 0.3)" } },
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
          axisLine: { lineStyle: { color: "rgba(167, 139, 250, 0.3)" } },
          splitLine: { lineStyle: { color: "rgba(32, 45, 68, 0.6)" } },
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
          axisLine: { lineStyle: { color: "rgba(167, 139, 250, 0.3)" } },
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
                { offset: 0, color: ISDP_COLORS.primary },
                { offset: 1, color: "rgba(139, 92, 246, 0.6)" },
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
        borderColor: "rgba(167, 139, 250, 0.4)",
        borderWidth: 1,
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
        axisLine: { lineStyle: { color: "rgba(167, 139, 250, 0.3)" } },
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
        axisLine: { lineStyle: { color: "rgba(167, 139, 250, 0.3)" } },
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
            itemStyle: {
              shadowBlur: 15,
              shadowColor: "rgba(167, 139, 250, 0.5)",
            },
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
        borderColor: "rgba(167, 139, 250, 0.4)",
        borderWidth: 1,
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
        axisLine: { lineStyle: { color: "rgba(167, 139, 250, 0.3)" } },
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
        axisLine: { lineStyle: { color: "rgba(167, 139, 250, 0.3)" } },
        splitLine: { lineStyle: { color: "rgba(32, 45, 68, 0.6)" } },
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
    <div className="relative min-h-screen">
      {/* Background Effects */}
      <AnimatedGrid
        opacity={0.02}
        color="rgba(167, 139, 250, VAR)"
        animate={true}
      />

      {/* Purple gradient overlay */}
      <div className="fixed inset-0 pointer-events-none bg-gradient-to-br from-grid-isdp/5 via-transparent to-purple-900/5" />

      <motion.div
        variants={containerVariants}
        initial="hidden"
        animate="visible"
        className="relative z-10 space-y-6 p-6"
      >
        {/* Header */}
        <PageHeader
          icon={<Shield className="w-6 h-6" />}
          title={t("title")}
          subtitle={t("subtitle")}
          platform="isdp"
          actions={
            <div className="flex items-center gap-3">
              {lastCalculation && (
                <motion.div
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  className="flex items-center gap-2 text-xs text-grid-muted bg-grid-surface/50 px-3 py-1.5 rounded-lg border border-grid-border/40"
                >
                  <Clock className="w-4 h-4 text-grid-isdp" />
                  <span className="font-mono">
                    {lastCalculation.toLocaleTimeString()}
                  </span>
                </motion.div>
              )}
              <motion.button
                whileHover={{ scale: 1.05 }}
                whileTap={{ scale: 0.95 }}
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
                className="flex items-center gap-2 px-3 py-2 bg-grid-surface/50 border border-grid-border/50 rounded-lg text-grid-muted hover:text-grid-text hover:border-grid-isdp/50 transition-all"
              >
                <Download className="w-4 h-4" />
              </motion.button>
              <motion.button
                whileHover={{ scale: 1.05 }}
                whileTap={{ scale: 0.95 }}
                onClick={runPowerFlow}
                disabled={isCalculating}
                className="flex items-center gap-2 px-4 py-2 bg-gradient-to-r from-grid-isdp to-purple-600 rounded-lg text-white font-medium shadow-lg shadow-grid-isdp/25 hover:shadow-grid-isdp/40 transition-all disabled:opacity-50"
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
              </motion.button>
            </div>
          }
        />

        {/* Summary Metrics with Risk Gauges */}
        <motion.div variants={containerVariants} className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-7 gap-4">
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
            color={
              summary.maxLoading > 1
                ? "danger"
                : summary.maxLoading > 0.8
                ? "warning"
                : "success"
            }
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
          {/* Risk Gauge */}
          <motion.div
            variants={itemVariants}
            className="flex items-center justify-center p-2 rounded-xl border border-grid-isdp/30 bg-grid-isdp/5"
          >
            <RiskGauge value={summary.riskScore} size={100} label="风险指数" />
          </motion.div>
        </motion.div>

        {/* Tab Navigation */}
        <motion.div
          variants={itemVariants}
          className="flex items-center gap-2 p-1.5 bg-grid-surface/50 rounded-xl border border-grid-border/40 backdrop-blur-sm"
        >
          {[
            { id: "powerflow", label: "潮流结果", icon: Zap },
            { id: "contingency", label: "N-1分析", icon: Network },
            { id: "heatmap", label: "风险热力图", icon: Target },
            { id: "geomap", label: "地理分布图", icon: MapPin },
            { id: "rules", label: "安全规则", icon: CheckCircle },
          ].map((tab) => (
            <motion.button
              key={tab.id}
              onClick={() => setActiveTab(tab.id as typeof activeTab)}
              whileHover={{ scale: 1.02 }}
              whileTap={{ scale: 0.98 }}
              className={`flex items-center gap-2 px-4 py-2.5 rounded-lg text-sm font-medium transition-all ${
                activeTab === tab.id
                  ? "bg-grid-isdp/20 text-grid-isdp border border-grid-isdp/40 shadow-lg shadow-grid-isdp/10"
                  : "text-grid-muted hover:text-grid-text hover:bg-grid-panel/50"
              }`}
            >
              <tab.icon className="w-4 h-4" />
              {tab.label}
            </motion.button>
          ))}
        </motion.div>

        {/* Main Content */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Left Panel - Charts */}
          <div className="lg:col-span-2 space-y-6">
            <AnimatePresence mode="wait">
              {activeTab === "powerflow" && (
                <motion.div
                  key="powerflow"
                  initial={{ opacity: 0, x: -20 }}
                  animate={{ opacity: 1, x: 0 }}
                  exit={{ opacity: 0, x: 20 }}
                  className="space-y-6"
                >
                  {/* Power Flow Chart */}
                  <div className="panel p-5 border-grid-isdp/20 bg-gradient-to-br from-grid-panel via-grid-panel to-grid-isdp/5">
                    <h3 className="text-sm font-semibold text-grid-text mb-4 flex items-center gap-2">
                      <Zap className="w-4 h-4 text-grid-isdp" />
                      支路潮流分布
                    </h3>
                    <ReactECharts
                      option={powerFlowChartOption}
                      style={{ height: "320px" }}
                      opts={{ renderer: "canvas" }}
                    />
                  </div>

                  {/* Voltage Profile */}
                  <div className="panel p-5 border-grid-isdp/20 bg-gradient-to-br from-grid-panel via-grid-panel to-grid-isdp/5">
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
                </motion.div>
              )}

              {activeTab === "contingency" && (
                <motion.div
                  key="contingency"
                  initial={{ opacity: 0, x: -20 }}
                  animate={{ opacity: 1, x: 0 }}
                  exit={{ opacity: 0, x: 20 }}
                  className="panel p-5 border-grid-isdp/20 bg-gradient-to-br from-grid-panel via-grid-panel to-grid-isdp/5"
                >
                  <div className="flex items-center justify-between mb-4">
                    <h3 className="text-sm font-semibold text-grid-text flex items-center gap-2">
                      <Network className="w-4 h-4 text-grid-isdp" />
                      N-1 预想事故分析
                    </h3>
                    <div className="flex items-center gap-2">
                      <Filter className="w-4 h-4 text-grid-muted" />
                      <select
                        value={severityFilter}
                        onChange={(e) =>
                          setSeverityFilter(e.target.value as RiskLevel | "all")
                        }
                        className="bg-grid-surface border border-grid-border/50 rounded-lg px-3 py-1.5 text-sm text-grid-text focus:border-grid-isdp/50 focus:outline-none transition-colors"
                      >
                        <option value="all">全部等级</option>
                        <option value="critical">严重</option>
                        <option value="high">高</option>
                        <option value="medium">中</option>
                        <option value="low">低</option>
                      </select>
                    </div>
                  </div>

                  <motion.div
                    variants={containerVariants}
                    initial="hidden"
                    animate="visible"
                    className="space-y-3"
                  >
                    {filteredContingencies.map((c) => {
                      const isExpanded = expandedContingency === c.contingencyId;
                      const borderColorClass = {
                        critical: "border-l-red-500",
                        high: "border-l-orange-500",
                        medium: "border-l-yellow-500",
                        low: "border-l-green-500",
                      }[c.severity];

                      return (
                        <motion.div
                          key={c.contingencyId}
                          variants={itemVariants}
                          layout
                          onClick={() =>
                            setExpandedContingency(
                              isExpanded ? null : c.contingencyId
                            )
                          }
                          className={`p-4 rounded-xl border-l-4 ${borderColorClass} border border-grid-border/40 transition-all cursor-pointer ${
                            selectedContingency?.contingencyId ===
                            c.contingencyId
                              ? "bg-grid-isdp/10 border-grid-isdp/40"
                              : "bg-grid-surface/50 hover:bg-grid-surface/70 hover:border-grid-border/60"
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
                              <motion.div
                                animate={{ rotate: isExpanded ? 180 : 0 }}
                                transition={{ duration: 0.2 }}
                              >
                                <ChevronDown className="w-4 h-4 text-grid-muted" />
                              </motion.div>
                            </div>
                          </div>

                          {c.violations.length > 0 && (
                            <div className="flex flex-wrap gap-2 mt-2">
                              {c.violations.map((v, vi) => (
                                <motion.div
                                  key={vi}
                                  initial={{ scale: 0 }}
                                  animate={{ scale: 1 }}
                                  transition={{ delay: vi * 0.1 }}
                                  className="flex items-center gap-1.5 px-2 py-1 rounded bg-red-500/10 border border-red-500/30 text-xs"
                                >
                                  <ViolationIcon type={v.type} />
                                  <span className="text-red-400">{v.element}</span>
                                  <span className="text-grid-muted font-mono">
                                    {(v.value * 100).toFixed(0)}%
                                  </span>
                                </motion.div>
                              ))}
                            </div>
                          )}

                          <AnimatePresence>
                            {isExpanded && c.loadingChanges.length > 0 && (
                              <motion.div
                                initial={{ height: 0, opacity: 0 }}
                                animate={{ height: "auto", opacity: 1 }}
                                exit={{ height: 0, opacity: 0 }}
                                className="mt-4 pt-4 border-t border-grid-border/30 space-y-3 overflow-hidden"
                              >
                                <div className="text-xs text-grid-muted font-medium">
                                  负载率变化详情
                                </div>
                                {c.loadingChanges.map((lc) => (
                                  <div
                                    key={lc.branchId}
                                    className="flex items-center gap-3 p-2 rounded-lg bg-grid-bg/50"
                                  >
                                    <span className="text-xs text-grid-muted w-28 truncate">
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
                              </motion.div>
                            )}
                          </AnimatePresence>
                        </motion.div>
                      );
                    })}
                  </motion.div>
                </motion.div>
              )}

              {activeTab === "heatmap" && (
                <motion.div
                  key="heatmap"
                  initial={{ opacity: 0, x: -20 }}
                  animate={{ opacity: 1, x: 0 }}
                  exit={{ opacity: 0, x: 20 }}
                  className="panel p-5 border-grid-isdp/20 bg-gradient-to-br from-grid-panel via-grid-panel to-grid-isdp/5"
                >
                  <h3 className="text-sm font-semibold text-grid-text mb-4 flex items-center gap-2">
                    <Target className="w-4 h-4 text-orange-400" />
                    区域风险热力图
                  </h3>
                  <ReactECharts
                    option={riskHeatmapOption}
                    style={{ height: "400px" }}
                    opts={{ renderer: "canvas" }}
                  />
                </motion.div>
              )}

              {activeTab === "geomap" && (
                <motion.div
                  key="geomap"
                  initial={{ opacity: 0, x: -20 }}
                  animate={{ opacity: 1, x: 0 }}
                  exit={{ opacity: 0, x: 20 }}
                  className="panel p-5 border-grid-isdp/20 bg-gradient-to-br from-grid-panel via-grid-panel to-grid-isdp/5"
                >
                  <h3 className="text-sm font-semibold text-grid-text mb-4 flex items-center gap-2">
                    <MapPin className="w-4 h-4 text-grid-isdp" />
                    变电站地理分布与风险态势
                  </h3>
                  <GeographicHeatmap
                    locations={geoLocations}
                    onLocationSelect={(loc) => {
                      console.log("Selected location:", loc);
                    }}
                  />
                </motion.div>
              )}

              {activeTab === "rules" && (
                <motion.div
                  key="rules"
                  initial={{ opacity: 0, x: -20 }}
                  animate={{ opacity: 1, x: 0 }}
                  exit={{ opacity: 0, x: 20 }}
                  className="panel p-5 border-grid-isdp/20 bg-gradient-to-br from-grid-panel via-grid-panel to-grid-isdp/5"
                >
                  <h3 className="text-sm font-semibold text-grid-text mb-4 flex items-center gap-2">
                    <CheckCircle className="w-4 h-4 text-green-400" />
                    安全校验规则
                  </h3>
                  <motion.div
                    variants={containerVariants}
                    initial="hidden"
                    animate="visible"
                    className="space-y-3"
                  >
                    {safetyRules.map((rule) => (
                      <motion.div
                        key={rule.id}
                        variants={itemVariants}
                        whileHover={{ scale: 1.01 }}
                        className={`p-4 rounded-xl border transition-all ${
                          rule.enabled
                            ? "bg-grid-surface/50 border-grid-border/40 hover:border-grid-isdp/40"
                            : "bg-grid-surface/20 border-grid-border/20 opacity-60"
                        }`}
                      >
                        <div className="flex items-center justify-between">
                          <div className="flex items-center gap-3">
                            <motion.div
                              animate={{
                                scale: rule.enabled ? [1, 1.2, 1] : 1,
                                opacity: rule.enabled ? 1 : 0.5,
                              }}
                              transition={{
                                duration: 2,
                                repeat: rule.enabled ? Infinity : 0,
                              }}
                              className={`w-2.5 h-2.5 rounded-full ${
                                rule.enabled ? "bg-green-400" : "bg-grid-muted"
                              }`}
                              style={{
                                boxShadow: rule.enabled
                                  ? "0 0 8px rgba(34, 197, 94, 0.6)"
                                  : "none",
                              }}
                            />
                            <span className="text-sm font-medium text-grid-text">
                              {rule.name}
                            </span>
                            <span className="px-2 py-0.5 text-xs rounded bg-grid-isdp/10 text-grid-isdp border border-grid-isdp/30">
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
                            <div className="w-10 h-5 bg-grid-border/50 peer-focus:outline-none rounded-full peer peer-checked:after:translate-x-full rtl:peer-checked:after:-translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:start-[2px] after:bg-white after:rounded-full after:h-4 after:w-4 after:transition-all peer-checked:bg-grid-isdp"></div>
                          </label>
                        </div>
                        <p className="text-xs text-grid-muted mt-2 ml-5">
                          {rule.description}
                        </p>
                      </motion.div>
                    ))}
                  </motion.div>
                </motion.div>
              )}
            </AnimatePresence>
          </div>

          {/* Right Panel - Details & Risk Factors */}
          <div className="space-y-6">
            {/* Risk Factors */}
            <motion.div
              variants={itemVariants}
              className="panel p-5 border-grid-isdp/20 bg-gradient-to-br from-grid-panel via-grid-panel to-grid-isdp/5"
            >
              <h3 className="text-sm font-semibold text-grid-text mb-4 flex items-center gap-2">
                <AlertTriangle className="w-4 h-4 text-orange-400" />
                风险因素分析
              </h3>
              <motion.div
                variants={containerVariants}
                initial="hidden"
                animate="visible"
                className="space-y-4"
              >
                {riskFactors.map((factor, idx) => (
                  <motion.div
                    key={idx}
                    variants={itemVariants}
                    whileHover={{ scale: 1.02, x: 4 }}
                    className="p-3 rounded-lg bg-grid-surface/50 border border-grid-border/40 hover:border-grid-isdp/40 transition-all"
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
                      <div className="flex-1 h-2 bg-grid-border/30 rounded-full overflow-hidden">
                        <motion.div
                          initial={{ width: 0 }}
                          animate={{ width: `${factor.score * 100}%` }}
                          transition={{ duration: 0.8, delay: idx * 0.1 }}
                          className={`h-full rounded-full ${
                            factor.score > 0.7
                              ? "bg-red-500"
                              : factor.score > 0.5
                              ? "bg-orange-500"
                              : factor.score > 0.3
                              ? "bg-yellow-500"
                              : "bg-green-500"
                          }`}
                          style={{
                            boxShadow:
                              factor.score > 0.7
                                ? "0 0 8px rgba(239, 68, 68, 0.5)"
                                : factor.score > 0.5
                                ? "0 0 8px rgba(249, 115, 22, 0.5)"
                                : "none",
                          }}
                        />
                      </div>
                      <span className="text-xs font-mono text-grid-muted">
                        <AnimatedNumber
                          value={factor.score * 100}
                          decimals={0}
                          suffix="%"
                        />
                      </span>
                    </div>
                  </motion.div>
                ))}
              </motion.div>
            </motion.div>

            {/* Branch Loading Table */}
            <motion.div
              variants={itemVariants}
              className="panel p-5 border-grid-isdp/20 bg-gradient-to-br from-grid-panel via-grid-panel to-grid-isdp/5"
            >
              <h3 className="text-sm font-semibold text-grid-text mb-4 flex items-center gap-2">
                <Activity className="w-4 h-4 text-grid-isdp" />
                支路负载率排名
              </h3>
              <motion.div
                variants={containerVariants}
                initial="hidden"
                animate="visible"
                className="space-y-2"
              >
                {[...branchResults]
                  .sort((a, b) => b.loading - a.loading)
                  .slice(0, 6)
                  .map((branch, idx) => (
                    <motion.div
                      key={branch.branchId}
                      variants={itemVariants}
                      whileHover={{ scale: 1.02, x: 4 }}
                      className="flex items-center gap-3 p-2 rounded-lg bg-grid-surface/30 hover:bg-grid-surface/50 transition-all"
                    >
                      <motion.span
                        initial={{ scale: 0 }}
                        animate={{ scale: 1 }}
                        transition={{ delay: idx * 0.1 }}
                        className={`w-6 h-6 flex items-center justify-center rounded text-xs font-bold ${
                          idx === 0
                            ? "bg-red-500/20 text-red-400 shadow-lg shadow-red-500/20"
                            : idx === 1
                            ? "bg-orange-500/20 text-orange-400 shadow-lg shadow-orange-500/20"
                            : idx === 2
                            ? "bg-yellow-500/20 text-yellow-400 shadow-lg shadow-yellow-500/20"
                            : "bg-grid-border/30 text-grid-muted"
                        }`}
                      >
                        {idx + 1}
                      </motion.span>
                      <div className="flex-1 min-w-0">
                        <div className="text-xs font-medium text-grid-text truncate mb-1">
                          {branch.branchName}
                        </div>
                        <LoadingBar
                          loading={branch.loading}
                          showLabel={false}
                        />
                      </div>
                      <span
                        className={`text-xs font-mono font-bold ${
                          branch.loading >= 1
                            ? "text-red-400"
                            : branch.loading >= 0.8
                            ? "text-orange-400"
                            : "text-grid-muted"
                        }`}
                      >
                        <AnimatedNumber
                          value={branch.loading * 100}
                          decimals={1}
                          suffix="%"
                        />
                      </span>
                    </motion.div>
                  ))}
              </motion.div>
            </motion.div>

            {/* Selected Contingency Detail */}
            <AnimatePresence>
              {selectedContingency && (
                <motion.div
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, y: 20 }}
                  className="panel p-5 border-l-4 border-l-grid-isdp border-grid-isdp/20 bg-gradient-to-br from-grid-panel via-grid-panel to-grid-isdp/5"
                >
                  <div className="flex items-center justify-between mb-4">
                    <h3 className="text-sm font-semibold text-grid-text flex items-center gap-2">
                      <Info className="w-4 h-4 text-grid-isdp" />
                      事故详情
                    </h3>
                    <motion.button
                      whileHover={{ scale: 1.1 }}
                      whileTap={{ scale: 0.9 }}
                      onClick={() => setSelectedContingency(null)}
                      className="text-xs text-grid-muted hover:text-grid-text transition-colors"
                    >
                      关闭
                    </motion.button>
                  </div>

                  <div className="space-y-4">
                    <div>
                      <div className="text-xs text-grid-muted mb-1">
                        事故描述
                      </div>
                      <div className="text-sm text-grid-text">
                        {selectedContingency.description}
                      </div>
                    </div>

                    <div>
                      <div className="text-xs text-grid-muted mb-1">
                        严重程度
                      </div>
                      <RiskLevelBadge
                        level={selectedContingency.severity}
                        size="large"
                      />
                    </div>

                    {selectedContingency.violations.length > 0 && (
                      <div>
                        <div className="text-xs text-grid-muted mb-2">
                          越限告警
                        </div>
                        <div className="space-y-2">
                          {selectedContingency.violations.map((v, vi) => (
                            <motion.div
                              key={vi}
                              initial={{ opacity: 0, x: -10 }}
                              animate={{ opacity: 1, x: 0 }}
                              transition={{ delay: vi * 0.1 }}
                              className="p-3 rounded-lg bg-red-500/10 border border-red-500/30"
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
                              <div className="text-xs text-grid-muted font-mono">
                                {v.element}: {(v.value * 100).toFixed(1)}% (限值:{" "}
                                {(v.limit * 100).toFixed(0)}%)
                              </div>
                            </motion.div>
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
                          {selectedContingency.loadingChanges.map((lc, idx) => (
                            <motion.div
                              key={lc.branchId}
                              initial={{ opacity: 0, x: -10 }}
                              animate={{ opacity: 1, x: 0 }}
                              transition={{ delay: idx * 0.1 }}
                              className="p-3 rounded-lg bg-grid-surface/50 border border-grid-border/40"
                            >
                              <div className="text-xs text-grid-text mb-2">
                                {lc.branchName}
                              </div>
                              <div className="flex items-center gap-2 text-xs">
                                <span className="text-grid-muted font-mono">
                                  {(lc.beforeLoading * 100).toFixed(0)}%
                                </span>
                                <ChevronRight className="w-3 h-3 text-grid-muted" />
                                <span
                                  className={`font-mono font-bold ${
                                    lc.afterLoading >= 1
                                      ? "text-red-400"
                                      : "text-orange-400"
                                  }`}
                                >
                                  {(lc.afterLoading * 100).toFixed(0)}%
                                </span>
                                <span className="text-red-400 font-mono ml-2">
                                  (+{(lc.change * 100).toFixed(0)}%)
                                </span>
                              </div>
                            </motion.div>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>
                </motion.div>
              )}
            </AnimatePresence>
          </div>
        </div>
      </motion.div>
    </div>
  );
};

export default RiskAssessment;
