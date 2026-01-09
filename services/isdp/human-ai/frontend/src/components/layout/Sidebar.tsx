// ============================================
// Grid AutoPilot - Sidebar Navigation
// ============================================

import { useState } from "react";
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
  ChevronRight,
  PanelLeftClose,
  PanelLeft,
  Settings,
  HelpCircle,
  BookOpen,
} from "lucide-react";
import { useAppStore, navigationItems, useAlarmStore, selectUnacknowledgedCount } from "../../stores";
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
};

// ============================================
// Platform Colors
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

  const isExpanded = sidebarExpandedItems.includes(item.id);
  const hasChildren = item.children && item.children.length > 0;
  const isActive = location.pathname === item.path;
  const isChildActive = item.children?.some(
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
    relative flex items-center gap-3 px-3 py-2.5 rounded-lg
    transition-all duration-200 group cursor-pointer
    ${collapsed ? "justify-center" : ""}
  `;

  const activeClasses = isActive
    ? `bg-grid-accent/15 text-grid-accent border border-grid-accent/30`
    : isChildActive
    ? `bg-grid-panel text-grid-text border border-grid-border`
    : `text-grid-muted hover:text-grid-text hover:bg-grid-panel border border-transparent`;

  const platformClasses = item.platform ? platformColors[item.platform] : "";

  return (
    <div>
      <NavLink
        to={hasChildren ? "#" : item.path}
        onClick={handleClick}
        className={`${baseClasses} ${activeClasses} ${depth > 0 ? "ml-4" : ""}`}
        aria-label={label}
        role="menuitem"
      >
        {/* Active indicator line */}
        {isActive && (
          <motion.div
            layoutId="activeIndicator"
            className="absolute left-0 top-1/2 -translate-y-1/2 w-0.5 h-6 bg-grid-accent rounded-r"
            initial={false}
          />
        )}

        {/* Icon */}
        <span className={`flex-shrink-0 ${isActive ? "text-grid-accent" : platformClasses}`}>
          <Icon size={18} />
        </span>

        {/* Label */}
        {!collapsed && (
          <span className="flex-1 text-sm font-medium truncate">{label}</span>
        )}

        {/* Badge */}
        {!collapsed && badge !== undefined && badge > 0 && (
          <span
            className={`
              px-1.5 py-0.5 text-2xs font-bold rounded-full
              ${item.badgeType === "danger" ? "bg-grid-danger text-white" : "bg-grid-accent text-grid-bg"}
            `}
          >
            {badge > 99 ? "99+" : badge}
          </span>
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

        {/* Collapsed tooltip */}
        {collapsed && (
          <div
            className="
              absolute left-full ml-3 px-3 py-2 bg-grid-elevated border border-grid-border
              rounded-lg shadow-elevated opacity-0 invisible group-hover:opacity-100
              group-hover:visible transition-all duration-200 z-50 whitespace-nowrap
            "
          >
            <span className="text-sm font-medium text-grid-text">{label}</span>
            {badge !== undefined && badge > 0 && (
              <span
                className={`
                  ml-2 px-1.5 py-0.5 text-2xs font-bold rounded-full
                  ${item.badgeType === "danger" ? "bg-grid-danger text-white" : "bg-grid-accent text-grid-bg"}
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
              {item.children!.map((child) => (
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
    relative w-full flex items-center gap-3 px-3 py-2.5 rounded-lg
    transition-all duration-200 group
    ${collapsed ? "justify-center" : ""}
    ${isActive
      ? "bg-grid-accent/15 text-grid-accent border border-grid-accent/30"
      : "text-grid-muted hover:text-grid-text hover:bg-grid-panel border border-transparent"
    }
  `;

  return (
    <button
      onClick={handleClick}
      className={baseClasses}
      aria-label={displayLabel}
    >
      <Icon size={18} />
      {!collapsed && (
        <>
          <span className="flex-1 text-left text-sm font-medium">{displayLabel}</span>
          {shortcut && (
            <kbd className="px-1.5 py-0.5 text-2xs font-mono bg-grid-bg/50 border border-grid-border rounded text-grid-dim">
              {shortcut}
            </kbd>
          )}
        </>
      )}

      {/* Collapsed tooltip */}
      {collapsed && (
        <div
          className="
            absolute left-full ml-3 px-3 py-2 bg-grid-elevated border border-grid-border
            rounded-lg shadow-elevated opacity-0 invisible group-hover:opacity-100
            group-hover:visible transition-all duration-200 z-50 whitespace-nowrap
            flex items-center gap-2
          "
        >
          <span className="text-sm font-medium text-grid-text">{displayLabel}</span>
          {shortcut && (
            <kbd className="px-1.5 py-0.5 text-2xs font-mono bg-grid-bg border border-grid-border rounded text-grid-dim">
              {shortcut}
            </kbd>
          )}
        </div>
      )}
    </button>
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
        bg-grid-surface border-r border-grid-border
        flex flex-col
      "
      role="navigation"
      aria-label="Main navigation"
    >
      {/* Header */}
      <div className="flex items-center justify-between h-16 px-4 border-b border-grid-border">
        <AnimatePresence mode="wait">
          {!sidebarCollapsed && (
            <motion.div
              initial={{ opacity: 0, x: -20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -20 }}
              transition={{ duration: 0.2 }}
              className="flex items-center gap-3"
            >
              {/* Logo */}
              <div className="relative w-8 h-8">
                <div className="absolute inset-0 bg-grid-accent/20 rounded-lg animate-pulse-slow" />
                <div className="absolute inset-0.5 bg-grid-surface rounded-lg flex items-center justify-center">
                  <Zap className="w-5 h-5 text-grid-accent" />
                </div>
              </div>
              <div className="flex flex-col">
                <span className="text-sm font-display font-bold text-grid-text tracking-tight">
                  Grid AutoPilot
                </span>
                <span className="text-2xs text-grid-muted">
                  {language === "zh" ? "电网自主巡航" : "Autonomous Grid"}
                </span>
              </div>
            </motion.div>
          )}
        </AnimatePresence>

        {/* Collapse toggle */}
        <button
          onClick={toggleSidebar}
          className="
            p-2 rounded-lg text-grid-muted hover:text-grid-text
            hover:bg-grid-panel transition-colors duration-200
          "
          aria-label={sidebarCollapsed ? "Expand sidebar" : "Collapse sidebar"}
        >
          {sidebarCollapsed ? <PanelLeft size={18} /> : <PanelLeftClose size={18} />}
        </button>
      </div>

      {/* Navigation */}
      <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-1" role="menu">
        {navigationItems.map((item) => (
          <SidebarNavItem key={item.id} item={item} collapsed={sidebarCollapsed} />
        ))}
      </nav>

      {/* Footer */}
      <div className="border-t border-grid-border p-3 space-y-1">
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
