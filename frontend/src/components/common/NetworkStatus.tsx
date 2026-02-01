/**
 * NetworkStatus - 网络状态监测组件
 *
 * 显示网络连接状态的 Banner，支持离线提示和重连通知。
 */

import { useEffect, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { useNetworkStatus } from "@/utils/network/useNetworkStatus";

// ============================================
// Types
// ============================================

export interface NetworkStatusProps {
  /** Show banner even when online (for slow connections) */
  showSlowWarning?: boolean;
  /** Custom class name */
  className?: string;
  /** Position of the banner */
  position?: "top" | "bottom";
  /** Auto hide after reconnect (ms), 0 to disable */
  autoHideDelay?: number;
}

// ============================================
// Main Component
// ============================================

export function NetworkStatus({
  showSlowWarning = true,
  className = "",
  position = "top",
  autoHideDelay = 3000,
}: NetworkStatusProps) {
  const { isOnline, isSlow, effectiveType, timeSinceOffline } = useNetworkStatus();
  const [showReconnected, setShowReconnected] = useState(false);
  const [wasOffline, setWasOffline] = useState(false);

  // Track offline state
  useEffect(() => {
    if (!isOnline) {
      setWasOffline(true);
    }
  }, [isOnline]);

  // Show reconnected message
  useEffect(() => {
    if (isOnline && wasOffline && timeSinceOffline > 0) {
      setShowReconnected(true);

      if (autoHideDelay > 0) {
        const timer = setTimeout(() => {
          setShowReconnected(false);
          setWasOffline(false);
        }, autoHideDelay);
        return () => clearTimeout(timer);
      }
    }
  }, [isOnline, wasOffline, timeSinceOffline, autoHideDelay]);

  // Determine what to show
  const showOffline = !isOnline;
  const showSlow = isOnline && isSlow && showSlowWarning;
  const showBanner = showOffline || showReconnected || showSlow;

  // Banner configuration
  const bannerConfig = showOffline
    ? {
        bg: "bg-red-500",
        icon: (
          <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M18.364 5.636a9 9 0 010 12.728m0 0l-2.829-2.829m2.829 2.829L21 21M15.536 8.464a5 5 0 010 7.072m0 0l-2.829-2.829m-4.243 2.829a4.978 4.978 0 01-1.414-2.83m-1.414 5.658a9 9 0 01-2.167-9.238m7.824 2.167a1 1 0 111.414 1.414m-1.414-1.414L3 3m8.293 8.293l1.414 1.414"
            />
          </svg>
        ),
        text: "网络已断开，请检查网络连接",
      }
    : showReconnected
      ? {
          bg: "bg-green-500",
          icon: (
            <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
            </svg>
          ),
          text: "网络已恢复连接",
        }
      : {
          bg: "bg-yellow-500",
          icon: (
            <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"
              />
            </svg>
          ),
          text: `网络较慢 (${effectiveType})，部分功能可能响应延迟`,
        };

  const positionClass = position === "top" ? "top-0" : "bottom-0";

  return (
    <AnimatePresence>
      {showBanner && (
        <motion.div
          className={`fixed left-0 right-0 z-50 ${positionClass} ${className}`}
          initial={{ y: position === "top" ? -100 : 100, opacity: 0 }}
          animate={{ y: 0, opacity: 1 }}
          exit={{ y: position === "top" ? -100 : 100, opacity: 0 }}
          transition={{ type: "spring", stiffness: 300, damping: 30 }}
        >
          <div
            className={`${bannerConfig.bg} text-white px-4 py-2 flex items-center justify-center gap-2 text-sm font-medium shadow-lg`}
          >
            {bannerConfig.icon}
            <span>{bannerConfig.text}</span>
            {showOffline && (
              <button
                onClick={() => window.location.reload()}
                className="ml-2 px-2 py-0.5 bg-white/20 hover:bg-white/30 rounded text-xs transition-colors"
              >
                刷新
              </button>
            )}
          </div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}

export default NetworkStatus;
