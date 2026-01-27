/**
 * NotificationToast - Toast notifications for execution status changes.
 *
 * Features:
 * - Auto-dismiss after timeout
 * - Different styles for success/failure/warning
 * - Click to navigate to execution detail
 * - Stacking support for multiple notifications
 * - Animation for enter/exit
 */

import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  CheckCircle,
  XCircle,
  AlertTriangle,
  Info,
  X,
  Clock,
} from 'lucide-react';
import { useExecutionStore } from '../../stores/executionStore';
import type { ExecutionNotification } from '../../types/execution';

// Toast configuration
const DEFAULT_DURATION_MS = 5000;
const MAX_VISIBLE_TOASTS = 3;

// Status to icon/color mapping
const STATUS_CONFIG: Record<
  string,
  { icon: React.ComponentType<{ className?: string }>; colorClass: string; bgClass: string }
> = {
  completed: {
    icon: CheckCircle,
    colorClass: 'text-green-500',
    bgClass: 'bg-green-50 border-green-200 dark:bg-green-900/20 dark:border-green-800',
  },
  failed: {
    icon: XCircle,
    colorClass: 'text-red-500',
    bgClass: 'bg-red-50 border-red-200 dark:bg-red-900/20 dark:border-red-800',
  },
  cancelled: {
    icon: XCircle,
    colorClass: 'text-gray-500',
    bgClass: 'bg-gray-50 border-gray-200 dark:bg-gray-800/50 dark:border-gray-700',
  },
  confirming: {
    icon: AlertTriangle,
    colorClass: 'text-yellow-500',
    bgClass: 'bg-yellow-50 border-yellow-200 dark:bg-yellow-900/20 dark:border-yellow-800',
  },
  waiting_confirmation: {
    icon: Clock,
    colorClass: 'text-yellow-500',
    bgClass: 'bg-yellow-50 border-yellow-200 dark:bg-yellow-900/20 dark:border-yellow-800',
  },
  default: {
    icon: Info,
    colorClass: 'text-blue-500',
    bgClass: 'bg-blue-50 border-blue-200 dark:bg-blue-900/20 dark:border-blue-800',
  },
};

interface SingleToastProps {
  notification: ExecutionNotification;
  onDismiss: (id: string) => void;
  onNavigate: (notification: ExecutionNotification) => void;
  duration?: number;
}

function SingleToast({
  notification,
  onDismiss,
  onNavigate,
  duration = DEFAULT_DURATION_MS,
}: SingleToastProps) {
  const [isExiting, setIsExiting] = useState(false);

  useEffect(() => {
    const timer = setTimeout(() => {
      setIsExiting(true);
      setTimeout(() => onDismiss(notification.id), 300);
    }, duration);

    return () => clearTimeout(timer);
  }, [notification.id, duration, onDismiss]);

  const config = STATUS_CONFIG[notification.status] || STATUS_CONFIG.default;
  const Icon = config.icon;

  const handleClick = () => {
    onNavigate(notification);
    onDismiss(notification.id);
  };

  const handleDismiss = (e: React.MouseEvent) => {
    e.stopPropagation();
    setIsExiting(true);
    setTimeout(() => onDismiss(notification.id), 300);
  };

  return (
    <div
      onClick={handleClick}
      className={`
        relative flex items-start gap-3 p-4 rounded-lg border shadow-lg
        cursor-pointer transition-all duration-300 max-w-sm
        ${config.bgClass}
        ${isExiting ? 'opacity-0 translate-x-full' : 'opacity-100 translate-x-0'}
        hover:shadow-xl
      `}
      role="alert"
      aria-live="polite"
    >
      <Icon className={`w-5 h-5 flex-shrink-0 mt-0.5 ${config.colorClass}`} />

      <div className="flex-1 min-w-0">
        <p className="font-medium text-sm text-gray-900 dark:text-gray-100 truncate">
          {notification.title}
        </p>
        <p className="text-xs text-gray-600 dark:text-gray-400 mt-1 line-clamp-2">
          {notification.message}
        </p>
        <p className="text-xs text-gray-400 dark:text-gray-500 mt-1">
          {formatTime(notification.createdAt)}
        </p>
      </div>

      <button
        onClick={handleDismiss}
        className="flex-shrink-0 p-1 rounded-full hover:bg-black/10 dark:hover:bg-white/10 transition-colors"
        aria-label="Dismiss notification"
      >
        <X className="w-4 h-4 text-gray-400" />
      </button>
    </div>
  );
}

function formatTime(isoString: string): string {
  const date = new Date(isoString);
  const now = new Date();
  const diffMs = now.getTime() - date.getTime();
  const diffSec = Math.floor(diffMs / 1000);

  if (diffSec < 60) return 'Just now';
  if (diffSec < 3600) return `${Math.floor(diffSec / 60)}m ago`;
  if (diffSec < 86400) return `${Math.floor(diffSec / 3600)}h ago`;
  return date.toLocaleDateString();
}

export interface NotificationToastContainerProps {
  /** Position on screen */
  position?: 'top-right' | 'top-left' | 'bottom-right' | 'bottom-left';
  /** Auto-dismiss duration in ms */
  duration?: number;
  /** Maximum visible toasts */
  maxVisible?: number;
}

/**
 * Container component that displays toast notifications for execution updates.
 *
 * Place this component at the root of your app:
 *
 * ```tsx
 * function App() {
 *   return (
 *     <>
 *       <MainContent />
 *       <NotificationToastContainer position="top-right" />
 *     </>
 *   );
 * }
 * ```
 */
export function NotificationToastContainer({
  position = 'top-right',
  duration = DEFAULT_DURATION_MS,
  maxVisible = MAX_VISIBLE_TOASTS,
}: NotificationToastContainerProps) {
  const navigate = useNavigate();
  const notifications = useExecutionStore((state) => state.notifications);
  const markNotificationRead = useExecutionStore(
    (state) => state.markNotificationRead
  );

  // Track dismissed toasts locally (to handle animation)
  const [dismissedIds, setDismissedIds] = useState<Set<string>>(new Set());

  // Filter to unread, non-dismissed notifications
  const visibleNotifications = notifications
    .filter((n) => !n.read && !dismissedIds.has(n.id))
    .slice(0, maxVisible);

  const handleDismiss = (id: string) => {
    setDismissedIds((prev) => new Set([...prev, id]));
    markNotificationRead(id);
  };

  const handleNavigate = (notification: ExecutionNotification) => {
    // Navigate to task center with the execution selected
    navigate(`/isdp/tasks?execution=${notification.executionId}`);
  };

  // Position classes
  const positionClasses: Record<string, string> = {
    'top-right': 'top-4 right-4',
    'top-left': 'top-4 left-4',
    'bottom-right': 'bottom-4 right-4',
    'bottom-left': 'bottom-4 left-4',
  };

  if (visibleNotifications.length === 0) {
    return null;
  }

  return (
    <div
      className={`fixed ${positionClasses[position]} z-50 flex flex-col gap-2`}
      aria-label="Notifications"
    >
      {visibleNotifications.map((notification) => (
        <SingleToast
          key={notification.id}
          notification={notification}
          onDismiss={handleDismiss}
          onNavigate={handleNavigate}
          duration={duration}
        />
      ))}
    </div>
  );
}

export default NotificationToastContainer;
