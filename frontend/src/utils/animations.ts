/**
 * Shared animation variants for Framer Motion
 * Used across multiple pages for consistent animations
 */

import type { Variants } from "framer-motion";

/**
 * Container animation that staggers children
 */
export const containerVariants: Variants = {
  hidden: { opacity: 0 },
  visible: {
    opacity: 1,
    transition: { staggerChildren: 0.1 },
  },
};

/**
 * Container with faster stagger (for lists)
 */
export const containerFastVariants: Variants = {
  hidden: { opacity: 0 },
  visible: {
    opacity: 1,
    transition: { staggerChildren: 0.05, delayChildren: 0.1 },
  },
};

/**
 * Item animation for list children
 */
export const itemVariants: Variants = {
  hidden: { opacity: 0, y: 20 },
  visible: {
    opacity: 1,
    y: 0,
    transition: { duration: 0.4, ease: "easeOut" },
  },
};

/**
 * Item animation with spring physics
 */
export const itemSpringVariants: Variants = {
  hidden: { opacity: 0, y: 20 },
  visible: {
    opacity: 1,
    y: 0,
    transition: { type: "spring", stiffness: 100, damping: 15 },
  },
};

/**
 * Card animation with scale
 */
export const cardVariants: Variants = {
  hidden: { opacity: 0, scale: 0.95 },
  visible: {
    opacity: 1,
    scale: 1,
    transition: { type: "spring", stiffness: 100, damping: 15 },
  },
};

/**
 * Fade in animation
 */
export const fadeInVariants: Variants = {
  hidden: { opacity: 0 },
  visible: { opacity: 1, transition: { duration: 0.3 } },
};

/**
 * Slide in from left
 */
export const slideInLeftVariants: Variants = {
  hidden: { opacity: 0, x: -20 },
  visible: { opacity: 1, x: 0, transition: { duration: 0.3 } },
};

/**
 * Slide in from right
 */
export const slideInRightVariants: Variants = {
  hidden: { opacity: 0, x: 20 },
  visible: { opacity: 1, x: 0, transition: { duration: 0.3 } },
};

/**
 * Scale up animation
 */
export const scaleUpVariants: Variants = {
  hidden: { opacity: 0, scale: 0.95 },
  visible: { opacity: 1, scale: 1, transition: { duration: 0.3 } },
};

/**
 * Expand/collapse animation
 */
export const expandVariants: Variants = {
  collapsed: { height: 0, opacity: 0 },
  expanded: {
    height: "auto",
    opacity: 1,
    transition: { duration: 0.3, ease: "easeOut" },
  },
};

/**
 * Dropdown animation
 */
export const dropdownVariants: Variants = {
  hidden: { opacity: 0, y: -10, scale: 0.95 },
  visible: {
    opacity: 1,
    y: 0,
    scale: 1,
    transition: { type: "spring", stiffness: 400, damping: 25 },
  },
  exit: {
    opacity: 0,
    y: -10,
    scale: 0.95,
    transition: { duration: 0.15 },
  },
};

/**
 * Card hover animation creator
 * @param primaryColor - The primary color for the hover border
 */
export function createCardHoverVariants(primaryColor: string): Variants {
  return {
    rest: { scale: 1, borderColor: "rgba(32, 45, 68, 0.7)" },
    hover: {
      scale: 1.02,
      borderColor: primaryColor,
      transition: { duration: 0.2 },
    },
  };
}

/**
 * Platform color configurations
 */
export const PLATFORM_COLORS = {
  gmcp: {
    primary: "#00ffd0",
    primaryRgb: "0, 255, 208",
    secondary: "#00e6bc",
    dim: "#00b894",
    glow: "rgba(0, 255, 208, 0.5)",
    glowSoft: "rgba(0, 255, 208, 0.25)",
  },
  isdp: {
    primary: "#a78bfa",
    primaryRgb: "167, 139, 250",
    secondary: "#c084fc",
    dim: "#8b5cf6",
    glow: "rgba(167, 139, 250, 0.5)",
    glowSoft: "rgba(167, 139, 250, 0.25)",
  },
  fcds: {
    primary: "#ff6b8a",
    primaryRgb: "255, 107, 138",
    secondary: "#ff8fa8",
    dim: "#e55a77",
    glow: "rgba(255, 107, 138, 0.5)",
    glowSoft: "rgba(255, 107, 138, 0.25)",
  },
} as const;

export type PlatformType = keyof typeof PLATFORM_COLORS;

/**
 * Modal animation variants
 */
export const modalVariants: Variants = {
  hidden: { opacity: 0, scale: 0.95, y: 20 },
  visible: {
    opacity: 1,
    scale: 1,
    y: 0,
    transition: { type: "spring", stiffness: 300, damping: 25 },
  },
  exit: {
    opacity: 0,
    scale: 0.95,
    y: 20,
    transition: { duration: 0.2 },
  },
};

/**
 * Create a glow animation for a given color
 */
export function createGlowAnimation(color: string, minOpacity = 0.3, maxOpacity = 0.5) {
  return {
    initial: { boxShadow: `0 0 20px rgba(${color}, ${minOpacity})` },
    animate: {
      boxShadow: [
        `0 0 20px rgba(${color}, ${minOpacity})`,
        `0 0 40px rgba(${color}, ${maxOpacity})`,
        `0 0 20px rgba(${color}, ${minOpacity})`,
      ],
      transition: { duration: 2, repeat: Infinity, ease: "easeInOut" },
    },
  };
}

/**
 * Pulse animation variants
 */
export const pulseVariants: Variants = {
  initial: { scale: 1, opacity: 0.6 },
  animate: {
    scale: [1, 1.2, 1],
    opacity: [0.6, 1, 0.6],
    transition: { duration: 2, repeat: Infinity, ease: "easeInOut" },
  },
};

/**
 * Get platform colors by name
 */
export function getPlatformColors(platform: PlatformType) {
  return PLATFORM_COLORS[platform];
}
