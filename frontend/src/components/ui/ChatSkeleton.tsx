import React from "react";
import { Skeleton } from "./LoadingState";

/**
 * 聊天消息骨架屏组件
 * 用于在消息加载时提供视觉反馈
 */

interface ChatMessageSkeletonProps {
  role?: "user" | "assistant";
  className?: string;
}

/**
 * 单条聊天消息骨架屏
 */
export function ChatMessageSkeleton({
  role = "assistant",
  className = ""
}: ChatMessageSkeletonProps) {
  const isUser = role === "user";

  return (
    <div
      className={`
        flex gap-3 animate-fadeIn
        ${isUser ? "flex-row-reverse" : "flex-row"}
        ${className}
      `}
    >
      {/* 头像骨架 */}
      <Skeleton
        className={`
          w-8 h-8 rounded-full flex-shrink-0
          ${isUser ? "bg-cyan-500/20" : "bg-purple-500/20"}
        `}
      />

      {/* 消息内容骨架 */}
      <div
        className={`
          flex-1 max-w-[70%] space-y-2
          ${isUser ? "items-end" : "items-start"}
        `}
      >
        {/* 消息气泡 */}
        <div
          className={`
            rounded-2xl p-4 space-y-2
            ${isUser
              ? "bg-cyan-500/10 border border-cyan-500/20"
              : "bg-grid-surface border border-grid-border"
            }
          `}
        >
          <Skeleton className="h-4 w-full" />
          <Skeleton className="h-4 w-5/6" />
          <Skeleton className="h-4 w-4/6" />
        </div>

        {/* 时间戳骨架 */}
        <Skeleton className="h-3 w-20 ml-2" />
      </div>
    </div>
  );
}

interface ChatListSkeletonProps {
  count?: number;
  className?: string;
}

/**
 * 聊天列表骨架屏
 * 显示多条消息的加载状态
 */
export function ChatListSkeleton({
  count = 3,
  className = ""
}: ChatListSkeletonProps) {
  const roles: ("user" | "assistant")[] = ["assistant", "user", "assistant"];

  return (
    <div className={`space-y-4 ${className}`}>
      {Array.from({ length: count }).map((_, i) => (
        <ChatMessageSkeleton
          key={i}
          role={roles[i % roles.length]}
        />
      ))}
    </div>
  );
}

/**
 * 正在输入指示器
 * 显示AI正在生成回复的动画
 */
export function TypingIndicator({ className = "" }: { className?: string }) {
  return (
    <div className={`flex gap-3 ${className}`}>
      {/* AI头像 */}
      <div className="w-8 h-8 rounded-full bg-purple-500/20 flex items-center justify-center flex-shrink-0">
        <div className="w-4 h-4 rounded-full bg-purple-400/50 animate-pulse" />
      </div>

      {/* 输入动画 */}
      <div className="bg-grid-surface border border-grid-border rounded-2xl px-6 py-4">
        <div className="flex gap-1.5">
          <div
            className="w-2 h-2 rounded-full bg-grid-muted animate-bounce"
            style={{ animationDelay: "0ms" }}
          />
          <div
            className="w-2 h-2 rounded-full bg-grid-muted animate-bounce"
            style={{ animationDelay: "150ms" }}
          />
          <div
            className="w-2 h-2 rounded-full bg-grid-muted animate-bounce"
            style={{ animationDelay: "300ms" }}
          />
        </div>
      </div>
    </div>
  );
}

/**
 * 流式消息骨架屏
 * 用于显示正在接收的流式消息
 */
export function StreamingMessageSkeleton({
  content = "",
  className = ""
}: {
  content?: string;
  className?: string;
}) {
  return (
    <div className={`flex gap-3 ${className}`}>
      {/* AI头像 */}
      <div className="w-8 h-8 rounded-full bg-purple-500/20 flex items-center justify-center flex-shrink-0">
        <div className="w-4 h-4 rounded-full bg-purple-400 animate-pulse" />
      </div>

      {/* 流式内容 */}
      <div className="flex-1 max-w-[70%]">
        <div className="bg-grid-surface border border-grid-border rounded-2xl p-4">
          <div className="prose prose-invert max-w-none">
            {content}
            <span className="inline-block w-2 h-4 bg-cyan-400 animate-pulse ml-0.5" />
          </div>
        </div>
      </div>
    </div>
  );
}

/**
 * 完整聊天窗口骨架屏
 * 包含头部、消息列表、输入框的完整骨架
 */
export function ChatWindowSkeleton({ className = "" }: { className?: string }) {
  return (
    <div className={`flex flex-col h-full ${className}`}>
      {/* 头部骨架 */}
      <div className="flex items-center justify-between p-4 border-b border-grid-border">
        <div className="flex items-center gap-3">
          <Skeleton className="w-10 h-10 rounded-full" />
          <div className="space-y-2">
            <Skeleton className="h-4 w-32" />
            <Skeleton className="h-3 w-20" />
          </div>
        </div>
        <div className="flex gap-2">
          <Skeleton className="w-8 h-8 rounded-lg" />
          <Skeleton className="w-8 h-8 rounded-lg" />
        </div>
      </div>

      {/* 消息列表骨架 */}
      <div className="flex-1 overflow-y-auto p-4">
        <ChatListSkeleton count={4} />
      </div>

      {/* 输入框骨架 */}
      <div className="p-4 border-t border-grid-border">
        <div className="flex gap-2">
          <Skeleton className="flex-1 h-10 rounded-lg" />
          <Skeleton className="w-10 h-10 rounded-lg" />
        </div>
      </div>
    </div>
  );
}
