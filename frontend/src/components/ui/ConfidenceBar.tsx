/**
 * ConfidenceBar - Animated progress bar for confidence/score display
 * Features color-coded gradient based on percentage value
 */

import { memo } from 'react';
import { motion } from 'framer-motion';

interface ConfidenceBarProps {
  value: number; // 0-1 range
  showLabel?: boolean;
  size?: 'small' | 'default' | 'large';
  className?: string;
  animate?: boolean;
}

const sizeStyles = {
  small: 'h-1.5',
  default: 'h-2',
  large: 'h-3',
};

function getGradient(percentage: number): string {
  if (percentage >= 90) return 'from-emerald-500 to-emerald-400';
  if (percentage >= 70) return 'from-cyan-500 to-cyan-400';
  if (percentage >= 50) return 'from-amber-500 to-amber-400';
  return 'from-red-500 to-red-400';
}

function getTextColor(percentage: number): string {
  if (percentage >= 90) return 'text-emerald-400';
  if (percentage >= 70) return 'text-cyan-400';
  if (percentage >= 50) return 'text-amber-400';
  return 'text-red-400';
}

export const ConfidenceBar = memo(function ConfidenceBar({
  value,
  showLabel = true,
  size = 'default',
  className = '',
  animate = true,
}: ConfidenceBarProps) {
  const percentage = Math.round(value * 100);
  const gradient = getGradient(percentage);
  const textColor = getTextColor(percentage);
  const heightClass = sizeStyles[size];

  return (
    <div className={`flex items-center gap-3 ${className}`}>
      <div className={`flex-1 ${heightClass} bg-grid-border/50 rounded-full overflow-hidden`}>
        <motion.div
          className={`h-full bg-gradient-to-r ${gradient} rounded-full`}
          initial={animate ? { width: 0 } : undefined}
          animate={{ width: `${percentage}%` }}
          transition={{ duration: 0.8, ease: 'easeOut' }}
        />
      </div>
      {showLabel && (
        <span className={`text-sm font-mono min-w-[3rem] text-right ${textColor}`}>
          {percentage}%
        </span>
      )}
    </div>
  );
});

export default ConfidenceBar;
