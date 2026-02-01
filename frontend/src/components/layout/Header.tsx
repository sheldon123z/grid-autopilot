// ============================================
// Grid AutoPilot - Header Component
// ============================================

import { useState, useEffect } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { motion, AnimatePresence } from "framer-motion";
import {
  Bell,
  Search,
  Command,
  Settings,
  Moon,
  Sun,
  Globe,
  Wifi,
  WifiOff,
  Activity,
  AlertTriangle,
  ChevronRight,
  User,
  LogOut,
  ChevronDown,
} from "lucide-react";
import {
  useAppStore,
  navigationItems,
  useServiceStore,
  selectOnlineServiceCount,
  selectTotalServiceCount,
  useAlarmStore,
  selectUnacknowledgedCount,
  selectCriticalAlarms,
  useExecutionStore,
} from "../../stores";
import { useAuthStore } from "../../stores/authStore";
import type { Breadcrumb, Alarm } from "../../types";
import type { ExecutionNotification } from "../../types/execution";

// ============================================
// Breadcrumb Generator
// ============================================

function generateBreadcrumbs(pathname: string): Breadcrumb[] {
  const breadcrumbs: Breadcrumb[] = [{ label: "Home", path: "/" }];

  if (pathname === "/") return breadcrumbs;

  const segments = pathname.split("/").filter(Boolean);
  let currentPath = "";

  for (const segment of segments) {
    currentPath += `/${segment}`;

    // Find matching nav item
    let found = false;
    for (const item of navigationItems) {
      if (item.path === currentPath) {
        breadcrumbs.push({ label: item.labelZh, path: item.path });
        found = true;
        break;
      }
      if (item.children) {
        for (const child of item.children) {
          if (child.path === currentPath) {
            if (!breadcrumbs.find((b) => b.path === item.path)) {
              breadcrumbs.push({ label: item.labelZh, path: item.path });
            }
            breadcrumbs.push({ label: child.labelZh, path: child.path });
            found = true;
            break;
          }
        }
      }
      if (found) break;
    }

    if (!found) {
      breadcrumbs.push({ label: segment.charAt(0).toUpperCase() + segment.slice(1) });
    }
  }

  return breadcrumbs;
}

// ============================================
// Notification Panel
// ============================================

interface NotificationPanelProps {
  alarms: Alarm[];
  executionNotifications: ExecutionNotification[];
  onSelectExecution: (notification: ExecutionNotification) => void;
  onClose: () => void;
}

function NotificationPanel({
  alarms,
  executionNotifications,
  onSelectExecution,
  onClose,
}: NotificationPanelProps) {
  const { acknowledgeAlarm } = useAlarmStore();

  return (
    <motion.div
      initial={{ opacity: 0, y: -10, scale: 0.95 }}
      animate={{ opacity: 1, y: 0, scale: 1 }}
      exit={{ opacity: 0, y: -10, scale: 0.95 }}
      transition={{ duration: 0.2 }}
      className="
        absolute right-0 top-full mt-2 w-96 max-h-[480px]
        bg-grid-elevated border border-grid-border rounded-xl
        shadow-elevated overflow-hidden z-50
      "
    >
      <div className="flex items-center justify-between p-4 border-b border-grid-border">
        <div className="flex items-center gap-2">
          <Bell className="w-4 h-4 text-grid-accent" />
          <span className="font-medium text-grid-text">Notifications</span>
        </div>
        <span className="text-xs text-grid-muted">
          {alarms.length + executionNotifications.length} items
        </span>
      </div>

      <div className="overflow-y-auto max-h-80">
        {executionNotifications.length === 0 && alarms.length === 0 ? (
          <div className="p-8 text-center text-grid-muted">
            <Activity className="w-8 h-8 mx-auto mb-2 opacity-50" />
            <p className="text-sm">No notifications</p>
          </div>
        ) : (
          <>
            {executionNotifications.length > 0 && (
              <div className="border-b border-grid-border">
                <div className="px-4 pt-4 text-xs uppercase tracking-wide text-grid-muted">
                  Execution Updates
                </div>
                {executionNotifications.slice(0, 6).map((notification) => (
                  <button
                    key={notification.id}
                    onClick={() => onSelectExecution(notification)}
                    className="
                      w-full text-left px-4 py-3 border-b border-grid-border last:border-b-0
                      hover:bg-grid-panel transition-colors
                    "
                  >
                    <div className="flex items-start gap-3">
                      <div className="flex-shrink-0 mt-0.5">
                        <span className="inline-flex items-center justify-center w-6 h-6 rounded-full bg-grid-accent/20">
                          <Activity className="w-3.5 h-3.5 text-grid-accent" />
                        </span>
                      </div>
                      <div className="flex-1 min-w-0">
                        <p className="text-sm font-medium text-grid-text truncate">
                          {notification.title}
                        </p>
                        <p className="text-xs text-grid-muted truncate mt-0.5">
                          {notification.message}
                        </p>
                        <p className="text-2xs text-grid-dim mt-1">
                          {new Date(notification.createdAt).toLocaleTimeString()}
                        </p>
                      </div>
                      {!notification.read && (
                        <span className="mt-1 h-2 w-2 rounded-full bg-grid-accent" />
                      )}
                    </div>
                  </button>
                ))}
              </div>
            )}

            {alarms.length > 0 && (
              <div>
                <div className="px-4 pt-4 text-xs uppercase tracking-wide text-grid-muted">
                  Critical Alerts
                </div>
                {alarms.slice(0, 10).map((alarm) => (
                  <div
                    key={alarm.id}
                    className="
                      p-4 border-b border-grid-border last:border-b-0
                      hover:bg-grid-panel transition-colors
                    "
                  >
                    <div className="flex items-start gap-3">
                      <div className="flex-shrink-0 mt-0.5">
                        <span className="inline-flex items-center justify-center w-6 h-6 rounded-full bg-grid-danger/20">
                          <AlertTriangle className="w-3.5 h-3.5 text-grid-danger" />
                        </span>
                      </div>
                      <div className="flex-1 min-w-0">
                        <p className="text-sm font-medium text-grid-text truncate">
                          {alarm.deviceName}
                        </p>
                        <p className="text-xs text-grid-muted truncate mt-0.5">
                          {alarm.description}
                        </p>
                        <p className="text-2xs text-grid-dim mt-1">
                          {new Date(alarm.timestamp).toLocaleTimeString()}
                        </p>
                      </div>
                      <button
                        onClick={() => acknowledgeAlarm(alarm.id)}
                        className="
                          px-2 py-1 text-2xs font-medium text-grid-accent
                          hover:bg-grid-accent/10 rounded transition-colors
                        "
                      >
                        ACK
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </>
        )}
      </div>

      <div className="p-3 border-t border-grid-border bg-grid-panel flex gap-2">
        <a
          href="/isdp/executions"
          className="
            flex-1 py-2 text-center text-sm text-grid-accent
            hover:text-grid-accent-bright transition-colors
          "
        >
          Execution Center
        </a>
        <a
          href="/fcds/alarms"
          className="
            flex-1 py-2 text-center text-sm text-grid-accent
            hover:text-grid-accent-bright transition-colors
          "
        >
          View All Alerts
        </a>
      </div>
    </motion.div>
  );
}

// ============================================
// Header Component
// ============================================

export function Header() {
  const location = useLocation();
  const navigate = useNavigate();
  const [notificationsOpen, setNotificationsOpen] = useState(false);
  const [userMenuOpen, setUserMenuOpen] = useState(false);
  const [currentTime, setCurrentTime] = useState(new Date());

  // Auth state
  const { user, isAuthenticated, logout } = useAuthStore();

  const { theme, setTheme, language, setLanguage, setCommandPaletteOpen, sidebarCollapsed } =
    useAppStore();

  const onlineCount = useServiceStore(selectOnlineServiceCount);
  const totalCount = useServiceStore(selectTotalServiceCount);
  const unreadAlarms = useAlarmStore(selectUnacknowledgedCount);
  const criticalAlarms = useAlarmStore(selectCriticalAlarms);
  const wsConnected = useAlarmStore((state) => state.wsConnected);
  const executionNotifications = useExecutionStore((state) =>
    state.notifications.filter((notification) => !notification.read)
  );
  const markExecutionNotificationRead = useExecutionStore(
    (state) => state.markNotificationRead
  );
  const executions = useExecutionStore((state) => state.executions);
  const selectExecution = useExecutionStore((state) => state.selectExecution);
  const loadExecutions = useExecutionStore((state) => state.loadExecutions);
  const startExecutionPolling = useExecutionStore((state) => state.startPolling);
  const stopExecutionPolling = useExecutionStore((state) => state.stopPolling);

  const breadcrumbs = generateBreadcrumbs(location.pathname);
  const unreadNotificationCount = unreadAlarms + executionNotifications.length;

  useEffect(() => {
    loadExecutions();
    startExecutionPolling();
    return () => stopExecutionPolling();
  }, [loadExecutions, startExecutionPolling, stopExecutionPolling]);

  const handleSelectExecution = (notification: ExecutionNotification) => {
    const summary = executions.find(
      (execution) =>
        execution.executionId === notification.executionId &&
        execution.source === notification.source
    );
    if (summary) {
      selectExecution(summary);
    }
    markExecutionNotificationRead(notification.id);
    setNotificationsOpen(false);
    navigate("/isdp/executions");
  };

  // Handle logout
  const handleLogout = async () => {
    try {
      await logout();
      setUserMenuOpen(false);
      navigate("/login");
    } catch (error) {
      console.error("Logout failed:", error);
    }
  };

  // Update time every second
  useEffect(() => {
    const timer = setInterval(() => setCurrentTime(new Date()), 1000);
    return () => clearInterval(timer);
  }, []);

  return (
    <header
      className="
        sticky top-0 z-30 h-16 bg-grid-surface/95 backdrop-blur-md
        border-b border-grid-border flex items-center justify-between px-6
      "
      role="banner"
    >
      {/* Left section - Breadcrumbs */}
      <div className="flex items-center gap-3">
        {/* Breadcrumbs */}
        <nav className="flex items-center gap-2 text-sm" aria-label="Breadcrumb">
          {breadcrumbs.map((crumb, index) => (
            <div key={index} className="flex items-center gap-2">
              {index > 0 && <ChevronRight className="w-3.5 h-3.5 text-grid-dim" />}
              {crumb.path && index < breadcrumbs.length - 1 ? (
                <a
                  href={crumb.path}
                  className="text-grid-muted hover:text-grid-text transition-colors"
                >
                  {crumb.label}
                </a>
              ) : (
                <span className={index === breadcrumbs.length - 1 ? "text-grid-text font-medium" : "text-grid-muted"}>
                  {crumb.label}
                </span>
              )}
            </div>
          ))}
        </nav>
      </div>

      {/* Center section - Search */}
      <button
        onClick={() => setCommandPaletteOpen(true)}
        className="
          hidden lg:flex items-center gap-3 px-4 py-2
          bg-grid-panel border border-grid-border rounded-lg
          text-grid-muted hover:text-grid-text hover:border-grid-border-bright
          transition-all duration-200 min-w-[240px]
        "
      >
        <Search className="w-4 h-4" />
        <span className="text-sm">Search...</span>
        <div className="flex items-center gap-1 ml-auto">
          <kbd className="px-1.5 py-0.5 text-2xs bg-grid-elevated border border-grid-border rounded">
            <Command className="w-3 h-3 inline" />
          </kbd>
          <kbd className="px-1.5 py-0.5 text-2xs bg-grid-elevated border border-grid-border rounded">
            K
          </kbd>
        </div>
      </button>

      {/* Right section - Actions */}
      <div className="flex items-center gap-4">
        {/* System Status */}
        <div className="hidden md:flex items-center gap-4 pr-4 border-r border-grid-border">
          {/* Service Status */}
          <div className="flex items-center gap-2">
            <div
              className={`w-2 h-2 rounded-full ${
                onlineCount === totalCount
                  ? "bg-grid-success animate-pulse"
                  : onlineCount > 0
                  ? "bg-grid-warning animate-pulse"
                  : "bg-grid-danger"
              }`}
            />
            <span className="text-xs text-grid-muted">
              {onlineCount}/{totalCount} Services
            </span>
          </div>

          {/* WebSocket Status */}
          <div className="flex items-center gap-2">
            {wsConnected ? (
              <Wifi className="w-4 h-4 text-grid-success" />
            ) : (
              <WifiOff className="w-4 h-4 text-grid-danger" />
            )}
          </div>

          {/* Current Time */}
          <div className="text-xs text-grid-muted font-mono">
            {currentTime.toLocaleTimeString("zh-CN", { hour12: false })}
          </div>
        </div>

        {/* Theme Toggle */}
        <button
          onClick={() => setTheme(theme === "dark" ? "light" : "dark")}
          className="
            p-2 rounded-lg text-grid-muted hover:text-grid-text
            hover:bg-grid-panel transition-colors
          "
          aria-label="Toggle theme"
        >
          {theme === "dark" ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
        </button>

        {/* Language Toggle */}
        <button
          onClick={() => setLanguage(language === "zh" ? "en" : "zh")}
          className="
            p-2 rounded-lg text-grid-muted hover:text-grid-text
            hover:bg-grid-panel transition-colors
          "
          aria-label="Toggle language"
        >
          <Globe className="w-4 h-4" />
        </button>

        {/* Notifications */}
        <div className="relative">
          <button
            onClick={() => setNotificationsOpen(!notificationsOpen)}
            className="
              relative p-2 rounded-lg text-grid-muted hover:text-grid-text
              hover:bg-grid-panel transition-colors
            "
            aria-label="Notifications"
            aria-expanded={notificationsOpen}
          >
            <Bell className="w-4 h-4" />
            {unreadNotificationCount > 0 && (
              <span
                className="
                  absolute -top-1 -right-1 min-w-[18px] h-[18px]
                  flex items-center justify-center
                  bg-grid-danger text-white text-2xs font-bold
                  rounded-full px-1 animate-pulse-fast
                "
              >
                {unreadNotificationCount > 99 ? "99+" : unreadNotificationCount}
              </span>
            )}
          </button>

          <AnimatePresence>
            {notificationsOpen && (
              <>
                <div
                  className="fixed inset-0 z-40"
                  onClick={() => setNotificationsOpen(false)}
                />
                <NotificationPanel
                  alarms={criticalAlarms}
                  executionNotifications={executionNotifications}
                  onSelectExecution={handleSelectExecution}
                  onClose={() => setNotificationsOpen(false)}
                />
              </>
            )}
          </AnimatePresence>
        </div>

        {/* User Profile Dropdown */}
        {isAuthenticated && user ? (
          <div className="relative">
            <button
              onClick={() => setUserMenuOpen(!userMenuOpen)}
              className="
                flex items-center gap-2 px-3 py-2 rounded-lg
                text-grid-muted hover:text-grid-text
                hover:bg-grid-panel transition-colors
              "
              aria-label="User menu"
              aria-expanded={userMenuOpen}
            >
              <div className="w-8 h-8 rounded-full bg-grid-accent/20 flex items-center justify-center">
                <User className="w-4 h-4 text-grid-accent" />
              </div>
              <span className="hidden md:inline text-sm font-medium text-grid-text">
                {user.username}
              </span>
              <ChevronDown className={`w-4 h-4 transition-transform ${userMenuOpen ? 'rotate-180' : ''}`} />
            </button>

            <AnimatePresence>
              {userMenuOpen && (
                <>
                  <div
                    className="fixed inset-0 z-40"
                    onClick={() => setUserMenuOpen(false)}
                  />
                  <motion.div
                    initial={{ opacity: 0, y: -10, scale: 0.95 }}
                    animate={{ opacity: 1, y: 0, scale: 1 }}
                    exit={{ opacity: 0, y: -10, scale: 0.95 }}
                    transition={{ duration: 0.2 }}
                    className="
                      absolute right-0 top-full mt-2 w-56
                      bg-grid-elevated border border-grid-border rounded-xl
                      shadow-elevated overflow-hidden z-50
                    "
                  >
                    {/* User Info */}
                    <div className="p-4 border-b border-grid-border">
                      <p className="font-medium text-grid-text">{user.username}</p>
                      <p className="text-sm text-grid-muted truncate">{user.email}</p>
                      {user.roles && user.roles.length > 0 && (
                        <div className="flex flex-wrap gap-1 mt-2">
                          {user.roles.map((role) => (
                            <span
                              key={role}
                              className="px-2 py-0.5 text-2xs bg-grid-accent/20 text-grid-accent rounded-full"
                            >
                              {role}
                            </span>
                          ))}
                        </div>
                      )}
                    </div>

                    {/* Menu Items */}
                    <div className="p-2">
                      <button
                        onClick={() => {
                          setUserMenuOpen(false);
                          navigate("/admin/profile");
                        }}
                        className="
                          w-full flex items-center gap-3 px-3 py-2 rounded-lg
                          text-grid-muted hover:text-grid-text hover:bg-grid-panel
                          transition-colors text-left
                        "
                      >
                        <Settings className="w-4 h-4" />
                        <span className="text-sm">个人设置</span>
                      </button>

                      <button
                        onClick={handleLogout}
                        className="
                          w-full flex items-center gap-3 px-3 py-2 rounded-lg
                          text-grid-danger hover:bg-grid-danger/10
                          transition-colors text-left
                        "
                      >
                        <LogOut className="w-4 h-4" />
                        <span className="text-sm">退出登录</span>
                      </button>
                    </div>
                  </motion.div>
                </>
              )}
            </AnimatePresence>
          </div>
        ) : (
          <button
            onClick={() => navigate("/login")}
            className="
              flex items-center gap-2 px-4 py-2 rounded-lg
              bg-grid-accent text-white hover:bg-grid-accent-bright
              transition-colors text-sm font-medium
            "
          >
            <User className="w-4 h-4" />
            <span>登录</span>
          </button>
        )}
      </div>
    </header>
  );
}

export default Header;
