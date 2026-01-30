/**
 * AnimatedMetrics - Shared animated metric display components
 * Used across ISDP and GMCP pages for consistent metric visualization
 */

import { useState, useEffect, memo } from "react";
import { motion } from "framer-motion";
import { TrendingUp } from "lucide-react";

// ============================================
// Custom Hook: Animated Counter
// ============================================

export function useAnimatedCounter(target: number, duration: number = 1000): number {
  const [current, setCurrent] = useState(0);

  useEffect(() => {
    const startTime = Date.now();
    const startValue = current;

    function animate() {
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
    }

    requestAnimationFrame(animate);
  }, [target, duration]);

  return current;
}

// ============================================
// Animated Number Display
// ============================================

interface AnimatedNumberProps {
  value: number;
  decimals?: number;
  suffix?: string;
  duration?: number;
  className?: string;
}

export const AnimatedNumber = memo(function AnimatedNumber({
  value,
  decimals = 0,
  suffix = "",
  duration = 800,
  className = "",
}: AnimatedNumberProps) {
  const animatedValue = useAnimatedCounter(value, duration);

  return (
    <span className={className}>
      {animatedValue.toFixed(decimals)}
      {suffix}
    </span>
  );
});

// ============================================
// Loading / Progress Bar
// ============================================

interface LoadingBarProps {
  loading: number; // 0-1 range
  showLabel?: boolean;
  animate?: boolean;
  height?: "sm" | "md" | "lg";
  className?: string;
}

export const LoadingBar = memo(function LoadingBar({
  loading,
  showLabel = true,
  animate = true,
  height = "sm",
  className = "",
}: LoadingBarProps) {
  const percentage = loading * 100;

  function getColorConfig(pct: number) {
    if (pct >= 100) {
      return { bg: "bg-red-500", glow: "shadow-red-500/50", text: "text-red-400" };
    }
    if (pct >= 80) {
      return { bg: "bg-orange-500", glow: "shadow-orange-500/50", text: "text-orange-400" };
    }
    if (pct >= 60) {
      return { bg: "bg-yellow-500", glow: "shadow-yellow-500/50", text: "text-yellow-400" };
    }
    return { bg: "bg-green-500", glow: "shadow-green-500/50", text: "text-green-400" };
  }

  const config = getColorConfig(percentage);
  const heightClass = height === "sm" ? "h-2" : height === "md" ? "h-3" : "h-4";

  return (
    <div className={`flex items-center gap-2 ${className}`}>
      <div className={`flex-1 ${heightClass} bg-grid-border/30 rounded-full overflow-hidden`}>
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

// ============================================
// Animated Progress Bar with Gradient
// ============================================

interface AnimatedProgressBarProps {
  progress: number; // 0-100 range
  label: string;
  color?: string;
  className?: string;
}

export const AnimatedProgressBar = memo(function AnimatedProgressBar({
  progress,
  label,
  color = "#00ffd0",
  className = "",
}: AnimatedProgressBarProps) {
  return (
    <div className={`space-y-2 ${className}`}>
      <div className="flex items-center justify-between text-xs">
        <span className="text-grid-muted">{label}</span>
        <span className="font-mono text-grid-text">{progress}%</span>
      </div>
      <div className="h-2 bg-grid-surface rounded-full overflow-hidden">
        <motion.div
          className="h-full rounded-full relative overflow-hidden"
          style={{
            background: `linear-gradient(90deg, ${color}80, ${color})`,
          }}
          initial={{ width: 0 }}
          animate={{ width: `${progress}%` }}
          transition={{ duration: 0.5, ease: "easeOut" }}
        >
          {/* Shimmer effect */}
          <motion.div
            className="absolute inset-0"
            style={{
              background: "linear-gradient(90deg, transparent, rgba(255,255,255,0.3), transparent)",
            }}
            animate={{ x: ["-100%", "100%"] }}
            transition={{ duration: 1.5, repeat: Infinity, ease: "linear" }}
          />
        </motion.div>
      </div>
    </div>
  );
});

// ============================================
// Circular Risk Gauge
// ============================================

interface RiskGaugeProps {
  value: number; // 0-1 range
  size?: number;
  label: string;
  className?: string;
}

export const RiskGauge = memo(function RiskGauge({
  value,
  size = 120,
  label,
  className = "",
}: RiskGaugeProps) {
  const animatedValue = useAnimatedCounter(value * 100, 1200);
  const percentage = animatedValue;

  function getColor(val: number) {
    if (val >= 80) return { stroke: "#ef4444", glow: "rgba(239, 68, 68, 0.5)" };
    if (val >= 60) return { stroke: "#f97316", glow: "rgba(249, 115, 22, 0.5)" };
    if (val >= 40) return { stroke: "#eab308", glow: "rgba(234, 179, 8, 0.5)" };
    return { stroke: "#22c55e", glow: "rgba(34, 197, 94, 0.5)" };
  }

  const colors = getColor(percentage);
  const radius = (size - 20) / 2;
  const circumference = 2 * Math.PI * radius;
  const strokeDashoffset = circumference - (percentage / 100) * circumference;

  return (
    <motion.div
      initial={{ scale: 0.8, opacity: 0 }}
      animate={{ scale: 1, opacity: 1 }}
      className={`relative flex flex-col items-center ${className}`}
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

// ============================================
// Metric Card with Glow Effect
// ============================================

type ColorVariant = "accent" | "success" | "warning" | "danger" | "gmcp" | "isdp" | "fcds";

interface MetricCardProps {
  icon: React.ElementType;
  label: string;
  value: string | number;
  unit?: string;
  subValue?: string;
  trend?: { value: number; positive: boolean };
  color?: ColorVariant;
  className?: string;
}

const colorClasses: Record<ColorVariant, {
  text: string;
  bg: string;
  border: string;
  glow: string;
}> = {
  accent: {
    text: "text-cyan-400",
    bg: "bg-cyan-500/10",
    border: "border-cyan-500/30",
    glow: "shadow-[0_0_15px_rgba(0,229,255,0.2)]",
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
  gmcp: {
    text: "text-[#00ffd0]",
    bg: "bg-[#00ffd0]/10",
    border: "border-[#00ffd0]/30",
    glow: "shadow-[0_0_15px_rgba(0,255,208,0.2)]",
  },
  isdp: {
    text: "text-grid-isdp",
    bg: "bg-grid-isdp/10",
    border: "border-grid-isdp/30",
    glow: "shadow-[0_0_15px_rgba(167,139,250,0.2)]",
  },
  fcds: {
    text: "text-grid-fcds",
    bg: "bg-grid-fcds/10",
    border: "border-grid-fcds/30",
    glow: "shadow-[0_0_15px_rgba(255,107,138,0.2)]",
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

export const MetricCard = memo(function MetricCard({
  icon: Icon,
  label,
  value,
  unit,
  subValue,
  trend,
  color = "accent",
  className = "",
}: MetricCardProps) {
  const c = colorClasses[color];
  const numValue = typeof value === "string" ? parseFloat(value) : value;

  return (
    <motion.div
      variants={itemVariants}
      whileHover={{ scale: 1.02, y: -2 }}
      className={`relative overflow-hidden rounded-xl border ${c.border} ${c.bg} ${c.glow} p-4 backdrop-blur-sm transition-all duration-300 ${className}`}
    >
      {/* Corner accent */}
      <div className={`absolute top-0 right-0 w-16 h-16 ${c.bg} blur-2xl opacity-50`} />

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
              <TrendingUp className={`w-3 h-3 ${!trend.positive ? "rotate-180" : ""}`} />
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
              {unit && <span className="text-sm text-grid-muted ml-1">{unit}</span>}
            </>
          )}
        </div>
        <div className="text-xs text-grid-muted font-medium mt-1">{label}</div>
        {subValue && <div className="text-xs text-grid-dim mt-0.5">{subValue}</div>}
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

// ============================================
// Animation Variants (exported for reuse)
// ============================================

export const containerVariants = {
  hidden: { opacity: 0 },
  visible: {
    opacity: 1,
    transition: { staggerChildren: 0.08, delayChildren: 0.1 },
  },
};

export const cardVariants = {
  hidden: { opacity: 0, x: -20 },
  visible: {
    opacity: 1,
    x: 0,
    transition: { type: "spring", stiffness: 200, damping: 20 },
  },
  exit: {
    opacity: 0,
    x: 20,
    transition: { duration: 0.2 },
  },
};

export const pulseVariants = {
  initial: { scale: 1, opacity: 0.5 },
  animate: {
    scale: [1, 1.2, 1],
    opacity: [0.5, 1, 0.5],
    transition: { duration: 2, repeat: Infinity, ease: "easeInOut" },
  },
};

export { itemVariants };
