/**
 * useNetworkStatus - 网络状态 Hook
 *
 * 监听浏览器网络状态，提供在线/离线状态和网络信息。
 */

import { useState, useEffect, useCallback } from "react";

// ============================================
// Types
// ============================================

export type NetworkEffectiveType = "slow-2g" | "2g" | "3g" | "4g" | "unknown";

export interface NetworkStatus {
  /** Whether browser is online */
  isOnline: boolean;
  /** Whether connection is slow (effective type < 4g) */
  isSlow: boolean;
  /** Effective connection type */
  effectiveType: NetworkEffectiveType;
  /** Downlink speed in Mbps (if available) */
  downlink: number | null;
  /** Round-trip time in ms (if available) */
  rtt: number | null;
  /** Whether data saver is enabled */
  saveData: boolean;
  /** Time since last offline (ms), 0 if never offline */
  timeSinceOffline: number;
}

// ============================================
// Navigator Network Information API Types
// ============================================

interface NetworkInformation extends EventTarget {
  readonly effectiveType: NetworkEffectiveType;
  readonly downlink: number;
  readonly rtt: number;
  readonly saveData: boolean;
  onchange: ((this: NetworkInformation, ev: Event) => void) | null;
}

declare global {
  interface Navigator {
    connection?: NetworkInformation;
    mozConnection?: NetworkInformation;
    webkitConnection?: NetworkInformation;
  }
}

// ============================================
// Helpers
// ============================================

function getConnection(): NetworkInformation | undefined {
  return navigator.connection || navigator.mozConnection || navigator.webkitConnection;
}

function getNetworkInfo(): Pick<NetworkStatus, "effectiveType" | "downlink" | "rtt" | "saveData" | "isSlow"> {
  const connection = getConnection();

  if (!connection) {
    return {
      effectiveType: "unknown",
      downlink: null,
      rtt: null,
      saveData: false,
      isSlow: false,
    };
  }

  const effectiveType = connection.effectiveType || "unknown";
  const isSlow = effectiveType === "slow-2g" || effectiveType === "2g" || effectiveType === "3g";

  return {
    effectiveType,
    downlink: connection.downlink ?? null,
    rtt: connection.rtt ?? null,
    saveData: connection.saveData ?? false,
    isSlow,
  };
}

// ============================================
// Hook
// ============================================

export function useNetworkStatus(): NetworkStatus {
  const [status, setStatus] = useState<NetworkStatus>(() => ({
    isOnline: typeof navigator !== "undefined" ? navigator.onLine : true,
    timeSinceOffline: 0,
    ...getNetworkInfo(),
  }));

  const [lastOfflineTime, setLastOfflineTime] = useState<number | null>(null);

  const updateStatus = useCallback(() => {
    const isOnline = navigator.onLine;
    const networkInfo = getNetworkInfo();

    setStatus((prev) => ({
      ...prev,
      isOnline,
      ...networkInfo,
      timeSinceOffline: lastOfflineTime && isOnline ? Date.now() - lastOfflineTime : 0,
    }));
  }, [lastOfflineTime]);

  const handleOnline = useCallback(() => {
    updateStatus();
  }, [updateStatus]);

  const handleOffline = useCallback(() => {
    setLastOfflineTime(Date.now());
    setStatus((prev) => ({
      ...prev,
      isOnline: false,
      timeSinceOffline: 0,
    }));
  }, []);

  useEffect(() => {
    // Initial update
    updateStatus();

    // Listen to online/offline events
    window.addEventListener("online", handleOnline);
    window.addEventListener("offline", handleOffline);

    // Listen to connection changes
    const connection = getConnection();
    if (connection) {
      connection.addEventListener("change", updateStatus);
    }

    return () => {
      window.removeEventListener("online", handleOnline);
      window.removeEventListener("offline", handleOffline);
      if (connection) {
        connection.removeEventListener("change", updateStatus);
      }
    };
  }, [handleOnline, handleOffline, updateStatus]);

  return status;
}

export default useNetworkStatus;
