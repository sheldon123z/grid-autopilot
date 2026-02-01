/**
 * Progress Components for Consistency Checker
 * AnimatedCheckmark, PhaseIndicator, AnimatedProgressBar
 */

import { memo } from "react";
import { motion } from "framer-motion";
import { CheckCircle, RefreshCw, XCircle, CircleDot } from "lucide-react";
import type { CheckPhase } from "./types";
import { checkmarkVariants, pulseVariants, GMCP_PRIMARY } from "./types";

interface AnimatedCheckmarkProps {
  size?: number;
}

export const AnimatedCheckmark = memo(function AnimatedCheckmark({ size = 24 }: AnimatedCheckmarkProps): JSX.Element {
  return (
    <motion.svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      initial="hidden"
      animate="visible"
    >
      <motion.circle
        cx="12"
        cy="12"
        r="10"
        stroke="currentColor"
        strokeWidth="2"
        variants={checkmarkVariants}
        className="text-green-400/30"
      />
      <motion.path
        d="M7 12l3 3 7-7"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
        variants={checkmarkVariants}
        className="text-green-400"
      />
    </motion.svg>
  );
});

interface PhaseIndicatorProps {
  phases: CheckPhase[];
}

export const PhaseIndicator = memo(function PhaseIndicator({ phases }: PhaseIndicatorProps): JSX.Element {
  return (
    <div className="flex items-center gap-2">
      {phases.map((phase, index) => (
        <div key={phase.id} className="flex items-center">
          <motion.div
            className={`relative w-8 h-8 rounded-full flex items-center justify-center border-2 ${
              phase.status === "completed"
                ? "border-green-400 bg-green-400/20"
                : phase.status === "running"
                ? "border-[#00ffd0] bg-[#00ffd0]/20"
                : phase.status === "error"
                ? "border-red-400 bg-red-400/20"
                : "border-grid-border bg-grid-surface/50"
            }`}
            animate={phase.status === "running" ? pulseVariants.animate : {}}
          >
            {phase.status === "completed" ? (
              <CheckCircle className="w-4 h-4 text-green-400" />
            ) : phase.status === "running" ? (
              <RefreshCw className="w-4 h-4 text-[#00ffd0] animate-spin" />
            ) : phase.status === "error" ? (
              <XCircle className="w-4 h-4 text-red-400" />
            ) : (
              <CircleDot className="w-4 h-4 text-grid-muted" />
            )}

            {phase.status === "running" && (
              <motion.div
                className="absolute inset-0 rounded-full border-2 border-[#00ffd0]"
                animate={{ scale: [1, 1.5], opacity: [0.5, 0] }}
                transition={{ duration: 1.5, repeat: Infinity }}
              />
            )}
          </motion.div>

          {index < phases.length - 1 && (
            <div
              className={`w-8 h-0.5 mx-1 ${
                phase.status === "completed" ? "bg-green-400/50" : "bg-grid-border"
              }`}
            />
          )}
        </div>
      ))}
    </div>
  );
});

interface AnimatedProgressBarProps {
  progress: number;
  label: string;
  color?: string;
}

export const AnimatedProgressBar = memo(function AnimatedProgressBar({
  progress,
  label,
  color = GMCP_PRIMARY,
}: AnimatedProgressBarProps): JSX.Element {
  return (
    <div className="space-y-2">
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
