// ============================================
// Grid AutoPilot - Global App Store
// ============================================

import { create } from "zustand";
import { persist } from "zustand/middleware";
import type { Platform, NavItem } from "../types";
import type { LocaleKey } from "../locales";
import { setCurrentLocale, getCurrentLocale } from "../locales";

// ============================================
// Navigation Configuration
// ============================================

export const navigationItems: NavItem[] = [
  {
    id: "dashboard",
    label: "Dashboard",
    labelZh: "控制台",
    icon: "LayoutDashboard",
    path: "/",
  },
  {
    id: "gmcp",
    label: "GMCP",
    labelZh: "数据认知平台",
    icon: "Database",
    path: "/gmcp",
    platform: "gmcp",
    children: [
      {
        id: "gmcp-ai-assistant",
        label: "AI Assistant",
        labelZh: "AI助手",
        icon: "Bot",
        path: "/gmcp/ai-assistant",
        platform: "gmcp",
      },
      {
        id: "data-sources",
        label: "Data Sources",
        labelZh: "数据源管理",
        icon: "Server",
        path: "/gmcp/data-sources",
        platform: "gmcp",
      },
      {
        id: "time-series",
        label: "Time Series",
        labelZh: "时序分析",
        icon: "LineChart",
        path: "/gmcp/time-series",
        platform: "gmcp",
      },
      {
        id: "topology",
        label: "Topology",
        labelZh: "拓扑可视化",
        icon: "Network",
        path: "/gmcp/topology",
        platform: "gmcp",
      },
      {
        id: "knowledge",
        label: "Knowledge Graph",
        labelZh: "知识图谱",
        icon: "GitBranch",
        path: "/gmcp/knowledge",
        platform: "gmcp",
      },
      {
        id: "consistency",
        label: "Consistency Check",
        labelZh: "图实校验",
        icon: "CheckCircle",
        path: "/gmcp/consistency",
        platform: "gmcp",
      },
      {
        id: "digital-twin",
        label: "Digital Twin",
        labelZh: "数字孪生",
        icon: "Box",
        path: "/gmcp/digital-twin",
        platform: "gmcp",
      },
    ],
  },
  {
    id: "isdp",
    label: "ISDP",
    labelZh: "智能调度平台",
    icon: "Brain",
    path: "/isdp",
    platform: "isdp",
    children: [
      {
        id: "llm-assistant",
        label: "AI Assistant",
        labelZh: "AI助手",
        icon: "Bot",
        path: "/isdp/llm-assistant",
        platform: "isdp",
      },
      {
        id: "task-graph",
        label: "Task Graph",
        labelZh: "任务图谱",
        icon: "GitBranch",
        path: "/isdp/task-graph",
        platform: "isdp",
      },
      {
        id: "executions",
        label: "Execution Center",
        labelZh: "执行中心",
        icon: "Activity",
        path: "/isdp/executions",
        platform: "isdp",
      },
      {
        id: "scheduling",
        label: "Scheduling",
        labelZh: "调度计划",
        icon: "Calendar",
        path: "/isdp/scheduling",
        platform: "isdp",
      },
      {
        id: "retrieval",
        label: "Knowledge Retrieval",
        labelZh: "知识检索",
        icon: "Search",
        path: "/isdp/retrieval",
        platform: "isdp",
      },
      {
        id: "knowledge-query",
        label: "Knowledge Query",
        labelZh: "知识库查询",
        icon: "BookOpen",
        path: "/isdp/knowledge-query",
        platform: "isdp",
      },
      {
        id: "knowledge-manage",
        label: "Knowledge Management",
        labelZh: "知识库管理",
        icon: "Library",
        path: "/isdp/knowledge-manage",
        platform: "isdp",
      },
      {
        id: "risk",
        label: "Risk Assessment",
        labelZh: "风险评估",
        icon: "AlertTriangle",
        path: "/isdp/risk",
        platform: "isdp",
      },
      {
        id: "tickets",
        label: "Ticket Manager",
        labelZh: "票据管理",
        icon: "FileText",
        path: "/isdp/tickets",
        platform: "isdp",
      },
      {
        id: "compliance",
        label: "Compliance",
        labelZh: "合规监控",
        icon: "CheckCircle",
        path: "/isdp/compliance",
        platform: "isdp",
      },
    ],
  },
  {
    id: "fcds",
    label: "FCDS",
    labelZh: "故障处置系统",
    icon: "Shield",
    path: "/fcds",
    platform: "fcds",
    children: [
      {
        id: "fcds-ai-assistant",
        label: "AI Assistant",
        labelZh: "AI助手",
        icon: "Bot",
        path: "/fcds/ai-assistant",
        platform: "fcds",
      },
      {
        id: "alarms",
        label: "Alarm Center",
        labelZh: "告警中心",
        icon: "Bell",
        path: "/fcds/alarms",
        platform: "fcds",
        badge: 0,
        badgeType: "danger",
      },
      {
        id: "diagnosis",
        label: "Diagnosis",
        labelZh: "故障诊断",
        icon: "Activity",
        path: "/fcds/diagnosis",
        platform: "fcds",
      },
      {
        id: "situation",
        label: "Situation Awareness",
        labelZh: "态势感知",
        icon: "Eye",
        path: "/fcds/situation",
        platform: "fcds",
      },
      {
        id: "decision",
        label: "Decision Center",
        labelZh: "处置决策",
        icon: "Zap",
        path: "/fcds/decision",
        platform: "fcds",
      },
    ],
  },
  {
    id: "admin",
    label: "Administration",
    labelZh: "系统管理",
    icon: "Settings",
    path: "/admin",
    requiredPermissions: ["users:read", "roles:read", "organizations:read", "audit:read"],
    children: [
      {
        id: "admin-users",
        label: "Users",
        labelZh: "用户管理",
        icon: "Users",
        path: "/admin/users",
        requiredPermissions: ["users:read"],
      },
      {
        id: "admin-roles",
        label: "Roles",
        labelZh: "角色权限",
        icon: "KeyRound",
        path: "/admin/roles",
        requiredPermissions: ["roles:read"],
      },
      {
        id: "admin-organizations",
        label: "Organizations",
        labelZh: "组织管理",
        icon: "Building2",
        path: "/admin/organizations",
        requiredPermissions: ["organizations:read"],
      },
      {
        id: "admin-audit-logs",
        label: "Audit Logs",
        labelZh: "审计日志",
        icon: "ScrollText",
        path: "/admin/audit-logs",
        requiredPermissions: ["audit:read"],
      },
    ],
  },
];

// ============================================
// App Store Interface
// ============================================

interface AppState {
  // Sidebar
  sidebarCollapsed: boolean;
  sidebarExpandedItems: string[];

  // Theme & Language
  theme: "dark" | "light";
  locale: LocaleKey;
  /** @deprecated Use locale instead */
  language: "en" | "zh";

  // Current platform context
  activePlatform: Platform | null;

  // Modal states
  commandPaletteOpen: boolean;
  settingsOpen: boolean;

  // Notifications
  unreadNotifications: number;

  // Actions
  toggleSidebar: () => void;
  setSidebarCollapsed: (collapsed: boolean) => void;
  toggleSidebarItem: (itemId: string) => void;
  setTheme: (theme: "dark" | "light") => void;
  setLocale: (locale: LocaleKey) => void;
  /** @deprecated Use setLocale instead */
  setLanguage: (language: "en" | "zh") => void;
  setActivePlatform: (platform: Platform | null) => void;
  setCommandPaletteOpen: (open: boolean) => void;
  setSettingsOpen: (open: boolean) => void;
  setUnreadNotifications: (count: number) => void;
  incrementNotifications: () => void;
  clearNotifications: () => void;
}

// ============================================
// App Store
// ============================================

export const useAppStore = create<AppState>()(
  persist(
    (set) => ({
      // Initial state
      sidebarCollapsed: false,
      sidebarExpandedItems: ["gmcp", "isdp", "fcds"],
      theme: "dark",
      locale: getCurrentLocale(),
      language: getCurrentLocale().startsWith("zh") ? "zh" : "en",
      activePlatform: null,
      commandPaletteOpen: false,
      settingsOpen: false,
      unreadNotifications: 0,

      // Actions
      toggleSidebar: () =>
        set((state) => ({ sidebarCollapsed: !state.sidebarCollapsed })),

      setSidebarCollapsed: (collapsed) =>
        set({ sidebarCollapsed: collapsed }),

      toggleSidebarItem: (itemId) =>
        set((state) => ({
          sidebarExpandedItems: state.sidebarExpandedItems.includes(itemId)
            ? state.sidebarExpandedItems.filter((id) => id !== itemId)
            : [...state.sidebarExpandedItems, itemId],
        })),

      setTheme: (theme) => set({ theme }),

      setLocale: (locale) => {
        setCurrentLocale(locale);
        document.documentElement.lang = locale;
        set({ locale, language: locale.startsWith("zh") ? "zh" : "en" });
      },

      setLanguage: (language) => {
        const locale = language === "zh" ? "zh-CN" : "en-US";
        setCurrentLocale(locale);
        document.documentElement.lang = locale;
        set({ locale, language });
      },

      setActivePlatform: (platform) => set({ activePlatform: platform }),

      setCommandPaletteOpen: (open) => set({ commandPaletteOpen: open }),

      setSettingsOpen: (open) => set({ settingsOpen: open }),

      setUnreadNotifications: (count) => set({ unreadNotifications: count }),

      incrementNotifications: () =>
        set((state) => ({ unreadNotifications: state.unreadNotifications + 1 })),

      clearNotifications: () => set({ unreadNotifications: 0 }),
    }),
    {
      name: "grid-autopilot-app",
      partialize: (state) => ({
        sidebarCollapsed: state.sidebarCollapsed,
        sidebarExpandedItems: state.sidebarExpandedItems,
        theme: state.theme,
        locale: state.locale,
      }),
    }
  )
);

// ============================================
// Keyboard Shortcuts Hook
// ============================================

export function useKeyboardShortcuts() {
  const { setCommandPaletteOpen, toggleSidebar } = useAppStore();

  if (typeof window !== "undefined") {
    const handleKeyDown = (e: KeyboardEvent) => {
      // Cmd/Ctrl + K for command palette
      if ((e.metaKey || e.ctrlKey) && e.key === "k") {
        e.preventDefault();
        setCommandPaletteOpen(true);
      }

      // Cmd/Ctrl + B for sidebar toggle
      if ((e.metaKey || e.ctrlKey) && e.key === "b") {
        e.preventDefault();
        toggleSidebar();
      }
    };

    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }
}
