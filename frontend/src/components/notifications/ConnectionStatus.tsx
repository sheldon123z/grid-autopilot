/**
 * ConnectionStatus - Visual indicator for WebSocket connection state.
 *
 * Features:
 * - Colored dot indicating connection status
 * - Tooltip with detailed status information
 * - Compact mode for embedding in headers/bars
 * - Click to manually sync
 */

import React from 'react';
import { Wifi, WifiOff, RefreshCw, AlertTriangle } from 'lucide-react';
import { useNotificationContextSafe } from './NotificationProvider';
import type { WebSocketState } from '../../hooks/useWebSocket';

// Status configuration
const STATUS_CONFIG: Record<
  WebSocketState,
  {
    label: string;
    description: string;
    dotColor: string;
    icon: React.ComponentType<{ className?: string }>;
  }
> = {
  connected: {
    label: 'Connected',
    description: 'Real-time updates active',
    dotColor: 'bg-green-500',
    icon: Wifi,
  },
  connecting: {
    label: 'Connecting',
    description: 'Establishing connection...',
    dotColor: 'bg-yellow-500 animate-pulse',
    icon: RefreshCw,
  },
  disconnected: {
    label: 'Disconnected',
    description: 'Connection lost, reconnecting...',
    dotColor: 'bg-gray-400',
    icon: WifiOff,
  },
  degraded: {
    label: 'Degraded',
    description: 'Using fallback polling (60s interval)',
    dotColor: 'bg-orange-500',
    icon: AlertTriangle,
  },
};

export interface ConnectionStatusProps {
  /** Show as compact dot only */
  compact?: boolean;
  /** Show label text */
  showLabel?: boolean;
  /** Additional CSS classes */
  className?: string;
  /** Click handler (default: trigger sync) */
  onClick?: () => void;
}

/**
 * Connection status indicator component.
 *
 * Usage:
 * ```tsx
 * // Compact dot in header
 * <ConnectionStatus compact />
 *
 * // Full status with label
 * <ConnectionStatus showLabel />
 * ```
 */
export function ConnectionStatus({
  compact = false,
  showLabel = false,
  className = '',
  onClick,
}: ConnectionStatusProps) {
  const notificationContext = useNotificationContextSafe();

  // If no context available, don't render
  if (!notificationContext) {
    return null;
  }

  const { connectionState, isPolling, syncNow } = notificationContext;
  const config = STATUS_CONFIG[connectionState];
  const Icon = config.icon;

  const handleClick = () => {
    if (onClick) {
      onClick();
    } else {
      syncNow();
    }
  };

  if (compact) {
    return (
      <button
        onClick={handleClick}
        className={`
          relative inline-flex items-center justify-center
          w-6 h-6 rounded-full
          hover:bg-gray-100 dark:hover:bg-gray-800
          transition-colors cursor-pointer
          ${className}
        `}
        title={`${config.label}: ${config.description}`}
        aria-label={`Connection status: ${config.label}`}
      >
        <span className={`w-2 h-2 rounded-full ${config.dotColor}`} />
      </button>
    );
  }

  return (
    <button
      onClick={handleClick}
      className={`
        inline-flex items-center gap-2 px-3 py-1.5
        rounded-lg border border-gray-200 dark:border-gray-700
        hover:bg-gray-50 dark:hover:bg-gray-800
        transition-colors cursor-pointer
        ${className}
      `}
      title={config.description}
      aria-label={`Connection status: ${config.label}. Click to sync.`}
    >
      <span className={`w-2 h-2 rounded-full ${config.dotColor}`} />

      {showLabel && (
        <span className="text-xs text-gray-600 dark:text-gray-400">
          {config.label}
        </span>
      )}

      <Icon className="w-4 h-4 text-gray-500 dark:text-gray-400" />

      {isPolling && (
        <span className="text-xs text-orange-500 dark:text-orange-400">
          (Polling)
        </span>
      )}
    </button>
  );
}

/**
 * Degraded mode banner - shows when WebSocket is unavailable.
 *
 * Usage:
 * ```tsx
 * <DegradedModeBanner />
 * ```
 */
export function DegradedModeBanner() {
  const notificationContext = useNotificationContextSafe();

  if (!notificationContext || !notificationContext.isDegraded) {
    return null;
  }

  const { syncNow, lastError, clearError } = notificationContext;

  return (
    <div
      className="
        flex items-center justify-between gap-4 px-4 py-2
        bg-orange-50 dark:bg-orange-900/20
        border-b border-orange-200 dark:border-orange-800
        text-sm
      "
      role="alert"
    >
      <div className="flex items-center gap-2">
        <AlertTriangle className="w-4 h-4 text-orange-500" />
        <span className="text-orange-700 dark:text-orange-300">
          Real-time updates unavailable. Using periodic sync (60s).
        </span>
        {lastError && (
          <span className="text-orange-600 dark:text-orange-400 text-xs">
            ({lastError})
          </span>
        )}
      </div>

      <div className="flex items-center gap-2">
        <button
          onClick={syncNow}
          className="
            inline-flex items-center gap-1 px-2 py-1
            text-xs font-medium text-orange-700 dark:text-orange-300
            bg-orange-100 dark:bg-orange-900/40
            rounded hover:bg-orange-200 dark:hover:bg-orange-900/60
            transition-colors
          "
        >
          <RefreshCw className="w-3 h-3" />
          Sync Now
        </button>

        {lastError && (
          <button
            onClick={clearError}
            className="
              p-1 text-orange-500 hover:text-orange-700
              dark:hover:text-orange-300 transition-colors
            "
            aria-label="Dismiss error"
          >
            ×
          </button>
        )}
      </div>
    </div>
  );
}

export default ConnectionStatus;
