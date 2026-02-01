// ============================================
// Grid AutoPilot - Mobile Header Component
// ============================================

import { useState, useEffect } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { motion, AnimatePresence } from "framer-motion";
import {
  Menu,
  Bell,
  Search,
  Moon,
  Sun,
  Wifi,
  WifiOff,
  AlertTriangle,
  Activity,
  ChevronLeft,
  Zap,
} from "lucide-react";
import {
  useAppStore,
  navigationItems,
  useAlarmStore,
  selectUnacknowledgedCount,
  selectCriticalAlarms,
  useExecutionStore,
} from "../../stores";
import type { Alarm } from "../../types";
import type { ExecutionNotification } from "../../types/execution";

// ============================================
// Get Page Title
// ============================================

function getPageTitle(pathname: string, language: "en" | "zh"): string {
  if (pathname === "/") {
    return language === "zh" ? "控制台" : "Dashboard";
  }

  const segments = pathname.split("/").filter(Boolean);

  for (const item of navigationItems) {
    if (item.path === `/${segments[0]}`) {
      if (segments.length === 1) {
        return language === "zh" ? item.labelZh : item.label;
      }
      if (item.children) {
        for (const child of item.children) {
          if (child.path === pathname || child.path === `/${segments.join("/")}`) {
            return language === "zh" ? child.labelZh : child.label;
          }
        }
      }
      return language === "zh" ? item.labelZh : item.label;
    }
  }

  return segments[segments.length - 1]?.charAt(0).toUpperCase() +
    segments[segments.length - 1]?.slice(1) || "";
}

// ============================================
// Mobile Notification Panel
// ============================================

interface MobileNotificationPanelProps {
  alarms: Alarm[];
  executionNotifications: ExecutionNotification[];
  onClose: () => void;
  onSelectExecution: (notification: ExecutionNotification) => void;
}

function MobileNotificationPanel({
  alarms,
  executionNotifications,
  onClose,
  onSelectExecution,
}: MobileNotificationPanelProps) {
  const { acknowledgeAlarm } = useAlarmStore();

  return (
    <motion.div
      initial={{ opacity: 0, y: -20 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, y: -20 }}
      className="
        absolute left-2 right-2 top-full mt-2
        bg-grid-elevated border border-grid-border rounded-xl
        shadow-elevated overflow-hidden z-50
        max-h-[70vh]
      "
    >
      <div className="flex items-center justify-between p-4 border-b border-grid-border">
        <div className="flex items-center gap-2">
          <Bell className="w-4 h-4 text-grid-accent" />
          <span className="font-medium text-grid-text">通知</span>
        </div>
        <span className="text-xs text-grid-muted">
          {alarms.length + executionNotifications.length} 条
        </span>
      </div>

      <div className="overflow-y-auto max-h-[50vh] overscroll-contain">
        {executionNotifications.length === 0 && alarms.length === 0 ? (
          <div className="p-8 text-center text-grid-muted">
            <Activity className="w-8 h-8 mx-auto mb-2 opacity-50" />
            <p className="text-sm">暂无通知</p>
          </div>
        ) : (
          <>
            {executionNotifications.slice(0, 5).map((notification) => (
              <button
                key={notification.id}
                onClick={() => onSelectExecution(notification)}
                className="
                  w-full text-left px-4 py-3 border-b border-grid-border
                  active:bg-grid-panel transition-colors
                "
              >
                <div className="flex items-start gap-3">
                  <span className="inline-flex items-center justify-center w-8 h-8 rounded-full bg-grid-accent/20 flex-shrink-0">
                    <Activity className="w-4 h-4 text-grid-accent" />
                  </span>
                  <div className="flex-1 min-w-0">
                    <p className="text-sm font-medium text-grid-text truncate">
                      {notification.title}
                    </p>
                    <p className="text-xs text-grid-muted truncate mt-0.5">
                      {notification.message}
                    </p>
                  </div>
                </div>
              </button>
            ))}

            {alarms.slice(0, 5).map((alarm) => (
              <div
                key={alarm.id}
                className="px-4 py-3 border-b border-grid-border last:border-b-0"
              >
                <div className="flex items-start gap-3">
                  <span className="inline-flex items-center justify-center w-8 h-8 rounded-full bg-grid-danger/20 flex-shrink-0">
                    <AlertTriangle className="w-4 h-4 text-grid-danger" />
                  </span>
                  <div className="flex-1 min-w-0">
                    <p className="text-sm font-medium text-grid-text truncate">
                      {alarm.deviceName}
                    </p>
                    <p className="text-xs text-grid-muted truncate mt-0.5">
                      {alarm.description}
                    </p>
                  </div>
                  <button
                    onClick={() => acknowledgeAlarm(alarm.id)}
                    className="
                      px-2.5 py-1.5 text-xs font-medium text-grid-accent
                      active:bg-grid-accent/10 rounded-lg transition-colors
                    "
                  >
                    确认
                  </button>
                </div>
              </div>
            ))}
          </>
        )}
      </div>

      <div className="p-3 border-t border-grid-border bg-grid-panel">
        <a
          href="/fcds/alarms"
          onClick={onClose}
          className="
            block w-full py-2.5 text-center text-sm text-grid-accent
            active:text-grid-accent-bright transition-colors
            rounded-lg active:bg-grid-accent/10
          "
        >
          查看全部告警
        </a>
      </div>
    </motion.div>
  );
}

// ============================================
// Mobile Header Component
// ============================================

interface MobileHeaderProps {
  onMenuClick: () => void;
}

export function MobileHeader({ onMenuClick }: MobileHeaderProps) {
  const location = useLocation();
  const navigate = useNavigate();
  const [notificationsOpen, setNotificationsOpen] = useState(false);

  const { theme, setTheme, language, setCommandPaletteOpen } = useAppStore();
  const unreadAlarms = useAlarmStore(selectUnacknowledgedCount);
  const criticalAlarms = useAlarmStore(selectCriticalAlarms);
  const wsConnected = useAlarmStore((state) => state.wsConnected);
  const executionNotifications = useExecutionStore((state) =>
    state.notifications.filter((n) => !n.read)
  );
  const markNotificationRead = useExecutionStore((state) => state.markNotificationRead);
  const executions = useExecutionStore((state) => state.executions);
  const selectExecution = useExecutionStore((state) => state.selectExecution);

  const pageTitle = getPageTitle(location.pathname, language);
  const unreadCount = unreadAlarms + executionNotifications.length;
  const canGoBack = location.pathname !== "/";

  const handleSelectExecution = (notification: ExecutionNotification) => {
    const summary = executions.find(
      (e) =>
        e.executionId === notification.executionId &&
        e.source === notification.source
    );
    if (summary) {
      selectExecution(summary);
    }
    markNotificationRead(notification.id);
    setNotificationsOpen(false);
    navigate("/isdp/executions");
  };

  // Close notifications when clicking outside
  useEffect(() => {
    if (!notificationsOpen) return;

    const handleClick = () => setNotificationsOpen(false);
    const timer = setTimeout(() => {
      document.addEventListener("click", handleClick);
    }, 100);

    return () => {
      clearTimeout(timer);
      document.removeEventListener("click", handleClick);
    };
  }, [notificationsOpen]);

  return (
    <header
      className="
        sticky top-0 z-30
        bg-grid-surface/95 backdrop-blur-xl
        border-b border-grid-border/60
        md:hidden
      "
      role="banner"
    >
      <div className="flex items-center h-14 px-3 gap-2">
        {/* Left: Menu or Back button */}
        {canGoBack ? (
          <button
            onClick={() => navigate(-1)}
            className="
              p-2.5 -ml-1 rounded-xl text-grid-muted
              active:text-grid-text active:bg-grid-panel/60
              transition-colors
            "
            aria-label="Go back"
          >
            <ChevronLeft size={24} />
          </button>
        ) : (
          <button
            onClick={onMenuClick}
            className="
              p-2.5 -ml-1 rounded-xl text-grid-muted
              active:text-grid-text active:bg-grid-panel/60
              transition-colors
            "
            aria-label="Open menu"
          >
            <Menu size={24} />
          </button>
        )}

        {/* Center: Page title or Logo */}
        <div className="flex-1 flex items-center justify-center min-w-0">
          {location.pathname === "/" ? (
            <div className="flex items-center gap-2">
              <div className="relative w-7 h-7">
                <div className="absolute inset-0 bg-grid-accent/20 rounded-lg" />
                <div className="absolute inset-0.5 bg-grid-surface rounded-md flex items-center justify-center">
                  <Zap className="w-4 h-4 text-grid-accent" />
                </div>
              </div>
              <span className="text-sm font-display font-bold text-grid-text">
                Grid AutoPilot
              </span>
            </div>
          ) : (
            <h1 className="text-base font-semibold text-grid-text truncate">
              {pageTitle}
            </h1>
          )}
        </div>

        {/* Right: Actions */}
        <div className="flex items-center gap-1">
          {/* Connection status indicator */}
          <div className="p-2">
            {wsConnected ? (
              <Wifi className="w-4 h-4 text-grid-success" />
            ) : (
              <WifiOff className="w-4 h-4 text-grid-danger" />
            )}
          </div>

          {/* Theme toggle */}
          <button
            onClick={() => setTheme(theme === "dark" ? "light" : "dark")}
            className="
              p-2.5 rounded-xl text-grid-muted
              active:text-grid-text active:bg-grid-panel/60
              transition-colors
            "
            aria-label="Toggle theme"
          >
            {theme === "dark" ? <Sun size={20} /> : <Moon size={20} />}
          </button>

          {/* Notifications */}
          <div className="relative">
            <button
              onClick={(e) => {
                e.stopPropagation();
                setNotificationsOpen(!notificationsOpen);
              }}
              className="
                relative p-2.5 rounded-xl text-grid-muted
                active:text-grid-text active:bg-grid-panel/60
                transition-colors
              "
              aria-label="Notifications"
            >
              <Bell size={20} />
              {unreadCount > 0 && (
                <span
                  className="
                    absolute top-1 right-1
                    min-w-[16px] h-[16px]
                    flex items-center justify-center
                    bg-grid-danger text-white text-3xs font-bold
                    rounded-full px-1
                  "
                >
                  {unreadCount > 99 ? "99" : unreadCount}
                </span>
              )}
            </button>

            <AnimatePresence>
              {notificationsOpen && (
                <MobileNotificationPanel
                  alarms={criticalAlarms}
                  executionNotifications={executionNotifications}
                  onClose={() => setNotificationsOpen(false)}
                  onSelectExecution={handleSelectExecution}
                />
              )}
            </AnimatePresence>
          </div>
        </div>
      </div>
    </header>
  );
}

export default MobileHeader;
