// ============================================
// Grid AutoPilot - Command Palette
// ============================================

import { useState, useEffect, useMemo, useCallback } from "react";
import { useNavigate } from "react-router-dom";
import { motion, AnimatePresence } from "framer-motion";
import {
  Search,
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
  Zap,
  Settings,
  Moon,
  Sun,
  Globe,
  ArrowRight,
} from "lucide-react";
import { useAppStore, navigationItems } from "../../stores";
import type { NavItem } from "../../types";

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
  Settings,
  Moon,
  Sun,
  Globe,
};

// ============================================
// Command Types
// ============================================

interface Command {
  id: string;
  label: string;
  labelZh: string;
  icon: string;
  action: () => void;
  category: "navigation" | "action" | "settings";
  keywords?: string[];
}

// ============================================
// Command Palette Component
// ============================================

export function CommandPalette() {
  const navigate = useNavigate();
  const {
    commandPaletteOpen,
    setCommandPaletteOpen,
    language,
    theme,
    setTheme,
    setSettingsOpen,
  } = useAppStore();

  const [query, setQuery] = useState("");
  const [selectedIndex, setSelectedIndex] = useState(0);

  // Build command list
  const commands = useMemo(() => {
    const cmds: Command[] = [];

    // Add navigation commands from nav items
    const addNavItem = (item: NavItem, parent?: NavItem) => {
      cmds.push({
        id: item.id,
        label: parent ? `${parent.label} / ${item.label}` : item.label,
        labelZh: parent ? `${parent.labelZh} / ${item.labelZh}` : item.labelZh,
        icon: item.icon,
        action: () => {
          navigate(item.path);
          setCommandPaletteOpen(false);
        },
        category: "navigation",
        keywords: [item.label.toLowerCase(), item.labelZh, item.id],
      });

      if (item.children) {
        item.children.forEach((child) => addNavItem(child, item));
      }
    };

    navigationItems.forEach((item) => addNavItem(item));

    // Add action commands
    cmds.push({
      id: "toggle-theme",
      label: theme === "dark" ? "Switch to Light Theme" : "Switch to Dark Theme",
      labelZh: theme === "dark" ? "切换到浅色主题" : "切换到深色主题",
      icon: theme === "dark" ? "Sun" : "Moon",
      action: () => {
        setTheme(theme === "dark" ? "light" : "dark");
        setCommandPaletteOpen(false);
      },
      category: "action",
      keywords: ["theme", "dark", "light", "主题", "深色", "浅色"],
    });

    cmds.push({
      id: "toggle-language",
      label: language === "zh" ? "Switch to English" : "切换到中文",
      labelZh: language === "zh" ? "Switch to English" : "切换到中文",
      icon: "Globe",
      action: () => {
        useAppStore.getState().setLanguage(language === "zh" ? "en" : "zh");
        setCommandPaletteOpen(false);
      },
      category: "action",
      keywords: ["language", "english", "chinese", "语言", "英文", "中文"],
    });

    cmds.push({
      id: "open-settings",
      label: "Open Settings",
      labelZh: "打开设置",
      icon: "Settings",
      action: () => {
        setCommandPaletteOpen(false);
        setSettingsOpen(true);
      },
      category: "settings",
      keywords: ["settings", "preferences", "设置", "偏好"],
    });

    return cmds;
  }, [theme, language, navigate, setCommandPaletteOpen, setTheme, setSettingsOpen]);

  // Filter commands based on query
  const filteredCommands = useMemo(() => {
    if (!query.trim()) return commands;

    const lowerQuery = query.toLowerCase();
    return commands.filter((cmd) => {
      const searchText = [
        cmd.label.toLowerCase(),
        cmd.labelZh.toLowerCase(),
        ...(cmd.keywords || []),
      ].join(" ");
      return searchText.includes(lowerQuery);
    });
  }, [commands, query]);

  // Reset selection when query changes
  useEffect(() => {
    setSelectedIndex(0);
  }, [query]);

  // Handle keyboard navigation
  const handleKeyDown = useCallback(
    (e: KeyboardEvent) => {
      if (!commandPaletteOpen) return;

      switch (e.key) {
        case "ArrowDown":
          e.preventDefault();
          setSelectedIndex((prev) =>
            prev < filteredCommands.length - 1 ? prev + 1 : 0
          );
          break;
        case "ArrowUp":
          e.preventDefault();
          setSelectedIndex((prev) =>
            prev > 0 ? prev - 1 : filteredCommands.length - 1
          );
          break;
        case "Enter":
          e.preventDefault();
          if (filteredCommands[selectedIndex]) {
            filteredCommands[selectedIndex].action();
          }
          break;
        case "Escape":
          e.preventDefault();
          setCommandPaletteOpen(false);
          break;
      }
    },
    [commandPaletteOpen, filteredCommands, selectedIndex, setCommandPaletteOpen]
  );

  // Global keyboard shortcut
  useEffect(() => {
    const handleGlobalKeyDown = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key === "k") {
        e.preventDefault();
        setCommandPaletteOpen(true);
      }
    };

    window.addEventListener("keydown", handleGlobalKeyDown);
    window.addEventListener("keydown", handleKeyDown);

    return () => {
      window.removeEventListener("keydown", handleGlobalKeyDown);
      window.removeEventListener("keydown", handleKeyDown);
    };
  }, [handleKeyDown, setCommandPaletteOpen]);

  // Reset state when opened
  useEffect(() => {
    if (commandPaletteOpen) {
      setQuery("");
      setSelectedIndex(0);
    }
  }, [commandPaletteOpen]);

  if (!commandPaletteOpen) return null;

  const categoryLabels = {
    navigation: language === "zh" ? "导航" : "Navigation",
    action: language === "zh" ? "操作" : "Actions",
    settings: language === "zh" ? "设置" : "Settings",
  };

  // Group commands by category
  const groupedCommands = filteredCommands.reduce((acc, cmd) => {
    if (!acc[cmd.category]) {
      acc[cmd.category] = [];
    }
    acc[cmd.category].push(cmd);
    return acc;
  }, {} as Record<string, Command[]>);

  return (
    <AnimatePresence>
      {commandPaletteOpen && (
        <>
          {/* Backdrop - also serves as centering container */}
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 bg-black/60 backdrop-blur-sm z-50 flex items-start justify-center pt-[15vh]"
            onClick={() => setCommandPaletteOpen(false)}
          >
            {/* Palette */}
            <motion.div
              initial={{ opacity: 0, scale: 0.95 }}
              animate={{ opacity: 1, scale: 1 }}
              exit={{ opacity: 0, scale: 0.95 }}
              transition={{ duration: 0.15 }}
              onClick={(e) => e.stopPropagation()}
              className="
                w-full max-w-xl
                bg-grid-surface border border-grid-border rounded-xl
                shadow-2xl overflow-hidden
              "
            >
            {/* Search Input */}
            <div className="flex items-center gap-3 p-4 border-b border-grid-border">
              <Search className="w-5 h-5 text-grid-muted" />
              <input
                type="text"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder={
                  language === "zh"
                    ? "搜索命令、页面..."
                    : "Search commands, pages..."
                }
                className="
                  flex-1 bg-transparent text-grid-text placeholder-grid-muted
                  outline-none text-sm
                "
                autoFocus
              />
              <kbd className="px-2 py-1 text-2xs text-grid-muted bg-grid-panel border border-grid-border rounded">
                ESC
              </kbd>
            </div>

            {/* Results */}
            <div className="max-h-[400px] overflow-y-auto p-2">
              {filteredCommands.length === 0 ? (
                <div className="py-8 text-center text-grid-muted">
                  <p className="text-sm">
                    {language === "zh" ? "未找到结果" : "No results found"}
                  </p>
                </div>
              ) : (
                Object.entries(groupedCommands).map(([category, cmds]) => (
                  <div key={category} className="mb-4 last:mb-0">
                    <p className="px-3 py-2 text-xs font-semibold text-grid-muted uppercase tracking-wider">
                      {categoryLabels[category as keyof typeof categoryLabels]}
                    </p>
                    {cmds.map((cmd) => {
                      const Icon = iconMap[cmd.icon] || LayoutDashboard;
                      const globalIndex = filteredCommands.indexOf(cmd);
                      const isSelected = globalIndex === selectedIndex;

                      return (
                        <button
                          key={cmd.id}
                          onClick={cmd.action}
                          onMouseEnter={() => setSelectedIndex(globalIndex)}
                          className={`
                            w-full flex items-center gap-3 px-3 py-2.5 rounded-lg
                            transition-colors duration-100
                            ${
                              isSelected
                                ? "bg-grid-accent/20 text-grid-accent"
                                : "text-grid-text hover:bg-grid-panel"
                            }
                          `}
                        >
                          <span
                            className={`
                              flex-shrink-0 p-1.5 rounded-lg
                              ${isSelected ? "bg-grid-accent/20" : "bg-grid-panel"}
                            `}
                          >
                            <Icon className="w-4 h-4" />
                          </span>
                          <span className="flex-1 text-left text-sm">
                            {language === "zh" ? cmd.labelZh : cmd.label}
                          </span>
                          {isSelected && (
                            <ArrowRight className="w-4 h-4 text-grid-accent" />
                          )}
                        </button>
                      );
                    })}
                  </div>
                ))
              )}
            </div>

            {/* Footer */}
            <div className="flex items-center justify-between px-4 py-3 border-t border-grid-border bg-grid-panel/50">
              <div className="flex items-center gap-4 text-2xs text-grid-muted">
                <span className="flex items-center gap-1">
                  <kbd className="px-1.5 py-0.5 bg-grid-elevated border border-grid-border rounded">
                    ↑↓
                  </kbd>
                  {language === "zh" ? "导航" : "Navigate"}
                </span>
                <span className="flex items-center gap-1">
                  <kbd className="px-1.5 py-0.5 bg-grid-elevated border border-grid-border rounded">
                    ↵
                  </kbd>
                  {language === "zh" ? "选择" : "Select"}
                </span>
              </div>
            </div>
            </motion.div>
          </motion.div>
        </>
      )}
    </AnimatePresence>
  );
}

export default CommandPalette;
