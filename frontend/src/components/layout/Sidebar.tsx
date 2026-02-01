// ============================================
// Grid AutoPilot - Sidebar Navigation
// ============================================

import { NavLink, useLocation, useNavigate } from "react-router-dom";
import { motion, AnimatePresence } from "framer-motion";
import {
  LayoutDashboard,
  Database,
  Server,
  LineChart,
  Network,
  GitBranch,
  CheckCircle,
  Brain,
  Bot,
  Calendar,
  Search,
  AlertTriangle,
  FileText,
  Shield,
  Bell,
  Activity,
  Eye,
  Zap,
  ChevronDown,
  PanelLeftClose,
  PanelLeft,
  Settings,
  BookOpen,
  Users,
  Building2,
  ScrollText,
  KeyRound,
} from "lucide-react";
import { useAppStore, navigationItems, useAlarmStore, selectUnacknowledgedCount, useAuthStore } from "../../stores";
import type { NavItem, Platform } from "../../types";

// ============================================
// Icon Mapping
// ============================================

const iconMap: Record<string, React.ElementType> = {
  LayoutDashboard,
  Database,
  Server,
  LineChart,
  Network,
  GitBranch,
  CheckCircle,
  Brain,
  Bot,
  Calendar,
  Search,
  AlertTriangle,
  FileText,
  Shield,
  Bell,
  Activity,
  Eye,
  Zap,
  Users,
  Building2,
  ScrollText,
  KeyRound,
  Settings,
};

// ============================================
// Platform Colors - Neural Grid Theme
// ============================================

const platformColors: Record<Platform, string> = {
  gmcp: "text-grid-gmcp",
  isdp: "text-grid-isdp",
  fcds: "text-grid-fcds",
};

const platformBgColors: Record<Platform, string> = {
  gmcp: "bg-grid-gmcp/10 border-grid-gmcp/30",
  isdp: "bg-grid-isdp/10 border-grid-isdp/30",
  fcds: "bg-grid-fcds/10 border-grid-fcds/30",
};

const platformGlowColors: Record<Platform, string> = {
  gmcp: "shadow-[0_0_20px_rgba(74,222,128,0.2)]",
  isdp: "shadow-[0_0_20px_rgba(129,140,248,0.2)]",
  fcds: "shadow-[0_0_20px_rgba(251,146,60,0.2)]",
};

const platformActiveGradients: Record<Platform, string> = {
  gmcp: "from-grid-gmcp/20 to-grid-gmcp/5",
  isdp: "from-grid-isdp/20 to-grid-isdp/5",
  fcds: "from-grid-fcds/20 to-grid-fcds/5",
};

// ============================================
// Nav Item Component
// ============================================

interface NavItemProps {
  item: NavItem;
  collapsed: boolean;
  depth?: number;
}

function SidebarNavItem({ item, collapsed, depth = 0 }: NavItemProps) {
  const location = useLocation();
  const { sidebarExpandedItems, toggleSidebarItem, language } = useAppStore();
  const alarmCount = useAlarmStore(selectUnacknowledgedCount);
  const { hasAnyPermission, hasAllPermissions, hasRole } = useAuthStore();

  // Check permission requirements
  const hasPermission = () => {
    // Check role requirements
    if (item.requiredRoles && item.requiredRoles.length > 0) {
      const hasRequiredRole = item.requiredRoles.some((role) => hasRole(role));
      if (!hasRequiredRole) return false;
    }

    // Check permission requirements (any)
    if (item.requiredPermissions && item.requiredPermissions.length > 0) {
      if (!hasAnyPermission(item.requiredPermissions)) return false;
    }

    // Check permission requirements (all)
    if (item.requiredAllPermissions && item.requiredAllPermissions.length > 0) {
      if (!hasAllPermissions(item.requiredAllPermissions)) return false;
    }

    return true;
  };

  // Don't render if user doesn't have permission
  if (!hasPermission()) {
    return null;
  }

  // Filter children by permission
  const filteredChildren = item.children?.filter((child) => {
    if (child.requiredRoles && child.requiredRoles.length > 0) {
      const hasRequiredRole = child.requiredRoles.some((role) => hasRole(role));
      if (!hasRequiredRole) return false;
    }
    if (child.requiredPermissions && child.requiredPermissions.length > 0) {
      if (!hasAnyPermission(child.requiredPermissions)) return false;
    }
    if (child.requiredAllPermissions && child.requiredAllPermissions.length > 0) {
      if (!hasAllPermissions(child.requiredAllPermissions)) return false;
    }
    return true;
  });

  const isExpanded = sidebarExpandedItems.includes(item.id);
  const hasChildren = filteredChildren && filteredChildren.length > 0;
  const isActive = location.pathname === item.path;
  const isChildActive = filteredChildren?.some(
    (child) => location.pathname === child.path || location.pathname.startsWith(child.path + "/")
  );

  const Icon = iconMap[item.icon] || LayoutDashboard;
  const label = language === "zh" ? item.labelZh : item.label;

  // Dynamic badge for alarms
  const badge = item.id === "alarms" ? alarmCount : item.badge;

  const handleClick = (e: React.MouseEvent) => {
    if (hasChildren && !collapsed) {
      e.preventDefault();
      toggleSidebarItem(item.id);
    }
  };

  const baseClasses = `
    relative flex items-center gap-3 px-3 py-2.5 rounded-xl
    transition-all duration-300 group cursor-pointer
    ${collapsed ? "justify-center" : ""}
  `;

  // Enhanced neural grid styling for active states
  const getActiveClasses = () => {
    if (isActive) {
      if (item.platform) {
        return `bg-gradient-to-r ${platformActiveGradients[item.platform]} text-${platformColors[item.platform].replace('text-', '')} border border-${platformColors[item.platform].replace('text-', '')}/40 ${platformGlowColors[item.platform]}`;
      }
      return `bg-gradient-to-r from-grid-accent/20 to-grid-accent/5 text-grid-accent border border-grid-accent/40 shadow-[0_0_20px_rgba(0,229,255,0.15)]`;
    }
    if (isChildActive) {
      return `bg-grid-panel/80 text-grid-text border border-grid-border/60 backdrop-blur-sm`;
    }
    return `text-grid-muted hover:text-grid-text hover:bg-grid-panel/60 border border-transparent hover:border-grid-border/40 hover:shadow-[0_4px_20px_rgba(0,0,0,0.2)]`;
  };

  const activeClasses = getActiveClasses();
  const platformClasses = item.platform && !isActive ? platformColors[item.platform] : "";

  return (
    <div>
      <NavLink
        to={hasChildren ? "#" : item.path}
        onClick={handleClick}
        className={`${baseClasses} ${activeClasses} ${depth > 0 ? "ml-4" : ""}`}
        aria-label={label}
        role="menuitem"
      >
        {/* Active indicator line - Neural glow */}
        {isActive && (
          <motion.div
            layoutId="activeIndicator"
            className={`absolute left-0 top-1/2 -translate-y-1/2 w-1 h-7 rounded-r-full ${
              item.platform
                ? `bg-${platformColors[item.platform].replace('text-', '')}`
                : 'bg-grid-accent'
            }`}
            style={{
              boxShadow: item.platform
                ? `0 0 12px ${item.platform === 'gmcp' ? 'rgba(74,222,128,0.6)' : item.platform === 'isdp' ? 'rgba(129,140,248,0.6)' : 'rgba(251,146,60,0.6)'}`
                : '0 0 12px rgba(0,229,255,0.6)'
            }}
            initial={false}
          />
        )}

        {/* Icon - with neural pulse on active */}
        <motion.span
          className={`flex-shrink-0 transition-all duration-300 ${
            isActive
              ? item.platform ? platformColors[item.platform] : "text-grid-accent"
              : platformClasses || "group-hover:text-grid-text"
          }`}
          whileHover={{ scale: 1.1 }}
          transition={{ type: "spring", stiffness: 400, damping: 17 }}
        >
          <Icon size={18} />
        </motion.span>

        {/* Label */}
        {!collapsed && (
          <span className="flex-1 text-sm font-medium truncate">{label}</span>
        )}

        {/* Badge - Neural pulse effect */}
        {!collapsed && badge !== undefined && badge > 0 && (
          <motion.span
            initial={{ scale: 0.8 }}
            animate={{ scale: 1 }}
            className={`
              relative px-2 py-0.5 text-2xs font-bold rounded-full
              ${item.badgeType === "danger"
                ? "bg-gradient-to-r from-grid-danger to-red-500 text-white shadow-[0_0_12px_rgba(239,68,68,0.4)]"
                : "bg-gradient-to-r from-grid-accent to-cyan-400 text-grid-bg shadow-[0_0_12px_rgba(0,229,255,0.4)]"
              }
            `}
          >
            {badge > 99 ? "99+" : badge}
            {item.badgeType === "danger" && (
              <span className="absolute inset-0 rounded-full bg-grid-danger/50 animate-ping" />
            )}
          </motion.span>
        )}

        {/* Expand/Collapse indicator */}
        {!collapsed && hasChildren && (
          <motion.span
            animate={{ rotate: isExpanded ? 180 : 0 }}
            transition={{ duration: 0.2 }}
            className="text-grid-muted"
          >
            <ChevronDown size={14} />
          </motion.span>
        )}

        {/* Collapsed tooltip - Neural glass */}
        {collapsed && (
          <div
            className="
              absolute left-full ml-3 px-4 py-2.5
              bg-gradient-to-br from-grid-elevated/95 to-grid-surface/90
              border border-grid-border/60 backdrop-blur-xl
              rounded-xl shadow-[0_8px_32px_rgba(0,0,0,0.4)]
              opacity-0 invisible group-hover:opacity-100
              group-hover:visible transition-all duration-300 z-50 whitespace-nowrap
              transform group-hover:translate-x-1
            "
          >
            <span className="text-sm font-medium text-grid-text">{label}</span>
            {badge !== undefined && badge > 0 && (
              <span
                className={`
                  ml-2 px-2 py-0.5 text-2xs font-bold rounded-full
                  ${item.badgeType === "danger"
                    ? "bg-gradient-to-r from-grid-danger to-red-500 text-white"
                    : "bg-gradient-to-r from-grid-accent to-cyan-400 text-grid-bg"
                  }
                `}
              >
                {badge}
              </span>
            )}
          </div>
        )}
      </NavLink>

      {/* Children */}
      <AnimatePresence>
        {!collapsed && hasChildren && isExpanded && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: "auto", opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.2 }}
            className="overflow-hidden"
          >
            <div className="pt-1 space-y-1">
              {filteredChildren!.map((child) => (
                <SidebarNavItem
                  key={child.id}
                  item={child}
                  collapsed={collapsed}
                  depth={depth + 1}
                />
              ))}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}

// ============================================
// Footer Button Component
// ============================================

interface FooterButtonProps {
  icon: React.ElementType;
  label: string;
  labelZh: string;
  collapsed: boolean;
  onClick?: () => void;
  to?: string;
  isActive?: boolean;
  shortcut?: string;
}

function FooterButton({
  icon: Icon,
  label,
  labelZh,
  collapsed,
  onClick,
  to,
  isActive,
  shortcut,
}: FooterButtonProps) {
  const navigate = useNavigate();
  const { language } = useAppStore();

  const displayLabel = language === "zh" ? labelZh : label;

  const handleClick = () => {
    if (onClick) {
      onClick();
    } else if (to) {
      navigate(to);
    }
  };

  const baseClasses = `
    relative w-full flex items-center gap-3 px-3 py-2.5 rounded-xl
    transition-all duration-300 group
    ${collapsed ? "justify-center" : ""}
    ${isActive
      ? "bg-gradient-to-r from-grid-accent/20 to-grid-accent/5 text-grid-accent border border-grid-accent/40 shadow-[0_0_20px_rgba(0,229,255,0.15)]"
      : "text-grid-muted hover:text-grid-text hover:bg-grid-panel/60 border border-transparent hover:border-grid-border/40 hover:shadow-[0_4px_20px_rgba(0,0,0,0.2)]"
    }
  `;

  return (
    <motion.button
      onClick={handleClick}
      className={baseClasses}
      aria-label={displayLabel}
      whileHover={{ x: collapsed ? 0 : 4 }}
      whileTap={{ scale: 0.98 }}
      transition={{ type: "spring", stiffness: 400, damping: 25 }}
    >
      <motion.span
        whileHover={{ scale: 1.1 }}
        transition={{ type: "spring", stiffness: 400, damping: 17 }}
      >
        <Icon size={18} />
      </motion.span>
      {!collapsed && (
        <>
          <span className="flex-1 text-left text-sm font-medium">{displayLabel}</span>
          {shortcut && (
            <kbd className="px-2 py-1 text-2xs font-mono bg-grid-bg/60 border border-grid-border/50 rounded-lg text-grid-dim backdrop-blur-sm shadow-inner">
              {shortcut}
            </kbd>
          )}
        </>
      )}

      {/* Collapsed tooltip - Neural glass */}
      {collapsed && (
        <div
          className="
            absolute left-full ml-3 px-4 py-2.5
            bg-gradient-to-br from-grid-elevated/95 to-grid-surface/90
            border border-grid-border/60 backdrop-blur-xl
            rounded-xl shadow-[0_8px_32px_rgba(0,0,0,0.4)]
            opacity-0 invisible group-hover:opacity-100
            group-hover:visible transition-all duration-300 z-50 whitespace-nowrap
            flex items-center gap-2
            transform group-hover:translate-x-1
          "
        >
          <span className="text-sm font-medium text-grid-text">{displayLabel}</span>
          {shortcut && (
            <kbd className="px-2 py-1 text-2xs font-mono bg-grid-bg/60 border border-grid-border/50 rounded-lg text-grid-dim">
              {shortcut}
            </kbd>
          )}
        </div>
      )}
    </motion.button>
  );
}

// ============================================
// Sidebar Component
// ============================================

export function Sidebar() {
  const location = useLocation();
  const {
    sidebarCollapsed,
    toggleSidebar,
    setSettingsOpen,
    setCommandPaletteOpen,
    language,
  } = useAppStore();

  const isHelpActive = location.pathname === "/help";

  return (
    <motion.aside
      initial={false}
      animate={{ width: sidebarCollapsed ? 72 : 260 }}
      transition={{ duration: 0.3, ease: "easeInOut" }}
      className="
        fixed left-0 top-0 h-screen z-40
        bg-gradient-to-b from-grid-surface via-grid-surface to-grid-bg/95
        border-r border-grid-border/60
        flex flex-col
        shadow-[4px_0_24px_rgba(0,0,0,0.3)]
      "
      role="navigation"
      aria-label="Main navigation"
    >
      {/* Ambient glow effect */}
      <div className="absolute inset-0 pointer-events-none overflow-hidden">
        <div className="absolute -top-20 -left-20 w-40 h-40 bg-grid-accent/5 rounded-full blur-3xl" />
        <div className="absolute top-1/3 -left-10 w-20 h-20 bg-grid-isdp/5 rounded-full blur-2xl" />
      </div>

      {/* Header */}
      <div className="relative flex items-center justify-between h-16 px-4 border-b border-grid-border/60 bg-grid-panel/30 backdrop-blur-sm">
        <AnimatePresence mode="wait">
          {!sidebarCollapsed && (
            <motion.div
              initial={{ opacity: 0, x: -20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -20 }}
              transition={{ duration: 0.2 }}
              className="flex items-center gap-3"
            >
              {/* Logo - Neural pulse */}
              <div className="relative w-9 h-9">
                <div className="absolute inset-0 bg-gradient-to-br from-grid-accent/30 to-cyan-500/20 rounded-xl animate-pulse-slow" />
                <div className="absolute inset-0 bg-grid-accent/10 rounded-xl animate-ping-slow opacity-50" />
                <div className="absolute inset-0.5 bg-gradient-to-br from-grid-surface to-grid-bg rounded-[10px] flex items-center justify-center shadow-inner">
                  <Zap className="w-5 h-5 text-grid-accent drop-shadow-[0_0_8px_rgba(0,229,255,0.5)]" />
                </div>
              </div>
              <div className="flex flex-col">
                <span className="text-sm font-display font-bold text-grid-text tracking-tight bg-gradient-to-r from-grid-text to-grid-text/80 bg-clip-text">
                  Grid AutoPilot
                </span>
                <span className="text-2xs text-grid-muted/80 tracking-wide">
                  {language === "zh" ? "电网自主巡航" : "Autonomous Grid"}
                </span>
              </div>
            </motion.div>
          )}
        </AnimatePresence>

        {/* Collapse toggle - Neural button */}
        <motion.button
          onClick={toggleSidebar}
          className="
            p-2.5 rounded-xl text-grid-muted hover:text-grid-accent
            hover:bg-grid-panel/60 border border-transparent
            hover:border-grid-accent/30 hover:shadow-[0_0_15px_rgba(0,229,255,0.1)]
            transition-all duration-300
          "
          aria-label={sidebarCollapsed ? "Expand sidebar" : "Collapse sidebar"}
          whileHover={{ scale: 1.05 }}
          whileTap={{ scale: 0.95 }}
        >
          {sidebarCollapsed ? <PanelLeft size={18} /> : <PanelLeftClose size={18} />}
        </motion.button>
      </div>

      {/* Navigation */}
      <nav className="relative flex-1 overflow-y-auto px-3 py-4 space-y-1.5 scrollbar-thin scrollbar-track-transparent scrollbar-thumb-grid-border/50 hover:scrollbar-thumb-grid-border" role="menu">
        {navigationItems.map((item) => (
          <SidebarNavItem key={item.id} item={item} collapsed={sidebarCollapsed} />
        ))}
      </nav>

      {/* Footer - Neural glass panel */}
      <div className="relative border-t border-grid-border/60 p-3 space-y-1.5 bg-grid-panel/20 backdrop-blur-sm">
        {/* Search / Command Palette */}
        <FooterButton
          icon={Search}
          label="Search"
          labelZh="搜索"
          collapsed={sidebarCollapsed}
          onClick={() => setCommandPaletteOpen(true)}
          shortcut="⌘K"
        />

        {/* Help & Documentation */}
        <FooterButton
          icon={BookOpen}
          label="Help & Docs"
          labelZh="帮助文档"
          collapsed={sidebarCollapsed}
          to="/help"
          isActive={isHelpActive}
        />

        {/* Settings */}
        <FooterButton
          icon={Settings}
          label="Settings"
          labelZh="设置"
          collapsed={sidebarCollapsed}
          onClick={() => setSettingsOpen(true)}
        />
      </div>
    </motion.aside>
  );
}

export default Sidebar;
