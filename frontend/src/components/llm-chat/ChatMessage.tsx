/**
 * ChatMessage Component
 * Display a single chat message with user/AI styling, copy/retry actions
 */

import { useState, useCallback, useMemo, memo } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  Copy,
  Check,
  RefreshCw,
  Sparkles,
  ChevronDown,
  Brain,
  Zap,
} from "lucide-react";
import { useAppStore } from "../../stores";
import type { ChatMessage as ChatMessageType } from "../../types";
import { AIAvatar, UserAvatar } from "./ChatAvatars";

// ============================================
// Animation Variants
// ============================================

export const messageVariants = {
  hidden: { opacity: 0, y: 20, scale: 0.95 },
  visible: {
    opacity: 1,
    y: 0,
    scale: 1,
    transition: {
      type: "spring",
      stiffness: 300,
      damping: 24,
    },
  },
  exit: {
    opacity: 0,
    y: -10,
    transition: { duration: 0.2 },
  },
};

// ============================================
// Utility Functions
// ============================================

/**
 * Process LLM response to extract main content and thinking process.
 * Some models like DeepSeek R1 include <think>...</think> tags for reasoning.
 */
export function processLLMResponse(content: string): { main: string; thinking?: string } {
  const thinkMatch = content.match(/<think>([\s\S]*?)<\/think>/);
  if (thinkMatch) {
    const thinking = thinkMatch[1].trim();
    const main = content.replace(/<think>[\s\S]*?<\/think>/, "").trim();
    return { main, thinking };
  }
  return { main: content };
}

// ============================================
// Message Component
// ============================================

interface MessageProps {
  message: ChatMessageType;
  onCopy: (content: string) => void;
  onRetry?: () => void;
}

export const Message = memo(function Message({ message, onCopy, onRetry }: MessageProps): JSX.Element | null {
  const [copied, setCopied] = useState(false);
  const [showThinking, setShowThinking] = useState(false);
  const { language } = useAppStore();

  const handleCopy = useCallback(() => {
    onCopy(message.content);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  }, [message.content, onCopy]);

  const isUser = message.role === "user";
  const isSystem = message.role === "system";

  // Process assistant messages to extract thinking tags (memoized)
  const processed = useMemo(
    () => (!isUser ? processLLMResponse(message.content) : { main: message.content }),
    [isUser, message.content]
  );

  if (isSystem) return null;

  return (
    <motion.div
      variants={messageVariants}
      initial="hidden"
      animate="visible"
      exit="exit"
      layout
      className={`flex gap-4 ${isUser ? "flex-row-reverse" : ""}`}
    >
      {/* Avatar */}
      {isUser ? <UserAvatar /> : <AIAvatar />}

      {/* Content */}
      <div className={`flex-1 max-w-[75%] ${isUser ? "text-right" : ""}`}>
        {/* Thinking toggle (if present) */}
        {processed.thinking && (
          <motion.button
            onClick={() => setShowThinking(!showThinking)}
            className="flex items-center gap-1.5 text-2xs text-grid-muted hover:text-grid-isdp mb-2 transition-colors group"
            whileHover={{ x: 2 }}
          >
            <Sparkles className="w-3 h-3 group-hover:text-grid-isdp" />
            {language === "zh" ? (showThinking ? "隐藏思考过程" : "查看思考过程") : (showThinking ? "Hide thinking" : "Show thinking")}
            <motion.div
              animate={{ rotate: showThinking ? 180 : 0 }}
              transition={{ duration: 0.2 }}
            >
              <ChevronDown className="w-3 h-3" />
            </motion.div>
          </motion.button>
        )}

        {/* Thinking content (collapsible) - Glassmorphism Style */}
        <AnimatePresence>
          {processed.thinking && showThinking && (
            <motion.div
              initial={{ opacity: 0, height: 0, y: -10 }}
              animate={{ opacity: 1, height: "auto", y: 0 }}
              exit={{ opacity: 0, height: 0, y: -10 }}
              transition={{ duration: 0.3, ease: "easeOut" }}
              className="mb-3 px-4 py-3 rounded-xl text-xs text-grid-muted overflow-hidden"
              style={{
                background: "rgba(167, 139, 250, 0.08)",
                backdropFilter: "blur(12px)",
                border: "1px solid rgba(167, 139, 250, 0.15)",
                boxShadow: "inset 0 1px 0 rgba(255, 255, 255, 0.03)",
              }}
            >
              <div className="flex items-center gap-2 mb-2 text-grid-isdp">
                <Brain className="w-3.5 h-3.5" />
                <span className="font-medium text-2xs uppercase tracking-wider">
                  {language === "zh" ? "推理过程" : "Reasoning"}
                </span>
              </div>
              <p className="whitespace-pre-wrap break-words leading-relaxed">{processed.thinking}</p>
            </motion.div>
          )}
        </AnimatePresence>

        {/* Main content - Glassmorphism Chat Bubbles */}
        <motion.div
          className={`relative inline-block px-5 py-4 rounded-2xl max-w-full ${isUser ? "ml-auto" : ""}`}
          style={isUser ? {
            background: "linear-gradient(145deg, rgba(0, 229, 255, 0.15) 0%, rgba(0, 229, 255, 0.08) 100%)",
            backdropFilter: "blur(16px)",
            border: "1px solid rgba(0, 229, 255, 0.25)",
            borderRadius: "1.25rem 1.25rem 0.375rem 1.25rem",
            boxShadow: "0 4px 20px rgba(0, 0, 0, 0.15), inset 0 1px 0 rgba(255, 255, 255, 0.05)",
          } : {
            background: "linear-gradient(145deg, rgba(20, 28, 44, 0.9) 0%, rgba(14, 20, 32, 0.85) 100%)",
            backdropFilter: "blur(16px)",
            border: "1px solid rgba(48, 68, 100, 0.5)",
            borderRadius: "1.25rem 1.25rem 1.25rem 0.375rem",
            boxShadow: "0 4px 24px rgba(0, 0, 0, 0.25), inset 0 1px 0 rgba(255, 255, 255, 0.03)",
          }}
          whileHover={{
            boxShadow: isUser
              ? "0 6px 28px rgba(0, 229, 255, 0.2), inset 0 1px 0 rgba(255, 255, 255, 0.08)"
              : "0 8px 32px rgba(0, 0, 0, 0.3), inset 0 1px 0 rgba(255, 255, 255, 0.05)",
          }}
        >
          <p className="whitespace-pre-wrap break-words text-sm leading-relaxed text-grid-text">{processed.main}</p>
        </motion.div>

        {/* Actions and metadata - Enhanced */}
        {!isUser && (
          <motion.div
            className="flex items-center gap-1.5 mt-2.5"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ delay: 0.2 }}
          >
            <motion.button
              onClick={handleCopy}
              className="p-2 rounded-xl text-grid-muted hover:text-grid-text transition-all duration-200"
              style={{
                background: "rgba(20, 28, 44, 0.5)",
              }}
              whileHover={{
                background: "rgba(167, 139, 250, 0.1)",
                scale: 1.05,
              }}
              whileTap={{ scale: 0.95 }}
              title={language === "zh" ? "复制" : "Copy"}
            >
              {copied ? <Check className="w-3.5 h-3.5 text-grid-success" /> : <Copy className="w-3.5 h-3.5" />}
            </motion.button>
            {onRetry && (
              <motion.button
                onClick={onRetry}
                className="p-2 rounded-xl text-grid-muted hover:text-grid-text transition-all duration-200"
                style={{
                  background: "rgba(20, 28, 44, 0.5)",
                }}
                whileHover={{
                  background: "rgba(167, 139, 250, 0.1)",
                  scale: 1.05,
                }}
                whileTap={{ scale: 0.95 }}
                title={language === "zh" ? "重试" : "Retry"}
              >
                <RefreshCw className="w-3.5 h-3.5" />
              </motion.button>
            )}
            {/* Token usage for this message */}
            {message.usage && (
              <span
                className="text-2xs text-grid-dim ml-2 flex items-center gap-1 px-2 py-1 rounded-lg"
                style={{
                  background: "rgba(167, 139, 250, 0.1)",
                  border: "1px solid rgba(167, 139, 250, 0.2)",
                }}
              >
                <Zap className="w-2.5 h-2.5 text-grid-isdp" />
                {message.usage.totalTokens.toLocaleString()}
              </span>
            )}
          </motion.div>
        )}

        {/* Timestamp */}
        {message.timestamp && (
          <p className={`text-2xs text-grid-dim mt-1.5 ${isUser ? "text-right" : ""}`}>
            {new Date(message.timestamp).toLocaleTimeString()}
          </p>
        )}
      </div>
    </motion.div>
  );
});
