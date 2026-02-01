// ============================================
// Grid AutoPilot - Mobile Drawer Navigation
// ============================================

import { useRef, useEffect } from "react";
import { NavLink, useLocation, useNavigate } from "react-router-dom";
import { motion, AnimatePresence } from "framer-motion";
import {
  X,
  Zap,
  ChevronDown,
  Search,
  Settings,
  BookOpen,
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
  AlertTriangle,
  FileText,
  Shield,
  Bell,
  Activity,
  Eye,
  Box,
} from "lucide-react";
import { useAppStore, navigationItems, useAlarmStore, selectUnacknowledgedCount } from "../../stores";
import { useSwipeGesture } from "../../hooks/useMobile";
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
  Box,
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
  gmcp: "bg-grid-gmcp/10",
  isdp: "bg-grid-isdp/10",
  fcds: "bg-grid-fcds/10",
};

// ============================================
// Mobile Nav Item
// ============================================

interface MobileNavItemProps {
  item: NavItem;
  onClose: () => void;
  depth?: number;
}

function MobileNavItem({ item, onClose, depth = 0 }: MobileNavItemProps) {
  const location = useLocation();
  const { sidebarExpandedItems, toggleSidebarItem, language } = useAppStore();
  const alarmCount = useAlarmStore(selectUnacknowledgedCount);

  const isExpanded = sidebarExpandedItems.includes(item.id);
  const hasChildren = item.children && item.children.length > 0;
  const isActive = location.pathname === item.path;
  const isChildActive = item.children?.some(
    (child) =>
      location.pathname === child.path ||
      location.pathname.startsWith(child.path + "/")
  );

  const Icon = iconMap[item.icon] || LayoutDashboard;
  const label = language === "zh" ? item.labelZh : item.label;
  const badge = item.id === "alarms" ? alarmCount : item.badge;

  const handleClick = (e: React.MouseEvent) => {
    if (hasChildren) {
      e.preventDefault();
      toggleSidebarItem(item.id);
    } else {
      onClose();
    }
  };

  return (
    <div>
      <NavLink
        to={hasChildren ? "#" : item.path}
        onClick={handleClick}
        className={`
          flex items-center gap-4 px-4 py-3.5 rounded-xl
          transition-all duration-200 active:scale-[0.98]
          ${depth > 0 ? "ml-6" : ""}
          ${
            isActive
              ? item.platform
                ? `${platformBgColors[item.platform]} ${platformColors[item.platform]} border border-current/20`
                : "bg-grid-accent/15 text-grid-accent border border-grid-accent/20"
              : isChildActive
              ? "bg-grid-panel/60 text-grid-text"
              : "text-grid-muted active:bg-grid-panel/40"
          }
        `}
      >
        {/* Icon */}
        <span
          className={`flex-shrink-0 ${
            isActive
              ? item.platform
                ? platformColors[item.platform]
                : "text-grid-accent"
              : ""
          }`}
        >
          <Icon size={22} />
        </span>

        {/* Label */}
        <span className="flex-1 text-base font-medium">{label}</span>

        {/* Badge */}
        {badge !== undefined && badge > 0 && (
          <span
            className={`
              px-2.5 py-1 text-xs font-bold rounded-full
              ${
                item.badgeType === "danger"
                  ? "bg-grid-danger text-white"
                  : "bg-grid-accent text-grid-bg"
              }
            `}
          >
            {badge > 99 ? "99+" : badge}
          </span>
        )}

        {/* Expand indicator */}
        {hasChildren && (
          <motion.span
            animate={{ rotate: isExpanded ? 180 : 0 }}
            transition={{ duration: 0.2 }}
            className="text-grid-muted"
          >
            <ChevronDown size={18} />
          </motion.span>
        )}
      </NavLink>

      {/* Children */}
      <AnimatePresence>
        {hasChildren && isExpanded && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: "auto", opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.2 }}
            className="overflow-hidden"
          >
            <div className="pt-1 space-y-1">
              {item.children!.map((child) => (
                <MobileNavItem
                  key={child.id}
                  item={child}
                  onClose={onClose}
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
// Mobile Footer Button
// ============================================

interface FooterButtonProps {
  icon: React.ElementType;
  label: string;
  labelZh: string;
  onClick?: () => void;
  to?: string;
  onClose: () => void;
}

function MobileFooterButton({
  icon: Icon,
  label,
  labelZh,
  onClick,
  to,
  onClose,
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
    onClose();
  };

  return (
    <button
      onClick={handleClick}
      className="
        flex items-center gap-4 w-full px-4 py-3.5 rounded-xl
        text-grid-muted active:text-grid-text active:bg-grid-panel/60
        transition-all duration-200 active:scale-[0.98]
      "
    >
      <Icon size={22} />
      <span className="text-base font-medium">{displayLabel}</span>
    </button>
  );
}

// ============================================
// Mobile Drawer Component
// ============================================

interface MobileDrawerProps {
  isOpen: boolean;
  onClose: () => void;
}

export function MobileDrawer({ isOpen, onClose }: MobileDrawerProps) {
  const drawerRef = useRef<HTMLDivElement>(null);
  const { setSettingsOpen, setCommandPaletteOpen, language } = useAppStore();

  // Swipe to close
  useSwipeGesture(drawerRef, {
    onSwipeLeft: onClose,
    threshold: 80,
  });

  // Prevent body scroll when drawer is open
  useEffect(() => {
    if (isOpen) {
      document.body.style.overflow = "hidden";
    } else {
      document.body.style.overflow = "";
    }
    return () => {
      document.body.style.overflow = "";
    };
  }, [isOpen]);

  return (
    <AnimatePresence>
      {isOpen && (
        <>
          {/* Backdrop */}
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.2 }}
            onClick={onClose}
            className="fixed inset-0 bg-black/60 backdrop-blur-sm z-50"
          />

          {/* Drawer */}
          <motion.div
            ref={drawerRef}
            initial={{ x: "-100%" }}
            animate={{ x: 0 }}
            exit={{ x: "-100%" }}
            transition={{ type: "spring", damping: 30, stiffness: 300 }}
            className="
              fixed left-0 top-0 bottom-0 w-[85%] max-w-[320px] z-50
              bg-gradient-to-b from-grid-surface to-grid-bg
              border-r border-grid-border/60
              flex flex-col
              safe-area-inset-left
            "
          >
            {/* Header */}
            <div className="flex items-center justify-between p-4 border-b border-grid-border/60">
              <div className="flex items-center gap-3">
                {/* Logo */}
                <div className="relative w-10 h-10">
                  <div className="absolute inset-0 bg-grid-accent/20 rounded-xl animate-pulse-slow" />
                  <div className="absolute inset-0.5 bg-grid-surface rounded-[10px] flex items-center justify-center">
                    <Zap className="w-5 h-5 text-grid-accent" />
                  </div>
                </div>
                <div className="flex flex-col">
                  <span className="text-sm font-display font-bold text-grid-text">
                    Grid AutoPilot
                  </span>
                  <span className="text-2xs text-grid-muted">
                    {language === "zh" ? "电网自主巡航" : "Autonomous Grid"}
                  </span>
                </div>
              </div>

              {/* Close button */}
              <button
                onClick={onClose}
                className="
                  p-2.5 rounded-xl text-grid-muted
                  active:text-grid-text active:bg-grid-panel/60
                  transition-colors
                "
                aria-label="Close menu"
              >
                <X size={24} />
              </button>
            </div>

            {/* Navigation */}
            <nav className="flex-1 overflow-y-auto p-3 space-y-1.5 overscroll-contain">
              {navigationItems.map((item) => (
                <MobileNavItem key={item.id} item={item} onClose={onClose} />
              ))}
            </nav>

            {/* Footer */}
            <div className="border-t border-grid-border/60 p-3 space-y-1 safe-area-inset-bottom">
              <MobileFooterButton
                icon={Search}
                label="Search"
                labelZh="搜索"
                onClick={() => setCommandPaletteOpen(true)}
                onClose={onClose}
              />
              <MobileFooterButton
                icon={BookOpen}
                label="Help & Docs"
                labelZh="帮助文档"
                to="/help"
                onClose={onClose}
              />
              <MobileFooterButton
                icon={Settings}
                label="Settings"
                labelZh="设置"
                onClick={() => setSettingsOpen(true)}
                onClose={onClose}
              />
            </div>
          </motion.div>
        </>
      )}
    </AnimatePresence>
  );
}

export default MobileDrawer;
