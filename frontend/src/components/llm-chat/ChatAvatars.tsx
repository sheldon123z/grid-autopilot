/**
 * Chat Avatar Components
 * AI and User avatars with glow effects for the LLM chat interface
 */

import { memo } from "react";
import { motion } from "framer-motion";
import { Brain, User } from "lucide-react";

// ============================================
// AI Avatar Component with Glow
// ============================================

interface AIAvatarProps {
  isThinking?: boolean;
}

export const AIAvatar = memo(function AIAvatar({ isThinking = false }: AIAvatarProps): JSX.Element {
  return (
    <div className="relative">
      {/* Outer glow ring */}
      <motion.div
        className="absolute -inset-1.5 rounded-2xl bg-gradient-to-br from-grid-isdp/40 to-grid-isdp/20"
        animate={isThinking ? {
          opacity: [0.4, 0.8, 0.4],
          scale: [1, 1.1, 1],
        } : {
          opacity: 0.3,
        }}
        transition={{
          duration: 2,
          repeat: isThinking ? Infinity : 0,
          ease: "easeInOut",
        }}
        style={{
          filter: "blur(8px)",
        }}
      />
      {/* Inner glow */}
      <motion.div
        className="absolute -inset-0.5 rounded-2xl"
        style={{
          background: "linear-gradient(135deg, rgba(167, 139, 250, 0.3) 0%, rgba(167, 139, 250, 0.1) 100%)",
          boxShadow: "0 0 20px rgba(167, 139, 250, 0.4), inset 0 0 10px rgba(167, 139, 250, 0.2)",
        }}
      />
      {/* Avatar container */}
      <div
        className="relative flex-shrink-0 w-10 h-10 rounded-2xl flex items-center justify-center backdrop-blur-sm bg-gradient-to-br from-grid-isdp/30 to-grid-isdp/15 border border-grid-isdp/30"
      >
        <Brain className="w-5 h-5 text-grid-isdp" />
      </div>
    </div>
  );
});

// ============================================
// User Avatar Component
// ============================================

export const UserAvatar = memo(function UserAvatar(): JSX.Element {
  return (
    <div
      className="flex-shrink-0 w-10 h-10 rounded-2xl flex items-center justify-center backdrop-blur-sm transition-transform duration-200 hover:scale-105 bg-gradient-to-br from-grid-accent/25 to-grid-accent/10 text-grid-accent border border-grid-accent/20"
      style={{
        boxShadow: "0 0 20px rgba(0, 229, 255, 0.15)",
      }}
    >
      <User className="w-5 h-5" />
    </div>
  );
});
