// ============================================
// Grid AutoPilot - Mobile Bottom Navigation
// ============================================

import { NavLink, useLocation } from "react-router-dom";
import { motion } from "framer-motion";
import {
  LayoutDashboard,
  Database,
  Brain,
  Shield,
  Bell,
  MoreHorizontal,
} from "lucide-react";
import { useAppStore, useAlarmStore, selectUnacknowledgedCount } from "../../stores";
import type { Platform } from "../../types";

// ============================================
// Platform Colors
// ============================================

const platformColors: Record<Platform, { text: string; bg: string }> = {
  gmcp: { text: "text-grid-gmcp", bg: "bg-grid-gmcp" },
  isdp: { text: "text-grid-isdp", bg: "bg-grid-isdp" },
  fcds: { text: "text-grid-fcds", bg: "bg-grid-fcds" },
};

// ============================================
// Navigation Items
// ============================================

interface BottomNavItem {
  id: string;
  label: string;
  labelZh: string;
  icon: React.ElementType;
  path: string;
  platform?: Platform;
  matchPrefix?: string;
  badge?: boolean;
}

const bottomNavItems: BottomNavItem[] = [
  {
    id: "dashboard",
    label: "Home",
    labelZh: "首页",
    icon: LayoutDashboard,
    path: "/",
  },
  {
    id: "gmcp",
    label: "GMCP",
    labelZh: "认知",
    icon: Database,
    path: "/gmcp/ai-assistant",
    platform: "gmcp",
    matchPrefix: "/gmcp",
  },
  {
    id: "isdp",
    label: "ISDP",
    labelZh: "调度",
    icon: Brain,
    path: "/isdp/llm-assistant",
    platform: "isdp",
    matchPrefix: "/isdp",
  },
  {
    id: "fcds",
    label: "FCDS",
    labelZh: "故障",
    icon: Shield,
    path: "/fcds/ai-assistant",
    platform: "fcds",
    matchPrefix: "/fcds",
  },
  {
    id: "alarms",
    label: "Alerts",
    labelZh: "告警",
    icon: Bell,
    path: "/fcds/alarms",
    platform: "fcds",
    badge: true,
  },
];

// ============================================
// Bottom Nav Item Component
// ============================================

interface NavItemComponentProps {
  item: BottomNavItem;
  isActive: boolean;
}

function BottomNavItemComponent({ item, isActive }: NavItemComponentProps) {
  const { language } = useAppStore();
  const alarmCount = useAlarmStore(selectUnacknowledgedCount);

  const label = language === "zh" ? item.labelZh : item.label;
  const Icon = item.icon;
  const showBadge = item.badge && alarmCount > 0;

  return (
    <NavLink
      to={item.path}
      className={`
        relative flex flex-col items-center justify-center
        flex-1 py-2 min-w-0
        transition-colors duration-200
        ${
          isActive
            ? item.platform
              ? platformColors[item.platform].text
              : "text-grid-accent"
            : "text-grid-muted active:text-grid-text"
        }
      `}
    >
      {/* Icon container */}
      <div className="relative">
        <motion.div
          animate={{
            scale: isActive ? 1.1 : 1,
          }}
          transition={{ type: "spring", stiffness: 400, damping: 25 }}
        >
          <Icon size={22} strokeWidth={isActive ? 2.5 : 2} />
        </motion.div>

        {/* Badge */}
        {showBadge && (
          <span
            className="
              absolute -top-1.5 -right-2.5
              min-w-[18px] h-[18px]
              flex items-center justify-center
              bg-grid-danger text-white text-2xs font-bold
              rounded-full px-1
              animate-pulse-fast
            "
          >
            {alarmCount > 99 ? "99+" : alarmCount}
          </span>
        )}
      </div>

      {/* Label */}
      <span
        className={`
          mt-1 text-2xs font-medium truncate max-w-full px-1
          ${isActive ? "font-semibold" : ""}
        `}
      >
        {label}
      </span>

      {/* Active indicator */}
      {isActive && (
        <motion.div
          layoutId="bottomNavIndicator"
          className={`
            absolute -top-0.5 left-1/2 -translate-x-1/2
            w-8 h-1 rounded-full
            ${item.platform ? platformColors[item.platform].bg : "bg-grid-accent"}
          `}
          transition={{ type: "spring", stiffness: 400, damping: 30 }}
        />
      )}
    </NavLink>
  );
}

// ============================================
// Mobile More Menu Button
// ============================================

interface MoreButtonProps {
  onClick: () => void;
}

function MoreButton({ onClick }: MoreButtonProps) {
  const { language } = useAppStore();

  return (
    <button
      onClick={onClick}
      className="
        relative flex flex-col items-center justify-center
        flex-1 py-2 min-w-0
        text-grid-muted active:text-grid-text
        transition-colors duration-200
      "
    >
      <MoreHorizontal size={22} strokeWidth={2} />
      <span className="mt-1 text-2xs font-medium">
        {language === "zh" ? "更多" : "More"}
      </span>
    </button>
  );
}

// ============================================
// Mobile Bottom Navigation
// ============================================

interface MobileBottomNavProps {
  onMoreClick: () => void;
}

export function MobileBottomNav({ onMoreClick }: MobileBottomNavProps) {
  const location = useLocation();

  const isItemActive = (item: BottomNavItem) => {
    if (item.matchPrefix) {
      return location.pathname.startsWith(item.matchPrefix);
    }
    return location.pathname === item.path;
  };

  return (
    <nav
      className="
        fixed bottom-0 left-0 right-0 z-40
        bg-grid-surface/95 backdrop-blur-xl
        border-t border-grid-border/60
        safe-area-inset-bottom
        md:hidden
      "
      role="navigation"
      aria-label="Mobile navigation"
    >
      <div className="flex items-stretch h-16">
        {bottomNavItems.map((item) => (
          <BottomNavItemComponent
            key={item.id}
            item={item}
            isActive={isItemActive(item)}
          />
        ))}
        <MoreButton onClick={onMoreClick} />
      </div>
    </nav>
  );
}

export default MobileBottomNav;
