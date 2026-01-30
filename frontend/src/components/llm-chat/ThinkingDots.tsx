/**
 * ThinkingDots Component
 * Animated bouncing dots indicator for AI thinking state
 */

import { memo } from "react";
import { motion } from "framer-motion";

const thinkingDotsVariants = {
  animate: {
    transition: {
      staggerChildren: 0.15,
    },
  },
};

const dotVariants = {
  initial: { y: 0 },
  animate: {
    y: [-4, 0, -4],
    transition: {
      duration: 0.6,
      repeat: Infinity,
      ease: "easeInOut",
    },
  },
};

export const ThinkingDots = memo(function ThinkingDots(): JSX.Element {
  return (
    <motion.div
      className="flex items-center gap-1.5"
      variants={thinkingDotsVariants}
      initial="initial"
      animate="animate"
    >
      {[0, 1, 2].map((i) => (
        <motion.span
          key={i}
          className="w-2 h-2 rounded-full bg-grid-isdp"
          variants={dotVariants}
          style={{ animationDelay: `${i * 0.15}s` }}
        />
      ))}
    </motion.div>
  );
});
