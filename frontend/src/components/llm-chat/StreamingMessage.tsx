/**
 * StreamingMessage Component
 * Display streaming AI response with typing cursor animation
 */

import { memo } from "react";
import { motion } from "framer-motion";
import { AIAvatar } from "./ChatAvatars";
import { ThinkingDots } from "./ThinkingDots";

interface StreamingMessageProps {
  content: string;
  isThinking: boolean;
  language: string;
}

export const StreamingMessage = memo(function StreamingMessage({
  content,
  isThinking,
  language,
}: StreamingMessageProps): JSX.Element {
  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      className="flex gap-4"
    >
      <AIAvatar isThinking={isThinking && !content} />
      <div className="flex-1 max-w-[75%]">
        <motion.div
          className="inline-block px-5 py-4 rounded-2xl"
          style={{
            background: "linear-gradient(145deg, rgba(20, 28, 44, 0.9) 0%, rgba(14, 20, 32, 0.85) 100%)",
            backdropFilter: "blur(16px)",
            border: "1px solid rgba(167, 139, 250, 0.3)",
            borderRadius: "1.25rem 1.25rem 1.25rem 0.375rem",
            boxShadow: "0 4px 24px rgba(0, 0, 0, 0.25), 0 0 30px rgba(167, 139, 250, 0.1)",
          }}
        >
          {content ? (
            <p className="whitespace-pre-wrap break-words text-sm leading-relaxed text-grid-text">
              {content}
              <span className="typing-cursor" />
            </p>
          ) : (
            <div className="flex items-center gap-3">
              <ThinkingDots />
              <span className="text-grid-muted text-sm">
                {language === "zh" ? "思考中" : "Thinking"}
              </span>
            </div>
          )}
        </motion.div>
      </div>
    </motion.div>
  );
});
