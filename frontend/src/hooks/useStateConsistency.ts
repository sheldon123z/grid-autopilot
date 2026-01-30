/**
 * useStateConsistency - 状态一致性检查 Hook
 *
 * 提供定期状态一致性检查和自动修复功能
 */

import { useCallback, useEffect, useRef, useState } from "react";
import {
  createChatStoreConsistencyChecker,
  createPeriodicConsistencyCheck,
  type ChatStoreState,
  type ConsistencyCheckResult,
} from "../utils/storage";

// ============================================
// Types
// ============================================

export interface UseStateConsistencyOptions {
  /** Whether to enable automatic checking */
  enabled?: boolean;
  /** Check interval in milliseconds (default: 5 minutes) */
  interval?: number;
  /** Whether to auto-fix issues (default: true) */
  autoFix?: boolean;
  /** Callback when issues are found */
  onIssuesFound?: (result: ConsistencyCheckResult) => void;
  /** Callback when fixes are applied */
  onFixesApplied?: (fixedCount: number) => void;
}

export interface UseStateConsistencyResult {
  /** Last check result */
  lastResult: ConsistencyCheckResult | null;
  /** Whether currently checking */
  isChecking: boolean;
  /** Trigger manual check */
  checkNow: () => ConsistencyCheckResult | null;
  /** Number of issues found */
  issueCount: number;
  /** Whether state is consistent */
  isConsistent: boolean;
}

// ============================================
// Hook Implementation
// ============================================

/**
 * Hook for periodic state consistency checking
 *
 * @example
 * ```tsx
 * function App() {
 *   const { isConsistent, issueCount, checkNow } = useStateConsistency({
 *     enabled: true,
 *     interval: 5 * 60 * 1000, // 5 minutes
 *     autoFix: true,
 *     onIssuesFound: (result) => {
 *       console.warn("State issues found:", result.issues);
 *     },
 *   });
 *
 *   return (
 *     <div>
 *       {!isConsistent && (
 *         <Banner>
 *           {issueCount} state issues detected
 *           <button onClick={checkNow}>Check Now</button>
 *         </Banner>
 *       )}
 *     </div>
 *   );
 * }
 * ```
 */
export function useStateConsistency(
  getState: () => ChatStoreState,
  setState: (state: ChatStoreState) => void,
  options: UseStateConsistencyOptions = {}
): UseStateConsistencyResult {
  const {
    enabled = true,
    interval = 5 * 60 * 1000, // 5 minutes
    autoFix = true,
    onIssuesFound,
    onFixesApplied,
  } = options;

  const [lastResult, setLastResult] = useState<ConsistencyCheckResult | null>(null);
  const [isChecking, setIsChecking] = useState(false);

  // Create checker instance
  const checkerRef = useRef(createChatStoreConsistencyChecker());
  const periodicCheckRef = useRef<ReturnType<typeof createPeriodicConsistencyCheck> | null>(null);

  // Initialize periodic check
  useEffect(() => {
    if (!enabled) {
      periodicCheckRef.current?.stop();
      return;
    }

    periodicCheckRef.current = createPeriodicConsistencyCheck(
      checkerRef.current,
      getState,
      setState,
      {
        interval,
        autoFix,
        onCheckComplete: (result) => {
          setLastResult(result);
          setIsChecking(false);
          if (!result.isConsistent && onIssuesFound) {
            onIssuesFound(result);
          }
        },
        onFixApplied: (fixedCount) => {
          if (onFixesApplied) {
            onFixesApplied(fixedCount);
          }
        },
      }
    );

    periodicCheckRef.current.start();

    return () => {
      periodicCheckRef.current?.stop();
    };
  }, [enabled, interval, autoFix, getState, setState, onIssuesFound, onFixesApplied]);

  // Manual check function
  const checkNow = useCallback(() => {
    setIsChecking(true);
    const result = periodicCheckRef.current?.checkNow() ?? null;
    setIsChecking(false);
    return result;
  }, []);

  return {
    lastResult,
    isChecking,
    checkNow,
    issueCount: lastResult?.issues.length ?? 0,
    isConsistent: lastResult?.isConsistent ?? true,
  };
}

// ============================================
// Lightweight Version (No periodic check)
// ============================================

export interface UseStateSyncOptions {
  /** Debounce time for state checks (default: 1000ms) */
  debounceMs?: number;
}

export interface UseStateSyncResult {
  /** Trigger state sync check */
  checkSync: () => void;
  /** Whether state needs sync */
  needsSync: boolean;
  /** Last sync timestamp */
  lastSyncAt: number | null;
}

/**
 * Lightweight hook for checking if state needs syncing
 */
export function useStateSync(
  _options: UseStateSyncOptions = {}
): UseStateSyncResult {
  const [needsSync, setNeedsSync] = useState(false);
  const [lastSyncAt, setLastSyncAt] = useState<number | null>(null);

  const checkSync = useCallback(() => {
    // Compare local state with server state
    // For now, just mark as synced
    setNeedsSync(false);
    setLastSyncAt(Date.now());
  }, []);

  // Auto-check on mount
  useEffect(() => {
    checkSync();
  }, [checkSync]);

  return {
    checkSync,
    needsSync,
    lastSyncAt,
  };
}

// ============================================
// State Recovery Hook
// ============================================

export interface UseStateRecoveryOptions {
  /** Maximum age of state to recover (default: 7 days) */
  maxAgeMs?: number;
}

export interface UseStateRecoveryResult {
  /** Whether recovery is available */
  canRecover: boolean;
  /** Recover state from backup */
  recover: () => Promise<boolean>;
  /** Create backup of current state */
  backup: () => Promise<void>;
  /** Clear all backups */
  clearBackups: () => Promise<void>;
}

/**
 * Hook for state backup and recovery
 */
export function useStateRecovery(
  getState: () => ChatStoreState,
  setState: (state: ChatStoreState) => void,
  options: UseStateRecoveryOptions = {}
): UseStateRecoveryResult {
  const { maxAgeMs = 7 * 24 * 60 * 60 * 1000 } = options;
  const [canRecover, setCanRecover] = useState(false);

  const BACKUP_KEY = "grid-chat-state-backup";

  // Check if backup exists
  useEffect(() => {
    try {
      const backupStr = localStorage.getItem(BACKUP_KEY);
      if (backupStr) {
        const backup = JSON.parse(backupStr);
        const age = Date.now() - (backup.timestamp ?? 0);
        setCanRecover(age < maxAgeMs);
      }
    } catch {
      setCanRecover(false);
    }
  }, [maxAgeMs]);

  const backup = useCallback(async () => {
    try {
      const state = getState();
      const backupData = {
        state,
        timestamp: Date.now(),
      };
      localStorage.setItem(BACKUP_KEY, JSON.stringify(backupData));
    } catch (error) {
      console.error("[StateRecovery] Backup failed:", error);
    }
  }, [getState]);

  const recover = useCallback(async (): Promise<boolean> => {
    try {
      const backupStr = localStorage.getItem(BACKUP_KEY);
      if (!backupStr) return false;

      const backup = JSON.parse(backupStr);
      const age = Date.now() - (backup.timestamp ?? 0);

      if (age >= maxAgeMs) {
        console.warn("[StateRecovery] Backup too old, skipping recovery");
        return false;
      }

      setState(backup.state);
      return true;
    } catch (error) {
      console.error("[StateRecovery] Recovery failed:", error);
      return false;
    }
  }, [maxAgeMs, setState]);

  const clearBackups = useCallback(async () => {
    localStorage.removeItem(BACKUP_KEY);
    setCanRecover(false);
  }, []);

  return {
    canRecover,
    recover,
    backup,
    clearBackups,
  };
}

export default useStateConsistency;
