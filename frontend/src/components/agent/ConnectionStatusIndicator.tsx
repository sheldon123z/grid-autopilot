/**
 * ConnectionStatusIndicator - WebSocket connection status display
 *
 * Shows:
 * - Connection state (connected, connecting, disconnected, error)
 * - Visual indicators
 * - Reconnect action
 */

import React from 'react';

// ============================================
// Types
// ============================================

export type ConnectionStatus = 'disconnected' | 'connecting' | 'connected' | 'error';

export interface ConnectionStatusIndicatorProps {
  /** Current connection status */
  status: ConnectionStatus;
  /** Callback to reconnect */
  onReconnect?: () => void;
  /** Show as compact dot only */
  compact?: boolean;
  /** Custom class name */
  className?: string;
}

// ============================================
// Constants
// ============================================

const STATUS_CONFIG: Record<ConnectionStatus, {
  label: string;
  color: string;
  bgColor: string;
  pulseColor?: string;
}> = {
  connected: {
    label: 'Connected',
    color: 'text-green-600',
    bgColor: 'bg-green-500',
    pulseColor: 'bg-green-400',
  },
  connecting: {
    label: 'Connecting...',
    color: 'text-yellow-600',
    bgColor: 'bg-yellow-500',
    pulseColor: 'bg-yellow-400',
  },
  disconnected: {
    label: 'Disconnected',
    color: 'text-gray-500',
    bgColor: 'bg-gray-400',
  },
  error: {
    label: 'Connection Error',
    color: 'text-red-600',
    bgColor: 'bg-red-500',
  },
};

// ============================================
// Main Component
// ============================================

export function ConnectionStatusIndicator({
  status,
  onReconnect,
  compact = false,
  className = '',
}: ConnectionStatusIndicatorProps) {
  const config = STATUS_CONFIG[status];
  const isAnimated = status === 'connecting' || status === 'connected';

  if (compact) {
    return (
      <div
        className={`relative inline-flex items-center ${className}`}
        title={config.label}
      >
        <span className={`w-2 h-2 rounded-full ${config.bgColor}`} />
        {isAnimated && (
          <span
            className={`absolute w-2 h-2 rounded-full ${config.pulseColor} animate-ping`}
          />
        )}
      </div>
    );
  }

  return (
    <div className={`flex items-center gap-2 ${className}`}>
      {/* Status Dot */}
      <div className="relative flex items-center">
        <span className={`w-2 h-2 rounded-full ${config.bgColor}`} />
        {isAnimated && (
          <span
            className={`absolute w-2 h-2 rounded-full ${config.pulseColor} animate-ping`}
          />
        )}
      </div>

      {/* Label */}
      <span className={`text-sm ${config.color}`}>{config.label}</span>

      {/* Reconnect Button */}
      {(status === 'disconnected' || status === 'error') && onReconnect && (
        <button
          onClick={onReconnect}
          className="ml-2 px-2 py-0.5 text-xs text-blue-600 hover:bg-blue-50 rounded transition-colors"
        >
          Reconnect
        </button>
      )}
    </div>
  );
}

export default ConnectionStatusIndicator;
