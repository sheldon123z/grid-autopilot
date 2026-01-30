/**
 * GlowButton - Reusable glowing button component with variants
 * Supports primary, secondary, and danger variants
 */

import { memo } from "react";
import { motion } from "framer-motion";
import type { ReactNode } from "react";

type ButtonVariant = "primary" | "secondary" | "danger";

interface GlowButtonProps {
  children: ReactNode;
  onClick?: () => void;
  variant?: ButtonVariant;
  disabled?: boolean;
  className?: string;
  type?: "button" | "submit" | "reset";
  glowColor?: string;
}

const VARIANT_STYLES: Record<ButtonVariant, string> = {
  primary: "bg-purple-500/20 border border-purple-500/50 text-purple-300 hover:bg-purple-500/30 hover:border-purple-400 disabled:opacity-50",
  secondary: "bg-slate-500/20 border border-slate-500/40 text-slate-300 hover:bg-slate-500/30 disabled:opacity-50",
  danger: "bg-red-500/20 border border-red-500/40 text-red-300 hover:bg-red-500/30 disabled:opacity-50",
};

const DEFAULT_GLOW = "0 0 20px rgba(167, 139, 250, 0.5), 0 0 40px rgba(167, 139, 250, 0.2)";

export const GlowButton = memo(function GlowButton({
  children,
  onClick,
  variant = "primary",
  disabled = false,
  className = "",
  type = "button",
  glowColor,
}: GlowButtonProps): JSX.Element {
  const baseStyles = "relative px-4 py-2 rounded-lg font-medium text-sm transition-all duration-300 flex items-center gap-2";
  const glowShadow = glowColor ?? (variant === "primary" ? DEFAULT_GLOW : "none");

  return (
    <motion.button
      type={type}
      onClick={onClick}
      disabled={disabled}
      className={`${baseStyles} ${VARIANT_STYLES[variant]} ${className}`}
      whileHover={!disabled ? { scale: 1.02, boxShadow: glowShadow } : undefined}
      whileTap={!disabled ? { scale: 0.98 } : undefined}
    >
      {children}
    </motion.button>
  );
});

export default GlowButton;
